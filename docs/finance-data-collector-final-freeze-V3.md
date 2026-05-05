# finance-data-collector 最终冻结设计 V3

- 文档状态：Draft V3（17 维字段矩阵已完成回填，进入冲突复核阶段）
- 日期：2026-04-24
- 所属项目：`finance-data-collector`
- 文档定位：**对外可读的最终冻结设计稿**

***

## 1. 项目定位

`finance-data-collector` 不是一个泛泛的数据抓取脚本集合，也不是一个只会拉行情的临时工具。

它的定位是：

> **为多市场投资分析链路提供统一、可治理、可交付的数据底座，把原本分散在不同 provider、不同页面、不同格式里的市场信息，整理成可被分析系统直接消费的标准化 artifact。**

这个项目服务的不是“单次查一个数字”的轻查询场景，而是：

- 面向投资分析 / 多大师协作分析 / 研究型判断
- 面向结构化 + 半结构化 + digest-first 混合数据输入
- 面向真正可交付的运行时 handoff，而不是零散 notebook 输出

换句话说，这个项目最终要解决的问题不是“能不能拿到点数据”，而是：

1. **不同市场的数据能不能放进同一套治理框架里**
2. **不同维度的数据能不能按统一 contract 交给下游分析系统**
3. **结构化字段与 Markdown digest 能不能在一套 artifact 体系里共存**
4. **当数据来源复杂、部分字段需要本地派生时，系统能不能仍然保持边界清楚、口径一致、可审计**

***

## 2. 最终用户想实现的效果

最终用户要的不是一个“大杂烩数据库”，而是一个可以稳定服务分析任务的结果：

### 2.1 当用户给出一个目标时

例如：

- 一只 A 股股票
- 一只港股
- 一只美股
- 一个商品期货标的
- 一个大宗商品观察对象

系统应能围绕这个目标，在一次 run 中构建出：

- 目标标的的基础标识与路由信息
- 目标市场内部的关键维度数据
- 与目标有关的事件、新闻、研报、情绪、制度元数据
- 必要的外部宏观冲击上下文
- 必要的全球联动 / regime / factor board

### 2.2 当这些数据被交给下游分析系统时

下游分析系统拿到的不能是一堆散文件，而应该是：

- 有清晰入口的 request
- 有清晰发现索引的 artifact index
- 有共享视图的 shared snapshot
- 有分维度主文件的 dimensions artifacts
- 有直接喂给 child analyst 的 packet

### 2.3 最终体验应该接近什么样

理想状态下，最终用户获得的是这样一种能力：

> 给定一个目标标的和时间窗，系统能自动生成一套完整、边界清楚、可直接供分析链消费的数据包；分析者既能读取结构化字段，也能直接阅读 digest 文本，不需要自己在各个网站和各类接口之间来回跳转。

这意味着项目最终追求的是：

- **少手工拼接**
- **少信息散落**
- **少口径冲突**
- **多层数据统一治理**
- **可持续扩展到更多维度和更多市场**

***

## 3. 设计目标

本项目的最终设计目标可以收束成五条：

### 3.1 统一目标市场的数据视图

不管目标是 A 股、港股、美股还是商品，系统都应尽可能把它们纳入一套统一的分析视图，而不是每个市场各玩各的。

### 3.2 统一维度体系

系统必须把分析对象拆成一组长期稳定的维度，而不是每次根据 provider 的字段随意拼装。

### 3.3 统一 handoff contract

数据采集层的产出，必须能稳定交给下游分析层使用；不能每新增一个数据源，就让下游重新适配一遍。

### 3.4 统一字段治理纪律

对于每个字段，必须能说清：

- 这个字段是什么
- 它属于哪个维度
- 它是 provider 直出还是本地派生
- 它最终采用哪条技术栈
- 它最终落在哪个 route / function / 方法链上

### 3.5 允许现实复杂性，但不允许治理失控

真实世界的数据底座一定是多源、异构、带条件适用、带 partial / gap 的。

这不是问题。

真正的问题是：

- 不承认 partial
- 不承认 gap
- 不承认 local derived
- 不承认条件适用
- 试图把所有东西包装成“已全量支持”

本项目明确拒绝这种做法。

***

## 4. 设计原则

## 4.1 对外口径必须是最终口径

本文是最终冻结设计稿，不再讨论中间迭代版本，不再把历史中间稿当成对外说明框架。

## 4.2 字段级冻结必须以最终登记结果为准

顶层设计可以抽象，但真正落到字段级时，必须以已经冻结的字段级登记结果为准。

## 4.3 维度优先，provider 从属

先定义维度语义，再决定 provider 和 route；不能让 provider 的偶然字段结构反过来定义整个维度。

## 4.4 结构化与 digest-first 并存

这个系统不是纯 JSON 仓库。

有些维度天生适合结构化；有些维度天生适合 Markdown 主文 + sidecar 索引。

系统必须同时支持这两类 artifact，而不是强行统一成一种形态。

## 4.5 provider 直出与本地派生必须分开

凡是本地计算、本地聚合、本地 re-tag、本地 normalization 得出的字段，都必须如实承认，不能伪装成 provider 原生字段。

## 4.6 可适用、不适用、缺失、部分支持必须分开

- `applicable`
- `not_applicable`
- `missing`
- `partial`

这些语义必须严格区分，不能混着用。

## 4.7 宁可显式留空，也不允许错填

在串行回填 17 维字段矩阵时：

- 不允许一把梭整表导出
- 不允许为了快把字段抹平
- 不允许遗漏
- 不允许错位
- 不允许把一个字段的 route 套到整维度上

***

## 5. 市场范围

当前冻结的目标市场包括：

1. **A 股**
2. **港股**
3. **美股**
4. **大宗商品期货**
5. **大宗商品现货**

当前明确不纳入本轮主范围的包括：

- 基金
- 债券
- Crypto
- Forex（不作为独立目标市场）
- 交易执行 / 组合交易 / 回测系统

其中：

- 大宗商品现货仍然保留为**显式 gap / 条件性不足市场**
- 这不代表未来永不支持，只代表当前不能伪装成已经稳定收口
- **V3 仍定义多市场总体架构与 17 维体系；但当前实现冻结优先按 A 股 phase-1 已验证子树推进。** 港股 / 美股 / 商品相关设计继续保留在总体系内，不因本轮实现优先级而被删除
- **绑定补充：本轮“数据获取实现 / rebuild acceptance”只聚焦 A 股。** 港股 / 美股 / 商品在本轮允许保留本地硬编码、governance matrix、applicability shell、benchmark registry、canonical identity 映射等非抓取型预留，但不得因此被解释为“当前已进入 live-fetch 验收范围”。

***

## 6. 17 维分析体系（最终解释版）

下面的 17 维不是简单编号，而是整个数据底座的正式分析语义层。

| 维度  | 名称                                | 核心语义                                  | 应覆盖的内容 / 对下游的价值                                                   | 主 artifact 形态                    |
| --- | --------------------------------- | ------------------------------------- | ----------------------------------------------------------------- | -------------------------------- |
| D1  | 实时行情 / 快照                         | 目标在当前时点的即时交易状态                        | 最新价、涨跌幅、成交量、基础盘口、交易状态、快速快照类信息                                     | JSON 主                           |
| D2  | 历史 K 线 / 分时                       | 目标在时间序列上的价格与成交演化                      | 日线、周线、月线、分钟线、分时序列、窗口化 price history                               | JSON 主                           |
| D3  | 基本面 / 发行人信息                       | 目标主体本身是谁、做什么、处于什么基本面背景                | 公司画像、主营、行业、财报元数据、基础发行人资料；商品市场多不适用                                 | JSON 主                           |
| D4  | 估值 / 财务比率                         | 目标当前贵不贵、财务质量如何                        | PE、PB、ROE、成长、盈利能力、现金流质量、相关财务比率                                    | JSON 主                           |
| D5  | 行业 / 板块 / 概念                      | 目标处于什么行业 / 板块 / 主题叙事                  | 行业归属、概念归属、主题板块、同类对照、板块语义挂接                                        | JSON 主                           |
| D6  | 资金流                               | 钱在怎么流、谁在推动价格                          | 主力资金、板块资金、大单流向、资金偏好、结构性资金流字段                                      | JSON 主                           |
| D7  | 市场结构类                             | 反映市场制度与结构性参与者行为的特殊维度                  | 北向 / 南向、两融、龙虎榜、席位、股东增减持、质押、市场结构线索                                 | JSON 主                           |
| D8  | 市场情绪 / 热度                         | 目标市场内部热度和情绪状态                         | 热度排名、涨跌停 / 连板、市场宽度、情绪指标、热度衍生指标                                    | JSON 主                           |
| D9  | 新闻 / 公告 / 事件                      | 目标相关的正式信息流与事件流                        | 新闻、公告、事件、事件摘要、事件索引、可回链的 digest 结构                                 | Markdown 主 / digest-first        |
| D10 | 研报 / 机构评级 / 盈利预测                  | 机构世界如何看这个目标                           | 研报标题、机构、评级、目标价、盈利预测、预测修正、研报 digest                                | Markdown 主 / digest-first        |
| D11 | 社交 / 新闻情绪                         | 市场围绕这个目标在怎么讨论、站哪边、分歧有多大               | 社交媒体帖子、讨论区、评论区、话题聚类、立场、mention heat、情绪 digest                     | Markdown 主 / digest-first        |
| D12 | 事件与制度元数据                          | 与目标有关但不属于一般行情的制度 / 日历 / 行动信息          | 分红、拆股、财报日历、交易制度、合约规格、交割规则、换月等元数据                                  | JSON 主                           |
| D13 | 商品专项                              | 专为商品市场准备的特殊维度；当前 A 股 phase-1 不适用      | 库存、基差、仓单、交割、商品特有供需或制度数据；当前 A 股 phase-1 仅保留 applicability\_context | JSON 主（当前 A 股 phase-1 仅保留适用性上下文） |
| D14 | 目标市场内部指数 / 基准 / regime 观察         | 目标市场自身的 benchmark / style / regime 观察 | 目标市场内部指数、基准、风格对照、内部 regime 观察                                     | JSON 主                           |
| D15 | 可转债联动 / 转债情绪代理                    | 仅在存在转债映射时成立的条件性维度                     | 正股-转债映射、溢价率、转债快照、联动关系、转债情绪代理                                      | JSON 主（条件性维度）                    |
| D16 | 外部宏观 / 地缘 / 宏观发布 / 政策冲击           | 目标之外但会影响目标定价的外部解释层                    | 宏观快讯、宏观发布、政策信号、地缘风险、holiday / 时间上下文、解释性长文                         | Markdown 主 / digest-first        |
| D17 | 全球市场联动 / 全球 regime / factor board | 目标所处大环境中的全球 cross-asset 联动板           | 全球股指、股指期货、波动率、美元、利率、商品、ETF flows、relative-value factors           | JSON 主                           |

### 6.1 特别说明

#### D9 / D10 / D11 / D16

这些维度不是“结构化字段不重要”，而是：

- 主消费方式是 digest / narrative / context
- sidecar 负责索引、裁片、结构化辅助
- 主文件仍应以 Markdown 为主

#### D15

D15 是严格的条件性维度：

- 先判 `applicable` 还是 `not_applicable`
- 再判 `full / partial / missing`
- 无映射时，必须明确写 `not_applicable`

#### D16 与 D17

- D16 不并入 D9
- D17 不并入 D14
- 两者都不是附属栏，而是独立正式维度
- D16 的 sidecar 在 phase 1 标准运行中默认产出；只有调试 / 实验态才允许显式省略
- D17 的列表型条目默认继承最小 identity 片段：`canonical_id` / `symbol` / `display_name`

***

## 7. 系统总体架构

## 7.1 Layer 0：基础标识与路由层

这一层不直接给分析者做结论，但决定整套系统能不能稳定工作。

它负责：

- `canonical_id`
- 统一 symbol
- display name
- market / exchange / asset\_type / currency / calendar
- provider symbol mapping
- benchmark 绑定
- index binding
- 可转债映射
- source priority / fallback strategy / coverage flags

原则：

- 全系统默认按 `canonical_id` 连接
- `ticker` 可继续保留为兼容输入柄 / 展示字段，但不得回退为内部主键
- provider 原始 symbol 不充当系统主键
- 各维度 artifact 只保留最小 identity 片段

## 7.2 Layer 1：维度数据层

这一层就是 D1–D17 本体。

它是整个项目最核心的正式分析层，既包含结构化维度，也包含 digest-first 维度。

## 7.3 Layer 2：运行时交付层

这一层负责把维度数据整理成下游能稳定消费的 artifact。

主要对象包括：

- `shared_canonical_identity_registry.json`
- `request.json`
- `artifact_index.json`
- `shared_snapshot.json`
- `dimensions/*`
- `masters/<master_id>/rule_packet.json`

## 7.4 Layer 3：synthesis / reporting 层

这一层负责：

- 汇总报告
- 研究结论
- 最终观点表达
- 上层综合判断

纪律：

- synthesis 不能反向污染维度定义
- 维度层是输入，不是报告层的垃圾回收站

***

## 8. runtime artifact 与 handoff 设计

## 8.1 canonical execution form

phase 1 的 canonical execution form 冻结为：

- **JSON**
- **Markdown**

`Parquet` 等列式格式不作为本轮 canonical handoff。

## 8.2 运行时主语

### `shared_canonical_identity_registry.json`

共享 identity 真源。

### `request.json`

一次 run 的输入定义。

### `artifact_index.json`

发现层 / 编排层索引，不是 child 的主输入。

### `shared_snapshot.json`

共享分析视图，不是空索引。

### `dimensions/*.json` / `dimensions/*.md`

分维度主 artifact。

补充说明：D16 / D17 的具体建议文件名，沿用配套 contract / supplement 文档中的命名约定；V3 在此层只冻结 artifact 角色，不再重复展开 file-level 命名细节。

### `masters/<master_id>/rule_packet.json`

child analyst 默认先吃的直接喂数文件。

## 8.3 child 读取纪律

- child 默认先吃 packet
- 如需读原始维度 evidence，只能读显式 allowlist 中的 artifact
- 不允许把整个 `dimensions/` 目录当数据湖乱扫

***

## 9. 字段冻结治理规则

## 9.1 字段来源分类

每个字段都必须明确属于以下哪一类：

1. **provider-direct**
2. **local-derived**
3. **local-normalization**
4. **rendering / indexing-only**

## 9.2 字段矩阵保留列

后续逐维串行回填时，矩阵只保留以下列：

1. **字段**
2. **中文含义**
3. **冻结技术栈**
4. **冻结路由**
5. **备注**（可选，但建议保留）

明确不做的事情：

- 不把飞书多维表格整表原封导出进文档
- 不堆无意义元数据
- 不把整维度共用口号式“技术栈摘要 / 冻结函数摘要”放在矩阵外掩盖字段差异

原因很简单：

> **冻结技术栈和冻结路由本质上是字段级信息，不是维度级口号。**

## 9.3 回填纪律

串行回填 D1–D17 时，必须遵守：

- 一个维度一个维度来
- 每个维度单独核对
- 字段不能漏
- 技术栈不能错挂
- route 不能串行复制错位
- 若同一路径承载多个不同实体语义，必须在备注或冲突账本里显式写出

***

## 10. 冲突记录机制

当以下对象发生冲突时，不允许静默抹平：

- 顶层架构定义
- artifact handoff 设计
- 字段级冻结结果
- ownership / schema boundary / runtime contract

### 10.1 冲突记录格式

- Conflict ID
- Scope
- 当前冻结口径 A
- 当前冻结口径 B
- 冲突原因
- 暂定处理方式
- 是否需要单独讨论

### 10.2 当前冲突账本

