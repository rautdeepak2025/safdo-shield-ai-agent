# Roadmap and Limitations

**Safdo Shield AI — Agentic Security & Trust Guardian**

## 1. Version plan to submission

| Version | Scope | Target | Status |
|---|---|---|---|
| Baseline (Sessions 1–2) | Deterministic policy, approval engine, hash-chained audit, credential redaction, demo UI | 29 Dec 2026 | Done; 12 tests passing at audit |
| **v0.2 Security hardening** | Local API token auth; mandatory pre-execution re-check; recipient and IBAN binding; synthetic owner PIN for CRITICAL; automatic signed checkpoints with pinned public key; paraphrase-robust injection detector; redaction gap fixes | 30–31 Dec 2026 | PLANNED |
| **v0.3 Guardian plugins** | Plugin interface, asset registry, control plane; payments, MCP/tools, data, documents, identity and devices, cloud, permissions, crypto guardians; behaviour monitor and kill switch | 31 Dec 2026 – 1 Jan 2027 | PLANNED |
| **v0.4 Control centre** | 12-view control centre backed by real app data; 10 scenarios | 2 Jan 2027 | PLANNED |
| **v0.5 Judge demo and rebrand** | Static no-install judge demo; rebrand to Safdo Shield AI across UI, docs and deck | 2–3 Jan 2027 | PLANNED |
| **v1.0 Submission candidate** | Full test run, scans, documentation, deck with embedded demo video, videos recorded by the founder | 3 Jan 2027 | PLANNED |
| Submission | Award Force submission by the founder | 3–4 Jan 2027 | — |

Publishing to GitHub happens one version at a time, after hours, and only when tests and scans pass.

## 2. After submission (planned)

- Keep the judge demo live until at least 29 January 2027 and ideally to the end of the championship.
- User feedback sessions.
- Real integrations behind the guardian interface (email, MCP gateways), each clearly scoped.
- External append-only storage for checkpoints.
- Signed installers for desktop use.
- Independent security review.

## 3. Known limitations (baseline, 29 December 2026)

| Limitation | Impact | Plan |
|---|---|---|
| Paraphrased injection can pass the baseline detector | Attack may not be blocked by detection | v0.2 paraphrase-robust detector; approval and kill switch as backstop |
| No authentication on the local API | Local or cross-site requests could approve actions | v0.2 token auth |
| Approval re-check optional; recipient not bound from context | Changed beneficiary might not invalidate approval | v0.2 |
| No strong-auth mechanism | CRITICAL approvals cannot be completed through the UI | v0.2 synthetic PIN |
| Checkpoints manual and stored with data | Tail truncation could be hidden | v0.2 automatic checkpoints, pinned key |
| Redaction misses some formats | Some secrets or personal data could remain | v0.2 |
| Execution is simulated | No real external action runs | Restricted synthetic executor; label SIMULATED |
| Most guardians not built | Coverage limited to credentials/PII and injection patterns | v0.3 |
| No kill switch | No emergency stop | v0.3 |
| Judge sandbox is a JavaScript re-implementation | Behaviour may differ from backend | v0.5 align and label |
| Old product names in code and deck | Inconsistent branding | v0.5 rebrand |

## 4. Limitations that will remain in v1.0

- Detection cannot guarantee catching every new attack phrasing.
- A fully compromised owner machine is outside the protection scope.
- Integrations with banks, wallets, cloud and identity providers remain simulated in the prototype.
- No independent certification or compliance assessment.
