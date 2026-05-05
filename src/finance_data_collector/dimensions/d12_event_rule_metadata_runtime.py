from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.market import _market_label_for_margin_ratio
from finance_data_collector.runtime.support.parse import (
    _akshare_module,
    _candidate_trade_dates,
    _clean_metric,
    _clean_text,
    _dataframe_records,
    _dataframe_symbol_rows,
    _format_date_text,
    _now_iso,
    _numeric_code,
    _row_number,
    _row_text,
    _run_silently,
)

_D12_ACTION_COLUMNS = (
    "股票代码",
    "最新公告日期",
    "预案公告日",
    "除权除息日",
    "股权登记日",
    "报告期",
    "现金分红-现金分红比例描述",
    "方案进度",
    "现金分红-现金分红比例",
    "送转股份-送股比例",
    "送转股份-转股比例",
)

_D12_NOTICE_COLUMNS = (
    "代码",
    "名称",
    "公告标题",
    "公告类型",
    "公告日期",
    "网址",
)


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
        "price_limit_pct": _a_share_price_limit_pct(target_context),
        "governance_basis": "local_market_rules",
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



_CINFO_EARNINGS_URL = "http://www.cninfo.com.cn/new/information/getPrbookInfo"


def _cninfo_section_time(period: str) -> str:
    """Map report-period label to cninfo sectionTime, e.g. '2026一季' → '2026-03-31'."""
    year = period[:4]
    suffix = period[4:] if len(period) > 4 else period
    mapping = {
        "一季": "-03-31",
        "半年报": "-06-30",
        "三季": "-09-30",
        "年报": "-12-31",
    }
    for key, end_date in mapping.items():
        if suffix == key or period.endswith(key):
            return f"{year}{end_date}"
    return f"{year}-12-31"


# cninfo API raw field → D12 column name (positional mapping from akshare source)
_CINFO_FIELD_MAP: dict[str, str] = {
    "seccode": "股票代码",
    "secname": "股票简称",
    "f002d_0102": "首次预约",
    "f006d_0102": "实际披露",
    "f003d_0102": "初次变更",
    "f004d_0102": "二次变更",
    "f005d_0102": "三次变更",
}


def _cninfo_earnings_row(code: str, period: str) -> dict[str, Any] | None:
    """Fetch a single stock's earnings-disclosure record from cninfo.

    Uses stockCode filter at the API level instead of pulling
    full-market data and filtering locally.
    """
    section_time = _cninfo_section_time(period)
    params = {
        "sectionTime": section_time,
        "firstTime": "",
        "lastTime": "",
        "market": "szsh",
        "stockCode": code,
        "orderClos": "",
        "isDesc": "",
        "pagesize": "10000",
        "pagenum": "1",
    }
    try:
        r = httpx.post(_CINFO_EARNINGS_URL, params=params, timeout=10.0, follow_redirects=True)
        r.raise_for_status()
        payload: dict[str, Any] = r.json()
        items: list[dict[str, Any]] = payload.get("prbookinfos", [])
    except Exception:
        return None
    if not items:
        return None
    raw = items[0]
    return {cn_name: raw.get(raw_key) for raw_key, cn_name in _CINFO_FIELD_MAP.items()}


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



def _target_local_today(target_context: TargetContext) -> date:
    timezone_name = _clean_text(getattr(target_context, "timezone", None))
    if timezone_name is not None:
        try:
            return datetime.now(ZoneInfo(timezone_name)).date()
        except Exception:
            pass
    return datetime.now(timezone.utc).date()



def _target_recent_window(target_context: TargetContext, *, lookback_days: int) -> tuple[str, str]:
    market_today = _target_local_today(target_context)
    start_date = market_today - timedelta(days=lookback_days)
    return start_date.strftime("%Y%m%d"), market_today.strftime("%Y%m%d")



def _date_is_today_or_future(value: str | None, *, today: date | None = None) -> bool:
    date_text = _format_date_text(value)
    if date_text is None:
        return False
    baseline = today.isoformat() if today is not None else datetime.now(timezone.utc).date().isoformat()
    return date_text >= baseline



def _fetch_a_share_notice_rows(target_context: TargetContext, *, lookback_days: int = 130) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    ak = _akshare_module()
    fetcher = getattr(ak, "stock_individual_notice_report", None)
    if fetcher is None:
        return []

    symbol = _numeric_code(target_context.symbol)
    candidate_windows = []
    for days in (lookback_days, min(lookback_days, 160), 120):
        if days > 0 and days not in candidate_windows:
            candidate_windows.append(days)

    for candidate_days in candidate_windows:
        begin_date, end_date = _target_recent_window(target_context, lookback_days=candidate_days)
        try:
            notice_df = _run_silently(
                lambda: fetcher(
                    security=symbol,
                    symbol="全部",
                    begin_date=begin_date,
                    end_date=end_date,
                )
            )
        except Exception:
            continue
        if notice_df is None or getattr(notice_df, "empty", True):
            continue

        trimmed_df = notice_df
        columns = list(getattr(trimmed_df, "columns", ()))
        retained_columns = [column for column in _D12_NOTICE_COLUMNS if column in columns]
        if retained_columns and hasattr(trimmed_df, "loc"):
            trimmed_df = trimmed_df.loc[:, retained_columns]

        rows = _dataframe_symbol_rows(trimmed_df, symbol)
        if not rows:
            rows = _dataframe_records(trimmed_df)

        return sorted(
            rows,
            key=lambda row: _sort_key_desc(row.get("公告日期"), row.get("公告标题")),
            reverse=True,
        )

    return []



