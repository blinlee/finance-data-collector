from __future__ import annotations

from typing import Any

from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch as _shared

globals().update({name: getattr(_shared, name) for name in dir(_shared) if name.startswith("_")})
AssetType = _shared.AssetType
Market = _shared.Market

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
    if symbol_rows:
        rows = symbol_rows
    else:
        rows = _dataframe_records(trimmed_df)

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
        disclosure_df = _run_silently(lambda current_period=period: ak.stock_report_disclosure(market="沪深京", period=current_period))
        if disclosure_df is None or getattr(disclosure_df, "empty", True):
            continue
        trimmed_df = disclosure_df
        columns = list(getattr(trimmed_df, "columns", ()))
        retained_columns = [column for column in _D12_EARNINGS_DISCLOSURE_COLUMNS if column in columns]
        if retained_columns and hasattr(trimmed_df, "loc"):
            trimmed_df = trimmed_df.loc[:, retained_columns]
        rows = _dataframe_symbol_rows(trimmed_df, symbol)
        if not rows:
            continue
        row = rows[0]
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
    return {
        "events": _fetch_a_share_restricted_unlock_calendar(target_context),
        "provider_variant": "stock_restricted_release_queue_em",
        "checked_at": _now_iso(),
    }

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
        for trade_date in _candidate_trade_dates():
            ratio_df = _run_silently(
                lambda current_date=trade_date: ratio_fetcher(
                    symbol=_market_label_for_margin_ratio(target_context),
                    date=current_date,
                )
            )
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

