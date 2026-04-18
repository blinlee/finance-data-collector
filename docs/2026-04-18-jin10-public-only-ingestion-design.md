# D16 + D17 外部上下文与全球因子板接入设计

- 文档状态：Draft v2（D16 基本定稿 + D17 source 收口版）
- 日期：2026-04-18
- 所属项目：`finance-data-collector` / `invest-analysis`
- 主文档：`docs/2026-04-16-multi-market-data-stack-prd.md`
- 文档定位：
  1. **PRD 负责整体维度体系与总冻结口径**
  2. **本文聚焦 D16 / D17 的 source 设计、provider 组合与 phase 1 落地路径**
  3. 本文已不再是 Jin10 专属附件，而是 **D16 + D17 的专题设计稿**
  4. Jin10 相关内容在本文中仍是重要组成，但不再独占全文定位

---

## 1. 本文要解决什么

本文只解决四件事：

1. **D16 到底收哪些内容、由哪些 source 承担主腿**
2. **D17 到底拆成哪些子块，每块该从哪些库 / 接口 / page / provider 来拿**
3. **phase 1 最现实的主骨架是什么，哪些是 backup，哪些只能做 enhancement**
4. **哪些点已经能冻结，哪些还必须明确标成 partial / gap / governance review**

本文不替代总 PRD，不重新定义 D1~D17 的整体矩阵；它是 **D16 + D17 的实现型设计稿**。

---

## 2. D16 / D17 的边界先钉死

## 2.1 D16 是什么

**D16 = 外部宏观 / 地缘 / 宏观发布 / 政策冲击的解释上下文层**。

它负责：
- 宏观快讯
- 宏观发布与 surprise 信息
- 海外政策与央行信号
- 地缘政治与全球风险事件
- 休市 / 节假日 / 事件排程
- 长文解释与冲击链路说明

它**不负责**：
- 目标标的自身新闻主流（那是 D9）
- 目标市场内部指数 / 宽度 / benchmark（那是 D14）
- 研报 / 评级 / 盈利预测（那是 D10）

## 2.2 D17 是什么

**D17 = 全球市场联动 / global regime / factor board**。

它负责：
- 全球 equities
- equity index futures
- vol（至少 `VIX`）
- fx（至少 `DXY` 或严格标注的 proxy）
- rates（至少美债 `2Y / 10Y`）
- commodities（至少 `WTI / Brent / Gold / Silver`）
- ETF flows（至少 `GLD / SLV`）
- relative-value factors（至少 `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI`）

它**不负责**：
- 目标市场内部基准观察（那是 D14）
- 任何单一 provider 的宣传页式能力堆砌

## 2.3 本文与 PRD / schema 的关系

- **PRD**：定义本项目的顶层设计框架，负责 D16 / D17 的制度位置、总边界、市场矩阵与主冻结原则
- **本文**：作为 **D16 / D17 的专项补充设计**，把 source 设计、provider 组合、phase 1 落地路径与 unresolved item 写到足够接近实现的粒度
- **schema 文档**：负责 execution artifact contract，明确字段、块结构、文件命名与本地落盘方式
- **provider-specific 细节**：只是本文内部的证据与子材料，不能反过来定义 PRD 或 schema

换句话说：

> **PRD 是总法，本文是 D16 / D17 的专项补充设计，schema 文档负责字段与本地存储 contract。**

---

## 3. D16 设计（这块基本已收口）

## 3.1 D16 phase 1 应收什么

D16 phase 1 明确收以下几类对象：

1. **宏观快讯**
2. **宏观发布列表 + release detail**
3. **宏观事件 / 官员讲话 / 会议 / 风险事件**
4. **holiday / 休市 / 外部时间上下文**
5. **深度解释文章 / 长文背景**

## 3.2 D16 的 phase 1 source 设计

### 主腿
**Jin10 public-only 宏观链**

它当前是 D16 最强的结构化主腿，原因很简单：
- public-only 已验证
- 路由完整
- 能同时覆盖 flash / calendar / event / holiday / explanation
- 能把“事件发生了什么”和“市场如何解释它”接到一起

### 补强腿
1. **多源 web search / 媒体抓取**
   - 用于补背景、补政策原文、补国际媒体上下文
2. **如有服务能力，可用官方搜索类 source 补中文材料**
   - 例如 `mx-search` 这类服务型能力做增强，但不是主腿

## 3.3 D16 route 总表（phase 1）