def _d12_buyback_action_type(*, title: str | None, notice_type: str | None) -> str | None:
    text = " ".join(part for part in (_clean_text(notice_type), _clean_text(title)) if part)
    if "回购" not in text:
        return None
    if "回购报告书" in text:
        return "repurchase_report"
    if "回购预案" in text or "回购方案" in text:
        return "repurchase_plan"
    if "首次回购" in text:
        return "initial_repurchase_progress"
    if "实施结果" in text or "注销完成" in text:
        return "repurchase_completion"
    if "价格上限" in text or "方案修订" in text or "调整" in text:
        return "repurchase_plan_adjustment"
    if "通知债权人" in text:
        return "creditor_notification"
    if "前十大股东" in text:
        return "shareholder_snapshot_for_repurchase"
    return "repurchase_progress"



def _d12_other_corporate_action_type(*, title: str | None, notice_type: str | None) -> str | None:
    title_text = _clean_text(title) or ""
    notice_text = _clean_text(notice_type) or ""
    text = f"{notice_text} {title_text}"

    if "回购" in text or "分红" in text or "权益分派" in text or "利润分配" in text:
        return None
    if "停牌" in text or "复牌" in text:
        return "halt_resume"
    if "风险提示" in text:
        return "risk_warning"
    if "股东/实际控制人股份增持" in notice_text or ("增持" in text and "股东" in text):
        return "shareholder_increase"
    if "股东/实际控制人股份减持" in notice_text or ("减持" in text and "股东" in text):
        return "shareholder_decrease"
    if "召开股东大会通知" in notice_text:
        return "shareholder_meeting_notice"
    if "股东大会决议公告" in notice_text:
        return "shareholder_meeting_resolution"
    if "资产重组" in notice_text or "重组" in title_text:
        return "asset_restructuring"
    if "信息变更" in notice_text or "简称变更" in text or "更名" in text:
        return "information_change"
    if "议事规则" in text or "实施细则" in notice_text:
        return "governance_rule_change"
    if "股权激励" in text:
        return "equity_incentive"
    return None



