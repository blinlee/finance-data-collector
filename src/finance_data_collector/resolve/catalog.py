from __future__ import annotations

import re
from typing import Iterable

from pydantic import Field

from finance_data_collector.models.common import ContractModel


class CatalogCandidate(ContractModel):
    market: str
    target_family: str
    normalized_code: str
    symbol: str
    canonical_id: str
    exchange: str | None = None
    input_style: str | None = None


class CatalogIdentityHints(ContractModel):
    provider_symbols: dict[str, str]
    primary_source: str
    fallback_sources: list[str] = Field(default_factory=list)
    snapshot_capability: bool | None = None
    history_capability: bool | None = None


CN_INDEXES: dict[str, tuple[str, str]] = {
    "000001": ("SH", "SSE Composite"),
    "000300": ("SH", "CSI 300"),
    "000905": ("SH", "CSI 500"),
    "399001": ("SZ", "Shenzhen Component"),
    "399006": ("SZ", "ChiNext Index"),
}

INDEX_ALIASES: dict[str, tuple[str, str]] = {
    "CSI300": ("SH", "000300"),
    "HSI": ("HK", "HSI"),
    "HSTECH": ("HK", "HSTECH"),
}

HK_SUFFIX_RE = re.compile(r"^(?P<code>\d{1,5})\.(?:HK|HKG)$")
EXCHANGE_PREFIX_RE = re.compile(r"^(?P<exchange>SH|SZ|HK)(?P<code>[A-Z0-9]{3,6})$")
SIX_DIGIT_RE = re.compile(r"^\d{6}$")
FIVE_DIGIT_RE = re.compile(r"^\d{5}$")


def _build_candidate(
    *,
    market: str,
    target_family: str,
    normalized_code: str,
    symbol: str,
    exchange: str | None,
    input_style: str,
) -> CatalogCandidate:
    return CatalogCandidate(
        market=market,
        target_family=target_family,
        normalized_code=normalized_code,
        symbol=symbol,
        canonical_id=f"{target_family}.{market}.{normalized_code.lower()}",
        exchange=exchange,
        input_style=input_style,
    )


def _dedupe(candidates: Iterable[CatalogCandidate]) -> list[CatalogCandidate]:
    seen: dict[tuple[str, str, str], CatalogCandidate] = {}
    for candidate in candidates:
        key = (candidate.market, candidate.target_family, candidate.symbol)
        seen[key] = candidate
    return list(seen.values())


def _hk_yfinance_symbol(normalized_code: str) -> str:
    return f"{int(normalized_code):04d}.HK"


def identity_registry_hints_for(
    *,
    market: str,
    target_family: str,
    normalized_code: str,
    symbol: str,
) -> CatalogIdentityHints:
    if market == "hk" and target_family == "equity":
        return CatalogIdentityHints(
            provider_symbols={
                "akshare": normalized_code,
                "yfinance": _hk_yfinance_symbol(normalized_code),
            },
            primary_source="akshare",
            fallback_sources=["yfinance"],
            snapshot_capability=True,
            history_capability=True,
        )

    if market == "cn" and target_family in {"equity", "index", "etf"}:
        return CatalogIdentityHints(
            provider_symbols={
                "akshare": normalized_code,
                "efinance": normalized_code,
            },
            primary_source="akshare",
            fallback_sources=["efinance"],
            snapshot_capability=True,
            history_capability=True,
        )

    return CatalogIdentityHints(
        provider_symbols={"canonical_symbol": symbol},
        primary_source="canonical_symbol",
        fallback_sources=[],
        snapshot_capability=None,
        history_capability=None,
    )


def catalog_candidates(raw_target: str) -> list[CatalogCandidate]:
    raw = raw_target.strip().upper()
    if not raw:
        return []

    candidates: list[CatalogCandidate] = []

    alias = INDEX_ALIASES.get(raw)
    if alias is not None:
        exchange, code = alias
        candidates.append(
            _build_candidate(
                market="hk" if exchange == "HK" else "cn",
                target_family="index",
                normalized_code=code,
                symbol=f"{exchange}{code}" if exchange != "HK" else code,
                exchange=exchange,
                input_style="alias",
            )
        )

    hk_suffix = HK_SUFFIX_RE.match(raw)
    if hk_suffix:
        normalized_code = hk_suffix.group("code").zfill(5)
        candidates.append(
            _build_candidate(
                market="hk",
                target_family="equity",
                normalized_code=normalized_code,
                symbol=f"{normalized_code}.HK",
                exchange="HK",
                input_style="suffix",
            )
        )

    prefixed = EXCHANGE_PREFIX_RE.match(raw)
    if prefixed:
        exchange = prefixed.group("exchange")
        code = prefixed.group("code")
        if exchange == "HK" and code.isdigit():
            normalized_code = code.zfill(5)
            candidates.append(
                _build_candidate(
                    market="hk",
                    target_family="equity",
                    normalized_code=normalized_code,
                    symbol=f"{normalized_code}.HK",
                    exchange="HK",
                    input_style="exchange_prefix",
                )
            )
        elif code.isdigit() and len(code) == 6:
            if code in CN_INDEXES and CN_INDEXES[code][0] == exchange:
                candidates.append(
                    _build_candidate(
                        market="cn",
                        target_family="index",
                        normalized_code=code,
                        symbol=f"{exchange}{code}",
                        exchange=exchange,
                        input_style="exchange_prefix",
                    )
                )
            elif code.startswith(("5", "1")):
                candidates.append(
                    _build_candidate(
                        market="cn",
                        target_family="etf",
                        normalized_code=code,
                        symbol=f"{exchange}{code}",
                        exchange=exchange,
                        input_style="exchange_prefix",
                    )
                )
            elif code.startswith(("0", "3", "6")):
                candidates.append(
                    _build_candidate(
                        market="cn",
                        target_family="equity",
                        normalized_code=code,
                        symbol=f"{exchange}{code}",
                        exchange=exchange,
                        input_style="exchange_prefix",
                    )
                )

    if SIX_DIGIT_RE.match(raw):
        if raw.startswith(("5", "1")):
            candidates.append(
                _build_candidate(
                    market="cn",
                    target_family="etf",
                    normalized_code=raw,
                    symbol=f"SH{raw}",
                    exchange="SH",
                    input_style="bare_code",
                )
            )
        if raw.startswith(("0", "3", "6")):
            exchange = "SH" if raw.startswith("6") else "SZ"
            candidates.append(
                _build_candidate(
                    market="cn",
                    target_family="equity",
                    normalized_code=raw,
                    symbol=f"{exchange}{raw}",
                    exchange=exchange,
                    input_style="bare_code",
                )
            )
        if raw in CN_INDEXES:
            exchange, _ = CN_INDEXES[raw]
            candidates.append(
                _build_candidate(
                    market="cn",
                    target_family="index",
                    normalized_code=raw,
                    symbol=f"{exchange}{raw}",
                    exchange=exchange,
                    input_style="bare_code",
                )
            )

    if FIVE_DIGIT_RE.match(raw):
        normalized_code = raw.zfill(5)
        candidates.append(
            _build_candidate(
                market="hk",
                target_family="equity",
                normalized_code=normalized_code,
                symbol=f"{normalized_code}.HK",
                exchange="HK",
                input_style="bare_code",
            )
        )

    return _dedupe(candidates)
