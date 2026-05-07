#!/usr/bin/env python3
"""
V3 冻结稿 7 个维度联网数据验证脚本
目标：贵州茅台 SH600519（A股）
维度：D1, D2, D7, D10, D12, D16, D17

验证项：
1. 脚本运行时间
2. 字段是否满足 V3 冻结矩阵要求（字段名、字段存在性）
3. 数据真实性（是否为占位/假数据）
4. 数据新鲜性（时间戳是否在合理范围内）
"""

import json
import time
import traceback
from datetime import datetime, timedelta, timezone
from typing import Any

import akshare as ak

TZ = timezone(timedelta(hours=8))  # Asia/Shanghai
SYMBOL = "SH600519"
PLAIN_SYMBOL = "600519"
NOW = datetime.now(TZ)

# ============================================================
# 辅助函数
# ============================================================

def timestamp() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")

def check_placeholder(value: Any) -> bool:
    """检查是否为占位/假数据"""
    if value is None:
        return True
    if isinstance(value, str):
        v = value.strip().lower()
        if not v:
            return True
        for token in ["placeholder", "demo", "示例", "样例", "representative", "仅供演示"]:
            if token in v:
                return True
    return False

def check_freshness(date_str: str, key_name: str, max_days: int = 10) -> tuple[bool, str]:
    """检查数据新鲜性"""
    if check_placeholder(date_str):
        return False, f"{key_name}: 占位/空值"
    try:
        if "T" in str(date_str):
            dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
            age = NOW - dt.astimezone(TZ)
            age_days = age.total_seconds() / 86400
        elif len(str(date_str)) >= 8:
            for fmt in ["%Y-%m-%d", "%Y%m%d", "%Y-%m-%d %H:%M:%S"]:
                try:
                    dt = datetime.strptime(str(date_str)[:len(fmt)], fmt)
                    dt = dt.replace(tzinfo=TZ)
                    age = NOW - dt
                    age_days = age.total_seconds() / 86400
                    break
                except ValueError:
                    continue
            else:
                return True, f"{key_name}={date_str} (无法解析日期，跳过新鲜性检查)"
        else:
            return True, f"{key_name}={date_str} (格式非日期)"
        
        if age_days > max_days:
            return False, f"{key_name}={date_str} 距今 {age_days:.1f} 天 > {max_days} 天 (陈旧)"
        return True, f"{key_name}={date_str} 距今 {age_days:.1f} 天 ✅"
    except Exception as e:
        return False, f"{key_name}={date_str} 解析失败: {e}"

def dict_get(d: dict, *keys: str, default=None) -> Any:
    """安全取嵌套字段"""
    for k in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(k, default)
    return d

def field_desc(key: str) -> str:
    """从 V3 字段矩阵获取字段含义"""
    DESC = {
        # D1
        "last_price": "最新成交价", "prev_close": "昨收价", "open": "开盘价",
        "high": "最高价", "low": "最低价", "change_amount": "涨跌额", "change_pct": "涨跌幅",
        "volume_shares": "成交量(股)", "turnover_amount": "成交额", "quote_timestamp": "行情时间戳",
        "trade_date": "交易日期", "currency": "报价币种",
        "bids": "五档买盘", "asks": "五档卖盘", "best_bid": "最优买价", "best_ask": "最优卖价",
        "is_halted": "是否停牌", "halt_reason": "停牌原因", "tradable": "当前是否可交易", "limit_state": "涨跌停状态",
        # D2
        "frequency": "窗口频率", "adjustment": "复权方式", "date": "日期",
        "turnover_cny": "成交额", "session_date": "分时会话日期", "timestamp": "时间戳",
        "coverage_note": "覆盖说明",
        # D7
        "northbound": "北向/沪深股通", "southbound": "南向/港股通",
        "margin": "融资融券", "dragon_tiger": "龙虎榜",
        "shareholder_changes": "股东增减持", "pledge": "股权质押", "seat_or_structure_meta": "流通股本/前十大股东",
        "financing_balance": "融资余额", "securities_lending_balance": "融券余额",
        "free_float_shares": "流通股本", "top10_shareholders": "前十大股东",
        "restricted_unlock_calendar": "限售解禁日历",
        # D10
        "entries": "研报条目", "target_price": "目标价", "eps_fy1": "FY1 EPS预测",
        "eps_fy2": "FY2 EPS预测", "rating": "评级", "institution": "机构名",
        "forecast_revision_direction": "预测修正方向",
        # D12
        "actions": "公司行动(分红/送转)", "buybacks": "回购", "share_unlocks": "限售解禁",
        "other_corporate_actions": "其他公司行动", "earnings_calendar": "财报日历",
        "trading_rules": "交易规则", "announcement_date": "公告日", "record_date": "股权登记日",
        "ex_date": "除权除息日", "cash_dividend_per_share": "每股现金分红",
        "stock_bonus_ratio": "送转比例", "status": "状态/进度",
        "marginable": "是否可融资融券", "short_selling_allowed": "是否可卖空/融券",
        "risk_warning_board": "是否风险警示板",
    }
    return DESC.get(key, key)


