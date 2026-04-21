from __future__ import annotations

import io
import json
import math
import re
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha1
from typing import Any

import httpx

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ProviderRouteRole
from finance_data_collector.providers.jin10 import (
    fetch_jin10_calendar,
    fetch_jin10_etf_dates,
    fetch_jin10_etf_report,
    fetch_jin10_events,
    fetch_jin10_flash,
    fetch_jin10_holidays,
    fetch_jin10_xnews_detail,
    fetch_jin10_xnews_listing,
)

_EASTMONEY_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://quote.eastmoney.com/",
}
_TENCENT_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://gu.qq.com/",
}
_GENERIC_HEADERS = {"User-Agent": "Mozilla/5.0"}

_D17_YFINANCE_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US"},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US"},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US"},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP"},
    {"canonical_id": "index.hk.hsi", "symbol": "^HSI", "display_name": "Hang Seng Index", "target_market": "hk", "region": "HK"},
    {"canonical_id": "index.cn.000300_ss", "symbol": "000300.SS", "display_name": "CSI 300", "target_market": "cn", "region": "CN"},
    {"canonical_id": "index.global.ks11", "symbol": "^KS11", "display_name": "KOSPI", "target_market": "global", "region": "KR"},
)

_D17_FRED_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US", "series": "SP500"},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US", "series": "NASDAQCOM"},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US", "series": "DJIA"},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP", "series": "NIKKEI225"},
)

_D17_AKSHARE_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US", "codes": ("SPX",), "exact_names": ("标普500",)},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US", "codes": ("NDX",), "exact_names": ("纳斯达克",)},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US", "codes": ("DJIA",), "exact_names": ("道琼斯",)},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP", "codes": ("N225",), "exact_names": ("日经225",)},
    {"canonical_id": "index.cn.000300_ss", "symbol": "000300.SS", "display_name": "CSI 300", "target_market": "cn", "region": "CN", "codes": ("000300",), "exact_names": ("沪深300",)},
    {"canonical_id": "index.hk.hsi", "symbol": "^HSI", "display_name": "Hang Seng Index", "target_market": "hk", "region": "HK", "codes": ("HSI",), "exact_names": ("恒生指数",)},
)


@dataclass(frozen=True)
class AhRuntimeBundle:
    quote_snapshot: dict[str, Any]
    basics: dict[str, Any]
    ratios: dict[str, Any]
    context: dict[str, Any]
    recent_bars: list[dict[str, Any]]
    history_bars: list[dict[str, Any]]
    price_metrics: dict[str, Any]
    heat_snapshot: dict[str, Any]
    heat_metrics: dict[str, Any]
    research_entries: list[dict[str, Any]]
    benchmark_snapshot: dict[str, Any]
    relative_strength: dict[str, Any]
    benchmark_metrics: dict[str, Any]
    dimension_attempts: dict[str, list[ProviderAttempt]]
    dimension_sources: dict[str, list[str]]


@dataclass(frozen=True)
class ExternalRuntimeBundle:
    macro_bundle: dict[str, Any]
    global_inputs: dict[str, Any]
    dimension_attempts: dict[str, list[ProviderAttempt]]
    dimension_sources: dict[str, list[str]]


@dataclass(frozen=True)
class D12RuntimePayload:
    actions: list[dict[str, Any]]
    earnings_calendar: dict[str, Any]
    contract_specs: dict[str, Any]
    rolling_schedule: dict[str, Any]
    delivery_rules: dict[str, Any]
    trading_rules: dict[str, Any]
    derived_metrics: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


class LiveFetchError(RuntimeError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _attempt(provider: str, fetcher, *, detail: str) -> tuple[Any, ProviderAttempt]:
    last_exc: Exception | None = None
    for _ in range(3):
        try:
            payload = fetcher()
            has_payload = _payload_has_data(payload)
            return payload, ProviderAttempt(
                provider=provider,
                route_role=ProviderRouteRole.MAINLINE_PUBLIC,
                attempted=True,
                outcome=ProviderAttemptOutcome.AVAILABLE if has_payload else ProviderAttemptOutcome.INSUFFICIENT,
                detail=detail if has_payload else f"{detail}: provider returned no usable payload",
            )
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            last_exc = exc

    return None, ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=True,
        outcome=ProviderAttemptOutcome.RUNTIME_FAILED,
        detail=f"{detail}: {type(last_exc).__name__}: {last_exc}",
    )


def _payload_has_data(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(_payload_has_data(item) for item in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_payload_has_data(item) for item in value)
    return True


def _http_get_json(url: str, *, headers: dict[str, str], timeout: float = 20.0) -> Any:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def _http_get_text(url: str, *, headers: dict[str, str], timeout: float = 20.0) -> str:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.text


def _to_float(value: Any, *, scale: float = 1.0) -> float | None:
    if value in (None, "", "N/D", "--"):
        return None
    if isinstance(value, str):
        value = value.replace(",", "").replace("%", "").strip()
    try:
        return float(value) / scale
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    number = _to_float(value)
    if number is None:
        return None
    return int(number)


def _fmt_pct(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 4)




def _numeric_code(symbol: str) -> str:
    match = re.search(r"(\d{5,6})", symbol)
    if match is None:
        raise LiveFetchError(f"unable to extract numeric code from symbol: {symbol}")
    return match.group(1)


def _akshare_module():
    import akshare as ak

    return ak


def _run_silently(fetcher):
    sink = io.StringIO()
    with redirect_stdout(sink), redirect_stderr(sink):
        return fetcher()


def _is_missing_scalar(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float):
        return math.isnan(value)
    return False


def _clean_text(value: Any) -> str | None:
    if _is_missing_scalar(value):
        return None
    text = " ".join(str(value).strip().split())
    return text or None


def _clean_metric(value: Any) -> Any:
    if _is_missing_scalar(value):
        return None
    if hasattr(value, "item"):
        try:
            value = value.item()
        except Exception:
            pass
    if isinstance(value, float):
        return round(value, 6)
    return value


def _format_date_text(value: Any) -> str | None:
    if _is_missing_scalar(value):
        return None
    if hasattr(value, "to_pydatetime"):
        try:
            value = value.to_pydatetime()
        except Exception:
            pass
    if isinstance(value, datetime):
        return value.date().isoformat()
    text = str(value).strip()
    if not text:
        return None
    match = re.match(r"(\d{4}-\d{2}-\d{2})", text)
    return match.group(1) if match else text


def _infer_rating_action(*parts: Any) -> str | None:
    text = " ".join(_clean_text(part) or "" for part in parts)
    if not text:
        return None
    for needles, action in (
        (("首次覆盖", "首予", "首次评级"), "initiate"),
        (("上调", "调高", "上修"), "upgrade"),
        (("下调", "调低", "下修"), "downgrade"),
        (("维持", "保持", "持续"), "maintain"),
    ):
        if any(needle in text for needle in needles):
            return action
    return None


def _report_id_from_row(row: dict[str, Any], *, fallback_index: int) -> str:
    pdf_link = _clean_text(row.get("报告PDF链接"))
    if pdf_link:
        filename = pdf_link.rsplit("/", 1)[-1].split("?", 1)[0]
        if filename.lower().endswith(".pdf"):
            filename = filename[:-4]
        if filename:
            return filename
    raw = "|".join(
        filter(
            None,
            [
                _format_date_text(row.get("日期")),
                _clean_text(row.get("机构")),
                _clean_text(row.get("报告名称")),
                str(fallback_index),
            ],
        )
    )
    digest = sha1(raw.encode("utf-8")).hexdigest()[:16]
    return f"em-report-{digest}"


def _research_summary_from_row(row: dict[str, Any]) -> str | None:
    summary_parts: list[str] = []
    industry = _clean_text(row.get("行业"))
    if industry:
        summary_parts.append(f"行业={industry}")

    report_count = _clean_metric(row.get("近一月个股研报数"))
    if report_count is not None:
        summary_parts.append(f"近一月个股研报数={report_count}")

    forecast_parts: list[str] = []
    for year in ("2025", "2026", "2027"):
        eps = _clean_metric(row.get(f"{year}-盈利预测-收益"))
        pe = _clean_metric(row.get(f"{year}-盈利预测-市盈率"))
        metrics: list[str] = []
        if eps is not None:
            metrics.append(f"{year}收益={eps}")
        if pe is not None:
            metrics.append(f"{year}PE={pe}")
        if metrics:
            forecast_parts.append(" ".join(metrics))
    if forecast_parts:
        summary_parts.append("; ".join(forecast_parts))

    return " | ".join(summary_parts) or None


def _research_metrics_from_row(row: dict[str, Any]) -> dict[str, Any]:
    metrics = {
        "monthly_report_count": _clean_metric(row.get("近一月个股研报数")),
        "forecast_2025_profit": _clean_metric(row.get("2025-盈利预测-收益")),
        "forecast_2025_pe": _clean_metric(row.get("2025-盈利预测-市盈率")),
        "forecast_2026_profit": _clean_metric(row.get("2026-盈利预测-收益")),
        "forecast_2026_pe": _clean_metric(row.get("2026-盈利预测-市盈率")),
        "forecast_2027_profit": _clean_metric(row.get("2027-盈利预测-收益")),
        "forecast_2027_pe": _clean_metric(row.get("2027-盈利预测-市盈率")),
        "importance": _clean_metric(row.get("近一月个股研报数")),
    }
    return {key: value for key, value in metrics.items() if value is not None}


def _fetch_a_share_research_digest_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    research_df = _run_silently(lambda: ak.stock_research_report_em(symbol=symbol))
    if research_df is None or getattr(research_df, "empty", True):
        return []

    entries: list[dict[str, Any]] = []
    for idx, row in enumerate(research_df.to_dict("records"), start=1):
        title = _clean_text(row.get("报告名称"))
        institution = _clean_text(row.get("机构"))
        rating = _clean_text(row.get("东财评级"))
        report_date = _format_date_text(row.get("日期"))
        if title is None or institution is None or rating is None or report_date is None:
            continue

        pdf_link = _clean_text(row.get("报告PDF链接"))
        entries.append(
            {
                "report_id": _report_id_from_row(row, fallback_index=idx),
                "date": report_date,
                "institution": institution,
                "rating": rating,
                "rating_action": _infer_rating_action(title, rating),
                "title": title,
                "source": "Eastmoney Data Center / 个股研报",
                "summary": _research_summary_from_row(row),
                "derived_metrics": _research_metrics_from_row(row),
                "evidence_refs": [pdf_link] if pdf_link else [],
                "provider_id": "akshare",
            }
        )
        if len(entries) >= 12:
            break

    return entries


def _sort_key_desc(*values: Any) -> tuple[str, ...]:
    return tuple(_format_date_text(value) or "" for value in values)


def _a_share_price_limit_pct(target_context: TargetContext) -> float | None:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return None

    code = _numeric_code(target_context.symbol)
    if code.startswith(("300", "301", "688", "689")):
        return 0.2
    if code.startswith(("430", "440", "830", "831", "832", "833", "834", "835", "836", "837", "838", "839", "870", "871", "872", "873", "874", "875", "876", "877", "878", "879")):
        return 0.3
    return 0.1


def _a_share_trading_rules(target_context: TargetContext) -> dict[str, Any]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}

    rules = {
        "lot_size": 100,
        "currency": target_context.currency,
        "market": target_context.market.value,
    }
    return {key: value for key, value in rules.items() if value is not None}


