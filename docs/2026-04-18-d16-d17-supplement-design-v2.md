# D16 / D17 专项补充设计（v2）

- 文档状态：Draft v2（重构版专项补充设计）
- 日期：2026-04-18
- 所属项目：`finance-data-collector` / `invest-analysis`
- 主 PRD：`docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- runtime contract：`docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
- 旧文保留：`docs/2026-04-18-jin10-public-only-ingestion-design.md`

---

## 1. 文档角色与边界

这份文档是 **D16 / D17 的专项补充设计**。

它只负责：
- 定义 D16 / D17 的 source family 与 provider 组合
- 冻结 phase 1 最现实的主骨架 / backup / enhancement
- 说明 D16 / D17 的 artifact 选择理由
- 记录 unresolved item 与默认处理语义

它**不负责**：
- 重新定义 D1~D17 的总维度体系（见主 PRD）
- 展开运行时字段 / JSON / Markdown contract（见 contract 文档）
- 直接替代实现计划

一句话：

> **PRD 定义“为什么有 D16 / D17”；contract 定义“文件怎么长”；本文定义“这些维度从哪里来、如何组合、现阶段哪里还没完全收口”。**

---

## 2. D16 / D17 语义边界

### 2.1 D16 是什么

**D16 = 外部宏观 / 地缘 / 宏观发布 / 政策冲击的解释上下文层。**

它负责：
- 宏观快讯
- 宏观发布与 release detail / surprise 信息
- 海外政策与央行信号
- 地缘政治与全球风险事件
- holiday / 休市 / 时间上下文
- 长文解释与冲击链路说明

它不负责：
- 目标标的自身新闻主流（那是 D9）
- 目标市场内部 benchmark / breadth（那是 D14）
- 研报 / 评级 / 盈利预测（那是 D10）

### 2.2 D17 是什么

**D17 = 全球市场联动 / global regime / factor board。**

它负责：
- 全球 equities
- equity index futures
- vol（至少 `VIX`）
- fx（至少 `DXY` 或严格标注的 proxy）
- rates（至少美债 `2Y / 10Y`）
- commodities（至少 `WTI / Brent / Gold / Silver`）
- ETF flows（至少 `GLD / SLV`）
- relative-value factors（至少 `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI`）

它不负责：
- 目标市场内部基准观察（那是 D14）
- 单一 provider 的宣传页能力堆砌

### 2.3 与配套文档的关系

- **主 PRD**：规定 D16 / D17 的制度位置、总边界、市场矩阵、主冻结原则
- **本文**：规定 D16 / D17 的 source 设计、provider 组合、phase 1 落地路径、治理边界与 unresolved item
- **contract 文档**：规定主文件、sidecar、shared registry、child 读取边界等运行时法律条文

---

## 3. D16 设计

### 3.1 D16 phase 1 要解决的问题

D16 phase 1 要回答的不是“世界上发生了多少宏观事件”，而是：

> **哪些外部冲击正在改变目标市场的风险偏好与定价环境，以及我们能否把这些信息以 digest-first 的方式稳定喂给分析链路。**

### 3.2 D16 phase 1 应收对象

1. 宏观快讯
2. 宏观发布列表 + release detail
3. 宏观事件 / 官员讲话 / 会议 / 风险事件
4. holiday / 休市 / 时间上下文
5. 深度解释文章 / 长文背景

### 3.3 D16 source family 设计

#### 主腿：Jin10 public-only 宏观链

当前 D16 最强的结构化主腿是 **Jin10 public-only**，原因：
- public-only 已验证可用
- 路由完整
- 能同时覆盖 flash / calendar / event / holiday / explanation
- 能把“发生了什么”和“市场如何解释它”接到一起

#### 补强腿：多源 web search / 媒体抓取

作用：
- 补政策原文
- 补国际媒体背景
- 补非 Jin10 视角的外部解释
- 补长文证据与上下文

### 3.4 D16 route 总表（phase 1）