| route_id | 数据 | source family | 关键路径 | 角色 |
|---|---|---|---|---|
| A | 宏观快讯 | Jin10 public flash | `flash-api.jin10.com/get_flash_list?channel=-8200&vip=1` | primary |
| B | 宏观发布列表 | Jin10 calendar data | `z3c.../get/data?date=YYYY-MM-DD&category=cj` | primary |
| C | 宏观发布 detail | Jin10 `jiedu` | `z3c.../web/data/jiedu?id=<data_id>` | primary |
| D | 宏观事件 | Jin10 event | `z3c.../get/event?date=YYYY-MM-DD&category=cj` | primary |
| E | holiday / 休市 | Jin10 holiday | `z3c.../page/holiday?category=cj` | primary |
| F | 深度解释文章 | Jin10 xnews | `xnews.jin10.com/details/<id>` | primary |
| G | 外部背景与补证 | web search / media scraping | 多源网页与媒体站点 | enhancement |

## 3.4 D16 的实现口径

### 已冻结结论
- D16 是 **digest-first + 结构化主腿** 的混合层
- 不是纯 narrative，也不是假装自己有完整宏观数据库
- `event_time / region / category / affected_markets / impact_channels` 可结构化 sidecar
- 主 artifact 仍应偏可读、可被 LLM 直接消费

### 推荐 artifact
- 主文件：`D16_external_macro_geopolitical_context.md`
- 可选 sidecar：`D16_external_macro_events_index.json`

### D16 artifact contract（补充冻结）

1. **D16 主 artifact 正式冻结为 Markdown 主文。** 这不是偏好问题，而是因为 Jin10 D16 主腿天然混合了 `flash / calendar + jiedu / event / holiday / xnews` 五类对象；如果硬压成单一 JSON 主文件，会把“先看摘要，再按对象类型下钻”的阅读顺序打散。
2. **主 Markdown 固定按 source family 分 section。** phase 1 至少包含：
   - 本轮外部冲击总览
   - 宏观发布与 `jiedu`
   - 政策 / 地缘 / 风险事件
   - holiday / 时间上下文
   - 长文解释与背景补证
3. **可选 sidecar 只做索引与裁片，不替代主文。** 其中最小字段集继续采用：`event_time` / `region` / `category` / `impact_channels` / `affected_markets` / `md_anchor`。
4. **sidecar 的每条 `entries[]` 都必须能回链到主 Markdown 的 `md_anchor`。** 这样 packet builder 既能做紧凑裁片，也不会丢掉可读上下文。
5. **raw / dataset 保留按 source family 分仓。** 继续维持 `flash / calendar / xnews` 三族，calendar 内再细分 indicator / release detail / event / holiday。