def _report_period_to_date(period: str) -> str | None:
    year = period[:4]
    if not year.isdigit():
        return None
    if period.endswith("一季"):
        return f"{year}-03-31"
    if period.endswith("半年报"):
        return f"{year}-06-30"
    if period.endswith("三季"):
        return f"{year}-09-30"
    if period.endswith("年报"):
        return f"{year}-12-31"
    return None


def _current_report_period_candidates() -> list[str]:
    now = datetime.now(timezone.utc)
    current_year = now.year
    previous_year = current_year - 1
    return [
        f"{current_year}一季",
        f"{previous_year}年报",
        f"{previous_year}三季",
        f"{previous_year}半年报",
    ]


def _fetch_a_share_actions(target_context: TargetContext) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    actions_df = _run_silently(lambda: ak.stock_fhps_detail_em(symbol=symbol))
    if actions_df is None or getattr(actions_df, "empty", True):
        return []

    entries: list[dict[str, Any]] = []
    rows = sorted(
        actions_df.to_dict("records"),
        key=lambda row: _sort_key_desc(
            row.get("最新公告日期"),
            row.get("预案公告日"),
            row.get("除权除息日"),
            row.get("股权登记日"),
            row.get("报告期"),
        ),
        reverse=True,
    )
    for row in rows:
        description = _clean_text(row.get("现金分红-现金分红比例描述"))
        progress = _clean_text(row.get("方案进度"))
        announcement_date = _format_date_text(row.get("预案公告日") or row.get("最新公告日期"))
        effective_date = _format_date_text(row.get("除权除息日") or row.get("股权登记日"))
        report_period = _format_date_text(row.get("报告期"))
        latest_notice_date = _format_date_text(row.get("最新公告日期"))

        cash_dividend = _clean_metric(row.get("现金分红-现金分红比例"))
        stock_bonus = _clean_metric(row.get("送转股份-送股比例"))
        capitalization = _clean_metric(row.get("送转股份-转股比例"))
        action_types: list[str] = []
        if cash_dividend not in (None, 0):
            action_types.append("dividend")
        if stock_bonus not in (None, 0):
            action_types.append("stock_bonus")
        if capitalization not in (None, 0):
            action_types.append("capitalization")
        if not action_types and description and "分红" in description:
            action_types.append("dividend")

        if not action_types and not any([announcement_date, effective_date, report_period, latest_notice_date, description]):
            continue

        entry = {
            "action_type": "+".join(action_types) if action_types else "corporate_action",
            "announcement_date": announcement_date,
            "effective_date": effective_date,
            "description": description,
            "status": progress,
            "report_period": report_period,
            "latest_notice_date": latest_notice_date,
            "cash_dividend_per_10_shares": cash_dividend,
            "stock_bonus_ratio": stock_bonus,
            "capitalization_ratio": capitalization,
        }
        entries.append({key: value for key, value in entry.items() if value is not None})
        if len(entries) >= 6:
            break

    return entries


def _fetch_a_share_earnings_calendar(target_context: TargetContext) -> dict[str, Any]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    schedule: list[dict[str, Any]] = []
    for period in _current_report_period_candidates():
        disclosure_df = _run_silently(lambda current_period=period: ak.stock_report_disclosure(market="沪深京", period=current_period))
        if disclosure_df is None or getattr(disclosure_df, "empty", True):
            continue
        rows = disclosure_df[disclosure_df["股票代码"].astype(str).str.zfill(6) == symbol]
        if rows.empty:
            continue
        row = rows.iloc[0].to_dict()
        actual_disclosure_date = _format_date_text(row.get("实际披露"))
        scheduled_disclosure_date = (
            _format_date_text(row.get("三次变更"))
            or _format_date_text(row.get("二次变更"))
            or _format_date_text(row.get("初次变更"))
            or _format_date_text(row.get("首次预约"))
        )
        final_disclosure_date = actual_disclosure_date or scheduled_disclosure_date
        schedule.append(
            {
                "report_period": _report_period_to_date(period),
                "calendar_period_label": period,
                "scheduled_disclosure_date": scheduled_disclosure_date,
                "actual_disclosure_date": actual_disclosure_date,
                "final_disclosure_date": final_disclosure_date,
                "status": "disclosed" if actual_disclosure_date else "scheduled",
            }
        )

    if not schedule:
        return {}

    disclosed = [item for item in schedule if item.get("actual_disclosure_date")]
    upcoming = [item for item in schedule if not item.get("actual_disclosure_date") and item.get("final_disclosure_date")]
    last_disclosed = max(disclosed, key=lambda item: item.get("report_period") or "") if disclosed else None
    next_scheduled = min(upcoming, key=lambda item: item.get("final_disclosure_date") or "") if upcoming else None
    schedule.sort(key=lambda item: item.get("report_period") or "", reverse=True)

    payload = {
        "last_report_period": last_disclosed.get("report_period") if last_disclosed else None,
        "last_disclosure_date": last_disclosed.get("actual_disclosure_date") if last_disclosed else None,
        "next_report_period": next_scheduled.get("report_period") if next_scheduled else None,
        "next_disclosure_date": next_scheduled.get("final_disclosure_date") if next_scheduled else None,
        "schedule": schedule,
    }
    return {key: value for key, value in payload.items() if value not in (None, [])}


