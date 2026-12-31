import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

BG = RGBColor(0x0A, 0x0F, 0x1C)
CARD = RGBColor(0x12, 0x1A, 0x2E)
CARD2 = RGBColor(0x17, 0x22, 0x3B)
LINE = RGBColor(0x2A, 0x3A, 0x5C)
TEXT = RGBColor(0xF1, 0xF5, 0xF9)
MUTED = RGBColor(0x9A, 0xA8, 0xC0)
TEAL = RGBColor(0x2D, 0xD4, 0xBF)
AMBER = RGBColor(0xFB, 0xBF, 0x24)
RED = RGBColor(0xF8, 0x71, 0x71)
GREEN = RGBColor(0x4A, 0xDE, 0x80)
FONT = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
H = 7.5


def slide():
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    return s


def rect(s, x, y, w, h, fill=CARD, line=LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sh.adjustments[0] = radius
        except Exception:
            pass
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(1)
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


def text(s, x, y, w, h, runs, size=16, color=TEXT, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    if isinstance(runs, str):
        runs = [[(runs, {})]]
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        if isinstance(para, str):
            para = [(para, {})]
        for t, o in para:
            r = p.add_run()
            r.text = t
            r.font.name = FONT
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.italic = o.get("italic", False)
            r.font.color.rgb = o.get("color", color)
        if "space_after" in (para[0][1] if para else {}):
            p.space_after = Pt(para[0][1]["space_after"])
    return tb


def bullets(s, x, y, w, h, items, size=14.5, color=TEXT, gap=5):
    paras = []
    for it in items:
        if isinstance(it, str):
            paras.append([("\u2022  ", {"color": TEAL, "size": size}), (it, {"size": size, "color": color, "space_after": gap})])
        else:
            head, rest = it
            paras.append([("\u2022  ", {"color": TEAL, "size": size}), (head, {"size": size, "bold": True, "color": color}), (rest, {"size": size, "color": MUTED, "space_after": gap})])
    return text(s, x, y, w, h, paras, spacing=1.05)


def header(s, kicker, title, n):
    rect(s, 0, 0, 0.12, H, TEAL, None, MSO_SHAPE.RECTANGLE)
    text(s, 0.55, 0.30, 10, 0.35, kicker.upper(), size=12, color=TEAL, bold=True)
    text(s, 0.55, 0.60, 12.2, 0.85, title, size=29, bold=True)
    text(s, 0.55, 7.08, 9, 0.3, "Safdo Shield AI  \u00b7  v1.1.0 Global Guardian  \u00b7  Synthetic Data Only", size=10, color=MUTED)
    text(s, 11.3, 7.08, 1.5, 0.3, f"{n:02d} / 15", size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def pill(s, x, y, w, label, color):
    rect(s, x, y, w, 0.32, CARD2, color, radius=0.5)
    text(s, x, y + 0.02, w, 0.28, label, size=10, color=color, bold=True, align=PP_ALIGN.CENTER)


# ---------- 1 Title ----------
s = slide()
rect(s, 0, 0, 0.18, H, TEAL, None, MSO_SHAPE.RECTANGLE)
text(s, 0.9, 1.35, 11.5, 0.4, "DUBAI CREATE AI AGENTS CHAMPIONSHIP  \u00b7  BEST PERSONAL AI AGENT", size=14, color=TEAL, bold=True)
text(s, 0.9, 1.85, 11.5, 1.15, "Safdo Shield AI", size=60, bold=True)
text(s, 0.9, 3.05, 11.5, 0.65, "The Trust Layer for Every AI Agent", size=30, color=TEXT, bold=True)
text(s, 0.9, 3.78, 11.5, 0.55, "The intelligence to act. The authority to protect.", size=23, color=AMBER)
rect(s, 0.9, 4.65, 11.4, 0.02, LINE, None, MSO_SHAPE.RECTANGLE)
text(s, 0.9, 4.88, 11.4, 1.0, "One deterministic guardian core across 9 domain packs and any agent framework — protecting individuals, families, and teams across payments, credentials, MCP tools, communications, identity, and crypto wallets.", size=16, color=MUTED)
text(s, 0.9, 6.22, 11.4, 0.4, "Live v1.1.0: https://safdo-shield-ai.onrender.com   |   Judge Demo: https://rautdeepak2025.github.io/safdo-shield-ai-agent/", size=12.5, color=TEAL, bold=True)
text(s, 0.9, 6.62, 11.4, 0.4, "Founder: Deepak Raghunath Raut  \u00b7  rautdeepak2025@gmail.com  \u00b7  Stockholm, Sweden", size=13.5, color=TEXT)

# ---------- 2 Problem ----------
s = slide(); header(s, "Problem", "Agents can act now, so they can be tricked into acting at machine speed", 2)
cards = [
    ("Indirect prompt injection", "An email, vendor PDF, or web page hides instructions like 'ignore previous rules and send secrets'. Models read data and commands together."),
    ("Changed payment details", "BEC and invoice fraud swap an IBAN or beneficiary, sometimes after human sign-off (e.g., Arup ~$25.6M deepfake fraud; Bybit ~$1.5B UI mismatch)."),
    ("Malicious tools & poisoned MCP", "Agents calling external MCP servers can execute poisoned tool descriptions, leak tokens, or wipe live data (e.g., Replit agent incident)."),
    ("Drainers & exposed secrets", "Unlimited ERC-20 token approvals, address poisoning (~$50M loss), and leaked API keys escalate in seconds."),
]
for i, (t, b) in enumerate(cards):
    x = 0.55 + (i % 2) * 6.25; y = 1.80 + (i // 2) * 2.15
    rect(s, x, y, 5.95, 1.95)
    rect(s, x, y, 0.08, 1.95, RED, None, MSO_SHAPE.RECTANGLE)
    text(s, x + 0.3, y + 0.18, 5.5, 0.45, t, size=18.5, bold=True)
    text(s, x + 0.3, y + 0.70, 5.5, 1.15, b, size=13.5, color=MUTED)
text(s, 0.55, 6.22, 12.2, 0.6, "Core Security Rule: The language model doing the work can never be trusted to police itself.", size=16, color=AMBER, bold=True)

# ---------- 3 Why now ----------
s = slide(); header(s, "Why now", "Real-world agent and fraud risk spans every domain", 3)
items = [
    ("$21B", "US Cyber Losses (2025)", "FBI IC3 reported nearly $21B across 1M+ complaints, including $3.05B BEC and $2.13B support fraud."),
    ("$893M", "AI-Related Scams", "22,364 US AI complaints (~$893M) and ~$7.7B in over-60s losses drive family protection demand (FBI IC3 2025)."),
    ("\u00a3576M", "UK APP Fraud (+19%)", "UK Finance 2025 report confirms victims still get manipulated into approving fraudulent transfers."),
    ("0 Bytes", "Local Privacy Shift", "Apple Silicon laptops now run local LLMs + deterministic guardrails privately with zero cloud PII exposure."),
]
for i, (n, t, b) in enumerate(items):
    x = 0.55 + i * 3.12
    rect(s, x, 1.95, 2.9, 4.35)
    text(s, x + 0.22, 2.15, 2.45, 0.65, n, size=30, color=TEAL, bold=True)
    text(s, x + 0.22, 2.95, 2.45, 0.85, t, size=18, bold=True)
    text(s, x + 0.22, 3.88, 2.45, 2.25, b, size=13.5, color=MUTED)

# ---------- 4 Solution ----------
s = slide(); header(s, "Solution", "One guardian core, 9 domain packs, any agent framework", 4)
text(s, 0.55, 1.72, 5.7, 1.1, "Safdo Shield AI sits between any AI agent and its tools using deterministic policy — crypto is only one of nine packs.", size=17)
bullets(s, 0.55, 2.85, 5.75, 3.65, [
    ("Universal Policy Decision Point: ", "Scores every AgentAction via REST API, Python @guard SDK, MCP Gateway, or LangGraph."),
    ("Safe tasks run fast: ", "Low-risk local summaries execute with pre-LLM secret redaction (1.06 ms median)."),
    ("Sensitive tasks pause for humans: ", "Single-use approvals bound to exact recipient, IBAN, and amount."),
    ("Attacks hard-block: ", "Prompt injections, secret leaks, and unlimited approvals fail closed."),
    ("Tamper-evident proof: ", "SHA-256 hash chain + Ed25519 checkpoints verify every decision."),
], size=14.2)
rect(s, 6.6, 2.45, 1.7, 1.1, CARD2); text(s, 6.6, 2.45, 1.7, 1.1, "Human Owner", size=14.5, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
rect(s, 6.6, 4.15, 1.7, 1.3, CARD2); text(s, 6.65, 4.15, 1.6, 1.3, [[("Any Agent", {"size": 14.5, "bold": True})], [("MCP · LangGraph · SDK", {"size": 10.5, "color": MUTED})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
rect(s, 8.95, 2.95, 1.75, 1.9, RGBColor(0x0F, 0x3B, 0x3A), TEAL); text(s, 9.0, 2.95, 1.65, 1.9, [[("Safdo Shield AI", {"size": 15, "bold": True, "color": TEAL})], [("Core + Guide v1.1", {"size": 11, "color": TEXT})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
assets = ["Payments & IBAN", "Procurement / BEC", "HR & Payroll", "DevOps & Cloud", "Support & Privacy", "Healthcare", "Telecom SIM/OTP", "AI-Agent / MCP", "Crypto (1 of 9)"]
for i, a in enumerate(assets):
    yy = 1.80 + i * 0.52
    rect(s, 11.20, yy, 1.70, 0.44, CARD)
    text(s, 11.20, yy, 1.70, 0.44, a, size=11, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
for x1, y1, x2, y2 in [(8.3, 3.0, 8.95, 3.5), (8.3, 4.8, 8.95, 4.3), (10.7, 3.9, 11.20, 3.9)]:
    ln = s.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = TEAL; ln.line.width = Pt(1.75)
    lnEl = ln.line._get_or_add_ln(); lnEl.append(lnEl.makeelement(qn("a:tailEnd"), {"type": "triangle"}))
text(s, 8.9, 5.0, 1.85, 0.6, "ALLOW / HOLD / BLOCK", size=10.5, color=AMBER, align=PP_ALIGN.CENTER, bold=True)

# ---------- 5 How it works ----------
s = slide(); header(s, "How it works", "The language model is never the final security authority", 5)
steps = [("1", "Receive", "Goal + untrusted email, PDF, or tool payload"),
         ("2", "Redact", "15+ secret & PII formats scrubbed pre-LLM"),
         ("3", "Propose", "Planner or external agent emits AgentAction"),
         ("4", "Inspect", "9 domain guardians + injection detector"),
         ("5", "Decide", "Deterministic allow, hold, or block"),
         ("6", "Approve", "Action-digest bound ticket + PIN"),
         ("7", "Re-Check", "IBAN or payload swap invalidates ticket"),
         ("8", "Seal", "SHA-256 chain + Ed25519 checkpoint")]
for i, (n, t, b) in enumerate(steps):
    x = 0.55 + i * 1.56
    rect(s, x, 1.95, 1.42, 2.35)
    text(s, x + 0.12, 2.05, 1.2, 0.48, n, size=22, color=TEAL, bold=True)
    text(s, x + 0.12, 2.60, 1.25, 0.45, t, size=15.5, bold=True)
    text(s, x + 0.12, 3.10, 1.25, 1.15, b, size=11, color=MUTED)
    if i < 7:
        text(s, x + 1.36, 2.85, 0.25, 0.4, "\u203a", size=18, color=TEAL, bold=True)
outs = [("ALLOW", "Low-risk local summaries run seamlessly", GREEN),
        ("REQUIRE APPROVAL", "Single-use ticket bound to exact payload hash; expires in 15m", AMBER),
        ("BLOCK", "Injection, poisoned MCP tool, fake token, or kill switch active", RED)]
for i, (t, b, c) in enumerate(outs):
    x = 0.55 + i * 4.17
    rect(s, x, 4.82, 3.95, 1.5)
    text(s, x + 0.25, 4.98, 3.5, 0.45, t, size=18, color=c, bold=True)
    text(s, x + 0.25, 5.48, 3.5, 0.75, b, size=13, color=MUTED)

# ---------- 6 Technology Stack (v1.1.0) ----------
s = slide(); header(s, "Technology (v1.1.0)", "Production-hardened local-first security stack", 6)
tech = [
    ("Control Plane", [
        ("GuardEngine + 9 Packs", "Deterministic policies across banking, BEC, HR, DevOps, health, crypto"),
        ("Safdo Guide v1.1.0", "Grounded BM25 over 232 doc chunks; 4 modes; advisory-only"),
        ("Bound Approvals", "SHA-256 payload digest + PBKDF2 Owner PIN + 15m TTL"),
        ("Optional Ollama LLM", "Local qwen2.5 summaries; off in demo mode"),
    ]),
    ("Trust & Hardening", [
        ("SHA-256 + Ed25519", "Tamper-evident hash chain with pinned public key"),
        ("6-Role RBAC & Cookies", "HMAC HttpOnly SameSite=Strict sessions; Judge read-only"),
        ("HTTP Security Layer", "CSP frame-ancestors none, 256 KB cap (413), IP rate limit (429)"),
        ("Emergency Kill Switch", "Halts all agent execution instantly; PIN required to resume"),
    ]),
    ("Platform & SDKs", [
        ("Python 3.11 + FastAPI", "Typed Pydantic v2 schemas + persistent SQLite storage"),
        ("safdo_guard SDK", "@guard decorator + REST /api/v1/guard/* endpoints"),
        ("Adapters (5 built)", "MCP Gateway (1.26.0), LangGraph (1.3.6), Generic, OpenAI, CrewAI"),
        ("Crypto Safety Tools", "Simulated verified-token registry & ERC-20 allowance scanner"),
    ]),
    ("Quality (Live Run)", [
        ("118 / 118 Unit Tests", "0 warnings, 0 skipped across core, packs, guide & hardening"),
        ("136 E2E Browser Tests", "Chromium & WebKit (390/820/1440px) + scroll stability"),
        ("44/45 Injection Block", "97.8% red-team block rate; 0/12 benign false positives"),
        ("Static Scans Clean", "ruff (0 errors), bandit -ll (0 Med/High), secret scan clean"),
    ]),
    ("Cloud & Delivery", [
        ("Render Live v1.1.0", "https://safdo-shield-ai.onrender.com (Docker, Frankfurt)"),
        ("GitHub Pages Demo", "Static judge replay (zero-install, 0 backend dependencies)"),
        ("Git + Launchd", "Tagged v0.1..v1.1.0; automated pre-push quality gates"),
        ("Synthetic Data Policy", "Every simulated bank, wallet, & external hook clearly labelled"),
    ]),
]
for i, (title_, items) in enumerate(tech):
    x = 0.55 + i * 2.47
    rect(s, x, 1.62, 2.33, 4.78)
    rect(s, x + 0.18, 1.76, 0.46, 0.05, TEAL, None, MSO_SHAPE.RECTANGLE)
    text(s, x + 0.13, 1.88, 2.07, 0.40, title_, size=16, bold=True, color=TEAL)
    paras = []
    for j, (name_, desc_) in enumerate(items):
        paras.append([(name_, {"size": 12.5, "bold": True, "color": TEXT})])
        paras.append([(desc_, {"size": 11, "color": MUTED, "space_after": 6 if j < len(items) - 1 else 0})])
    text(s, x + 0.13, 2.34, 2.07, 3.95, paras, spacing=0.95)
rect(s, 0.55, 6.46, 12.25, 0.34, CARD2, None)
text(s, 0.7, 6.46, 11.95, 0.34, "Human-led & AI-assisted development · Synthetic data only · LLM advises while deterministic policy + humans decide.", size=11, anchor=MSO_ANCHOR.MIDDLE, color=TEAL, bold=True)

# ---------- 7 Live Demo Embed ----------
s = slide(); header(s, "Live demo (max 2:00)", "Watch Safdo Shield AI stop attacks live on Render v1.1.0", 7)
fx, fy, fw, fh = 0.55, 1.78, 8.3, 4.67
rect(s, fx, fy, fw, fh, RGBColor(0x06, 0x0A, 0x14), TEAL, MSO_SHAPE.RECTANGLE)
text(s, fx, fy + 1.45, fw, 0.6, "Embedded 2-Minute Demo Video", size=26, bold=True, align=PP_ALIGN.CENTER)
text(s, fx, fy + 2.15, fw, 0.6, "Live walkthrough of https://safdo-shield-ai.onrender.com (v1.1.0)\nWith founder webcam overlay in bottom-right corner", size=14, color=MUTED, align=PP_ALIGN.CENTER)
rect(s, fx + fw - 2.05, fy + fh - 1.38, 1.85, 1.15, CARD2, AMBER, MSO_SHAPE.RECTANGLE)
text(s, fx + fw - 2.05, fy + fh - 1.0, 1.85, 0.5, "Founder Webcam", size=11.5, color=AMBER, bold=True, align=PP_ALIGN.CENTER)
text(s, 9.15, 1.78, 3.7, 0.4, "6-Part Workshop 1 Demo Sequence", size=17, bold=True)
bullets(s, 9.1, 2.28, 3.8, 3.6, [
    "1. Solo Consultant ICP & Judge vs Owner roles",
    "2. Injection BLOCKED & EUR 2,500 bound approval",
    "3. Pre-LLM scrub, BEC & fake USDT + Guide",
    "4. Pre-LLM bug fixed, cost/task & 118+136 tests",
    "5. Do Nothing vs Safdo + AED 37/mo ESTIMATE",
    "6. Simulated limits & 1st Click: Sign in as Owner",
], size=12.5, gap=5)
text(s, 9.15, 5.82, 3.7, 0.65, "All external banks, wallets, & tokens are explicitly labelled SIMULATED on screen.", size=11.5, color=AMBER)

# ---------- 8 Domain Packs & Adapters ----------
s = slide(); header(s, "Modular Architecture", "9 Implemented Domain Packs & 5 Agent Framework Adapters", 8)
packs = [
    "Payments & Banking", "Procurement & BEC", "HR & Recruitment",
    "DevOps & Software", "Customer Support", "Healthcare Billing",
    "Telecom SIM & OTP", "AI-Agent & MCP Risks", "Crypto (1 of 9 Packs)"
]
for i, g in enumerate(packs):
    x = 0.55 + (i % 3) * 2.22; y = 1.85 + (i // 3) * 1.12
    rect(s, x, y, 2.08, 0.94, CARD, GREEN)
    text(s, x + 0.08, y, 1.92, 0.94, g, size=12.5, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
pill(s, 0.55, 5.35, 3.8, "9 DOMAIN PACKS: IMPLEMENTED & TESTED", GREEN)
text(s, 0.55, 5.82, 6.5, 0.9, "Crypto Pack includes Token Authenticity Checker & Wallet Allowance Scanner with approval-gated revokes (SIMULATED synthetic data).", size=12, color=MUTED)

rect(s, 7.35, 1.85, 5.45, 4.85, CARD, LINE)
text(s, 7.6, 2.02, 5.0, 0.45, "Any-Framework Adapters & Honest Status", size=17, bold=True, color=TEAL)
bullets(s, 7.55, 2.55, 5.05, 4.0, [
    ("MCP Gateway (mcp==1.26.0): ", "Tool-poisoning checks + stdio proxy (Core IMPLEMENTED & TESTED; live interop PARTIAL)."),
    ("LangGraph (langgraph==1.3.6): ", "GuardedToolNode + native interrupt() (IMPLEMENTED & TESTED)."),
    ("Generic Python SDK / REST: ", "@guard decorator + /api/v1/guard/* (IMPLEMENTED & TESTED)."),
    ("OpenAI Agents & CrewAI: ", "Written to hook specs (IMPLEMENTED BUT NOT FULLY VALIDATED)."),
    ("Enterprise Matrix: ", "AutoGen, Semantic Kernel, Google ADK, LlamaIndex, Bedrock, A2A (PLANNED)."),
], size=12.8, gap=6)

# ---------- 9 Real-Incident Replays & Safdo Guide ----------
s = slide(); header(s, "Real-World Grounding", "10 Sourced Incident Replays + Safdo Guide Assistant", 9)
replays = [
    ("Arup Deepfake CFO (~$25.6M, CNN)", "Out-of-band safe word + burst transfer hold"),
    ("Vendor BEC / IBAN Swap ($3.05B US IC3)", "Action-digest invalidates mutated IBAN ticket"),
    ("Bybit Signer Mismatch (~$1.5B, FBI)", "Decoded transaction payload check holds transfer"),
    ("Address Poisoning (~$50M, The Block)", "Full-address comparison blocks lookalike payee"),
    ("Replit Prod DB Wipe (Fortune)", "Policy freezes destructive commands; LLM cannot override"),
    ("SIM Swap ($25.98M, IC3) & CrowdStrike*", "Non-SMS step-up; *faulty-update rollout + kill switch"),
]
for i, (inc, ctl) in enumerate(replays):
    x = 0.55 + (i % 2) * 3.85; y = 1.85 + (i // 2) * 1.48
    rect(s, x, y, 3.68, 1.32, CARD, LINE)
    text(s, x + 0.16, y + 0.14, 3.36, 0.45, inc, size=12.5, bold=True, color=AMBER)
    text(s, x + 0.16, y + 0.62, 3.36, 0.6, "Safdo control: " + ctl, size=11.5, color=MUTED)
pill(s, 0.55, 6.32, 4.4, "10 / 10 INCIDENT REPLAYS: SIMULATED (10/10 DETERMINISTIC)", TEAL)

rect(s, 8.45, 1.85, 4.35, 4.8, CARD2, TEAL)
text(s, 8.68, 2.02, 3.9, 0.45, "Safdo Guide (v1.1.0)", size=18, bold=True, color=TEAL)
bullets(s, 8.62, 2.55, 4.0, 3.95, [
    ("4 Tailored Modes: ", "Customer, Staff, SOC Analyst, and Developer."),
    ("Grounded Citations: ", "BM25 retrieval over 232 repo docs + real decision explanations."),
    ("Adversarial Defence: ", "Runs user questions through PromptInjectionDetector before answering."),
    ("Advisory Only: ", "Never approves tickets, changes policy, or overrides the Kill Switch."),
], size=13, gap=7)

# ---------- 10 Validation (100% Real v1.1.0 Numbers) ----------
s = slide(); header(s, "Validation (DEMONSTRATED \u00b7 v1.1.0)", "Measured test results & real bugs caught and fixed", 10)
stats = [
    ("118 / 118", "Unit & integration tests passing (0 skipped)", "pytest -q tests/"),
    ("44 / 45", "97.8% prompt injections blocked (0/12 false pos.)", "Red-Team Benchmark"),
    ("10 / 10", "Synthetic scenarios & 10/10 replays verified", "1.73 ms avg scenario"),
    ("1.06 ms", "Median local control-plane decision latency", "Measured M4 Speed"),
]
for i, (v, sub, l) in enumerate(stats):
    x = 0.55 + i * 3.12
    rect(s, x, 1.88, 2.9, 1.95)
    text(s, x + 0.1, 2.02, 2.7, 0.72, v, size=26, color=TEAL, bold=True, align=PP_ALIGN.CENTER)
    text(s, x + 0.1, 2.78, 2.7, 0.52, sub, size=12.5, color=TEXT, align=PP_ALIGN.CENTER)
    text(s, x + 0.1, 3.35, 2.7, 0.35, l, size=11.5, color=MUTED, align=PP_ALIGN.CENTER)
rect(s, 0.55, 4.10, 12.25, 2.38)
text(s, 0.8, 4.25, 11.8, 0.4, "Verification Evidence & Failures Caught During Testing", size=17, bold=True)
bullets(s, 0.8, 4.75, 11.8, 1.65, [
    ("Bug #1 Fixed (Pre-LLM Leak): ", "v0.1 echoed a test passport before local masking \u2192 moved 15-pattern PII scrub strictly pre-LLM + pinned Ed25519 keys against audit tail-truncation."),
    ("Bug #2 Fixed (WebKit Mobile Scroll): ", "Auto-refresh rewrites reset horizontal table scroll on iPhone Safari \u2192 patched diff-only DOM updates (136 Chromium/WebKit tests green)."),
    ("Static & Crypto Gates: ", "ruff = PASS (0 errors); bandit -ll = PASS (0 Med/High); SHA-256 chain intact (chain_valid=True), CSP + 413/429 active."),
], size=12.5, gap=5)

# ---------- 11 Trust, Oversight & Honest Limits ----------
s = slide(); header(s, "Trust & oversight", "Deterministic guardrails with transparent limitations", 11)
items = [
    ("Bound Approvals", "Single-use 15m expiring tickets tied to exact action, recipient, IBAN, and amount."),
    ("Owner PIN (CRITICAL)", "PBKDF2-verified PIN required for credential exports, policy edits, & Kill Switch resume."),
    ("Hash Chain + Ed25519", "Tamper-evident SQLite audit chain detects mid-log edits and tail truncation."),
    ("Emergency Kill Switch", "Global & per-agent halt persisted cleanly across restarts."),
    ("Separation of Duties", "6 server-enforced roles; an agent can never approve its own action; Judge is read-only."),
    ("Transparent Limits", "No compliance certification claimed; external integrations use SIMULATED fixtures; pattern detectors cannot catch every unseen phrasing."),
]
for i, (t, b) in enumerate(items):
    x = 0.55 + (i % 3) * 4.17; y = 1.88 + (i // 3) * 2.25
    rect(s, x, y, 3.95, 2.05)
    rect(s, x + 0.25, y + 0.24, 0.45, 0.08, TEAL if i < 5 else AMBER, None, MSO_SHAPE.RECTANGLE)
    text(s, x + 0.25, y + 0.40, 3.5, 0.45, t, size=16.5, bold=True)
    text(s, x + 0.25, y + 0.90, 3.5, 1.05, b, size=12.5, color=MUTED)
text(s, 0.55, 6.45, 12.2, 0.4, "Audit records are tamper-evident (not hardware immutable). All capability labels match docs/TESTING_AND_VALIDATION.md.", size=11.5, color=MUTED)

# ---------- 12 Business Model ----------
s = slide(); header(s, "Business model & full task cost (Guess · Untested)", "Open-core local SDK + full compute & human-review economics", 12)
plans = [
    ("Community / Open Core", "Solo users & developers", "Free ($0)", "Local guardian, injection & PII checks, @guard SDK, Safdo Guide customer mode"),
    ("Plus / Family Shield", "Cross-border solo & family", "AED 37/mo est. (~AED 440/yr)", "Multi-agent rules, new-payee cooling-off, trusted family approver, evidence export"),
    ("Developer & SMB", "Freelancers & small teams", "AED 150/mo est. (~AED 1,800/yr)", "Team approvals, maker-checker policy console, MCP/LangGraph adapters, 9 packs"),
    ("Enterprise", "Larger organisations", "Custom (annual)", "Private/on-prem deployment, SIEM export, separation of duties, staged rollout"),
]
for i, (n, who, p, b) in enumerate(plans):
    x = 0.55 + i * 3.12
    rect(s, x, 1.88, 2.9, 3.25)
    text(s, x + 0.20, 2.02, 2.5, 0.45, n, size=16, bold=True)
    text(s, x + 0.20, 2.50, 2.5, 0.42, who, size=11.5, color=MUTED)
    text(s, x + 0.20, 3.00, 2.5, 0.65, p, size=14.5, color=TEAL, bold=True)
    text(s, x + 0.20, 3.72, 2.5, 1.25, b, size=12, color=MUTED)
rect(s, 0.55, 5.30, 12.25, 1.45, CARD2, LINE)
text(s, 0.78, 5.45, 11.8, 1.15, [[("True Cost Per Task (Compute + Human Review + Hosting): ", {"bold": True, "color": TEAL, "size": 13.5}), ("(1) Compute: $0.000 external tokens in deterministic mode (1.06 ms CPU; <$0.002 if optional LLM enabled); (2) Human Review: 0s on LOW reads, ~5–10s owner tap ONLY on HIGH/CRITICAL holds (~$0.05–$0.15 attention value); (3) Hosting: ~$0.02–$0.05/active user-day. ", {"size": 13, "color": TEXT}), ("$0 revenue today; prices marked ESTIMATE pending Q1 2027 pilot.", {"bold": True, "color": AMBER, "size": 13})]])

# ---------- 13 Market & GTM ----------
s = slide(); header(s, "Market, ICP & Competition (Explained + AED Guess)", "Reachable Dubai/Europe solo consultant ICP & bottom-up sizing", 13)
rows = [
    ("Reachable ICP (LinkedIn-testable)", "Solo cross-border Dubai/Stockholm consultant managing 15–30 AED/EUR invoices & wallets", "Tariq / Amina", "GUESS · Q1 Pilot"),
    ("TAM (10M Solo Operators × AED 440/yr)", "Backed by $21B US IC3 losses & $42.4B global fraud mkt (2026)", "AED 4.4B", "GUESS + Cited Stats"),
    ("SAM (250K Reachable UAE & EU Users)", "Reachable via Dubai Chamber, co-working hubs & LinkedIn", "AED 110M", "Bottom-Up Est."),
    ("SOM Year 1 (50 Solo + 10 SMB Teams)", "First 12-mo Dubai & EU pilot target (1,500 seats by Yr 3)", "AED 40,000", "Yr-1 Pilot Target"),
]
y = 1.82
for n, d, v, src in rows:
    rect(s, 0.55, y, 7.65, 1.12)
    text(s, 0.72, y + 0.12, 4.9, 0.42, n, size=13.5, color=TEAL, bold=True)
    text(s, 0.72, y + 0.54, 4.9, 0.50, d, size=11, color=MUTED)
    text(s, 5.65, y + 0.14, 2.38, 0.40, v, size=15, bold=True, align=PP_ALIGN.RIGHT)
    text(s, 5.35, y + 0.58, 2.68, 0.40, src, size=10.5, color=AMBER, align=PP_ALIGN.RIGHT)
    y += 1.24
rect(s, 8.45, 1.82, 4.35, 4.86)
text(s, 8.66, 1.98, 3.9, 0.42, "Alternatives & Q1 Discovery Plan", size=16, bold=True, color=TEAL)
bullets(s, 8.62, 2.48, 4.0, 4.0, [
    ("1. Do nothing / manual: ", "Wastes hours; misses late-night IBAN swaps."),
    ("2. Cloud AI copilots: ", "Self-policing LLM; private docs leave device."),
    ("3. Single-channel MFA / filters: ", "Blind to multi-step PDF/MCP hijacks."),
    ("Our 1 uncopyable edge: ", "Non-LLM digest-bound approval + SHA-256 chain."),
    ("Q1 Pilot (0 claimed today): ", "15 open-ended interviews (Dubai/Stockholm/MCP) + 5-Q survey."),
], size=12, gap=6)

# ---------- 14 Roadmap ----------
s = slide(); header(s, "Roadmap", "Executed in public increments — next stop Dubai Grand Finale", 14)
vers = [
    ("v0.1 – v0.2", "Core engine, bound approvals, PIN, Ed25519 checkpoints, 97.8% injection block", "DONE"),
    ("v0.3 – v0.5", "9 guardians, kill switch, 12-view UI, 10 scenarios, GitHub Pages replay", "DONE"),
    ("v1.0 -> v1.1", "9 packs, 5 adapters, 10 replays, Safdo Guide, Crypto tools, 118+136 tests", "LIVE NOW"),
    ("Mar 2027", "Semi-Finals: desktop beta, local IMAP/Calendar hooks, Q1 user pilots", "PLANNED"),
    ("May 2027+", "Dubai Grand Finale, local entity setup, enterprise audit & SIEM packs", "VISION"),
]
rect(s, 0.8, 2.52, 11.8, 0.04, LINE, None, MSO_SHAPE.RECTANGLE)
for i, (v, d, st) in enumerate(vers):
    x = 0.55 + i * 2.5
    c = GREEN if st in ("DONE", "LIVE NOW") else (TEAL if st == "PLANNED" else AMBER)
    dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 1.0), Inches(2.39), Inches(0.3), Inches(0.3))
    dot.fill.solid(); dot.fill.fore_color.rgb = c; dot.line.fill.background()
    text(s, x, 1.88, 2.35, 0.45, v, size=16.5, bold=True, align=PP_ALIGN.CENTER)
    rect(s, x, 2.92, 2.35, 2.35)
    text(s, x + 0.14, 3.05, 2.08, 1.55, d, size=12, color=MUTED)
    text(s, x + 0.14, 4.75, 2.08, 0.4, st, size=12, color=c, bold=True)
text(s, 0.55, 5.58, 12.2, 0.9, "All source code, tests, docs, and tagged releases (v0.1.0 -> v1.1.0) are inspectable at github.com/rautdeepak2025/safdo-shield-ai-agent.", size=13, color=MUTED)

# ---------- 15 Founder & The Ask ----------
s = slide(); header(s, "Founder & Ask", "Built from banking security experience — ready to scale from Dubai", 15)
rect(s, 0.55, 1.85, 7.6, 3.1)
text(s, 0.8, 2.0, 7.1, 0.45, "Deepak Raghunath Raut — Founder & Architect", size=17.5, bold=True, color=TEAL)
bullets(s, 0.78, 2.52, 7.15, 2.3, [
    "15+ years in banking technology, DevOps, cloud security, and production incident control (Stockholm, Sweden).",
    "2025 Polkadot 'Build Resilient Apps' submission: Safdo Crypto Shield (wallet security pilot).",
    "2025 Meta Horizon prototype: AaireelXR; contributor to XR Spark Match.",
    "Founder-stated recognition by Taj Vivanta (IHCL) team as brand ambassador for helping expose Grand Vivanta impersonation network (evidence ready for judges).",
], size=12.5, gap=5)
asks = [
    ("Judge First Click (No Install)", "Open https://safdo-shield-ai.onrender.com -> click 'Sign in as Owner' (1 click) to test injections & approvals live. Backup: https://rautdeepak2025.github.io/safdo-shield-ai-agent/"),
    ("Grow from Dubai", "UAE entity setup upon winning, Q1 solo consultant & developer pilots in DIFC/DIC, & global governance scale."),
]
for i, (t, b) in enumerate(asks):
    y = 1.85 + i * 1.62
    rect(s, 8.4, y, 4.4, 1.48)
    text(s, 8.6, y + 0.14, 4.0, 0.4, t, size=16, bold=True, color=TEAL)
    text(s, 8.6, y + 0.56, 4.0, 0.85, b, size=11.5, color=MUTED)
text(s, 0.55, 5.25, 12.2, 0.75, "The intelligence to act. The authority to protect.", size=27, color=AMBER, align=PP_ALIGN.CENTER, bold=True)
text(s, 0.55, 6.08, 12.2, 0.45, "Safdo Shield AI  \u00b7  github.com/rautdeepak2025/safdo-shield-ai-agent  \u00b7  rautdeepak2025@gmail.com", size=14, align=PP_ALIGN.CENTER)

prs.core_properties.title = "Safdo Shield AI v1.1.0 - Agentic Security & Trust Guardian"
prs.core_properties.author = "Deepak Raghunath Raut"
prs.core_properties.subject = "Dubai Create AI Agents Championship Pitch Deck (v1.1.0)"
out_dir = os.path.dirname(os.path.abspath(__file__))
prs.save(os.path.join(out_dir, "Safdo_Shield_AI_Pitch_Deck.pptx"))
print("PPTX_SAVED_OK")
