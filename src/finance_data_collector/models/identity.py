from __future__ import annotations

from datetime import datetime

from pydantic import Field, field_validator

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.common import ContractModel


class IdentitySlice(ContractModel):
    canonical_id: str
    symbol: str
    display_name: str

    @field_validator("canonical_id", "symbol", "display_name")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "identity fields must not be blank"
            raise ValueError(msg)
        return value


class TargetContext(IdentitySlice):
    asset_type: AssetType
    market: Market
    exchange: str | None = None
    currency: str | None = None
    timezone: str | None = None


class IdentityRegistryRecord(TargetContext):
    provider_symbols: dict[str, str]
    primary_source: str
    updated_at: datetime
    fallback_sources: list[str] = Field(default_factory=list)
    snapshot_capability: bool | None = None
    history_capability: bool | None = None

    @field_validator("primary_source")
    @classmethod
    def validate_primary_source(cls, value: str) -> str:
        if not value:
            msg = "primary_source must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("provider_symbols")
    @classmethod
    def validate_provider_symbols(cls, value: dict[str, str]) -> dict[str, str]:
        if not value:
            msg = "provider_symbols must not be empty"
            raise ValueError(msg)
        for provider, symbol in value.items():
            if not provider or not symbol:
                msg = "provider_symbols entries must use non-blank provider keys and symbols"
                raise ValueError(msg)
        return value

    @property
    def identity_slice(self) -> IdentitySlice:
        return IdentitySlice(
            canonical_id=self.canonical_id,
            symbol=self.symbol,
            display_name=self.display_name,
        )


class SharedCanonicalIdentityRegistry(ContractModel):
    schema_version: str
    generated_at: datetime
    records: list[IdentityRegistryRecord]

    @field_validator("schema_version")
    @classmethod
    def validate_schema_version(cls, value: str) -> str:
        if not value:
            msg = "schema_version must not be blank"
            raise ValueError(msg)
        return value
