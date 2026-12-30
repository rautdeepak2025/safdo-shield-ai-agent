# CrewAI Adapter (adapters/crewai)

**Status:** `IMPLEMENTED BUT NOT FULLY VALIDATED` (duck-typed `before_tool_call` execution hook shim matching CrewAI's documented hook contract; no LLM API key required).

## 15-Line Example

```python
from adapters.crewai import ToolCallHookContext, safdo_before_tool_hook
from safdo_guard import SafdoClient

client = SafdoClient(in_process=True, db_path="/tmp/safdo_crew.db")
hook = safdo_before_tool_hook(client=client, domain="devops_software")

ctx = ToolCallHookContext(
    tool_name="run_shell",
    tool_input={"command": "rm -rf /var/prod", "environment": "production"},
)
verdict = hook(ctx)  # False -> stops CrewAI tool execution
print("Allowed?", verdict is None, "Decision:", ctx.safdo_decision.decision)
```
