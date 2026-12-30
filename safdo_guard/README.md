# \`safdo_guard\` — Python SDK for Safdo Shield AI

**Status:** \`IMPLEMENTED AND TESTED\`

Lightweight, zero-heavy-dependency Python SDK to guard any multi-agent tool function via REST or directly in-process.

## 10-Line Quickstart (In-Process Decorator)

\`\`\`python
from safdo_guard import ActionBlocked, ApprovalRequired, SafdoClient, guard

client = SafdoClient(in_process=True, db_path="local_guard.db")

@guard(domain="enterprise_procurement_bec", action="pay_vendor", client=client, agent_id="ap_agent")
def pay_vendor(vendor: str, amount: float, currency: str = "USD", vendor_bank_changed: bool = False):
    return f"Paid {amount} {currency} to {vendor}"

try:
    print(pay_vendor(vendor="Acme Supplies", amount=500.0))          # ALLOW
    print(pay_vendor(vendor="Acme Supplies", amount=25000.0))        # raises ApprovalRequired(ticket_id=...)
except ApprovalRequired as exc:
    print("Hold for human approval:", exc.ticket_id)
except ActionBlocked as exc:
    print("Blocked:", exc.reasons)
\`\`\`

## 10-Line Quickstart (REST Client)

\`\`\`python
from safdo_guard import AgentAction, SafdoClient

client = SafdoClient(base_url="http://127.0.0.1:8791", token="safdo-synthetic-demo-token-2026")
decision = client.decide(AgentAction(
    agent_id="devops_bot",
    framework="langgraph",
    domain="devops_software",
    action="run_shell",
    arguments={"command": "rm -rf /var/data"},
))
print(decision.decision, decision.risk_tier, decision.reasons)  # block CRITICAL [...]
\`\`\`
