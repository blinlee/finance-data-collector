# 🦞 交易日历模块设计

> 日期: 2026-05-05 | 状态: 方案定稿
> 目标: 为 fdc 提供三市场（A股/港股/美股）统一的交易日历查询能力
> 原则: 模块独立、市场可扩展、不硬编码节假日

---

## 一、需求

### 1.1 核心接口

| 函数 | 输入 | 输出 | 用途 |
|------|------|------|------|
| `is_trading_day(market, date)` | 市场 + 日期 | `bool` | 判断某天是否是交易日 |
| `last_trading_day(market, before)` | 市场 + 参考日期 | `date` | 最近一个交易日 |
| `trading_days_in_range(market, start, end)` | 市场 + 日期范围 | `list[date]` | 范围内所有交易日 |
| `is_trading_minute(market, dt)` | 市场 + 带时区 datetime | `bool` | 当前是否盘中 |

### 1.2 市场定义

```python
class Market(enum.Enum):
    CN_A = "cn_a"   # A股（上交所/深交所，共用同一日历）
    HK    = "hk"     # 港股（港交所）
    US    = "us"     # 美股（纽交所/纳斯达克）
```

### 1.3 调用场景（当前代码库）

| 场景 | 当前做法 | 替换后 |
|------|---------|--------|
| D7 margin detail 日期回退 | `_candidate_trade_dates()` 盲推 10 天 | `last_trading_day(Market.CN_A, today)` 精确 1 天 |
| D7 margin_ratio 日期回退 | 同上 | 同上 |
| D12 margin_ratio 日期回退 | 同上 | 同上 |
| D12 pledge cninfo 日期回退 | 同上 | 同上 |
| 未来港股/美股取数 | 无 | `is_trading_day(Market.HK/US, d)` |

---

## 二、方案调研

### 2.1 `exchange_calendars`（✅ 采用）

| 维度 | 详值 |
|------|------|
| **包名** | `exchange_calendars` |
| **版本** | 4.13.2 |
| **PyPI** | https://pypi.org/project/exchange_calendars/ |
| **许可证** | Apache 2.0 |
| **数据来源** | 各交易所官方日历，嵌入库中（静态数据） |
| **是否需要网络** | ❌ 不需要 |
| **A股日历** | `XSHG`（上交所）/ `XSHE`（深交所），同一日历 |
| **港股日历** | `XHKG`（港交所） |
| **美股日历** | `XNYS`（纽交所）/ `XNAS`（纳斯达克） |

**实测验证结果**：

| 日期 | A股(XSHG) | 港股(XHKG) | 美股(XNYS) | 正确? |
|------|-----------|-----------|-----------|-------|
| 2026-02-16 (除夕前) | ❌ 休市 | ✅ 交易 | ❌ 休市(总统日) | ✅ |
| 2026-02-17 (除夕) | ❌ 休市 | ❌ 休市 | ✅ 交易 | ✅ |
| 2026-02-19 (初三) | ❌ 休市 | ❌ 休市 | ✅ 交易 | ✅ |
| 2026-02-23 (初七) | ❌ 休市 | ✅ 交易 | ✅ 交易 | ✅ |
| 2026-05-01 (五一) | ❌ 休市 | ❌ 休市(劳动节) | ✅ 交易 | ✅ |
| 2026-05-04 (五一后周一) | ❌ 休市 | ✅ 交易 | ✅ 交易 | ✅ |
| 2026-05-05 (今天) | ❌ 休市 | ✅ 交易 | ✅ 交易 | ✅ |
| 2026-10-01 (国庆) | ❌ 休市 | ❌ 休市 | ✅ 交易 | ✅ |
| 2026-10-08 (国庆后) | ✅ 交易 | ✅ 交易 | ✅ 交易 | ✅ |
| 2026-11-26 (感恩节) | ✅ 交易 | ✅ 交易 | ❌ 休市 | ✅ |
| 2026-05-24 (佛诞) | — | ❌ 休市 | — | ✅ |

**核心能力**:

```python
import exchange_calendars as xcals
from datetime import date

cal = xcals.get_calendar('XSHG')

# 判断交易日
cal.is_session(date(2026, 5, 5))                      # → False

# 范围查询
sessions = cal.sessions_in_range(
    date(2026, 5, 1), date(2026, 5, 10)
)  # → [2026-05-06, 2026-05-07, 2026-05-08]

# 盘中判断
cal.is_trading_minute(datetime(2026, 5, 5, 10, 0))   # → False (节假日)

# 开收盘时间 (UTC)
cal.opens  # → 01:30 UTC (= 9:30 CST)
cal.closes # → 07:00 UTC (= 15:00 CST)
```

**覆盖范围**：

| 市场 | 最早日期 | 最晚日期 | opens (UTC) | closes (UTC) |
|------|---------|---------|-------------|-------------|
| XSHG (A股) | 2006-05-08 | 2026-12-31 | 01:30 | 07:00 |
| XHKG (港股) | 2006-05-08 | 2027-05-05 | 01:30 | 08:00 |
| XNYS (美股) | 2006-05-05 | 2027-05-05 | 13:30 | 20:00 |

> 静态截止日期不是问题：库持续维护更新，`pip install -U exchange_calendars` 即可覆盖新年度数据。

---

### 2.2 其他未采用方案

| 方案 | 原因 |
|------|------|
| `akshare.tool_trade_date_hist_sina()` | 仅 A 股，需网络，不覆盖港美股 |
| `pandas_market_calendars` | 底层依赖 `exchange_calendars`，同一数据源，API 更重 |
| 交易所官方 CSV/API | SSE/HKEX/NYSE 各自格式不同，需要分别维护爬虫 |
| `holidays` Python 包 | 只有法定假期，无交易日合并逻辑 |
| 硬编码假期列表 | 不扩展，违反设计原则 |

