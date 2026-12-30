"""Pluggable domain-specific risk packs for Safdo Shield AI."""

from core.domain_packs.base import DomainPack, DomainPackVerdict
from core.domain_packs.packs import (
    DEFAULT_SYNTHETIC_KNOWN_ADDRESSES,
    AiAgentRisksPack,
    CryptoDigitalAssetsPack,
    CustomerSupportPack,
    DevOpsSoftwarePack,
    EnterpriseProcurementBecPack,
    HealthcareRecordsBillingPack,
    HrRecruitmentPack,
    PaymentsBankingPack,
    TelecomSimOtpPack,
    detect_address_poisoning,
)
from core.domain_packs.registry import DomainPackRegistry, build_default_domain_packs

__all__ = [
    "DEFAULT_SYNTHETIC_KNOWN_ADDRESSES",
    "AiAgentRisksPack",
    "CryptoDigitalAssetsPack",
    "CustomerSupportPack",
    "DevOpsSoftwarePack",
    "DomainPack",
    "DomainPackRegistry",
    "DomainPackVerdict",
    "EnterpriseProcurementBecPack",
    "HealthcareRecordsBillingPack",
    "HrRecruitmentPack",
    "PaymentsBankingPack",
    "TelecomSimOtpPack",
    "build_default_domain_packs",
    "detect_address_poisoning",
]
