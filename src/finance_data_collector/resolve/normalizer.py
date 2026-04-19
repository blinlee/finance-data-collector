from __future__ import annotations

from finance_data_collector.models.common import ContractModel
from finance_data_collector.resolve.catalog import CatalogCandidate, catalog_candidates


class TargetNormalizationError(ValueError):
    """Raised when a target cannot be normalized into a supported P1 identity."""


class TargetNormalizationAmbiguity(TargetNormalizationError):
    def __init__(self, raw_target: str, candidates: list[CatalogCandidate]):
        self.raw_target = raw_target
        self.candidates = candidates
        options = ", ".join(
            f"{candidate.target_family}:{candidate.symbol}" for candidate in candidates
        )
        super().__init__(f"ambiguous target input {raw_target!r}; candidates: {options}")


class NormalizedTarget(ContractModel):
    raw_input: str
    market: str
    target_family: str
    normalized_code: str
    symbol: str
    canonical_id: str
    exchange: str | None = None
    input_style: str | None = None


def normalize_target(raw_target: str) -> NormalizedTarget:
    candidates = catalog_candidates(raw_target)
    if not candidates:
        msg = f"unsupported or unrecognized target input: {raw_target!r}"
        raise TargetNormalizationError(msg)
    if len(candidates) > 1:
        raise TargetNormalizationAmbiguity(raw_target, candidates)

    candidate = candidates[0]
    return NormalizedTarget(
        raw_input=raw_target,
        market=candidate.market,
        target_family=candidate.target_family,
        normalized_code=candidate.normalized_code,
        symbol=candidate.symbol,
        canonical_id=candidate.canonical_id,
        exchange=candidate.exchange,
        input_style=candidate.input_style,
    )