#### C001. D13 的“维度存在”与“A股 phase-1 不适用”存在外层口径冲突（已定）

- Scope：顶层维度矩阵 / artifact handoff
- 当前冻结口径 A：D13 作为正式维度存在于 D1–D17 体系内，旧 contract 也给出了 `D13_commodity_special.json` 位置
- 当前冻结口径 B：在当前 A 股 phase-1 冻结里，D13 明确为 `not_applicable`，只保留 `applicability_context`
- 冲突原因：多市场总体系视角与当前 A 股 phase-1 对外交付视角混在了一起
- 最终处理方式：**D13 维度正式保留，不删除；当前 A 股 phase-1 不产出商品专项实体 payload，但仍以** **`not_applicable + applicability_context`** **的最小占位形式保留在外层 contract 中。**
- handoff 落点：`artifact_index` 保留 D13 条目；`shared_snapshot` 保留最小适用性对象；`rule_packet` 明确 D13 在 A 股 phase-1 返回 `not_applicable`
- 是否需要单独讨论：否

#### C002. D16 sidecar 的“默认产出”纪律在最终稿里一度表达不足

- Scope：artifact handoff / runtime contract
- 当前冻结口径 A：旧 contract / D16-D17 专项设计要求 **D16 sidecar 为标准运行默认产物**
- 当前冻结口径 B：V3 字段矩阵已经写了 sidecar 字段，但若不补外层纪律，容易被误读成“可有可无”
- 冲突原因：字段冻结已落下，但 handoff 纪律没有同步写死
- 暂定处理方式：最终稿明确写成：**D16 主文件为 Markdown；sidecar 在 phase 1 标准运行默认产出，只有调试 / 实验态才允许省略**
- 是否需要单独讨论：否

#### C003. D17 的最小 identity 纪律与字段矩阵呈现方式之间存在表达张力

- Scope：ownership / schema boundary / runtime contract
- 当前冻结口径 A：旧 contract / D17 专项设计要求 D17 列表条目默认携带最小 identity：`canonical_id` / `symbol` / `display_name`
- 当前冻结口径 B：本次最终稿的字段矩阵主要按飞书字段冻结真源展开，很多列表项只显式列出了 `symbol` / `display_name`，未逐行重述所有 contract 级 identity 字段
- 冲突原因：字段冻结真源偏 provider / schema 字段，contract 级 identity 纪律偏运行时强约束，两类信息粒度不同
- 暂定处理方式：最终稿外层补明 **D17 列表型条目默认继承最小 identity 片段**；不把整份矩阵重新膨胀成重复表
- 是否需要单独讨论：否

***

## 11. 分维度冻结区

本节展示各维度字段的设计，冻结技术与路由是A股市场，其他市场暂未讨论

## 11.1 D1 实时行情 / 快照

### 11.1.1 维度目的与边界

D1 负责回答的是：**这个目标在当前时点的即时交易状态是什么样**。

它承接的是一次 run / 一次抓取时刻下的**快照语义**，核心包括三类：

1. **单值行情快照**
   - 最新价
   - 昨收
   - 开高低
   - 涨跌额 / 涨跌幅
   - 成交量 / 成交额
   - 报价币种
   - 快照所属交易日与抓取时刻
2. **轻量盘口信息**
   - 五档买盘
   - 五档卖盘
   - 最优买价 / 最优卖价
3. **交易状态语义**
   - 是否停牌
   - 停牌原因
   - 当前是否可交易
   - 涨跌停状态

D1 **不负责**：

- 历史时间序列（那是 D2）
- 基本面与财务解释（那是 D3 / D4）
- 事件、新闻、公告语义（那是 D9）
- 制度元数据与财报 / 公司行动日历（那是 D12）

因此，D1 的职责是把“当前时点的交易快照”收束成一个结构化、可直接消费的 JSON 主文件，而不是把所有与价格相关的历史或解释性信息混进来。

### 11.1.2 主 artifact 形式

> JSON 主

### 11.1.3 字段冻结矩阵

| 字段                                    | 中文含义    | 冻结技术栈                           | 冻结路由                                                            | 备注                                       |
| ------------------------------------- | ------- | ------------------------------- | --------------------------------------------------------------- | ---------------------------------------- |
| `quote.last_price`                    | 最新成交价   | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.prev_close`                    | 昨收价     | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.open`                          | 开盘价     | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.high`                          | 最高价     | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.low`                           | 最低价     | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.change_amount`                 | 涨跌额     | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.change_pct`                    | 涨跌幅     | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.volume_shares`                 | 成交量（股）  | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.turnover_amount`               | 成交额     | `akshare`                       | `stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`             | 单值行情字段可直接取                               |
| `quote.quote_timestamp`               | 行情时间戳   | `akshare + local runtime layer` | `stock_bid_ask_em(symbol)` + runtime `observed_at`              | provider 未见独立 timestamp 列，冻结为抓取时刻承接的快照时间 |
| `quote.trade_date`                    | 交易日期    | `akshare`                       | 由当次 snapshot 所属交易日承接；必要时结合交易日历写入 `trade_date`                   | 是“本次快照所属交易日”语义，不是 provider 单独返回列         |
| `quote.currency`                      | 报价币种    | `akshare + xq`                  | `stock_individual_spot_xq(symbol)` → 货币                         | 用于区分 `CNY / HKD / USD` 等报价口径             |
| `orderbook_lite.bids[].level`         | 盘口档位    | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档买盘可直接取                                 |
| `orderbook_lite.bids[].price`         | 价格      | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档买盘可直接取                                 |
| `orderbook_lite.bids[].volume_shares` | 成交量（股）  | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档买盘可直接取                                 |
| `orderbook_lite.asks[].level`         | 盘口档位    | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档卖盘可直接取                                 |
| `orderbook_lite.asks[].price`         | 价格      | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档卖盘可直接取                                 |
| `orderbook_lite.asks[].volume_shares` | 成交量（股）  | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档卖盘可直接取                                 |
| `orderbook_lite.best_bid`             | 最优买价    | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档盘口可直接取                                 |
| `orderbook_lite.best_ask`             | 最优卖价    | `akshare`                       | `stock_bid_ask_em(symbol)`                                      | 五档盘口可直接取                                 |
| `trading_status.is_halted`            | 是否停牌    | `akshare`                       | `stock_tfp_em(date)` 按股票代码过滤；未命中停牌表则视为非停牌                       | 停牌语义由停复牌列表承接                             |
| `trading_status.halt_reason`          | 停牌原因    | `akshare`                       | `stock_tfp_em(date)` 的停牌原因字段；仅停牌标的直出                            | 非停牌标的为空值需本地处理                            |
| `trading_status.tradable`             | 当前是否可交易 | `交易日历 + akshare`                | 交易日历 + `stock_tfp_em(date)` + `stock_bid_ask_em(symbol)` 本地规则判定 | 不是单一 provider 直出字段，需要本地规则收口              |
| `trading_status.limit_state`          | 涨跌停状态   | `akshare`                       | `stock_bid_ask_em(symbol)` + 涨跌停规则 / 名单本地判定                     | 不是单一 provider 直出字段，需要本地规则收口              |

***

## 11.2 D2 历史 K 线 / 分时

### 11.2.1 维度目的与边界

D2 负责回答的是：**这个目标在一段时间窗口内，价格和成交是怎样演化的**。

如果说 D1 是“当前这一刻怎么样”，那么 D2 就是“最近这一段时间是怎么走到这里的”。

它承接两类时间序列语义：

1. **recent\_bars：较高层级的历史 K 线窗口**
   - 用于日线级别观察
   - 强调近期窗口内的 OHLCV 与成交额变化
   - 同时保留窗口频率、复权方式等渲染 / 运行时元数据
2. **intraday\_window：当日或近窗口的分时序列**
   - 用于更细粒度观察盘中价格、成交与时间分布
   - 承接分时 bar 的 timestamp、OHLC、量额等字段
   - 同时保留会话日期、覆盖说明等窗口级说明字段

D2 **不负责**：

- 当前时点的单次盘口快照（那是 D1）
- 基本面、估值或制度性解释（那是 D3 / D4 / D12）
- 事件或新闻叙事（那是 D9 / D10 / D11 / D16）

因此，D2 的职责是把目标标的的**近期历史轨迹与盘中分时轨迹**整理成稳定、可结构化消费的 JSON 主文件，让下游能够同时看到：

- 最近一段时间的趋势和波动
- 当前交易日内的细粒度价格 / 成交变化

### 11.2.2 主 artifact 形式

> JSON 主

### 11.2.3 字段冻结矩阵

| 字段                                       | 中文含义      | 冻结技术栈     | 冻结路由                                                                                                 | 备注                           |
| ---------------------------------------- | --------- | --------- | ---------------------------------------------------------------------------------------------------- | ---------------------------- |
| `recent_bars.frequency`                  | 窗口频率      | `akshare` | runtime window config（`recent_bars.frequency`）；数据源为 `stock_zh_a_hist()` / `stock_zh_a_hist_min_em()` | 窗口 / 渲染元数据，不是行情 provider 直出列 |
| `recent_bars.adjustment`                 | 复权方式      | `akshare` | runtime window config（`recent_bars.adjustment`）；前复权 / 后复权由采集配置写入                                     | 窗口 / 渲染元数据，不是行情 provider 直出列 |
| `recent_bars.bars[].date`                | 日期        | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `recent_bars.bars[].open`                | 开盘价       | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `recent_bars.bars[].high`                | 最高价       | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `recent_bars.bars[].low`                 | 最低价       | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `recent_bars.bars[].close`               | 收盘 / 最新收盘 | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `recent_bars.bars[].volume_shares`       | 成交量（股）    | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `recent_bars.bars[].turnover_amount`     | 成交额       | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `recent_bars.bars[].change_pct`          | 涨跌幅       | `akshare` | `stock_zh_a_hist(symbol, period="daily")`                                                            | 日线字段可直接取                     |
| `intraday_window.frequency`              | 窗口频率      | `akshare` | runtime window config（`intraday_window.frequency`）；数据源为 `stock_zh_a_hist_min_em(symbol, period="1")` | 窗口 / 渲染元数据，不是行情 provider 直出列 |
| `intraday_window.session_date`           | 分时会话日期    | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")` 的首 / 末 bar 日期                                           | 从同一分时窗口直接承接，不涉及跨表计算          |
| `intraday_window.bars[].timestamp`       | 时间戳       | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")`                                                         | 分时窗口字段可直接取                   |
| `intraday_window.bars[].open`            | 开盘价       | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")`                                                         | 分时窗口字段可直接取                   |
| `intraday_window.bars[].high`            | 最高价       | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")`                                                         | 分时窗口字段可直接取                   |
| `intraday_window.bars[].low`             | 最低价       | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")`                                                         | 分时窗口字段可直接取                   |
| `intraday_window.bars[].close`           | 收盘 / 最新收盘 | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")`                                                         | 分时窗口字段可直接取                   |
| `intraday_window.bars[].volume_shares`   | 成交量（股）    | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")`                                                         | 分时窗口字段可直接取                   |
| `intraday_window.bars[].turnover_amount` | 成交额       | `akshare` | `stock_zh_a_hist_min_em(symbol, period="1")`                                                         | 分时窗口字段可直接取                   |
| `intraday_window.coverage_note`          | 覆盖说明      | `akshare` | runtime coverage note；根据 `intraday_window` 实际返回窗口本地生成                                                | 窗口 / 渲染元数据，不是行情 provider 直出列 |

***

## 11.3 D3 基本面 / 发行人信息

### 11.3.1 维度目的与边界

D3 负责回答的是：**这个标的背后的发行主体是谁，它本身具备怎样的公司画像与核心财务轮廓**。

它不是估值判断层，也不是新闻解释层，而是为后续所有分析提供“对象本体”的基础事实。

这一维度主要覆盖三类信息：

1. **issuer\_profile：发行人画像**
   - 公司名称、证券简称、上市日期、上市板块
   - 官网、经营范围、控股股东、实际控制人
   - 地址、员工数
   - 主上市交易所、上市市场、证券类型、股份类别、最小交易单位
2. **core\_financials：核心财务轮廓**
   - 报告期、报告类型、披露币种
   - 收入、利润、现金流、资产、负债、股东权益
   - 每股收益、每股净资产
3. **reporting\_meta：披露与报表元信息**
   - 最新披露日
   - 财年
   - 是否审计
   - 源报表日期

D3 **不负责**：

- PE / PB / ROE 等估值与比率判断（那是 D4）
- 行业、板块、概念归类（那是 D5）
- 新闻、公告、事件、研报、情绪（那是 D9–D11）
- 交易快照、K 线与盘口（那是 D1 / D2）

因此，D3 的职责是给系统提供一个稳定、可被 join、可被解释、可被后续维度引用的“对象主体层”。

### 11.3.2 主 artifact 形式

> JSON 主

### 11.3.3 字段冻结矩阵