### 推荐 dataset / raw
```txt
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

## 3.5 D16 的一句话冻结判断

> **D16 现在已经基本收口：Jin10 public-only 是结构化主腿，多源搜索 / 媒体抓取是补强腿，主 artifact 用 digest-first 的可读上下文承接。**

---

## 4. D17 设计（这是本次重点补进去的部分）

## 4.1 D17 目标分解

D17 phase 1 至少拆成这 8 个子块：

| 子块 | 需要的数据 |
|---|---|
| 1. 全球 equities | 美欧日韩主要股指 snapshot + 日线历史 |
| 2. equity index futures | 主要股指期货连续合约 / 近月合约 |
| 3. vol | `VIX` 或严格标注的等价代理 |
| 4. fx | `DXY`；必要时给出 proxy |
| 5. rates | 美债 `2Y / 10Y` |
| 6. commodities | `WTI / Brent / Gold / Silver`，可扩 `Copper / Nat Gas` |
| 7. ETF flows | `GLD / SLV` 持仓 / 变化 |
| 8. relative-value factors | `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI` 等 |

## 4.2 D17 的核心设计原则

1. **D17 天生就是多 provider 因子板，不该押单一库。**
2. **Python 库优先，但不为“单库统一”牺牲真实覆盖度。**
3. **能本地派生的 factor，不再额外找 ratio provider 当主源。**
4. **page scrape 只做 snapshot / QA / enhancement，不包装成交易级正式主源。**
5. **必须把 primary / backup / enhancement / research-only / gap 分开写。**

## 4.3 D17 phase 1 主骨架（当前推荐冻结）

### 推荐主骨架

> **`yfinance` + FRED + `akshare` + Jin10 DataCenter ETF + local derived layer**

### 分工解释

#### A. `yfinance`
负责：
- global equities 主 ticker 层
- `VIX` 主腿
- 一部分 futures / commodities 的 Yahoo family 候选 leg

定位：
- **D17 global ticker 主骨架**
- 但不能单点依赖，必须有 fallback / batching / caching 思维

#### B. FRED
负责：
- 美债 `2Y / 10Y`
- 可选 broad dollar proxy（仅作 proxy，不当 exact `DXY`）

定位：
- **rates 官方主腿**

#### C. `akshare`
负责：
- 全球指数 spot 补位
- `美元指数` spot
- 股指期货连续合约
- Gold / Silver / Brent 等国际期货历史

定位：
- **D17 最强 Python 补强腿**
- 在 futures / commodities / DXY spot 上甚至不是纯 backup，而是 primary / co-primary

#### D. Jin10 DataCenter ETF 公共接口族
负责：
- `GLD / SLV` ETF flows

定位：
- **ETF flows 主腿**
- 但要显式带 `terms-review-required`

#### E. local derived layer
负责：
- `gold_silver_ratio`
- `10Y-2Y`
- `Brent-WTI`
- 后续可扩更多 cross-asset spread / relative-value factor

定位：
- **relative-value 正式主腿**
- 不再引入额外 ratio provider 做主源

#### F. TradingEconomics public pages
负责：
- commodity snapshot
- backup / QA / enhancement

定位：
- **只能做 page-level backup / QA**
- 不可写成正式主行情源

## 4.4 D17 artifact / contract 对齐要求（补充冻结）

1. **D17 主 artifact 默认与共享 canonical identity / instrument registry 对齐。** 不再额外造一套 D17 专属 symbol 真源。
2. **artifact 条目只保留最小 identity 片段：** `canonical_id` / `symbol` / `display_name`。
3. **`equity_indices` 必须显式保留 `target_market`。**
   - 普通全球指数：`target_market = "global"`
   - bridge index：`target_market = "cn" | "hk" | "us"`
4. **D14 / D17 如存在重复 bridge indices，D17 仍然原位挂在 `equity_indices` 块内。** 不单独新开 top-level block。
5. **`equity_indices` 的 price-like 机械派生窗口冻结为：**
   - `latest_value`
   - `change_5d`
   - `change_20d`
   - `change_60d`
   - `vs_ma20_pct`
   - `vs_ma60_pct`
6. 这些规则属于 **artifact / contract 层补充要求**；具体字段形态以 schema 文档为准，但本文必须与其保持同一口径。

---

## 5. D17 分子块 source 设计

## 5.1 全球 equities

### primary
- `yfinance`

### backup
- `FinanceDataReader`
- `akshare.index_global_spot_em`
- `akshare.index_global_hist_sina`

### 当前判断
- `yfinance` 最适合做统一 **canonical identity / instrument registry** 下的主 ticker 层
- `FinanceDataReader` 值得保留为 backup / research-only
- `akshare` 很适合补 global index spot 与部分 history

### phase 1 最现实方案
- 先冻结：美国 + 欧洲 + 日本 + 韩国
- 先收：`S&P500 / Nasdaq / Dow / EuroStoxx50 or DAX / Nikkei225 / KOSPI`

## 5.2 equity index futures

### primary
- `akshare.futures_global_spot_em`
- `akshare.futures_global_hist_em`

### backup
- Yahoo futures ticker family（候选）
- `stock-sdk`（证据 / enhancement）

### 当前判断
- `ES / NQ / YM` 连续合约最值得 phase 1 先上
- 非美股指期货目前仍应标 `partial`

## 5.3 vol（VIX）

### primary
- `yfinance`

### backup
- `FinanceDataReader('VIX')`

### 当前判断
- `VIX` 先放 Yahoo family 主腿
- backup 还不够强，这是当前未完全收口点之一

## 5.4 fx（DXY）

### primary
- `akshare.index_global_spot_em()` 中的 `美元指数` spot

### backup
- FRED `DTWEXBGS`（只可标成 broad USD proxy）

### 当前判断
- exact `DXY` spot 现阶段 `akshare` 证据更硬
- exact `DXY history` 仍未完全收口
- 必须明确区分 `exact DXY` 与 `proxy`

## 5.5 rates（UST 2Y / 10Y）

### primary
- FRED 直读 CSV
- 或 `pandas_datareader.fred.FredReader`

### backup / enhancement
- `fredapi`

### 推荐 series
- `DGS2`
- `DGS10`
- 可派生：`10Y-2Y`

### 当前判断
- 这是 D17 里最稳的一块
- 也是最该走 official source 的一块

## 5.6 commodities

### primary
- `akshare.futures_global_*`

### backup / enhancement
- TradingEconomics public pages
- Yahoo commodities family（候选）

### phase 1 先收
- `Gold`
- `Silver`
- `Brent`
- `WTI`（若 history 不稳先 partial）
- 可选 `Nat Gas / Copper`

### 当前判断
- `akshare` 是 commodity history 最有现实价值的 Python 腿
- TE 页面适合 snapshot / QA，不适合主源

## 5.7 ETF flows（GLD / SLV）

### primary
- Jin10 DataCenter ETF 公共接口族

### backup / validation
- `SPDR GLD` 官方页
- `iShares SLV` 官方页

### 核心接口
- `https://datacenter-api.jin10.com/reports/dates?category=etf&attr_id=1`
- `https://datacenter-api.jin10.com/reports/list_v2?category=etf&attr_id=1&max_date=YYYY-MM-DD`
- `https://datacenter-api.jin10.com/reports/dates?category=etf&attr_id=2`
- `https://datacenter-api.jin10.com/reports/list_v2?category=etf&attr_id=2&max_date=YYYY-MM-DD`

