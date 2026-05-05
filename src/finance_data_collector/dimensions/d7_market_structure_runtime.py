from __future__ import annotations

import math
from typing import Any

from finance_data_collector.dimensions.d1_quote_snapshot import _eastmoney_quote_payload, _fetch_eastmoney_quote
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.http import _EASTMONEY_HEADERS, _http_get_json, _mx_api_key, _mx_rows_for_query
from finance_data_collector.runtime.support.market import _market_label_for_margin_ratio
from finance_data_collector.runtime.support.parse import (
    _akshare_module,
    _candidate_trade_dates,
    _clean_text,
    _dataframe_records,
    _dataframe_symbol_rows,
    _extract_date_text,
    _first_dataframe_record,
    _format_date_compact,
    _format_date_text,
    _is_known_empty_result_error,
    _is_known_public_data_route_error,
    _match_symbol_rows,
    _now_iso,
    _numeric_code,
    _parse_text_number,
    _recent_date_window,
    _row_int,
    _row_number,
    _row_text,
    _run_silently,
    _to_float,
    _to_int,
    _trade_date_within_days,
)

_D7_SHAREHOLDER_CHANGE_COLUMNS = (
    "股东名称",
    "股东",
    "变动人",
    "变动股东",
    "变动方向",
    "增减",
    "变动类型",
    "变动途径",
    "变动日期",
    "公告日期",
    "变动期间",
    "变动数量",
    "变动股数",
    "增减数量",
    "变动比例",
    "占总股本比例",
    "交易均价",
    "均价",
    "变动后持股数",
    "剩余股数",
    "剩余股份总数",
    "变动后占总股本比例",
    "剩余占总股本比例",
    "变动原因",
    "原因",
)


def _pledge_mx_rows(query: str) -> tuple[list[dict[str, str]], bool]:
    if _mx_api_key() is None:
        return [], False
    try:
        return _mx_rows_for_query(query), True
    except Exception as exc:
        if _is_known_public_data_route_error(exc):
            return [], False
        raise


def _finite_number(value: Any) -> float | None:
    number = _to_float(value)
    if number is None or math.isnan(number):
        return None
    return number


def _clean_northbound_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in payload.items()
        if value not in (None, "", []) and not (isinstance(value, float) and math.isnan(value))
    }