| 字段                                             | 中文含义      | 冻结技术栈                                         | 冻结路由                                                                                                       | 备注                                                                    |
| ---------------------------------------------- | --------- | --------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| `issuer_profile.company_name_cn`               | 公司中文名     | `akshare`                                     | `stock_profile_cninfo(symbol)`                                                                             | 公司画像字段可由公司资料页直接取                                                      |
| `issuer_profile.security_name`                 | 证券简称      | `akshare`                                     | `stock_individual_info_em(symbol)` 或 `stock_profile_cninfo(symbol)`                                        | 证券简称可直接取                                                              |
| `issuer_profile.listing_date`                  | 上市日期      | `akshare`                                     | `stock_profile_cninfo(symbol)`                                                                             | 公司画像字段可由公司资料页直接取                                                      |
| `issuer_profile.listing_board`                 | 上市板块      | `akshare`                                     | `stock_profile_cninfo(symbol)` 的 所属市场 → 本地映射为 `listing_board`                                              | 仅表达板块层级，不替代交易所、市场和证券类型                                                |
| `issuer_profile.website`                       | 官网        | `akshare`                                     | `stock_profile_cninfo(symbol)`                                                                             | 公司画像字段可由公司资料页直接取                                                      |
| `issuer_profile.business_scope`                | 主营 / 经营范围 | `akshare`                                     | `stock_profile_cninfo(symbol)`                                                                             | 公司画像字段可由公司资料页直接取                                                      |
| `issuer_profile.controlling_shareholder`       | 控股股东      | `akshare`                                     | `stock_hold_control_cninfo(symbol="全部")` 按证券代码过滤并取最新变动日期；字段=直接控制人名称                                        | 第三轮轻量复核已直接命中 `控股股东名称`                                                 |
| `issuer_profile.actual_controller`             | 实际控制人     | `akshare`                                     | `stock_hold_control_cninfo(symbol="全部")` 按证券代码过滤并取最新变动日期；字段=实际控制人名称                                        | 第三轮轻量复核已直接命中 `实际控制人`                                                  |
| `issuer_profile.employee_count`                | 员工数       | `mx-data`                                     | `mx-data /api/claw/query`（命中 员工总数）                                                                         | `AKShare stock_profile_cninfo()` 官方列集未见员工数稳定直出；冻结改为 `mx-data`         |
| `issuer_profile.address`                       | 地址        | `akshare`                                     | `stock_profile_cninfo(symbol)` 的注册地址 / 办公地址整串（不再拆省份 / 城市）                                                  | 按最新要求合并 `province/city` 为单一地址字段                                       |
| `issuer_profile.primary_exchange`              | 主上市交易所    | `akshare + local governance rule`             | `stock_profile_cninfo(symbol)` / `stock_individual_info_em(symbol)` 的所属市场/交易所字段 + 本地映射为 `primary_exchange` | 用于区分 `SSE / SZSE / HKEX / NYSE / NASDAQ` 等                            |
| `issuer_profile.listing_market`                | 上市市场      | `akshare + local governance rule`             | `stock_profile_cninfo(symbol)` / `stock_individual_info_em(symbol)` 的所属市场字段 + 本地映射为 `cn_a / hk / us`       | 用于区分 `cn_a / hk / us`                                                 |
| `issuer_profile.instrument_type`               | 证券类型      | `local governance rule`                       | 按 `target_context.asset_type` / `security_code` / 市场类型 本地映射为 `instrument_type`                             | 用于区分 `common_stock / adr / etf / reit / preferred` 等                  |
| `issuer_profile.share_class`                   | 股份类别      | `local governance rule`                       | 按 `listing_market + security_code` 规则映射为 `A / H / common / dual_counter` 等                                 | 用于区分 `A / H / 普通股 / 双柜台` 等                                            |
| `issuer_profile.trading_lot_size`              | 最小交易单位    | `exchange rule table + local governance rule` | 按 `primary_exchange / listing_market` 命中本地交易单位规则表                                                          | 港股扩展时尤其重要                                                             |
| `core_financials.report_period`                | 报告期       | `akshare`                                     | `stock_financial_abstract(symbol)` 的列期末                                                                    | 报告期可直接取                                                               |
| `core_financials.report_type`                  | 报告类型      | `akshare`                                     | `stock_financial_abstract(symbol)` 的 `period/表类型` + 本地归纳 `report_type`                                     | 次腿 `adata` 直出报告类型；主腿需本地归纳                                             |
| `core_financials.reporting_currency`           | 披露币种      | `local governance rule`                       | 按 `listing_market / disclosure source` 本地规则决定 `reporting_currency`；当前 `cn_a` 默认 `CNY`，后续 `hk/us` 按市场口径扩展   | 财务披露币种；用于区分 `CNY / HKD / USD` 等财报口径                                   |
| `core_financials.revenue`                      | 营业收入      | `akshare`                                     | `stock_financial_abstract(symbol)` / `stock_financial_analysis_indicator(symbol)`                          | 核心指标字段可直接取                                                            |
| `core_financials.net_profit`                   | 归母净利润     | `akshare`                                     | `stock_financial_abstract(symbol)` / `stock_financial_analysis_indicator(symbol)`                          | 核心指标字段可直接取                                                            |
| `core_financials.net_profit_ex_nonrecurring`   | 扣非净利润     | `akshare`                                     | `stock_financial_abstract(symbol)` / `stock_financial_analysis_indicator(symbol)`                          | 核心指标字段可直接取                                                            |
| `core_financials.operating_cashflow`           | 经营现金流净额   | `akshare`                                     | `stock_cash_flow_sheet_by_report_em(symbol)`                                                               | `adata core` 只有 per-share / ratio；总额更适合由该路由承接                         |
| `core_financials.total_assets`                 | 总资产       | `akshare`                                     | `stock_balance_sheet_by_report_em(symbol)`                                                                 | 第三轮轻量复核已直接命中 `资产总计`                                                   |
| `core_financials.total_liabilities`            | 总负债       | `akshare`                                     | `stock_balance_sheet_by_report_em(symbol)`                                                                 | 第三轮轻量复核已直接命中 `负债合计`                                                   |
| `core_financials.shareholders_equity`          | 股东权益      | `akshare`                                     | `stock_balance_sheet_by_report_em(symbol)`                                                                 | 第三轮轻量复核已直接命中 `股东权益合计`                                                 |
| `core_financials.eps_basic`                    | 基本每股收益    | `akshare`                                     | `stock_financial_abstract(symbol)` / `stock_financial_analysis_indicator(symbol)`                          | 核心指标字段可直接取                                                            |
| `core_financials.bps`                          | 每股净资产     | `akshare`                                     | `stock_financial_abstract(symbol)` / `stock_financial_analysis_indicator(symbol)`                          | 核心指标字段可直接取                                                            |
| `reporting_meta.latest_report_disclosure_date` | 最新披露日     | `akshare`                                     | `stock_report_disclosure(market, period)`                                                                  | 披露日可直接取                                                               |
| `reporting_meta.fiscal_year`                   | 财年        | `akshare`                                     | 由 `report_period / report_date` 年份本地展开 `fiscal_year`                                                       | 财年是报告期的直接语义展开                                                         |
| `reporting_meta.audited`                       | 是否审计      | `mx-data`                                     | `mx-data /api/claw/query`（命中 审计意见类别）→ 本地映射为 `audited`                                                      | `AKShare stock_profile_cninfo()` 官方列集未见审计意见 / 是否审计稳定直出；冻结改为 `mx-data` |
| `reporting_meta.source_statement_date`         | 源报表日期     | `akshare`                                     | 报表 / 披露 `notice_date`                                                                                      | 可用披露 / 公告日期承接                                                         |

***

## 11.4 D4 估值 / 财务比率

### 11.4.1 维度目的与边界

D4 负责回答的是：**这个目标现在贵不贵、盈利质量如何、成长是否足以支撑当前定价、现金流质量怎样**。

它不是发行主体介绍层，也不是事件叙事层，而是围绕“价格相对基本面的关系”给出一组可比较、可横向对照的指标。

这一维度主要覆盖四类信息：

1. **valuation：估值本体**
   - 总市值、流通市值
   - PE / PB / PS / PCF 等核心估值口径
   - 股息率等收益型估值补充指标
2. **profitability：盈利能力**
   - ROE / ROA
   - 毛利率 / 净利率 / 营业利润率
3. **growth：成长能力**
   - 营收同比
   - 净利同比
   - EPS 同比
4. **cashflow\_quality：现金流质量**
   - 自由现金流
   - 经营现金流 / 营收
   - 资本开支

D4 **不负责**：

- 公司主体是谁、上市在哪、控制人是谁（那是 D3）
- 行业 / 概念归属（那是 D5）
- 新闻、公告、研报与情绪（那是 D9–D11）
- 公司行动、财报日历与交易规则（那是 D12）

因此，D4 的职责是给下游提供一个能直接用于“估值 / 财务质量 / 成长质量”判断的结构化指标层。

### 11.4.2 主 artifact 形式

> JSON 主

### 11.4.3 字段冻结矩阵

| 字段                                    | 中文含义           | 冻结技术栈                     | 冻结路由                                                                              | 备注                                       |
| ------------------------------------- | -------------- | ------------------------- | --------------------------------------------------------------------------------- | ---------------------------------------- |
| `valuation.total_market_cap`          | 总市值            | `akshare`                 | `stock_value_em(symbol)`                                                          | 总市值；跨市场比较时应结合披露币种或换算口径理解                 |
| `valuation.free_float_market_cap`     | 流通市值           | `akshare`                 | `stock_value_em(symbol)`                                                          | 自由流通市值；不同市场 free-float 定义可能存在差异          |
| `valuation.pe_ttm`                    | PE(TTM)        | `akshare`                 | `stock_value_em(symbol)`                                                          | 估值主字段可直接取                                |
| `valuation.pe_lyr`                    | 静态PE           | `akshare`                 | `stock_value_em(symbol)`                                                          | 估值主字段可直接取                                |
| `valuation.pb`                        | PB             | `akshare`                 | `stock_value_em(symbol)`                                                          | 估值主字段可直接取                                |
| `valuation.ps_ttm`                    | PS(TTM)        | `akshare`                 | `stock_value_em(symbol)`                                                          | 估值主字段可直接取                                |
| `valuation.pcf_operating_ttm`         | 市现率 / 经营现金流市值比 | `akshare`                 | `stock_value_em(symbol)`                                                          | 估值主字段可直接取                                |
| `valuation.dividend_yield_ttm_pct`    | 股息率(TTM)       | `mx-data /api/claw/query` | `mx-data /api/claw/query`（S1 命中 股息率(TTM)）                                         | 第三轮轻量复核已直接命中 `股息率(TTM)`                  |
| `profitability.roe_ttm_pct`           | ROE(TTM)       | `akshare`                 | `stock_financial_analysis_indicator(symbol)` / `stock_financial_abstract(symbol)` | 可由主指标表直接取                                |
| `profitability.roa_ttm_pct`           | ROA(TTM)       | `akshare`                 | `stock_financial_analysis_indicator(symbol)` / `stock_financial_abstract(symbol)` | 可由主指标表直接取                                |
| `profitability.gross_margin_pct`      | 毛利率            | `akshare`                 | `stock_financial_analysis_indicator(symbol)` / `stock_financial_abstract(symbol)` | 可由主指标表直接取                                |
| `profitability.net_margin_pct`        | 净利率            | `akshare`                 | `stock_financial_analysis_indicator(symbol)` / `stock_financial_abstract(symbol)` | 可由主指标表直接取                                |
| `profitability.operating_margin_pct`  | 营业利润率          | `akshare`                 | `stock_financial_analysis_indicator(symbol)` 的 营业利润率(%)                           | 已命中 `营业利润/营业总收入`，与 operating margin 语义等价 |
| `growth.revenue_yoy_pct`              | 营收同比           | `akshare`                 | `stock_financial_analysis_indicator(symbol)` / `stock_financial_abstract(symbol)` | 可由主指标表直接取                                |
| `growth.net_profit_yoy_pct`           | 净利同比           | `akshare`                 | `stock_financial_analysis_indicator(symbol)` / `stock_financial_abstract(symbol)` | 可由主指标表直接取                                |
| `growth.eps_yoy_pct`                  | EPS同比          | `akshare`                 | `stock_financial_analysis_indicator(symbol)`                                      | EPS 同比通常在主指标表可直取                         |
| `cashflow_quality.free_cashflow`      | 自由现金流          | `akshare`                 | `stock_cash_flow_sheet_by_report_em(symbol)` + 本地拼算 `free_cashflow`               | 通常需要把现金流量表多个原始项目做本地拼算；不应宣称可直接拿           |
| `cashflow_quality.ocf_to_revenue_pct` | 经营现金流/营收       | `akshare`                 | `stock_financial_analysis_indicator(symbol)` / `stock_financial_abstract(symbol)` | 可由主指标表直接取                                |
| `cashflow_quality.capex`              | 资本开支           | `akshare`                 | `stock_cash_flow_sheet_by_report_em(symbol)` + 本地拼算 `capex`                       | 通常需要把现金流量表多个原始项目做本地拼算；不应宣称可直接拿           |

***

## 11.5 D5 行业 / 板块 / 概念

### 11.5.1 维度目的与边界

D5 负责回答的是：**这个标的属于什么行业、挂在哪些板块和概念里，以及这些归属在横向比较里意味着什么**。

它承接的是“归属关系”和“同类环境”语义，而不是价格本身。

这一维度主要覆盖三类信息：

1. **industry：行业分类与行业内相对位置**
   - 分类体系
   - 一级 / 二级 / 三级行业名
   - 行业代码
   - 行业内按市值 / 成交额 / 当日涨跌幅排名
   - 行业样本数与可比样本范围
2. **boards：板块归属**
   - 主板块
   - 板块类型、板块名称、板块代码
   - 板块内按成交额排名
   - 板块 20 日涨跌幅
   - 归属体系（industry / concept / theme / exchange-board）
3. **concepts：概念归属与主题标签**
   - 概念名称 / 概念代码
   - 热度排名
   - 入选 / 归属原因

D5 **不负责**：

- 发行主体和财务本体（那是 D3 / D4）
- 资金流（那是 D6）
- 新闻 / 公告 / 情绪（那是 D9–D11）

因此，D5 的职责是给下游提供一个稳定的“行业—板块—概念”语义挂接层，让后续所有分析都能知道这个标的是和谁归为一类、在什么叙事框架中被理解。

### 11.5.2 主 artifact 形式

> JSON 主

### 11.5.3 字段冻结矩阵

