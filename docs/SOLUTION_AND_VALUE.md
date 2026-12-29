# Solution and Value

**Safdo Shield AI — Agentic Security & Trust Guardian**
*The intelligence to act. The authority to protect.*

## 1. The idea in one sentence

Safdo Shield AI is an independent guardian between AI agents and everything they can touch. It checks every proposed action with deterministic rules, lets safe actions through, asks the owner before sensitive ones, blocks attacks, and keeps a verifiable record.

## 2. What it protects

| Asset | Example risk | Guardian |
|---|---|---|
| Payments and bank transfers | IBAN or beneficiary changed, unusual amount, impersonated requester | Payments Guardian |
| Crypto wallets | Drainer approvals, unlimited allowances, suspicious contracts | Crypto Guardian (one plugin, not the focus) |
| Credentials and secrets | API keys, tokens or passwords sent out | Credential Guardian |
| MCP and tool calls | Over-permissioned or malicious tool, token forwarding, unexpected destination | MCP & Tool Guardian |
| Personal data | Personal data exposed or exported | Data & Privacy Guardian |
| Documents and email | Hidden instructions, unauthorised export | Document & Email Guardian |
| Devices | Login from an unknown device | Identity & Device Guardian |
| Cloud accounts | Leaked cloud access key | Cloud Account Guardian |
| Identity and permissions | Privilege escalation, agent approving its own request | Identity & Permissions Guardian |
| Agent behaviour | Loops, bursts, suspicious repeated actions | Behaviour Monitor and Kill Switch |

Status: the Credential Guardian module exists (IMPLEMENTED BUT NOT FULLY VALIDATED). The plugin interface and the other guardians are PLANNED for v0.3.

## 3. How it creates value

1. **Safe actions stay easy.** Low-risk local actions, such as summarising an inbox, run without interrupting the owner.
2. **Sensitive actions need a human.** Payments, external sends and shares pause for approval.
3. **Approval means something exact.** The approval is bound to the action, recipient and amount, so a change afterwards invalidates it. *(Recipient/IBAN binding: PLANNED for v0.2. Action-digest binding and single use: IMPLEMENTED AND TESTED.)*
4. **Critical actions need proof it is the owner.** A strong-auth PIN is required. *(PLANNED for v0.2.)*
5. **Attacks are blocked, not just flagged.** Detected injection and exfiltration attempts are blocked and recorded.
6. **The owner can verify later.** A hash-chained audit log with signed checkpoints shows what happened and whether records were changed.
7. **Private by design.** Local-first processing with Ollama keeps content on the owner's machine.

## 4. Core design principles

- **The LLM is never the final security authority.** The model can summarise and help explain, but allow, approve or block decisions come from deterministic policy.
- **Least authority.** An agent should never receive more authority than the task needs.
- **Fail closed.** Unknown tools, unknown profiles, expired approvals and changed actions lead to approval or block, never to silent execution.
- **Human accountability.** Sensitive actions are approved by a person, and critical ones with strong authentication.
- **Evidence.** Every decision is recorded in a tamper-evident log.
- **Honesty.** Simulated integrations are labelled; features are labelled by real status.

## 5. What makes it different

- One guardian across **all** asset types, instead of one tool per channel.
- **Independent** deterministic control plane, separate from the agent's model.
- **Bound approvals** that protect against changes after approval.
- **Verifiable evidence** with hash chains and signed checkpoints.
- **Local-first**, so the guardian can run without sending private content to a cloud service.
- A plugin model, so new asset types can be added without changing approvals or audit.

These are design differentiators. Comparative performance claims against other products are not made.

## 6. Proposed solution for the form (draft, within 200 words)

Safdo Shield AI is a guardian that sits between AI agents and the things they can touch: payments and bank transfers, credentials, MCP tools, personal data, documents, devices, cloud accounts, identity and crypto wallets. When an agent proposes an action, Safdo Shield AI checks it with deterministic policy rules. The language model can help summarise and explain, but it never makes the final security decision. Safe local actions go through. Sensitive actions, such as a payment or an external share, pause for human approval, and the approval is tied to the exact action, recipient and amount, so a later change cancels it. Critical actions need the owner's PIN. Detected attacks, such as hidden instructions in an invoice or an attempt to send out credentials, are blocked. Every decision is written to a hash-chained audit log with signed checkpoints, and an emergency kill switch can stop all agents. It is designed to run locally with Ollama, so private content stays on the owner's machine.
