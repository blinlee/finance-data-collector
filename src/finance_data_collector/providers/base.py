from __future__ import annotations

from enum import Enum

from pydantic import Field, field_validator

from finance_data_collector.models.common import ContractModel


class ProviderRole(str, Enum):
    PRIMARY = "primary"
    BACKUP = "backup"
    ENHANCEMENT = "enhancement"
    RESEARCH_ONLY = "research_only"
    GATED = "gated"


class ActivationPolicy(str, Enum):
    DEFAULT_ENABLED = "default_enabled"
    DEFAULT_PARTIAL = "default_partial"
    DEFAULT_DEGRADED = "default_degraded"
    GATED_BEFORE_ENABLEMENT = "gated_before_enablement"


class ProviderRouteRole(str, Enum):
    MAINLINE_PUBLIC = "mainline_public"
    GATED_FALLBACK = "gated_fallback"
    DEMO_FIXTURE = "demo_fixture"
    NOT_APPLICABLE = "not_applicable"


class ProviderAttemptOutcome(str, Enum):
    AVAILABLE = "available"
    INSUFFICIENT = "insufficient"
    RUNTIME_FAILED = "runtime_failed"
    NOT_ATTEMPTED = "not_attempted"
    GATED_BEFORE_ENABLEMENT = "gated_before_enablement"
    NOT_APPLICABLE = "not_applicable"
    DEMO_FIXTURE = "demo_fixture"


class ProvenanceClass(str, Enum):
    OFFICIAL = "official"
    PUBLIC_API = "public_api"
    UNOFFICIAL = "unofficial"
    PUBLIC_WEB = "public_web"
    MIXED = "mixed"


class ProviderMeta(ContractModel):
    provider_id: str
    family_name: str
    role: ProviderRole
    activation_policy: ActivationPolicy
    provenance: ProvenanceClass
    risk_tags: list[str] = Field(default_factory=list)
    coverage_scope: list[str] = Field(default_factory=list)
    notes: str | None = None

    @field_validator("provider_id", "family_name")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "provider metadata fields must not be blank"
            raise ValueError(msg)
        return value


class FallbackContext(ContractModel):
    primary_provider: str | None = None
    fallback_provider: str
    fallback_role: ProviderRole
    fallback_activation_policy: ActivationPolicy
    limitation: str
    reason: str
    risk_tags: list[str] = Field(default_factory=list)
    fallback_allowed: bool