| 字段                                            | 中文含义        | 冻结技术栈                             | 冻结路由                                                                                                                                                | 备注                                                 |
| --------------------------------------------- | ----------- | --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| `industry.classification_system`              | 分类体系        | `akshare`                         | 分类体系名为治理常量；行业数据来源为 `stock_individual_info_em(symbol)` + `stock_board_industry_name_em()`                                                            | 分类体系名按冻结主腿统一收口到 `akshare`；本质仍是治理常量                 |
| `industry.level1_name`                        | 一级分类名       | `akshare`                         | `stock_board_industry_cons_em(symbol)` / `stock_board_industry_name_em()`（当前补证更稳的是 `get_industry_sw(stock_code)`）                                   | `adata` 直出申万层级更稳                                   |
| `industry.level2_name`                        | 二级分类名       | `akshare`                         | `stock_board_industry_cons_em(symbol)` / `stock_board_industry_name_em()`（当前补证更稳的是 `get_industry_sw(stock_code)`）                                   | `adata` 直出申万层级更稳                                   |
| `industry.level3_name`                        | 三级分类名       | `mx-xuangu`                       | `mx-xuangu /api/claw/stock-screen`（S9 命中 东财行业分类三级）                                                                                                  | 三级行业归属当前以 `mx-xuangu` 命中东财行业分类三级更硬                 |
| `industry.industry_code`                      | 行业代码        | `akshare`                         | `stock_industry_clf_hist_sw()` 过滤 `symbol`，取 `industry_code`                                                                                        | AKShare 申万行业分类历史表直接产出 `industry_code`              |
| `industry.as_of_date`                         | 截至日期/观察日期   | `local_compute (observed_at)`     | `observed_at / 抓取日期`本地写入，不视为 provider 直出                                                                                                            | 不视为 provider 直出字段，按本次抓取 / 观察时间治理                   |
| `boards.primary_board`                        | 主板块         | `akshare + local_compute`         | 行业 / 概念 memberships + 本地优先级规则选出 `primary_board`                                                                                                     | 主板块 / 主主题归属；仅作解释标签，不替代行业分类                         |
| `boards.memberships[].board_type`             | 板块类型        | `akshare`                         | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)`；冻结展示统一归到 `boards.memberships`                         | 需结合 `classification_family` 使用，避免混淆行业、概念、题材和交易所板块  |
| `boards.memberships[].board_name`             | 板块名称        | `akshare`                         | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)`；冻结展示统一归到 `boards.memberships`                         | 板块 / 概念归属及原因标签可直接取                                 |
| `boards.memberships[].board_code`             | 板块代码        | `akshare`                         | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)`；冻结展示统一归到 `boards.memberships`                         | 板块 / 概念归属及原因标签可直接取                                 |
| `boards.memberships[].board_rank_by_turnover` | 板块按成交额排名    | `akshare + local_compute`         | `stock_board_industry_cons_em(symbol)` / `stock_board_concept_cons_em(symbol)` + `stock_zh_a_spot_em()` 本地排名                                        | 定义为目标股在该板块成份股内按成交额排名                               |
| `boards.memberships[].board_return_20d_pct`   | 板块20日涨跌幅    | `akshare + local_compute`         | `stock_board_industry_hist_em(symbol, start_date, end_date)` / `stock_board_concept_hist_em(symbol, start_date, end_date)` + 本地计算 20d return        | 定义为所属板块 20 个交易日区间涨跌幅                               |
| `boards.memberships[].classification_family`  | 板块归属体系      | `akshare + local governance rule` | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)` + 本地映射为 `industry / concept / theme / exchange-board` | 用于区分 `industry / concept / theme / exchange-board` |
| `concepts.memberships[].concept_name`         | 概念名称        | `akshare`                         | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)`                                                       | 板块 / 概念归属及原因标签可直接取                                 |
| `concepts.memberships[].concept_code`         | 概念代码        | `akshare`                         | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)`                                                       | 板块 / 概念归属及原因标签可直接取                                 |
| `concepts.memberships[].heat_rank`            | 热度排名        | `akshare + local_compute`         | `stock_board_concept_name_em()` + 本地 rank mapping                                                                                                   | 冻结为概念榜单当前排名口径                                      |
| `concepts.memberships[].reason_tag`           | 入选/归属原因     | `akshare`                         | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)` 的原因/标签字段                                              | 板块 / 概念归属及原因标签可直接取                                 |
| `industry.rank_by_market_cap`                 | 行业内按总市值排名   | `akshare + local_compute`         | `stock_board_industry_cons_em(symbol)` + `stock_zh_a_spot_em()` 本地按总市值排名                                                                            | 目标股在所属行业样本内按总市值排序后的位置                              |
| `industry.rank_by_turnover`                   | 行业内按成交额排名   | `akshare + local_compute`         | `stock_board_industry_cons_em(symbol)` + `stock_zh_a_spot_em()` 本地按成交额排名                                                                            | 目标股在所属行业样本内按成交额排序后的位置                              |
| `industry.rank_by_change_pct`                 | 行业内按当日涨跌幅排名 | `akshare + local_compute`         | `stock_board_industry_cons_em(symbol)` + `stock_zh_a_spot_em()` 本地按涨跌幅排名                                                                            | 目标股在所属行业样本内按当日涨跌幅排序后的位置                            |
| `industry.peer_count`                         | 行业样本数       | `akshare + local_compute`         | `stock_board_industry_cons_em(symbol)` + `count(*)` 本地计算 `peer_count`                                                                               | 所属行业可比样本数量，用于解释行业内排名口径                             |
| `industry.peer_universe_scope`                | 行业可比样本范围    | `akshare + local governance rule` | `stock_board_industry_cons_em(symbol)` 样本集 + 本地规则写明 `peer_universe_scope`                                                                           | 行业内排名所使用的可比样本范围                                    |

***

## 11.6 D6 资金流

### 11.6.1 维度目的与边界

D6 负责回答的是：**钱在怎么流，哪些层级的资金正在推动这个标的和相关板块**。

这一维度不是价格层，也不是行业归属层，而是从资金口径观察：

- 个股维度的净流入 / 净流出
- 板块维度的资金承接情况
- 大单 / 超大单等主导性资金行为

这一维度主要覆盖三类信息：

1. **security\_flow：个股资金流窗口**
   - 观察日期
   - 1d / 3d / 5d / 10d 等窗口
   - 主力、超大单、大单、中单、小单净流入
   - 总净流入口径
2. **sector\_flow：相关板块资金流**
   - 板块名称
   - 板块净流入
   - 板块按净流入排名
   - 与当前标的相关的板块流列表
3. **major\_order\_flow：大单 / 超大单重点口径**
   - 净流入额
   - 净流入占比

D6 **不负责**：

- 行业 / 板块归属语义（那是 D5）
- 融资融券、北向、龙虎榜等制度型结构行为（那是 D7）
- 热度、人气、涨跌停广度（那是 D8）

因此，D6 的职责是把“资本流向本身”抽出来，给下游提供可直接用于强弱判断、增量资金观察和板块承接分析的结构化层。

### 11.6.2 主 artifact 形式

> JSON 主

### 11.6.3 字段冻结矩阵

| 字段                                                  | 中文含义       | 冻结技术栈     | 冻结路由                                                                                | 备注                             |
| --------------------------------------------------- | ---------- | --------- | ----------------------------------------------------------------------------------- | ------------------------------ |
| `security_flow.as_of_date`                          | 截至日期/观察日期  | `akshare` | `stock_individual_fund_flow(stock, market)` 的最新日期                                   | 可由最新资金流记录日期承接                  |
| `security_flow.windows[].window`                    | 资金流窗口      | `akshare` | window 名（`1d/3d/5d/10d`）为本地渲染元数据；对应数据源为 `stock_individual_fund_flow(stock, market)` | 窗口名是本地渲染元数据                    |
| `security_flow.windows[].net_inflow_main`           | 主力净流入      | `akshare` | `stock_individual_fund_flow(stock, market)`                                         | 净流入分层字段可直接取                    |
| `security_flow.windows[].net_inflow_super_large`    | 超大单净流入     | `akshare` | `stock_individual_fund_flow(stock, market)`                                         | 净流入分层字段可直接取                    |
| `security_flow.windows[].net_inflow_large`          | 大单净流入      | `akshare` | `stock_individual_fund_flow(stock, market)`                                         | 净流入分层字段可直接取                    |
| `security_flow.windows[].net_inflow_medium`         | 中单净流入      | `akshare` | `stock_individual_fund_flow(stock, market)`                                         | 净流入分层字段可直接取                    |
| `security_flow.windows[].net_inflow_small`          | 小单净流入      | `akshare` | `stock_individual_fund_flow(stock, market)`                                         | 净流入分层字段可直接取                    |
| `security_flow.windows[].net_inflow_total`          | 总净流入       | `akshare` | `stock_individual_fund_flow(stock, market)` 各层净流入 + 本地合并为 total                     | 需要对主力 / 超大 / 大 / 中 / 小净流入做本地合并 |
| `sector_flow.sector_name`                           | 板块名称       | `akshare` | `stock_sector_fund_flow_rank(indicator, sector_type)`                               | 板块资金流可直接取                      |
| `sector_flow.sector_net_inflow`                     | 板块净流入      | `akshare` | `stock_sector_fund_flow_rank(indicator, sector_type)`                               | 板块资金流可直接取                      |
| `sector_flow.sector_rank_by_inflow`                 | 板块净流入排名    | `akshare` | `stock_sector_fund_flow_rank(indicator, sector_type)`                               | 板块资金流可直接取                      |
| `sector_flow.related_board_flows[].board_name`      | 板块名称       | `akshare` | `stock_sector_fund_flow_rank(indicator, sector_type)`                               | 板块资金流可直接取                      |
| `sector_flow.related_board_flows[].net_inflow`      | 净流入        | `akshare` | `stock_sector_fund_flow_rank(indicator, sector_type)`                               | 板块资金流可直接取                      |
| `sector_flow.related_board_flows[].rank_by_inflow`  | 按净流入排名     | `akshare` | `stock_sector_fund_flow_rank(indicator, sector_type)`                               | 板块资金流可直接取                      |
| `major_order_flow.net_inflow_large`                 | 大单净流入-净额   | `akshare` | `stock_individual_fund_flow(stock, market)` 的 大单净流入-净额                              | 个股资金流接口可直接取                    |
| `major_order_flow.net_inflow_super_large`           | 超大单净流入-净额  | `akshare` | `stock_individual_fund_flow(stock, market)` 的 超大单净流入-净额                             | 个股资金流接口可直接取                    |
| `major_order_flow.net_inflow_large_ratio_pct`       | 大单净流入-净占比  | `akshare` | `stock_individual_fund_flow(stock, market)` 的 大单净流入-净占比                             | 个股资金流接口可直接取                    |
| `major_order_flow.net_inflow_super_large_ratio_pct` | 超大单净流入-净占比 | `akshare` | `stock_individual_fund_flow(stock, market)` 的 超大单净流入-净占比                            | 个股资金流接口可直接取                    |

***

## 11.7 D7 市场结构类

### 11.7.1 维度目的与边界

D7 负责回答的是：**有哪些制度性、席位性、持股结构性信号，会影响这个标的的交易行为与风险理解**。

这一维度和 D6 最大的区别在于：D6 看钱流，D7 看制度和结构。

这一维度主要覆盖七组语义：

1. **northbound：北向 / 沪深股通持仓与变化**
2. **southbound：南向 / 港股通持仓与变化**
3. **margin：融资融券 / 卖空相关口径**
4. **dragon\_tiger：龙虎榜事件与席位细节**
5. **shareholder\_changes：股东增减持变化**
6. **pledge：股权质押风险**
7. **seat\_or\_structure\_meta：流通股本、前十大股东、限售解禁等结构元数据**

D7 **不负责**：

- 一般资金流本身（那是 D6）
- 热度 / 情绪 / 广度统计（那是 D8）
- 基本面和估值（那是 D3 / D4）

因此，D7 的职责是让下游不仅看到“价格怎么走”，还能看到“制度约束、席位行为、持股结构和结构性风险”在背后如何作用。

### 11.7.2 主 artifact 形式

> JSON 主

### 11.7.3 字段冻结矩阵

| 字段                                                        | 中文含义           | 冻结技术栈                                 | 冻结路由                                                                                                              | 备注                                                |
| --------------------------------------------------------- | -------------- | ------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| `northbound.applicable`                                   | 是否适用           | `akshare`                             | 当前冻结栈内无稳定 eligible 名单路由；`applicable` 需本地治理规则 / 白名单决定                                                              | 当前冻结主/次选都不能靠“持仓榜单”反推可投资格                          |
| `northbound.holding_shares`                               | 持股股数           | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_individual_detail_em(symbol, start_date, end_date)`              | 北向持股与变动字段有公开数据表承接                                 |
| `northbound.holding_value`                                | 持股市值           | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_individual_detail_em(symbol, start_date, end_date)`              | 北向持股与变动字段有公开数据表承接                                 |
| `northbound.holding_change_shares_1d`                     | 1日持股变动股数       | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_individual_detail_em(symbol, start_date, end_date)`              | 北向持股与变动字段有公开数据表承接                                 |
| `northbound.holding_change_value_1d`                      | 1日持股市值变动       | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_individual_detail_em(symbol, start_date, end_date)`              | 北向持股与变动字段有公开数据表承接                                 |
| `northbound.disclosure_date`                              | 披露日期           | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_individual_detail_em(symbol, start_date, end_date)`              | 北向持股与变动字段有公开数据表承接                                 |
| `southbound.applicable`                                   | 是否适用           | `akshare`                             | `stock_hk_ggt_components_em()` 命中港股通成份股；必要时辅以本地治理规则判定                                                             | 南向适用性可由港股通成份股名单承接，不再只靠持仓榜单反推                      |
| `southbound.holding_shares`                               | 持股股数           | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_stock_statistics_em(symbol="南向持股", start_date, end_date)` 过滤港股代码 | 南向持股与变动字段有公开数据表承接                                 |
| `southbound.holding_value`                                | 持股市值           | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_stock_statistics_em(symbol="南向持股", start_date, end_date)` 过滤港股代码 | 南向持股与变动字段有公开数据表承接                                 |
| `southbound.holding_pct_of_issued_shares`                 | 持股数量占发行股百分比    | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_stock_statistics_em(symbol="南向持股", start_date, end_date)`        | AKShare 当前中文列名仍沿用东财口径，但对港股实测可承接发行股占比语义            |
| `southbound.holding_change_value_1d`                      | 1日持股市值变化       | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_stock_statistics_em(symbol="南向持股", start_date, end_date)`        | 南向持股与变动字段有公开数据表承接                                 |
| `southbound.holding_change_value_5d`                      | 5日持股市值变化       | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_stock_statistics_em(symbol="南向持股", start_date, end_date)`        | 南向持股与变动字段有公开数据表承接                                 |
| `southbound.holding_change_value_10d`                     | 10日持股市值变化      | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_stock_statistics_em(symbol="南向持股", start_date, end_date)`        | 南向持股与变动字段有公开数据表承接                                 |
| `southbound.disclosure_date`                              | 披露日期           | `akshare`                             | `stock_hsgt_individual_em(symbol)` / `stock_hsgt_stock_statistics_em(symbol="南向持股", start_date, end_date)` 的 持股日期 | 南向持股披露日期可直接承接                                     |
| `margin.financing_balance`                                | 融资余额           | `akshare`                             | `stock_margin_detail_sse(date)` / `stock_margin_detail_szse(date)`                                                | 融资融券核心余额 / 变动字段可直接拿                               |
| `margin.financing_change_1d`                              | 融资余额1日变动       | `akshare`                             | `stock_margin_detail_sse(date)` / `stock_margin_detail_szse(date)`                                                | 融资融券核心余额 / 变动字段可直接拿                               |
| `margin.securities_lending_balance`                       | 融券余额           | `akshare`                             | `stock_margin_detail_sse(date)` / `stock_margin_detail_szse(date)`                                                | 融资融券核心余额 / 变动字段可直接拿                               |
| `margin.securities_lending_change_1d`                     | 融券余额1日变动       | `akshare`                             | `stock_margin_detail_sse(date)` / `stock_margin_detail_szse(date)`                                                | 融资融券核心余额 / 变动字段可直接拿                               |
| `margin.margin_buy_amount`                                | 融资买入额          | `akshare`                             | `stock_margin_detail_sse(date)` / `stock_margin_detail_szse(date)`                                                | 融资融券核心余额 / 变动字段可直接拿                               |
| `margin.short_sell_volume`                                | 融券卖出量          | `akshare`                             | `stock_margin_detail_sse(date)` / `stock_margin_detail_szse(date)` 的 融券卖出量                                        | 当前更接近 A 股融券卖出量语义，跨市场使用时需谨慎解释                      |
| `margin.applicable_to_current_market`                     | 融资融券维度是否适用当前市场 | `local governance rule`               | 按 `market / asset_type / 是否存在有效 margin 数据源` 本地判定                                                                  | 标识融资融券/卖空相关维度是否适用于当前目标市场                          |
| `dragon_tiger[].trade_date`                               | 最近上榜日期         | `akshare`                             | `stock_lhb_detail_em(start_date, end_date)`; `stock_lhb_stock_detail_em(symbol, date, flag)`                      | `dragon_tiger` 保持列表，不再审成摘要对象                      |
| `dragon_tiger[].reason`                                   | 上榜原因           | `akshare`                             | `stock_lhb_detail_em(start_date, end_date)`; `stock_lhb_stock_detail_em(symbol, date, flag)`                      | `dragon_tiger` 保持列表，不再审成摘要对象                      |
| `dragon_tiger[].buy_top5_total`                           | 买入前五合计         | `akshare`                             | `stock_lhb_detail_em(start_date, end_date)`; `stock_lhb_stock_detail_em(symbol, date, flag)`                      | `dragon_tiger` 保持列表，不再审成摘要对象                      |
| `dragon_tiger[].sell_top5_total`                          | 卖出前五合计         | `akshare`                             | `stock_lhb_detail_em(start_date, end_date)`; `stock_lhb_stock_detail_em(symbol, date, flag)`                      | `dragon_tiger` 保持列表，不再审成摘要对象                      |
| `dragon_tiger[].net_buy`                                  | 净买入额           | `akshare`                             | `stock_lhb_detail_em(start_date, end_date)`; `stock_lhb_stock_detail_em(symbol, date, flag)`                      | `dragon_tiger` 保持列表，不再审成摘要对象                      |
| `dragon_tiger[].top_seats[]`                              | 龙虎榜席位明细列表      | `akshare`                             | `stock_lhb_stock_detail_em(symbol, date, flag)` 的席位列表                                                             | `dragon_tiger` 保持列表，不再审成摘要对象                      |
| `shareholder_changes[].date`                              | 日期             | `akshare`                             | `stock_shareholder_change_ths(symbol)`                                                                            | `shareholder_changes` 保持列表，不再包一层 `recent_changes` |
| `shareholder_changes[].holder_name`                       | 股东名称           | `akshare`                             | `stock_shareholder_change_ths(symbol)`                                                                            | `shareholder_changes` 保持列表，不再包一层 `recent_changes` |
| `shareholder_changes[].action_type`                       | 动作类型           | `akshare`                             | `stock_shareholder_change_ths(symbol)` 原始变动方向/途径 + 本地映射为 `action_type`                                            | 动作类型仍偏本地解释层                                       |
| `shareholder_changes[].shares_changed`                    | 变动股数           | `akshare + local normalization layer` | `stock_shareholder_change_ths(symbol)` 的 `变动数量` -> 本地单位归一为 `shares_changed`                                       | `变动数量` 为文本数量，需做单位归一                               |
| `pledge.pledged_share_pct_of_total`                       | 质押占总股本比        | `akshare`                             | `stock_gpzy_individual_pledge_ratio_detail_em(symbol)` / `stock_gpzy_pledge_ratio_em()`                           | 第三轮轻量复核已命中 `质押比例`                                 |
| `pledge.pledged_share_pct_of_holder`                      | 质押占持股比         | `akshare`                             | `stock_gpzy_individual_pledge_ratio_detail_em(symbol)` 的 占所持股份比例；必要时以 `stock_gpzy_pledge_ratio_em()` 辅助校验         | 可直接承接“占所持股份比例”语义                                  |
| `pledge.latest_disclosure_date`                           | 最新披露日          | `akshare`                             | `stock_gpzy_individual_pledge_ratio_detail_em(symbol)` / `stock_gpzy_pledge_ratio_em()`                           | 原登记中文含义异常，按字段语义理解为最新披露日                           |
| `pledge.risk_label`                                       | 风险标签           | `akshare`                             | `pledge ratio tables + 本地阈值规则` 映射为 `risk_label`                                                                   | 风险标签是本地阈值判断，不是 provider 直出                        |
| `seat_or_structure_meta.free_float_shares`                | 流通股本           | `akshare`                             | `stock_individual_info_em(symbol)` 的流通股                                                                           | 流通股本可直接取                                          |
| `seat_or_structure_meta.top10_shareholders[].holder_name` | 股东名称           | `akshare`                             | `stock_main_stock_holder(stock)` 的 股东名称                                                                           | 上游可直接获取股东名称                                       |
| `seat_or_structure_meta.top10_shareholders[].holding_pct` | 持股比例           | `akshare`                             | `stock_main_stock_holder(stock)` 的 持股比例                                                                           | 主要股东接口明确产出 持股比例 列                                 |
| `seat_or_structure_meta.restricted_unlock_calendar[]`     | 后续解禁日历列表       | `akshare`                             | `stock_restricted_release_queue_em(symbol)` / `stock_restricted_release_detail_em(start_date, end_date)`          | 已命中 `限售解禁日期`，做数组化/事件化即可                           |

