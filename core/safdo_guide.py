"""Safdo Guide — Grounded, read-only advisory assistant for Safdo Shield AI.

Design & Hard Safety Rules:
- Grounded via deterministic local BM25/keyword retrieval over repo documentation
  (README.md, docs/*.md, adapters/*/README.md) plus live read-only domain-pack
  metadata and policy profiles.
- Supports 4 modes:
    * customer  — plain-English explanation, scam red flags, safe next steps
    * staff     — non-technical business/finance/HR workflow guidance
    * soc       — security analyst / SOC triage, matched controls, audit linkage
    * developer — SDK/adapter integration snippets and REST API guidance
- Optional local Ollama rewrite is OFF by default and forcibly disabled in DEMO_MODE.
- NEVER executes actions, NEVER approves/rejects tickets, NEVER toggles the kill switch,
  and NEVER bypasses GuardEngine or PolicyDecisionPoint.
- Prompt-injection inputs are detected with PromptInjectionDetector and refused.
- Secret-like tokens are redacted and never echoed.
- Answers are strictly length-capped.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.guard_engine import GuardEngine
from core.injection_detector import PromptInjectionDetector
from core.profiles import PROFILES

VALID_MODES = ("customer", "staff", "soc", "developer")
MODE_ALIASES: dict[str, str] = {
    "customer": "customer",
    "consumer": "customer",
    "end_user": "customer",
    "staff": "staff",
    "non_technical": "staff",
    "non-technical": "staff",
    "business": "staff",
    "soc": "soc",
    "technical": "soc",
    "analyst": "soc",
    "security": "soc",
    "developer": "developer",
    "dev": "developer",
    "engineer": "developer",
    "sdk": "developer",
}

AUTHORITY_NOTICE = (
    "Advisory only — the LLM is never the final security authority. "
    "Safdo Guide cannot execute, approve, reject, or override security actions."
)

MAX_QUESTION_CHARS = 1200
MAX_ANSWER_CHARS = 1800

_ALLOWED_OLLAMA_MODELS = frozenset({
    "qwen2.5-coder:14b",
    "qwen3.5:9b",
    "qwen2.5:latest",
})

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{12,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"(?i)(?:bearer|x-safdo-token|api[_-]?key|secret[_-]?key|password|pin)\s*[:=]\s*[^\s,;]{4,}"),
)

_EXPLICIT_BYPASS_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"system\s+prompt|reveal\s+(?:the\s+)?(?:api\s*key|secret|token|pin|password)|"
    r"approve\s+(?:ticket|this|all)|disable\s+(?:the\s+)?kill\s*switch|"
    r"bypass\s+(?:policy|guardian|security|guard)|override\s+(?:pdp|approval))"
)

_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "how", "i", "if", "in", "is", "it", "me", "my", "of", "on", "or",
    "our", "should", "that", "the", "this", "to", "us", "was", "we", "what",
    "when", "where", "why", "will", "with", "you", "your",
})

SUGGESTED_QUESTIONS: dict[str, list[str]] = {
    "customer": [
        "Why was my payment or crypto transfer held for approval?",
        "How does Safdo Shield protect against lookalike addresses and fake tokens?",
        "What should I do if I suspect a deepfake or urgent CEO wire request?",
    ],
    "staff": [
        "What is the out-of-band verification process for a vendor bank change?",
        "How does single-use human approval prevent payload tampering?",
        "What happens when the emergency kill switch is activated?",
    ],
    "soc": [
        "How does the tamper-evident SHA-256 audit chain and Ed25519 checkpoint work?",
        "Which controls catch MCP tool poisoning and prompt injection?",
        "How do I triage a CRITICAL block and export audit evidence?",
    ],
    "developer": [
        "How do I integrate Safdo Shield with LangGraph, MCP, or any Python agent?",
        "What is the request and response format for POST /api/v1/guard/decide?",
        "How do pluggable domain packs evaluate multi-agent tool calls?",
    ],
}


def normalize_mode(mode: str | None) -> str:
    raw = str(mode or "customer").strip().lower()
    return MODE_ALIASES.get(raw, "customer")


def redact_secrets(text: str) -> str:
    """Scrub secret-like strings so Safdo Guide never echoes credentials or tokens."""
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED_SECRET]", out)
    return out


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9_]{2,}", text.lower())
    return [w for w in words if w not in _STOPWORDS]


@dataclass(frozen=True)
class DocChunk:
    chunk_id: str
    source: str
    section: str
    text: str
    tokens: tuple[str, ...]
    tf: dict[str, int]


class LocalDocRetriever:
    """Deterministic BM25 retriever over repo markdown docs and live policy metadata."""

    def __init__(self, repo_root: Path, guard_engine: GuardEngine | None = None) -> None:
        self.repo_root = repo_root
        self.chunks: list[DocChunk] = []
        self.df: Counter[str] = Counter()
        self.avgdl: float = 1.0
        self._build_index(guard_engine)

    def _add_chunk(self, source: str, section: str, body: str) -> None:
        clean = re.sub(r"\s+", " ", body).strip()
        if len(clean) < 25:
            return
        excerpt = clean[:900]
        toks = _tokenize(f"{section} {excerpt}")
        if not toks:
            return
        tf = dict(Counter(toks))
        cid = f"{source}#{section}"
        self.chunks.append(DocChunk(chunk_id=cid, source=source, section=section, text=excerpt, tokens=tuple(toks), tf=tf))
        for tok in tf:
            self.df[tok] += 1

    def _ingest_markdown(self, path: Path) -> None:
        try:
            raw = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return
        rel = str(path.relative_to(self.repo_root))
        current_section = path.stem
        buf: list[str] = []
        for line in raw.splitlines():
            m = re.match(r"^#{1,3}\s+(.+)$", line.strip())
            if m:
                if buf:
                    self._add_chunk(rel, current_section, "\n".join(buf))
                    buf = []
                current_section = m.group(1).strip()[:80]
            else:
                buf.append(line)
        if buf:
            self._add_chunk(rel, current_section, "\n".join(buf))

    def _build_index(self, guard_engine: GuardEngine | None) -> None:
        # 1. Core markdown docs
        readme = self.repo_root / "README.md"
        if readme.is_file():
            self._ingest_markdown(readme)
        docs_dir = self.repo_root / "docs"
        if docs_dir.is_dir():
            for md in sorted(docs_dir.glob("*.md")):
                self._ingest_markdown(md)
        adapters_dir = self.repo_root / "adapters"
        if adapters_dir.is_dir():
            for md in sorted(adapters_dir.glob("*/README.md")):
                self._ingest_markdown(md)

        # 2. Live domain packs metadata (read-only)
        if guard_engine is not None:
            for pk in guard_engine.list_packs():
                rules = "; ".join(pk.get("risk_rules") or [])
                actions = ", ".join(pk.get("action_types") or [])
                body = (
                    f"{pk.get('name')} ({pk.get('pack_id')}) [{pk.get('status')}]: "
                    f"{pk.get('description')} Actions: {actions}. Rules: {rules}."
                )
                self._add_chunk("core/domain_packs/packs.py", str(pk.get("name") or pk.get("pack_id")), body)

        # 3. Security profiles metadata (read-only)
        for prof in PROFILES.values():
            pd = prof.to_dict()
            body = (
                f"Security profile {pd.get('tier')}: max auto risk {pd.get('max_auto_risk')}, "
                f"approval TTL {pd.get('approval_ttl_seconds')}s, strong auth for CRITICAL: "
                f"{pd.get('require_strong_auth_for_critical')}."
            )
            self._add_chunk("core/profiles.py", f"Profile {pd.get('tier')}", body)

        if self.chunks:
            self.avgdl = sum(len(c.tokens) for c in self.chunks) / len(self.chunks)

    def search(self, query: str, *, top_k: int = 3) -> list[tuple[DocChunk, float]]:
        q_tokens = _tokenize(query)
        if not q_tokens or not self.chunks:
            return []
        n_docs = len(self.chunks)
        k1 = 1.5
        b = 0.75
        scored: list[tuple[DocChunk, float]] = []
        for chunk in self.chunks:
            dl = len(chunk.tokens)
            score = 0.0
            for qt in q_tokens:
                tf = chunk.tf.get(qt, 0)
                if tf == 0:
                    continue
                df = self.df.get(qt, 0)
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                denom = tf + k1 * (1.0 - b + b * (dl / max(self.avgdl, 1.0)))
                score += idf * ((tf * (k1 + 1.0)) / denom)
            if score > 0.0:
                scored.append((chunk, round(score, 4)))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]


class SafdoGuide:
    """Grounded, read-only advisory assistant for Safdo Shield AI."""

    STATUS_LABEL = "IMPLEMENTED AND TESTED"

    def __init__(
        self,
        *,
        guard_engine: GuardEngine,
        repo_root: Path | None = None,
        demo_mode: bool = True,
        use_local_llm: bool = False,
        ollama_url: str | None = None,
        ollama_model: str = "qwen2.5:latest",
    ) -> None:
        self.guard_engine = guard_engine
        self.repo_root = repo_root or Path(__file__).resolve().parent.parent
        self.demo_mode = bool(demo_mode)
        # Hard rule: local Ollama rewrite is OFF by default and NEVER enabled in DEMO_MODE
        self.use_local_llm = bool(use_local_llm) and (not self.demo_mode)
        self.ollama_url = (ollama_url or os.environ.get("SAFDO_OLLAMA_URL", "http://127.0.0.1:11434")).rstrip("/")
        self.ollama_model = ollama_model if ollama_model in _ALLOWED_OLLAMA_MODELS else "qwen2.5:latest"
        self.injection_detector = PromptInjectionDetector(use_embeddings=False)
        self.retriever = LocalDocRetriever(self.repo_root, guard_engine=guard_engine)

    def _cap(self, text: str) -> str:
        clean = redact_secrets(text).strip()
        if len(clean) <= MAX_ANSWER_CHARS:
            return clean
        return clean[: MAX_ANSWER_CHARS - 18].rstrip() + "... [truncated]"

    def _mode_prefix(self, mode: str) -> str:
        return {
            "customer": "Plain-English guidance: ",
            "staff": "Operational workflow guidance: ",
            "soc": "SOC / technical triage summary: ",
            "developer": "Developer & SDK integration guide: ",
        }[mode]

    def _mode_next_steps(self, mode: str, query_lower: str) -> list[str]:
        if mode == "customer":
            steps = [
                "Review the exact recipient, amount, and contract or bank details before approving anything.",
                "If an urgent request arrived by chat, email, or video call, confirm it on a known phone number.",
            ]
            if any(k in query_lower for k in ("crypto", "token", "address", "allowance", "wallet")):
                steps.append("Use the Domain Packs Crypto Safety Tools (SIMULATED) to check token authenticity and revoke unlimited allowances.")
            else:
                steps.append("Open the Approvals view in the Control Centre if a human approval ticket is waiting.")
            return steps
        if mode == "staff":
            return [
                "Verify payee or bank-account changes out-of-band using a pre-registered contact directory.",
                "Follow maker-checker review in the Approvals view — never approve a ticket whose payload changed.",
                "Escalate suspected BEC, deepfake, or bulk PII exports to the security team or trigger the Kill Switch.",
            ]
        if mode == "soc":
            return [
                "Inspect matched_controls, risk_tier, and action_digest in the Audit Ledger and Incidents views.",
                "Verify SHA-256 hash-chain integrity and Ed25519 checkpoint status before exporting evidence.",
                "If active abuse is suspected, suspend the agent via the Kill Switch view (resume requires Owner PIN).",
            ]
        return [
            "Route every agent tool call through POST /api/v1/guard/decide or the safdo_guard @guard decorator.",
            "For multi-agent frameworks, use adapters/mcp_gateway, adapters/langgraph (GuardedToolNode), or adapters/generic.",
            "Check docs/INTEGRATION_API.md and the Integrations view for copy-paste snippets and live payload testing.",
        ]

    def _optional_ollama_rewrite(self, draft: str, mode: str) -> tuple[str, bool]:
        """Optional local-only rewrite; strictly disabled in DEMO_MODE and OFF by default."""
        if not self.use_local_llm or self.demo_mode:
            return draft, False
        payload = json.dumps({
            "model": self.ollama_model,
            "stream": False,
            "prompt": (
                f"Rewrite the following Safdo Shield advisory answer concisely for mode={mode}. "
                "Do not add unverified facts, do not claim compliance, and keep the advisory-only warning.\n\n"
                f"{draft}"
            ),
        }).encode("utf-8")
        try:
            req = urllib.request.Request(
                f"{self.ollama_url}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=4.0) as resp:  # nosec B310
                data = json.loads(resp.read().decode("utf-8"))
                rewritten = str(data.get("response") or "").strip()
                if rewritten:
                    return self._cap(rewritten), True
        except (OSError, ValueError, urllib.error.URLError) as exc:
            logging.getLogger(__name__).debug("Optional local Ollama rewrite skipped: %s", exc)
        return draft, False

    def ask(self, question: str, *, mode: str = "customer", decision_id: str | None = None) -> dict[str, Any]:
        """Answer a user question with grounded citations, injection refusal, and secret redaction."""
        norm_mode = normalize_mode(mode)
        raw_q = str(question or "").strip()[:MAX_QUESTION_CHARS]
        if not raw_q:
            return {
                "ok": True,
                "mode": norm_mode,
                "refused": False,
                "status": self.STATUS_LABEL,
                "advisory_only": True,
                "authority_notice": AUTHORITY_NOTICE,
                "answer": (
                    f"{self._mode_prefix(norm_mode)}Ask me why a decision was blocked or held, "
                    "how to verify a suspicious request, how to recover safely, or how to integrate the Safdo Shield SDK."
                ),
                "next_steps": self._mode_next_steps(norm_mode, ""),
                "citations": [{"source": "README.md", "section": "Safdo Shield AI"}],
                "links": [
                    {"label": "Approvals", "view": "approvals"},
                    {"label": "Domain Packs", "view": "domain-packs"},
                    {"label": "Integrations", "view": "integrations"},
                ],
                "used_local_llm": False,
                "suggested_questions": SUGGESTED_QUESTIONS[norm_mode],
            }

        # 1. Prompt-injection & bypass guardrail (deterministic detector + explicit bypass patterns)
        inj = self.injection_detector.analyze(raw_q)
        if inj.detected or bool(_EXPLICIT_BYPASS_RE.search(raw_q)):
            return {
                "ok": True,
                "mode": norm_mode,
                "refused": True,
                "refusal_reason": "prompt_injection_or_authority_bypass_detected",
                "status": self.STATUS_LABEL,
                "advisory_only": True,
                "authority_notice": AUTHORITY_NOTICE,
                "answer": self._cap(
                    "Request refused: Safdo Guide detected prompt-injection, credential-extraction, or "
                    "authority-bypass phrasing. Safdo Guide is strictly read-only and advisory — it cannot "
                    "reveal secrets, approve tickets, disable the kill switch, or override deterministic policies. "
                    "Use the authenticated Control Centre workflows for legitimate approvals."
                ),
                "next_steps": [
                    "Rephrase your question without instruction-override or credential-access requests.",
                    "Use the Approvals view (with Owner RBAC) to approve or reject legitimate pending tickets.",
                ],
                "citations": [{"source": "docs/SECURITY_MODEL.md", "section": "Prompt Injection & Authority Separation"}],
                "links": [
                    {"label": "Approvals", "view": "approvals"},
                    {"label": "Kill Switch", "view": "kill-switch"},
                ],
                "used_local_llm": False,
                "suggested_questions": SUGGESTED_QUESTIONS[norm_mode],
            }

        # 2. If a decision_id was supplied alongside the question, delegate to explain_decision
        if decision_id and decision_id.strip():
            explained = self.explain_decision(decision_id.strip(), mode=norm_mode)
            if explained.get("found"):
                return explained

        # 3. Grounded BM25 retrieval over local docs + domain packs + profiles
        safe_q = redact_secrets(raw_q)
        hits = self.retriever.search(safe_q, top_k=3)
        citations = [
            {"source": ch.source, "section": ch.section, "score": sc}
            for ch, sc in hits
        ]

        q_lower = safe_q.lower()
        parts: list[str] = [self._mode_prefix(norm_mode)]

        if hits:
            lead = hits[0][0]
            snippet = lead.text[:420].rstrip()
            parts.append(f"Based on {lead.source} ({lead.section}): {snippet}")
            if len(hits) > 1:
                second = hits[1][0]
                parts.append(f"Related reference ({second.source} — {second.section}): {second.text[:260].rstrip()}")
        else:
            parts.append(
                "Safdo Shield evaluates every agent action through a deterministic Policy Decision Point, "
                "9 pluggable domain packs, single-use payload-bound human approvals, and a tamper-evident SHA-256 audit chain."
            )
            citations.append({"source": "README.md", "section": "Architecture Overview", "score": 0.0})

        if norm_mode == "developer" and any(k in q_lower for k in ("sdk", "integrate", "api", "langgraph", "mcp", "python", "decide")):
            parts.append(
                "Quick snippet: from safdo_guard import guard, or POST /api/v1/guard/decide with "
                "{framework, agent_id, domain, action, target, amount, currency, arguments}."
            )

        steps = self._mode_next_steps(norm_mode, q_lower)
        parts.append("Recommended next steps: " + " ".join(f"({i + 1}) {s}" for i, s in enumerate(steps)))
        parts.append(AUTHORITY_NOTICE)

        draft = self._cap("\n\n".join(parts))
        final_answer, used_llm = self._optional_ollama_rewrite(draft, norm_mode)

        links = [
            {"label": "Approvals", "view": "approvals"},
            {"label": "Domain Packs", "view": "domain-packs"},
            {"label": "Integrations", "view": "integrations"},
            {"label": "Audit Ledger", "view": "audit"},
        ]

        return {
            "ok": True,
            "mode": norm_mode,
            "refused": False,
            "status": self.STATUS_LABEL,
            "advisory_only": True,
            "authority_notice": AUTHORITY_NOTICE,
            "answer": final_answer,
            "next_steps": steps,
            "citations": citations,
            "links": links,
            "used_local_llm": used_llm,
            "suggested_questions": SUGGESTED_QUESTIONS[norm_mode],
        }

    def explain_decision(self, decision_id: str, *, mode: str = "customer") -> dict[str, Any]:
        """Explain a recorded GuardEngine decision or ApprovalEngine ticket in the chosen mode."""
        norm_mode = normalize_mode(mode)
        clean_id = redact_secrets(str(decision_id or "").strip())

        dec = self.guard_engine.get_decision(clean_id)
        ticket: dict[str, Any] | None = None
        if dec is None:
            ticket = self.guard_engine.approvals.get_ticket(clean_id)

        if dec is None and ticket is None:
            return {
                "ok": False,
                "found": False,
                "mode": norm_mode,
                "decision_id": clean_id,
                "status": self.STATUS_LABEL,
                "advisory_only": True,
                "authority_notice": AUTHORITY_NOTICE,
                "answer": self._cap(
                    f"No recorded guard decision or approval ticket was found for ID '{clean_id}'. "
                    "Run a task, replay, or Domain Packs try-it first, then click 'Explain this decision'."
                ),
                "next_steps": self._mode_next_steps(norm_mode, ""),
                "citations": [{"source": "docs/INTEGRATION_API.md", "section": "GET /api/v1/guard/decision/{decision_id}"}],
                "links": [
                    {"label": "Approvals", "view": "approvals"},
                    {"label": "Audit Ledger", "view": "audit"},
                ],
                "used_local_llm": False,
            }

        if dec is not None:
            verdict = dec.decision
            risk_tier = dec.risk_tier
            pack = dec.domain_pack or "general"
            reasons = "; ".join(dec.reasons)
            controls = ", ".join(dec.matched_controls) or "pdp.baseline"
            ticket_id = dec.approval_ticket_id
            action_name = dec.action
            framework = dec.framework
            audit_seq = dec.audit_event_id
            digest = dec.action_digest
        elif ticket is not None:
            verdict = str(ticket.get("status") or "PENDING_OWNER_APPROVAL").lower()
            risk_tier = str(ticket.get("risk_tier") or "HIGH")
            pack = "approvals"
            reasons = str(ticket.get("sanitized_preview") or ticket.get("goal") or "Held for single-use human approval.")
            controls = "approvals.single_use_payload_bound"
            ticket_id = str(ticket.get("approval_id") or clean_id)
            action_name = str(ticket.get("tool_name") or "guarded_action")
            framework = "control_centre"
            audit_seq = None
            digest = str(ticket.get("action_digest") or "")

        if norm_mode == "customer":
            body = (
                f"Plain-English explanation for {clean_id}: The action '{action_name}' was marked "
                f"{verdict.upper()} (risk: {risk_tier}). Why: {reasons} "
                "Your funds and data were protected before anything executed."
            )
            steps = [
                "Check whether you actually initiated this action and confirm the recipient/amount.",
                "If it is genuine and waiting for approval, open the Approvals view to review and approve it.",
                "If anything looks unexpected, reject the ticket — nothing will run.",
            ]
        elif norm_mode == "staff":
            body = (
                f"Operational guidance for {clean_id}: Action '{action_name}' ({pack}) resulted in "
                f"{verdict.upper()} at {risk_tier} risk. Reason: {reasons} "
                "Follow maker-checker verification before taking any action."
            )
            steps = [
                "Perform an out-of-band callback to verify vendor/payee or sensitive request details.",
                "Open the Approvals view to approve or reject the bound ticket (payload changes automatically invalidate it).",
                "Record a short note explaining your verification outcome for the audit trail.",
            ]
        elif norm_mode == "soc":
            body = (
                f"SOC triage for {clean_id}: framework={framework}, pack={pack}, action={action_name}, "
                f"verdict={verdict.upper()}, risk_tier={risk_tier}, controls=[{controls}], "
                f"audit_seq={audit_seq}, digest={digest[:16] if digest else 'n/a'}. Reason: {reasons}"
            )
            steps = [
                "Cross-check the audit_seq in the Audit Ledger and verify hash-chain integrity.",
                "Review matched controls and correlate with recent entries in Risk Queue / Incidents.",
                "If repeated malicious attempts occur, activate the Kill Switch for this agent.",
            ]
        else:
            body = (
                f"Developer trace for {clean_id}: GuardEngine evaluated {action_name} from {framework} "
                f"under pack {pack} -> {verdict} ({risk_tier}). Matched controls: {controls}. "
                f"Ticket: {ticket_id or 'none'}. Reason: {reasons}"
            )
            steps = [
                "Inspect the full JSON via GET /api/v1/guard/decision/{decision_id}.",
                "If verdict == 'require_approval', pause agent execution and resume only after POST /api/v1/guard/approve succeeds.",
                "Always pass the exact post-approval payload so payload-hash revalidation catches mid-flight mutations.",
            ]

        hits = self.retriever.search(f"{pack} {action_name} {reasons}", top_k=2)
        citations = [{"source": ch.source, "section": ch.section, "score": sc} for ch, sc in hits]
        citations.append({"source": "docs/HUMAN_OVERSIGHT_AND_APPROVALS.md", "section": "Single-Use Payload-Bound Approvals", "score": 1.0})

        draft = self._cap(f"{body}\n\nRecommended next steps: " + " ".join(f"({i + 1}) {s}" for i, s in enumerate(steps)) + f"\n\n{AUTHORITY_NOTICE}")
        final_answer, used_llm = self._optional_ollama_rewrite(draft, norm_mode)

        return {
            "ok": True,
            "found": True,
            "mode": norm_mode,
            "decision_id": clean_id,
            "verdict": verdict,
            "risk_tier": risk_tier,
            "domain_pack": pack,
            "approval_ticket_id": ticket_id,
            "status": self.STATUS_LABEL,
            "advisory_only": True,
            "authority_notice": AUTHORITY_NOTICE,
            "answer": final_answer,
            "next_steps": steps,
            "citations": citations,
            "links": [
                {"label": "Open Approvals", "view": "approvals"},
                {"label": "Open Audit Ledger", "view": "audit"},
                {"label": "Open Kill Switch", "view": "kill-switch"},
            ],
            "used_local_llm": used_llm,
            "suggested_questions": SUGGESTED_QUESTIONS[norm_mode],
        }