| route_id | 数据 | source family | 关键路径 | 角色 |
|---|---|---|---|---|
| A | 宏观快讯 | Jin10 public flash | `flash-api.jin10.com/get_flash_list?channel=-8200&vip=1` | primary |
| B | 宏观发布列表 | Jin10 calendar data | `z3c.../get/data?date=YYYY-MM-DD&category=cj` | primary |
| C | 宏观发布 detail | Jin10 `jiedu` | `z3c.../web/data/jiedu?id=<data_id>` | primary |
| D | 宏观事件 | Jin10 event | `z3c.../get/event?date=YYYY-MM-DD&category=cj` | primary |
| E | holiday / 休市 | Jin10 holiday | `z3c.../page/holiday?category=cj` | primary |
| F | 深度解释文章 | Jin10 xnews | `xnews.jin10.com/details/<id>` | primary |
| G | 外部背景与补证 | web search / media scraping | 多源网页与媒体站点 | enhancement |

### 3.5 D16 artifact 设计判断

#### 已冻结结论
- D16 是 **digest-first + 结构化主腿** 的混合层
- 不是纯 narrative
- 也不是假装自己有完整宏观数据库
- 主 artifact 必须偏可读、可直接被 LLM 消费

#### 主 artifact 选择
- 主文件：`D16_external_macro_geopolitical_context.md`
- 标准运行默认产出的 sidecar：`D16_external_macro_events_index.json`（调试 / 实验态可省略，但必须显式说明）

#### 为什么主文件必须是 Markdown

不是偏好问题，而是因为 Jin10 D16 主腿天然混合了：
- flash
- calendar + `jiedu`
- event
- holiday
- xnews

如果硬压成单一 JSON 主文件，会把“先看摘要、再按对象类型下钻”的阅读顺序打散。

### 3.6 D16 main artifact 的 section skeleton

phase 1 固定为：

1. `本轮外部冲击总览`
2. `宏观发布与 jiedu`
3. `政策 / 地缘 / 风险事件`
4. `holiday / 时间上下文`
5. `长文解释与背景补证`

### 3.7 D16 raw / dataset 组织建议

```text
raw/jin10/flash/
raw/jin10/calendar/
raw/jin10/xnews/
datasets/jin10/public_flash/
datasets/jin10/calendar_indicator/
datasets/jin10/calendar_release_detail/
datasets/jin10/calendar_event/
datasets/jin10/calendar_holiday/
datasets/jin10/xnews/
```

原则：
- raw / dataset 继续按 source family 分仓
- calendar 内再细分 indicator / release detail / event / holiday
- sidecar 必须能通过 `md_anchor` 回链主文

### 3.8 D16 当前收口判断

| 子块 | primary | backup / enhancement | 当前状态 |
|---|---|---|---|
| 宏观快讯 | Jin10 flash | web/media enhancement | ready |
| 宏观发布列表 + detail | Jin10 `get/data` + `jiedu` | 无强替代 | ready |
| 宏观事件 / holiday | Jin10 `get/event` + `page/holiday` | web/media enhancement | ready |
| 长文解释 | Jin10 xnews | 多源媒体 | ready |

结论：

> **D16 在 phase 1 已基本收口：Jin10 public-only 是结构化主腿，多源搜索 / 媒体抓取是补强腿，主 artifact 用 digest-first 的可读上下文承接。**

---

## 4. D17 设计

### 4.1 D17 phase 1 要解决的问题

D17 phase 1 不是寻找“一个万能库”，而是要冻结一个：

> **足够真实、足够可运营、能服务 risk-on / risk-off 与跨资产联动判断的显式多源因子板。**

### 4.2 D17 必备子块

| 子块 | 最少覆盖 |
|---|---|
| 全球 equities | 美欧日韩主要股指 snapshot + history |
| equity index futures | 主要股指期货连续合约 / 近月合约 |
| vol | `VIX` |
| fx | `DXY` 或严格标注 proxy |
| rates | 美债 `2Y / 10Y` |
| commodities | `WTI / Brent / Gold / Silver` |
| ETF flows | `GLD / SLV` |
| relative-value factors | `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI` |

### 4.3 D17 核心设计原则

1. D17 天生就是多 provider 因子板，不该押单一库。
2. Python 库优先，但不为“单库统一”牺牲真实覆盖度。
3. 能本地派生的 factor，不再额外找 ratio provider 当主源。
4. page scrape 只做 snapshot / QA / enhancement，不包装成交易级正式主源。
5. 必须把 `primary / backup / enhancement / research-only / gap` 分开写。

### 4.4 D17 phase 1 主骨架（冻结）