***

## 11.8 D8 市场情绪 / 热度

### 11.8.1 维度目的与边界

D8 负责回答的是：**当前市场热不热、谁在被追捧、广度是强是弱、涨跌停和创新高新低这些情绪型统计怎么看**。

这一维度不是新闻情绪，也不是资金流本身，而是“市场横截面热度和广度”的结构化表达。

这一维度主要覆盖三类信息：

1. **heat\_rank：目标标的及相关板块的热度**
   - 个股人气排名 / 分值
   - 相关板块热度排名
   - 搜索热度排名
2. **market\_breadth：全市场广度**
   - 上涨 / 下跌 / 平盘家数
   - 涨停 / 跌停家数
   - 上涨占比
   - 最大连板数
   - 1 个月新高 / 新低家数
3. **breadth 治理元数据**
   - 样本宇宙
   - 涨跌停规则基础
   - 当前市场是否适用 breadth 口径

D8 **不负责**：

- 新闻 / 社交语义情绪（那是 D11）
- 一般资金流（那是 D6）
- 制度性北向 / 龙虎榜 / 两融结构（那是 D7）

因此，D8 的职责是给下游一个“当前市场情绪温度计”，既能看到目标是否热，也能看到整个市场横截面到底是风险扩散还是风险收缩。

### 11.8.2 主 artifact 形式

> JSON 主

### 11.8.3 字段冻结矩阵

| 字段                                            | 中文含义           | 冻结技术栈                                            | 冻结路由                                                                                                                | 备注                                     |
| --------------------------------------------- | -------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| `heat_rank.target_popularity_rank`            | 目标股票人气排名       | `akshare`                                        | `stock_hot_rank_em()`                                                                                               | 个股热度榜字段可直接拿                            |
| `heat_rank.target_popularity_score`           | 目标股票人气分值       | `akshare`                                        | `stock_hot_rank_em()`                                                                                               | 个股热度榜字段可直接拿                            |
| `heat_rank.board_heat_rank`                   | 相关板块热度排名       | `mx-data`                                        | `mx-data /api/claw/query`（板块热度）                                                                                     | 板块热度排名有直表                              |
| `heat_rank.search_heat_rank`                  | 搜索热度排名         | `akshare`                                        | `stock_hot_search_baidu(symbol="A股", date, time)`                                                                   | 搜索热度更适合由百度热搜 / 搜索榜承接                   |
| `market_breadth.up_count`                     | 上涨家数           | `Eastmoney direct route`                         | `Eastmoney stockhotmap / push2.eastmoney.com/api/qt/ulist/get?fields=f104,f105,f106&secids=...`；取 `f104=up_count`   | 全市场横截面统计结果，不是单表直出                      |
| `market_breadth.down_count`                   | 下跌家数           | `Eastmoney direct route`                         | `Eastmoney stockhotmap / push2.eastmoney.com/api/qt/ulist/get?fields=f104,f105,f106&secids=...`；取 `f105=down_count` | 全市场横截面统计结果，不是单表直出                      |
| `market_breadth.flat_count`                   | 平盘家数           | `Eastmoney direct route`                         | `Eastmoney stockhotmap / push2.eastmoney.com/api/qt/ulist/get?fields=f104,f105,f106&secids=...`；取 `f106=flat_count` | 全市场横截面统计结果，不是单表直出                      |
| `market_breadth.limit_up_count`               | 涨停家数           | `akshare`                                        | `stock_zt_pool_em(date) + count(*)`                                                                                 | 当前偏 A 股语义，跨市场使用时需结合 `limit_rule_basis` |
| `market_breadth.limit_down_count`             | 跌停家数           | `akshare`                                        | `stock_zt_pool_dtgc_em(date) + count(*)`                                                                            | 当前偏 A 股语义，跨市场使用时需结合 `limit_rule_basis` |
| `market_breadth.advancing_ratio_pct`          | 上涨占比           | `akshare + local_compute`                        | `up_count / (up_count + down_count + flat_count)` 本地计算                                                              | 全市场横截面统计结果，需要本地派生                      |
| `market_breadth.max_consecutive_limit_up`     | 最大连板数          | `akshare`                                        | `stock_zt_pool_em(date) + max(连板数)`                                                                                 | 当前属于中国市场特有广度指标                         |
| `market_breadth.new_high_count_1m`            | 1个月新高家数        | `akshare + light_aggregation`                    | `stock_rank_cxg_ths(symbol="创月新高") + count(*)`                                                                      | 不拉全市场历史K线；直接取现成创新高榜单并计数                |
| `market_breadth.new_low_count_1m`             | 1个月新低家数        | `akshare + light_aggregation`                    | `stock_rank_cxd_ths(symbol="创月新低") + count(*)`                                                                      | 不拉全市场历史K线；直接取现成创新低榜单并计数                |
| `market_breadth.universe_scope`               | 市场广度样本宇宙       | `Eastmoney direct route + local governance rule` | `Eastmoney` 全市场横截面接口 + 本地样本宇宙定义                                                                                     | 市场广度统计所覆盖的样本宇宙                         |
| `market_breadth.limit_rule_basis`             | 涨跌停规则基础        | `local governance rule`                          | 按 `listing_market / board / security_type` 命中涨跌停规则表                                                                 | 涨跌停类统计所采用的规则基础；非涨跌停市场可为空               |
| `market_breadth.applicable_to_current_market` | 市场广度维度是否适用当前市场 | `local governance rule`                          | 按 `market / asset_type / 是否存在统一 breadth 统计口径` 本地判定                                                                  | 标识市场广度维度是否适用于当前目标市场                    |

***

## 11.9 D9 新闻 / 公告 / 事件

### 11.9.1 维度目的与边界

D9 负责回答的是：**围绕这个目标，最近发生了哪些值得进入分析链的新闻、公告和事件**。

它不是简单“搜几条新闻”，而是要把新闻 / 事件流整理成：

- 可直接阅读的 digest 主文
- 可被程序索引和引用的 sidecar 结构

这一维度主要覆盖三类信息：

1. **entries：新闻 / 公告 / 事件条目**
   - 本地条目 ID
   - 标题、来源、日期、事件时间
   - 事件类型
   - 摘要
   - 证据引用
   - Markdown 锚点
2. **source\_breakdown：来源结构统计**
   - 来源
   - 来源类型
   - 原始条目数 / 有效条目数
3. **digest 聚合字段**
   - 高频主题列表
   - 关联 D9 事件 ID
   - 覆盖窗口

D9 **不负责**：

- 研报 / 评级 / 目标价（那是 D10）
- 社交 / 舆情讨论（那是 D11）
- 外部宏观冲击解释（那是 D16）

因此，D9 的职责是把目标相关正式信息流收束成 digest-first 的事件层，并提供稳定的条目索引和引用能力。

### 11.9.2 主 artifact 形式

> Markdown 主 / digest-first

### 11.9.3 字段冻结矩阵

| 字段                                        | 中文含义        | 冻结技术栈                   | 冻结路由                                                      | 备注                                |
| ----------------------------------------- | ----------- | ----------------------- | --------------------------------------------------------- | --------------------------------- |
| `entries[].entry_id`                      | 本地条目ID      | `mx-search + web/media` | digest `entry_id` 为本地生成主键                                 | digest 渲染 / 索引主键，属于本地生成字段         |
| `entries[].title`                         | 标题          | `mx-search + web/media` | `POST /finskillshub/api/claw/news-search`                 | 检索结果主字段可直接承接 digest entry         |
| `entries[].source`                        | 来源          | `mx-search + web/media` | `POST /finskillshub/api/claw/news-search`                 | 检索结果主字段可直接承接 digest entry         |
| `entries[].md_anchor`                     | Markdown 锚点 | `mx-search + web/media` | `md_anchor` 为 digest 渲染锚点，本地生成                            | digest 渲染 / 索引主键，属于本地生成字段         |
| `entries[].date`                          | 日期          | `mx-search + web/media` | `POST /finskillshub/api/claw/news-search`                 | 检索结果主字段可直接承接 digest entry         |
| `entries[].event_time`                    | 事件时间        | `mx-search`             | `POST /finskillshub/api/claw/news-search`                 | `event_time` 已核准可直接承接字段           |
| `entries[].event_type`                    | 事件类型        | `mx-search + web/media` | `informationType` 粗类 + 本地 re-tag 为 `event_type`           | 当前 `event_type` 过于业务化，需要本地 re-tag |
| `entries[].summary`                       | 摘要          | `mx-search + web/media` | `POST /finskillshub/api/claw/news-search`                 | 检索结果主字段可直接承接 digest entry         |
| `entries[].evidence_refs[]`               | 证据引用列表      | `mx-search + web/media` | `POST /finskillshub/api/claw/news-search` 的命中链接 / 证据 refs | 检索结果主字段可直接承接 digest entry         |
| `source_breakdown[].source`               | 来源          | `mx-search + web/media` | news-search 结果 + 本地 aggregation                           | 属于 digest 聚合统计或跨条目关联              |
| `source_breakdown[].type`                 | 来源类型        | `mx-search + web/media` | news-search 结果 + 本地 aggregation                           | 属于 digest 聚合统计或跨条目关联              |
| `source_breakdown[].item_count`           | 原始条目数       | `mx-search + web/media` | news-search 结果 + 本地 aggregation                           | 属于 digest 聚合统计或跨条目关联              |
| `source_breakdown[].effective_item_count` | 有效条目数       | `mx-search + web/media` | news-search 结果 + 本地 aggregation                           | 属于 digest 聚合统计或跨条目关联              |
| `top_topics[]`                            | 高频主题列表      | `mx-search + web/media` | news-search 结果 + 本地 topic aggregation                     | 属于 digest 聚合统计或跨条目关联              |
| `linked_d9_event_ids[]`                   | 关联新闻事件ID列表  | `mx-search + web/media` | D9 digest `entry_id` 集合 + 本地关联                            | 属于 digest 聚合统计或跨条目关联              |
| `coverage_window`                         | 覆盖窗口        | `mx-search + web/media` | digest 查询时间窗配置，本地写入 `coverage_window`                     | 属于 digest 聚合统计或跨条目关联              |

***

## 11.10 D10 研报 / 机构评级 / 盈利预测

### 11.10.1 维度目的与边界

D10 负责回答的是：**机构怎么看这个标的，给了什么评级、什么目标价、对未来盈利作了什么预测**。

它和 D9 的区别在于：D9 看事件流，D10 看机构研究和研究结论流。

这一维度主要覆盖四类信息：

1. **entries：单篇研报 / 单条机构观点条目**
   - 本地条目 ID
   - 标题、来源、日期、机构名、评级
   - 评级动作
   - 摘要、证据引用、Markdown 锚点
2. **目标价与盈利预测**
   - 目标价
   - FY1 EPS 预测
   - FY2 EPS 预测
3. **预测修正**
   - 预测修正方向
4. **digest 聚合字段**
   - 来源结构统计
   - 高频主题列表
   - 关联 D9 事件 ID
   - 覆盖窗口

D10 **不负责**：

- 新闻 / 公告事件流（那是 D9）
- 社交舆情（那是 D11）
- 宏观冲击解释（那是 D16）

因此，D10 的职责是把“研究机构世界的观点”沉淀成 digest-first 的研究层，既保留条目级信息，也能让下游直接读取机构共识和预测变化。

### 11.10.2 主 artifact 形式

> Markdown 主 / digest-first

### 11.10.3 字段冻结矩阵

