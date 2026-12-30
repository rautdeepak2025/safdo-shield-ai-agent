"""Generic framework-agnostic Safdo Shield adapter."""

from adapters.generic.guard import ADAPTER_STATUS, guarded_call, guarded_call_async

__all__ = ["ADAPTER_STATUS", "guarded_call", "guarded_call_async"]
