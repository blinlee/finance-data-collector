# 多市场多维度数据获取与分析底层技术栈冻结 PRD

- 文档状态：Draft v2（库级 / 接口级重构版）
- 日期：2026-04-16
- 面向项目：`invest-analysis` 数据获取模块升级 / `finance-data-collector` 技术栈冻结
- 重构说明：
  - **主冻结对象**不再是 repo / skill / 包装项目，而是**底层技术栈对象**：Python 库、SDK、API 家族、必要时是具体公开接口组合。
  - **项目源不丢**：所有原始 repo / skill / service 仍保留为**证据链与参考实现层**，并附链接，方便后续回溯。
  - **Python 优先**：主路径优先冻结为可直接写 Python 脚本调用的库；高价值非 Python 路线保留为补充栈。
- 文档定位：**本项目的顶层设计框架**。负责定义市场范围、维度边界、技术栈冻结原则、主从关系与实现约束；不负责替代 D16 / D17 专项补充设计或 schema contract。
- 参考材料：
  - `research/quant/多市场多维度数据获取调研.md`
  - `research/quant/audit/part-1-repos.md`
  - `research/quant/audit/part-2-skills-services.md`
  - `research/quant/audit/part-3-judgement-audit.md`

---

## 1. 文档目的

本 PRD 的目标不是继续做候选调研，而是把**我们的真实需求**和**后续拟采用的底层数据获取技术栈**冻结下来，作为后续 `invest-analysis` 数据模块升级与 Python 数据采集脚本编写的正式输入。

这份文档要解决五件事：

1. 冻结市场范围。
2. 冻结大师分析维度体系，以及基础标识 / 路由层与派生 / 输出层边界。
3. 冻结“每个市场 × 每个维度”的**主选底层技术栈**与**备选底层技术栈**。
4. 冻结多市场多维度数据在本地的**落盘形式**与**索引 / 链接方式**。
5. 保留“哪些项目源已经使用了这些底层技术栈，以及对应链接”，方便后续参考、拆解和实现。

---

## 2. 本版重构原则（重要）

### 2.1 主语从“项目源”改为“底层技术栈对象”

本版开始，主冻结对象按以下优先级定义：

1. **Python 库**（优先）
2. **Python SDK / 原生绑定**
3. **明确的公开 API / 接口家族**
4. **高价值非 Python SDK / 包**（补充保留）
5. **服务依赖**（官方 skill / 账号型 service）
6. **workflow / 报告模板 / 上层分析工程**（只作参考，不作底层主冻结对象）

### 2.2 项目源的角色变化

原先的 repo / skill / 产品，不再作为主冻结对象，但继续保留三种价值：

1. **证据来源**：证明某个底层库/API 确实被真实使用。
2. **参考实现**：后续写 Python 脚本时，可直接借鉴其调用方式与字段处理逻辑。
3. **回溯入口**：出现边界争议时，可快速回到项目源查看具体实现与限制。

### 2.3 这版不是“推翻原框架”，而是“把原框架下沉一层”

保留原来的整体框架：
- 仍然是多市场
- 仍然是多维度
- 仍然保留 Primary / Backup / Gap / Service / Workflow 的思路
- 只是把“谁是主选”从项目名，改成库 / SDK / API / 接口家族

---

## 3. 冻结市场范围（已冻结）

本 PRD 的市场范围固定为以下五类，不再随意扩张：

1. **A 股**
2. **港股**
3. **美股**
4. **大宗商品现货**
5. **大宗商品期货**

### 3.1 当前明确排除范围

- 基金（单独体系，不在本轮主范围）
- 债券
- Crypto
- Forex
- 宏观数据库
- 订单执行 / 组合交易 / 回测系统

> 说明：某些库或项目源可能顺带覆盖这些资产，但本 PRD 不将其纳入主冻结范围。

### 3.2 外部上下文篮子（新增说明）

新增 `D16 / D17` 后，phase 1 不只是“允许顺带观察”目标市场之外的全球上下文，而是要**正式建设**两层：

- **D16**：外部宏观 / 地缘 / 宏观发布 / 政策冲击的解释上下文层
- **D17**：全球市场 / cross-asset / regime / factor board

这**不等于**扩大本 PRD 的核心目标市场范围；更准确地说，是把“外部冲击解释”和“全球因子板”正式变成核心分析底座的一部分。

允许纳入的外部上下文对象包括但不限于：
- 美欧日韩主要股指与股指期货
- `VIX`、`DXY`
- 美债 `2Y / 10Y`
- `WTI / Brent / Gold`
- `GLD / SLV` ETF 持仓
- `gold_silver_ratio` 等 cross-asset relative-value factor
- 重大地缘政治、海外宏观政策、关键经济数据与全球风险事件

> 这些对象服务于 **D16 外部冲击解释层** 与 **D17 全球 regime / factor 层**，属于**外部解释层 / 全球因子层**，不是新增“核心目标市场”。

---

## 4. 结构分层（冻结版）

本版不再把所有对象都硬塞进“分析维度”。参考 `invest-analysis` 当前 run-based snapshot 的组织现状，基础标识信息、路由信息、分析输入与输出结果必须分层，否则后续 schema、route、master packet 会混掉。

### 4.1 基础标识与路由信息层

这一层服务于**定位、归一化、路由、join 与 fallback**，不是给大师直接做分析判断的内容。

| 层内对象 | 说明 |
|---|---|
| 标的身份与代码归一 | `canonical_id`、统一 `symbol`、`display_name`、provider symbol mapping、security code、alias |
| 市场 / 交易所 / 资产类型 / 币种 | market、exchange、asset_type、currency、交易日历语义 |
| 关联映射 | benchmark / index binding、可转债映射、板块锚点等 |
| 数据路由元数据 | source priority、coverage flags、fallback strategy、provider preference |

> phase 1 应引入一套**共享 canonical identity / instrument registry** 作为跨维度 join、route 与 provider 替换的单一真源；后续所有维度与 packet builder 默认按 `canonical_id` 连接，不再把 provider 原始 symbol 当全系统主键。

### 4.2 大师分析维度体系（冻结版）

本版矩阵只保留真正给大师消费的分析维度，并统一按 `D1` 开始顺序编号。

| 维度编号 | 维度名称 | 说明 |
|---|---|---|
| D1 | 实时行情 / 快照 | 实时价格、涨跌幅、成交量、基础盘口快照 |
| D2 | 历史 K 线 / 分时 | 日线、周线、月线、分钟线、分时序列 |
| D3 | 基本面 / 发行人信息 | 公司画像、财报、基本资料；商品市场多为不适用 |
| D4 | 估值 / 财务比率 | PE/PB/ROE/成长/现金流等；默认优先直取上游接口口径 |
| D5 | 行业 / 板块 / 概念 | 行业归属、概念、主题板块；部分市场弱适用 |
| D6 | 资金流 | 主力资金、板块资金、大单流向等 |
| D7 | 交易席位 / 北向 / 融资融券 / 龙虎榜 / 增减持 / 质押 | 强中国市场特征维度，部分子项仅 A 股阶段一冻结 |
| D8 | 市场情绪 / 热度 | 涨跌停、连板、热度、情绪指标 |
| D9 | 新闻 / 公告 / 事件 | 新闻、公告、事件流 |
| D10 | 研报 / 机构评级 / 盈利预测 | 研究报告、机构评级、盈利预测 |
| D11 | 社交 / 新闻情绪 | Reddit / X / News 等情绪信号 |
| D12 | 事件与制度元数据 | 股票侧偏分红/拆股/财报日历；期货侧偏合约规格/换月/交割 |
| D13 | 商品专项 | 库存、基差、仓单、交割等商品专属维度 |
| D14 | 目标市场内部指数 / 基准 / 市场宽度 | 目标市场自身的宽基指数、风格/行业基准、市场宽度、内部 benchmark / regime 观察 |
| D15 | 可转债联动 / 转债情绪代理 | 条件性维度；仅对存在可转债映射的股票适用，关注转股溢价率、成交额、转股价值等 |
| D16 | 外部宏观 / 地缘 / 宏观发布 / 政策冲击 | 目标市场之外、但会显著影响风险偏好与定价的外部事件与解释上下文，如地缘政治、海外宏观政策、关键经济数据、全球风险事件及其冲击链路 |
| D17 | 全球市场联动 / 全球 regime / factor board | 全球股指 / 股指期货、VIX、DXY、美债、油金、ETF 持仓、relative-value factor 等 cross-asset 因子面板，用于观察外部 risk-on / risk-off、联动压力与 regime 切换 |

> 技术指标、量化衍生特征、结构化研究报告等对象不进入本轮基础数据维度矩阵。
---

## 5. 技术栈冻结原则

### 5.1 选型原则

1. **底层优先**：优先冻结可直接落 Python 脚本的库 / SDK / API 家族，而不是上层包装项目。
2. **Python 优先**：如果同一能力同时存在 Python 与非 Python 路线，优先把 Python 路线写成主选。
3. **非 Python 保留**：高价值非 Python 路线不剔除，保留为补充栈 / 特殊场景栈。
4. **公开证据优先**：优先采用已被 repo、脚本、README、raw 文件证明存在的能力。
5. **项目源保留为证据链**：每个技术栈条目尽量附上实际使用它的项目源与链接。
6. **Gap 明写**：当前无法可靠覆盖的维度，不做伪支持，直接写 `无`。
7. **结构分治**：基础标识 / 路由信息与大师分析维度必须分开；技术指标与报告输出不进入本轮基础数据维度矩阵。
8. **默认接口直取**：包括估值 / 财务比率在内，大部分维度默认优先直取上游接口口径；本地计算仅在无直接接口且业务明确接受时使用，并需显式标记 `derived_locally`。
9. **官方服务提权但不垄断**：东方财富官方 MX Skills 在 A 股中文金融场景下权重上升，但不能盲目替代更简洁、更稳定的库级主路径。
10. **条件性维度单列**：可转债联动这类仅对部分股票适用的能力，应显式单列，不得硬塞进普适维度。
11. **内外部 regime 分离**：D14 只负责**目标市场内部** benchmark / breadth / regime；全球外部联动信号必须单列到 D17，不得回塞进 D14。
12. **外部冲击单列**：地缘政治、海外宏观政策、关键经济数据与全球风险事件属于 D16，不得并回 D9“目标事件流”。
13. **dataset-first 落盘**：本地持久化以 dataset 为主语，而不是继续堆大一统快照 JSON；总索引负责定位，聚合视图负责摘要，二者都不取代真实 dataset 文件。
14. **D17 必须做成完整全球因子板**：既然 D17 被单列，就必须在 PRD 层按全球 equities / vol / fx / rates / commodities / ETF flows / relative-value factors 的完整语义设计；单个 provider 只作为其中一条 source family，不得让某一份 provider 文档反客为主替代 PRD 本身。