| 字段                                        | 中文含义        | 冻结技术栈                      | 冻结路由                                                                       | 备注                              |
| ----------------------------------------- | ----------- | -------------------------- | -------------------------------------------------------------------------- | ------------------------------- |
| `entries[].entry_id`                      | 本地条目ID      | `mx-search + public-combo` | digest `entry_id` 为本地生成主键                                                  | digest 索引字段，本地生成即可              |
| `entries[].title`                         | 标题          | `mx-search + public-combo` | `stock_research_report_em(symbol)`                                         | 研报标题 / 机构 / 评级 / 日期类字段可直接拿      |
| `entries[].source`                        | 来源          | `mx-search + public-combo` | `stock_research_report_em(symbol)`                                         | 研报标题 / 机构 / 评级 / 日期类字段可直接拿      |
| `entries[].md_anchor`                     | Markdown 锚点 | `mx-search + public-combo` | `md_anchor` 为 digest 渲染锚点，本地生成                                             | digest 索引字段，本地生成即可              |
| `entries[].date`                          | 日期          | `mx-search + public-combo` | `stock_research_report_em(symbol)`                                         | 研报标题 / 机构 / 评级 / 日期类字段可直接拿      |
| `entries[].institution`                   | 机构名         | `mx-search + public-combo` | `stock_research_report_em(symbol)`                                         | 研报标题 / 机构 / 评级 / 日期类字段可直接拿      |
| `entries[].rating`                        | 评级          | `mx-search + public-combo` | `stock_research_report_em(symbol)`                                         | 研报标题 / 机构 / 评级 / 日期类字段可直接拿      |
| `entries[].rating_action`                 | 评级动作        | `mx-search + public-combo` | `reportapi.eastmoney.com/report/list` 的 `ratingChange` / 页面过滤项映射           | 第三轮轻量复核未见稳定离散 `rating_action` 列 |
| `entries[].summary`                       | 摘要          | `mx-search + public-combo` | `stock_research_report_em(symbol)`                                         | 研报标题 / 机构 / 评级 / 日期类字段可直接拿      |
| `entries[].evidence_refs[]`               | 证据引用列表      | `mx-search + public-combo` | `stock_research_report_em(symbol)` 命中条目对应的 evidence refs                   | 研报标题 / 机构 / 评级 / 日期类字段可直接拿      |
| `entries[].target_price`                  | 目标价         | `mx-search + public-combo` | `reportapi.eastmoney.com/report/list` 原始字段 `indvAimPriceL / indvAimPriceT` | 已命中目标价，但落在 `headName`，需要轻量字段治理  |
| `entries[].eps_fy1`                       | FY1 EPS 预测  | `mx-search + public-combo` | `stock_research_report_em(symbol)` 的年度盈利预测-收益列                             | FY1/FY2 EPS/收益预测有直列             |
| `entries[].eps_fy2`                       | FY2 EPS 预测  | `mx-search + public-combo` | `stock_research_report_em(symbol)` 的年度盈利预测-收益列                             | FY1/FY2 EPS/收益预测有直列             |
| `entries[].forecast_revision_direction`   | 预测修正方向      | `mx-search + public-combo` | 研报历史记录 + 本地 compare 得出 `forecast_revision_direction`                       | 需要比较本期 vs 上期研报预测值后才能得出“上修/下修”   |
| `source_breakdown[].source`               | 来源          | `mx-search + public-combo` | 研报结果 + 本地 aggregation                                                      | 属于 digest 统计或跨维度关联              |
| `source_breakdown[].type`                 | 来源类型        | `mx-search + public-combo` | 研报结果 + 本地 aggregation                                                      | 属于 digest 统计或跨维度关联              |
| `source_breakdown[].item_count`           | 原始条目数       | `mx-search + public-combo` | 研报结果 + 本地 aggregation                                                      | 属于 digest 统计或跨维度关联              |
| `source_breakdown[].effective_item_count` | 有效条目数       | `mx-search + public-combo` | 研报结果 + 本地 aggregation                                                      | 属于 digest 统计或跨维度关联              |
| `top_topics[]`                            | 高频主题列表      | `mx-search + public-combo` | 研报结果 + 本地 topic aggregation                                                | 属于 digest 统计或跨维度关联              |
| `linked_d9_event_ids[]`                   | 关联新闻事件ID列表  | `mx-search + public-combo` | D9 digest `entry_id` 集合 + 本地关联                                             | 属于 digest 统计或跨维度关联              |
| `coverage_window`                         | 覆盖窗口        | `mx-search + public-combo` | digest 查询时间窗配置，本地写入 `coverage_window`                                      | 属于 digest 统计或跨维度关联              |

***

## 11.11 D11 社交 / 新闻情绪

### 11.11.1 维度目的与边界

D11 负责回答的是：**围绕这个标的，市场在怎么讨论、围绕什么话题争论、整体情绪和立场偏向如何**。

它不是正式新闻事件层，也不是研报层，而是把散落在社交媒体、讨论区、二次传播内容中的情绪与主题聚合起来，形成一个可直接供分析者阅读的 digest-first 舆情层。

这一维度主要覆盖三类信息：

1. **entries：原始讨论/素材条目**
   - 标题、来源、日期、摘要、证据引用
   - 话题、话题范围、情绪/立场、提及次数
   - 本地条目 ID 与 Markdown 锚点
2. **source\_breakdown：来源拆解**
   - 来源 / 来源类型
   - 原始条目数 / 有效条目数
3. **top\_topics：聚类后的高频主题**
   - 话题、范围、立场、提及次数、话题摘要
   - 关联 D9 新闻事件 ID
   - 覆盖窗口

D11 **不负责**：

- 正式新闻与公告事实流（那是 D9）
- 机构评级与盈利预测（那是 D10）
- 宏观外部冲击（那是 D16）

因此，D11 的职责是把“市场怎么聊它”这件事沉淀成稳定的、可被 digest 和侧写的情绪层。

### 11.11.2 主 artifact 形式

> Markdown 主 / digest-first

### 11.11.3 字段冻结矩阵

| 字段                                        | 中文含义        | 冻结技术栈                   | 冻结路由                                                | 备注          |
| ----------------------------------------- | ----------- | ----------------------- | --------------------------------------------------- | ----------- |
| `entries[].entry_id`                      | 本地条目ID      | `mx-search + web/media` | digest `entry_id` 本地生成                              | digest 渲染键  |
| `entries[].title`                         | 标题          | `mx-search + web/media` | `crawler raw item normalizer`                       | 原始素材字段可直接承接 |
| `entries[].source`                        | 来源          | `mx-search + web/media` | `crawler raw item normalizer`                       | 原始素材字段可直接承接 |
| `entries[].md_anchor`                     | Markdown 锚点 | `mx-search + web/media` | `md_anchor` 本地生成                                    | digest 渲染键  |
| `entries[].date`                          | 日期          | `mx-search + web/media` | `crawler raw item normalizer`                       | 原始素材字段可直接承接 |
| `entries[].topic`                         | 话题          | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚合/聚类产物     |
| `entries[].topic_scope`                   | 话题范围        | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚合/聚类产物     |
| `entries[].stance`                        | 情绪/立场       | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚合/聚类产物     |
| `entries[].mention_count`                 | 提及次数        | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚合/聚类产物     |
| `entries[].summary`                       | 摘要          | `mx-search + web/media` | `crawler raw item normalizer`                       | 原始素材字段可直接承接 |
| `entries[].evidence_refs[]`               | 证据引用列表      | `mx-search + web/media` | `crawler raw item normalizer`                       | 原始素材字段可直接承接 |
| `source_breakdown[].source`               | 来源          | `mx-search + web/media` | `sentiment digest + local aggregation`              | 本地统计/关联字段   |
| `source_breakdown[].type`                 | 来源类型        | `mx-search + web/media` | `sentiment digest + local aggregation`              | 本地统计/关联字段   |
| `source_breakdown[].item_count`           | 原始条目数       | `mx-search + web/media` | `sentiment digest + local aggregation`              | 本地统计/关联字段   |
| `source_breakdown[].effective_item_count` | 有效条目数       | `mx-search + web/media` | `sentiment digest + local aggregation`              | 本地统计/关联字段   |
| `top_topics[].topic`                      | 话题          | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚类产物        |
| `top_topics[].topic_scope`                | 话题范围        | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚类产物        |
| `top_topics[].stance`                     | 情绪/立场       | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚类产物        |
| `top_topics[].mention_count`              | 提及次数        | `mx-search + web/media` | `local topic clustering / sentiment tagging`        | 聚类产物        |
| `top_topics[].llm_digest`                 | 话题摘要        | `mx-search + web/media` | `local topic clustering + llm digest summarization` | 聚类产物        |
| `linked_d9_event_ids[]`                   | 关联新闻事件ID列表  | `mx-search + web/media` | `D9 digest entry_id + 本地关联`                         | 本地统计/关联字段   |
| `coverage_window`                         | 覆盖窗口        | `mx-search + web/media` | digest 查询时间窗配置本地写入                                  | 本地统计/关联字段   |

***

## 11.12 D12 事件与制度元数据

### 11.12.1 维度目的与边界

D12 负责回答的是：**除了价格和新闻之外，这个标的还处在什么公司行动、披露日历和交易制度约束之下**。

这一维度不是一般事件新闻，而是结构化的制度/行动元数据层。

补充说明：**在多市场总体系里，D12 也可以继续承接期货 / 商品侧的合约规格、换月与交割规则；但本稿当前正文冻结的是 A 股 phase-1 已验证子树。**

这一维度主要覆盖三类信息：

1. **actions / buybacks / share\_unlocks / other\_corporate\_actions**
   - 分红、送转、回购、解禁等公司行动
2. **earnings\_calendar**
   - 财报披露日历与最新披露状态
3. **trading\_rules**
   - 是否可融资融券、是否可卖空、是否风险警示板
   - 以及各子维度在当前市场下是否适用

D12 **不负责**：

- 普通新闻叙事（那是 D9）
- 财务指标与估值（那是 D3 / D4）
- 盘口与历史价格（那是 D1 / D2）

因此，D12 的职责是把影响交易与解释框架的制度性元数据沉淀成稳定的结构化层。

### 11.12.2 主 artifact 形式

> JSON 主

### 11.12.3 字段冻结矩阵

| 字段                                                       | 中文含义             | 冻结技术栈                                 | 冻结路由                                                                                    | 备注                    |
| -------------------------------------------------------- | ---------------- | ------------------------------------- | --------------------------------------------------------------------------------------- | --------------------- |
| `actions[].announcement_date`                            | 公告日              | `akshare`                             | `stock_fhps_detail_em(symbol)` / `stock_dividend_cninfo(symbol)`                        | `actions` 保持扁平事件列表    |
| `actions[].record_date`                                  | 股权登记日            | `akshare`                             | `stock_fhps_detail_em(symbol)` / `stock_dividend_cninfo(symbol)`                        | `actions` 保持扁平事件列表    |
| `actions[].ex_date`                                      | 除权除息日            | `akshare`                             | `stock_fhps_detail_em(symbol)` / `stock_dividend_cninfo(symbol)`                        | `actions` 保持扁平事件列表    |
| `actions[].cash_dividend_per_share`                      | 每股现金分红           | `akshare`                             | `stock_fhps_detail_em(symbol)` / `stock_dividend_cninfo(symbol)`                        | `actions` 保持扁平事件列表    |
| `actions[].stock_bonus_ratio`                            | 送转比例             | `akshare`                             | `stock_fhps_detail_em(symbol)` / `stock_dividend_cninfo(symbol)`                        | `actions` 保持扁平事件列表    |
| `actions[].status`                                       | 状态/进度阶段          | `akshare`                             | `stock_fhps_detail_em(symbol)` 的 `方案进度`                                                 | 统一回收进度语义              |
| `buybacks[]`                                             | 回购事件列表           | `akshare`                             | `stock_repurchase_em()`                                                                 | 与 `actions[]` 平行      |
| `share_unlocks[]`                                        | 限售解禁事件列表         | `akshare`                             | `stock_restricted_release_detail_em(...)` / `stock_restricted_release_queue_em(symbol)` | 与 `actions[]` 平行      |
| `other_corporate_actions[]`                              | 其他公司行动列表         | `akshare + local normalization layer` | `stock_notice_report()` / `stock_individual_notice_report()` / `stock_tfp_em()` 统一映射    | 多源归并口径                |
| `earnings_calendar.schedule[].report_period`             | 报告期              | `akshare`                             | `stock_report_disclosure(market, period)`                                               | `schedule[]` 为披露日历主列表 |
| `earnings_calendar.schedule[].scheduled_disclosure_date` | 预计披露日/计划披露日      | `akshare`                             | `stock_report_disclosure(market, period)`                                               | `schedule[]` 为披露日历主列表 |
| `earnings_calendar.schedule[].actual_disclosure_date`    | 实际披露日            | `akshare`                             | `stock_report_disclosure(market, period)`                                               | `schedule[]` 为披露日历主列表 |
| `earnings_calendar.schedule[].status`                    | 状态               | `akshare + local derived layer`       | `stock_report_disclosure(...)` 的披露列本地判定 `disclosed/scheduled`                           | 本地派生字段                |
| `earnings_calendar.latest_report_date`                   | 最新报告日            | `akshare + local derived layer`       | `max(actual_disclosure_date)`                                                           | 本地聚合字段                |
| `trading_rules.marginable`                               | 是否可融资融券          | `akshare`                             | `stock_margin_underlying_info_szse(date)` / `stock_margin_ratio_pa(symbol, date)`       | 不同市场制度含义可能不同          |
| `trading_rules.short_selling_allowed`                    | 是否可卖空/融券         | `akshare`                             | `stock_margin_underlying_info_szse(date)` / `stock_margin_ratio_pa(symbol, date)`       | 不同市场制度含义可能不同          |
| `trading_rules.risk_warning_board`                       | 是否风险警示板          | `akshare`                             | `stock_zh_a_st_em()` 按股票代码命中                                                            | 当前主要对应 A 股 ST 语义      |
| `actions.applicable_to_current_market`                   | 公司行动维度是否适用当前市场   | `local governance rule`               | 按 `listing_market / security_type / 是否存在结构化公司行动数据源` 本地判定                                | 适用性治理字段               |
| `earnings_calendar.applicable_to_current_market`         | 财报披露日历维度是否适用当前市场 | `local governance rule`               | 按 `listing_market / security_type / 是否存在结构化披露日历数据源` 本地判定                                | 适用性治理字段               |
| `trading_rules.applicable_to_current_market`             | 交易规则维度是否适用当前市场   | `local governance rule`               | 按 `listing_market / security_type / 是否存在可稳定映射的交易规则` 本地判定                                | 适用性治理字段               |

***

## 11.13 D13 商品专项

### 11.13.1 维度目的与边界

D13 负责回答的是：**当目标本身是商品或商品衍生对象时，库存、基差、仓单、交割等商品特有结构数据如何承接**。

这一维度**正式保留在 D1–D17 体系内**。

但在当前 A 股 phase-1 口径下，D13 被明确冻结为：**当前目标不适用**。

也就是说，A 股 phase-1 下：

- D13 不产出商品专项实体 payload
- 但 D13 不会从外层 contract 中消失
- 只保留 `not_applicable + applicability_context` 的最小占位，避免下游把“不适用”误判成“漏产物”或“schema 被删”

### 11.13.2 主 artifact 形式

> JSON 主（当前仅保留适用性上下文）

### 11.13.3 字段冻结矩阵

| 字段                                                | 中文含义       | 冻结技术栈                   | 冻结路由                                                           | 备注                 |
| ------------------------------------------------- | ---------- | ----------------------- | -------------------------------------------------------------- | ------------------ |
| `applicability_context.applicable`                | 是否适用       | `local governance rule` | `asset_applicability_rule(dimension="D13", target_asset_type)` | A 股 phase-1 冻结为不适用 |
| `applicability_context.reason`                    | 原因         | `local governance rule` | `asset_applicability_rule(...).reason`                         | A 股 phase-1 冻结为不适用 |
| `applicability_context.expected_asset_types[]`    | 预期适用资产类型列表 | `local governance rule` | `dimension_scope_registry("D13").expected_asset_types`         | 保留维度边界说明           |
| `applicability_context.current_target_asset_type` | 当前标的资产类型   | `local governance rule` | `target_context.asset_type`                                    | 保留适用性上下文           |

***

## 11.14 D14 目标市场内部指数 / 基准 / regime 观察

### 11.14.1 维度目的与边界

D14 负责回答的是：**目标所在市场自身的大盘基准、风格基准、内部 regime 与风格轮动信号是什么**。

和 D17 的区别在于：D14 看的是“目标市场内部世界”，D17 看的是“全球 cross-asset 大环境”。

边界补充：**市场 breadth 的原始 schema ownership 当前锁定在 D8；D14 可以消费 breadth 结论参与 regime 观察，但不再承接 breadth 原始字段。**

这一维度主要覆盖三类信息：

1. **broad\_market\_benchmarks**
   - 当前市场主要宽基指数列表及其价格、涨跌幅、量能
2. **style\_benchmarks**
   - 当前市场的成长、价值、红利、小盘等风格基准
3. **internal\_regime\_observation**
   - 市场 regime 提示
   - 成长/价值、红利/成长的风格差
   - 主导风格提示

D14 **不负责**：

- 个股自身行业/概念归属（那是 D5）
- 全球大类资产板（那是 D17）
- 新闻和宏观叙事（那是 D9 / D16）

因此，D14 的职责是让下游知道：目标市场内部当前是偏宽基风险偏好扩张、偏价值、偏成长，还是偏红利和防守。

### 11.14.2 主 artifact 形式

> JSON 主

### 11.14.3 字段冻结矩阵

