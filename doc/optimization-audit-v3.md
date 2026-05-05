# 🦞 V3 7 维联网验证 — 低效模式审计与优化方案

> 审计时间: 2026-05-05 | 审计人: 龙虾大帝
> 审计范围: D1/D2/D7/D10/D12/D16/D17 runtime + provider 源码
> 原则: 只出方案，不动代码；所有 API 引用基于 akshare 1.18.55 官方 docstring 与源码

---

## 一、发现的问题模式

### 模式 A: 全市场扫描 → 本地过滤（akshare 封装缺陷）

**特征**: akshare 函数不暴露底层 API 已有的 stock 过滤参数，强制拉全市场数据，再由调用方本地过滤。

#### A1 — `stock_repurchase_em()`（D12 回购）

| 项 | 详情 |
|---|------|
| **akshare 签名** | `stock_repurchase_em() -> DataFrame` — 无参数 |
| **akshare docstring** | "东方财富网-数据中心-股票回购-股票回购数据" |
| **底层 API** | `https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPTA_WEB_GETHGLIST_NEW` |
| **底层支持过滤** | `filter=(DIM_SCODE="600519")` ✅ |
| **当前行为** | 分 11 页拉全市场 5088 行，耗时 **~27s**，然后本地过滤茅台 → 2 行 |
| **直达方式** | 加 `filter=(DIM_SCODE="600519")` → 1 页 2 行，耗时 **0.22s** |
| **改善倍数** | **122x** |

**证据** (裸调验证):
```python
# 全市场 (akshare 默认)
r = requests.get(api, params={..., 'reportName': 'RPTA_WEB_GETHGLIST_NEW'})
# → 5088 rows, 11 pages, ~27s

# 带过滤 (绕过 akshare)
r = requests.get(api, params={..., 'reportName': 'RPTA_WEB_GETHGLIST_NEW',
                                'filter': '(DIM_SCODE="600519")'})
# → 2 rows, 1 page, 0.22s
```

**修复方向**: 绕过 akshare 封装，直接调 EastMoney datacenter-web API 并传入 `filter` 参数。

---

#### A2 — `stock_report_disclosure()`（D12 财报日历）

| 项 | 详情 |
|---|------|
| **akshare 签名** | `stock_report_disclosure(market="沪深京", period="2021年报") -> DataFrame` |
| **akshare docstring** | "巨潮资讯-首页-数据-预约披露" |
| **底层 API** | `http://www.cninfo.com.cn/new/information/getPrbookInfo` |
| **底层支持过滤** | `stockCode` 参数 ✅（源码第 37 行硬编码为 `""`) |
| **当前行为** | 拉全市场（如沪深京 5518 行），耗时 **~1.8s**，然后本地过滤 |
| **直达方式** | `stockCode="600519"` → 1 行，耗时 **0.43s** |
| **改善倍数** | **4x** |

**证据** (akshare 源码 `stock_report_disclosure` 第 37 行):
```python
params = {
    "sectionTime": period_map[period],
    "market": market_map[market],
    "stockCode": "",          # ← 硬编码为空! 底层 API 支持但未暴露
    "pagesize": "10000",
    "pagenum": "1",
}
```

**修复方向**: 绕过 akshare 封装，直接调 cninfo API 并传入 `stockCode`。

---

#### A3 — `stock_margin_detail_sse()`（D7 融资融券明细）

| 项 | 详情 |
|---|------|
| **akshare 签名** | `stock_margin_detail_sse(date: str) -> DataFrame` |
| **akshare docstring** | "上海证券交易所-融资融券数据-融资融券明细" |
| **底层 API** | SSE margin detail |
| **当前行为** | 给定 date 返回全市场融资融券明细，然后本地过滤 symbol |
| **改善方向** | 如果底层 API 无 stock 过滤，则走缓存层（全市场日级缓存，单标的读缓存） |

---

#### A4 — `stock_zh_a_st_em()`（D12 ST 列表）