> **`yfinance` + FRED + `akshare` + Jin10 DataCenter ETF + local derived layer`**

#### 分工

| 组件 | 负责内容 | 定位 |
|---|---|---|
| `yfinance` | global equities、`VIX`、部分 futures / commodities candidate | global ticker 主骨架 |
| FRED | 美债 `2Y / 10Y`、broad USD proxy | rates 官方主腿 |
| `akshare` | global index spot、`DXY` spot、股指期货连续合约、Gold / Silver / Brent 等 history | D17 最强 Python 补强腿 |
| Jin10 DataCenter ETF | `GLD / SLV` ETF flows | ETF flow 主腿 |
| local derived layer | `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI` | relative-value 正式主腿 |
| TradingEconomics public pages | commodities snapshot / QA | enhancement，不是主行情源 |

### 4.5 D17 与 artifact contract 的对齐要求

1. D17 主 artifact 默认与 `shared_canonical_identity_registry` 对齐；`instrument registry` 仅作为解释性别称，不再单独立项。
2. artifact 条目只保留最小 identity 片段：`canonical_id` / `symbol` / `display_name`。
3. `equity_indices` 必须显式保留 `target_market`：
   - 普通全球指数：`global`
   - bridge index：`cn` / `hk` / `us`
4. D14 / D17 如存在重复 bridge indices，D17 仍原位挂在 `equity_indices` 块内。
5. `equity_indices.price_like` 派生窗口冻结为：
   - `latest_value`
   - `change_5d`
   - `change_20d`
   - `change_60d`
   - `vs_ma20_pct`
   - `vs_ma60_pct`

---

## 5. D17 分子块 source 设计

### 5.1 全球 equities

#### primary
- `yfinance`

#### backup
- `FinanceDataReader`
- `akshare.index_global_spot_em`
- `akshare.index_global_hist_sina`

#### 当前判断
- `yfinance` 最适合做统一 registry 下的主 ticker 层
- `FinanceDataReader` 值得保留为 backup / research-only
- `akshare` 很适合补 global index spot 与部分 history

#### phase 1 最现实方案
- 先冻结：美国 + 欧洲 + 日本 + 韩国
- 先收：`S&P500 / Nasdaq / Dow / EuroStoxx50 or DAX / Nikkei225 / KOSPI`

### 5.2 equity index futures

#### primary
- `akshare.futures_global_spot_em`
- `akshare.futures_global_hist_em`

#### backup
- Yahoo futures ticker family（候选）
- `stock-sdk`（证据 / enhancement）

#### 当前判断
- `ES / NQ / YM` 连续合约最值得 phase 1 先上
- 非美股指期货当前仍应标 `partial`

### 5.3 vol（VIX）

#### primary
- `yfinance`

#### backup
- `FinanceDataReader('VIX')`

#### 当前判断
- `VIX` 先放 Yahoo family 主腿
- backup 仍不够强，这是未完全收口点之一

### 5.4 fx（DXY）

#### primary
- `akshare.index_global_spot_em()` 中的 `美元指数` spot

#### backup
- FRED `DTWEXBGS`（只可标成 broad USD proxy）

#### 当前判断
- exact `DXY` spot 现阶段 `akshare` 证据更硬
- exact `DXY history` 仍未完全收口
- 必须明确区分 exact `DXY` 与 proxy

### 5.5 rates（UST 2Y / 10Y）

#### primary
- FRED 直读 CSV
- 或 `pandas_datareader.fred.FredReader`

#### backup / enhancement
- `fredapi`

#### 推荐 series
- `DGS2`
- `DGS10`
- 可派生：`10Y-2Y`

#### 当前判断
- 这是 D17 里最稳的一块
- 也是最该走 official source 的一块

### 5.6 commodities

#### primary
- `akshare.futures_global_*`

#### backup / enhancement
- TradingEconomics public pages
- Yahoo commodities family（候选）

#### phase 1 先收
- `Gold`
- `Silver`
- `Brent`
- `WTI`（若 history 不稳先 partial）
- 可选 `Nat Gas / Copper`

#### 当前判断
- `akshare` 是 commodity history 最有现实价值的 Python 腿
- TE 页面适合 snapshot / QA，不适合主源

### 5.7 ETF flows（GLD / SLV）

#### primary
- Jin10 DataCenter ETF 公共接口族

#### backup / validation
- `SPDR GLD` 官方页
- `iShares SLV` 官方页

#### 核心接口
- `https://datacenter-api.jin10.com/reports/dates?category=etf&attr_id=1`
- `https://datacenter-api.jin10.com/reports/list_v2?category=etf&attr_id=1&max_date=YYYY-MM-DD`
- `https://datacenter-api.jin10.com/reports/dates?category=etf&attr_id=2`
- `https://datacenter-api.jin10.com/reports/list_v2?category=etf&attr_id=2&max_date=YYYY-MM-DD`