### 5.2 引入等级定义

| 等级 | 含义 |
|---|---|
| P0 | Python 主选库 / 主选 SDK / 主选 API 家族 |
| P1 | Python 备选库 / 备选 API 家族 |
| X | 非 Python 的高价值补充技术栈 |
| S | 账号型 service / 官方服务依赖 |
| R | workflow / reference / 参考实现层，不当底层主栈 |
| G | 当前显式缺口 |

---

## 6. 冻结技术栈总表（库 / SDK / API 级）

> 这张表冻结的是“允许进入主讨论池的底层技术栈对象”。项目源本身不是主语，但会在最后一列作为证据链保留。
>
> 注意：本表里的“主要适用维度”只统计**大师分析维度层**；基础标识 / 路由信息层另行处理。
>
> **新增说明**：`Access / License Audit` 这一列不是只看 pip / npm 是否免费，而是看“这条技术栈能否长期作为数据接入底座运营”。也就是说，朕关注的是：是否需要账号、是否有配额、是否受公开网页 / 非官方接口约束、是否存在个人使用 / 非商用限制。

| 技术栈对象 | 语言 / 形态 | 官方 / 主要入口 | 底层来源 / API 家族 | 主要适用市场 | 主要适用维度 | 引入等级 | Access / License Audit | 项目源证据（附链接） |
|---|---|---|---|---|---|---|---|---|
| `akshare` | Python 库 | https://pypi.org/project/akshare/ | 多源财经接口封装（公开数据源聚合） | **A 股为主**；港股 / 期货 / 商品按维度单独冻结 | A 股 D1-D8、D12、D14、D15 强；D17 的 global index / DXY spot / futures / commodities 补强 | P0 | `free` + `unofficial-public-api risk` | [China Stock Analysis](https://skills.sh/sugarforever/01coder-agent-skills/china-stock-analysis)、[skill repo](https://github.com/sugarforever/01coder-agent-skills/tree/main/skills/china-stock-analysis)、[AkShare Stock](https://skills.sh/molezzz/openclaw-stock-skill/akshare-stock)、[skill repo](https://github.com/molezzz/openclaw-stock-skill/tree/main) |
| `adata` | Python 库 | https://github.com/1nchaos/adata | 东财 / 新浪 / 腾讯 / 同花顺等多源 | A 股 | D1、D2、D5、D6、D7、D8 | P0 | `free` + `unofficial-public-api risk` | [adata repo](https://github.com/1nchaos/adata) |
| `efinance` | Python 库 | https://github.com/Micro-sheep/efinance | `push2.eastmoney.com` / `push2his.eastmoney.com` / `datacenter-web.eastmoney.com` / `fundmobapi.eastmoney.com` | A 股 / 港股 / 美股 / 国内期货 | D1、D2、D14、D15、D17 部分 | P1 | `free` + `unofficial-public-api risk` + `non-commercial-only` | [efinance repo](https://github.com/Micro-sheep/efinance) |
| `yfinance` | Python 库 | https://pypi.org/project/yfinance/ | Yahoo Finance 公共接口 | 美股 / 全球 ticker 为主；港股 ticker 为候选 | 美股 D1-D5、D9、D10、D12、D14 强；港股 D3、D4、D10、D12、D14 仅候选；D17 全球联动 / 风险偏好强 | P0 | `free` + `unofficial-public-api risk` + `personal-use-only` | [Yahoo Finance Skill](https://skills.sh/gracefullight/stock-checker/yahoo-finance) |
| **FRED CSV / `pandas-datareader.fred`** | 官方数据家族 / Python reader | https://fred.stlouisfed.org / https://pandas-datareader.readthedocs.io | FRED 官方时间序列 | 全市场（作为全球因子） | D17（rates 主腿 / dollar proxy 备胎） | P0 | `free` | FRED / `pandas-datareader`；见 `docs/2026-04-18-jin10-public-only-ingestion-design.md` 的 D17 设计 |
| `fredapi` | Python 库 | https://github.com/mortada/fredapi | FRED Web Service wrapper | 全市场（作为全球因子） | D17（rates backup / revisions） | P1 | `free` + `service-account required` | `fredapi` README；见 `docs/2026-04-18-jin10-public-only-ingestion-design.md` 的 D17 设计 |
| `FinanceDataReader` | Python 库 | https://github.com/FinanceData/FinanceDataReader | 多源市场数据读取封装 | 全市场（作为全球因子补位） | D17（equities / VIX / commodities / rates 候选补位） | P1 | `free` + `unofficial-public-api risk` + `research-only` | FinanceDataReader README；见 `docs/2026-04-18-jin10-public-only-ingestion-design.md` 的 D17 设计 |
| `thsdk` | Python SDK + 本地动态库封装 | https://pypi.org/project/thsdk/ | THS 二进制库 / C 动态库 | A 股 / 港股 / 美股 / 期货 / 外汇 | D1、D2、D9 强；D12 仅部分制度元数据候选 | S | `terminal-licensed` + `service-account required` | [THS Advanced Analysis](https://llmbase.ai/openclaw/ths-advanced-analysis/) |
| `stock-sdk` | JS / TS SDK | https://github.com/chengzuopeng/stock-sdk | Eastmoney / Sina / Tencent 等 provider 封装 | A 股 / 港股 / 美股 / 期货 / 期权 | D1、D2、D12、D13、D14（商品 / 指数补位）、D17（全球联动补位） | X | `free` + `unofficial-public-api risk` | [stock-sdk repo](https://github.com/chengzuopeng/stock-sdk) |
| `yahoo-finance2` | JS / TS package（实际实现依赖） | 证据入口：[`package.json`](https://raw.githubusercontent.com/gracefullight/stock-checker/main/package.json) | Yahoo Finance | 美股 / 全球 ticker | D1-D5、D9、D10、D12、D14、D17 | X | `free` + `unofficial-public-api risk` + `server-side-required` | [stock-checker repo](https://github.com/gracefullight/stock-checker)、[services](https://github.com/gracefullight/stock-checker/tree/main/src/services) |
| **东财 / 亿牛 / 新浪 / 天天基金公开接口组合** | Web / API 家族 | 证据入口：[investool repo](https://github.com/axiaoxin-com/investool) | 多站点公开页面 / 接口拼装 | A 股 | D4、D10 | P1 | `free` + `unofficial-public-api risk` + `research-only` | [investool repo](https://github.com/axiaoxin-com/investool) |
| **东方财富官方 MX Skills（以 `mx-data` / `mx-search` / `mx-xuangu` 为核心）** | 官方服务依赖 | https://llmbase.ai/openclaw/eastmoney-tools/ | 官方 service 能力（data / search / xuangu） | A 股优先；港股 / 美股补位 | A 股 D9、D10 强；D3、D4、D5、D14、D15 可补位；D16 中文外部事件可补位 | S | `service-account required` + `quota-limited` | [东财官方 skills 说明](https://llmbase.ai/openclaw/eastmoney-tools/) |
| **自建爬虫聚合（站点适配 / digest pipeline，待实现）** | Python / 浏览器抓取链 | 本项目 phase 1 内部实现路线 | 站点 HTML 抓取、帖子 / 评论 / 新闻评论文本聚合、与 D9 事件链接 | A 股 / 港股 / 商品期货 / 商品现货 | D11 优先，必要时补 D9 | R | `build-required` + `unofficial-public-api risk` | 本项目 D11 路线说明：用于 digest-first 舆情层，不把情绪分数视为统一 provider 直出字段 |
| **自建外部宏观 / 地缘事件聚合（待实现）** | Python / 浏览器抓取链 | 本项目 phase 1 内部实现路线 | 多源 Web 搜索、财经媒体 / 官媒 / 国际媒体 / RSS 聚合、外部事件摘要与冲击链分析 | A 股 / 港股 / 美股 / 商品期货 / 商品现货 | D16 优先 | R | `build-required` + `unofficial-public-api risk` | 本项目 D16 路线说明：用于 digest-first 外部冲击层，重点沉淀事件、影响链路与受影响资产 / 市场，不把它伪装成结构化宏观数据库 |
| **Jin10 Public-Only 宏观 / 事件接口族** | Web / API 家族 | 见专题补充：`docs/2026-04-18-jin10-public-only-ingestion-design.md` | `flash-api` + `z3c get/data/get/event/page/holiday` + `web/data/jiedu` + `xnews` | A 股 / 港股 / 美股 / 商品期货 / 商品现货（作为外部上下文） | D16 强 | P1 | `free` + `unofficial-public-api risk` | 本项目 D16 + D17 专题补充设计（含 Jin10 路线） |
| **Jin10 DataCenter ETF 公共接口族** | Web / API 家族 | 见专题补充：`docs/2026-04-18-jin10-public-only-ingestion-design.md` | `datacenter-api.jin10.com/reports/dates` + `list_v2` | 全市场（作为全球因子） | D17（ETF flow） | P1 | `free` + `unofficial-public-api risk` + `terms-review-required` | 本项目 D16 + D17 专题补充设计（含 Jin10 路线） |
| **TradingEconomics 公共 commodity 页面抓取链** | Web / HTML 抓取 | `https://tradingeconomics.com/commodity/*` | 公共页面表格 + HTML 解析 | 全市场（作为全球因子） | D17（commodities / relative-value leg） | P1 | `free` + `unofficial-public-api risk` | 研究报告：`2026-04-18-scrapling-market-data-research.md` |
| **自建全球 regime / factor 聚合层（待实现）** | Python / multi-provider aggregator | 本项目 phase 1 / 2 内部实现路线 | `yfinance` + `FRED` + `akshare` + `Jin10 DataCenter ETF` + local derived layer + `FinanceDataReader` / `efinance` / `stock-sdk` 候选补位 | A 股 / 港股 / 美股 / 商品期货 / 商品现货 | D17 核心 | R | `build-required` + `unofficial-public-api risk` | 本项目 D17 路线说明：全球 equities / vol / fx / rates / commodities / ETF flows / relative-value factors 的统一因子板 |
| **Finnhub API + Adanos** | 外部 API / 服务组合 | 证据入口：[OpenStock repo](https://github.com/Open-Dev-Society/OpenStock) | Finnhub + Adanos + 新闻/社交源 | 美股优先 | D8、D11 | X | `freemium` + `service-account required` + `quota-limited` | [OpenStock repo](https://github.com/Open-Dev-Society/OpenStock) |

### 6.1 重要解释

1. **`akshare` + `adata` 应明确成为 A 股主骨架**。
   - 原因不是“因为某个 skill 好用”，而是公开证据已经证明：多个项目源的真实脚本都建立在这两条 Python 路线上。
   - 当前公开证据里，`akshare` 在 **A 股最强**；`adata` 在 A 股交易、板块、资金与热度维度补位价值很高。

2. **东方财富官方 MX Skills 的权重要上升，但定位是“官方增强层”**。
   - `mx-search` 在新闻 / 公告 / 研报类场景价值很高；
   - `mx-data` 与 `mx-xuangu` 对 A 股中文金融语义场景也很有价值；
   - 但它们仍依赖 API key、配额、网络与服务形态，不能盲目替代更简洁稳定的库级主路径。

3. **“包免费”不等于“数据授权免费”，更不等于“稳定可商用”**。
   - `akshare`、`adata`、`efinance`、`yfinance`、`stock-sdk`、`yahoo-finance2` 这类路线，大多是**免费封装层**；
   - 但底层往往来自公开网页 / 非官方接口 / 个人使用条款 / 研究用途声明；
   - 所以 PRD 里必须把这层运营风险明写出来，不能只写 P0 / P1。

4. **`investool` 不再直接作为主冻结对象**。
   - 这版里它不作为“底层技术栈对象”入主表；
   - 但它证明了 **东财 / 亿牛 / 新浪 / 天天基金** 这类公开接口组合仍有现实价值。

5. **`pywencai` 暂不进入主冻结矩阵**。
   - 原因不是能力没价值，而是它更接近问句式筛选 / 条件解析 / 服务层，而不是本版要冻结的主数据底座；
   - 但它仍在项目源附录中保留，作为历史候选与证据源。

6. **`stock-sdk` 与 `yahoo-finance2` 保留**。
   - 它们不是 Python 主路径；
   - 但在某些维度上仍是公开证据较强的补充路线，不能因为“不是 Python”就删掉。

7. **D11 的自建爬虫聚合路线，不应被误解为“现成外部服务”**。
   - 它的价值是给 phase 1 的 digest-first 舆情层留正式实现位；
   - 但它需要站点适配、抓取治理、内容清洗与风控处理，因此标记为 `build-required`。

8. **D16 与 D9 必须分开理解**。
   - D9 负责目标标的 / 目标市场直接相关的新闻、公告、事件流；
   - D16 负责目标市场之外、但会显著影响定价与风险偏好的外部宏观 / 地缘 / 政策冲击。

9. **D17 与 D14 必须分开理解**。
   - D14 只负责目标市场内部 benchmark / breadth / regime；
   - D17 负责全球 equities、vol、fx、rates、commodities、ETF flows 与 relative-value factors 的统一因子板，不得再回塞进 D14。

10. **D16 / D17 专题补充文档不能盖过 PRD，但也不应被误降级成单纯 provider 附件。**
   - `docs/2026-04-18-jin10-public-only-ingestion-design.md` 这类文档，当前定位应理解为 **D16 / D17 的专项补充设计**：负责补 source 设计、provider 组合、phase 1 落地路径与 unresolved item；
   - 其中若包含 Jin10 / ETF / page route 等 provider-specific 段落，它们只是专题补充文档内部的取数说明与证据材料；
   - PRD 本身仍负责定义 D16 / D17 的语义边界、完整覆盖范围、builder 目标与 provider 组合关系。

### 6.2 `Access / License Audit` 标签注释

| 标签 | 含义 |
|---|---|
| `free` | 包 / SDK 本身可免费安装使用；但**不自动代表**底层数据授权免费或可稳定商用。 |
| `freemium` | 有免费档，但生产可用能力明显依赖付费升级。 |
| `service-account required` | 必须依赖 API key、服务账号、或远程服务身份。 |
| `terminal-licensed` | 依赖本地终端授权、动态库、设备 / MAC 绑定或正式终端账户。 |
| `unofficial-public-api risk` | 底层主要来自公开网页、非官方接口、站点拼装或未承诺稳定性的抓取链。 |
| `personal-use-only` | 文档或条款明确偏向个人使用，不应默认按团队 / 商业数据底座理解。 |
| `non-commercial-only` | 项目文档明确写了非商用边界。 |
| `research-only` | 明确偏学习 / 研究用途，不宜直接当生产数据底座。 |
| `quota-limited` | 存在明确的调用次数、速率、配额上限或 key 限流语义。 |
| `server-side-required` | 浏览器端通常不可稳定直连，需要服务端运行环境。 |
| `build-required` | 不是开箱即用外部服务，而是需要我们自己建设与维护的实现路线。 |
| `terms-review-required` | 技术上可抓 / 可接入，但在默认生产启用前需要单独审查站点条款、授权边界与对外声明方式。 |

### 6.3 读这列时的纪律

1. **标签可叠加**。例如 `free` + `unofficial-public-api risk` 表示“包免费，但运营风险仍高”。
2. **如果出现 `unofficial-public-api risk`**，默认就不应把它理解成“官方稳定商业数据源”。
3. **如果出现 `service-account required` / `quota-limited`**，实现规划里必须把 key 管理、配额治理、降级策略写进去。
4. **如果出现 `terminal-licensed`**，就不能把它和普通 pip 安装库放在同一接入成本上理解。
5. **如果出现 `build-required`**，说明这条路线是内部实现位，不是外部现成 provider。
---

## 7. 项目源映射表（保留原始框架与证据链）

> 本节专门回答“项目源不要丢”的要求：原先调研过的项目、skill、服务全部保留为映射表。

| 项目源 | 链接 | 主要映射到底层技术栈 | 在本 PRD 中的角色 |
|---|---|---|---|
| `1nchaos/adata` | https://github.com/1nchaos/adata | `adata` | A 股主 Python 库证据源 |
| `Micro-sheep/efinance` | https://github.com/Micro-sheep/efinance | `efinance` + 东财公开接口家族 | Python fallback 证据源 |
| `axiaoxin-com/investool` | https://github.com/axiaoxin-com/investool | 东财 / 亿牛 / 新浪 / 天天基金公开接口组合 | A 股直取估值 / 评级 / 预测口径的参考实现与证据源 |
| `chengzuopeng/stock-sdk` | https://github.com/chengzuopeng/stock-sdk | `stock-sdk` | 高价值非 Python 跨市场补充栈证据源 |
| `zsrl/pywencai` | https://github.com/zsrl/pywencai | 问财网页接口、`hexin-v`、cookie 链路 | 历史候选与问句式筛选证据源；本版不进主矩阵 |
| `sugarforever/china-stock-analysis` | https://skills.sh/sugarforever/01coder-agent-skills/china-stock-analysis | `akshare` + 本地 Python 分析脚本 | `akshare` 的强证据源与 A 股 synthesis 参考实现 |
| `molezzz/openclaw-stock-skill` | https://skills.sh/molezzz/openclaw-stock-skill/akshare-stock | `akshare` | `akshare` 的终端 / adapter 型证据源 |
| `gracefullight/stock-checker` / Yahoo Finance Skill | https://skills.sh/gracefullight/stock-checker/yahoo-finance | `yfinance`（skill 文案）/ `yahoo-finance2`（repo 实现） | 美股 Yahoo 路线的双证据源 |
| `tradermonty/us-stock-analysis` | https://skills.sh/tradermonty/claude-trading-skills/us-stock-analysis | Yahoo 路线 + synthesis workflow | 美股 synthesis / report workflow 参考实现 |
| THS Advanced Analysis Skill | https://llmbase.ai/openclaw/ths-advanced-analysis/ | `thsdk` + THS 底层能力 | 盘中终端 / 账号型服务证据源 |
| 东方财富官方 MX Skills（`mx-data` / `mx-search` / `mx-xuangu`） | https://llmbase.ai/openclaw/eastmoney-tools/ | 东方财富官方服务能力 | A 股优先的官方增强层证据源 |
| `Open-Dev-Society/OpenStock` | https://github.com/Open-Dev-Society/OpenStock | Finnhub API + Adanos + TradingView | 美股情绪层与产品集成证据源 |
| `kouchao/TiantianFundApi` | https://github.com/kouchao/TiantianFundApi | 基金接口链路 | 超范围项目源；本轮不进主冻结范围 |

---

## 8. 冻结矩阵：A 股

> 以下矩阵只列**大师消费维度**，编号已按最终版从 `D1` 顺序收口。

| 维度 | 适用性 | 主选底层技术栈 | 备选底层技术栈 | 说明 |
|---|---|---|---|---|
| D1 实时行情 / 快照 | 适用 | `akshare` | `adata` | `akshare` 已有 `stock_zh_a_spot_em` 等证据；`adata` 适合做国内交易数据 backup |
| D2 历史 K 线 / 分时 | 适用 | `akshare` | `adata` | `stock_zh_a_hist` 已被真实项目源调用；`adata` 作为稳定备选 |
| D3 基本面 / 发行人信息 | 适用 | `akshare` | `mx-data` + `adata` | `akshare` 在财报三表、财务摘要、分析指标上的公开证据更强；`mx-data` 与 `adata` 保留官方 / 多源补位 |
| D4 估值 / 财务比率 | 适用 | `akshare` | `mx-data` + 东财 / 亿牛 / 新浪 / 天天基金公开接口组合 | 默认优先直取上游接口口径，不再把本地计算写成主路径 |
| D5 行业 / 板块 / 概念 | 适用 | `adata` | `akshare` + `mx-xuangu` | 当前公开证据里，`adata` 对 A 股板块 / 概念 / 行业的支持更硬；`mx-xuangu` 适合做板块 / 成分补位 |
| D6 资金流 | 适用 | `adata` | `akshare` + `mx-data` | `adata` 是当前更稳的主路径；`akshare` 与 `mx-data` 保留结构化补位 |
| D7 交易席位 / 北向 / 融资融券 / 龙虎榜 / 增减持 / 质押 | 适用 | `akshare` + `adata` | `mx-data` + `thsdk` | A 股强中国市场维度。当前 `akshare` 已能覆盖融资融券、龙虎榜、股东变动 / 质押等多个子项，`adata` 保留国内交易 / 资金类补位 |
| D8 市场情绪 / 热度 | 适用 | `adata` | `akshare` + `mx-data` | A 股热点 / 热度 / 市场情绪当前仍以 `adata` 证据更强，官方数据能力作为补位 |
| D9 新闻 / 公告 / 事件 | 适用 | `mx-search` | `mx-data` + `thsdk` | A 股中文金融语义场景下，官方 search 能力优先级应上升；`mx-data` 与 `thsdk` 保留补位 |
| D10 研报 / 机构评级 / 盈利预测 | 适用 | `mx-search` + 东财 / 亿牛 / 新浪 / 天天基金公开接口组合 | `mx-data` | 研报 / 评级 / 预测优先走官方搜索与公开接口组合，不再依赖本地推导 |
| D11 社交 / 新闻情绪 | 适用（digest-first） | `自建爬虫聚合（待实现）` | `mx-search` + `D9` 事件链接 | phase 1 可通过爬虫抓取雪球 / 股吧 / 新闻评论等代表性材料，沉淀话题、来源覆盖与多空叙事；不强冻数值情绪分数 |
| D12 事件与制度元数据 | 适用但阶段一部分冻结 | `akshare` | `mx-search` + `thsdk` | 当前只冻结已找到直接证据的公司行为 / 披露相关子能力，不把整条维度视为已闭环 |
| D13 商品专项 | 不适用 | `无` | `无` | A 股不适用 |
| D14 目标市场内部指数 / 基准 / 市场宽度 | 适用 | `akshare` | `mx-data` + `efinance` | 只负责 **A 股内部** 宽基指数、风格指数、指数成份与市场宽度；不再承载全球外部联动信号 |
| D15 可转债联动 / 转债情绪代理 | 适用（条件性维度） | `akshare` | `mx-data` + `efinance` | 仅对存在可转债映射的股票适用；A 股阶段一正式冻结，核心看正股映射、转债价格、成交量 / 额、转股价值、转股溢价率 |
| D16 外部宏观 / 地缘 / 政策冲击 | 适用 | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）` | `mx-search` + `web 搜索 / 媒体抓取` | 以 Jin10 public-only 宏观链为结构化主腿，辅以多源搜索补齐事件背景；服务 A 股外部冲击解释，不并入 D9 |
| D17 全球市场联动 / 全球 regime / factor board | 适用 | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `efinance` + `stock-sdk` | 必须实现全球因子板：全球股指 / 股指期货、VIX、DXY、美债、油金、ETF 持仓、relative-value factors；其中 rates 以 FRED 为官方主腿，futures / commodities / DXY spot 由 `akshare` 重点补强，Jin10 只是其中一个 provider 家族 |

---

## 9. 冻结矩阵：港股

| 维度 | 适用性 | 主选底层技术栈 | 备选底层技术栈 | 说明 |
|---|---|---|---|---|
| D1 实时行情 / 快照 | 适用 | `efinance` | `mx-data`（候选） + `thsdk` | 港股阶段一仍优先 Python 路线；官方数据能力作为候选补位 |
| D2 历史 K 线 / 分时 | 适用 | `efinance` | `stock-sdk` | 港股时间序列优先 Python 路线，非 Python 继续保留 |
| D3 基本面 / 发行人信息 | 适用 | `yfinance`（候选） | `mx-data`（候选） | 港股 ticker 可走 Yahoo 路线；官方数据能力有补位价值，但当前仍按候选理解 |
| D4 估值 / 财务比率 | 适用 | `yfinance`（候选） | `mx-data`（候选） | 当前保留 Yahoo 候选路径；若官方数据能力后续验通，可提升为正式补位 |
| D5 行业 / 板块 / 概念 | 适用（部分支持） | `akshare` | `mx-xuangu`（候选） | 现已确认可取到所属行业、行业对比，以及“知名港股”这类板块化样本；但概念 / 主题体系仍明显弱于 A 股 |
| D6 资金流 | 适用（港股通口径） | `akshare` | `无` | 现已确认有南向资金汇总、分时、南向持股统计；但更偏港股通 / 南向资金口径，不等于全市场逐股资金流 |
| D7 交易席位 / 北向 / 融资融券 / 龙虎榜 / 增减持 / 质押 | 适用（港股通制度维度） | `akshare` | `无` | 当前能确认的主要是港股通成份、南向持股与部分机构统计；不等于 A 股式龙虎榜 / 融资融券 / 质押全套，因此仅按港股通制度维度理解 |
| D8 市场情绪 / 热度 | 适用（部分支持） | `akshare` | `mx-data`（候选） | 现已确认有港股人气榜、历史趋势、实时变动，可作为港股热度 / 情绪基础层 |
| D9 新闻 / 公告 / 事件 | 适用 | `mx-search` | `thsdk` | 港股事件流先走官方搜索服务层；`thsdk` 更偏 news / 终端资讯补位 |
| D10 研报 / 机构评级 / 盈利预测 | 适用 | `mx-search`（候选） | `yfinance`（候选） | 两边当前都按候选理解：前者偏官方服务层，后者偏 Yahoo 路线补位 |
| D11 社交 / 新闻情绪 | 适用（digest-first） | `自建爬虫聚合（待实现）` | `mx-search` + `D9` 事件链接 | phase 1 可通过爬虫抓取新闻评论区、讨论区与代表性文本材料，沉淀话题、来源覆盖与多空叙事；不强冻数值情绪分数 |
| D12 事件与制度元数据 | 适用但阶段一不冻结 | `yfinance`（候选） | `mx-search`（候选） | 当前只保留候选，表示可沿 company actions / calendar 路线继续做，但不承诺港股公司行为全覆盖 |
| D13 商品专项 | 不适用 | `无` | `无` | 港股不适用 |
| D14 目标市场内部指数 / 基准 / 市场宽度 | 适用 | `yfinance` | `akshare` + `mx-data`（候选） | 只负责 **港股内部** 恒生指数、国企指数、恒生科技等 benchmark / index；中文侧材料由 `akshare` 与官方数据能力补位 |
| D15 可转债联动 / 转债情绪代理 | 适用但阶段一不冻结 | `无` | `无` | 概念上可存在“正股 - 可转债联动”分析，但当前候选栈没有已审计的港股 stock-to-convertible 映射、溢价率与成交活跃度主路径 |
| D16 外部宏观 / 地缘 / 政策冲击 | 适用 | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）` | `mx-search` + `web 搜索 / 媒体抓取` | 港股对全球流动性、地缘、宏观发布与海外政策更敏感；D16 以 Jin10 public-only 为结构化主腿，不并回港股自身 D9 |
| D17 全球市场联动 / 全球 regime / factor board | 适用 | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `stock-sdk` + `thsdk`（候选） | D17 不是“海外风险偏好附录”，而是完整全球因子板；港股应消费全球股指、波动率、美元、利率、商品、ETF flow 与 relative-value factor，其中 rates 以 FRED 为主腿 |

---

## 10. 冻结矩阵：美股

| 维度 | 适用性 | 主选底层技术栈 | 备选底层技术栈 | 说明 |
|---|---|---|---|---|
| D1 实时行情 / 快照 | 适用 | `yfinance` | `yahoo-finance2` | Yahoo 体系作为美股 Python 主路径最自然 |
| D2 历史 K 线 / 分时 | 适用 | `yfinance` | `stock-sdk` | Python 优先；非 Python 保留跨市场补位 |
| D3 基本面 / 发行人信息 | 适用 | `yfinance` | `yahoo-finance2` | 基本面与 issuer info 优先走 Yahoo 体系；官方数据能力仅作中文侧补位候选 |
| D4 估值 / 财务比率 | 适用 | `yfinance` | `yahoo-finance2` | 当前最合理的美股底层库写法就是直接冻结到 Yahoo 路线 |
| D5 行业 / 板块 / 概念 | 适用 | `yfinance` | `yahoo-finance2` | sector / industry 先走 Yahoo profile 体系 |
| D6 资金流 | 适用但阶段一不冻结 | `无` | `无` | 当前未冻结经审计的美股资金流主路径 |
| D7 交易席位 / 北向 / 融资融券 / 龙虎榜 / 增减持 / 质押 | 不适用 | `无` | `无` | 中国市场特征维度，不适用于美股；美股 insider / institutional data 不应强行并入本维度 |
| D8 市场情绪 / 热度 | 适用 | Finnhub API + Adanos | `无` | 当前最明确的底层组合来自 OpenStock 的公开实现证据 |
| D9 新闻 / 公告 / 事件 | 适用 | `yfinance` | `mx-search` | Yahoo 路线有 news；官方服务可补中文侧材料 |
| D10 研报 / 机构评级 / 盈利预测 | 适用 | `yfinance` | `yahoo-finance2` + `mx-search`（候选） | ratings / earnings 优先走 Yahoo 体系；官方搜索保留中文侧候选补位 |
| D11 社交 / 新闻情绪 | 适用（digest-first） | Finnhub API + Adanos | `无` | 当前最明确的美股情绪主路径；phase 1 主文件仍以舆情 digest 为主，分数只作为可选派生 sidecar |
| D12 事件与制度元数据 | 适用 | `yfinance` | `yahoo-finance2` | 分红 / 拆股 / earnings calendar 等优先走 Yahoo 体系 |
| D13 商品专项 | 不适用 | `无` | `无` | 美股不适用 |
| D14 目标市场内部指数 / 基准 / 市场宽度 | 适用 | `yfinance` | `yahoo-finance2` | 只负责 **美股内部** S&P 500、Nasdaq、Dow、Russell 2000 等 benchmark / breadth 观察；外部跨市场指标转入 D17 |
| D15 可转债联动 / 转债情绪代理 | 适用但阶段一不冻结 | `无` | `无` | 美股概念上存在 convertible securities，但当前冻结候选栈没有已审计的 stock-to-convertible 映射、溢价率与成交活跃度主路径 |
| D16 外部宏观 / 地缘 / 政策冲击 | 适用 | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）` | `yfinance` + `mx-search`（候选） | 美股虽有自身新闻主流，但 D16 仍承载美联储、CPI / 非农、地缘与全球风险事件的外部冲击解释；Jin10 public-only 是其中一条强主源 |
| D17 全球市场联动 / 全球 regime / factor board | 适用 | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `yahoo-finance2` + `stock-sdk` | 对美股而言，D17 必须覆盖全球 equities、vol、fx、rates、commodities、ETF flows 与 relative-value factor，用于观察外部 regime 与跨市场共振；其中 rates 以 FRED 为官方主腿 |

---

## 11. 冻结矩阵：大宗商品期货

| 维度 | 适用性 | 主选底层技术栈 | 备选底层技术栈 | 说明 |
|---|---|---|---|---|
| D1 实时行情 / 快照 | 适用 | `thsdk` | `efinance` | 盘口 / 实时性更偏终端能力，`thsdk` 更合适 |
| D2 历史 K 线 / 分时 | 适用 | `thsdk` | `efinance` | 历史序列先走 Python 路线；非 Python 补充放在备注层 |
| D3 基本面 / 发行人信息 | 不适用 | `无` | `无` | 商品期货不按股票基本面处理 |
| D4 估值 / 财务比率 | 不适用 | `无` | `无` | 商品期货不适用股票估值体系 |
| D5 行业 / 板块 / 概念 | 不适用 / 阶段一不冻结 | `无` | `无` | 期货不按股票板块体系处理 |
| D6 资金流 | 适用但阶段一不冻结 | `无` | `无` | 当前未冻结经审计的商品期货资金流主路径 |
| D7 交易席位 / 北向 / 融资融券 / 龙虎榜 / 增减持 / 质押 | 不适用 | `无` | `无` | 中国股市特征维度，不适用 |
| D8 市场情绪 / 热度 | 适用但阶段一不冻结 | `无` | `无` | 当前不冻结独立期货情绪方案 |
| D9 新闻 / 公告 / 事件 | 适用 | `thsdk`（通用 news 候选） | `无` | 当前更接近通用资讯 / 终端消息候选，不把它写成已闭环的商品期货新闻主路径 |
| D10 研报 / 机构评级 / 盈利预测 | 不适用 / 阶段一不冻结 | `无` | `无` | 当前不冻结期货研报体系 |
| D11 社交 / 新闻情绪 | 适用（digest-first） | `自建爬虫聚合（待实现）` | `D9` 事件链接 + 行业站点抓取 | 当前可沿行业站点 / 评论文本 / 新闻评论聚合路线做舆情 digest，先沉淀话题与叙事，不强冻数值情绪分数 |
| D12 事件与制度元数据 | 适用 | `thsdk`（部分合约基础信息候选） | `stock-sdk`（交易日历 / 库存类补位） | 当前不把合约规格 / 换月 / 交割全套视为已冻结，只保留已找到直接证据的子能力 |
| D13 商品专项 | 适用 | `stock-sdk` | `无` | 当前公开证据里，库存类商品专项更明确地出现在 `stock-sdk` 路线；交割 / 换月等仍待补证，Python 同等级主库也待补证 |
| D14 目标市场内部指数 / 基准 / 市场宽度 | 适用但阶段一不冻结 | `无` | `无` | 商品期货概念上存在 **内部** benchmark / commodity index，但当前候选栈没有已审计的主冻结路径 |
| D15 可转债联动 / 转债情绪代理 | 不适用 | `无` | `无` | 商品期货不适用 |
| D16 外部宏观 / 地缘 / 政策冲击 | 适用 | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）` | `thsdk`（通用 news 候选） | 商品期货对地缘、宏观政策、关键经济数据与全球风险事件高度敏感；D16 用于解释外部冲击，不并回 D9 |
| D17 全球市场联动 / 全球 regime / factor board | 适用 | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `stock-sdk` + `thsdk`（候选） | 商品期货应消费完整全球因子板：全球 equities、波动率、美元、利率、commodities、ETF flow 与 relative-value factor，而不只是一组外部参考行情；其中 futures / commodities / DXY spot 重点依赖 `akshare` 补强 |

---

## 12. 冻结矩阵：大宗商品现货

> 这是本 PRD 必须保留的**显式 Gap 市场**。当前冻结结论不是“以后不做”，而是“阶段一没有可靠、可公开证据支撑、又能被明确写成主选 / 备选的真现货主路径”。
>
> 这里大量写 `无`，**不等于世界上完全取不到任何现货相关数据**。更准确地说，是：当前已核验候选池里，还没有一条能稳定进入主冻结栈的真现货统一路径。部分网站、局部服务或行业站点可能能拿到零散报价或代理价格，但还不足以被正式冻结为长期技术栈。

| 维度 | 适用性 | 主选底层技术栈 | 备选底层技术栈 | 说明 |
|---|---|---|---|---|
| D1 实时行情 / 快照 | 适用但阶段一不冻结 | `无` | `无` | 当前不冻结真现货行情路径 |
| D2 历史 K 线 / 分时 | 适用但阶段一不冻结 | `无` | `无` | 当前不冻结真现货时间序列路径 |
| D3 基本面 / 发行人信息 | 不适用 | `无` | `无` | 商品现货不适用股票基本面 |
| D4 估值 / 财务比率 | 不适用 | `无` | `无` | 商品现货不适用股票估值体系 |
| D5 行业 / 板块 / 概念 | 不适用 | `无` | `无` | 不按股票板块体系处理 |
| D6 资金流 | 不适用 / 阶段一不冻结 | `无` | `无` | 当前不冻结现货资金流方案 |
| D7 交易席位 / 北向 / 融资融券 / 龙虎榜 / 增减持 / 质押 | 不适用 | `无` | `无` | 不适用 |
| D8 市场情绪 / 热度 | 适用但阶段一不冻结 | `无` | `无` | 暂不冻结 |
| D9 新闻 / 公告 / 事件 | 适用但阶段一不冻结 | `无` | `无` | 当前没有审计后冻结的现货新闻主路径 |
| D10 研报 / 机构评级 / 盈利预测 | 不适用 / 阶段一不冻结 | `无` | `无` | 暂不冻结 |
| D11 社交 / 新闻情绪 | 适用（digest-first） | `自建爬虫聚合（待实现）` | `D9` 事件链接 + 行业站点抓取 | 现货暂无统一 provider，但可保留基于行业站点 / 评论文本的爬虫聚合设计位，先做 digest 不做分数硬冻结 |
| D12 事件与制度元数据 | 适用但阶段一不冻结 | `无` | `无` | 当前不冻结现货制度元数据路径 |
| D13 商品专项 | 适用但阶段一不冻结 | `无` | `无` | 当前不冻结真现货库存 / 基差 / 仓单主路径 |
| D14 目标市场内部指数 / 基准 / 市场宽度 | 适用但阶段一不冻结 | `无` | `无` | 真现货世界可能存在**内部**行业基准 / 价格指数，但当前无可靠统一 provider 进入冻结栈 |
| D15 可转债联动 / 转债情绪代理 | 不适用 | `无` | `无` | 商品现货不适用 |
| D16 外部宏观 / 地缘 / 政策冲击 | 适用 | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）` | `无` | 现货虽然缺少统一主数据底座，但仍会明显受地缘、政策、航运与全球风险事件影响；D16 负责外部冲击解释 |
| D17 全球市场联动 / 全球 regime / factor board | 适用 | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `stock-sdk` | 即使真现货主路径未冻结，仍应通过全球 equities、vol、fx、rates、commodities、ETF flow 与 relative-value factor 观察全球环境；其中 rates 由 FRED 承担官方主腿 |

---

## 13. 本地数据落盘与 LLM 喂数设计（冻结建议）

这一节不是单纯讨论“存哪种格式更工程化”，而是要回答更关键的问题：

> **数据抓回来以后，下一步要怎么最顺地喂给 `invest-analysis` 的多大师并行分析链路？**

结合 `invest-analysis` 当前真实执行方式，必须先立一个总原则：

> **本地数据层的 canonical execution form 必须是 LLM-friendly 的 `JSON / Markdown`，而不是 `Parquet` 这类列式工程格式。**

这里不是回测系统，也不是高频大仓分析系统；当前阶段是**每日分析系统**。因此优先级应当是：

1. 易于给 packet builder 与 child master 直接消费
2. 易于人类检查与调试
3. 易于在 prompt 中引用或嵌入
4. 之后才是工程侧缓存效率

### 13.1 设计原则

| 原则 | 冻结判断 |
|---|---|
| execution-first | 本地落盘首先服务 `shared_snapshot.json` / `rule_packet.json` / prompt 喂数链路，而不是服务列式数仓 |
| JSON / Markdown 优先 | 结构化维度优先 JSON；文本密集、适合阅读与 prompt 消费的维度优先 Markdown |
| 适度重构，不改总思想 | 不要求完全照搬当前 `invest-analysis` 文件形态，但必须保留“先共享快照、再按大师裁 packet、再喂 LLM”这一主链路 |
| shared snapshot 继续保留 | `shared_snapshot.json` 仍是运行时共享分析视图，不应被降级成纯后台索引 |
| 可选缓存下沉 | 如后续少数维度确有需要，可加 raw / cache 层；但它们不是 phase 1 的 canonical handoff |
| 每个维度优先定义 execution view | 先定义“给 LLM / packet builder 怎么看”，再决定是否额外保存 raw / cache |

### 13.2 推荐目录结构

```text
artifacts/runs/<run_id>/
├── request.json
├── artifact_index.json
├── shared_snapshot.json
├── dimensions/
│   ├── D1_quote_snapshot.json
│   ├── D2_price_window.json
│   ├── D3_fundamentals.json
│   ├── D4_valuation_ratios.json
│   ├── D5_industry_board_concept.json
│   ├── D6_fund_flow.json
│   ├── D7_market_structure.json
│   ├── D8_market_heat.json
│   ├── D9_news_events.md
│   ├── D10_research_digest.md
│   ├── D11_sentiment_digest.md
│   ├── D12_event_rule_metadata.json
│   ├── D13_commodity_special.json
│   ├── D14_index_benchmark.json
│   ├── D15_convertible_bond_linkage.json
│   ├── D16_external_macro_geopolitical_context.md
│   └── D17_global_regime_factor_board.json
├── raw/                         # 可选，仅在必要时保留原始响应 / 抓取材料
├── masters/
│   └── <master_id>/
│       ├── rule_packet.json
│       └── opinion.json
├── final.json
├── report_payload.json
└── final_report.md / report.md
```

> 另：phase 1 应引入独立于单次 `run` 的共享 `canonical identity registry` 资产，作为 `canonical_id ↔ symbol / display_name / provider_symbols` 的唯一真源。它不要求强行塞进 `runs/<run_id>/` 目录树，但后续实现、artifact 生成与 packet 构建都必须可以稳定引用它。

### 13.3 总索引与链接方式

| 文件 / 对象 | 角色 | 是否 canonical | 链接方式 | 说明 |
|---|---|---|---|---|
| `request.json` | run 输入定义 | 是 | 固定文件 | 保存 market / symbol / asset_type / date range / dimension selection |
| `artifact_index.json` | artifact 总索引 | 是 | `artifact_id -> relative_path` | 记录本 run 已生成哪些维度 artifact、主格式、用途、coverage |
| `shared_snapshot.json` | 共享分析视图 | **是** | `dimension_refs[]` | 给 packet builder 与 parent/child 流水线直接消费；保留高层结构化摘要与关键 evidence |
| `dimensions/*.json` | 结构化 execution artifact | 是 | 由 `artifact_index.json` / `shared_snapshot.json` 引用 | 给 packet builder 读、裁、抽关键证据 |
| `dimensions/*.md` | 文本型 execution artifact | 是 | 由 `artifact_index.json` / `shared_snapshot.json` 引用 | 给 LLM / 人类直接阅读；适合新闻、研报、情绪摘要 |
| `masters/<master_id>/rule_packet.json` | 大师专属紧凑分析包 | 是（master 级） | `input_refs` + 内嵌 key evidence | child master 真正的直接喂数文件 |
| `raw/*` | 原始抓取层 | 否（可选） | 仅供 debug / 审计 | phase 1 可选，不应反客为主 |

推荐的 `artifact_index.json` 单条记录：

```json
{
  "artifact_id": "D9.news_events",
  "dimension_id": "D9",
  "title": "新闻 / 公告 / 事件摘要",
  "format": "markdown",
  "path": "dimensions/D9_news_events.md",
  "execution_role": "llm_ready_context",
  "coverage_status": "partial",
  "source": ["mx-search", "mx-data"],
  "as_of": "2026-04-17T15:00:00+08:00"
}
```

### 13.4 本地格式选型规则

| 数据特征 | phase 1 主格式 | 说明 |
|---|---|---|
| 数值结构清晰、字段稳定、需要程序裁片 | JSON | 适合快照、财务、估值、板块、资金流、制度元数据等 |
| 文本密集、适合人读和 LLM 直接吸收 | Markdown | 适合新闻、公告、研报、情绪摘要、专题说明 |
| 原始响应、网页抓取、审计材料 | 可选 raw JSON / HTML / Markdown | 仅作 debug / 回放，不作为主 handoff |
| `Parquet` 等列式格式 | **phase 1 不作为 canonical** | 如以后局部缓存确有必要，可作为后台 cache；但不能成为当前多大师分析链路的主交付格式 |

### 13.5 各维度的 execution view（按 LLM 喂数优先）

| 维度 | 主执行文件 | 主格式 | 可选补充 | 说明 |
|---|---|---|---|---|
| D1 实时行情 / 快照 | `D1_quote_snapshot.json` | JSON | 无 | 价格、涨跌幅、成交额、基础盘口快照等，结构化即可 |
| D2 历史 K 线 / 分时 | `D2_price_window.json` | JSON | 可选 `raw/` | 当前是每日分析，不是回测；保存有限窗口、必要粒度即可，不做大而全长序列仓 |
| D3 基本面 / 发行人信息 | `D3_fundamentals.json` | JSON | 可选 `D3_fundamentals_brief.md` | 公司画像、财报摘要、关键字段统一结构化 |
| D4 估值 / 财务比率 | `D4_valuation_ratios.json` | JSON | 无 | 适合直接给 deterministic packet builder 裁 key metrics |
| D5 行业 / 板块 / 概念 | `D5_industry_board_concept.json` | JSON | 可选 brief.md | 行业归属、概念、板块、同组对比信息 |
| D6 资金流 | `D6_fund_flow.json` | JSON | 可选 brief.md | 主力资金、板块资金、净流入等结构化字段 |
| D7 交易席位 / 北向 / 两融 / 龙虎榜 / 增减持 / 质押 | `D7_market_structure.json` | JSON | 可选 brief.md | 虽然子项多，但 phase 1 仍以 LLM-friendly 结构化 JSON 为主 |
| D8 市场情绪 / 热度 | `D8_market_heat.json` | JSON | 可选 `D8_market_heat_brief.md` | 热度榜、宽度、情绪代理值适合结构化；若有 narrative summary 可补 MD |
| D9 新闻 / 公告 / 事件 | `D9_news_events.md` | Markdown | 可选 `D9_news_events_index.json` | **主文件用 Markdown**；把关键信息整理成可直接阅读和 prompt 引用的事件摘要 |
| D10 研报 / 机构评级 / 盈利预测 | `D10_research_digest.md` | Markdown | 可选 `D10_research_index.json` | **主文件用 Markdown**；适合整理机构观点、评级变化、预测摘要 |
| D11 社交 / 新闻情绪 | `D11_sentiment_digest.md` | Markdown | 可选 `D11_sentiment_scores.json` | **主文件用 Markdown**；适合整理 top topics、来源覆盖、多空叙事、代表性帖子 / 新闻，分数只放可选 sidecar |
| D12 事件与制度元数据 | `D12_event_rule_metadata.json` | JSON | 可选 `D12_event_rule_metadata_brief.md` | 分红、拆股、财报日历、合约规则等，以 JSON 为主 |
| D13 商品专项 | `D13_commodity_special.json` | JSON | 可选 `D13_commodity_special_brief.md` | 库存、基差、仓单、交割等，当前阶段不做大规模列式仓 |
| D14 目标市场内部指数 / 基准 / 市场宽度 | `D14_index_benchmark.json` | JSON | 可选 brief.md | 目标市场内部指数快照、benchmark、宽度指标 |
| D15 可转债联动 / 转债情绪代理 | `D15_convertible_bond_linkage.json` | JSON | 可选 brief.md | 正股-转债映射、溢价率、成交额、联动摘要 |
| D16 外部宏观 / 地缘 / 政策冲击 | `D16_external_macro_geopolitical_context.md` | Markdown | 可选 `D16_external_macro_events_index.json` | 重大外部事件、地缘与政策冲击的 digest-first 上下文 |
| D17 全球市场联动 / 全球 regime / factor board | `D17_global_regime_factor_board.json` | JSON | 可选 `D17_global_regime_factor_board_brief.md` | 全球 equities、股指期货、`VIX`、`DXY`、美债、commodities、ETF 持仓与 relative-value factors 的统一 snapshot；必要时承载与 D14 重复的 bridge indices，但仍归 `equity_indices` 块管理 |

### 13.5.1 D11 设计纪律（冻结建议）

1. **D11 是舆情解释层，不是原始事件流。** 原始新闻 / 公告 / 事件属于 D9；D11 负责回答“市场围绕这些事件在怎么讨论、情绪偏哪边、分歧有多大”。
2. **D11 不是制度元数据层。** 分红、拆股、财报日历、交易规则、合约规格等确定性对象属于 D12；D11 只描述市场对这些确定性对象的舆情响应。
3. **phase 1 的具体模式明确为“爬虫脚本 + LLM 总结整理”。** 采集层优先负责稳定抓取新闻 / 评论 / 帖子 / 讨论文本与出处信息；`D11_sentiment_digest.md` 由 LLM 按 topic-centered 方式做汇总、归类与叙事整理，不把 phase 1 先做成一套过度刚性的规则引擎。
4. **phase 1 采用 digest-first，且按 topic-first 组织。** 主冻结对象是 `D11_sentiment_digest.md`，里面优先沉淀：
   - target-linked topics
   - market-wide topics
   - source coverage / source breakdown
   - bullish narrative
   - bearish narrative
   - representative items
   - linked D9 events
5. **`top_topics` 优先从舆情文本自身生长出来，不要求先有 D9 事件。** D9 在 D11 中主要承担事后 link / evidence layer 角色，而不是 topic 生成前提。
6. **phase 1 的 topic 默认按热度优先排序。** 当前 heat 采用混合启发式：`mention volume + source diversity + recency`。实现应保留可解释性，但不必在 PRD 层把分值公式冻结得过死。
7. **phase 1 的语料池默认按 market-wide related 收集。** 不只盯目标标的；digest 呈现采用双区模式：先 `target-linked topics`，再 `market-wide topics`。
8. **`target-linked topics` 的判定当前优先依赖 LLM 综合语义判断。** 不强绑显式命中或固定映射规则；但应保留代表性来源与证据，避免纯黑盒结论。
9. **phase 1 默认时间窗为 `72h rolling`。** 若后续按市场交易时段细化，只视为实现优化，不反向改写 PRD 主口径。
10. **phase 1 的 source 组合默认为“新闻主腿 + 社交增强层”。** 先保证 news digest 稳，再把 X / Reddit / forum 等社交语料作为增强，不把社交噪音直接抬成唯一主语。
11. **数值分数不强冻。** `overall_sentiment`、`social_sentiment`、`news_sentiment`、`buzz_level`、`controversy_level`、`confidence` 一律先视为 `derived_optional`；若当前证据不够，只在文档说明中标注为 `deferred_candidate`，不得伪装成稳定上游直出字段。
12. **A 股 / 港股阶段一可先无稳定主源，但正式位置必须保留。** 也就是说，当前可以不承诺稳定抓取链路，但文档与 packet 结构必须先为 D11 留出正式位置。
13. **PRD 只冻结高杠杆边界，不冻结低杠杆机械细则。** topic 归类、target linkage、叙事归纳与 evidence 组织应充分发挥 LLM 能力；除非后续验证出强需求，不在当前 PRD 层把局部规则写得过于死板。

### 13.5.2 D16 设计纪律（冻结建议）

1. **D16 是外部冲击解释层，不是目标标的 / 目标市场自身事件流。** 目标标的、行业、市场直接相关的新闻 / 公告 / 事件仍归 D9。
2. **D16 只收高影响外部事件，不做大而全宏观数据库。** phase 1 重点关注：
   - 地缘政治
   - 海外宏观政策
   - 海外关键经济数据
   - 全球重大风险事件
3. **D16 是多 provider 聚合层，不等于单一 provider 文档。** 当前应以 `Jin10 public-only` 作为结构化主腿，再用多源搜索 / 媒体抓取 / 官方搜索补齐背景与上下文。
4. **phase 1 采用 digest-first。** 主冻结对象是 `D16_external_macro_geopolitical_context.md`，优先沉淀“事件 → 影响链路 → 受影响资产 / 市场 → 风险方向”的可读摘要。
5. **外部事件的结构化部分只做索引与裁片。** 如 `event_time`、`region`、`category`、`impact_channels`、`affected_markets` 等放 sidecar；不要假装自己已经有完整宏观结构化数据库。
6. **D16 主 artifact 正式冻结为 Markdown 主文，而不是再额外发明一个 JSON 主文件。** 原因不是偏好，而是 Jin10 D16 主腿天然混合了 `flash / calendar + jiedu / event / holiday / xnews` 五类对象；本地主存储必须保留这种“先读摘要、再按类型下钻”的阅读顺序。
7. **D16 主 Markdown 应按 source family 固定 section skeleton 落盘。** phase 1 至少包含：
   - 本轮外部冲击总览
   - 宏观发布与 `jiedu`
   - 政策 / 地缘 / 风险事件
   - holiday / 时间上下文
   - 长文解释与背景补证
8. **凡进入 D16 sidecar 的条目，都必须能回链到主 Markdown 的 `md_anchor`。** raw / dataset 层则继续按 `flash / calendar / xnews` 分族保留，方便后续复查与重建 digest。

### 13.5.3 D17 设计纪律（冻结建议）

1. **D17 是 global regime / factor board 层，不是目标市场内部 benchmark 层。** 目标市场内部指数 / 宽度仍归 D14。
2. **D17 既然单列，就必须按“完整全球因子板”设计，而不是写成未来预留。** 当前最少应覆盖：
   - 全球 equities（美欧日韩主要股指）
   - equity futures（主要股指期货）
   - vol（`VIX`）
   - fx（`DXY` 与严格标注的美元 proxy）
   - rates（美债 `2Y / 10Y`）
   - commodities（`WTI / Brent / Gold / Silver` 等）
   - ETF flows（至少 `GLD / SLV`）
   - relative-value factors（至少 `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI`）
3. **D17 是多 provider 组合层。** phase 1 推荐主骨架应明确理解为 `yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer`；`FinanceDataReader`、`efinance`、`stock-sdk` 等是 backup / research-only / enhancement 候选，而不是反过来重写 D17 主骨架。
4. **D17 主文件用 JSON。** 因为它更偏结构化 snapshot，需要直接给 packet builder 判断 risk-on / risk-off、跨资产联动与 regime 切换。
5. **D17 的 execution view 不应退回成旧的 `macro_markers` 混合块。** 必须把 `equity_indices` / `index_futures` / `volatility` / `fx` / `rates` / `commodities` / `etf_flows` / `relative_value_factors` 分块落盘，才能支持后续 builder 与本地存储治理。
6. **D17 不能反向挤压 D14。** D14 是“目标市场内部基准”，D17 是“全球联动 / 全球 regime / factor board”，两者必须长期分离。
7. **D14 / D17 如存在重复 bridge indices，D17 仍然原位挂在 `equity_indices` 块内，不单独新开 top-level block。** 这些桥接指数在 D17 中按完整 `price-like` 子块承载，而不是写成轻量摘要。
8. **phase 1 的 D17 `price-like` 机械派生窗口冻结为 `5D + 20D + 60D`。** 当前默认字段集合固定为：
   - `latest_value`
   - `change_5d`
   - `change_20d`
   - `change_60d`
   - `vs_ma20_pct`
   - `vs_ma60_pct`
9. **`equity_indices` 的条目 shape 应统一保留 `target_market`。**
   - 普通全球指数：`target_market = "global"`
   - bridge index：`target_market = "cn" | "hk" | "us"`
   - phase 1 不额外挂 `role` / `is_bridge_index` 之类显式角色标签
10. **未收口点必须显式保留。** 当前至少 `exact DXY history` 与 `VIX backup` 仍属 partial / unresolved，文档与实现都不得伪装成已彻底闭环。

### 13.5.4 全局 canonical identity / instrument registry 纪律（冻结建议）

1. **全维度共用一套 canonical identity 层。** 这条规则不只服务 D17，而是 D1-D17、`shared_snapshot.json`、`artifact_index.json`、packet builder 与后续 join 全部都应共享。
2. **全局稳定主键应为 `canonical_id`，不是 provider 原始 symbol。** `symbol` 是统一展示码，`display_name` 是人类可读名称；`provider_symbols` 只负责记录各 provider 的原始映射关系。
3. **phase 1 的唯一真源文件正式冻结为 `artifacts/shared/shared_canonical_identity_registry.json`。** 它是 run 外共享资产，不属于任何单次 `run` 的私有输出。
4. **registry 单条记录的最小 contract 应至少包含：**
   - `canonical_id`
   - `symbol`
   - `display_name`
   - `asset_type`
   - `market`
   - `exchange`
   - `provider_symbols`
   - `primary_source`
   - `fallback_sources`
   - `snapshot_capability`
   - `history_capability`
5. **registry 的产出 / 更新责任归 adapter onboarding / identity builder 层。** `dimensions/*`、`shared_snapshot.json`、`rule_packet.json` 与 child master 都只读，不得反向改写 registry。
6. **artifact 侧只保留最小 identity 片段。** 默认只带：
   - `canonical_id`
   - `symbol`
   - `display_name`
7. **artifact 默认不重复携带 `provider_symbols` / `market` / `asset_type`。** 这些对象应优先由 registry 或 block 上下文解析，避免把 provider 细节重新污染到每个 artifact。
8. **phase 1 默认采用结构化语义 `canonical_id`。** 推荐风格示例：
   - `equity.cn.600519`
   - `index.us.sp500`
   - `rate.us.10y`
   - `commodity.xauusd.spot`
   - `macro.us.cpi_yoy`
9. **后续跨维度 join、packet build 与 provider 替换，都默认按 `canonical_id` 进行。** `symbol` 仅用于展示、人工阅读与必要的轻量引用，不得再次升级成事实主键。

### 13.6 与当前 `invest-analysis` 执行链路的衔接关系

| 当前对象 | 后续定位 | 调整原则 |
|---|---|---|
| `request.json` | 保留 | 继续作为 run 入口与范围定义 |
| `shared_snapshot.json` | 保留且继续重要 | 不是降级成纯后台索引，而是升级成**共享分析视图** |
| `dimensions/*` | 新增 | 用于承接分维度 execution artifact，供 snapshot builder / packet builder 汇总 |
| `artifact_index.json` | 新增 | 解决“有哪些维度文件、在哪、主格式是什么”这个索引问题 |
| `rule_packet.json` | 保留 | 继续做 master-specific compact evidence pack，不让 child 自己啃一大堆原始文件 |
| `raw/*` | 可选 | 只在必要时加，不反向主导运行时结构 |

### 13.6.1 运行时读取纪律（冻结建议）

1. **`artifact_index.json` 是发现层 / 编排层索引，不是 child master 的直接分析输入。**
2. **`shared_snapshot.json` 是共享分析视图。** 它负责向 packet builder 与上层 orchestration 暴露高层摘要、关键 evidence 与维度引用。
3. **`rule_packet.json` 是 child master 的直接喂数文件。** child 默认先吃 packet，再参考 shared snapshot；不能把 packet 退化成“给个目录你自己翻”。
4. **packet builder 可以读取 `shared_snapshot.json + dimensions/*` 来裁 packet。** 但 child master 默认**不得**任意扫描 `dimensions/` 全目录。
5. **如果某个 child 确实需要查看原始维度 artifact，只能读取 `input_refs.artifacts` 中被显式列出的那些文件。** 未列入 `input_refs.artifacts` 的维度文件，默认不属于该 child 的直接输入面。

### 13.7 这一节的最终冻结判断

1. **phase 1 的 canonical execution form = JSON / Markdown。**
2. **`shared_snapshot.json` 继续保留为共享分析视图，不降级为纯索引。**
3. **新增 `artifact_index.json` 作为总索引，解决分维度文件链接问题。**
4. **D9 / D10 / D11 明确以 Markdown 作为主执行文件。**
5. **其余维度凡结构化为主者，优先 JSON；凡 narrative / digest 更适合阅读者，可补 Markdown brief。**
6. **`Parquet` 等列式格式在 phase 1 不作为 canonical handoff；若未来局部需要，只能作为后台 cache。**
7. **D17 bridge indices 允许与 D14 重复，但仍归 `equity_indices` 块，并按完整 `price-like` 子块承载。**
8. **D17 `price-like` 派生窗口当前冻结为 `5D + 20D + 60D`，默认字段集合为 `latest_value` + `change_*` + `vs_ma*_pct` 这一组。**
9. **全系统引入共享 canonical identity registry 作为单一真源；artifact 侧最小 identity 片段只保留 `canonical_id` / `symbol` / `display_name`。**

---

## 14. 最终冻结结论（简版，基于上表的冻结决策，不是对公开事实的简单复述）

### 14.1 Python 主栈冻结

1. **A 股主 Python 库：`akshare` + `adata`**
2. **跨市场 Python fallback：`efinance`**
3. **美股 / 全球 ticker 主 Python 库：`yfinance`**
4. **D17 rates 官方主腿：FRED CSV / `pandas-datareader.fred`**
5. **D17 research-only / backup 候选：`FinanceDataReader`**
6. **终端型 Python SDK：`thsdk`**

### 14.2 非 Python 补充栈冻结

1. **跨市场补充 SDK：`stock-sdk`**
2. **美股 Yahoo 非 Python 实现：`yahoo-finance2`**
3. **美股情绪 / 社交层：Finnhub API + Adanos**

### 14.3 服务依赖 / public route 家族冻结

1. **东方财富官方 MX Skills（`mx-search` / `mx-data` / `mx-xuangu`）**：A 股优先的官方增强层；`mx-search` 负责新闻 / 公告 / 研报，`mx-data` 负责结构化行情 / 财务 / 关系补位，`mx-xuangu` 负责板块 / 成分 / 条件筛选补位
2. **THS 终端能力**：通过 `thsdk` / THS 路线保留终端 / 资讯补位能力
3. **Jin10 public-only 宏观 / 事件接口族**：D16 的 provider family 之一，负责宏观快讯、宏观发布、事件、holiday 与长文解释的结构化主腿
4. **Jin10 DataCenter ETF 公共接口族**：D17 的 ETF flow provider family 之一，负责 `GLD / SLV` 持仓序列
5. **TradingEconomics 公共 commodity 页面抓取链**：D17 的 commodities / relative-value provider family 之一，负责 public snapshot 级 commodity 报价

### 14.4 Workflow / 参考实现冻结

1. **A 股研究参考实现**：`China Stock Analysis`
2. **美股研究参考实现**：`US Stock Analysis`
3. **多市场 adapter 参考实现**：`AkShare Stock`

### 14.5 显式 Gap

1. **大宗商品现货：阶段一整体不冻结主路径**
2. **港股完整概念体系、全市场逐股资金流、非港股通制度数据：阶段一仍不冻结**
3. **港股 / 美股可转债联动：阶段一不冻结**
4. **美股资金流：阶段一不冻结**
5. **商品期货资金流 / 情绪 / 指数基准：阶段一不冻结**
6. **商品现货专项指标与现货指数基准：阶段一不冻结**
7. **D16 以 digest-first 为主，但不代表可以缺失结构化主腿；Jin10 public-only 宏观链应作为正式 provider family 落入实现规划**
8. **D17 必须按完整全球因子板实施，允许 provider 逐步加固，但不允许在 PRD 层把语义降成“未来再说”**

---

## 15. 对后续实现的产品要求

后续实现不得脱离本 PRD，至少满足以下要求：

### 15.1 路由要求

数据路由必须按以下层次决定：
- 基础标识与路由层（`canonical_id` / 统一 `symbol` / `display_name` / `provider_symbols` / market / exchange / asset_type / mapping）
- 市场
- 大师分析维度
- 是否条件性适用（如是否存在可转债映射）
- 主选 / 备选
- Python 主栈 / 非 Python 补充栈 / 官方增强层 / 服务依赖
- 是否显式 Gap

### 15.2 脚本落地要求

最终实现目标是：
- 优先写出**可直接运行的 Python 数据采集脚本**
- 尽量让脚本直接依赖 `akshare` / `adata` / `efinance` / `yfinance` / `thsdk` 这类底层对象，以及必要时的官方 MX Skills
- `D11` 的 phase 1 默认采用“**爬虫脚本采集 + LLM topic digest 整理**”链路；不要先把 topic 分类、target linkage 与 narrative synthesis 硬写成过度刚性的规则系统
- phase 1 的本地 execution artifact 默认优先输出为 **JSON / Markdown**，便于 `shared_snapshot.json`、`rule_packet.json` 与后续 prompt 链路直接消费
- 跨维度 join、artifact 链接与 packet builder 默认按 `canonical_id` 连接，不得回退到 provider 原始 symbol 充当系统主键
- 默认直取上游接口口径；除非明确标记为 `derived_locally`，不要在采集层伪造本地计算字段
- 不要把上层项目源当成运行时硬依赖
- 不要在 phase 1 把 `Parquet` 等列式格式当作多大师分析链路的主交付格式

### 15.3 能力声明要求

最终产品对外不得说“全市场全维度已支持”，必须按本 PRD 对外声明：
- 已支持
- 条件性适用
- 部分支持
- 不适用
- 当前无（Gap）

### 15.4 项目源使用要求

项目源必须作为：
- 参考实现
- 字段映射参考
- 边界与 fallback 处理参考
- 二次调研入口

但不得继续把项目源名称误写成主冻结技术栈对象。

### 15.5 聚合输出要求

聚合输出层必须明确区分：
- 原始数据来源（库 / SDK / API）
- 项目源参考实现（skill / repo / 产品）
- 自研 synthesis / reporting layer
- 派生字段 / 本地计算字段（如存在）

技术指标、量化派生特征、结构化研究报告等对象都应在这一层或其下游处理，不得反向污染基础数据维度矩阵。

### 15.6 D16 / D17 专项补充文档要求

- PRD 负责定义维度语义、覆盖范围、builder 目标与 provider 组合关系。
- `docs/2026-04-18-jin10-public-only-ingestion-design.md` 当前应被视为 **D16 / D17 的专项补充设计文档**，不是项目顶层总法，也不是单纯 provider spec。
- 这类专项补充文档负责把 D16 / D17 的 source 设计、provider 组合、phase 1 落地路径与 unresolved item 讲清楚。
- 其中出现的 provider-specific route / 接口说明，仍然只能服务专项补充说明，不能反向重定义 PRD 的维度边界与主从关系。

---

## 16. 风险提示要求

下列风险必须写进后续实现说明：

- `akshare` 当前公开证据在 **A 股** 最强；多市场 / 商品维度仍需专项补证，不能一句“AkShare 很全”就全盘写死
- `adata` 虽强，但不应夸大成全市场统一骨架，且财报详细度存在边界
- `efinance` 有限流 / cookie / IP 风控风险，只适合 fallback 或低到中频链路
- `yfinance` / Yahoo 路线适合美股与全球 ticker；在港股侧当前仍以候选路径理解，不覆盖中国市场特有的投研维度
- 官方 MX Skills 在 A 股中文金融语义场景下很强，但仍依赖 API key、配额、网络与服务形态；应视作官方增强层，而不是盲目替代库级主骨架
- `thsdk` 依赖账户、权限和本地终端环境；D12 只应理解为部分公司行为 / 制度元数据候选
- `stock-sdk` 与 `yahoo-finance2` 价值很高，但属于非 Python 补充栈，不应误写成 Python 主落地路径
- `Jin10 public-only` 适合做 D16 的结构化宏观主腿；`Jin10 DataCenter ETF` 适合做 D17 的 ETF flow 子源，但二者都属于 D16 / D17 专题补充设计中的 provider family，不应反客为主压过 PRD 本身
- `FRED` 目前是 D17 中最稳的官方 rates 主腿，但它只能提供美元广义 proxy，不能被误写成 exact `DXY` 历史主源
- D16 / D17 的 unresolved provider item 不得只写“有风险”这种空话，后续实现说明必须显式标注默认处理：`默认启用` / `默认 partial` / `默认降级` / `治理后才能启用`
- 当前至少应明确：`exact DXY history = 默认 partial`，`VIX backup = backup 默认 partial`，`Jin10 ETF = 治理后才能启用到正式生产链路`，`WTI / NatGas history = 默认 partial 或降级为 snapshot-only`
- `FinanceDataReader` 当前只应理解为 D17 的 backup / research-only 候选，不应直接抬成主骨架
- `TradingEconomics` 公共 commodity 页面适合做 D17 的 page-snapshot 子源，但不能包装成 tick / K 线主路径
- `investool`、`China Stock Analysis`、`US Stock Analysis`、`AkShare Stock` 都是项目源 / 参考实现，不应再误写成主数据底座
- 基础标识 / 路由信息层必须与大师分析维度分开，不能把 ticker / market / exchange / mapping 误写成大师维度
- D14 只负责目标市场内部 benchmark / breadth，不得把全球联动信号再混回去
- D15 可转债联动是条件性维度：没有可转债映射的股票应标记为 `not_applicable`，而不是当成抓取失败
- D16 外部宏观 / 地缘 / 政策冲击与 D9 目标事件流必须分开，不能把“外部冲击”伪装成“标的自身新闻”
- D17 全球市场联动 / 全球 regime / factor board 与 D14 必须分开，不能把全球 equities、`VIX`、`DXY`、美债、commodities、ETF flows 与 relative-value factors 重新揉回内部 benchmark 层
- 大宗商品现货仍是显式缺口

---

## 17. 验收标准（PRD 层）

本 PRD 通过的标准如下：

1. 五个冻结市场全部覆盖。
2. 结构分层清楚写明：基础标识 / 路由信息层与大师分析维度层边界明确，技术指标与报告输出不混入基础数据维度矩阵。
3. 维度矩阵按最终版从 `D1` 顺序编号，不保留中间态编号痕迹。
4. 每个市场的每个大师维度都明确标记：
   - 适用 / 条件性适用 / 不适用 / 适用但阶段一不冻结
5. 每个“适用”或“条件性适用”的维度都明确写出：
   - 主选底层技术栈
   - 备选底层技术栈
   - 说明
6. 主冻结对象以库 / SDK / API 家族 / 官方增强层为主，而不是项目名。
7. 原始项目源没有丢，并且保留了链接与映射关系。
8. Python 优先、非 Python 保留、默认接口直取的策略写清楚了。
9. 大宗商品现货 gap 被显式保留，没有被伪装成已支持。
10. 条件性维度的触发条件被写清楚了（如 D15 仅对存在可转债映射的股票适用）。
11. D16 / D17 的语义边界被清楚写明：D16 = 外部冲击解释层，D17 = 全球 regime / factor board，且二者分别与 D9 / D14 明确分离。
12. D16 / D17 专项补充文档与 PRD 的主从关系被清楚写明：专项补充设计负责 source / provider / 落地路径补充，但不能反向定义 PRD 结构。
13. 已明确共享 canonical identity registry 的 single-source-of-truth 策略，artifact 侧最小 identity 片段只保留 `canonical_id` / `symbol` / `display_name`。
14. 已明确 canonical identity registry 的共享路径、最小字段集与读写职责，不再停留在“概念上应有 registry”的口径。
15. 已明确 `artifact_index.json` / `shared_snapshot.json` / `rule_packet.json` 的运行时分工，以及 child 对 `dimensions/*` 的默认读取边界。
16. 已明确 D16 主 artifact 采用 Markdown 主文 + sidecar 索引的落盘口径，且 Markdown skeleton 与 `md_anchor` 回链关系已经冻结。
17. 已明确 D17 `equity_indices` / bridge indices / `target_market` / `price-like` 派生字段集合的 contract，不再停留在模糊口径。
18. 已明确 D11 的 phase 1 模式是 `topic-first + crawler script + LLM digest`：`top_topics` 从舆情文本自生，按 heat 优先排序，默认 `72h rolling`，采用 `news main leg + social enhancement`，并以双区 digest 呈现 `target-linked topics` 与 `market-wide topics`。
19. 已明确 D16 / D17 unresolved provider item 的默认处理语义：哪些默认启用，哪些默认 partial，哪些需治理后再进入正式生产链路。

---

## 18. 后续动作建议

### 18.1 立即动作

基于本 PRD，下一步应拆出一份**实现规划文档**，把数据层真正落实成：
- 基础标识与路由层 schema
- `artifact_index.json` schema
- `shared_snapshot.json` 共享分析视图 contract
- 各维度 execution artifact 命名规范（JSON / Markdown）
- 大师分析维度矩阵
- Python adapter contract
- packet builder 如何消费维度文件并裁成 `rule_packet.json`
- 可选 raw / cache 保留规则
- `derived_locally` 标记规则
- 官方 MX Skills 包装与降级策略
- 项目源参考实现清单
- D11 的 crawler source adapters / topic extraction / digest rendering / evidence linking 规划
- D16 / D17 专项补充文档清单（例如 `docs/2026-04-18-jin10-public-only-ingestion-design.md`）及其与 PRD 的引用关系
### 18.2 明确不应立刻做的事

- 不要马上宣称“大宗商品现货已闭环”
- 不要再把 repo / skill / 产品名直接写成主技术栈对象
- 不要因为某个项目看起来完整，就跳过对其底层库 / API 的拆解
- 不要把非 Python 强路线直接删掉；它们仍然是很有价值的补充栈

---

## 19. 一句话收口

这份 v2 PRD 冻结的不是“把所有东西都叫维度”，而是：

> **在当前已核验的公开证据与内部目标下，哪些对象应进入基础标识与路由层，哪些才是真正给大师消费的分析维度，以及这些维度后续应优先采用哪些底层库 / SDK / API / 官方增强层。**