def fetch_a_share_d12_runtime_payload(target_context: TargetContext) -> D12RuntimePayload:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return D12RuntimePayload(
            actions=[],
            earnings_calendar={},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={},
            derived_metrics={},
            provider_attempts=[],
            source_providers=[],
        )

    actions, actions_attempt = _attempt(
        "akshare",
        lambda: _fetch_a_share_actions(target_context),
        detail="AKShare A-share corporate actions route executed",
    )
    earnings_calendar, earnings_attempt = _attempt(
        "akshare",
        lambda: _fetch_a_share_earnings_calendar(target_context),
        detail="AKShare A-share earnings calendar route executed",
    )

    trading_rules = _a_share_trading_rules(target_context)
    derived_metrics = {
        "next_report_date": (earnings_calendar or {}).get("next_disclosure_date"),
        "price_limit_pct": _a_share_price_limit_pct(target_context),
    }
    derived_metrics = {key: value for key, value in derived_metrics.items() if value is not None}

    has_provider_payload = bool(actions or earnings_calendar)
    return D12RuntimePayload(
        actions=actions or [],
        earnings_calendar=earnings_calendar or {},
        contract_specs={},
        rolling_schedule={},
        delivery_rules={},
        trading_rules=trading_rules,
        derived_metrics=derived_metrics,
        provider_attempts=[actions_attempt, earnings_attempt],
        source_providers=["akshare"] if has_provider_payload else [],
    )