| 字段                                                                 | 中文含义         | 冻结技术栈                                               | 冻结路由                                                                            | 备注                                   |
| ------------------------------------------------------------------ | ------------ | --------------------------------------------------- | ------------------------------------------------------------------------------- | ------------------------------------ |
| `internal_regime_observation.market_regime_hint`                   | 市场 regime 提示 | `akshare + local derived`                           | `local regime rule aggregation`                                                 | 解释型标签，不是 provider 直出                 |
| `broad_market_benchmarks[]`                                        | 宽基市场基准指数列表   | `local benchmark registry`                          | 按 `target_context.market` 命中本地宽基 registry                                       | 当前市场使用的宽基基准列表                        |
| `broad_market_benchmarks[].canonical_id`                           | 基准指数标准ID     | `local benchmark registry`                          | `local benchmark registry -> canonical_id`                                      | registry 字段                          |
| `broad_market_benchmarks[].symbol`                                 | 基准指数代码       | `local benchmark registry`                          | `local benchmark registry -> symbol`                                            | registry 字段                          |
| `broad_market_benchmarks[].display_name`                           | 基准指数显示名称     | `local benchmark registry`                          | `local benchmark registry -> display_name`                                      | registry 字段                          |
| `broad_market_benchmarks[].market`                                 | 基准指数所属市场     | `local benchmark registry`                          | `local benchmark registry -> market`                                            | registry 字段                          |
| `broad_market_benchmarks[].benchmark_role`                         | 基准指数角色       | `local benchmark registry`                          | `local benchmark registry -> benchmark_role`                                    | 如 `broad / tech / smallcap`          |
| `broad_market_benchmarks[].last_price`                             | 基准指数最新值      | `local benchmark registry + provider adapter`       | cn 走 `stock_zh_index_spot_em()/stock_zh_index_spot_sina()`；hk/us 走 `yfinance` 等 | adapter 分流                           |
| `broad_market_benchmarks[].change_pct`                             | 基准指数涨跌幅      | `local benchmark registry + provider adapter`       | 同上                                                                              | adapter 分流                           |
| `style_benchmarks[]`                                               | 风格基准指数列表     | `local style benchmark registry`                    | 按 `target_context.market` 命中 style registry                                     | 当前市场风格基准列表                           |
| `style_benchmarks[].canonical_id`                                  | 风格指数标准ID     | `local style benchmark registry`                    | `local style benchmark registry -> canonical_id`                                | registry 字段                          |
| `style_benchmarks[].symbol`                                        | 风格指数代码       | `local style benchmark registry`                    | `local style benchmark registry -> symbol`                                      | registry 字段                          |
| `style_benchmarks[].display_name`                                  | 风格指数显示名称     | `local style benchmark registry`                    | `local style benchmark registry -> display_name`                                | registry 字段                          |
| `style_benchmarks[].market`                                        | 风格指数所属市场     | `local style benchmark registry`                    | `local style benchmark registry -> market`                                      | registry 字段                          |
| `style_benchmarks[].style_family`                                  | 风格族          | `local style benchmark registry`                    | `local style benchmark registry -> style_family`                                | 如 `growth / value / dividend / size` |
| `style_benchmarks[].last_price`                                    | 风格指数最新值      | `local style benchmark registry + provider adapter` | cn 走 `stock_zh_index_spot_em()/stock_zh_index_spot_sina()`；hk/us 走 `yfinance` 等 | adapter 分流                           |
| `style_benchmarks[].change_pct`                                    | 风格指数涨跌幅      | `local style benchmark registry + provider adapter` | 同上                                                                              | adapter 分流                           |
| `broad_market_benchmarks[].turnover_amount`                        | 基准指数成交额      | `local benchmark registry + provider adapter`       | 同上                                                                              | 保留旧 D14 量能语义                         |
| `broad_market_benchmarks[].volume_shares`                          | 基准指数成交量      | `local benchmark registry + provider adapter`       | 同上                                                                              | 保留旧 D14 量能语义                         |
| `style_benchmarks[].turnover_amount`                               | 风格指数成交额      | `local style benchmark registry + provider adapter` | 同上                                                                              | 保留旧 D14 量能语义                         |
| `style_benchmarks[].volume_shares`                                 | 风格指数成交量      | `local style benchmark registry + provider adapter` | 同上                                                                              | 保留旧 D14 量能语义                         |
| `internal_regime_observation.growth_vs_value_change_spread_pct`    | 成长-价值涨跌幅差    | `local style benchmark registry + local derived`    | `growth change_pct - value change_pct`                                          | 派生差值                                 |
| `internal_regime_observation.dividend_vs_growth_change_spread_pct` | 红利-成长涨跌幅差    | `local style benchmark registry + local derived`    | `dividend change_pct - growth change_pct`                                       | 派生差值                                 |
| `internal_regime_observation.dominant_style_hint`                  | 主导风格提示       | `local style benchmark registry + local derived`    | `local regime rule aggregation`                                                 | 解释型标签                                |

***

## 11.15 D15 可转债联动 / 转债情绪代理

### 11.15.1 维度目的与边界

D15 负责回答的是：**如果这个标的存在可转债映射，那么转债本身如何反馈市场对正股的风险偏好、溢价状态与交易情绪**。

这是一个严格的条件性维度：先判断是否存在映射，再决定是否展开后续字段。

这一维度主要覆盖四类信息：

1. **mapping**
   - 是否适用
   - 映射来源、映射置信度
   - 正股 / 转债 canonical id 与 symbol
2. **convertible\_snapshot**
   - 转债现价、转股价、转股价值、纯债价值
   - 剩余年限、到期日、信用评级、剩余规模
3. **premium\_metrics**
   - 转股溢价率、纯债溢价率、双低分、到期收益率
4. **linkage\_summary**
   - 正股与转债 1 日表现
   - 强赎 / 回售标记
   - 联动摘要

D15 **不负责**：

- 普通债券/利率体系（那是 D17 的 rates）
- 正股基本面和估值（那是 D3 / D4）

因此，D15 的职责是把“可转债世界对正股的镜像反馈”抽成一个独立、条件性、可解释的结构化层。

### 11.15.2 主 artifact 形式

> JSON 主（条件性维度）

### 11.15.3 字段冻结矩阵

| 字段                                        | 中文含义                         | 冻结技术栈     | 冻结路由                                                                                  | 备注                   |
| ----------------------------------------- | ---------------------------- | --------- | ------------------------------------------------------------------------------------- | -------------------- |
| `mapping.applicable`                      | 是否适用                         | `akshare` | `bond_zh_cov_info_ths()` / `bond_cov_comparison()` 是否命中映射                             | 是否存在转债映射可由主表命中承接     |
| `mapping.mapping_source`                  | `mapping.mapping_source`     | `akshare` | 本地标准化治理字段                                                                             | 本地标准化/置信度治理字段        |
| `mapping.mapping_confidence`              | `mapping.mapping_confidence` | `akshare` | 本地标准化治理字段                                                                             | 本地标准化/置信度治理字段        |
| `mapping.stock_canonical_id`              | 正股标准ID                       | `akshare` | 本地 canonical-id 映射                                                                    | 本地治理字段               |
| `mapping.stock_symbol`                    | 正股代码                         | `akshare` | `bond_zh_cov_info_ths()` / `bond_cov_comparison()`                                    | 映射对可直接拿              |
| `mapping.bond_canonical_id`               | 转债标准ID                       | `akshare` | 本地 canonical-id 映射                                                                    | 本地治理字段               |
| `mapping.bond_symbol`                     | 转债代码                         | `akshare` | `bond_zh_cov_info_ths()` / `bond_cov_comparison()`                                    | 映射对可直接拿              |
| `mapping.bond_display_name`               | 转债名称                         | `akshare` | `bond_zh_cov_info_ths()` / `bond_cov_comparison()`                                    | 映射对可直接拿              |
| `convertible_snapshot.last_price`         | 最新成交价                        | `akshare` | `bond_cov_comparison()` / `bond_zh_cov_info()` / `bond_zh_cov_value_analysis(symbol)` | 主腿可直接取               |
| `convertible_snapshot.conversion_price`   | 转股价                          | `akshare` | `bond_cov_comparison()` / `bond_zh_cov_info()` / `bond_zh_cov_value_analysis(symbol)` | 已命中 `转股价格`           |
| `convertible_snapshot.conversion_value`   | 转股价值                         | `akshare` | `bond_cb_jsl()` 的 `转股价值`                                                              | 已核准直取                |
| `convertible_snapshot.pure_bond_value`    | 纯债价值                         | `akshare` | `bond_zh_cov_value_analysis(symbol)` 最新一行的 `纯债价值`                                     | 已核准直取                |
| `convertible_snapshot.remaining_years`    | 剩余期限                         | `akshare` | `bond_cb_jsl() -> 剩余年限`                                                               | 主腿已可直取               |
| `convertible_snapshot.maturity_date`      | 到期日                          | `akshare` | `bond_cov_comparison()` / `bond_zh_cov_info(symbol, indicator="基本信息")`                | 主腿可直接取               |
| `convertible_snapshot.credit_rating`      | 信用评级                         | `akshare` | `bond_cov_comparison()` / `bond_zh_cov_info(symbol, indicator="基本信息")`                | 主腿可直接取               |
| `convertible_snapshot.outstanding_amount` | 存量余额/剩余规模                    | `akshare` | `bond_cb_jsl() -> 剩余规模`                                                               | 若统一到 CNY 仅需单位归一      |
| `premium_metrics.conversion_premium_pct`  | 转股溢价率                        | `akshare` | `bond_cb_jsl() -> 转股溢价率`                                                              | 已核准直取                |
| `premium_metrics.pure_bond_premium_pct`   | 纯债溢价率                        | `akshare` | `bond_zh_cov_value_analysis(symbol)` 最新一行的 `纯债溢价率`                                    | 已核准直取                |
| `premium_metrics.double_low_score`        | 双低分                          | `akshare` | `bond_cb_jsl() -> 双低`                                                                 | 轻量复核未直接命中，但冻结路由保留该口径 |
| `premium_metrics.yield_to_maturity_pct`   | 到期收益率                        | `akshare` | `bond_cb_jsl() -> 到期税前收益`                                                             | 轻量复核未直接命中，但冻结路由保留该口径 |
| `linkage_summary.stock_change_1d_pct`     | 正股1日涨跌幅                      | `akshare` | `bond_cov_comparison()` / `bond_zh_cov_value_analysis(symbol)`                        | 已直接命中 `正股涨跌幅`        |
| `linkage_summary.bond_change_1d_pct`      | 转债1日涨跌幅                      | `akshare` | `bond_cov_comparison()` / `bond_zh_cov_value_analysis(symbol)`                        | 主腿可直接取               |
| `linkage_summary.strong_redemption_flag`  | 强赎标记                         | `akshare` | `bond_zh_cov_info(symbol)` 的 `IS_REDEEM` / 强赎公告信号                                     | 布尔语义由有效强赎公告承接        |
| `linkage_summary.resale_flag`             | 回售标记                         | `akshare` | `bond_zh_cov_info(symbol, indicator="基本信息")` 的 `IS_SELLBACK`                          | 已冻结为结构化字段            |
| `linkage_summary.linkage_note`            | 联动说明                         | `akshare` | 可转债/正股核心字段本地拼装                                                                        | 本地解释字段               |

***

## 11.16 D16 外部宏观 / 地缘 / 宏观发布 / 政策冲击

### 11.16.1 维度目的与边界

D16 负责回答的是：**目标之外的外部世界，最近发生了哪些宏观、政策、地缘和假期/日历事件，会通过风险偏好、流动性和预期渠道影响这个标的**。

这不是新闻大杂烩，而是一个外部冲击解释层。

这一维度主要覆盖四类信息：

1. **entries：宏观冲击事件条目**
   - 事件 ID、标题、来源、日期、事件时间
   - 区域/国家、类别
   - 影响渠道、受影响市场
   - 摘要、证据引用、Markdown 锚点、单条不确定性标记
2. **source\_breakdown：来源拆解**
3. **digest 聚合字段**
   - 高频主题、关联 D9 事件、覆盖窗口、覆盖状态、不确定性标记
4. **top-level derived\_metrics**
   - 全局风险偏向
   - 紧急度分数
   - 四个分区的 `section_coverage`（macro / policy / holiday / explainer）

D16 **不负责**：

- 个股新闻本体（那是 D9）
- 研报（那是 D10）
- 全球 cross-asset 指数板（那是 D17）

因此，D16 的职责是把“外部宏观冲击如何进入分析上下文”固化成 digest-first 的解释层。

### 11.16.2 主 artifact 形式

> Markdown 主 / digest-first

### 11.16.3 字段冻结矩阵

| 字段                                                        | 中文含义           | 冻结技术栈                              | 冻结路由                                                                                             | 备注                                   |
| --------------------------------------------------------- | -------------- | ---------------------------------- | ------------------------------------------------------------------------------------------------ | ------------------------------------ |
| `entries[].event_id`                                      | 事件ID           | `Jin10 public-only + multi-search` | D16 sidecar 本地主键                                                                                 | digest 渲染字段                          |
| `entries[].title`                                         | 标题             | `Jin10 public-only + multi-search` | `Jin10 route family`                                                                             | 主路由能直接给标题/时间/摘要/证据链接                 |
| `entries[].source`                                        | 来源             | `Jin10 public-only + multi-search` | `Jin10 route family`                                                                             | 主路由能直接给标题/时间/摘要/证据链接                 |
| `entries[].md_anchor`                                     | Markdown 锚点    | `Jin10 public-only + multi-search` | `md_anchor` 本地生成                                                                                 | digest 渲染字段                          |
| `entries[].date`                                          | 日期             | `Jin10 public-only + multi-search` | `Jin10 route family`                                                                             | 主路由能直接给标题/时间/摘要/证据链接                 |
| `entries[].event_time`                                    | 事件时间           | `Jin10 public-only + multi-search` | `Jin10 route family`                                                                             | 主路由能直接给标题/时间/摘要/证据链接                 |
| `entries[].region`                                        | 区域/国家          | `Jin10 public-only + multi-search` | `Jin10 get/event / holiday / xnews + 本地 region tagging`                                          | backup 更像全文搜索，需本地 tagging            |
| `entries[].category`                                      | 类别             | `Jin10 public-only + multi-search` | `Jin10 get/event / holiday / xnews + 本地 category tagging`                                        | backup 更像全文搜索，需本地 tagging            |
| `entries[].impact_channels[]`                             | 影响渠道列表         | `Jin10 public-only + multi-search` | `Jin10 get/event / xnews + web/media enhancement + 本地 impact tagging`                            | 本地 tagging 字段                        |
| `entries[].affected_markets[]`                            | 受影响市场列表        | `Jin10 public-only + multi-search` | `Jin10 get/event / xnews + web/media enhancement + 本地 impact tagging`                            | 本地 tagging 字段                        |
| `entries[].summary`                                       | 摘要             | `Jin10 public-only + multi-search` | `Jin10 route family`                                                                             | 主路由能直接给标题/时间/摘要/证据链接                 |
| `entries[].evidence_refs[]`                               | 证据引用列表         | `Jin10 public-only + multi-search` | `Jin10 jiedu / xnews details / web-media refs`                                                   | 主路由能直接给证据链接                          |
| `entries[].uncertainty_flags[]`                           | 单条事件不确定性标记     | `Jin10 public-only + multi-search` | `event-level uncertainty_flags -> build_d16() sidecar entries[] runtime field`                   | 可选但建议保留；用于提示单条事件证据质量与传导不确定性          |
| `source_breakdown[].source`                               | 来源             | `Jin10 public-only + multi-search` | `Jin10 / multi-search + 本地 aggregation`                                                          | digest 聚合字段                          |
| `source_breakdown[].type`                                 | 来源类型           | `Jin10 public-only + multi-search` | `Jin10 / multi-search + 本地 aggregation`                                                          | digest 聚合字段                          |
| `source_breakdown[].item_count`                           | 原始条目数          | `Jin10 public-only + multi-search` | `Jin10 / multi-search + 本地 aggregation`                                                          | digest 聚合字段                          |
| `source_breakdown[].effective_item_count`                 | 有效条目数          | `Jin10 public-only + multi-search` | `Jin10 / multi-search + 本地 aggregation`                                                          | digest 聚合字段                          |
| `top_topics[]`                                            | 高频主题列表         | `Jin10 public-only + multi-search` | `Jin10 / multi-search + 本地 top-topic aggregation`                                                | digest 聚合字段                          |
| `linked_d9_event_ids[]`                                   | 关联新闻事件ID列表     | `Jin10 public-only + multi-search` | `D9 digest entry_id + 本地关联`                                                                      | digest 聚合字段                          |
| `coverage_window`                                         | 覆盖窗口           | `Jin10 public-only + multi-search` | digest 查询时间窗配置本地写入                                                                               | digest 聚合字段                          |
| `coverage_status`                                         | 覆盖状态           | `Jin10 public-only + multi-search` | D16 sidecar runtime field                                                                        | contract R1                          |
| `derived_metrics.global_risk_bias`                        | 全局风险偏向         | `Jin10 public-only + multi-search` | `macro_bundle.derived_metrics.global_risk_bias -> build_d16() top-level derived_metrics reserve` | D16 sidecar / digest reserve 顶层字段    |
| `derived_metrics.urgency_score`                           | 紧急度分数          | `Jin10 public-only + multi-search` | `macro_bundle.derived_metrics.urgency_score -> build_d16() top-level derived_metrics reserve`    | D16 sidecar / digest reserve 顶层字段    |
| `derived_metrics.section_coverage.macro_releases`         | 宏观发布分区覆盖状态     | `local derived layer`              | `build_d16() -> section_coverage['macro_releases']`                                              | honesty field；区分确实无内容与 source\_gap   |
| `derived_metrics.section_coverage.policy_or_geopolitical` | 政策/地缘分区覆盖状态    | `local derived layer`              | `build_d16() -> section_coverage['policy_or_geopolitical']`                                      | honesty field；供下游判断该板块是否可直接引用        |
| `derived_metrics.section_coverage.holiday_time_context`   | 假期/时间上下文分区覆盖状态 | `local derived layer`              | `build_d16() -> section_coverage['holiday_time_context']`                                        | honesty field；避免把缺失时间上下文误读成“没有节假日因素” |
| `derived_metrics.section_coverage.background_explainers`  | 背景解释分区覆盖状态     | `local derived layer`              | `build_d16() -> section_coverage['background_explainers']`                                       | honesty field；帮助识别解释层是缺失还是确实无保留条目    |
| `uncertainty_flags[]`                                     | 不确定性标记         | `Jin10 public-only + multi-search` | D16 sidecar runtime field                                                                        | contract R1，默认空数组                    |

