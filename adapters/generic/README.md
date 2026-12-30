# Generic Python Adapter (adapters/generic)

**Status:** `IMPLEMENTED AND TESTED`

Guard any Python callable with `guarded_call(fn, action)` using an in-process `SafdoClient` or `/api/v1/guard/decide`.

## 15-Line Example

```python
from adapters.generic import guarded_call
from safdo_guard import ActionBlocked, SafdoClient

client = SafdoClient(in_process=True, db_path="/tmp/safdo_generic.db")

def transfer_wire(recipient: str, amount: float) -> str:
    return f"Transferred {amount} to {recipient}"

try:
    decision, result = guarded_call(
        transfer_wire,
        {"domain": "payments_banking", "action": "wire_transfer", "target": "Vendor-A", "amount": 50},
        "Vendor-A", 50, client=client,
    )
    print(decision.decision, result)
except ActionBlocked as exc:
    print("Blocked:", exc.decision.reasons)
```