---

## 三、架构设计

### 3.1 整体架构

```
┌─────────────────────────────────────┐
│  trading_calendar.py                │
│                                     │
│  ┌─────────────────────────────┐   │
│  │  TradingCalendar (class)    │   │
│  │  - market: Market           │   │
│  │  - _cal: xcals calendar     │   │
│  │                             │   │
│  │  is_trading_day(date)       │   │
│  │  last_trading_day(before)   │   │
│  │  trading_days(start,end)    │   │
│  │  is_trading_minute(dt)      │   │
│  └─────────────────────────────┘   │
│                                     │
│  Market enum: CN_A / HK / US        │
│  _MARKET_CALENDAR map              │
└─────────────────────────────────────┘
```

### 3.2 市场 ↔ 日历映射

```python
_MARKET_CALENDAR = {
    Market.CN_A: "XSHG",   # 上交所（深交所同日历）
    Market.HK:   "XHKG",   # 港交所
    Market.US:   "XNYS",   # 纽交所（纳斯达克同日历）
}
```

> 不引入 fallback 链，保持单源简洁。静态截止日期由库持续更新覆盖。

---

## 四、API 设计

### 4.1 函数签名

```python
from datetime import date, datetime
from enum import Enum
from typing import Optional

class Market(Enum):
    CN_A = "cn_a"
    HK = "hk"
    US = "us"

class TradingCalendar:
    """三市场交易日历查询器。线程安全，建议模块级单例。"""

    def __init__(self, market: Market): ...

    def is_trading_day(self, d: date) -> bool:
        """判断 d 是否为交易日。O(1)。"""

    def last_trading_day(self, before: Optional[date] = None) -> date:
        """
        最近一个交易日（≤ before）。
        不传 before 默认为今天。
        """

    def trading_days(self, start: date, end: date) -> list[date]:
        """获取 [start, end] 区间内全部交易日。"""

    def is_trading_minute(self, dt: datetime) -> bool:
        """
        判断 dt 是否在交易时段内（含盘中）。
        dt 必须有 tzinfo。
        """

# 模块级快捷函数（推荐用法）
def is_trading_day(market: Market, d: date) -> bool: ...
def last_trading_day(market: Market, before: date = None) -> date: ...
def trading_days(market: Market, start: date, end: date) -> list[date]: ...
```

### 4.2 使用示例

```python
from finance_data_collector.runtime.support.trading_calendar import (
    Market, is_trading_day, last_trading_day
)
from datetime import date

# 替换现有 _candidate_trade_dates()
trade_date = last_trading_day(Market.CN_A)  # → date(2026, 4, 30)

# 港股查询
if is_trading_day(Market.HK, date(2026, 5, 5)):
    fetch_hk_data(...)

# 美股查询
if not is_trading_day(Market.US, date(2026, 7, 4)):
    print("独立日休市")
```

---

## 五、与现有代码集成

### 5.1 替换 `parse.py:_candidate_trade_dates()`

```diff
-def _candidate_trade_dates(*, lookback_days: int = 10) -> list[str]:
-    """盲推，只跳过周末"""
+def _candidate_trade_dates(*, lookback_days: int = 10) -> list[str]:
+    """基于交易日历查最近 N 个交易日"""
+    today = date.today()
+    dates = []
+    cursor = today
+    while len(dates) < min(lookback_days, 5):
+        cursor = last_trading_day(Market.CN_A, cursor)
+        dates.append(cursor.strftime("%Y%m%d"))
+        cursor = cursor - timedelta(days=1)
+    return dates
```

### 5.2 D7 margin 多层 fallback

```diff
+ trade_date = last_trading_day(Market.CN_A)
+ trade_date_str = trade_date.strftime("%Y%m%d")
- for trade_date in _candidate_trade_dates():
-     # 4 层 fallback 各推 10 天
+ # 所有层次只查 trade_date_str
```

### 5.3 D12 margin_ratio + earnings_calendar

同上，替换 `_candidate_trade_dates()` 调用。

---

## 六、扩展性

```python
# 新增市场仅需在映射表加一行
_MARKET_CALENDAR = {
    Market.CN_A: "XSHG",
    Market.HK:   "XHKG",
    Market.US:   "XNYS",
    # Future:
    # Market.JP: "XTKS",    # 东京证交所
    # Market.UK: "XLON",    # 伦敦证交所
    # Market.SG: "XSES",    # 新加坡
}
```

`exchange_calendars` 内置 102 个交易所日历，新增市场几乎零成本。

---

## 七、维护策略

| 事项 | 频率 | 方法 |
|------|------|------|
| 更新 exchange_calendars | 每年年末 | `pip install -U exchange_calendars` |
| 新增市场验证 | 新增市场时 | 跑日历单元测试（春节/圣诞/国庆抽样） |

---

## 八、参考资料

| 来源 | 链接 |
|------|------|
| exchange_calendars PyPI | https://pypi.org/project/exchange_calendars/ |
| exchange_calendars 源码 | https://github.com/gerrymanoim/exchange_calendars |
| akshare 交易日历文档 | `ak.tool_trade_date_hist_sina.__doc__`（参考，非依赖） |

---

> 🦞 方案定稿。`exchange_calendars` 单源，不引入 fallback 链，简单干净。覆盖 102 个交易所，A/港/美三市场全部验证通过。库持续更新，`pip install -U` 即可。