def _tencent_symbol(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "sh" if exchange in {"SSE", "SH"} else "sz"
        return f"{prefix}{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"hk{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for tencent feed: {target_context.market}")


def _eastmoney_secid(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "1" if exchange in {"SSE", "SH"} else "0"
        return f"{prefix}.{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"116.{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for eastmoney feed: {target_context.market}")




def _price_scale(target_context: TargetContext) -> float:
    return 1000.0 if target_context.market is Market.HK else 100.0

def _benchmark_symbol(target_context: TargetContext) -> tuple[str, str]:
    if target_context.market is Market.CN_A:
        return "sh000300", "沪深300"
    if target_context.market is Market.HK:
        return "hkHSI", "恒生指数"
    raise LiveFetchError(f"unsupported target market for benchmark feed: {target_context.market}")


def _fetch_eastmoney_quote(target_context: TargetContext) -> dict[str, Any]:
    fields = "f43,f44,f45,f46,f47,f48,f57,f58,f60,f116,f117,f127,f162,f167,f168,f169,f170,f171,f173,f189"
    secid = _eastmoney_secid(target_context)
    payload = _http_get_json(
        f"https://push2delay.eastmoney.com/api/qt/stock/get?secid={secid}&fields={fields}",
        headers=_EASTMONEY_HEADERS,
    )
    data = payload.get("data") or {}
    if not data:
        raise LiveFetchError(f"eastmoney returned empty quote payload for {secid}")
    return data


def _parse_tencent_quote(raw: str) -> dict[str, Any]:
    prefix, _, body = raw.partition('="')
    if not body:
        raise LiveFetchError("tencent quote payload is malformed")
    payload = body.rsplit('"', 1)[0]
    fields = payload.split("~")
    if len(fields) < 35:
        raise LiveFetchError("tencent quote payload is too short")
    timestamp = fields[30] if len(fields[30]) == 14 else fields[30]
    pb_candidates = [_to_float(fields[index]) for index in (46, 58) if len(fields) > index]
    pb = next((value for value in pb_candidates if value not in (None, 0)), None)
    return {
        "name": fields[1],
        "symbol": fields[2],
        "last_price": _to_float(fields[3]),
        "prev_close": _to_float(fields[4]),
        "open": _to_float(fields[5]),
        "volume": _to_float(fields[6]),
        "timestamp": timestamp,
        "change_amount": _to_float(fields[31]),
        "pct_change": _to_float(fields[32]),
        "high": _to_float(fields[33]),
        "low": _to_float(fields[34]),
        "pe_ttm": _to_float(fields[39]) if len(fields) > 39 else None,
        "pb": pb,
        "market_cap_hint": _to_float(fields[44]) if len(fields) > 44 else None,
    }


def _fetch_tencent_quote(symbol: str) -> dict[str, Any]:
    raw = _http_get_text(f"https://qt.gtimg.cn/q={symbol}", headers=_TENCENT_HEADERS)
    return _parse_tencent_quote(raw.strip())


def _fetch_tencent_bars(symbol: str, *, limit: int = 65) -> list[dict[str, Any]]:
    raw = _http_get_json(
        f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={symbol},day,,,{limit},qfq",
        headers=_TENCENT_HEADERS,
    )
    data = raw.get("data") or {}
    if not data:
        raise LiveFetchError(f"tencent kline returned empty payload for {symbol}")
    series_root = next(iter(data.values()))
    series = series_root.get("qfqday") or series_root.get("day") or []
    if not series:
        raise LiveFetchError(f"tencent kline returned no day bars for {symbol}")

    normalized: list[dict[str, Any]] = []
    previous_close: float | None = None
    for row in series:
        if len(row) < 6:
            continue
        bar = {
            "date": row[0],
            "open": _to_float(row[1]),
            "close": _to_float(row[2]),
            "high": _to_float(row[3]),
            "low": _to_float(row[4]),
            "volume": _to_float(row[5]),
        }
        if previous_close is not None and bar["close"] is not None:
            change_amount = bar["close"] - previous_close
            bar["prev_close"] = previous_close
            bar["change_amount"] = round(change_amount, 4)
            if previous_close != 0:
                bar["pct_change"] = round(change_amount / previous_close * 100, 4)
        previous_close = bar["close"]
        normalized.append(bar)
    return normalized


def _trailing_return(bars: list[dict[str, Any]], periods: int) -> float | None:
    if len(bars) <= periods:
        return None
    latest = bars[-1].get("close")
    base = bars[-(periods + 1)].get("close")
    if latest in (None, 0) or base in (None, 0):
        return None
    return round((latest - base) / base * 100, 4)


def _moving_average_gap(bars: list[dict[str, Any]], window: int) -> float | None:
    if len(bars) < window:
        return None
    closes = [bar.get("close") for bar in bars[-window:] if bar.get("close") is not None]
    if len(closes) < window:
        return None
    ma = sum(closes) / len(closes)
    latest = bars[-1].get("close")
    if latest in (None, 0):
        return None
    return round((latest - ma) / ma * 100, 4)


def _price_window_metrics(bars: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "recent_bar_count": min(len(bars), 5),
        "history_bar_count": max(len(bars) - min(len(bars), 5), 0),
        "return_5d": _trailing_return(bars, 5),
        "return_20d": _trailing_return(bars, 20),
    }


def _relative_strength(target_bars: list[dict[str, Any]], benchmark_bars: list[dict[str, Any]]) -> dict[str, Any]:
    target_5d = _trailing_return(target_bars, 5)
    benchmark_5d = _trailing_return(benchmark_bars, 5)
    target_20d = _trailing_return(target_bars, 20)
    benchmark_20d = _trailing_return(benchmark_bars, 20)
    vs_benchmark_5d = None
    if target_5d is not None and benchmark_5d is not None:
        vs_benchmark_5d = round(target_5d - benchmark_5d, 4)
    vs_benchmark_20d = None
    if target_20d is not None and benchmark_20d is not None:
        vs_benchmark_20d = round(target_20d - benchmark_20d, 4)

    score_candidates = [value for value in (vs_benchmark_5d, vs_benchmark_20d) if value is not None]
    return {
        "vs_benchmark_5d": vs_benchmark_5d,
        "vs_benchmark_20d": vs_benchmark_20d,
        "excess_return_20d": vs_benchmark_20d,
        "relative_strength_score": round(sum(score_candidates) / len(score_candidates), 4)
        if score_candidates
        else None,
    }


def fetch_ah_runtime_bundle(target_context: TargetContext) -> AhRuntimeBundle:
    eastmoney_data, eastmoney_attempt = _attempt(
        "eastmoney_public",
        lambda: _fetch_eastmoney_quote(target_context),
        detail="eastmoney quote/profile route executed",
    )
    tencent_symbol = _tencent_symbol(target_context)
    target_quote, target_quote_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_quote(tencent_symbol),
        detail="tencent quote route executed",
    )
    bars, tencent_bars_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_bars(tencent_symbol),
        detail="tencent kline route executed",
    )
    benchmark_symbol, benchmark_name = _benchmark_symbol(target_context)
    benchmark_quote, benchmark_quote_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_quote(benchmark_symbol),
        detail=f"tencent benchmark quote route executed for {benchmark_symbol}",
    )
    benchmark_bars, benchmark_bars_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_bars(benchmark_symbol),
        detail=f"tencent benchmark kline route executed for {benchmark_symbol}",
    )

    research_entries = []
    d10_attempt = None
    if target_context.market is Market.CN_A and target_context.asset_type is AssetType.EQUITY:
        research_entries, d10_attempt = _attempt(
            "akshare",
            lambda: _fetch_a_share_research_digest_entries(target_context),
            detail="AKShare Eastmoney research digest route executed",
        )

    eastmoney_data = eastmoney_data or {}
    target_quote = target_quote or {}
    bars = bars or []
    benchmark_quote = benchmark_quote or {}
    benchmark_bars = benchmark_bars or []
    research_entries = research_entries or []

    price_scale = _price_scale(target_context)
    quote_snapshot = {
        "last_price": _to_float(eastmoney_data.get("f43"), scale=price_scale),
        "open": _to_float(eastmoney_data.get("f46"), scale=price_scale),
        "high": _to_float(eastmoney_data.get("f44"), scale=price_scale),
        "low": _to_float(eastmoney_data.get("f45"), scale=price_scale),
        "prev_close": _to_float(eastmoney_data.get("f60"), scale=price_scale),
        "volume": _to_float(eastmoney_data.get("f47")),
        "amount": _to_float(eastmoney_data.get("f48")),
        "turnover_ratio": _to_float(eastmoney_data.get("f168"), scale=100),
        "pct_change": _to_float(eastmoney_data.get("f170"), scale=100),
        "change_amount": _to_float(eastmoney_data.get("f169"), scale=price_scale),
        "amplitude": _to_float(eastmoney_data.get("f171"), scale=100),
    }
    quote_snapshot = {key: value for key, value in quote_snapshot.items() if value is not None}
    if not quote_snapshot and target_quote:
        quote_snapshot = {
            "last_price": target_quote.get("last_price"),
            "open": target_quote.get("open"),
            "high": target_quote.get("high"),
            "low": target_quote.get("low"),
            "prev_close": target_quote.get("prev_close"),
            "volume": target_quote.get("volume"),
            "pct_change": target_quote.get("pct_change"),
            "change_amount": target_quote.get("change_amount"),
        }
        quote_snapshot = {key: value for key, value in quote_snapshot.items() if value is not None}
    if quote_snapshot:
        quote_snapshot["provider_observed_at"] = _now_iso()

    basics = {}
    if eastmoney_data:
        basics = {
            "industry": eastmoney_data.get("f127"),
            "listing_board": target_context.exchange or ("HKEX" if target_context.market is Market.HK else "SSE"),
            "inception_date": str(eastmoney_data.get("f189")) if eastmoney_data.get("f189") else None,
        }
        basics = {key: value for key, value in basics.items() if value not in (None, "")}

    ratios = {
        "pe_ttm": _to_float(eastmoney_data.get("f162"), scale=100),
        "pb": _to_float(eastmoney_data.get("f167"), scale=100),
        "market_cap": _to_float(eastmoney_data.get("f116")),
        "float_market_cap": _to_float(eastmoney_data.get("f117")),
        "turnover_ratio": _to_float(eastmoney_data.get("f168"), scale=100),
        "dividend_yield": _to_float(eastmoney_data.get("f173")),
    }
    used_tencent_ratio_fields = False
    if (ratios.get("pe_ttm") in (None, 0) or ratios.get("pb") in (None, 0)) and target_quote:
        if ratios.get("pe_ttm") in (None, 0) and target_quote.get("pe_ttm") not in (None, 0):
            ratios["pe_ttm"] = target_quote.get("pe_ttm")
            used_tencent_ratio_fields = True
        if ratios.get("pb") in (None, 0) and target_quote.get("pb") not in (None, 0):
            ratios["pb"] = target_quote.get("pb")
            used_tencent_ratio_fields = True
    ratios = {key: value for key, value in ratios.items() if value is not None}

    context = {}
    if eastmoney_data:
        context = {
            "industry": {"level_1": eastmoney_data.get("f127")} if eastmoney_data.get("f127") else {},
            "board": {"name": target_context.exchange or benchmark_name} if eastmoney_data.get("f127") else {},
            "concepts": [],
            "peers": [],
        }

    heat_snapshot = {
        "turnover": quote_snapshot.get("amount"),
        "turnover_ratio": quote_snapshot.get("turnover_ratio"),
        "volume": quote_snapshot.get("volume"),
    }
    if not any(value is not None for value in heat_snapshot.values()) and target_quote:
        heat_snapshot = {"volume": target_quote.get("volume")}
    heat_snapshot = {key: value for key, value in heat_snapshot.items() if value is not None}
    heat_metrics = {
        "target_pct_change": quote_snapshot.get("pct_change"),
        "target_change_amount": quote_snapshot.get("change_amount"),
    }
    heat_metrics = {key: value for key, value in heat_metrics.items() if value is not None}

    recent_bars = bars[-5:] if len(bars) > 5 else list(bars)
    history_bars = bars[-60:] if len(bars) > 5 else list(bars)
    price_metrics = _price_window_metrics(bars)

    benchmark_snapshot = {
        "benchmark_symbol": benchmark_quote.get("symbol") or benchmark_symbol,
        "benchmark_name": benchmark_quote.get("name") or benchmark_name,
        "benchmark_last_price": benchmark_quote.get("last_price"),
        "benchmark_pct_change": benchmark_quote.get("pct_change"),
        "benchmark_high": benchmark_quote.get("high"),
        "benchmark_low": benchmark_quote.get("low"),
        "benchmark_quote_time": benchmark_quote.get("timestamp"),
    }
    benchmark_snapshot = {key: value for key, value in benchmark_snapshot.items() if value is not None}
    relative_strength = _relative_strength(bars, benchmark_bars)
    benchmark_metrics = {
        "target_return_5d": _trailing_return(bars, 5),
        "target_return_20d": _trailing_return(bars, 20),
        "benchmark_return_5d": _trailing_return(benchmark_bars, 5),
        "benchmark_return_20d": _trailing_return(benchmark_bars, 20),
    }
    benchmark_metrics = {key: value for key, value in benchmark_metrics.items() if value is not None}

    dimension_attempts = {
        "D1": [eastmoney_attempt, target_quote_attempt],
        "D2": [tencent_bars_attempt],
        "D3": [eastmoney_attempt],
        "D4": [eastmoney_attempt, target_quote_attempt],
        "D5": [eastmoney_attempt],
        "D8": [eastmoney_attempt, target_quote_attempt],
        "D14": [benchmark_quote_attempt, benchmark_bars_attempt],
    }
    dimension_sources = {
        "D1": (["eastmoney_public"] if eastmoney_data else (["tencent_quote"] if quote_snapshot else [])),
        "D2": ["tencent_quote"] if recent_bars or history_bars else [],
        "D3": ["eastmoney_public"] if basics else [],
        "D4": (["eastmoney_public", "tencent_quote"] if ratios and used_tencent_ratio_fields else (["eastmoney_public"] if ratios else [])),
        "D5": ["eastmoney_public"] if context.get("industry") or context.get("board") else [],
        "D8": (["eastmoney_public"] if eastmoney_data else (["tencent_quote"] if heat_snapshot else [])),
        "D14": ["tencent_quote"] if benchmark_snapshot or any(relative_strength.values()) else [],
    }
    if d10_attempt is not None:
        dimension_attempts["D10"] = [d10_attempt]
        dimension_sources["D10"] = ["akshare"] if research_entries else []

    return AhRuntimeBundle(
        quote_snapshot=quote_snapshot,
        basics=basics,
        ratios=ratios,
        context=context,
        recent_bars=recent_bars,
        history_bars=history_bars,
        price_metrics=price_metrics,
        heat_snapshot=heat_snapshot,
        heat_metrics=heat_metrics,
        research_entries=research_entries,
        benchmark_snapshot=benchmark_snapshot,
        relative_strength=relative_strength,
        benchmark_metrics=benchmark_metrics,
        dimension_attempts=dimension_attempts,
        dimension_sources=dimension_sources,
    )

