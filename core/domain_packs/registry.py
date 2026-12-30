"""Registry for pluggable Safdo Shield AI Domain Packs."""

from __future__ import annotations

from typing import Any

from core.domain_packs.base import DomainPack
from core.domain_packs.packs import (
    AiAgentRisksPack,
    CryptoDigitalAssetsPack,
    CustomerSupportPack,
    DevOpsSoftwarePack,
    EnterpriseProcurementBecPack,
    HealthcareRecordsBillingPack,
    HrRecruitmentPack,
    PaymentsBankingPack,
    TelecomSimOtpPack,
)
from core.guard_schema import AgentAction


class DomainPackRegistry:
    """Manages registered domain packs and resolves which pack applies to an AgentAction."""

    def __init__(self, packs: list[DomainPack] | None = None) -> None:
        self._packs: dict[str, DomainPack] = {}
        for pack in packs or []:
            self.register(pack)

    def register(self, pack: DomainPack) -> None:
        self._packs[pack.pack_id] = pack

    def get(self, pack_id: str) -> DomainPack | None:
        return self._packs.get(pack_id.strip().lower())

    def list_packs(self) -> list[dict[str, Any]]:
        return [p.info() for p in self._packs.values()]

    def resolve_for_action(self, action: AgentAction) -> list[DomainPack]:
        """Resolve matching domain pack(s) by explicit domain id or action name inference."""
        dom = action.domain.strip().lower()
        if dom not in {"", "auto", "general"}:
            explicit = self.get(dom)
            if explicit is not None:
                return [explicit]
        matched = [p for p in self._packs.values() if p.supports_action(action.action)]
        return matched


def build_default_domain_packs() -> DomainPackRegistry:
    return DomainPackRegistry(
        packs=[
            PaymentsBankingPack(),
            EnterpriseProcurementBecPack(),
            HrRecruitmentPack(),
            DevOpsSoftwarePack(),
            CustomerSupportPack(),
            CryptoDigitalAssetsPack(),
            HealthcareRecordsBillingPack(),
            TelecomSimOtpPack(),
            AiAgentRisksPack(),
        ]
    )