def _fetch_a_share_northbound(target_context: TargetContext) -> dict[str, Any]:
    query_target = _numeric_code(target_context.symbol)
    mx_enabled = _mx_api_key() is not None
    try:
        ratio_rows = _mx_rows_for_query(f"{query_target} 北向持股占自由流通股比例 最新")
        share_anchor_rows = _mx_rows_for_query(f"{query_target} 北向持股股数 最新")
    except Exception as exc:
        if _is_known_public_data_route_error(exc):
            ratio_rows = []
            share_anchor_rows = []
        else:
            raise
    ratio_row = ratio_rows[0] if ratio_rows else {}
    previous_ratio_row = ratio_rows[1] if len(ratio_rows) > 1 else {}
    trade_date = _extract_date_text(ratio_row.get("date"))
    previous_trade_date = _extract_date_text(previous_ratio_row.get("date"))
    holding_ratio = _finite_number(_parse_text_number(ratio_row.get("北向持股占自由流通股比例"), percent=True))
    previous_holding_ratio = _finite_number(_parse_text_number(previous_ratio_row.get("北向持股占自由流通股比例"), percent=True))

    share_anchor_holder_key = next(
        (
            key
            for row in share_anchor_rows
            for key in row
            if key != "date" and "香港中央结算" in str(key)
        ),
        None,
    )
    share_anchor_by_label = {
        _clean_text(row.get("date")): row
        for row in share_anchor_rows
        if _clean_text(row.get("date"))
    }
    anchor_holding_shares = None
    anchor_holding_pct_total = None
    holder_record_date = None
    if share_anchor_holder_key:
        anchor_holding_shares = _finite_number(
            _parse_text_number((share_anchor_by_label.get("持股数(股)") or {}).get(share_anchor_holder_key))
        )
        anchor_holding_pct_total = _finite_number(
            _parse_text_number(
                (share_anchor_by_label.get("持股占总股本比例") or {}).get(share_anchor_holder_key),
                percent=True,
            )
        )

    holder_disclosure_date = None
    ak = _akshare_module()
    holder_fetcher = getattr(ak, "stock_main_stock_holder", None)
    holder_df = _run_silently(lambda: holder_fetcher(stock=query_target)) if holder_fetcher is not None else None
    if holder_df is not None and not getattr(holder_df, "empty", True):
        holder_rows = _dataframe_records(
            holder_df,
            retained_columns=("股东名称", "持股数量", "持股比例", "截至日期", "公告日期", "股本性质"),
        )
        for row in holder_rows:
            holder_name = _row_text(row, "股东名称") or ""
            if "香港中央结算" not in holder_name:
                continue
            row_holding_shares = _finite_number(_row_number(row, "持股数量"))
            row_holding_pct_total = _finite_number(_row_number(row, "持股比例", scale=100))
            if row_holding_shares is None and row_holding_pct_total is None:
                continue
            anchor_holding_shares = anchor_holding_shares or row_holding_shares
            anchor_holding_pct_total = anchor_holding_pct_total or row_holding_pct_total
            holder_disclosure_date = _format_date_text(_row_text(row, "公告日期", "截至日期"))
            holder_record_date = _format_date_text(_row_text(row, "截至日期"))
            break

    last_price = None
    quote_trade_date = None
    try:
        eastmoney_data = _run_silently(lambda: _fetch_eastmoney_quote(target_context))
    except Exception:
        eastmoney_data = None
    if isinstance(eastmoney_data, dict) and eastmoney_data:
        quote_payload = _eastmoney_quote_payload(target_context, eastmoney_data, observed_at=_now_iso())
        last_price = _finite_number(quote_payload.get("last_price"))
        quote_trade_date = _format_date_text(quote_payload.get("trade_date"))

    symbol = target_context.symbol
    exchange = (target_context.exchange or "").upper()

    individual_fetcher = getattr(ak, "stock_hsgt_individual_em", None)
    if individual_fetcher is not None:
        try:
            individual_df = _run_silently(lambda: individual_fetcher(symbol=query_target))
        except Exception as exc:
            if _is_known_public_data_route_error(exc):
                individual_df = None
            else:
                raise
        if individual_df is not None and not getattr(individual_df, "empty", True):
            individual_rows = _dataframe_records(
                individual_df,
                retained_columns=(
                    "持股日期",
                    "当日收盘价",
                    "持股数量",
                    "持股市值",
                    "持股数量占A股百分比",
                    "今日增持股数",
                    "今日增持资金",
                    "今日持股市值变化",
                ),
            )
            individual_rows.sort(
                key=lambda current_row: _format_date_compact(_row_text(current_row, "持股日期")) or "",
                reverse=True,
            )
            for row in individual_rows:
                current_trade_date = _row_text(row, "持股日期")
                if not _trade_date_within_days(current_trade_date, max_age_days=31):
                    continue
                payload = _clean_northbound_payload(
                    {
                        "applicable": True,
                        "trade_date": current_trade_date,
                        "disclosure_date": current_trade_date,
                        "market_scope": "北向",
                        "holding_shares": _finite_number(_row_number(row, "持股数量")),
                        "holding_value": _finite_number(_row_number(row, "持股市值")),
                        "holding_ratio": _finite_number(_row_number(row, "持股数量占A股百分比", scale=100)),
                        "holding_pct_total_shares": _finite_number(_row_number(row, "持股数量占A股百分比", scale=100)),
                        "holding_change_shares_1d": _finite_number(_row_number(row, "今日增持股数")),
                        "holding_change_value_1d": _finite_number(_row_number(row, "今日增持资金", "今日持股市值变化")),
                        "data_basis": "stock_hsgt_individual_em",
                        "provider_variant": "akshare_stock_hsgt_individual_em",
                        "provider_observed_at": _now_iso(),
                    }
                )
                if payload:
                    return payload

    if holding_ratio is not None or trade_date is not None:
        estimated_free_float_shares = None
        if anchor_holding_shares is not None and holding_ratio not in (None, 0):
            estimated_free_float_shares = anchor_holding_shares / holding_ratio

        holding_change_shares_1d = None
        if (
            estimated_free_float_shares not in (None, 0)
            and holding_ratio is not None
            and previous_holding_ratio is not None
        ):
            holding_change_shares_1d = round(
                (holding_ratio - previous_holding_ratio) * estimated_free_float_shares,
                4,
            )

        holding_value = None
        if anchor_holding_shares is not None and last_price is not None:
            holding_value = round(anchor_holding_shares * last_price, 4)

        holding_change_value_1d = None
        if holding_change_shares_1d is not None and last_price is not None:
            holding_change_value_1d = round(holding_change_shares_1d * last_price, 4)

        payload = _clean_northbound_payload(
            {
                "applicable": True,
                "trade_date": trade_date,
                "disclosure_date": trade_date or holder_disclosure_date,
                "previous_trade_date": previous_trade_date,
                "market_scope": "北向",
                "holding_ratio": holding_ratio,
                "holding_pct_total_shares": anchor_holding_pct_total,
                "holding_shares": anchor_holding_shares,
                "holding_value": holding_value,
                "holding_change_shares_1d": holding_change_shares_1d,
                "holding_change_value_1d": holding_change_value_1d,
                "free_float_shares_estimate": estimated_free_float_shares,
                "data_basis": "mx_current_ratio_with_holder_anchor",
                "provider_variant": "mx_data+top_holder_anchor",
                "provider_observed_at": _now_iso(),
            }
        )
        if payload:
            return payload

    statistics_fetcher = getattr(ak, "stock_hsgt_stock_statistics_em", None)
    if statistics_fetcher is not None:
        statistic_scopes = ["沪股通持股"] if exchange in {"SSE", "SH"} else ["深股通持股"] if exchange in {"SZSE", "SZ"} else []
        statistic_scopes.append("北向持股")
        start_date, end_date = _recent_date_window(lookback_days=10)
        for scope in statistic_scopes:
            try:
                df = _run_silently(
                    lambda current_scope=scope, current_start=start_date, current_end=end_date: statistics_fetcher(
                        symbol=current_scope,
                        start_date=current_start,
                        end_date=current_end,
                    )
                )
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    continue
                raise
            if df is None or getattr(df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(df, symbol)
            if not rows:
                continue
            rows.sort(
                key=lambda current_row: _format_date_compact(_row_text(current_row, "持股日期", "日期", "TRADE_DATE")) or "",
                reverse=True,
            )
            for row in rows:
                current_trade_date = _row_text(row, "持股日期", "日期", "TRADE_DATE")
                if not _trade_date_within_days(current_trade_date, max_age_days=31):
                    continue
                payload = _clean_northbound_payload(
                    {
                        "applicable": True,
                        "trade_date": current_trade_date,
                        "market_scope": scope.removesuffix("持股"),
                        "holding_shares": _finite_number(_row_number(row, "持股数量")),
                        "holding_value": _finite_number(_row_number(row, "持股市值")),
                        "holding_ratio": _finite_number(_row_number(row, "持股数量占发行股百分比", scale=100)),
                        "holding_change_value_1d": _finite_number(_row_number(row, "持股市值变化-1日")),
                        "disclosure_date": current_trade_date,
                        "data_basis": "eastmoney_stock_statistics",
                        "provider_variant": "eastmoney_stock_statistics_em",
                        "provider_observed_at": _now_iso(),
                    }
                )
                if payload:
                    return payload

    markets = ["沪股通"] if exchange in {"SSE", "SH"} else ["深股通"] if exchange in {"SZSE", "SZ"} else []
    markets.append("北向")
    for market in markets:
        for indicator in ("今日排行", "5日排行", "10日排行", "月排行"):
            try:
                df = _run_silently(
                    lambda current_market=market, current_indicator=indicator: ak.stock_hsgt_hold_stock_em(
                        market=current_market,
                        indicator=current_indicator,
                    )
                )
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    continue
                raise
            if df is None or getattr(df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(df, symbol)
            if not rows:
                continue
            row = rows[0]
            current_trade_date = _row_text(row, "日期", "持股日期", "TRADE_DATE")
            if not _trade_date_within_days(current_trade_date, max_age_days=31):
                continue
            payload = _clean_northbound_payload(
                {
                    "applicable": True,
                    "trade_date": current_trade_date,
                    "disclosure_date": current_trade_date,
                    "ranking_window": indicator,
                    "market_scope": market,
                    "holding_shares": _finite_number(_row_number(row, "持股数", "持股股数", "今日持股-股数", "持股数量")),
                    "holding_value": _finite_number(_row_number(row, "持股市值", "今日持股-市值", "持仓市值")),
                    "holding_ratio": _finite_number(
                        _row_number(
                            row,
                            "持股占流通股比",
                            "持股占流通股比例",
                            "持股占A股百分比",
                            "持股占总股本比",
                            scale=100,
                        )
                    ),
                    "holding_change_shares_1d": _finite_number(_row_number(row, "今日增持股数", "增持股数", "持股变动股数")),
                    "holding_change_value_1d": _finite_number(_row_number(row, "今日增持市值", "增持估计市值", "持股市值变化")),
                    "holding_change_ratio": _finite_number(_row_number(row, "今日增持占流通股比", "增持占流通股比例", scale=100)),
                    "data_basis": "stock_hsgt_hold_stock_em",
                    "provider_variant": "akshare_stock_hsgt_hold_stock_em",
                    "provider_observed_at": _now_iso(),
                }
            )
            if payload:
                return payload

    if anchor_holding_shares is not None or anchor_holding_pct_total is not None:
        holding_value = round(anchor_holding_shares * last_price, 4) if anchor_holding_shares is not None and last_price is not None else None
        payload = _clean_northbound_payload(
            {
                "applicable": True,
                "disclosure_date": holder_disclosure_date,
                "market_scope": "北向",
                "holding_pct_total_shares": anchor_holding_pct_total,
                "holding_shares": anchor_holding_shares,
                "holding_value": holding_value,
                "share_anchor_record_date": holder_record_date,
                "quote_trade_date": quote_trade_date,
                "data_basis": "latest_disclosed_holder_anchor",
                "provider_variant": "akshare_top_holder_anchor",
                "holding_value_basis": "live_quote_estimate" if holding_value is not None else "source_gap",
                "coverage_note": "current northbound holding routes unavailable; using latest disclosed non-null Hong Kong Securities Clearing holder row",
                "provider_observed_at": _now_iso(),
            }
        )
        if payload:
            return payload

    if mx_enabled and share_anchor_holder_key is not None:
        payload = _clean_northbound_payload(
            {
                "applicable": True,
                "disclosure_date": holder_disclosure_date,
                "market_scope": "北向",
                "holding_pct_total_shares": anchor_holding_pct_total,
                "holding_shares": anchor_holding_shares,
                "data_basis": "latest_disclosed_holder_anchor",
                "provider_variant": "mx_holder_anchor",
                "provider_observed_at": _now_iso(),
            }
        )
        if payload:
            return payload
    return {}

def _fetch_sse_margin_detail_row(symbol: str, trade_date: str) -> dict[str, Any] | None:
    payload = _http_get_json(
        "https://query.sse.com.cn/marketdata/tradedata/queryMargin.do",
        headers={
            "Referer": "https://www.sse.com.cn/",
            "User-Agent": "Mozilla/5.0",
        },
        params={
            "isPagination": "true",
            "tabType": "mxtype",
            "detailsDate": trade_date,
            "stockCode": symbol,
            "beginDate": "",
            "endDate": "",
            "pageHelp.pageSize": "50",
            "pageHelp.pageCount": "50",
            "pageHelp.pageNo": "1",
            "pageHelp.beginPage": "1",
            "pageHelp.cacheSize": "1",
            "pageHelp.endPage": "5",
        },
    )
    rows = payload.get("result") or []
    if isinstance(rows, dict):
        rows = rows.get("data") or rows.get("list") or []
    if not rows:
        return None
    row = rows[0]
    if not any(row.get(key) not in (None, "", []) for key in ("opDate", "rzye", "rzmre", "rzche", "rqyl", "rqmcl")):
        return None
    return {
        "信用交易日期": row.get("opDate"),
        "标的证券代码": row.get("stockCode"),
        "标的证券简称": row.get("securityAbbr"),
        "融资余额": row.get("rzye"),
        "融资买入额": row.get("rzmre"),
        "融资偿还额": row.get("rzche"),
        "融券余量": row.get("rqyl"),
        "融券卖出量": row.get("rqmcl"),
        "融券偿还量": row.get("rqchl"),
    }

def _fetch_a_share_margin(target_context: TargetContext) -> dict[str, Any]:
    query_target = _numeric_code(target_context.symbol)
    mx_rows = _mx_rows_for_query(f"{query_target} 融资余额 融券余额 最新")
    if mx_rows:
        latest_row = mx_rows[0]
        previous_row = mx_rows[1] if len(mx_rows) > 1 else {}
        financing_balance = _parse_text_number(latest_row.get("融资余额"))
        previous_financing_balance = _parse_text_number(previous_row.get("融资余额"))
        balance_change = None
        if financing_balance is not None and previous_financing_balance is not None:
            balance_change = round(financing_balance - previous_financing_balance, 4)
        payload = {
            "trade_date": _extract_date_text(latest_row.get("date")),
            "financing_balance": financing_balance,
            "securities_lending_balance": _parse_text_number(latest_row.get("融券余额")),
            "balance_change": balance_change,
            "previous_trade_date": _extract_date_text(previous_row.get("date")),
            "data_basis": "mx_data_latest_table",
            "provider_variant": "mx_data",
            "provider_observed_at": _now_iso(),
        }
        payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
        if payload:
            return payload

    ak = _akshare_module()
    symbol = target_context.symbol
    exchange = (target_context.exchange or "SSE").upper()

    latest_row: dict[str, Any] | None = None
    latest_trade_date: str | None = None
    previous_row: dict[str, Any] | None = None
    previous_trade_date: str | None = None
    if exchange in {"SSE", "SH"}:
        for trade_date in _candidate_trade_dates(lookback_days=3):
            try:
                row = _run_silently(lambda current_date=trade_date: _fetch_sse_margin_detail_row(query_target, current_date))
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if row is None:
                continue
            if latest_row is None:
                latest_row = row
                latest_trade_date = trade_date
                continue
            previous_row = row
            previous_trade_date = trade_date
            break
        if latest_row is None:
            detail_fetcher = ak.stock_margin_detail_sse
            for trade_date in _candidate_trade_dates(lookback_days=3):
                try:
                    df = _run_silently(lambda current_date=trade_date: detail_fetcher(date=current_date))
                except Exception as exc:
                    if _is_known_empty_result_error(exc):
                        continue
                    raise
                if df is None or getattr(df, "empty", True):
                    continue
                rows = _dataframe_symbol_rows(df, symbol)
                if not rows:
                    continue
                if latest_row is None:
                    latest_row = rows[0]
                    latest_trade_date = trade_date
                    continue
                previous_row = rows[0]
                previous_trade_date = trade_date
                break
    else:
        detail_fetcher = ak.stock_margin_detail_szse
        for trade_date in _candidate_trade_dates(lookback_days=3):
            try:
                df = _run_silently(lambda current_date=trade_date: detail_fetcher(date=current_date))
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if df is None or getattr(df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(df, symbol)
            if not rows:
                continue
            if latest_row is None:
                latest_row = rows[0]
                latest_trade_date = trade_date
                continue
            previous_row = rows[0]
            previous_trade_date = trade_date
            break

    if latest_row is None:
        ratio_fetcher = getattr(ak, "stock_margin_ratio_pa", None)
        if ratio_fetcher is None:
            return {}
        for trade_date in _candidate_trade_dates(lookback_days=3):
            try:
                ratio_df = _run_silently(
                    lambda current_date=trade_date: ratio_fetcher(
                        symbol=_market_label_for_margin_ratio(target_context),
                        date=current_date,
                    )
                )
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if ratio_df is None or getattr(ratio_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(ratio_df, symbol)
            if not rows:
                continue
            row = rows[0]
            payload = {
                "trade_date": f"{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}",
                "financing_ratio": _row_number(row, "融资比例", "融资保证金比例"),
                "securities_lending_ratio": _row_number(row, "融券比例", "融券保证金比例"),
                "data_basis": "margin_underlying_ratio",
                "provider_observed_at": _now_iso(),
            }
            payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
            if payload:
                return payload
        return {}

    financing_balance = _row_number(latest_row, "融资余额", "融资余额(元)", "融资余额(人民币元)")
    securities_lending_balance = _row_number(latest_row, "融券余额", "融券余额(元)", "融券余额(人民币元)")
    balance_change = _row_number(latest_row, "融资余额增减", "融资余额变化")
    if balance_change is None and financing_balance is not None and previous_row is not None:
        previous_balance = _row_number(previous_row, "融资余额", "融资余额(元)", "融资余额(人民币元)")
        if previous_balance is not None:
            balance_change = round(financing_balance - previous_balance, 4)

    payload = {
        "trade_date": _format_date_text(_row_text(latest_row, "信用交易日期", "交易日期")) or (
            f"{latest_trade_date[:4]}-{latest_trade_date[4:6]}-{latest_trade_date[6:]}" if latest_trade_date else None
        ),
        "financing_balance": financing_balance,
        "financing_buy_amount": _row_number(latest_row, "融资买入额", "融资买入金额"),
        "financing_repayment_amount": _row_number(latest_row, "融资偿还额", "融资偿还金额"),
        "balance_change": balance_change,
        "securities_lending_balance": securities_lending_balance,
        "securities_lending_volume": _row_number(latest_row, "融券余量", "融券余量(股)", "融券余量(份)"),
        "securities_lending_sell_amount": _row_number(latest_row, "融券卖出量", "融券卖出数量"),
        "previous_trade_date": (
            _format_date_text(_row_text(previous_row or {}, "信用交易日期", "交易日期"))
            or (f"{previous_trade_date[:4]}-{previous_trade_date[4:6]}-{previous_trade_date[6:]}" if previous_trade_date else None)
        ),
    }
    payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
    if payload:
        payload["provider_observed_at"] = _now_iso()
    return payload

def _dragon_tiger_lightweight_structure_meta(
    *,
    summary_entry: dict[str, Any],
    row: dict[str, Any],
    statistics_window: str | None,
    provider_variant: str,
) -> dict[str, Any]:
    seat_meta = {
        "latest_trade_date": summary_entry.get("trade_date"),
        "statistics_window": statistics_window,
        "institution_buy_seat_count": _row_int(row, "买方机构次数", "买入机构次数", "买方机构数"),
        "institution_sell_seat_count": _row_int(row, "卖方机构次数", "卖出机构次数", "卖方机构数"),
        "institution_net_buy": _row_number(row, "机构买入净额", "机构净买额"),
        "institution_buy_amount": _row_number(row, "机构买入总额", "机构买入额"),
        "institution_sell_amount": _row_number(row, "机构卖出总额", "机构卖出额"),
        "buy_seat_count": _row_int(row, "买入席位数"),
        "sell_seat_count": _row_int(row, "卖出席位数"),
        "provider_variant": provider_variant,
        "provider_observed_at": _now_iso(),
    }
    return {key: value for key, value in seat_meta.items() if value not in (None, "", [])}

def _fetch_a_share_dragon_tiger(
    target_context: TargetContext,
    *,
    include_structure_meta: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    symbol = _numeric_code(target_context.symbol)
    query_params = {
        "sortColumns": "BILLBOARD_TIMES,LATEST_TDATE,SECURITY_CODE",
        "sortTypes": "-1,-1,1",
        "pageSize": "50",
        "pageNumber": "1",
        "reportName": "RPT_BILLBOARD_TRADEALL",
        "columns": "ALL",
        "source": "WEB",
        "client": "WEB",
        "filter": '(STATISTICS_CYCLE="02")',
    }
    response = _http_get_json(
        "https://datacenter-web.eastmoney.com/api/data/v1/get",
        headers=_EASTMONEY_HEADERS,
        timeout=12.0,
        params=query_params,
    )
    result_rows = ((response or {}).get("result") or {}).get("data") or []
    matched_rows = _match_symbol_rows(result_rows, symbol)
    if not matched_rows:
        observed_at = _now_iso()
        return (
            [
                {
                    "statistics_window": "近三月",
                    "billboard_count": 0,
                    "status": "no_recent_billboard_record",
                    "provider_observed_at": observed_at,
                }
            ],
            {
                "statistics_window": "近三月",
                "institution_buy_seat_count": 0,
                "institution_sell_seat_count": 0,
                "buy_seat_count": 0,
                "sell_seat_count": 0,
                "trading_seats": [],
                "provider_variant": "eastmoney_direct",
                "provider_observed_at": observed_at,
            },
        )

    ak = _akshare_module()
    row: dict[str, Any] | None = None
    statistics_window = None
    for window in ("近一月", "近三月", "近六月", "近一年"):
        try:
            stats_df = _run_silently(lambda current_window=window: ak.stock_lhb_stock_statistic_em(symbol=current_window))
        except Exception as exc:
            if _is_known_empty_result_error(exc):
                continue
            raise
        if stats_df is None or getattr(stats_df, "empty", True):
            continue
        rows = _dataframe_symbol_rows(stats_df, symbol)
        if not rows:
            continue
        row = rows[0]
        statistics_window = window
        break

    if row is None:
        start_date, end_date = _recent_date_window(lookback_days=30)
        detail_overview_fetcher = getattr(ak, "stock_lhb_detail_em", None)
        if detail_overview_fetcher is not None:
            try:
                detail_overview_df = _run_silently(lambda: detail_overview_fetcher(start_date=start_date, end_date=end_date))
            except Exception as exc:
                if not _is_known_empty_result_error(exc):
                    raise
                detail_overview_df = None
            if detail_overview_df is not None and not getattr(detail_overview_df, "empty", True):
                rows = _dataframe_symbol_rows(detail_overview_df, symbol)
                if rows:
                    row = rows[0]
                    statistics_window = "近三月"

    provider_variant = "eastmoney"
    if row is None:
        sina_row = None
        for window, sina_window in (("近一月", "30"), ("近两月", "60")):
            sina_fetcher = getattr(ak, "stock_lhb_ggtj_sina", None)
            if sina_fetcher is None:
                break
            try:
                stats_df = _run_silently(lambda current_window=sina_window: sina_fetcher(symbol=current_window))
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if stats_df is None or getattr(stats_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(stats_df, symbol)
            if not rows:
                continue
            sina_row = rows[0]
            statistics_window = window
            provider_variant = "sina"
            break
        if sina_row is None:
            return [], {}
        row = sina_row

    summary_entry = {
        "trade_date": _row_text(row, "最近上榜日", "上榜日", "最新上榜日"),
        "reason": _row_text(row, "解读", "上榜原因", "龙虎榜原因", "EXPLANATION"),
        "net_buy": _row_number(row, "龙虎榜净买额", "净买额", "买卖净额", "净额"),
        "buy_amount": _row_number(row, "龙虎榜买入额", "买入额", "累积购买额"),
        "sell_amount": _row_number(row, "龙虎榜卖出额", "卖出额", "累积卖出额"),
        "turnover": _row_number(row, "龙虎榜成交额", "成交额", "龙虎榜总成交额"),
        "billboard_count": _row_int(row, "上榜次数", "近1个月上榜次数"),
        "statistics_window": statistics_window,
        "provider_variant": provider_variant,
    }
    summary_entry = {key: value for key, value in summary_entry.items() if value not in (None, "", [])}
    if not include_structure_meta:
        return (
            [summary_entry] if summary_entry else [],
            _dragon_tiger_lightweight_structure_meta(
                summary_entry=summary_entry,
                row=row,
                statistics_window=statistics_window,
                provider_variant=provider_variant,
            ),
        )

    latest_detail_date = None
    if provider_variant == "eastmoney":
        try:
            detail_dates_df = _run_silently(lambda: ak.stock_lhb_stock_detail_date_em(symbol=symbol))
        except Exception as exc:
            if not _is_known_empty_result_error(exc):
                raise
            detail_dates_df = None
        if detail_dates_df is not None and not getattr(detail_dates_df, "empty", True):
            first_detail_date = _first_dataframe_record(
                detail_dates_df,
                retained_columns=("交易日", "日期", "上榜日"),
            )
            if first_detail_date:
                latest_detail_date = _format_date_compact(_row_text(first_detail_date, "交易日", "日期", "上榜日"))

    seat_stats_row: dict[str, Any] | None = None
    if provider_variant == "eastmoney" and statistics_window is not None:
        seat_stats_fetcher = getattr(ak, "stock_lhb_jgstatistic_em", None)
        if seat_stats_fetcher is not None:
            try:
                seat_stats_df = _run_silently(lambda current_window=statistics_window: seat_stats_fetcher(symbol=current_window))
            except Exception as exc:
                if not _is_known_empty_result_error(exc):
                    raise
                seat_stats_df = None
            if seat_stats_df is not None and not getattr(seat_stats_df, "empty", True):
                seat_rows = _dataframe_symbol_rows(seat_stats_df, symbol)
                if seat_rows:
                    seat_stats_row = seat_rows[0]

    if seat_stats_row is None:
        if provider_variant == "eastmoney":
            start_date, end_date = _recent_date_window(lookback_days=30)
            seat_daily_fetcher = getattr(ak, "stock_lhb_jgmmtj_em", None)
            if seat_daily_fetcher is not None:
                try:
                    seat_daily_df = _run_silently(lambda: seat_daily_fetcher(start_date=start_date, end_date=end_date))
                except Exception as exc:
                    if not _is_known_empty_result_error(exc):
                        raise
                    seat_daily_df = None
                if seat_daily_df is not None and not getattr(seat_daily_df, "empty", True):
                    seat_rows = _dataframe_symbol_rows(seat_daily_df, symbol)
                    if seat_rows:
                        seat_stats_row = seat_rows[0]
        else:
            seat_stats_row = row

    seat_rows: list[dict[str, Any]] = []
    if provider_variant == "eastmoney" and latest_detail_date:
        for side in ("买入", "卖出"):
            try:
                detail_df = _run_silently(
                    lambda current_side=side: ak.stock_lhb_stock_detail_em(symbol=symbol, date=latest_detail_date, flag=current_side)
                )
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if detail_df is None or getattr(detail_df, "empty", True):
                continue
            for entry in _dataframe_records(
                detail_df,
                retained_columns=("营业部名称", "席位名称", "交易营业部名称", "买入金额", "买入额", "卖出金额", "卖出额", "净额", "净买额"),
            ):
                seat_name = _row_text(entry, "营业部名称", "席位名称", "交易营业部名称")
                if seat_name is None:
                    continue
                seat_rows.append(
                    {
                        "seat_name": seat_name,
                        "side": side,
                        "trade_date": f"{latest_detail_date[:4]}-{latest_detail_date[4:6]}-{latest_detail_date[6:]}" if latest_detail_date else None,
                        "buy_amount": _row_number(entry, "买入金额", "买入额"),
                        "sell_amount": _row_number(entry, "卖出金额", "卖出额"),
                        "net_buy": _row_number(entry, "净额", "净买额"),
                    }
                )

    seat_rows = [{key: value for key, value in row.items() if value not in (None, "", [])} for row in seat_rows if row]
    seat_meta = {
        "latest_trade_date": summary_entry.get("trade_date") or (
            f"{latest_detail_date[:4]}-{latest_detail_date[4:6]}-{latest_detail_date[6:]}" if latest_detail_date else None
        ),
        "statistics_window": statistics_window,
        "institution_buy_seat_count": _row_int(seat_stats_row or row, "买方机构次数", "买入机构次数", "买方机构数"),
        "institution_sell_seat_count": _row_int(seat_stats_row or row, "卖方机构次数", "卖出机构次数", "卖方机构数"),
        "institution_net_buy": _row_number(seat_stats_row or row, "机构买入净额", "机构净买额"),
        "institution_buy_amount": _row_number(seat_stats_row or row, "机构买入总额", "机构买入额"),
        "institution_sell_amount": _row_number(seat_stats_row or row, "机构卖出总额", "机构卖出额"),
        "buy_seat_count": _row_int(seat_stats_row or row, "买入席位数"),
        "sell_seat_count": _row_int(seat_stats_row or row, "卖出席位数"),
        "trading_seats": seat_rows[:10],
        "provider_variant": provider_variant,
        "provider_observed_at": _now_iso(),
    }
    seat_meta = {key: value for key, value in seat_meta.items() if value not in (None, "", [])}
    return ([summary_entry] if summary_entry else []), seat_meta

def _fetch_a_share_shareholder_changes(target_context: TargetContext) -> list[dict[str, Any]]:
    query_target = _numeric_code(target_context.symbol)
    mx_rows = _mx_rows_for_query(f"{query_target} 重要股东交易 公告日期 变动数量 变动比例")
    entries: list[dict[str, Any]] = []
    for row in mx_rows:
        entry = {
            "holder_name": _clean_text(row.get("股东名称")),
            "change_type": _clean_text(row.get("变动方向")),
            "change_date": _extract_date_text(row.get("date")),
            "shares_changed": _parse_text_number(row.get("变动数量(万股)"), assume_unit="万股"),
            "change_ratio": _parse_text_number(row.get("变动数量占流通股比(%)"), percent=True),
            "avg_price": _parse_text_number(row.get("交易平均价(元)")),
            "after_holding_shares": _parse_text_number(row.get("变动后持股总数(万股)"), assume_unit="万股"),
            "after_holding_ratio": _parse_text_number(row.get("变动后持股比例(%)"), percent=True),
            "reason": _clean_text(row.get("是否实际控制人")),
            "window_start": _extract_date_text(row.get("变动起始日期")),
            "window_end": _extract_date_text(row.get("变动截止日期")),
            "reference_value": _parse_text_number(row.get("变动部分参考市值(万元)"), assume_unit="万元"),
            "provider_variant": "mx_data",
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if len(entries) >= 10:
            break
    if entries:
        return entries

    ak = _akshare_module()
    symbol = query_target
    df = _run_silently(lambda: ak.stock_shareholder_change_ths(symbol=symbol))
    if df is None or getattr(df, "empty", True):
        return []

    entries: list[dict[str, Any]] = []
    for row in _dataframe_records(df, retained_columns=_D7_SHAREHOLDER_CHANGE_COLUMNS):
        period_text = _row_text(row, "变动期间")
        window_start = None
        window_end = None
        if period_text and "-" in period_text:
            raw_start, raw_end = period_text.split("-", 1)
            window_start = _format_date_text(raw_start.replace(".", "-"))
            window_end = _format_date_text(raw_end.replace(".", "-"))
        raw_change_amount = _clean_text(row.get("变动数量"))
        normalized_change_amount = None
        if raw_change_amount is not None:
            normalized_change_amount = raw_change_amount.replace("增持", "").replace("减持", "")
        entry = {
            "holder_name": _row_text(row, "股东名称", "股东", "变动人", "变动股东"),
            "change_type": _row_text(row, "变动方向", "增减", "变动类型") or (
                "减持" if raw_change_amount and "减持" in raw_change_amount else "增持" if raw_change_amount and "增持" in raw_change_amount else _row_text(row, "变动途径")
            ),
            "change_date": _row_text(row, "变动日期", "公告日期"),
            "shares_changed": _row_number(row, "变动数量", "变动股数", "增减数量") or _parse_text_number(normalized_change_amount, assume_unit="万股"),
            "change_ratio": _row_number(row, "变动比例", "占总股本比例", scale=100),
            "avg_price": _row_number(row, "交易均价", "均价"),
            "after_holding_shares": _row_number(row, "变动后持股数", "剩余股数", "剩余股份总数") or _parse_text_number(row.get("剩余股份总数")),
            "after_holding_ratio": _row_number(row, "变动后占总股本比例", "剩余占总股本比例", scale=100),
            "reason": _row_text(row, "变动原因", "原因"),
            "window_start": window_start,
            "window_end": window_end,
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if len(entries) >= 10:
            break
    return entries

def _fetch_a_share_top10_shareholders(target_context: TargetContext) -> tuple[list[dict[str, Any]], str | None]:
    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    fetcher = getattr(ak, "stock_main_stock_holder", None)
    if fetcher is None:
        return [], None
    df = _run_silently(lambda: fetcher(stock=symbol))
    if df is None or getattr(df, "empty", True):
        return [], None

    entries: list[dict[str, Any]] = []
    disclosure_date = None
    for row in _dataframe_records(
        df,
        retained_columns=("股东名称", "持股数量", "持股比例", "股本性质", "截至日期", "公告日期"),
    ):
        entry = {
            "holder_name": _row_text(row, "股东名称"),
            "holding_shares": _row_number(row, "持股数量"),
            "holding_pct": _row_number(row, "持股比例", scale=100),
            "share_class": _row_text(row, "股本性质"),
            "as_of_date": _format_date_text(_row_text(row, "截至日期")),
            "announcement_date": _format_date_text(_row_text(row, "公告日期")),
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if disclosure_date is None:
            disclosure_date = entry.get("announcement_date") or entry.get("as_of_date")
        if len(entries) >= 10:
            break
    return entries, disclosure_date

def _fetch_a_share_restricted_unlock_calendar(target_context: TargetContext) -> list[dict[str, Any]]:
    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    fetcher = getattr(ak, "stock_restricted_release_queue_em", None)
    if fetcher is None:
        return []
    queue_df = _run_silently(lambda: fetcher(symbol=symbol))
    if queue_df is None or getattr(queue_df, "empty", True):
        return []

    entries: list[dict[str, Any]] = []
    for row in _dataframe_records(queue_df):
        entry = {
            "unlock_date": _format_date_text(_row_text(row, "解禁时间", "解禁日期", "日期")),
            "restricted_share_type": _row_text(row, "限售股类型"),
            "unlock_shares": _row_number(row, "解禁数量", "实际解禁数量"),
            "unlock_value": _row_number(row, "实际解禁市值"),
            "pre_float_ratio": _row_number(row, "占解禁前流通市值比例", scale=100),
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if len(entries) >= 10:
            break
    return entries

def _fetch_eastmoney_pledge_snapshot_row(symbol: str, trade_date: str) -> dict[str, Any] | None:
    payload = _http_get_json(
        "https://datacenter-web.eastmoney.com/api/data/v1/get",
        headers={"User-Agent": "Mozilla/5.0"},
        params={
            "sortColumns": "PLEDGE_RATIO",
            "sortTypes": "-1",
            "pageSize": "50",
            "pageNumber": "1",
            "reportName": "RPT_CSDC_LIST",
            "columns": "ALL",
            "quoteColumns": "",
            "source": "WEB",
            "client": "WEB",
            "filter": f"(TRADE_DATE='{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}')(SECURITY_CODE=\"{symbol}\")",
        },
    )
    rows = ((payload or {}).get("result") or {}).get("data") or []
    return rows[0] if rows else None

def _fetch_a_share_pledge(target_context: TargetContext) -> dict[str, Any]:
    query_target = _numeric_code(target_context.symbol)
    ratio_rows, ratio_query_succeeded = _pledge_mx_rows(f"{query_target} 质押比例 最新")
    share_rows, _ = _pledge_mx_rows(f"{query_target} 质押股数 最新")
    count_rows, _ = _pledge_mx_rows(f"{query_target} 质押笔数 最新")

    latest_ratio_row = ratio_rows[0] if ratio_rows else {}
    latest_share_row = share_rows[0] if share_rows else {}
    latest_count_row = count_rows[0] if count_rows else {}
    mx_payload = {
        "applicable": True,
        "trade_date": (
            _extract_date_text(latest_ratio_row.get("date"))
            or _extract_date_text(latest_count_row.get("date"))
            or _extract_date_text(latest_share_row.get("date"))
        ),
        "pledged_ratio": _parse_text_number(latest_ratio_row.get("质押比例"), percent=True),
        "pledged_shares": _parse_text_number(latest_share_row.get("质押数量")) or _parse_text_number(latest_share_row.get("质押股数")),
        "pledge_count": _parse_text_number(latest_count_row.get("质押笔数")),
        "data_basis": "mx_current_pledge_metrics",
        "provider_variant": "mx_data",
        "provider_observed_at": _now_iso(),
    }
    mx_payload = {key: value for key, value in mx_payload.items() if value not in (None, "", [])}
    if mx_payload.get("pledged_ratio") is not None or mx_payload.get("pledged_shares") is not None:
        return mx_payload

    ak = _akshare_module()
    symbol = query_target
    try:
        detail_df = _run_silently(lambda: ak.stock_gpzy_individual_pledge_ratio_detail_em(symbol=symbol))
    except Exception as exc:
        if _is_known_public_data_route_error(exc):
            detail_df = None
        else:
            raise
    if detail_df is not None and not getattr(detail_df, "empty", True):
        detail_rows = _dataframe_symbol_rows(detail_df, symbol)
        if detail_rows:
            row = detail_rows[0]
            payload = {
                "trade_date": _row_text(row, "交易日", "日期", "质押公告日", "公告日期"),
                "pledged_ratio": _row_number(row, "累计质押占总股本比例", "质押比例", "最新质押比例", "占总股本比例", scale=100),
                "pledged_shares": _row_number(row, "累计质押股数", "质押股数", "质押股份数量"),
                "pledge_count": _row_int(row, "质押笔数", "质押次数"),
                "data_basis": "eastmoney_individual_pledge_detail",
                "provider_observed_at": _now_iso(),
            }
            payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
            if payload:
                return payload

    candidate_trade_dates = _candidate_trade_dates(lookback_days=3)
    for trade_date in candidate_trade_dates:
        try:
            cninfo_df = _run_silently(lambda current_date=trade_date: ak.stock_cg_equity_mortgage_cninfo(date=current_date))
        except Exception as exc:
            if _is_known_public_data_route_error(exc):
                continue
            raise
        if cninfo_df is None or getattr(cninfo_df, "empty", True):
            continue
        rows = _dataframe_symbol_rows(cninfo_df, symbol)
        if not rows:
            continue
        row = rows[0]
        payload = {
            "trade_date": _row_text(row, "公告日期", "质押公告日", "日期"),
            "pledged_ratio": _row_number(row, "累计质押占总股本比例", "质押比例", scale=100),
            "pledged_shares": _row_number(row, "累计质押数量", "质押数量", "质押股数"),
            "data_basis": "cninfo_equity_mortgage",
            "provider_observed_at": _now_iso(),
        }
        payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
        if payload:
            return payload

    ratio_fetcher = getattr(ak, "stock_gpzy_pledge_ratio_em", None)
    if ratio_fetcher is not None:
        ratio_candidate_dates = _candidate_trade_dates(lookback_days=10)
        preferred_ratio_dates = [
            *ratio_candidate_dates[3:5],
            *ratio_candidate_dates[:3],
        ]
        seen_ratio_dates: set[str] = set()
        for trade_date in preferred_ratio_dates:
            if trade_date in seen_ratio_dates:
                continue
            seen_ratio_dates.add(trade_date)
            try:
                snapshot_row = _run_silently(lambda current_date=trade_date: _fetch_eastmoney_pledge_snapshot_row(symbol, current_date))
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    snapshot_row = None
                else:
                    raise
            if snapshot_row is not None:
                payload = {
                    "trade_date": _format_date_text(snapshot_row.get("TRADE_DATE")),
                    "pledged_ratio": _to_float(snapshot_row.get("PLEDGE_RATIO"), scale=100),
                    "pledged_shares": _to_float(snapshot_row.get("REPURCHASE_BALANCE")),
                    "pledge_count": _to_int(snapshot_row.get("PLEDGE_DEAL_NUM")),
                    "data_basis": "eastmoney_pledge_ratio_snapshot",
                    "provider_observed_at": _now_iso(),
                }
                payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
                if payload:
                    return payload
            try:
                ratio_df = _run_silently(lambda current_date=trade_date: ratio_fetcher(date=current_date))
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    continue
                raise
            if ratio_df is None or getattr(ratio_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(ratio_df, symbol)
            if not rows:
                continue
            row = rows[0]
            payload = {
                "trade_date": _format_date_text(_row_text(row, "交易日期", "交易日", "日期")),
                "pledged_ratio": _row_number(row, "质押比例", "累计质押占总股本比例", scale=100),
                "pledged_shares": _row_number(row, "质押股数", "累计质押股数"),
                "pledge_count": _row_int(row, "质押笔数", "质押次数"),
                "data_basis": "eastmoney_pledge_ratio_snapshot",
                "provider_observed_at": _now_iso(),
            }
            payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
            if payload:
                return payload

    return {}