#### 当前判断
- 技术上已经足够支撑 phase 1
- 但治理上必须明确：`public-web-api-family` + `terms-review-required`

### 5.8 relative-value factors

#### primary
- local derived layer

#### phase 1 先做
- `gold_silver_ratio`
- `10Y-2Y`
- `Brent-WTI`

#### 当前判断
- 不应再找外部 ratio provider 当主源
- 正确做法是上游 legs 稳定以后，本地统一派生

---

## 6. D17 provider 总表（治理视角）

| source / stack | 覆盖子块 | officialness | 主要风险 | 推荐角色 |
|---|---|---|---|---|
| `yfinance` | equities / vol / 部分 futures / 部分 commodities | unofficial Yahoo wrapper | `personal-use-only` + rate-limit risk | primary |
| FRED CSV / `pandas-datareader` | rates / dollar proxy | official | daily-only but low risk | primary |
| `fredapi` | rates / revisions | official wrapper | key management | backup / enhancement |
| `akshare` | global index spot / DXY spot / futures / commodities | unofficial aggregation | public-api churn risk | primary / backup |
| `FinanceDataReader` | equities / VIX / commodities / rates candidate | multi-source facade | provenance mixed | backup / research-only |
| `efinance` | equities / futures partial | unofficial Eastmoney wrapper | non-commercial only + disconnect risk | backup only |
| Jin10 DataCenter ETF | ETF flows | unofficial public web route | `terms-review-required` | primary |
| TradingEconomics public pages | commodities snapshot | public page scrape | HTML drift / ToS risk | enhancement |
| `stock-sdk` | futures / quote proof / enhancement | unofficial provider aggregation | JS only + public-api risk | evidence / enhancement |
| `yahoo-finance2` | Yahoo family proof | unofficial Yahoo family | same as Yahoo risk | evidence |

---

## 7. D16 / D17 phase 1 收口表

| 维度 | 子块 / 内容 | primary | backup / enhancement | 当前状态 |
|---|---|---|---|---|
| D16 | 宏观快讯 | Jin10 flash | web/media enhancement | ready |
| D16 | 宏观发布列表 + detail | Jin10 `get/data` + `jiedu` | 无强替代 | ready |
| D16 | 宏观事件 / holiday | Jin10 `get/event` + `page/holiday` | web/media enhancement | ready |
| D16 | 长文解释 | Jin10 xnews | 多源媒体 | ready |
| D17 | 全球 equities | `yfinance` | `FinanceDataReader` + `akshare` | ready with fallback |
| D17 | equity futures | `akshare` | Yahoo family 候选 | ready-partial |
| D17 | vol (`VIX`) | `yfinance` | `FinanceDataReader` | partial |
| D17 | fx (`DXY`) | `akshare` spot | FRED proxy | partial / gap on exact history |
| D17 | rates (`2Y/10Y`) | FRED | `fredapi` | ready |
| D17 | commodities | `akshare` | TE snapshot + Yahoo candidates | ready-partial |
| D17 | ETF flows | Jin10 DataCenter ETF | GLD/SLV 官方页校验 | ready with governance review |
| D17 | relative-value | local derived layer | 无需额外主源 | ready |

---

## 8. 当前未完全收口的点

### 8.1 exact DXY history

现状：
- `akshare` 的 `美元指数` spot 证据已足够
- 但 exact history 还没像 rates 那样彻底稳住
- FRED 只能给 proxy，不是严格 `DXY`

结论：
- phase 1 必须显式标成 `partial / gap on exact history`

### 8.2 VIX backup 仍偏弱

现状：
- `yfinance` 可做主腿
- 但有 rate-limit 风险
- 第二条足够硬的 backup 证据链还不够强

