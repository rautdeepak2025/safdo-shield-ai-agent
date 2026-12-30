# LangGraph Adapter (adapters/langgraph)

**Status:** `IMPLEMENTED AND TESTED` (verified with `langgraph==1.3.6`, `StateGraph`, `MemorySaver`, and `interrupt()`; no LLM API key required).

## 15-Line Example

```python
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from adapters.langgraph import GuardedToolNode
from safdo_guard import SafdoClient

client = SafdoClient(in_process=True, db_path="/tmp/safdo_lg.db")
def wire_transfer(target: str, amount: float) -> str:
    return f"Sent {amount} to {target}"

g = StateGraph(dict)
g.add_node("tools", GuardedToolNode([wire_transfer], client=client, default_domain="payments_banking"))
g.add_edge(START, "tools"); g.add_edge("tools", END)
app = g.compile(checkpointer=MemorySaver())
cfg = {"configurable": {"thread_id": "t1"}}
paused = app.invoke({"tool_calls": [{"name": "wire_transfer", "args": {"target": "Vendor", "amount": 5000}}]}, cfg)
resumed = app.invoke(Command(resume={"approved": True}), cfg)
```