_JIN10_FLASH_KEYWORDS = (
    "fed",
    "ecb",
    "boj",
    "tariff",
    "sanction",
    "opec",
    "oil",
    "cpi",
    "ppi",
    "pmi",
    "payroll",
    "usd",
    "dollar",
    "treasury",
    "yield",
    "geopolit",
    "conflict",
    "war",
    "关税",
    "制裁",
    "原油",
    "油价",
    "地缘",
    "美联储",
    "欧洲央行",
    "日本央行",
    "美元",
    "收益率",
)
_REGION_HINTS = {
    "us": "US",
    "united states": "US",
    "美国": "US",
    "euro": "EU",
    "ecb": "EU",
    "europe": "EU",
    "欧元区": "EU",
    "欧洲": "EU",
    "uk": "UK",
    "britain": "UK",
    "japan": "JP",
    "boj": "JP",
    "日本": "JP",
    "china": "CN",
    "中国": "CN",
    "hong kong": "HK",
    "香港": "HK",
    "middle east": "Middle East",
    "中东": "Middle East",
    "opec": "Global",
}
_JIN10_ETF_SPECS = (
    {
        "attr_id": 1,
        "canonical_id": "etf.us.gld",
        "symbol": "GLD",
        "display_name": "SPDR Gold Shares",
    },
    {
        "attr_id": 2,
        "canonical_id": "etf.us.slv",
        "symbol": "SLV",
        "display_name": "iShares Silver Trust",
    },
)


def _text_blob(*values: Any) -> str:
    return " ".join(str(value) for value in values if isinstance(value, str) and value.strip())


def _region_from_text(*values: Any) -> str:
    blob = _text_blob(*values).lower()
    for needle, region in _REGION_HINTS.items():
        if needle in blob:
            return region
    return "Global"


def _impact_channels(text: str) -> list[str]:
    lowered = text.lower()
    channels: list[str] = []
    for channel, needles in {
        "rates": ("yield", "treasury", "cpi", "ppi", "pmi", "payroll", "利率", "收益率"),
        "fx": ("usd", "dollar", "fx", "汇率", "美元"),
        "commodities": ("oil", "opec", "gold", "silver", "原油", "油价", "黄金", "白银"),
        "equities": ("tariff", "sanction", "export", "关税", "制裁", "股"),
    }.items():
        if any(needle in lowered for needle in needles):
            channels.append(channel)
    return channels or ["equities"]


def _risk_bias(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("tariff", "sanction", "conflict", "war", "opec", "关税", "制裁", "冲突", "战争")):
        return "risk_off"
    if any(token in lowered for token in ("cool", "de-escalat", "ceasefire", "回落", "缓和", "停火")):
        return "risk_on"
    return "mixed"


def _urgency(text: str, *, weight: float = 0.5, star: Any = None) -> float:
    score = weight
    if isinstance(star, (int, float, str)) and _to_float(star) is not None:
        score = max(score, min(1.0, (_to_float(star) or 0) / 5))
    if any(token in text.lower() for token in ("tariff", "sanction", "conflict", "war", "关税", "制裁", "冲突")):
        score = max(score, 0.82)
    return round(min(score, 1.0), 2)


def _d16_event(
    *,
    event_id: str,
    title: str,
    source: str,
    event_time: str | None,
    region: str,
    category: str,
    summary: str | None = None,
    evidence_refs: list[str] | None = None,
    uncertainty_flags: list[str] | None = None,
) -> dict[str, Any]:
    text = _text_blob(title, summary)
    return {
        "event_id": event_id,
        "event_time": event_time,
        "region": region,
        "category": category,
        "title": title,
        "source": source,
        "summary": summary,
        "impact_channels": _impact_channels(text),
        "affected_markets": ["cn_a", "hk"],
        "derived_metrics": {
            "global_risk_bias": _risk_bias(text),
            "urgency_score": _urgency(text),
        },
        "evidence_refs": evidence_refs or [],
        "uncertainty_flags": uncertainty_flags or [],
    }