结论：
- 先按 Yahoo 主腿冻结，但风险要写死

### 8.3 Jin10 ETF 的治理边界

现状：
- 技术上通了
- phase 1 值得用
- 但它仍是 public web API family，不是正式商业 market data contract

结论：
- 继续使用，但必须带：`terms-review-required`

### 8.4 非美股指期货与部分 commodity history 覆盖度

现状：
- 美股指期货三件套最强
- `Gold / Silver / Brent` 历史更稳
- `WTI / Nat Gas` history 仍偏 partial

结论：
- 这些可以实现，但当前不应夸成“全球全覆盖已稳定”

---

## 9. 治理标签与默认处理语义

### 9.1 provider metadata 建议

所有 D17 provider 建议携带以下 metadata：
- `provider_family`
- `role`
- `officialness`
- `snapshot_capability`
- `history_capability`
- `terms_risk`
- `rate_limit_risk`
- `fallback_priority`
- `activation_policy`

### 9.2 推荐风险标签

- `personal-use-only`
- `non-commercial-only`
- `unofficial-public-api risk`
- `terms-review-required`
- `rate-limit risk`
- `build-required`

### 9.3 默认处理语义

后续 spec / plan / 实现说明，不能只写“有风险”这种空话；必须显式写默认处理：

- `默认启用`：可进入 phase 1 正式主链
- `默认 partial`：能力可用但不能包装成稳定全量覆盖
- `默认降级`：只保留 snapshot / QA / enhancement，不作为主 history / 主行情链
- `治理后才能启用`：技术上能通，但正式生产启用前必须先过条款 / 授权 / 治理审查

### 9.4 当前 unresolved item 的默认处理

| item | 默认处理 | 说明 |
|---|---|---|
| exact `DXY` history | 默认 partial | `akshare` spot 可用，但 exact history 未完全收口 |
| `VIX` backup | 默认 partial | 主腿可启用，但 backup 证据链不够硬 |
| Jin10 ETF flows | 治理后才能启用 | 技术可接入，但仍属 public web API family |
| `WTI / Nat Gas` history | 默认 partial / 默认降级 | 如 history 证据不稳，则只保留 snapshot / QA / enhancement |

---

## 10. 推荐补充资产

### 10.1 D16
- 主 artifact：`D16_external_macro_geopolitical_context.md`
- 可选 sidecar：`D16_external_macro_events_index.json`

### 10.2 D17
- 主 artifact：`D17_global_regime_factor_board.json`
- 推荐补充：
  - `D17_global_regime_factor_board_brief.md`
  - `shared_canonical_identity_registry.json`
  - `D17_provider_priority_matrix.json`
  - `D17_provider_health.json`

### 10.3 推荐补充文件的职责

#### `shared_canonical_identity_registry.json`
- 默认路径：`artifacts/shared/shared_canonical_identity_registry.json`
- run 外共享真源
- 由 identity builder / adapter onboarding 层维护

#### `D17_provider_priority_matrix.json`
记录：
- 每个子块的 primary / backup / enhancement
- 风险标签
- 当前状态（ready / partial / gap）
- activation policy

#### `D17_provider_health.json`
记录：
- 当日 probe 状态
- rate-limit / disconnect / schema drift 告警

---

## 11. 阶段性结论

### 11.1 D16

> **D16 在 phase 1 已经足以按“Jin10 public-only 结构化主腿 + 多源背景补证”的路线正式推进。**

### 11.2 D17

> **D17 phase 1 不该寻找单一万能库，而应正式冻结成 `yfinance + FRED + akshare + Jin10 ETF + local derived layer` 的显式多源组合。**

### 11.3 立即可执行的工程方向

下一步最值钱的不是继续空谈 provider，而是把这些做出来：

1. `shared_canonical_identity_registry.json`
2. `D17_provider_priority_matrix.json`
3. `D17_global_regime_factor_board.json` 的实现骨架
4. exact `DXY history` / `VIX backup` / `Jin10 ETF governance` 三个 unresolved item 的 checklist

---

## 一句话收口

> **这份专项补充文档 v2 的任务，是把 D16 / D17 从“补丁式 provider 碎片”收束成一套能直接支持实现、治理与风险表达的专题设计，而不再让主 PRD 或 runtime contract 替它背锅。**