### 请求头（当前已验证口径）
- `x-app-id: rU6QIu7JHe2gOUeR`
- `x-version: 1.0.0`

### 当前判断
- 技术上已经足够支撑 phase 1
- 但治理上必须写明：`public-web-api-family` + `terms-review-required`

## 5.8 relative-value factors

### primary
- local derived layer

### 先做的 factor
- `gold_silver_ratio`
- `10Y-2Y`
- `Brent-WTI`

### 当前判断
- 这类不应再去找外部 ratio provider 当主源
- 正确做法是：**上游 legs 稳定以后，本地统一派生**

---

## 6. 候选技术栈总表（D17 视角）

| source / stack | 类型 | 覆盖子块 | Python 友好度 | 是否要 key | official vs unofficial | access / risk | 推荐角色 |
|---|---|---|---|---|---|---|---|
| `yfinance` | Python lib | equities / vol / 部分 futures / 部分 commodities | 高 | 否 | unofficial Yahoo wrapper | `personal-use-only` + rate-limit risk | primary |
| FRED CSV / `pandas-datareader` | official data family / Python reader | rates / dollar proxy | 高 | 否 | official | low risk, daily only | primary |
| `fredapi` | Python lib | rates / revisions | 高 | 是 | official wrapper | free key + key mgmt | backup / enhancement |
| `akshare` | Python lib | global index spot / DXY spot / futures / commodities | 高 | 否 | unofficial aggregation | public-api churn risk | primary / backup |
| `FinanceDataReader` | Python lib | equities / VIX / commodities / rates candidate | 高 | 否 | multi-source facade | provenance mixed | backup / research-only |
| `efinance` | Python lib | equities / futures partial | 中高 | 否 | unofficial Eastmoney wrapper | non-commercial only + disconnect risk | backup only |
| Jin10 DataCenter ETF | public web API family | ETF flows | 中 | 否 | unofficial public web route | `terms-review-required` | primary |
| TradingEconomics commodity pages | public pages | commodities snapshot | 低 | 否 | public page scrape | HTML drift / ToS risk | enhancement |
| `stock-sdk` | OSS JS SDK | futures / quote proof / enhancement | 低（非 Python） | 否 | unofficial provider aggregation | JS only + public-api risk | evidence / enhancement |
| `yahoo-finance2` / related skills | JS package / skill | Yahoo family proof | 低（非 Python） | 否 | unofficial Yahoo family | same as Yahoo risk | evidence |

---

## 7. D16 + D17 phase 1 收口表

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

## 8. 当前仍未完全收口的点

## 8.1 exact DXY history
现状：
- `akshare` 的 `美元指数` spot 证据已足够
- 但 exact history 还没像 rates 那样彻底稳住
- FRED 只能给 proxy，不是严格 `DXY`

结论：
- phase 1 必须显式标成 `partial / gap on exact history`

## 8.2 VIX backup 仍偏弱
现状：
- `yfinance` 可做主腿
- 但有 rate-limit 风险
- 第二条足够硬的 backup 证据链还不够强

结论：
- 先按 Yahoo 主腿冻结，但风险要写死

## 8.3 Jin10 ETF 的治理边界
现状：
- 技术上通了
- phase 1 值得用
- 但它仍是 public web API family，不是正式商业 market data contract

结论：
- 继续使用，但必须带：`terms-review-required`

## 8.4 非美股指期货与部分 commodity history 覆盖度
现状：
- 美股指期货三件套最强
- `Gold / Silver / Brent` 历史更稳
- `WTI / Nat Gas` history 仍偏 partial

结论：
- 这些可以实现，但当前不应夸成“全球全覆盖已稳定”

---

## 9. 治理与标签建议

所有 D17 provider 都建议带这些 metadata：