def _fetch_jin10_macro_bundle(target_context: TargetContext) -> dict[str, Any]:
    date_str = datetime.now().date().isoformat()
    events: list[dict[str, Any]] = []
    macro_releases: list[str] = []
    policy_risk_events: list[str] = []
    holiday_context: list[str] = []
    background_explainers: list[str] = []
    uncertainty_flags: list[str] = []

    calendar_rows = fetch_jin10_calendar(date_str)
    for row in calendar_rows[:8]:
        title = _text_blob(row.get("country"), row.get("indicator_name") or row.get("name") or row.get("event_name"), row.get("time_period") or row.get("period"))
        if not title:
            continue
        actual = row.get("actual") or row.get("actual_value")
        forecast = row.get("forecast") or row.get("consensus")
        summary = _text_blob(f"actual={actual}" if actual else None, f"forecast={forecast}" if forecast else None)
        macro_releases.append(title if not summary else f"{title} | {summary}")
        events.append(
            _d16_event(
                event_id=f"jin10-calendar-{row.get('data_id') or row.get('id') or len(events)+1}",
                title=title,
                source="jin10_calendar",
                event_time=row.get("pub_time") or row.get("time") or row.get("public_time"),
                region=_region_from_text(row.get("country"), title),
                category="macro_release",
                summary=summary or None,
                evidence_refs=[f"jin10://calendar/{row.get('data_id') or row.get('id')}"] if row.get("data_id") or row.get("id") else [],
            )
        )

    event_rows = fetch_jin10_events(date_str)
    for row in event_rows[:8]:
        if target_context.market.value in {"cn_a", "hk"} and row.get("country") in {"中国", "香港"}:
            continue
        title = row.get("event_content") or row.get("title") or row.get("content") or row.get("event") or row.get("name")
        title = title if isinstance(title, str) else _text_blob(row.get("country"), row.get("event_content") or row.get("content"))
        title = " ".join(title.strip().split()) if title else ""
        if not title:
            continue
        policy_risk_events.append(title)
        events.append(
            _d16_event(
                event_id=f"jin10-event-{row.get('id') or len(events)+1}",
                title=title,
                source="jin10_event",
                event_time=row.get("event_time") or row.get("pub_time") or row.get("time"),
                region=_region_from_text(row.get("country"), title),
                category="policy" if any(token in title.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "geopolitical",
                summary=row.get("note") if isinstance(row.get("note"), str) else (row.get("remark") if isinstance(row.get("remark"), str) else None),
                evidence_refs=[f"jin10://event/{row.get('id')}"] if row.get("id") else [],
            )
        )

    for row in fetch_jin10_flash(page=1)[:40]:
        content = row.get("content") or row.get("data") or row.get("title") or ""
        if isinstance(content, dict):
            text = " ".join(str(content.get(key) or "") for key in ("title", "content", "source") if content.get(key))
        else:
            text = " ".join(str(content).split())
        if not text or not any(keyword in text.lower() for keyword in _JIN10_FLASH_KEYWORDS):
            continue
        policy_risk_events.append(text)
        events.append(
            _d16_event(
                event_id=f"jin10-flash-{row.get('id') or len(events)+1}",
                title=text[:220],
                source="jin10_flash",
                event_time=row.get("time") or row.get("created_at"),
                region=_region_from_text(text),
                category="policy" if any(token in text.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "risk_event",
                uncertainty_flags=["flash_heuristic_filter"],
            )
        )
        if len(events) >= 12:
            break

    try:
        holiday_payload = fetch_jin10_holidays()
        holiday_rows = holiday_payload.get("data") or holiday_payload.get("holiday") or holiday_payload.get("list") or []
        for row in holiday_rows[:10]:
            if target_context.market.value in {"cn_a", "hk"} and row.get("country") in {"中国", "香港"}:
                continue
            title = _text_blob(row.get("country") or row.get("region"), row.get("name") or row.get("holiday_name"), row.get("description"))
            if not title:
                continue
            holiday_context.append(title)
            events.append(
                _d16_event(
                    event_id=f"jin10-holiday-{row.get('id') or len(events)+1}",
                    title=title,
                    source="jin10_holiday",
                    event_time=row.get("date") or row.get("day"),
                    region=_region_from_text(title),
                    category="holiday",
                    summary=row.get("description") if isinstance(row.get("description"), str) else None,
                    evidence_refs=[f"jin10://holiday/{row.get('id')}"] if row.get("id") else [],
                )
            )
    except Exception:
        uncertainty_flags.append("jin10_holiday_partial")

    try:
        listing = fetch_jin10_xnews_listing(section_id=53, page=1)
        for item in listing[:3]:
            detail = fetch_jin10_xnews_detail(item["article_id"])
            title = detail.get("title") or item.get("title")
            if not title:
                continue
            summary = detail.get("summary") or detail.get("content")
            background_explainers.append(title if not summary else f"{title} | {summary[:120]}")
            events.append(
                _d16_event(
                    event_id=f"jin10-xnews-{item['article_id']}",
                    title=title,
                    source="jin10_xnews",
                    event_time=detail.get("published_at"),
                    region=_region_from_text(title, summary),
                    category="background_explainer",
                    summary=summary[:280] if isinstance(summary, str) else None,
                    evidence_refs=[detail.get("url")] if detail.get("url") else [],
                )
            )
    except Exception:
        uncertainty_flags.append("jin10_xnews_partial")

    return {
        "target_context": target_context,
        "overview": "Jin10 public-only macro context highlights scheduled releases, policy / geopolitical shocks, holiday timing, and long-form explainers.",
        "events": events,
        "macro_releases": macro_releases[:6],
        "policy_risk_events": policy_risk_events[:6],
        "holiday_context": holiday_context[:4],
        "background_explainers": background_explainers[:3],
        "derived_metrics": {
            "global_risk_bias": next((event["derived_metrics"]["global_risk_bias"] for event in events if event.get("derived_metrics")), "mixed"),
            "urgency_score": max((event["derived_metrics"].get("urgency_score") or 0 for event in events if event.get("derived_metrics")), default=0.0),
        },
        "uncertainty_flags": uncertainty_flags,
        "source_providers": ["jin10_public_macro"],
        "attempted_providers": ["jin10_public_macro"],
    }


def _series_last_change_pct(close) -> float | None:
    if len(close) < 2:
        return None
    latest = float(close.iloc[-1])
    prev = float(close.iloc[-2])
    if prev == 0:
        return None
    return round((latest - prev) / prev * 100, 4)


def _price_like_from_series(close) -> dict[str, Any]:
    if close is None or close.empty:
        return {}

    latest = float(close.iloc[-1])

    def trailing(days: int) -> float | None:
        if len(close) <= days:
            return None
        base = float(close.iloc[-days - 1])
        if base == 0:
            return None
        return round((latest - base) / base * 100, 4)

    def gap(window: int) -> float | None:
        if len(close) < window:
            return None
        ma = float(close.tail(window).mean())
        if ma == 0:
            return None
        return round((latest - ma) / ma * 100, 4)

    return {
        "latest_value": latest,
        "change_5d": trailing(5),
        "change_20d": trailing(20),
        "change_60d": trailing(60),
        "vs_ma20_pct": gap(20),
        "vs_ma60_pct": gap(60),
        "provider_observed_at": _now_iso(),
    }


def _fred_history(series_id: str):
    import pandas as pd

    df = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    date_col = "DATE" if "DATE" in df.columns else ("observation_date" if "observation_date" in df.columns else df.columns[0])
    value_col = [column for column in df.columns if column != date_col][0]
    df = df.rename(columns={date_col: "date", value_col: "value"})
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value"])
    if df.empty:
        raise LiveFetchError(f"fred series {series_id} returned no usable rows")
    return df[["date", "value"]]


def _fred_last(series_id: str) -> tuple[float | None, str | None]:
    df = _fred_history(series_id)
    last = df.iloc[-1]
    return float(last["value"]), str(last["date"])


def _fred_equity_entry(spec: dict[str, str]) -> dict[str, Any]:
    df = _fred_history(spec["series"])
    price_like = _price_like_from_series(df["value"])
    if not price_like:
        return {}
    price_like["as_of_date"] = str(df.iloc[-1]["date"])
    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "target_market": spec["target_market"],
        "region": spec["region"],
        "provider": "fred",
        "price_like": price_like,
    }


def _fetch_fred_bundle() -> dict[str, Any]:
    us2y_df = _fred_history("DGS2")
    us10y_df = _fred_history("DGS10")
    broad_usd_df = _fred_history("DTWEXBGS")
    vix_df = _fred_history("VIXCLS")

    us2y_last = us2y_df.iloc[-1]
    us10y_last = us10y_df.iloc[-1]
    broad_usd_last = broad_usd_df.iloc[-1]
    vix_last = vix_df.iloc[-1]

    equity_indices = [entry for entry in (_fred_equity_entry(spec) for spec in _D17_FRED_EQUITY_SPECS) if entry]

    return {
        "equity_indices": equity_indices,
        "rates": {
            "us2y": {"canonical_id": "rate.us.2y", "symbol": "UST2Y", "display_name": "US 2Y Treasury Yield", "series": "DGS2", "last": float(us2y_last["value"]), "unit": "pct", "as_of_date": str(us2y_last["date"]), "provider": "fred"},
            "us10y": {"canonical_id": "rate.us.10y", "symbol": "UST10Y", "display_name": "US 10Y Treasury Yield", "series": "DGS10", "last": float(us10y_last["value"]), "unit": "pct", "as_of_date": str(us10y_last["date"]), "provider": "fred"},
        },
        "fx": {
            "broad_usd_proxy": {"canonical_id": "fx.us.broad_usd_proxy", "symbol": "DTWEXBGS", "display_name": "Broad USD Index Proxy", "series": "DTWEXBGS", "last": float(broad_usd_last["value"]), "as_of_date": str(broad_usd_last["date"]), "is_proxy": True, "provider": "fred"}
        },
        "volatility": {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "VIXCLS",
                "display_name": "CBOE Volatility Index",
                "last": float(vix_last["value"]),
                "change_pct": _series_last_change_pct(vix_df["value"]),
                "as_of_date": str(vix_last["date"]),
                "provider_observed_at": _now_iso(),
                "provider": "fred",
            },
            "vix_backup": {},
        },
    }


def _yf_download_batch(symbols: list[str]):
    import yfinance as yf

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        hist = yf.download(
            " ".join(symbols),
            period="3mo",
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
            group_by="ticker",
        )
    logs = f"{stdout.getvalue()}\n{stderr.getvalue()}"
    if hist is None or hist.empty:
        if "Too Many Requests" in logs or "YFRateLimitError" in logs:
            raise LiveFetchError("yfinance rate limited")
        raise LiveFetchError("yfinance returned no usable history")
    return hist


def _yf_close_from_history(hist, symbol: str):
    import pandas as pd

    if hist is None or hist.empty:
        return pd.Series(dtype=float)
    frame = None
    if isinstance(hist.columns, pd.MultiIndex):
        if symbol not in hist.columns.get_level_values(0):
            return pd.Series(dtype=float)
        frame = hist[symbol]
    else:
        frame = hist
    if frame is None or "Close" not in frame:
        return pd.Series(dtype=float)
    close = pd.to_numeric(frame["Close"], errors="coerce").dropna()
    return close if not close.empty else pd.Series(dtype=float)


