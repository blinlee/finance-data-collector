from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field, field_validator, model_validator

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

    @property
    def identity_slice(self) -> "IdentitySlice":
        return IdentitySlice(
            canonical_id=self.canonical_id,
            symbol=self.symbol,
            display_name=self.display_name,
        )


class TargetContext(IdentitySlice):
    asset_type: AssetType
    market: Market
    exchange: str | None = None
    currency: str | None = None
    timezone: str | None = None


class CanonicalIdentity(TargetContext):
    normalized_code: str

    @field_validator("normalized_code")
    @classmethod
    def validate_normalized_code(cls, value: str) -> str:
        if not value:
            msg = "normalized_code must not be blank"
            raise ValueError(msg)
        return value


class SharedCanonicalIdentityRegistryEntry(ContractModel):
    canonical_identity: CanonicalIdentity
    provider_symbols: dict[str, str]
    primary_source: str
    updated_at: datetime
    fallback_sources: list[str] = Field(default_factory=list)
    snapshot_capability: bool | None = None
    history_capability: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_legacy_flat_identity_payload(cls, data: Any) -> Any:
        if not isinstance(data, dict) or "canonical_identity" in data:
            return data

        canonical_identity_fields = (
            "canonical_id",
            "normalized_code",
            "symbol",
            "display_name",
            "asset_type",
            "market",
            "exchange",
            "currency",
            "timezone",
        )
        canonical_identity = {
            field_name: data[field_name]
            for field_name in canonical_identity_fields
            if field_name in data
        }
        if not canonical_identity:
            return data

        payload = dict(data)
        for field_name in canonical_identity:
            payload.pop(field_name, None)
        payload["canonical_identity"] = canonical_identity
        return payload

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
    def canonical_id(self) -> str:
        return self.canonical_identity.canonical_id

    @property
    def normalized_code(self) -> str:
        return self.canonical_identity.normalized_code

    @property
    def symbol(self) -> str:
        return self.canonical_identity.symbol

    @property
    def display_name(self) -> str:
        return self.canonical_identity.display_name

    @property
    def asset_type(self) -> AssetType:
        return self.canonical_identity.asset_type

    @property
    def market(self) -> Market:
        return self.canonical_identity.market

    @property
    def exchange(self) -> str | None:
        return self.canonical_identity.exchange

    @property
    def currency(self) -> str | None:
        return self.canonical_identity.currency

    @property
    def timezone(self) -> str | None:
        return self.canonical_identity.timezone

    @property
    def identity_slice(self) -> IdentitySlice:
        return self.canonical_identity.identity_slice

    def merged_with(self, incoming: "SharedCanonicalIdentityRegistryEntry") -> "SharedCanonicalIdentityRegistryEntry":
        winner, loser = (self, incoming)
        if incoming.updated_at > self.updated_at:
            winner, loser = incoming, self

        merged_provider_symbols = dict(winner.provider_symbols)
        for provider, symbol in loser.provider_symbols.items():
            merged_provider_symbols.setdefault(provider, symbol)

        merged_fallback_sources: list[str] = []
        for provider in [*winner.fallback_sources, *loser.fallback_sources]:
            if provider and provider != winner.primary_source and provider not in merged_fallback_sources:
                merged_fallback_sources.append(provider)

        return SharedCanonicalIdentityRegistryEntry(
            canonical_identity=winner.canonical_identity,
            provider_symbols=merged_provider_symbols,
            primary_source=winner.primary_source,
            updated_at=max(self.updated_at, incoming.updated_at),
            fallback_sources=merged_fallback_sources,
            snapshot_capability=(
                winner.snapshot_capability
                if winner.snapshot_capability is not None
                else loser.snapshot_capability
            ),
            history_capability=(
                winner.history_capability
                if winner.history_capability is not None
                else loser.history_capability
            ),
        )


IdentityRegistryRecord = SharedCanonicalIdentityRegistryEntry


class SharedCanonicalIdentityRegistry(ContractModel):
    schema_version: str
    generated_at: datetime
    entries: list[SharedCanonicalIdentityRegistryEntry]

    @field_validator("schema_version")
    @classmethod
    def validate_schema_version(cls, value: str) -> str:
        if not value:
            msg = "schema_version must not be blank"
            raise ValueError(msg)
        return value

    @model_validator(mode="before")
    @classmethod
    def normalize_legacy_records_alias(cls, data: Any) -> Any:
        if isinstance(data, dict) and "entries" not in data and "records" in data:
            payload = dict(data)
            payload["entries"] = payload.pop("records")
            return payload
        return data

    @property
    def records(self) -> list[SharedCanonicalIdentityRegistryEntry]:
        return self.entries

    def upsert(
        self,
        entry: SharedCanonicalIdentityRegistryEntry,
        *,
        generated_at: datetime,
    ) -> "SharedCanonicalIdentityRegistry":
        by_canonical_id = {
            existing.canonical_identity.canonical_id: existing for existing in self.entries
        }
        current = by_canonical_id.get(entry.canonical_identity.canonical_id)
        by_canonical_id[entry.canonical_identity.canonical_id] = (
            current.merged_with(entry) if current is not None else entry
        )
        ordered_entries = sorted(
            by_canonical_id.values(),
            key=lambda candidate: candidate.canonical_identity.canonical_id,
        )
        return SharedCanonicalIdentityRegistry(
            schema_version=self.schema_version,
            generated_at=generated_at,
            entries=ordered_entries,
        )