def _fetch_a_share_actions(target_context: TargetContext) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    actions_df = _run_silently(lambda: ak.stock_fhps_detail_em(symbol=symbol))
    if actions_df is None or getattr(actions_df, "empty", True):
        return []

    trimmed_df = actions_df
    columns = list(getattr(trimmed_df, "columns", ()))
    retained_columns = [column for column in _D12_ACTION_COLUMNS if column in columns]
    if retained_columns and hasattr(trimmed_df, "loc"):
        trimmed_df = trimmed_df.loc[:, retained_columns]
    symbol_rows = _dataframe_symbol_rows(trimmed_df, symbol)
    rows = symbol_rows if symbol_rows else _dataframe_records(trimmed_df)

    entries: list[dict[str, Any]] = []
    rows = sorted(
        rows,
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
            "record_date": _format_date_text(row.get("股权登记日")),
            "effective_date": effective_date,
            "description": description,
            "status": progress,
            "report_period": report_period,
            "latest_notice_date": latest_notice_date,
            "cash_dividend_per_share": (round(cash_dividend / 10.0, 6) if cash_dividend is not None else None),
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
    market_today = _target_local_today(target_context)
    schedule: list[dict[str, Any]] = []
    saw_disclosed = False
    saw_scheduled = False
    for period in _current_report_period_candidates():
        row = _run_silently(lambda cp=period: _cninfo_earnings_row(symbol, cp))
        if row is None:
            continue
        actual_disclosure_date = _format_date_text(row.get("实际披露"))
        scheduled_disclosure_date = (
            _format_date_text(row.get("三次变更"))
            or _format_date_text(row.get("二次变更"))
            or _format_date_text(row.get("初次变更"))
            or _format_date_text(row.get("首次预约"))
        )
        final_disclosure_date = actual_disclosure_date or scheduled_disclosure_date
        has_upcoming_schedule = actual_disclosure_date is None and _date_is_today_or_future(
            final_disclosure_date,
            today=market_today,
        )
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
        saw_disclosed = saw_disclosed or bool(actual_disclosure_date)
        saw_scheduled = saw_scheduled or has_upcoming_schedule
        if saw_disclosed and saw_scheduled:
            break

    if not schedule:
        return {}

    disclosed = [item for item in schedule if item.get("actual_disclosure_date")]
    upcoming = [
        item
        for item in schedule
        if not item.get("actual_disclosure_date")
        and _date_is_today_or_future(item.get("final_disclosure_date"), today=market_today)
    ]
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



def _fetch_a_share_notice_corporate_actions_bundle(target_context: TargetContext) -> dict[str, Any]:
    lookback_days = 130
    rows = _fetch_a_share_notice_rows(target_context, lookback_days=lookback_days)
    buybacks: list[dict[str, Any]] = []
    other_corporate_actions: list[dict[str, Any]] = []
    begin_date, end_date = _target_recent_window(target_context, lookback_days=lookback_days)

    for row in rows:
        title = _row_text(row, "公告标题")
        notice_type = _row_text(row, "公告类型")
        announcement_date = _format_date_text(_row_text(row, "公告日期"))
        source_url = _row_text(row, "网址")

        buyback_type = _d12_buyback_action_type(title=title, notice_type=notice_type)
        if buyback_type is not None:
            buyback_entry = {
                "announcement_date": announcement_date,
                "action_type": buyback_type,
                "title": title,
                "notice_type": notice_type,
                "source_url": source_url,
            }
            buybacks.append({key: value for key, value in buyback_entry.items() if value not in (None, "", [])})
            continue

        other_action_type = _d12_other_corporate_action_type(title=title, notice_type=notice_type)
        if other_action_type is None:
            continue

        other_entry = {
            "announcement_date": announcement_date,
            "action_type": other_action_type,
            "title": title,
            "notice_type": notice_type,
            "source_url": source_url,
        }
        other_corporate_actions.append({key: value for key, value in other_entry.items() if value not in (None, "", [])})
        if len(other_corporate_actions) >= 8:
            break

    return {
        "buybacks": buybacks[:8],
        "other_corporate_actions": other_corporate_actions,
        "notice_window": {"begin_date": begin_date, "end_date": end_date},
        "provider_variant": "stock_individual_notice_report",
    }



def _fetch_a_share_share_unlocks_bundle(target_context: TargetContext) -> dict[str, Any]:
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_restricted_unlock_calendar

    return {
        "events": _fetch_a_share_restricted_unlock_calendar(target_context),
        "provider_variant": "stock_restricted_release_queue_em",
        "checked_at": _now_iso(),
    }



def _is_margin_ratio_empty_columns_error(exc: Exception) -> bool:
    message = str(exc)
    return all(token in message for token in ("证券代码", "证券简称", "融资比例", "融券比例", "columns"))



def _fetch_a_share_trading_rules_bundle(target_context: TargetContext) -> dict[str, Any]:
    rules = _a_share_trading_rules(target_context)
    if not rules:
        return {}

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    margin_ratio_row: dict[str, Any] | None = None
    margin_trade_date: str | None = None

    ratio_fetcher = getattr(ak, "stock_margin_ratio_pa", None)
    if ratio_fetcher is not None:
        for trade_date in _candidate_trade_dates(lookback_days=3):
            try:
                ratio_df = _run_silently(
                    lambda current_date=trade_date: ratio_fetcher(
                        symbol=_market_label_for_margin_ratio(target_context),
                        date=current_date,
                    )
                )
            except Exception as exc:
                if _is_margin_ratio_empty_columns_error(exc):
                    continue
                raise
            if ratio_df is None or getattr(ratio_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(ratio_df, symbol)
            if not rows:
                continue
            margin_ratio_row = rows[0]
            margin_trade_date = f"{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}"
            break

    display_name = (_clean_text(target_context.display_name) or "").upper()
    risk_warning_board = display_name.startswith(("ST", "*ST", "SST"))
    rules["risk_warning_basis"] = "display_name_heuristic_fallback"

    financing_ratio = _row_number(margin_ratio_row or {}, "融资比例", "融资保证金比例")
    securities_lending_ratio = _row_number(margin_ratio_row or {}, "融券比例", "融券保证金比例")
    provider_backed_fields: list[str] = []
    if financing_ratio is not None:
        rules["marginable"] = True
        rules["financing_ratio"] = financing_ratio
        provider_backed_fields.append("marginable")
    if securities_lending_ratio is not None:
        rules["short_selling_allowed"] = True
        rules["securities_lending_ratio"] = securities_lending_ratio
        provider_backed_fields.append("short_selling_allowed")

    rules["risk_warning_board"] = bool(risk_warning_board)
    rules["applicable_to_current_market"] = True
    rules["provider_observed_at"] = _now_iso()
    rules["provider_variant"] = "stock_margin_ratio_pa"
    rules["provider_backed_fields"] = provider_backed_fields
    if margin_trade_date is not None:
        rules["margin_rule_trade_date"] = margin_trade_date
    return rules