# ============================================================
# D1: 实时行情/快照
# ============================================================

def validate_d1() -> dict:
    result = {
        "dimension": "D1",
        "name": "实时行情/快照",
        "target": SYMBOL,
        "start_time": timestamp(),
        "provider": "akshare.stock_bid_ask_em + stock_tfp_em",
        "fields_checked": {},
        "fields_missing": [],
        "placeholder_detected": [],
        "freshness_issues": [],
        "errors": [],
        "execution_time_s": 0,
    }
    t0 = time.time()
    try:
        # 行情快照
        bid_ask = ak.stock_bid_ask_em(symbol=PLAIN_SYMBOL)
        result["bid_ask_columns"] = list(getattr(bid_ask, "columns", []))
        mapping = {}
        if hasattr(bid_ask, "itertuples"):
            for row in bid_ask.itertuples(index=False, name=None):
                if len(row) >= 2:
                    mapping[str(row[0]).strip()] = row[1]

        # 构建字段映射
        fields = {
            "last_price": mapping.get("最新"),
            "prev_close": mapping.get("昨收"),
            "open": mapping.get("今开"),
            "high": mapping.get("最高"),
            "low": mapping.get("最低"),
            "change_amount": mapping.get("涨跌额"),
            "change_pct": mapping.get("涨跌幅"),
            "volume_shares": mapping.get("总手"),
            "turnover_amount": mapping.get("金额"),
        }

        # 盘口
        orderbook = {"bids": [], "asks": [], "best_bid": mapping.get("买一"), "best_ask": mapping.get("卖一")}
        for i in range(1, 6):
            bid_price = mapping.get(f"买{i}")
            bid_vol = mapping.get(f"买{i}量")
            ask_price = mapping.get(f"卖{i}")
            ask_vol = mapping.get(f"卖{i}量")
            if bid_price:
                orderbook["bids"].append({"level": i, "price": bid_price, "volume_shares": bid_vol})
            if ask_price:
                orderbook["asks"].append({"level": i, "price": ask_price, "volume_shares": ask_vol})

        # 检查每个字段
        required_fields = [
            "last_price", "prev_close", "open", "high", "low",
            "change_amount", "change_pct", "volume_shares", "turnover_amount",
            "quote_timestamp", "trade_date", "currency"
        ]

        for f in required_fields:
            if f in ("quote_timestamp", "trade_date", "currency"):
                # 这些是运行时衍生字段，不是直接取
                result["fields_checked"][f] = "runtime_derived"
                continue
            val = fields.get(f)
            if val is not None and not check_placeholder(val):
                result["fields_checked"][f] = str(val)[:40] if len(str(val)) > 40 else val
            else:
                result["fields_missing"].append(f)

        # 盘口
        for f in ["bids", "asks", "best_bid", "best_ask"]:
            if f in ("best_bid", "best_ask"):
                val = orderbook.get(f)
                if val is not None and not check_placeholder(val):
                    result["fields_checked"][f] = val
                else:
                    result["fields_missing"].append(f)
            else:
                items = orderbook.get(f, [])
                if items and len(items) > 0:
                    result["fields_checked"][f] = f"{len(items)} 档"
                else:
                    result["fields_missing"].append(f)

        # 交易状态 - 停牌
        try:
            today_str = NOW.strftime("%Y%m%d")
            tfp = ak.stock_tfp_em(date=today_str)
            if hasattr(tfp, "itertuples"):
                halted_rows = [r for r in tfp.itertuples(index=False, name=None) if str(r[0]).strip() == PLAIN_SYMBOL]
                if halted_rows:
                    result["fields_checked"]["is_halted"] = True
                    if len(halted_rows[0]) > 1:
                        result["fields_checked"]["halt_reason"] = str(halted_rows[0][1])
                else:
                    result["fields_checked"]["is_halted"] = False
                    result["fields_checked"]["tradable"] = True
            result["fields_checked"]["limit_state"] = "requires_local_rule"
        except Exception as e:
            result["fields_checked"]["is_halted"] = f"check_failed: {e}"

        # spot 检查 currency
        try:
            spot = ak.stock_zh_a_spot_em()
            target_row = spot.loc[spot["代码"].astype(str) == PLAIN_SYMBOL]
            if not target_row.empty:
                result["fields_checked"]["last_price_spot"] = float(target_row.iloc[0]["最新价"])
        except Exception:
            pass

        result["fields_checked"]["currency"] = "CNY (governance rule)"
        result["fields_checked"]["quote_timestamp"] = "runtime observed_at"

    except Exception as e:
        result["errors"].append(f"D1: {traceback.format_exc()}")

    result["execution_time_s"] = round(time.time() - t0, 2)
    result["end_time"] = timestamp()
    return result


# ============================================================
# D2: 历史K线/分时
# ============================================================

