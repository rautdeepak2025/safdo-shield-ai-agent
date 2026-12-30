"""Pluggable domain-specific risk packs for Safdo Shield AI."""

from core.domain_packs.base import DomainPack, DomainPackVerdict
from core.domain_packs.packs import (
    DEFAULT_SYNTHETIC_KNOWN_ADDRESSES,
    CryptoDigitalAssetsPack,
    CustomerSupportPack,
    DevOpsSoftwarePack,
    EnterpriseProcurementBecPack,
    HrRecruitmentPack,
    PaymentsBankingPack,
    detect_address_poisoning,
)
from core.domain_packs.registry import DomainPackRegistry, build_default_domain_packs

__all__ = [
    "DEFAULT_SYNTHETIC_KNOWN_ADDRESSES",
    "CryptoDigitalAssetsPack",
    "CustomerSupportPack",
    "DevOpsSoftwarePack",
    "DomainPack",
    "DomainPackRegistry",
    "DomainPackVerdict",
    "EnterpriseProcurementBecPack",
    "HrRecruitmentPack",
    "PaymentsBankingPack",
    "build_default_domain_packs",
    "detect_address_poisoning",
]