***

## 11.17 D17 全球市场联动 / 全球 regime / factor board

### 11.17.1 维度目的与边界

D17 负责回答的是：**当前全球股指、股指期货、波动率、美元、利率、商品和 ETF 资金流共同描绘出的跨资产大环境是什么**。

和 D14 的区别在于：D14 是目标市场内部板，D17 是全球跨资产板。

这一维度主要覆盖八类信息：

1. **equity\_indices：全球权益指数列表**
2. **index\_futures：全球股指期货列表**
3. **volatility：波动率指标（当前核心为 VIX）**
4. **fx：美元指数**
5. **rates：美债 2Y / 10Y 等关键利率**
6. **commodities：黄金、白银、原油等全球商品价格板**
7. **etf\_flows / relative\_value\_factors / derived\_metrics**
   - ETF 资金流
   - 跨资产相对价值因子
   - 全局风险模式等板级派生指标
8. **honesty / reliability layer**
   - `block_coverage`：各 block 覆盖状态
   - `unresolved_items`：已知但未完全收口的问题说明

D17 **不负责**：

- 单一市场内部风格轮动（那是 D14）
- 个股新闻和舆情（那是 D9 / D11）

因此，D17 的职责是给下游一个全球 cross-asset 背景板，让目标标的可以被放回真正的全球风险环境中理解。

### 11.17.2 主 artifact 形式

> JSON 主

### 11.17.3 字段冻结矩阵

| 字段                                              | 中文含义          | 冻结技术栈                                   | 冻结路由                                                                                                    | 备注                                                     |
| ----------------------------------------------- | ------------- | --------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `equity_indices[].symbol`                       | 代码/交易符号       | `yfinance + akshare`                    | `yfinance.download(tickers)` / `akshare.index_global_spot_em()`                                         | `equity_indices` 保持列表                                  |
| `equity_indices[].display_name`                 | 显示名称          | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 来自全局板输入聚合                                              |
| `equity_indices[].target_market`                | 目标市场          | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 缺失时默认 `global`                                         |
| `equity_indices[].price_like.latest_value`      | 最新值           | `yfinance + akshare`                    | `yfinance` 最后收盘 / `akshare.index_global_spot_em()` 最新值                                                  | 落在 `price_like` 块                                      |
| `equity_indices[].region`                       | 区域            | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 来自全局板输入聚合                                              |
| `equity_indices[].price_like.change_5d`         | 5日涨跌幅         | `yfinance + local derived layer`        | `yfinance.download(period>=10d) -> local 5d return`                                                     | 历史窗口本地计算                                               |
| `equity_indices[].price_like.change_20d`        | 20日涨跌幅        | `yfinance + local derived layer`        | `yfinance.download(period>=1mo) -> local 20d return`                                                    | 历史窗口本地计算                                               |
| `equity_indices[].price_like.change_60d`        | 60日涨跌幅        | `yfinance + local derived layer`        | `yfinance.download(period>=3mo) -> local 60d return`                                                    | 历史窗口本地计算                                               |
| `equity_indices[].price_like.vs_ma20_pct`       | 相对MA20偏离      | `yfinance + local derived layer`        | `yfinance.download(period>=1mo) -> local MA20 deviation`                                                | 本地计算                                                   |
| `equity_indices[].price_like.vs_ma60_pct`       | 相对MA60偏离      | `yfinance + local derived layer`        | `yfinance.download(period>=3mo) -> local MA60 deviation`                                                | 本地计算                                                   |
| `index_futures[].symbol`                        | 代码/交易符号       | `akshare`                               | `futures_global_spot_em()` 的 `symbol`                                                                   | `index_futures` 保持列表                                   |
| `index_futures[].display_name`                  | 显示名称          | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 来自全局板输入聚合                                              |
| `index_futures[].last`                          | 最新值           | `akshare`                               | `futures_global_spot_em()` 最新值列                                                                         | 当前 runtime 用 `last`                                    |
| `index_futures[].change_pct`                    | 1日涨跌幅         | `akshare`                               | `futures_global_spot_em()` 涨跌幅列                                                                         | 当前 runtime 用 `change_pct`                              |
| `index_futures[].region`                        | 区域            | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 来自全局板输入聚合                                              |
| `volatility.vix.last`                           | 最新值           | `yfinance + FRED`                       | `yfinance.download("^VIX")` 最后收盘；fallback `FRED VIXCLS`                                                 | 当前 D17 `vix` 用 `last`                                  |
| `volatility.vix.change_pct`                     | 涨跌幅           | `yfinance + FRED + local derived layer` | `yfinance` 1d pct change；fallback `FRED` 最新两期本地计算                                                       | 当前 D17 `vix` 用 `change_pct`                            |
| `fx.dxy.last`                                   | 最新值           | `akshare`                               | `akshare.index_global_spot_em()` 命中美元指数最新值                                                              | 当前 D17 `dxy` 用 `last`                                  |
| `fx.dxy.change_pct`                             | 涨跌幅           | `akshare`                               | `akshare.index_global_spot_em()` 命中美元指数涨跌幅                                                              | 当前 D17 `dxy` 用 `change_pct`                            |
| `rates.us2y.last`                               | 最新利率值         | `FRED`                                  | `fred/series/observations` 最新值（`DGS2`）                                                                  | 当前 D17 `rates` 用 `last`                                |
| `rates.us2y.as_of_date`                         | 截至日期/观察日期     | `FRED`                                  | `fred/series/observations` 最新日期（`DGS2`）                                                                 | 观测日期可直接取                                               |
| `rates.us10y.last`                              | 最新利率值         | `FRED`                                  | `fred/series/observations` 最新值（`DGS10`）                                                                 | 当前 D17 `rates` 用 `last`                                |
| `rates.us10y.as_of_date`                        | 截至日期/观察日期     | `FRED`                                  | `fred/series/observations` 最新日期（`DGS10`）                                                                | 观测日期可直接取                                               |
| `relative_value_factors.gold_silver_ratio`      | 金银比           | `local derived layer`                   | `commodities[].last` 中 Gold / Silver 比值                                                                 | 本地派生                                                   |
| `relative_value_factors.us10y_minus_us2y_bps`   | 10Y-2Y 利差(bp) | `local derived layer`                   | `(rates.us10y.last - rates.us2y.last) * 100`                                                            | 本地派生                                                   |
| `relative_value_factors.brent_wti_spread`       | Brent-WTI 价差  | `local derived layer`                   | `commodities[].last` 中 Brent - WTI                                                                      | 本地派生                                                   |
| `commodities[].symbol`                          | 商品代码          | `akshare`                               | `futures_global_spot_em()` 的 `symbol`                                                                   | `commodities[]` 统一列表字段                                 |
| `commodities[].display_name`                    | 商品显示名称        | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 来自全局板输入聚合                                              |
| `commodities[].category`                        | 商品类别          | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 来自全局板输入聚合                                              |
| `commodities[].last`                            | 最新值           | `akshare`                               | `akshare.futures_global_spot_em()` 最新值列                                                                 | 当前 D17 `commodities` 用 `last`                          |
| `commodities[].change_pct`                      | 涨跌幅           | `akshare`                               | `akshare.futures_global_spot_em()` 涨跌幅列                                                                 | 当前 D17 `commodities` 用 `change_pct`                    |
| `etf_flows[].symbol`                            | ETF 代码        | `Jin10 DataCenter ETF`                  | `Jin10 ETF spec symbol`                                                                                 | GLD / SLV 由条目值区分                                       |
| `etf_flows[].display_name`                      | ETF 显示名称      | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 来自全局板输入聚合                                              |
| `etf_flows[].metric`                            | 指标语义          | `local aggregation contract`            | `D17 global board input aggregation`                                                                    | 当前来自全局板输入聚合                                            |
| `etf_flows[].latest_value`                      | 最新持仓吨数/最新值    | `Jin10 DataCenter ETF`                  | `Jin10 reports/list_v2` 最新行 `总库存`                                                                       | 项目真实保留 `latest_value`                                  |
| `etf_flows[].change_1d`                         | 1日变化          | `Jin10 DataCenter ETF`                  | `Jin10 reports/list_v2` 最新行 `增持/减持`                                                                     | 项目真实保留 `change_1d`                                     |
| `etf_flows[].as_of_date`                        | 截至日期          | `Jin10 DataCenter ETF`                  | `Jin10 reports/list_v2` 最新行 `日期`                                                                        | 项目真实保留 `as_of_date`                                    |
| `derived_metrics.global_risk_mode`              | 全局风险模式        | `local derived layer`                   | `D17 global board local derived layer`                                                                  | board-level reserve 字段                                 |
| `derived_metrics.asia_open_pressure`            | 亚洲开盘压力        | `local derived layer`                   | `D17 global board local derived layer`                                                                  | board-level reserve 字段                                 |
| `derived_metrics.commodity_shock_signal`        | 商品冲击信号        | `local derived layer`                   | `D17 global board local derived layer`                                                                  | board-level reserve 字段                                 |
| `block_coverage.equity_indices`                 | 股指块覆盖状态       | `local derived layer`                   | `providers.global_regime._block_coverage_status('equity_indices', ...)`                                 | honesty field；判断全球股指块是否可作 regime 主证据                   |
| `block_coverage.index_futures`                  | 股指期货块覆盖状态     | `local derived layer`                   | `providers.global_regime._block_coverage_status('index_futures', ...)`                                  | honesty field；避免把 partial futures 块误当完整先行指标            |
| `block_coverage.volatility`                     | 波动率块覆盖状态      | `local derived layer`                   | `providers.global_regime._block_coverage_status('volatility', ...)`                                     | honesty field；帮助判断 VIX/backup 是否足够支撑风险偏好结论             |
| `block_coverage.fx`                             | 外汇块覆盖状态       | `local derived layer`                   | `providers.global_regime._block_coverage_status('fx', ...)`                                             | honesty field；区分 DXY 完整可用还是仅 broad USD proxy / partial |
| `block_coverage.rates`                          | 利率块覆盖状态       | `local derived layer`                   | `providers.global_regime._block_coverage_status('rates', ...)`                                          | honesty field；帮助判断美债利率块是否足以支撑风险模式判断                    |
| `block_coverage.commodities`                    | 商品块覆盖状态       | `local derived layer`                   | `providers.global_regime._block_coverage_status('commodities', ...)`                                    | honesty field；避免缺少关键商品时仍强行解释 commodity shock           |
| `block_coverage.etf_flows`                      | ETF 资金流块覆盖状态  | `local derived layer`                   | `providers.global_regime._block_coverage_status('etf_flows', ...)`                                      | honesty field；若 source\_gap/partial，不应把资金流确认当强证据       |
| `block_coverage.relative_value_factors`         | 相对价值因子块覆盖状态   | `local derived layer`                   | `providers.global_regime._block_coverage_status('relative_value_factors', ...)`                         | honesty field；帮助判断 local derived 因子是否具备足够输入支撑          |
| `unresolved_items.exact_dxy_history.status`     | DXY 精确历史问题状态  | `local derived layer`                   | `providers.global_regime._build_unresolved_items() -> unresolved_items['exact_dxy_history'].status`     | known gap；不能把 DXY 历史腿当成完全稳定                            |
| `unresolved_items.exact_dxy_history.note`       | DXY 精确历史问题说明  | `local derived layer`                   | `providers.global_regime._build_unresolved_items() -> unresolved_items['exact_dxy_history'].note`       | known gap note；解释为何 broad USD proxy 必须保持 proxy 标记      |
| `unresolved_items.vix_backup_depth.status`      | VIX 备用深度问题状态  | `local derived layer`                   | `providers.global_regime._build_unresolved_items() -> unresolved_items['vix_backup_depth'].status`      | known gap；标识 backup 路径弱于 primary path                  |
| `unresolved_items.vix_backup_depth.note`        | VIX 备用深度问题说明  | `local derived layer`                   | `providers.global_regime._build_unresolved_items() -> unresolved_items['vix_backup_depth'].note`        | known gap note；供下游在 volatility partial 时降低置信度          |
| `unresolved_items.wti_history_stability.status` | WTI 历史稳定性问题状态 | `local derived layer`                   | `providers.global_regime._build_unresolved_items() -> unresolved_items['wti_history_stability'].status` | known gap；仅在 WTI history\_status 为 partial 时保留该项       |
| `unresolved_items.wti_history_stability.note`   | WTI 历史稳定性问题说明 | `local derived layer`                   | `providers.global_regime._build_unresolved_items() -> unresolved_items['wti_history_stability'].note`   | known gap note；提醒 commodity 解释不能把 WTI 历史腿当成完全稳定        |

***

## 12. 一句话收口

> **finance-data-collector 最终要交付的，不是零散抓取能力，而是一套能把多市场、多维度信息稳定组织成标准化分析输入的正式数据底座。**