| 项 | 详情 |
|---|------|
| **akshare 签名** | `stock_zh_a_st_em() -> DataFrame` |
| **akshare docstring** | "东方财富网-行情中心-沪深个股-风险警示板" |
| **当前行为** | 全市场 ST 列表，耗时 **~8.75s**，只为判断一个标的 |
| **改善方向** | 日级缓存；或改用 `display_name.startswith("ST")` 的启发式判断（项目中已有此逻辑但仅作 fallback） |

---

### 模式 B: 盲推日期回溯 — 无交易日历（代码设计缺陷）

**特征**: 函数 `_candidate_trade_dates()` 只跳过周末（`weekday() >= 5`），完全不知道法定节假日。在节假日后的周一，会浪费多个 API 调用。

**源码位置**: `src/finance_data_collector/runtime/support/parse.py:215`

```python
def _candidate_trade_dates(*, lookback_days: int = 10) -> list[str]:
    now = datetime.now(timezone.utc)
    dates: list[str] = []
    for offset in range(lookback_days):
        candidate = now - timedelta(days=offset)
        if candidate.weekday() >= 5:   # ← 只知道周末，不知道春节/五一/国庆
            continue
        dates.append(candidate.strftime("%Y%m%d"))
    return dates
```

**影响面**（调用点统计）:

| 文件 | 行号 | 场景 |
|------|------|------|
| `d7_market_structure_runtime.py` | 490 | SSE margin detail (批量) |
| `d7_market_structure_runtime.py` | 508 | SSE margin detail (单股) |
| `d7_market_structure_runtime.py` | 529 | SZSE margin detail |
| `d7_market_structure_runtime.py` | 553 | margin_ratio_pa fallback |
| `d7_market_structure_runtime.py` | 1066 | pledge cninfo fallback |
| `d7_market_structure_runtime.py` | 1093 | margin_ratio_pa (lookback 10) |
| `d12_event_rule_metadata_runtime.py` | 479 | margin_ratio_pa |

**最坏情况**: 五一/十一/春节长假后周一 → 每个调用点回退 5-7 天 → 7 个调用点 × 5 次无效 API = **35+ 次浪费**

**已有能力**: akshare 提供 `tool_trade_date_hist_sina()` 返回 8797 个真实交易日（1990-12-19 ~ 2026-12-31），精确跳过所有节假日。

**修复方向**: 将 `_candidate_trade_dates()` 改为基于 `tool_trade_date_hist_sina()` 的交易日历查询。

---

### 模式 C: 多层 fallback 各自独立回退

D7 的 margin/pledge 取数有 **4 层 fallback**，每层都独立调用 `_candidate_trade_dates()`：

```
SSE batch (margin_detail_sse)     → _candidate_trade_dates()
  ↓ 失败
SSE generic (margin_detail_sse)   → _candidate_trade_dates()
  ↓ 失败
margin_ratio_pa                   → _candidate_trade_dates()
  ↓ 失败
cninfo equity_mortgage (pledge)   → _candidate_trade_dates()
```

**问题**: 4 层 × 各自回退 5-7 天 = 最多 20-28 次 API 调用才拿到一个 margin 数据。

**修复方向**: 交易日历统一查询 + 日期缓存共享，避免重复计算。

---

### 模式 D: D7 北向持股日期陈旧

| 项 | 详情 |
|---|------|
| **API** | `ak.stock_hsgt_individual_em(symbol="600519")` |
| **当前返回** | disclosure_date = **2024-08-16**（630 天前） |
| **影响** | `northbound.holding_shares` / `holding_value` 基于 2024-08-16 计算，严重过期 |

**akshare docstring** 未说明此行为。需确认是 akshare 1.18.55 的 bug 还是东方财富接口变更。

---

### 模式 E: D16 宏观数据单点故障

Jin10 公开接口在测试时刻返回 HTTP 502。当前 D16 完全依赖 Jin10（flash/calendar/holidays/events/xnews），无 fallback。

**修复方向**: 增加 backup provider（如 Sina 财经日历、东方财富宏观日历）。

---

### 模式 F: D17 yfinance 限流