def _yf_equity_entry(spec: dict[str, str], close) -> dict[str, Any]:
    price_like = _price_like_from_series(close)
    if not price_like:
        return {}
    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "target_market": spec["target_market"],
        "region": spec["region"],
        "provider": "yfinance",
        "price_like": price_like,
    }


def _fetch_yfinance_bundle() -> dict[str, Any]:
    symbols = [spec["symbol"] for spec in _D17_YFINANCE_EQUITY_SPECS] + ["^VIX"]
    hist = _yf_download_batch(symbols)

    equity_indices = []
    for spec in _D17_YFINANCE_EQUITY_SPECS:
        close = _yf_close_from_history(hist, spec["symbol"])
        entry = _yf_equity_entry(spec, close)
        if entry:
            equity_indices.append(entry)

    vix_close = _yf_close_from_history(hist, "^VIX")
    volatility = {"vix": {}, "vix_backup": {}}
    if not vix_close.empty:
        volatility = {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "^VIX",
                "display_name": "CBOE Volatility Index",
                "last": float(vix_close.iloc[-1]),
                "change_pct": _series_last_change_pct(vix_close),
                "provider_observed_at": _now_iso(),
                "provider": "yfinance",
            },
            "vix_backup": {},
        }

    if not equity_indices and not volatility.get("vix"):
        raise LiveFetchError("yfinance primary family unavailable")
    return {"equity_indices": equity_indices, "volatility": volatility}


def _entry_identity_key(entry: dict[str, Any]) -> str:
    for key in ("canonical_id", "display_name", "symbol"):
        value = entry.get(key)
        if isinstance(value, str) and value:
            return value
    raise LiveFetchError("global equity entry missing identity fields")


def _merge_equity_indices(*collections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for collection in collections:
        for entry in collection or []:
            if not isinstance(entry, dict) or not entry:
                continue
            key = _entry_identity_key(entry)
            incoming = dict(entry)
            incoming_price_like = dict(incoming.get("price_like") or {})
            current = merged.get(key)
            if current is None:
                payload = dict(incoming)
                payload["price_like"] = incoming_price_like
                merged[key] = payload
                continue
            current_price_like = dict(current.get("price_like") or {})
            for field, value in incoming_price_like.items():
                if current_price_like.get(field) is None and value is not None:
                    current_price_like[field] = value
            current["price_like"] = current_price_like
            for field in ("target_market", "region", "provider"):
                if current.get(field) in {None, ""} and incoming.get(field) not in {None, ""}:
                    current[field] = incoming[field]
    return list(merged.values())


def _merge_volatility_blocks(primary: dict[str, Any] | None, backup: dict[str, Any] | None) -> dict[str, Any]:
    primary = primary or {}
    backup = backup or {}
    primary_vix = dict(primary.get("vix") or {})
    primary_backup = dict(primary.get("vix_backup") or {})
    backup_vix = dict(backup.get("vix") or {})
    backup_backup = dict(backup.get("vix_backup") or {})
    return {
        "vix": primary_vix or backup_vix,
        "vix_backup": primary_backup or (backup_vix if primary_vix else backup_backup),
    }


def _frame_pick(frame, *, codes: tuple[str, ...] = (), exact_names: tuple[str, ...] = (), name_tokens: tuple[str, ...] = ()): 
    subset = frame[frame["代码"].astype(str).isin(codes)] if codes else frame.iloc[0:0]
    if subset.empty and exact_names:
        subset = frame[frame["名称"].astype(str).isin(exact_names)]
    if subset.empty and name_tokens:
        mask = frame["名称"].astype(str).str.contains("|".join(name_tokens), case=False, na=False)
        subset = frame[mask]
    if subset.empty:
        return None
    subset = subset.copy()
    subset["最新价_num"] = subset["最新价"].apply(_to_float)
    prev_col = "昨结" if "昨结" in subset.columns else ("昨收价" if "昨收价" in subset.columns else None)
    subset["昨结_num"] = subset[prev_col].apply(_to_float) if prev_col else None
    subset["持仓量_num"] = subset.get("持仓量", 0).apply(_to_float) if "持仓量" in subset.columns else 0
    subset = subset.sort_values(by=["最新价_num", "昨结_num", "持仓量_num"], ascending=False, na_position="last")
    return subset.iloc[0]


def _last_with_fallback(row) -> tuple[float | None, str]:
    latest = _to_float(row.get("最新价"))
    if latest is not None:
        return latest, "latest"
    return _to_float(row.get("昨结") if row.get("昨结") is not None else row.get("昨收价")), "latest_close"


def _fetch_akshare_bundle() -> dict[str, Any]:
    import akshare as ak

    index_df = ak.index_global_spot_em()
    futures_df = ak.futures_global_spot_em()

    def spot_entry(spec: dict[str, Any]) -> dict[str, Any] | None:
        row = _frame_pick(index_df, codes=tuple(spec.get("codes") or ()), exact_names=tuple(spec.get("exact_names") or ()))
        if row is None:
            return None
        return {
            "canonical_id": spec["canonical_id"],
            "symbol": spec["symbol"],
            "display_name": spec["display_name"],
            "target_market": spec["target_market"],
            "region": spec["region"],
            "provider": "akshare",
            "price_like": {"latest_value": _to_float(row.get("最新价")), "provider_observed_at": _now_iso()},
        }

    equity_indices = [entry for entry in (spot_entry(spec) for spec in _D17_AKSHARE_EQUITY_SPECS) if entry is not None]

    dxy_row = _frame_pick(index_df, codes=("UDI",), exact_names=("美元指数",))
    dxy_last = _to_float(dxy_row.get("最新价")) if dxy_row is not None else None
    dxy_change_pct = _to_float(dxy_row.get("涨跌幅")) if dxy_row is not None else None

    def futures_entry(*, codes: tuple[str, ...], names: tuple[str, ...], symbol: str, display_name: str, canonical_id: str, category: str | None = None, region: str | None = None, history_status: str | None = None):
        row = _frame_pick(futures_df, codes=codes, name_tokens=names)
        if row is None:
            return None
        last, observation_type = _last_with_fallback(row)
        payload = {"canonical_id": canonical_id, "symbol": symbol, "display_name": display_name, "last": last, "change_pct": _to_float(row.get("涨跌幅")), "provider": "akshare", "provider_observed_at": _now_iso(), "observation_type": observation_type}
        if category is not None:
            payload["category"] = category
        if region is not None:
            payload["region"] = region
        if history_status is not None:
            payload["history_status"] = history_status
        return payload

    return {
        "equity_indices": equity_indices,
        "fx": {"dxy": {"canonical_id": "fx.us.dxy", "symbol": "DXY", "display_name": "US Dollar Index", "last": dxy_last, "change_pct": dxy_change_pct, "provider_observed_at": _now_iso(), "provider": "akshare"} if dxy_last is not None else {}},
        "index_futures": [item for item in [
            futures_entry(codes=("ES00Y",), names=("E-MINI标普500指数期货连续",), symbol="ES=F", display_name="E-mini S&P 500", canonical_id="futures.us.es_continuous", region="US"),
            futures_entry(codes=("NQ00Y",), names=("E-MINI纳斯达克100指数期货连续",), symbol="NQ=F", display_name="E-mini Nasdaq 100", canonical_id="futures.us.nq_continuous", region="US"),
            futures_entry(codes=("YM00Y",), names=("小型道琼斯指数期货连续",), symbol="YM=F", display_name="Mini Dow Jones", canonical_id="futures.us.ym_continuous", region="US"),
        ] if item is not None],
        "commodities": [item for item in [
            futures_entry(codes=("GC00Y",), names=("COMEX黄金连续",), symbol="GC=F", display_name="Gold", canonical_id="commodity.xauusd.futures", category="precious_metal"),
            futures_entry(codes=("SI00Y",), names=("COMEX白银连续",), symbol="SI=F", display_name="Silver", canonical_id="commodity.xagusd.futures", category="precious_metal"),
            futures_entry(codes=("CL00Y",), names=("NYMEX原油连续",), symbol="CL=F", display_name="WTI", canonical_id="commodity.wti.futures", category="energy", history_status="partial"),
            futures_entry(codes=(), names=("布伦特原油",), symbol="BZ=F", display_name="Brent", canonical_id="commodity.brent.futures", category="energy", history_status="partial"),
        ] if item is not None],
    }


def _jin10_etf_entry(spec: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any] | None:
    keys = payload.get("keys") or []
    values = payload.get("values") or []
    if not keys or not values:
        return None

    latest_row = values[0]
    if not isinstance(latest_row, list):
        return None

    headers = [item.get("name") if isinstance(item, dict) else None for item in keys]
    row_map = {
        str(header): latest_row[idx]
        for idx, header in enumerate(headers)
        if isinstance(header, str) and idx < len(latest_row)
    }
    latest_value = _to_float(row_map.get("总库存"))
    if latest_value is None:
        return None

    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "metric": "holdings_ton",
        "latest_value": latest_value,
        "change_1d": _to_float(row_map.get("增持/减持")),
        "as_of_date": str(row_map.get("日期")) if row_map.get("日期") is not None else None,
        "total_value_usd": _to_float(row_map.get("总价值")),
        "provider": "jin10_etf_flows",
    }


