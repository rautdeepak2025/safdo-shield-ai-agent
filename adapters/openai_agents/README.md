# OpenAI Agents SDK Adapter (adapters/openai_agents)

**Status:** `IMPLEMENTED BUT NOT FULLY VALIDATED` (duck-typed shim matching OpenAI Agents SDK's documented `ToolInputGuardrailData` / `ToolGuardrailFunctionOutput` interface; no OpenAI API key required).

## 15-Line Example

```python
from adapters.openai_agents import ToolInputGuardrailData, safdo_tool_input_guardrail
from safdo_guard import SafdoClient

client = SafdoClient(in_process=True, db_path="/tmp/safdo_oa.db")
guardrail = safdo_tool_input_guardrail(client=client, domain="enterprise_procurement_bec")

data = ToolInputGuardrailData(
    tool_name="pay_vendor",
    tool_arguments={"vendor_bank_changed": True, "source_channel": "email", "oob_verified": False},
)
result = guardrail(data)
print(result.behavior, result.message)
# -> reject_content Safdo Shield blocked pay_vendor: ...
```