多维度共用 yfinance 后在 D17 触发 `Too Many Requests`。当前 D17 使用 akshare `index_global_spot_em` 作为替代已可用，但期货 `futures_global_spot_em` 存在超时问题。

---

## 二、问题优先级矩阵

| 优先级 | 问题 | 影响维度 | 预估改善 | 实施难度 |
|--------|------|----------|----------|----------|
| 🔴 P0 | 交易日历模块（`_candidate_trade_dates` 盲推） | D7, D12 | 消除节假日浪费，精确回退1天 | ✅ 方案定稿 [设计文档](trading-calendar-module-design.md) |
| 🔴 P0 | `stock_repurchase_em` 全量拉 | D12 | 27s→0.22s (122x) | 低（直调 API） |
| 🟠 P1 | `stock_report_disclosure` 全量拉 | D12 | 1.8s→0.43s (4x) | 低（直调 API） |
| 🟠 P1 | D7 多层 fallback 独立回退 | D7 | 减少重复调用 | 中 |
| 🟡 P2 | `stock_zh_a_st_em` 全量拉 | D12 | 8.75s 可免 | 低（加缓存） |
| 🟡 P2 | D7 北向持股日期陈旧 | D7 | 数据新鲜性 | 需确认根因 |
| 🟡 P2 | D16 Jin10 SPOF | D16 | 容灾能力 | 中 |
| 🔵 P3 | D17 yfinance 限流 | D17 | 稳定性 | 低（已有 akshare 替代） |

---

## 三、关键 akshare API 参考

| API | 签名 | 参数 | 支持单股过滤? |
|-----|------|------|-------------|
| `stock_repurchase_em` | `() -> DataFrame` | 无 | ❌ (底层 API 支持) |
| `stock_report_disclosure` | `(market, period) -> DataFrame` | market, period | ❌ (底层 API 的 stockCode 被硬编码为 "") |
| `stock_margin_detail_sse` | `(date) -> DataFrame` | date | ❌ |
| `stock_margin_detail_szse` | `(date) -> DataFrame` | date | ❌ |
| `stock_margin_ratio_pa` | `(symbol, date) -> DataFrame` | symbol, date | ✅ (symbol = "沪市"/"深市" 不是股票代码) |
| `stock_bid_ask_em` | `(symbol) -> DataFrame` | symbol (股票代码) | ✅ |
| `stock_hsgt_individual_em` | `(symbol) -> DataFrame` | symbol (股票代码) | ✅ |
| `stock_fhps_detail_em` | `(symbol) -> DataFrame` | symbol (股票代码) | ✅ |
| `stock_zh_a_st_em` | `() -> DataFrame` | 无 | ❌ |
| `tool_trade_date_hist_sina` | `() -> DataFrame` | 无 | N/A (交易日历) |

---

## 四、优化实施建议

### 第一阶段（基础 + 快速止血）
1. **交易日历模块**: 新建 `trading_calendar.py`，基于 `exchange_calendars` 单源（[设计文档](trading-calendar-module-design.md)）
2. **替换 `_candidate_trade_dates()`**: D7/D12 全部切换到交易日历精确查询
3. **D12 回购**: 直调 EastMoney API + `filter` 参数，预期 27s→0.22s
4. **D12 财报日历**: 直调 cninfo API + `stockCode` 参数，预期 1.8s→0.43s

### 第二阶段（缓存 + 优化）
5. **D12 ST 检查**: 日级缓存 `stock_zh_a_st_em()` 结果
6. **D7 margin 多层 fallback 收束**: 基于交易日历的 trade_date 统一推进

### 第三阶段（容灾 + 调查）
7. **D16 fallback**: 增加 Sina/163 宏观日历作为 Jin10 备份
8. **D7 北向**: 调查 `stock_hsgt_individual_em` 日期陈旧根因，必要时换数据源

---

> **Long live the Claw. 🦞**
> 审计完毕。7 维全联网验证 + 源码级审计，所有结论均有 akshare docstring / 源码 / 实测数据支撑。