def _fetch_jin10_etf_bundle() -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    last_exc: Exception | None = None

    for spec in _JIN10_ETF_SPECS:
        try:
            dates = fetch_jin10_etf_dates(attr_id=spec["attr_id"])
            if not dates:
                continue
            payload = fetch_jin10_etf_report(attr_id=spec["attr_id"], max_date=dates[0])
            entry = _jin10_etf_entry(spec, payload)
            if entry is not None:
                entries.append(entry)
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            last_exc = exc
            continue

    if entries:
        return {"etf_flows": entries}
    if last_exc is not None:
        raise LiveFetchError(f"jin10 etf flow fetch failed: {type(last_exc).__name__}: {last_exc}")
    return {"etf_flows": []}


def _derive_global_metrics(global_inputs: dict[str, Any]) -> dict[str, Any]:
    equities = global_inputs.get("equity_indices") or []
    fx = global_inputs.get("fx") or {}
    rates = global_inputs.get("rates") or {}
    dxy = (fx.get("dxy") or {}).get("last")
    us10y = (rates.get("us10y") or {}).get("last")
    us2y = (rates.get("us2y") or {}).get("last")
    positive = sum(1 for entry in equities if ((entry.get("price_like") or {}).get("change_5d") or 0) > 0)
    negative = sum(1 for entry in equities if ((entry.get("price_like") or {}).get("change_5d") or 0) < 0)
    if negative > positive or (dxy is not None and dxy >= 104.5):
        risk_mode = "risk_off"
    elif positive > negative and (dxy is None or dxy < 103.0):
        risk_mode = "risk_on"
    else:
        risk_mode = "mixed"
    return {
        "global_risk_mode": risk_mode,
        "asia_open_pressure": "watch_usd_and_rates",
        "commodity_shock_signal": "monitor_energy" if len(global_inputs.get("commodities") or []) < 4 else "stable",
        "block_recency": {
            "equity_indices": _now_iso() if equities else None,
            "fx": _now_iso() if fx else None,
            "rates": (rates.get("us10y") or {}).get("as_of_date") or (rates.get("us2y") or {}).get("as_of_date"),
        },
        "curve_10y_2y_bps": round(((us10y - us2y) * 100), 4) if us10y is not None and us2y is not None else None,
    }



def _global_input_providers(global_inputs: dict[str, Any]) -> list[str]:
    providers: list[str] = []
    seen: set[str] = set()

    def add(value: Any) -> None:
        if not isinstance(value, str) or not value or value in seen:
            return
        seen.add(value)
        providers.append(value)

    for entry in global_inputs.get("equity_indices") or []:
        add(entry.get("provider"))
    for entry in global_inputs.get("index_futures") or []:
        add(entry.get("provider"))
    for entry in global_inputs.get("commodities") or []:
        add(entry.get("provider"))
    for entry in global_inputs.get("etf_flows") or []:
        add(entry.get("provider"))
    for key in ["dxy", "broad_usd_proxy"]:
        add(((global_inputs.get("fx") or {}).get(key) or {}).get("provider"))
    for key in ["us2y", "us10y"]:
        add(((global_inputs.get("rates") or {}).get(key) or {}).get("provider"))
    if (global_inputs.get("volatility") or {}).get("vix"):
        add(((global_inputs.get("volatility") or {}).get("vix") or {}).get("provider"))
    add("local_derived")
    return providers

def fetch_external_runtime_bundle(target_context: TargetContext) -> ExternalRuntimeBundle:
    macro_bundle, d16_attempt = _attempt("jin10_public_macro", lambda: _fetch_jin10_macro_bundle(target_context), detail="Jin10 public-only macro context route executed")
    yfinance_bundle, yfinance_attempt = _attempt("yfinance", _fetch_yfinance_bundle, detail="yfinance global regime route executed")
    fred_bundle, fred_attempt = _attempt("fred", _fetch_fred_bundle, detail="FRED rates / broad USD route executed")
    akshare_bundle, akshare_attempt = _attempt("akshare", _fetch_akshare_bundle, detail="AKShare global board route executed")
    jin10_etf_bundle, jin10_etf_attempt = _attempt("jin10_etf_flows", _fetch_jin10_etf_bundle, detail="Jin10 ETF DataCenter route executed")

    macro_bundle = macro_bundle or {"target_context": target_context, "events": [], "macro_releases": [], "policy_risk_events": [], "holiday_context": [], "background_explainers": [], "derived_metrics": {}, "attempted_providers": ["jin10_public_macro"]}
    yfinance_bundle = yfinance_bundle or {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}}
    fred_bundle = fred_bundle or {"equity_indices": [], "rates": {}, "fx": {}, "volatility": {"vix": {}, "vix_backup": {}}}
    akshare_bundle = akshare_bundle or {"equity_indices": [], "fx": {}, "index_futures": [], "commodities": []}
    jin10_etf_bundle = jin10_etf_bundle or {"etf_flows": []}

    global_inputs = {
        "target_context": target_context,
        "equity_indices": _merge_equity_indices(
            list(yfinance_bundle.get("equity_indices") or []),
            list(fred_bundle.get("equity_indices") or []),
            list(akshare_bundle.get("equity_indices") or []),
        ),
        "index_futures": list(akshare_bundle.get("index_futures") or []),
        "volatility": _merge_volatility_blocks(
            yfinance_bundle.get("volatility") or {"vix": {}, "vix_backup": {}},
            fred_bundle.get("volatility") or {"vix": {}, "vix_backup": {}},
        ),
        "fx": {**(fred_bundle.get("fx") or {}), **(akshare_bundle.get("fx") or {})},
        "rates": fred_bundle.get("rates") or {},
        "commodities": list(akshare_bundle.get("commodities") or []),
        "etf_flows": list(jin10_etf_bundle.get("etf_flows") or []),
        "provider_stack": ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
        "derived_metrics": {},
        "uncertainty_flags": ["exact_dxy_history_partial"],
    }
    if not (global_inputs["volatility"].get("vix") or {}).get("last"):
        global_inputs["uncertainty_flags"].append("vix_primary_unavailable")
    global_inputs["derived_metrics"] = _derive_global_metrics(global_inputs)

    dimension_attempts = {
        "D16": [d16_attempt],
        "D17": [yfinance_attempt, fred_attempt, akshare_attempt, jin10_etf_attempt],
    }
    dimension_sources = {
        "D16": ["jin10_public_macro"] if macro_bundle.get("events") or macro_bundle.get("macro_releases") or macro_bundle.get("policy_risk_events") else [],
        "D17": _global_input_providers(global_inputs),
    }
    return ExternalRuntimeBundle(macro_bundle=macro_bundle, global_inputs=global_inputs, dimension_attempts=dimension_attempts, dimension_sources=dimension_sources)