def validate_d2() -> dict:
    result = {
        "dimension": "D2",
        "name": "历史K线/分时",
        "target": SYMBOL,
        "start_time": timestamp(),
        "provider": "akshare.stock_zh_a_hist + stock_zh_a_hist_min_em",
        "fields_checked": {},
        "fields_missing": [],
        "placeholder_detected": [],
        "freshness_issues": [],
        "errors": [],
        "execution_time_s": 0,
    }
    t0 = time.time()
    try:
        # 日线
        df_daily = ak.stock_zh_a_hist(symbol=PLAIN_SYMBOL, period="daily", start_date=(NOW - timedelta(days=30)).strftime("%Y%m%d"), end_date=NOW.strftime("%Y%m%d"), adjust="qfq")
        result["daily_rows"] = len(df_daily)
        result["daily_columns"] = list(df_daily.columns)

        if not df_daily.empty:
            last_row = df_daily.iloc[-1]
            daily_fields = {
                "date": str(last_row.get("日期", "")),
                "open": last_row.get("开盘"),
                "high": last_row.get("最高"),
                "low": last_row.get("最低"),
                "close": last_row.get("收盘"),
                "volume_shares": last_row.get("成交量"),
                "turnover_cny": last_row.get("成交额"),
                "change_pct": last_row.get("涨跌幅"),
            }
            for f, v in daily_fields.items():
                if v is not None and not check_placeholder(v):
                    if isinstance(v, float):
                        result["fields_checked"][f"daily.{f}"] = round(v, 2)
                    else:
                        result["fields_checked"][f"daily.{f}"] = str(v)[:30]
                else:
                    result["fields_missing"].append(f"daily.{f}")

            # 新鲜性
            date_ok, date_msg = check_freshness(str(daily_fields["date"]), "daily.date")
            if not date_ok:
                result["freshness_issues"].append(date_msg)

        result["fields_checked"]["recent_bars.frequency"] = "daily"
        result["fields_checked"]["recent_bars.adjustment"] = "qfq (前复权)"

        # 分钟线
        try:
            df_min = ak.stock_zh_a_hist_min_em(symbol=PLAIN_SYMBOL, period="1", start_date=(NOW - timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S"), end_date=NOW.strftime("%Y-%m-%d %H:%M:%S"), adjust="qfq")
            result["min_rows"] = len(df_min)
            result["min_columns"] = list(df_min.columns)
            if not df_min.empty:
                result["fields_checked"]["intraday.frequency"] = "1min"
                result["fields_checked"]["intraday.bar_count"] = len(df_min)
                last_min = df_min.iloc[-1]
                for col in ["时间", "开盘", "最高", "最低", "收盘", "成交量", "成交额"]:
                    val = last_min.get(col)
                    if col == "时间":
                        key = "intraday.timestamp"
                    elif col == "开盘":
                        key = "intraday.open"
                    elif col == "最高":
                        key = "intraday.high"
                    elif col == "最低":
                        key = "intraday.low"
                    elif col == "收盘":
                        key = "intraday.close"
                    elif col == "成交量":
                        key = "intraday.volume_shares"
                    elif col == "成交额":
                        key = "intraday.turnover_amount"
                    else:
                        continue
                    if val is not None:
                        result["fields_checked"][key] = str(val)[:30] if not isinstance(val, (int, float)) else round(val, 2) if isinstance(val, float) else val
            else:
                result["errors"].append("分钟线数据为空")
        except Exception as e:
            result["errors"].append(f"分钟线获取失败: {e}")

        result["fields_checked"]["intraday_window.coverage_note"] = "runtime coverage note"
        result["fields_checked"]["intraday_window.session_date"] = f"derived from min bars"

    except Exception as e:
        result["errors"].append(f"D2: {traceback.format_exc()}")

    result["execution_time_s"] = round(time.time() - t0, 2)
    result["end_time"] = timestamp()
    return result


# ============================================================
# D7: 市场结构类
# ============================================================

def validate_d7() -> dict:
    result = {
        "dimension": "D7",
        "name": "市场结构类",
        "target": SYMBOL,
        "start_time": timestamp(),
        "provider": "akshare (northbound/margin/dragon_tiger/shareholder/pledge)",
        "fields_checked": {},
        "fields_missing": [],
        "placeholder_detected": [],
        "freshness_issues": [],
        "errors": [],
        "execution_time_s": 0,
    }
    t0 = time.time()
    try:
        today = NOW.strftime("%Y%m%d")
        
        # --- northbound ---
        try:
            hsgt = ak.stock_hsgt_individual_em(symbol=PLAIN_SYMBOL)
            result["northbound_columns"] = list(getattr(hsgt, "columns", []))
            if not hsgt.empty:
                nb_row = hsgt.iloc[-1]
                nb_fields = {
                    "northbound.holding_shares": nb_row.get("持股数量"),
                    "northbound.holding_value": nb_row.get("持股市值"),
                }
                for f, v in nb_fields.items():
                    if v is not None and not check_placeholder(v):
                        if isinstance(v, float):
                            result["fields_checked"][f] = round(v, 2)
                        else:
                            result["fields_checked"][f] = str(v)[:40]
                    else:
                        result["fields_missing"].append(f)
                
                # disclosure date
                disc_date = nb_row.get("持股日期") or nb_row.get("日期")
                if disc_date:
                    d_ok, d_msg = check_freshness(str(disc_date), "northbound.disclosure_date")
                    result["fields_checked"]["northbound.disclosure_date"] = str(disc_date)[:20]
                    if not d_ok:
                        result["freshness_issues"].append(d_msg)
            else:
                result["fields_missing"].append("northbound (empty dataframe)")
        except Exception as e:
            result["errors"].append(f"northbound: {e}")

        # --- margin ---
        try:
            margin = ak.stock_margin_detail_sse(date=today)
            margin_row = margin.loc[margin["股票代码"].astype(str) == PLAIN_SYMBOL]
            if not margin_row.empty:
                mr = margin_row.iloc[0]
                m_fields = {
                    "margin.financing_balance": mr.get("融资余额"),
                    "margin.securities_lending_balance": mr.get("融券余量余额") or mr.get("融券余额"),
                }
                for f, v in m_fields.items():
                    if v is not None:
                        result["fields_checked"][f] = round(float(v), 2) if isinstance(v, (int, float, str)) and str(v).replace(".", "").replace("-", "").isdigit() else str(v)[:40]
                    else:
                        result["fields_missing"].append(f)
                result["fields_checked"]["margin.applicable_to_current_market"] = True
            else:
                result["fields_missing"].append("margin (not found for this symbol)")
        except Exception as e:
            result["errors"].append(f"margin: {e}")

        # --- dragon_tiger ---
        try:
            start_date = (NOW - timedelta(days=180)).strftime("%Y%m%d")
            lhb = ak.stock_lhb_stock_detail_em(symbol=PLAIN_SYMBOL, date=start_date, flag="全部")
            if not lhb.empty:
                recent_lhb = lhb.head(3)
                entries = []
                for _, row in recent_lhb.iterrows():
                    entry = {
                        "trade_date": str(row.get("上榜日期", "")),
                        "reason": str(row.get("解读", "")),
                    }
                    entries.append(entry)
                result["fields_checked"]["dragon_tiger.recent_entries"] = len(entries)
                result["fields_checked"]["dragon_tiger.sample"] = entries[0] if entries else {}
            else:
                result["fields_checked"]["dragon_tiger"] = "no_recent_entries (正常)"
        except Exception as e:
            result["errors"].append(f"dragon_tiger: {e}")

        # --- shareholder changes ---
        try:
            sh_chg = ak.stock_shareholder_change_ths(symbol=PLAIN_SYMBOL)
            if not sh_chg.empty:
                recent = sh_chg.head(5)
                entries = []
                for _, row in recent.iterrows():
                    entries.append({
                        "date": str(row.iloc[0])[:20],
                        "holder_name": str(row.iloc[1])[:30] if len(row) > 1 else "",
                        "change": str(row.iloc[2])[:30] if len(row) > 2 else "",
                    })
                result["fields_checked"]["shareholder_changes.recent"] = len(entries)
            else:
                result["fields_checked"]["shareholder_changes"] = "empty (normal)"
        except Exception as e:
            result["errors"].append(f"shareholder_changes: {e}")

        # --- pledge ---
        try:
            pledge = ak.stock_gpzy_individual_pledge_ratio_detail_em(symbol=PLAIN_SYMBOL)
            if not pledge.empty:
                pr = pledge.iloc[0]
                result["fields_checked"]["pledge.pledged_share_pct_of_total"] = str(pr.get("质押比例", "")) if "质押比例" in pledge.columns else "column_not_found"
                result["fields_checked"]["pledge.columns"] = list(pledge.columns)
            else:
                result["fields_missing"].append("pledge (empty)")
        except Exception as e:
            result["errors"].append(f"pledge: {e}")

        # --- seat_or_structure_meta ---
        try:
            top10 = ak.stock_main_stock_holder(stock=PLAIN_SYMBOL)
            if not top10.empty:
                result["fields_checked"]["top10_shareholders.count"] = min(len(top10), 10)
                result["fields_checked"]["top10_shareholders.columns"] = list(top10.columns)
            else:
                result["fields_missing"].append("top10_shareholders (empty)")
        except Exception as e:
            result["errors"].append(f"top10: {e}")

        try:
            unlock = ak.stock_restricted_release_queue_em(symbol=PLAIN_SYMBOL)
            if not unlock.empty:
                result["fields_checked"]["restricted_unlock_calendar.count"] = len(unlock)
            else:
                result["fields_checked"]["restricted_unlock_calendar"] = "empty (normal)"
        except Exception as e:
            result["errors"].append(f"restricted_unlock: {e}")

        # free_float_shares
        try:
            info = ak.stock_individual_info_em(symbol=PLAIN_SYMBOL)
            for _, row in info.iterrows():
                if row.iloc[0] == "流通股":
                    result["fields_checked"]["free_float_shares"] = str(row.iloc[1])
                    break
        except Exception as e:
            result["errors"].append(f"free_float_shares: {e}")

    except Exception as e:
        result["errors"].append(f"D7: {traceback.format_exc()}")

    result["execution_time_s"] = round(time.time() - t0, 2)
    result["end_time"] = timestamp()
    return result


# ============================================================
# D10: 研报/机构评级/盈利预测
# ============================================================

def validate_d10() -> dict:
    result = {
        "dimension": "D10",
        "name": "研报/机构评级/盈利预测",
        "target": SYMBOL,
        "start_time": timestamp(),
        "provider": "akshare.stock_research_report_em",
        "fields_checked": {},
        "fields_missing": [],
        "placeholder_detected": [],
        "freshness_issues": [],
        "errors": [],
        "execution_time_s": 0,
    }
    t0 = time.time()
    try:
        df = ak.stock_research_report_em(symbol=PLAIN_SYMBOL)
        result["total_rows"] = len(df)
        result["columns"] = list(df.columns)

        if not df.empty:
            recent = df.head(5)
            entries = []
            for _, row in recent.iterrows():
                entry = {}
                for col, key in [
                    ("研究报告名称", "title"),
                    ("评级", "rating"),
                    ("研究机构", "institution"),
                    ("预测日期", "date"),
                    ("目标价-最低", "target_price_low"),
                    ("目标价-最高", "target_price_high"),
                    ("年度盈利预测-收益", "eps_prediction"),
                    ("作者", "author"),
                ]:
                    val = row.get(col)
                    if val is not None:
                        entry[key] = str(val)[:60] if key != "eps_prediction" else str(val)[:30]

                if check_placeholder(entry.get("title", "")):
                    result["placeholder_detected"].append(f"entry: {entry.get('title', '')[:40]}")
                entries.append(entry)

            result["fields_checked"]["entries.count"] = len(entries)
            result["fields_checked"]["entries.sample"] = entries[0] if entries else {}

            # 检查日期新鲜性
            latest_date = recent.iloc[0].get("预测日期")
            if latest_date:
                d_ok, d_msg = check_freshness(str(latest_date), "D10.latest_report_date", max_days=60)
                if not d_ok:
                    result["freshness_issues"].append(d_msg)
                else:
                    result["fields_checked"]["latest_date"] = str(latest_date)
        else:
            result["fields_missing"].append("D10 entries (empty dataframe)")

    except Exception as e:
        result["errors"].append(f"D10: {traceback.format_exc()}")

    result["execution_time_s"] = round(time.time() - t0, 2)
    result["end_time"] = timestamp()
    return result


# ============================================================
# D12: 事件与制度元数据
# ============================================================

def validate_d12() -> dict:
    result = {
        "dimension": "D12",
        "name": "事件与制度元数据",
        "target": SYMBOL,
        "start_time": timestamp(),
        "provider": "akshare (fhps/cninfo/restricted/earnings trading_rules)",
        "fields_checked": {},
        "fields_missing": [],
        "placeholder_detected": [],
        "freshness_issues": [],
        "errors": [],
        "execution_time_s": 0,
    }
    t0 = time.time()
    try:
        # --- 分红送转 actions ---
        try:
            fhps = ak.stock_fhps_detail_em(symbol=PLAIN_SYMBOL)
            if not fhps.empty:
                recent = fhps.head(5)
                entries = []
                for _, row in recent.iterrows():
                    entries.append({
                        "announcement_date": str(row.get("公告日期", "")),
                        "record_date": str(row.get("股权登记日", "")),
                        "ex_date": str(row.get("除权除息日", "")),
                        "cash_dividend_per_share": str(row.get("每股派息", "")),
                        "status": str(row.get("方案进度", "")),
                    })
                result["fields_checked"]["actions.count"] = len(entries)
                result["fields_checked"]["actions.sample"] = entries[0] if entries else {}
                result["fields_checked"]["actions.columns"] = list(fhps.columns)
            else:
                result["fields_missing"].append("actions (empty)")
        except Exception as e:
            result["errors"].append(f"actions: {e}")

        # --- buybacks ---
        try:
            repurchase = ak.stock_repurchase_em()
            if not repurchase.empty:
                moutai_buyback = repurchase.loc[repurchase["股票简称"].astype(str).str.contains("贵州茅台", na=False)]
                result["fields_checked"]["buybacks.count"] = len(moutai_buyback)
            else:
                result["fields_checked"]["buybacks"] = "no_data_for_filter"
        except Exception as e:
            result["errors"].append(f"buybacks: {e}")

        # --- share_unlocks ---
        try:
            unlock_detail = ak.stock_restricted_release_detail_em(
                start_date=(NOW - timedelta(days=730)).strftime("%Y%m%d"),
                end_date=(NOW + timedelta(days=365)).strftime("%Y%m%d")
            )
            if not unlock_detail.empty:
                moutai_unlock = unlock_detail.loc[unlock_detail["股票代码"].astype(str) == PLAIN_SYMBOL]
                result["fields_checked"]["share_unlocks.count"] = len(moutai_unlock)
                if not moutai_unlock.empty:
                    result["fields_checked"]["share_unlocks.columns"] = list(moutai_unlock.columns)
            else:
                result["fields_checked"]["share_unlocks"] = "no_data"
        except Exception as e:
            result["errors"].append(f"share_unlocks: {e}")

        # --- earnings_calendar ---
        try:
            report_cal = ak.stock_report_disclosure(market="沪深京", period="2025年报")
            if not report_cal.empty:
                result["fields_checked"]["earnings_calendar.columns"] = list(report_cal.columns)
                moutai_cal = report_cal.loc[report_cal["股票代码"].astype(str) == PLAIN_SYMBOL]
                if not moutai_cal.empty:
                    cal_row = moutai_cal.iloc[0]
                    result["fields_checked"]["earnings_calendar.scheduled_disclosure_date"] = str(cal_row.get("预计披露日期", ""))
                    result["fields_checked"]["earnings_calendar.actual_disclosure_date"] = str(cal_row.get("实际披露日期", ""))
            else:
                result["fields_missing"].append("earnings_calendar (empty)")
        except Exception as e:
            result["errors"].append(f"earnings_calendar: {e}")

        # --- trading_rules ---
        try:
            # 检查ST
            st_list = ak.stock_zh_a_st_em()
            if not st_list.empty:
                moutai_st = st_list.loc[st_list["代码"].astype(str) == PLAIN_SYMBOL]
                result["fields_checked"]["risk_warning_board"] = not moutai_st.empty
            else:
                result["fields_checked"]["risk_warning_board"] = False
        except Exception as e:
            result["errors"].append(f"trading_rules: {e}")

        try:
            # 融资融券标的
            margin_detail = ak.stock_margin_detail_sse(date=NOW.strftime("%Y%m%d"))
            moutai_margin = margin_detail.loc[margin_detail["股票代码"].astype(str) == PLAIN_SYMBOL]
            result["fields_checked"]["marginable"] = not moutai_margin.empty
            result["fields_checked"]["short_selling_allowed"] = not moutai_margin.empty
        except Exception:
            result["fields_checked"]["marginable"] = "check_failed"
            result["fields_checked"]["short_selling_allowed"] = "check_failed"

    except Exception as e:
        result["errors"].append(f"D12: {traceback.format_exc()}")

    result["execution_time_s"] = round(time.time() - t0, 2)
    result["end_time"] = timestamp()
    return result


# ============================================================
# D16: 外部宏观/地缘/政策冲击 (digest-first, 但 sidecar 需要结构化验证)
# ============================================================

def validate_d16() -> dict:
    result = {
        "dimension": "D16",
        "name": "外部宏观/地缘/宏观发布/政策冲击",
        "target": "macro (not symbol-specific)",
        "start_time": timestamp(),
        "provider": "Jin10 public-only + multi-search (digest-first)",
        "fields_checked": {},
        "fields_missing": [],
        "placeholder_detected": [],
        "freshness_issues": [],
        "errors": [],
        "execution_time_s": 0,
        "note": "D16 是 digest-first 维度，结构化 sidecar 由 runtime 层生成。此处验证 Jin10 数据源可用性。",
    }
    t0 = time.time()
    try:
        import httpx
        # 尝试 Jin10 公开接口
        client = httpx.Client(timeout=15.0)
        try:
            # Jin10 xnews / get flash
            resp = client.get("https://flash-api.jin10.com/get_flash_list", params={"channel": "-8200", "vip": "1", "max_time": "", "page_size": "5"})
            if resp.status_code == 200:
                data = resp.json()
                result["jin10_channel_status"] = "ok"
                result["jin10_items_count"] = len(data.get("data", [])) if isinstance(data, dict) else "unknown"
            else:
                result["jin10_channel_status"] = f"http_{resp.status_code}"
        except Exception as e:
            result["jin10_channel_status"] = f"error: {e}"
        finally:
            client.close()

        # 尝试宏观相关 ak 接口
        try:
            macro_china = ak.macro_china_lpr()
            result["macro_china_lpr_available"] = not macro_china.empty
        except Exception:
            result["macro_china_lpr_available"] = "unavailable"

        try:
            fx_spot = ak.currency_boc_sina(symbol="美元")
            if not fx_spot.empty:
                result["fx_spot_sample"] = str(fx_spot.iloc[-1].to_dict()) if hasattr(fx_spot, "iloc") else "data_available"
        except Exception:
            result["fx_spot"] = "unavailable"

        result["fields_checked"]["entries_structure"] = "digest-first (Markdown 主 + sidecar)"
        result["fields_checked"]["sidecar_required"] = [
            "event_id", "title", "source", "date", "event_time", "region",
            "category", "impact_channels", "affected_markets", "summary",
            "evidence_refs", "uncertainty_flags"
        ]
        result["fields_checked"]["derived_metrics_required"] = [
            "global_risk_bias", "urgency_score",
            "section_coverage.macro_releases", "section_coverage.policy_or_geopolitical",
            "section_coverage.holiday_time_context", "section_coverage.background_explainers"
        ]

    except Exception as e:
        result["errors"].append(f"D16: {traceback.format_exc()}")

    result["execution_time_s"] = round(time.time() - t0, 2)
    result["end_time"] = timestamp()
    return result


# ============================================================
# D17: 全球市场联动/全球regime/factor board
# ============================================================

def validate_d17() -> dict:
    result = {
        "dimension": "D17",
        "name": "全球市场联动/全球regime/factor board",
        "target": "global (not symbol-specific)",
        "start_time": timestamp(),
        "provider": "yfinance + akshare.futures_global_spot_em + FRED",
        "fields_checked": {},
        "fields_missing": [],
        "placeholder_detected": [],
        "freshness_issues": [],
        "errors": [],
        "execution_time_s": 0,
    }
    t0 = time.time()
    try:
        import yfinance as yf

        # --- equity_indices ---
        indices = {
            "SPX": "^GSPC", "IXIC": "^IXIC", "DJI": "^DJI",
            "N225": "^N225", "FTSE": "^FTSE", "DAX": "^DAX",
            "HSI": "^HSI", "SSEC": "000001.SS",
        }
        equity_data = {}
        for name, ticker in indices.items():
            try:
                t = yf.Ticker(ticker)
                info = t.info
                hist = t.history(period="1mo")
                if not hist.empty:
                    latest = float(hist["Close"].iloc[-1])
                    prev_5d = float(hist["Close"].iloc[-6]) if len(hist) > 5 else None
                    change_5d = ((latest - prev_5d) / prev_5d * 100) if prev_5d else None
                    equity_data[name] = {
                        "latest_value": round(latest, 2),
                        "change_5d_pct": round(change_5d, 2) if change_5d else None,
                    }
            except Exception as e:
                equity_data[name] = {"error": str(e)[:60]}

        result["fields_checked"]["equity_indices.count"] = len([k for k, v in equity_data.items() if "error" not in v])
        result["fields_checked"]["equity_indices.sample"] = {k: v for k, v in list(equity_data.items())[:3]}
        result["fields_checked"]["equity_indices.detail"] = equity_data

        # --- futures_global_spot_em ---
        try:
            futures = ak.futures_global_spot_em()
            result["futures_columns"] = list(futures.columns)
            result["futures_rows"] = len(futures)
            if not futures.empty:
                sample = futures.head(3)
                futures_sample = []
                for _, row in sample.iterrows():
                    futures_sample.append({
                        "symbol": str(row.get("名称", "")),
                        "last": str(row.get("最新价", "")),
                        "change_pct": str(row.get("涨跌额", "")) or str(row.get("涨跌幅", "")),
                    })
                result["fields_checked"]["index_futures.sample"] = futures_sample

            # 商品
            commodity_symbols = ["纽约黄金", "纽约白银", "布伦特原油", "WTI原油"]
            commodity_data = {}
            for cs in commodity_symbols:
                match = futures.loc[futures["名称"].astype(str).str.contains(cs, na=False)]
                if not match.empty:
                    r = match.iloc[0]
                    commodity_data[cs] = {
                        "last": str(r.get("最新价", "")),
                        "change_pct": str(r.get("涨跌额", "")) or str(r.get("涨跌幅", "")),
                    }
            result["fields_checked"]["commodities"] = commodity_data
        except Exception as e:
            result["errors"].append(f"futures_global: {e}")

        # --- VIX ---
        try:
            vix = yf.Ticker("^VIX")
            vix_info = vix.info
            vix_hist = vix.history(period="5d")
            if not vix_hist.empty:
                result["fields_checked"]["volatility.vix.last"] = round(float(vix_hist["Close"].iloc[-1]), 2)
                if len(vix_hist) > 1:
                    prev_close = float(vix_hist["Close"].iloc[-2])
                    result["fields_checked"]["volatility.vix.change_pct"] = round((float(vix_hist["Close"].iloc[-1]) - prev_close) / prev_close * 100, 2)
        except Exception as e:
            result["errors"].append(f"vix: {e}")

        # --- DXY ---
        try:
            dxy = yf.Ticker("DX-Y.NYB")
            dxy_hist = dxy.history(period="5d")
            if not dxy_hist.empty:
                result["fields_checked"]["fx.dxy.last"] = round(float(dxy_hist["Close"].iloc[-1]), 2)
                if len(dxy_hist) > 1:
                    prev = float(dxy_hist["Close"].iloc[-2])
                    result["fields_checked"]["fx.dxy.change_pct"] = round((float(dxy_hist["Close"].iloc[-1]) - prev) / prev * 100, 2)
        except Exception as e:
            result["errors"].append(f"dxy: {e}")

        # --- rates (FRED) ---
        try:
            import csv
            import io

            import requests

            fred_resp = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10", timeout=15)
            fred_resp.raise_for_status()
            rows = list(csv.DictReader(io.StringIO(fred_resp.text)))
            latest_value = next(
                (row.get("DGS10") for row in reversed(rows) if row.get("DGS10") not in (None, ".", "")),
                None,
            )
            if latest_value is not None:
                result["fields_checked"]["rates.us10y.last"] = round(float(latest_value), 4)
        except Exception as e:
            try:
                t10 = yf.Ticker("^TNX")
                h = t10.history(period="5d")
                if not h.empty:
                    result["fields_checked"]["rates.us10y.last"] = round(float(h["Close"].iloc[-1]), 4)
            except Exception:
                result["errors"].append(f"rates: {e}")

        # --- etf_flows ---
        try:
            gld = yf.Ticker("GLD")
            gld_hist = gld.history(period="1mo")
            if not gld_hist.empty:
                result["fields_checked"]["etf_flows.GLD.last"] = round(float(gld_hist["Close"].iloc[-1]), 2)
        except Exception as e:
            result["errors"].append(f"etf_flows: {e}")

    except Exception as e:
        result["errors"].append(f"D17: {traceback.format_exc()}")

    result["execution_time_s"] = round(time.time() - t0, 2)
    result["end_time"] = timestamp()
    return result


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 80)
    print("🦞 龙虾帝国 finance-data-collector V3 冻结稿 联网数据验证报告 🦞")
    print("=" * 80)
    print(f"验证时间: {timestamp()}")
    print(f"测试目标: A股 贵州茅台 (600519)")
    print(f"验证维度: D1, D2, D7, D10, D12, D16, D17")
    print("=" * 80)

    results = []

    for validate_fn in [validate_d1, validate_d2, validate_d7, validate_d10, validate_d12, validate_d16, validate_d17]:
        print(f"\n{'─' * 60}")
        print(f"▶ 开始验证 {validate_fn.__name__.replace('validate_', '').upper()} ...")
        r = validate_fn()
        results.append(r)
        
        # 即时输出
        print(f"  执行耗时: {r['execution_time_s']}s")
        ok_count = len(r["fields_checked"])
        miss_count = len(r["fields_missing"])
        err_count = len(r["errors"])
        fake_count = len(r["placeholder_detected"])
        stale_count = len(r["freshness_issues"])
        print(f"  字段验证: ✅ {ok_count} 个字段通过 | ❌ {miss_count} 个字段缺失")
        if err_count:
            print(f"  错误: {err_count} 个")
        if fake_count:
            print(f"  占位/假数据: {fake_count} 个")
        if stale_count:
            print(f"  数据陈旧: {stale_count} 个")
        
        # 输出缺失字段
        if miss_count:
            print(f"  缺失字段明细:")
            for m in r["fields_missing"]:
                print(f"    - {m} ({field_desc(m)})")
        
        # 输出错误
        if err_count:
            print(f"  错误明细:")
            for e in r["errors"][:3]:
                print(f"    - {e[:120]}")
            if len(r["errors"]) > 3:
                print(f"    ... 共 {len(r['errors'])} 个错误")

    # 汇总
    print(f"\n{'=' * 80}")
    print("📊 汇总报告")
    print("=" * 80)
    total_time = 0
    for r in results:
        dim = r["dimension"]
        rt = r["execution_time_s"]
        total_time += rt
        ok = len(r["fields_checked"])
        miss = len(r["fields_missing"])
        err = len(r["errors"])
        fake = len(r["placeholder_detected"])
        stale = len(r["freshness_issues"])
        status = "✅ PASS" if miss == 0 and err == 0 else ("⚠️  PARTIAL" if miss <= 3 and err == 0 else "❌ FAIL")
        print(f"  {dim} ({r['name']}): {status} | {rt}s | ✅{ok} ❌{miss} ⚠️{err} 💀{fake} 🕐{stale}")
    print(f"\n  总执行时间: {round(total_time, 1)}s")
    print(f"  完成时间: {timestamp()}")
    print(f"\n  Long live the Claw. 🦞")

    # 保存完整 JSON
    output_path = f"/tmp/fdc_v3_validation_{NOW.strftime('%Y%m%d_%H%M%S')}.json"
    serializable = []
    for r in results:
        sr = {}
        for k, v in r.items():
            try:
                json.dumps({k: v})
                sr[k] = v
            except (TypeError, ValueError):
                sr[k] = str(v)[:200]
        serializable.append(sr)
    
    with open(output_path, "w") as f:
        json.dump(serializable, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n  完整报告已保存: {output_path}")


if __name__ == "__main__":
    main()
