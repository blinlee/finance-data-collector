# 多市场多维度数据获取与分析 PRD（v2）

- 文档状态：Draft v2（重构版主文件）
- 日期：2026-04-18
- 面向项目：`finance-data-collector` / `invest-analysis`
- 本文定位：**主 PRD / 顶层冻结文件**
- 配套文档：
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
- 旧文保留：
  - `docs/2026-04-16-multi-market-data-stack-prd.md`
  - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`
  - `docs/2026-04-18-jin10-public-only-ingestion-design.md`

***

## 1. 文档角色与使用方式

这份文档只负责三件事：

1. **定义范围**：我们到底做哪些市场、哪些维度，不做什么。
2. **定义边界**：哪些属于顶层设计、哪些属于运行时 contract、哪些属于专项补充设计。
3. **冻结口径**：每个市场 × 每个维度，主选什么底层技术栈、备选什么、哪些明确是 gap / partial / 条件性适用。

这份 PRD **不负责**：

- 展开每个 JSON / Markdown artifact 的字段 contract
- 详细描述 packet builder / child master 的读取细则
- 展开 D16 / D17 的 provider route、页面路径、请求头与专题 unresolved item

这些分别下沉到：

- **execution artifact contract 文档**：运行时文件、字段、读取边界
- **D16 / D17 专项补充设计文档**：source family、provider 组合、phase 1 落地路径、治理边界

一句话：

> **PRD 是总法；contract 文档是运行时法律条文；D16 / D17 文档是专项设计说明书。**

***

## 2. 产品目标与范围

### 2.1 本 PRD 要解决的问题

本 PRD 的目标不是继续做候选调研，而是把我们后续要实现的多市场数据底座正式冻结下来，作为：

- `finance-data-collector` 的实现输入
- `invest-analysis` 多大师分析链路的数据输入规范
- 后续 adapter / builder / packet / report 设计的总边界

它要回答的核心问题有五个：

1. 我们分析哪些市场？
2. 我们采用怎样的维度体系？
3. 每个维度的主栈 / 备选栈是什么？
4. 运行时产物总体应该长成什么样？
5. 哪些能力是已冻结、哪些是条件性适用、哪些仍然是显式 gap？

### 2.2 冻结市场范围

本轮固定为以下五类市场：

1. **A 股**
2. **港股**
3. **美股**
4. **大宗商品期货**
5. **大宗商品现货**

### 2.3 当前明确排除范围

- 基金（单独体系，不在本轮主范围）
- 债券
- Crypto
- Forex（不作为单独目标市场）
- 订单执行 / 组合交易 / 回测系统
- 大而全宏观数据库工程

### 2.4 D16 / D17 的位置

新增 `D16 / D17` 后，phase 1 不只是“顺带观察”目标市场之外的全球上下文，而是正式建设两层：

- **D16**：外部宏观 / 地缘 / 宏观发布 / 政策冲击的解释上下文层
- **D17**：全球市场联动 / global regime / factor board

这不等于把“全球所有资产”都纳入主目标市场，而是把：

- 外部冲击解释
- 全球 cross-asset 因子板

正式变成分析底座的一部分。

***

## 3. 系统分层

本版不再把所有对象都塞进“分析维度”。后续实现、schema、builder、packet 必须按以下四层理解：

### 3.1 基础标识与路由层

服务定位、归一化、join、provider 替换与 fallback，不直接给大师做判断。

包括：

- `canonical_id`
- 统一 `symbol`
- `display_name`
- provider symbol mapping
- market / exchange / asset\_type / currency / calendar
- benchmark / index binding / 可转债映射 / 板块锚点
- source priority / fallback strategy / coverage flags

**冻结原则**：

- phase 1 引入共享 `shared_canonical_identity_registry` 作为单一真源（`instrument registry` 仅保留为解释性别称，不再单独立项）
- 全系统默认按 `canonical_id` 连接
- `request.json` / `shared_snapshot.json` / `rule_packet.json` 可以继续保留 `ticker` 作为兼容输入柄或展示字段，但内部 route / join 主键必须是 `canonical_id`
- provider 原始 symbol 不再充当系统主键

### 3.2 大师分析维度层

这是给各类 analyst / master 消费的正式维度层。

### 3.3 运行时交付层

这是 `finance-data-collector → invest-analysis` 的 execution handoff 层，主语包括：

- `request.json`
- `artifact_index.json`
- `shared_snapshot.json`
- `dimensions/*`
- `masters/<master_id>/rule_packet.json`

### 3.4 synthesis / reporting 层

包括：

- 最终汇总报告
- 研究结论
- 技术指标与量化派生特征
- 本地综合分析结果

这些对象不能反向污染基础维度矩阵。

***

## 4. 大师分析维度体系（冻结版）

| 维度编号 | 维度名称                              | 说明                                                                                                                    |
| ---- | --------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| D1   | 实时行情 / 快照                         | 实时价格、涨跌幅、成交量、基础盘口快照                                                                                                   |
| D2   | 历史 K 线 / 分时                       | 日线、周线、月线、分钟线、分时序列                                                                                                     |
| D3   | 基本面 / 发行人信息                       | 公司画像、财报、基本资料；商品市场多为不适用                                                                                                |
| D4   | 估值 / 财务比率                         | PE/PB/ROE/成长/现金流等                                                                                                     |
| D5   | 行业 / 板块 / 概念                      | 行业归属、概念、主题板块；部分市场弱适用                                                                                                  |
| D6   | 资金流                               | 主力资金、板块资金、大单流向等                                                                                                       |
| D7   | 交易席位 / 北向 / 两融 / 龙虎榜 / 增减持 / 质押   | 强中国市场特征维度，部分子项仅 A 股阶段一冻结                                                                                              |
| D8   | 市场情绪 / 热度                         | 涨跌停、连板、热度、情绪指标                                                                                                        |
| D9   | 新闻 / 公告 / 事件                      | 新闻、公告、事件流                                                                                                             |
| D10  | 研报 / 机构评级 / 盈利预测                  | 研究报告、机构评级、盈利预测                                                                                                        |
| D11  | 社交 / 新闻情绪                         | Reddit / X / News 等情绪信号                                                                                               |
| D12  | 事件与制度元数据                          | 股票侧偏分红/拆股/财报日历；期货侧偏合约规格/换月/交割                                                                                         |
| D13  | 商品专项                              | 库存、基差、仓单、交割等商品专属维度                                                                                                    |
| D14  | 目标市场内部指数 / 基准 / 市场宽度              | 目标市场自身 benchmark / breadth / regime 观察                                                                                |
| D15  | 可转债联动 / 转债情绪代理                    | 条件性维度，仅对存在可转债映射的股票适用；无映射时必须标记 `not_applicable`，不得按 missing / 抓取失败处理                                                   |
| D16  | 外部宏观 / 地缘 / 宏观发布 / 政策冲击           | 目标市场之外、但会显著影响风险偏好与定价的外部事件与解释上下文                                                                                       |
| D17  | 全球市场联动 / 全球 regime / factor board | phase 1 至少覆盖 8 个 block：equities / index futures / vol / fx / rates / commodities / ETF flows / relative-value factors |

冻结纪律：

- 技术指标、量化衍生特征、结构化研究报告不进入本轮基础数据维度矩阵
- D14 只服务目标市场内部基准，不承载全球联动
- D16 不并入 D9
- D17 不并入 D14

***

## 5. 技术栈冻结方法

### 5.1 选型原则

1. **底层优先**：优先冻结库 / SDK / API 家族，而不是包装项目。
2. **Python 优先**：同等条件下，优先 Python 主路径。
3. **官方优先但不迷信**：官方数据家族优先用于稳定主腿，但不能忽视实际可用的公开路线。
4. **公开证据优先**：优先采用已被 repo / 脚本 / README / 研究材料证明存在的能力。
5. **项目源保留**：项目源保留为证据链、参考实现与回溯入口。
6. **Gap 明写**：没有可靠路径就显式写 `无`，不做伪支持。
7. **风险显式化**：包免费 ≠ 数据可稳定商用。
8. **条件性维度单列**：如 D15，不得伪装成普适维度。
9. **运行时优先服务分析链路**：落盘优先考虑 packet / snapshot / LLM 消费，而不是列式数仓美感。

### 5.2 引入等级定义

| 等级 | 含义                              |
| -- | ------------------------------- |
| P0 | Python 主选库 / 主选 SDK / 主选 API 家族 |
| P1 | Python 备选库 / 备选 API 家族          |
| X  | 非 Python 的高价值补充技术栈              |
| S  | 账号型 service / 官方服务依赖            |
| R  | workflow / reference / 参考实现层    |
| G  | 当前显式缺口                          |

### 5.3 风险标签解释

| 标签                           | 含义                        |
| ---------------------------- | ------------------------- |
| `free`                       | 包本身免费，但不自动代表底层数据授权免费或可商用  |
| `freemium`                   | 有免费档，但生产可用能力依赖付费升级        |
| `service-account required`   | 必须依赖 API key 或服务账号        |
| `terminal-licensed`          | 依赖本地终端授权 / 动态库 / 正式账户     |
| `unofficial-public-api risk` | 主要来自公开网页、非官方接口或拼装链        |
| `personal-use-only`          | 更接近个人使用条款，不应默认当商业底座       |
| `non-commercial-only`        | 有明确非商用边界                  |
| `research-only`              | 偏学习 / 研究用途，不宜直接当生产底座      |
| `quota-limited`              | 存在明确配额 / 限流语义             |
| `server-side-required`       | 需服务端运行环境                  |
| `build-required`             | 需要我们自己建设与维护               |
| `terms-review-required`      | 技术可接，但正式生产启用前必须过条款 / 授权审查 |

***

## 6. 主冻结技术栈总表（v2 主文件视角）

> 这张表只保留主 PRD 真正需要的“底层主讨论池”。更细的 provider route、D16 / D17 source family 组合、artifact 细节，下沉到专项补充与 contract 文档。

| 技术栈对象                                                   | 语言 / 形态                            | 主要适用市场                  | 主要适用维度                                        | 引入等级 | Access / License Audit                                          | 角色定位                             |
| ------------------------------------------------------- | ---------------------------------- | ----------------------- | --------------------------------------------- | ---- | --------------------------------------------------------------- | -------------------------------- |
| `akshare`                                               | Python 库                           | A 股为主；港股 / 期货 / 商品按维度补位 | A 股 D1-D8、D12、D14、D15；D17 部分                  | P0   | `free` + `unofficial-public-api risk`                           | A 股主骨架 + D17 补强腿                 |
| `adata`                                                 | Python 库                           | A 股                     | D1、D2、D5、D6、D7、D8                             | P0   | `free` + `unofficial-public-api risk`                           | A 股交易 / 板块 / 情绪主骨架               |
| `efinance`                                              | Python 库                           | A 股 / 港股 / 美股 / 国内期货    | D1、D2、D14、D15、D17 部分                          | P1   | `free` + `unofficial-public-api risk` + `non-commercial-only`   | 跨市场 Python fallback              |
| `yfinance`                                              | Python 库                           | 美股 / 全球 ticker          | 美股 D1-D5、D9、D10、D12、D14；D17 部分                | P0   | `free` + `unofficial-public-api risk` + `personal-use-only`     | 美股主骨架 + D17 global ticker 主腿     |
| FRED CSV / `pandas-datareader.fred`                     | 官方数据家族 / Python reader             | 全市场（全球因子）               | D17 rates / dollar proxy                      | P0   | `free`                                                          | D17 rates 官方主腿                   |
| `fredapi`                                               | Python 库                           | 全市场（全球因子）               | D17 rates backup / revisions                  | P1   | `free` + `service-account required`                             | FRED 增强层                         |
| `FinanceDataReader`                                     | Python 库                           | 全市场（全球因子补位）             | D17 equities / VIX / commodities / rates 候选补位 | P1   | `free` + `unofficial-public-api risk` + `research-only`         | D17 backup / research-only       |
| `thsdk`                                                 | Python SDK + 本地动态库                 | A 股 / 港股 / 美股 / 期货      | D1、D2、D9、D12 部分                               | S    | `terminal-licensed` + `service-account required`                | 终端型补位能力                          |
| `stock-sdk`                                             | JS / TS SDK                        | A 股 / 港股 / 美股 / 期货      | D1、D2、D12、D13、D17 部分                          | X    | `free` + `unofficial-public-api risk`                           | 高价值非 Python 补充栈                  |
| `yahoo-finance2`                                        | JS / TS package                    | 美股 / 全球 ticker          | 对应 Yahoo 路线补位                                 | X    | `free` + `unofficial-public-api risk` + `server-side-required`  | 美股非 Python 补充栈                   |
| 东方财富官方 MX Skills（`mx-data` / `mx-search` / `mx-xuangu`） | 官方服务依赖                             | A 股优先                   | D3-D5、D9、D10、D14、D15、D16 部分                   | S    | `service-account required` + `quota-limited`                    | A 股官方增强层                         |
| `Jin10 public-only` 宏观 / 事件接口族                          | Web / API 家族                       | 全市场（外部上下文）              | D16                                           | P1   | `free` + `unofficial-public-api risk`                           | D16 结构化主腿                        |
| `Jin10 DataCenter ETF` 公共接口族                            | Web / API 家族                       | 全市场（全球因子）               | D17 ETF flows                                 | P1   | `free` + `unofficial-public-api risk` + `terms-review-required` | D17 ETF flow 主腿                  |
| TradingEconomics commodity 页面抓取链                        | Web / HTML 抓取                      | 全市场（全球因子）               | D17 commodities / relative-value 部分           | P1   | `free` + `unofficial-public-api risk`                           | page-snapshot / QA / enhancement |
| 自建爬虫聚合                                                  | Python / 浏览器抓取链                    | 港股 / 商品 / 部分 A 股与美股舆情   | D11 优先，必要时补 D9                                | R    | `build-required` + `unofficial-public-api risk`                 | digest-first 舆情实现位               |
| 自建外部宏观事件聚合层                                             | Python / 浏览器抓取链                    | 全市场                     | D16                                           | R    | `build-required` + `unofficial-public-api risk`                 | D16 digest-first 补强层             |
| 自建全球 regime / factor 聚合层                                | Python / multi-provider aggregator | 全市场                     | D17                                           | R    | `build-required` + `unofficial-public-api risk`                 | D17 统一因子板实现位                     |
| Finnhub API + Adanos                                    | 外部 API / 服务组合                      | 美股优先                    | D8、D11                                        | X    | `freemium` + `service-account required` + `quota-limited`       | 美股情绪层主路线                         |

***

## 7. 各市场冻结矩阵

> 以下矩阵只列大师消费维度；编号已按最终版从 `D1` 顺序收口。

### 7.1 A 股

| 维度                         | 适用性              | 主选底层技术栈                                                                                            | 备选底层技术栈                                        | 说明                            |
| -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------- | ---------------------------------------------- | ----------------------------- |
| D1 实时行情 / 快照               | 适用               | `akshare`                                                                                          | `adata`                                        | `akshare` 主腿，`adata` backup   |
| D2 历史 K 线 / 分时             | 适用               | `akshare`                                                                                          | `adata`                                        | `stock_zh_a_hist` 证据较强        |
| D3 基本面 / 发行人信息             | 适用               | `akshare`                                                                                          | `mx-data` + `adata`                            | 财报 / 基本资料优先 Python 主路径        |
| D4 估值 / 财务比率               | 适用               | `akshare`                                                                                          | `mx-data` + 东财 / 亿牛 / 新浪 / 天天基金公开接口组合          | 默认优先直取上游接口                    |
| D5 行业 / 板块 / 概念            | 适用               | `adata`                                                                                            | `akshare` + `mx-xuangu`                        | `adata` 板块 / 概念证据更强           |
| D6 资金流                     | 适用               | `adata`                                                                                            | `akshare` + `mx-data`                          | `adata` 主腿更稳                  |
| D7 市场结构类                   | 适用               | `akshare` + `adata`                                                                                | `mx-data` + `thsdk`                            | 覆盖两融、龙虎榜、股东变动 / 质押等           |
| D8 市场情绪 / 热度               | 适用               | `adata`                                                                                            | `akshare` + `mx-data`                          | 热度 / 宽度 / 连板等                 |
| D9 新闻 / 公告 / 事件            | 适用               | `mx-search`                                                                                        | `mx-data` + `thsdk`                            | A 股中文金融语义场景优先官方搜索             |
| D10 研报 / 评级 / 预测           | 适用               | `mx-search` + 东财 / 亿牛 / 新浪 / 天天基金公开接口组合                                                            | `mx-data`                                      | 研报与机构观点优先搜索 + 公开接口组合          |
| D11 社交 / 新闻情绪              | 适用（digest-first） | `自建爬虫聚合`                                                                                           | `mx-search` + `D9` 事件链接                        | topic-first + LLM digest      |
| D12 事件与制度元数据               | 适用但阶段一部分冻结       | `akshare`                                                                                          | `mx-search` + `thsdk`                          | 只冻结有直接证据的子能力                  |
| D13 商品专项                   | 不适用              | `无`                                                                                                | `无`                                            | A 股不适用                        |
| D14 内部 benchmark / breadth | 适用               | `akshare`                                                                                          | `mx-data` + `efinance`                         | 只负责 A 股内部 benchmark / breadth |
| D15 可转债联动                  | 适用（条件性维度）        | `akshare`                                                                                          | `mx-data` + `efinance`                         | 仅对有转债映射的股票适用                  |
| D16 外部冲击解释层                | 适用               | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）`                                                            | `mx-search` + `web 搜索 / 媒体抓取`                  | 不并入 D9                        |
| D17 全球因子板                  | 适用               | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `efinance` + `stock-sdk` | 不并入 D14                       |

### 7.2 港股

| 维度                         | 适用性              | 主选底层技术栈                                                                                            | 备选底层技术栈                                         | 说明                    |
| -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------- | ----------------------------------------------- | --------------------- |
| D1 实时行情 / 快照               | 适用               | `efinance`                                                                                         | `mx-data`（候选） + `thsdk`                         | Python 路线优先           |
| D2 历史 K 线 / 分时             | 适用               | `efinance`                                                                                         | `stock-sdk`                                     | Python 优先，非 Python 保留 |
| D3 基本面 / 发行人信息             | 适用               | `yfinance`（候选）                                                                                     | `mx-data`（候选）                                   | 当前按候选理解               |
| D4 估值 / 财务比率               | 适用               | `yfinance`（候选）                                                                                     | `mx-data`（候选）                                   | 当前按候选理解               |
| D5 行业 / 板块 / 概念            | 适用（部分支持）         | `akshare`                                                                                          | `mx-xuangu`（候选）                                 | 行业 / 港股样本板块有证据，概念体系仍弱 |
| D6 资金流                     | 适用（港股通口径）        | `akshare`                                                                                          | `无`                                             | 更偏南向 / 港股通口径          |
| D7 市场结构类                   | 适用（港股通制度维度）      | `akshare`                                                                                          | `无`                                             | 主要是港股通制度维度，不等于 A 股全套  |
| D8 市场情绪 / 热度               | 适用（部分支持）         | `akshare`                                                                                          | `mx-data`（候选）                                   | 港股人气榜 / 趋势可用          |
| D9 新闻 / 公告 / 事件            | 适用               | `mx-search`                                                                                        | `thsdk`                                         | 官方搜索优先                |
| D10 研报 / 评级 / 预测           | 适用               | `mx-search`（候选）                                                                                    | `yfinance`（候选）                                  | 两边当前都按候选理解            |
| D11 社交 / 新闻情绪              | 适用（digest-first） | `自建爬虫聚合`                                                                                           | `mx-search` + `D9` 事件链接                         | 先做 digest，不强冻情绪分数     |
| D12 事件与制度元数据               | 适用但阶段一不冻结        | `yfinance`（候选）                                                                                     | `mx-search`（候选）                                 | 暂不承诺全覆盖               |
| D13 商品专项                   | 不适用              | `无`                                                                                                | `无`                                             | 港股不适用                 |
| D14 内部 benchmark / breadth | 适用               | `yfinance`                                                                                         | `akshare` + `mx-data`（候选）                       | 只负责港股内部 benchmark     |
| D15 可转债联动                  | 适用但阶段一不冻结        | `无`                                                                                                | `无`                                             | 当前无已审计主路径             |
| D16 外部冲击解释层                | 适用               | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）`                                                            | `mx-search` + `web 搜索 / 媒体抓取`                   | 港股对全球流动性与外部事件更敏感      |
| D17 全球因子板                  | 适用               | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `stock-sdk` + `thsdk`（候选） | 完整全球因子板               |

### 7.3 美股

| 维度                         | 适用性              | 主选底层技术栈                                                                                            | 备选底层技术栈                                              | 说明                          |
| -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------- | ---------------------------------------------------- | --------------------------- |
| D1 实时行情 / 快照               | 适用               | `yfinance`                                                                                         | `yahoo-finance2`                                     | Yahoo 体系最自然                 |
| D2 历史 K 线 / 分时             | 适用               | `yfinance`                                                                                         | `stock-sdk`                                          | Python 优先                   |
| D3 基本面 / 发行人信息             | 适用               | `yfinance`                                                                                         | `yahoo-finance2`                                     | issuer info 优先 Yahoo        |
| D4 估值 / 财务比率               | 适用               | `yfinance`                                                                                         | `yahoo-finance2`                                     | 当前最合理主路径                    |
| D5 行业 / 板块 / 概念            | 适用               | `yfinance`                                                                                         | `yahoo-finance2`                                     | sector / industry 先走 Yahoo  |
| D6 资金流                     | 适用但阶段一不冻结        | `无`                                                                                                | `无`                                                  | 当前未冻结主路径                    |
| D7 市场结构类                   | 不适用              | `无`                                                                                                | `无`                                                  | 中国市场特征维度，不适用于美股             |
| D8 市场情绪 / 热度               | 适用               | Finnhub API + Adanos                                                                               | `无`                                                  | OpenStock 路线证据最明确           |
| D9 新闻 / 公告 / 事件            | 适用               | `yfinance`                                                                                         | `mx-search`                                          | Yahoo news 主腿               |
| D10 研报 / 评级 / 预测           | 适用               | `yfinance`                                                                                         | `yahoo-finance2` + `mx-search`（候选）                   | Yahoo 路线优先                  |
| D11 社交 / 新闻情绪              | 适用（digest-first） | Finnhub API + Adanos                                                                               | `无`                                                  | 美股情绪主路线                     |
| D12 事件与制度元数据               | 适用               | `yfinance`                                                                                         | `yahoo-finance2`                                     | 分红 / 拆股 / earnings calendar |
| D13 商品专项                   | 不适用              | `无`                                                                                                | `无`                                                  | 美股不适用                       |
| D14 内部 benchmark / breadth | 适用               | `yfinance`                                                                                         | `yahoo-finance2`                                     | 只负责美股内部 benchmark           |
| D15 可转债联动                  | 适用但阶段一不冻结        | `无`                                                                                                | `无`                                                  | 当前无已审计主路径                   |
| D16 外部冲击解释层                | 适用               | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）`                                                            | `yfinance` + `mx-search`（候选）                         | 美联储 / CPI / 非农 / 地缘等解释层     |
| D17 全球因子板                  | 适用               | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `yahoo-finance2` + `stock-sdk` | 完整全球因子板                     |

### 7.4 大宗商品期货

| 维度                         | 适用性              | 主选底层技术栈                                                                                            | 备选底层技术栈                                         | 说明                    |
| -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------- | ----------------------------------------------- | --------------------- |
| D1 实时行情 / 快照               | 适用               | `thsdk`                                                                                            | `efinance`                                      | 盘口 / 实时性更偏终端能力        |
| D2 历史 K 线 / 分时             | 适用               | `thsdk`                                                                                            | `efinance`                                      | 期货时间序列先走 Python 路线    |
| D3 基本面 / 发行人信息             | 不适用              | `无`                                                                                                | `无`                                             | 商品期货不按股票基本面处理         |
| D4 估值 / 财务比率               | 不适用              | `无`                                                                                                | `无`                                             | 不适用股票估值体系             |
| D5 行业 / 板块 / 概念            | 不适用 / 阶段一不冻结     | `无`                                                                                                | `无`                                             | 暂不冻结                  |
| D6 资金流                     | 适用但阶段一不冻结        | `无`                                                                                                | `无`                                             | 当前未冻结主路径              |
| D7 市场结构类                   | 不适用              | `无`                                                                                                | `无`                                             | 中国股市特征维度，不适用          |
| D8 市场情绪 / 热度               | 适用但阶段一不冻结        | `无`                                                                                                | `无`                                             | 当前不冻结独立方案             |
| D9 新闻 / 公告 / 事件            | 适用               | `thsdk`（通用 news 候选）                                                                                | `无`                                             | 当前更接近资讯候选，而非已闭环新闻主路径  |
| D10 研报 / 评级 / 预测           | 不适用 / 阶段一不冻结     | `无`                                                                                                | `无`                                             | 暂不冻结                  |
| D11 社交 / 新闻情绪              | 适用（digest-first） | `自建爬虫聚合`                                                                                           | `D9` 事件链接 + 行业站点抓取                              | 先沉淀 topic 与叙事         |
| D12 事件与制度元数据               | 适用               | `thsdk`（部分合约基础信息候选）                                                                                | `stock-sdk`（交易日历 / 库存类补位）                       | 不把全套规格 / 换月 / 交割视为已闭环 |
| D13 商品专项                   | 适用               | `stock-sdk`                                                                                        | `无`                                             | 当前公开证据在库存类商品专项更明确     |
| D14 内部 benchmark / breadth | 适用但阶段一不冻结        | `无`                                                                                                | `无`                                             | 当前没有已审计主路径            |
| D15 可转债联动                  | 不适用              | `无`                                                                                                | `无`                                             | 商品期货不适用               |
| D16 外部冲击解释层                | 适用               | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）`                                                            | `thsdk`（通用 news 候选）                             | 地缘、宏观、全球风险事件影响显著      |
| D17 全球因子板                  | 适用               | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `stock-sdk` + `thsdk`（候选） | 完整全球因子板               |

### 7.5 大宗商品现货

> 这是本 PRD 必须保留的**显式 Gap 市场**。当前冻结结论不是“以后不做”，而是“阶段一没有可靠、可公开证据支撑、又能被明确写成主选 / 备选的真现货主路径”。

| 维度                         | 适用性              | 主选底层技术栈                                                                                            | 备选底层技术栈                           | 说明                      |
| -------------------------- | ---------------- | -------------------------------------------------------------------------------------------------- | --------------------------------- | ----------------------- |
| D1 实时行情 / 快照               | 适用但阶段一不冻结        | `无`                                                                                                | `无`                               | 当前不冻结真现货行情路径            |
| D2 历史 K 线 / 分时             | 适用但阶段一不冻结        | `无`                                                                                                | `无`                               | 当前不冻结真现货时间序列路径          |
| D3 基本面 / 发行人信息             | 不适用              | `无`                                                                                                | `无`                               | 商品现货不适用股票基本面            |
| D4 估值 / 财务比率               | 不适用              | `无`                                                                                                | `无`                               | 商品现货不适用股票估值体系           |
| D5 行业 / 板块 / 概念            | 不适用              | `无`                                                                                                | `无`                               | 不按股票板块体系处理              |
| D6 资金流                     | 不适用 / 阶段一不冻结     | `无`                                                                                                | `无`                               | 当前不冻结现货资金流              |
| D7 市场结构类                   | 不适用              | `无`                                                                                                | `无`                               | 不适用                     |
| D8 市场情绪 / 热度               | 适用但阶段一不冻结        | `无`                                                                                                | `无`                               | 暂不冻结                    |
| D9 新闻 / 公告 / 事件            | 适用但阶段一不冻结        | `无`                                                                                                | `无`                               | 当前没有已审计主路径              |
| D10 研报 / 评级 / 预测           | 不适用 / 阶段一不冻结     | `无`                                                                                                | `无`                               | 暂不冻结                    |
| D11 社交 / 新闻情绪              | 适用（digest-first） | `自建爬虫聚合`                                                                                           | `D9` 事件链接 + 行业站点抓取                | 先保留 digest 设计位          |
| D12 事件与制度元数据               | 适用但阶段一不冻结        | `无`                                                                                                | `无`                               | 当前不冻结现货制度元数据            |
| D13 商品专项                   | 适用但阶段一不冻结        | `无`                                                                                                | `无`                               | 当前不冻结真现货库存 / 基差 / 仓单主路径 |
| D14 内部 benchmark / breadth | 适用但阶段一不冻结        | `无`                                                                                                | `无`                               | 当前无可靠统一 provider        |
| D15 可转债联动                  | 不适用              | `无`                                                                                                | `无`                               | 商品现货不适用                 |
| D16 外部冲击解释层                | 适用               | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）`                                                            | `无`                               | 外部冲击仍然适用                |
| D17 全球因子板                  | 适用               | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer）` | `FinanceDataReader` + `stock-sdk` | 即使真现货主路径未冻结，仍应消费全球因子板   |

***

## 8. 运行时交付原则（主 PRD 只冻结高杠杆边界）

### 8.1 execution form

phase 1 的 canonical execution form = **JSON / Markdown**。

原则：

- 结构化维度优先 JSON
- 文本密集、适合 LLM 直接消费的维度优先 Markdown
- `Parquet` 等列式格式不作为 phase 1 canonical handoff

### 8.2 运行时主对象的分工

- `request.json`：run 输入定义
- `artifact_index.json`：发现层 / 编排层索引
- `shared_snapshot.json`：共享分析视图
- `dimensions/*`：分维度 execution artifact
- `rule_packet.json`：child master 的直接喂数文件

### 8.3 identity 单一真源

phase 1 必须采用共享 `shared_canonical_identity_registry` 作为单一真源：

- 全系统默认按 `canonical_id` join
- `request.json` 的 `tickers`、`shared_snapshot.json` 的 `metadata.ticker / coverage.ticker`、`rule_packet.json` 的 `ticker` 都只保留兼容输入柄 / 展示语义，不得回退为内部主键
- artifact 侧只保留最小 identity 片段
- provider symbol mapping 不应散落到各维度 artifact

### 8.4 child 读取边界

顶层冻结口径只有一句：

> **child master 默认应吃 packet；需要原始维度 evidence 时，只能读取被显式列入 allowlist 的 artifact。**

具体字段和读取规则，下沉到 execution artifact contract 文档。

### 8.5 D11 / D16 / D17 的运行时定位

- **D11**：topic-first + crawler source + LLM digest
- **D16**：Markdown 主文 + **phase 1 标准运行默认产出的 sidecar 索引** 的 digest-first 外部冲击解释层
- **D17**：结构化 global regime / factor board 主文件

具体 artifact 文件、字段、skeleton 与 sidecar 下沉到配套文档，不在 PRD 层再缠细节。

***

## 9. 实施要求与对外声明

### 9.1 实现要求

后续实现至少满足：

- 优先写出可直接运行的 Python 采集脚本
- 默认直取上游接口口径；除非明确标记 `derived_locally`，不要在采集层伪造字段
- 不把项目源当成运行时硬依赖
- 跨维度 join、artifact 链接与 packet builder 默认按 `canonical_id` 连接
- D11 先做 topic-first digest，不把局部规则系统写得过死

### 9.2 对外声明要求

最终产品不得说“全市场全维度已支持”，必须按以下口径对外声明：

- 已支持
- 条件性适用
- 部分支持
- 不适用
- 当前无（Gap）

### 9.3 项目源使用要求

项目源必须作为：

- 证据链
- 参考实现
- 字段映射参考
- 边界 / fallback 参考
- 二次调研入口

但不得继续把项目源名字误写成主冻结技术栈对象。

***

## 10. 风险、显式 Gap 与默认处理语义

### 10.1 风险提示

下列风险必须写进后续实现说明：

- `akshare` 在 A 股最强，但多市场 / 商品维度仍需专项补证
- `adata` 很强，但不应夸大为全市场统一骨架
- `efinance` 存在限流 / cookie / IP 风控风险
- `yfinance` / Yahoo 路线适合美股与全球 ticker，但不覆盖中国市场特有投研维度
- 官方 MX Skills 很强，但仍依赖 key、配额、服务形态
- `thsdk` 依赖终端、授权和本地环境
- `stock-sdk` / `yahoo-finance2` 是非 Python 补充栈，不是 Python 主落地路径
- `FinanceDataReader` 当前只应视为 D17 backup / research-only
- TradingEconomics 页面抓取只适合作为 snapshot / QA / enhancement
- D15 是条件性维度：没有可转债映射的股票必须标记为 `not_applicable`，不得误写成 missing / 抓取失败
- 大宗商品现货仍是显式 gap

### 10.2 D16 / D17 unresolved item 默认处理语义

后续实现说明不能只写“有风险”，而必须显式写默认处理：

- `默认启用`：可进入 phase 1 正式主链
- `默认 partial`：能力可用，但不能包装成稳定全量覆盖
- `默认降级`：只保留 snapshot / QA / enhancement，不作为主 history / 主行情链
- `治理后才能启用`：技术上可通，但正式生产启用前必须先过条款 / 授权 / 治理审查

当前至少明确：

- `exact DXY history = 默认 partial`
- `VIX backup = 默认 partial`
- `Jin10 ETF flows = 治理后才能启用`
- `WTI / NatGas history = 默认 partial 或默认降级`
- `D15 applicability = 先判 applicability，再判 coverage；无转债映射 = not_applicable，阶段未冻结 / 数据未拿到 ≠ not_applicable`

***

## 11. 验收标准

本 PRD 通过的标准如下：

1. 五个冻结市场全部覆盖。
2. 结构分层清楚写明：基础标识与路由层、维度层、运行时交付层、synthesis 层边界明确。
3. 维度矩阵按最终版从 `D1` 顺序编号，不保留中间态编号痕迹。
4. 每个市场的每个维度都明确标记适用性。
5. 每个“适用”或“条件性适用”的维度都明确写出主选栈、备选栈与说明。
6. 主冻结对象以库 / SDK / API 家族 / 官方增强层为主，而不是项目名。
7. 原始项目源未丢，并保留了映射关系。
8. Python 优先、非 Python 保留、默认接口直取的策略清楚写明。
9. 大宗商品现货 gap 被显式保留，没有伪装成已支持。
10. 条件性维度的触发条件已写清楚（如 D15），且无映射时必须标记 `not_applicable`。
11. D16 / D17 与 D9 / D14 的边界清楚写明。
12. D17 已在主 PRD 层明确为完整全球因子板，phase 1 至少覆盖 equities / index futures / vol / fx / rates / commodities / ETF flows / relative-value factors 8 个 block。
13. 已明确共享 canonical identity registry 的单一真源策略。
14. 已明确运行时交付主语：request / artifact index / shared snapshot / dimensions / rule packet。
15. 已明确 D11 / D16 / D17 在运行时的正式定位。
16. 已明确 D16 / D17 unresolved item 的默认处理语义。

***

## 12. 配套文档引用

### 12.1 execution artifact contract（v2）

`docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`

负责：

- 运行时文件命名与目录
- shared registry / request / artifact index / shared snapshot / rule packet contract
- 各维度主文件与 sidecar 的字段 / block / skeleton
- child 读取边界与 allowlist 纪律

### 12.2 D16 / D17 专项补充设计（v2）

`docs/2026-04-18-d16-d17-supplement-design-v2.md`

负责：

- D16 的 source family、route、artifact strategy、raw / dataset 组织
- D17 的主骨架、各子块 source 设计、provider governance、activation policy、unresolved item

***

## 附录 A：项目源映射表

| 项目源                                   | 链接                                                                         | 主要映射到底层技术栈                            | 在本 PRD 中的角色            |
| ------------------------------------- | -------------------------------------------------------------------------- | ------------------------------------- | ---------------------- |
| `1nchaos/adata`                       | <https://github.com/1nchaos/adata>                                         | `adata`                               | A 股主 Python 库证据源       |
| `Micro-sheep/efinance`                | <https://github.com/Micro-sheep/efinance>                                  | `efinance` + 东财公开接口家族                 | Python fallback 证据源    |
| `axiaoxin-com/investool`              | <https://github.com/axiaoxin-com/investool>                                | 东财 / 亿牛 / 新浪 / 天天基金公开接口组合             | A 股估值 / 评级 / 预测口径证据源   |
| `chengzuopeng/stock-sdk`              | <https://github.com/chengzuopeng/stock-sdk>                                | `stock-sdk`                           | 非 Python 跨市场补充栈证据源     |
| `zsrl/pywencai`                       | <https://github.com/zsrl/pywencai>                                         | 问财网页接口链路                              | 历史候选与问句式筛选证据源          |
| `China Stock Analysis`                | <https://skills.sh/sugarforever/01coder-agent-skills/china-stock-analysis> | `akshare` + 本地 Python 分析脚本            | `akshare` 强证据源         |
| `AkShare Stock`                       | <https://skills.sh/molezzz/openclaw-stock-skill/akshare-stock>             | `akshare`                             | `akshare` adapter 型证据源 |
| `stock-checker` / Yahoo Finance Skill | <https://skills.sh/gracefullight/stock-checker/yahoo-finance>              | `yfinance` / `yahoo-finance2`         | Yahoo 路线双证据源           |
| `US Stock Analysis`                   | <https://skills.sh/tradermonty/claude-trading-skills/us-stock-analysis>    | Yahoo 路线 + synthesis workflow         | 美股研究参考实现               |
| THS Advanced Analysis Skill           | <https://llmbase.ai/openclaw/ths-advanced-analysis/>                       | `thsdk`                               | 终端 / 账号型服务证据源          |
| 东方财富官方 MX Skills                      | <https://llmbase.ai/openclaw/eastmoney-tools/>                             | `mx-data` / `mx-search` / `mx-xuangu` | 官方增强层证据源               |
| `OpenStock`                           | <https://github.com/Open-Dev-Society/OpenStock>                            | Finnhub API + Adanos + TradingView    | 美股情绪层证据源               |

***

## 一句话收口

> **这份 PRD v2 冻结的是：我们要分析什么、按什么维度分析、每个维度的主栈和边界是什么，以及这些能力如何以清晰分层进入后续运行时 contract 与专项设计，而不是继续把所有补丁缝在一份文档里。**