- `provider_family`
- `role`（primary / backup / enhancement / research-only / gap）
- `officialness`
- `snapshot_capability`
- `history_capability`
- `terms_risk`
- `rate_limit_risk`
- `fallback_priority`
- `activation_policy`（`默认启用` / `默认 partial` / `默认降级` / `治理后才能启用`）

### 推荐风险标签

- `personal-use-only`
- `non-commercial-only`
- `unofficial-public-api risk`
- `terms-review-required`
- `rate-limit risk`
- `build-required`

### 具体提醒
- `yfinance`：主腿可用，但要明确 `personal-use-only` + rate-limit
- `efinance`：不进 D17 主骨架，只保留 backup
- `akshare`：必须承认它是 unofficial multi-source aggregation
- Jin10 ETF：必须承认它是 public web route，不是正式开放行情产品
- TradingEconomics：只能写 page-snapshot / backup / QA

### 默认处理语义（新增冻结）

后续 spec / plan / 实现说明，不得只写“有风险”这种空话；对 unresolved item 必须显式写默认处理：

- `默认启用`：可进入 phase 1 正式主链
- `默认 partial`：能力可用但不能包装成稳定全量覆盖
- `默认降级`：只保留 snapshot / QA / enhancement，不作为主 history / 主行情链
- `治理后才能启用`：技术上能通，但在正式生产链路启用前必须先过条款 / 授权 / 治理审查

### 当前 unresolved item 的默认处理

| item | 默认处理 | 说明 |
|---|---|---|
| exact `DXY` history | 默认 partial | `akshare` 的美元指数 spot 可用，但 exact history 仍未像 rates 一样彻底收口 |
| `VIX` backup | 默认 partial | `yfinance` 主腿可启用，但 backup 证据链当前不够硬 |
| Jin10 ETF flows | 治理后才能启用 | 技术可接入，但仍属 public web API family，正式生产启用前需过 `terms-review-required` |
| `WTI / Nat Gas` history | 默认 partial / 默认降级 | 若 history 证据不稳，则保留 snapshot / QA / enhancement，不包装成稳定历史主腿 |

---

## 10. 推荐 artifact 与数据落盘

## 10.1 D16
- 主 artifact：`D16_external_macro_geopolitical_context.md`
- 可选 sidecar：`D16_external_macro_events_index.json`

## 10.2 D17
- 主 artifact：`D17_global_regime_factor_board.json`
- 推荐补充：
  - `D17_global_regime_factor_board_brief.md`
  - `shared_canonical_identity_registry.json`
  - `D17_provider_priority_matrix.json`
  - `D17_provider_health.json`

### 建议内容

#### `shared_canonical_identity_registry.json`
- 默认路径：`artifacts/shared/shared_canonical_identity_registry.json`
- 资产性质：run 外共享真源，不属于单次 run 私有输出
- 更新责任：由 identity builder / adapter onboarding 层维护；artifact builder、packet builder、child master 只读

记录：
- canonical_id
- symbol
- display_name
- asset_type / market / exchange
- provider_symbols
- primary source
- fallback source
- snapshot/history capability

#### `D17_provider_priority_matrix.json`
记录：
- 每个子块的 primary / backup / enhancement
- 风险标签
- 当前状态（ready / partial / gap）

#### `D17_provider_health.json`
记录：
- 当日 probe 状态
- rate-limit / disconnect / schema drift 告警

---

## 11. 本文的最终建议

### 11.1 D16
> **D16 可以视为基本收口：Jin10 public-only 已经足以承接宏观快讯、发布、事件、holiday 与长文解释，多源搜索 / 媒体抓取只做补强。**

### 11.2 D17
> **D17 phase 1 不该寻找单一万能库，而应正式冻结成 `yfinance + FRED + akshare + Jin10 ETF + local derived layer` 的显式多源组合。**

### 11.3 立即可执行的工程方向
下一步最值钱的不是继续空谈 provider，而是直接把这几样做出来：

1. `shared_canonical_identity_registry.json`
2. `D17_provider_priority_matrix.json`
3. `D17_global_regime_factor_board.json` 的 schema
4. exact `DXY history` / `VIX backup` / `Jin10 ETF governance` 三个 unresolved item 的 checklist

---

## 12. 一句话收口

> **这份文件现在不再是 Jin10 专属说明，而是 D16 + D17 的专题设计稿：D16 以 Jin10 public-only 为结构化主腿，D17 以 `yfinance + FRED + akshare + Jin10 ETF + local derived layer` 组成 phase 1 全局因子板主骨架，并默认与共享 canonical identity / instrument registry 对齐。**
