# Finance Data Collector A/H P1 基础设计 Spec

- 状态：待评审 Draft
- 日期：2026-04-19
- 项目：`finance-data-collector`
- 下游消费方：`invest-analysis`
- 范围类型：Greenfield 底座 + agent-facing 产品外形
- 语言说明：英文版是执行真源，中文版是人工审阅镜像

## 1. 文档目的

这份 spec 定义 `finance-data-collector` 项目的第一阶段正式实施目标。

它**不是**“在一个已经建好的底座外再包一层 CLI”的薄封装 spec。就当前项目实际状态而言，底层 substrate、artifact runtime、CLI 外形、agent-facing skill 形态，都还没有真正落地实现。

因此，这份 spec 同时覆盖两层内容：

1. **底座层**：此前 v2 PRD / contract 文档里描述过、但尚未真正落地的运行时底座；
2. **产品层**：最终暴露给 agent 的 `CLI + SKILL.md + references` 外形。

## 2. 继承文档与继承原则

本 spec 继承以下设计资产中的有效语义，但允许为了 CLI / skill 产品化而重组其结构：

- `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`

继承原则：

- 保留有效语义；
- 保留有价值的 artifact 概念；
- 保留 D1~D17 作为完整设计词表；
- **不**把旧文档里的文件形状、目录形状、文档边界视为不可改动的圣经。

## 3. 问题定义

我们需要一个面向 A 股 / H 股的第一阶段数据底座，且这个底座最终要能干净地服务 agent 工作流。

系统必须支持：

- A 股 + H 股优先；
- 在支持资产族内的任意目标解析；
- D1~D17 在设计层面的全量覆盖；
- 当某项不可得 / 不适用 / 仍是 gap 时，必须诚实表达；
- 大数据与复杂数据默认本地落盘；
- 一个薄的 CLI 控制面，负责编排、定位、drill-down；
- 一个 agent-facing 的 skill 层，教 LLM 怎么使用 CLI 与本地 artifacts。

系统不能退化成这两种错误形态：

1. 一个巨大的僵硬规则引擎；
2. 一个把海量数据直接从 CLI stdout 吐给模型的数据洪流口。

## 4. 产品形态

P1 的最终产品形态是：

1. **本地 substrate**：负责抓取、归一化、artifact 持久化与证据留痕；
2. **薄 CLI**：负责 orchestration 与 lookup；
3. **`SKILL.md` + references**：负责 agent-facing 的使用说明。

所以，这个项目本质上是一个**skill-backed 的数据系统**，不是脚本堆，也不是裸 artifact 文件树。

## 5. 顶层设计原则

### 5.1 底座优先

这一阶段里，底座比 CLI 表面更重要。

原因：

- 当前项目实际缺的是 substrate 本身；
- CLI 和 skill 在底座成型后反而是更轻的一层；
- agent 的可用性建立在底座可信之上。

### 5.2 产品边界上坚持 skill-first

虽然实施顺序上底座优先，但最终对外的产品边界仍必须是：

- CLI 负责调用；
- `SKILL.md` 负责 usage contract；
- references 负责补充工作流说明。

### 5.3 薄 CLI，本地数据面

CLI 是**控制面**，不是大数据返回面。

CLI 默认只应返回轻量信息，例如：

- status，
- run id，
- target context，
- coverage summary，
- short explanation，
- refs / paths / handles。

大块、复杂的数据继续留在本地 artifacts 中。

### 5.4 轻治理，不做重型规则引擎

P1 该冻结的是：

- 硬边界，
- 最小 contract，
- 诚实输出纪律，
- 稳定的运行时角色分工。

P1 **不**应建设庞大的 `market × asset_type × dimension` 硬判定机器。

在轻量护栏内，允许 LLM 做柔性判断。

### 5.5 honesty-first 输出纪律

P1 允许不完整，但不允许含糊。

系统可以返回 gap、not_applicable、failure，但必须把状态分清楚。

### 5.6 from-scratch 运行基线

P1 默认每次都**从零开始跑**。

不要求复用检查、freshness 判定、增量更新等复杂度。

## 6. 范围

### 6.1 市场范围

P1 主市场范围固定为：

- **A 股**
- **港股 / H 股**

这是本 spec 唯一的主市场范围。

### 6.2 目标范围

P1 支持在支持资产族内做任意目标解析。

主目标资产族为：

- `equity`
- `index`
- `ETF`

`convertible_bond` 在 P1 中**不是**完整的一等目标族，而主要通过 **D15 联动语义** 出现在股票目标的上下文里。

### 6.3 资源边界

P1 假设：

- 主路线采用 **free / public-first**；
- 默认优先使用已在前序调研中验证过可免费工作的路线；
- A/H 主线默认不依赖付费 service account 或终端授权。

fallback 可以存在，但必须显式，且不能暗中改变主设计口径。

## 7. 完整维度词表

完整设计词表仍然是 **D1~D17**。

本 spec 不会通过“假装某些维度不存在”来把系统缩成 partial 子集。

相反，系统在设计上既要保留 D1~D17 的完整意识，也要冻结一张 **P1 delivery matrix**，避免实施计划滑向两种互相冲突的理解。

按实现语义，可分为三组：

### 7.1 结构化数据优先维度

这组维度主要面向结构化底座产物：

- D1 行情 / 快照
- D2 历史 / 分时窗口
- D3 基本面 / 发行人信息
- D4 估值 / 财务比率
- D5 行业 / 板块 / 概念 / peer context
- D6 资金流
- D7 市场结构类
- D8 市场热度 / 情绪代理
- D12 事件 / 制度元数据
- D14 市场内部 benchmark / 宽度
- D15 可转债联动上下文
- D17 全球 regime / factor board

### 7.2 digest-first 维度

这组维度主要是 digest + evidence-ref：

- D9 新闻 / 公告 / 事件
- D10 研报 / 评级 / 预测 digest
- D11 情绪 digest
- D16 外部宏观 / 地缘 / 政策冲击上下文

### 7.3 条件性 / 专项维度

- D13 商品专项仍是完整设计词表的一部分，但不是 P1 A/H 主线优先能力；
- D15 天生是条件性维度，绝不能被伪装成普适维度。

### 7.4 P1 delivery matrix

为了让实施规划不再漂移，每个维度在 P1 必须且只能落入以下三类之一：

- `must_implement`：P1 必须建设真实 runtime path 与 artifact contract。具体某次运行可以返回 `source_gap`、`runtime_failed` 等诚实状态，但维度本身不能被 defer。
- `conditional_must_implement`：P1 必须建设 runtime path 与 artifact contract，但只对业务语义匹配的目标生效。对不匹配目标，应返回 `not_applicable`，不能静默省略。
- `deferred_runtime`：该维度保留在完整设计词表中，但 P1 不要求 mandatory runtime builder。

| 维度 | P1 基线 | 规划说明 |
|---|---|---|
| D1 | `must_implement` | 核心行情 / snapshot 基线 |
| D2 | `must_implement` | 核心历史 / 时间窗基线 |
| D3 | `must_implement` | 支持 equity 目标时的 issuer-style 基线 |
| D4 | `must_implement` | 估值 / ratio 基线 |
| D5 | `must_implement` | 行业 / 板块 / 概念上下文基线 |
| D6 | `must_implement` | A/H 支持路线内的资金流基线 |
| D7 | `conditional_must_implement` | 强 A 股语义；不匹配目标必须返回 `not_applicable` 或显式 gap |
| D8 | `must_implement` | 市场热度 / 情绪代理基线 |
| D9 | `must_implement` | digest-first 新闻 / 事件基线 |
| D10 | `must_implement` | digest-first 研报 / 评级基线 |
| D11 | `must_implement` | digest-first 情绪基线 |
| D12 | `must_implement` | 事件 / 制度元数据基线 |
| D13 | `deferred_runtime` | 保留 contract slot，但 P1 不要求 mandatory runtime builder |
| D14 | `must_implement` | 目标市场 benchmark / breadth 基线 |
| D15 | `conditional_must_implement` | 仅在存在可转债联动语义时生效 |
| D16 | `must_implement` | 外部宏观 / 政策冲击上下文基线 |
| D17 | `must_implement` | 全球 regime / factor board 基线 |

这张矩阵是实施规划时的 scope 真相源：

- P1 **不是**“每个维度都要对每个目标做到很丰富”；
- P1 也**不是**“只搭个壳，把维度实现留空”；
- P1 **是**“对每个维度冻结交付基线，并要求诚实状态表达”。

### 7.5 P1 target-family × dimension applicability matrix

为了进一步防止 planner 自由发挥，P1 还要冻结一张针对代表性目标类的紧凑 applicability matrix。

图例：

- `A` = P1 应产出 artifact
- `C` = 条件性应产出 artifact；若条件不满足，应返回 `not_applicable`
- `G` = 业务语义成立，但受市场 / source 约束；builder 必须存在，但运行时可返回 artifact 或诚实 `source_gap`
- `N` = P1 默认 `not_applicable`
- `D` = P1 runtime 明确 defer

| 目标类 \ 维度 | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | D11 | D12 | D13 | D14 | D15 | D16 | D17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A 股 equity | A | A | A | A | A | A | A | A | A | A | A | A | D | A | C | A | A |
| H 股 equity | A | A | A | A | A | G | N | A | A | G | A | A | D | A | N | A | A |
| Index | A | A | N | G | A | N | N | A | A | N | A | A | D | A | N | A | A |
| ETF | A | A | A | G | A | A | G | A | A | G | A | A | D | A | N | A | A |

适用性说明：

- 对 `ETF`，D3 指 fund / manager / product basics 风格的基础信息，而不是 corporate issuer fundamentals。
- 对 `Index`，D4 允许采用 index-level aggregate / proxy valuation 语义；如果免费路线拿不到，应返回诚实 `source_gap`，而不是 `not_applicable`。
- 对 `H 股 equity`，D6 与 D10 明确冻结为 `G` 而不是 `N`：它们仍属于 P1 runtime 意图的一部分，只是 planner 必须预留 source-availability 不确定性。
- 对 `ETF`，D7 冻结为 `G`：只要交易所 / 产品语义支持，就应有 runtime path；若免费路线薄弱，可返回诚实 gap。
- 对 D15，只有存在可转债联动语义的 A 股 equity 才应产出 artifact；其余目标必须返回 `not_applicable`。
- 若继承的 v2 文档里有更宽泛的语义讨论，发生冲突时以本节 7.5 作为 P1 planning surface 的权威口径。

## 8. 分层架构

P1 分三层：

### 8.1 Layer A — Substrate / 本地真相层

这一层负责：

- target normalization，
- canonical identity resolution，
- source routing，
- provider adapters，
- dimension builders，
- artifact persistence，
- evidence storage，
- run-level indexing。

这层才是 P1 真正的工程核心。

### 8.2 Layer B — Thin CLI facade

这一层负责：

- orchestration，
- status lookup，
- artifact location，
- 轻量读取，
- gap / fallback / failure 的解释。

这层不能膨胀成一个全功能数据仓库接口。

### 8.3 Layer C — Agent-facing skill guidance

这一层负责：

- 告诉 agent 什么时候用这个项目；
- 该用哪类 CLI 动作；
- 轻量结果该怎么看；
- 什么时候继续 locate / read / explain；
- 遇到缺口时怎样解释而不是乱猜。

## 9. 底座设计（Greenfield 实施目标）

因为项目还没真正实现，所以 P1 必须把此前 v2 文档里描述过的 substrate 概念真正建出来。

### 9.1 必须存在的共享 / 运行时对象

P1 substrate 必须落实以下概念：

- `shared_canonical_identity_registry`
- `request`
- `artifact_index`
- `shared_snapshot`
- `dimensions/*`
- `rule_packet` 的 contract reservation：即稳定的下游 handoff 语义，以及当下游需要时可寻址的输出位置

这些名字可以在实现时微调，但它们的**职责语义**必须存在。

### 9.2 各对象职责

#### `shared_canonical_identity_registry`

职责：

- 归一化 target identity 的单一真源；
- 跨维度 join 的主键边界；
- provider symbol 映射的间接层。

#### `request`

职责：

- 定义本轮 run 在尝试构建什么；
- 记录 target、意图、时间窗、运行选项。

#### `artifact_index`

职责：

- 发现层；
- run 级 manifest；
- 连接 CLI locate/read 与真实本地文件。

#### `shared_snapshot`

职责：

- 作为共享分析视图；
- 不应是一整坨仓库 dump；
- 应优先承载高价值、跨维度、压缩后的共享上下文。

#### `dimensions/*`

职责：

- 维度级 canonical artifacts；
- 依据维度语义，分为 structured-first 或 digest-first。

#### `rule_packet`

职责：

- 作为面向特定 consumer / master 的保留下游 handoff 单元；
- 当下游 consumer 真正请求 packetized output 时，可按需生成；
- **不是** P1 最早主链验收里“每次 run 都必须默认生成”的 artifact；
- 继续服务下游；
- 但不能反过来统治整个架构。

### 9.3 Shared asset 边界纪律

仅仅“有这些对象”还不够；它们的边界语义也必须冻结。

#### `shared_canonical_identity_registry` 边界

- 它是 **run 外共享真源**，不是某次 run 内部的临时 scratch artifact。
- 写入责任属于 identity resolution / adapter onboarding 路径。
- dimension builder、packet builder、CLI reader、下游 consumer 默认都是**读取方**，不是临时改写方。
- ticker / symbol 这类兼容输入柄可以出现在部分对象里，但 route / join 的主语义必须继续锚定在 canonical identity 上。

#### `request` 边界

- 它是 run 的 fail-fast 输入定义。
- ticker / alias 这类输入柄可以存在，但 route / join / build 前必须先解析成 canonical identity。
- `request` 不应依赖会悄悄改变运行语义的顶层默认补值。

#### `artifact_index` 边界

- 它不只是文件清单。
- 它至少要保留 artifact discoverability、inclusion visibility、source / as-of visibility（若相关）、以及 locate/read/packet planning 所需的 consumer-routing 语义。
- 它是围绕 artifact 的发现 / 编排索引，不是 artifact 本体的替身。

#### `shared_snapshot` 边界

- 它仍然是由 run 产物组装出来的共享分析视图。
- 它不能退化成只有路径的空 manifest。
- 它也不能膨胀成仓库 dump；应只承载下游需要的高价值 summary + refs。

### 9.4 Downstream handoff 与读取边界纪律

- 当请求 packetized output 时，`rule_packet` 仍是直接面向下游的 handoff shape。
- `artifact_index` 是发现 / 编排索引，**不是** child 默认直接分析输入。
- `shared_snapshot` 是共享分析视图，**不是** `dimensions/*` 全目录的自由浏览替身。
- packet builder 可以读取 `shared_snapshot` 与选定的 dimension artifacts 来裁 packet。
- 下游 reader 不得自由扫 `dimensions/*`；原始 artifact 读取应通过显式 allowlist refs，也就是等价于 `input_refs.artifacts` 的语义边界。

### 9.5 Artifact 真相规则

Artifacts 是**数据面**，是本地真相源。

CLI 和 skill 是围绕这个真相层工作的控制与消费界面。

### 9.6 形状可演化规则

此前 v2 文档并不是按 CLI + skill-first 的产品形态写的。

因此：

- 语义连续性重要；
- 旧目录 / 文件形状没有神圣性；
- 只要能提升 substrate 清晰度、CLI 易用性或 skill 适配性，就允许内部重组。

## 10. 运行时 Artifact 策略

### 10.1 Canonical 本地落盘

大而复杂的数据必须留在本地。

包括：

- 结构化维度数据，
- 大 JSON block，
- digest markdown，
- evidence cache，
- 需要时保留的 raw / semi-raw 采集结果。

### 10.2 CLI 默认不直接输出完整 artifacts

CLI 不应默认吐出：

- 巨大的 JSON，
- 长新闻正文，
- 大研报 payload，
- 全量多维数据包。

正确做法是：

- 先落本地；
- CLI 返回轻量控制面结果；
- 再通过 refs / paths / handles 去做后续读取。

### 10.3 维度输出模式

P1 至少支持两类 substrate 产物模式：

#### structured-first

适用于 D1/D2/D3/D4/D5/D6/D7/D8/D12/D14/D15/D17。

每个 canonical structured artifact 都必须保留一层最小 metadata reserve，保证运行时结果可解释、可审计。至少应保留：

- 稳定的 artifact identity / ref，
- run / target / dimension traceability，
- 有意义时的 time-range / as-of 语义，
- `coverage_status`，
- source visibility，
- 需要时的 missing-cause / uncertainty flags。

#### digest-first + sidecar index

适用于 D9/D10/D11/D16。

digest 是人和 LLM 首先看的对象；
sidecar index 是系统用于引用与定位的对象。

sidecar 不是装饰件。它至少要保留：

- sidecar entry 回链到人类可读 digest 的能力（例如 `md_anchor` 或等价机制），
- `coverage_status`，
- source visibility，
- 结构化的 `derived_metrics` reserve，
- `locate` / `read` / `explain` 需要的 uncertainty / state-cause 字段。

### 10.4 D16 / D17 planning baseline reserve

P1 必须把以下 D16 / D17 planning 语义继续保留清楚。

#### D16 baseline

- 标准运行形态仍然是 **main digest + sidecar index**，不是自由发挥的 macro essay。
- sidecar 应保留结构化的 impact / explainability 切片，例如 `impact_channels`、`affected_markets`，以及可推导时的 urgency / risk-bias 类字段。
- 如果某字段暂时无法稳定推导，应在 artifact 里保留为 uncertainty 或 unresolved，而不是直接静默删槽位。

#### D17 baseline

- D17 仍然是结构化 **global regime / factor board**，不是松散的 context appendix。
- 规划基线继续保留八个核心 block：`equity_indices`、`index_futures`、`volatility`、`fx`、`rates`、`commodities`、`etf_flows`、`relative_value_factors`。
- bridge index 语义继续显式挂在 `equity_indices` 内；D17 不能塌回一个重复 D14 的市场内宽度板。
- `relative_value_factors` 继续是 local-derived 的正式责任，不是 provider 不方便时可以顺手砍掉的尾巴。

#### D16 / D17 governance reserve

- unresolved item 必须通过显式 activation-policy 语义治理，不能静默消失。
- 具体文件名可以继续演化，但 planning surface 应保留 provider-priority 与 provider-health 这类支持资产所代表的治理语义。
- 这些治理 / 支撑资产 **不需要** 统治最早期 CLI happy path，但它们仍然是正式 implementation planning input。

## 11. CLI 设计

### 11.1 CLI 的职责

CLI 存在的意义，是让 substrate 可操作、可定位、可编排。

它的职责不是替代 artifacts，也不是从终端直接充当数据仓库出口。

### 11.2 最小命令族

P1 冻结以下命令语义：

- `resolve`
- `run`
- `status`
- `locate`
- `read`
- `explain`

具体命令行语法可以在实施计划里再细化，但这些语义族必须存在。

### 11.3 各命令语义

#### `resolve`

职责：

- 归一化任意 A/H 目标输入；
- 判断市场与支持的目标族；
- 暴露歧义。

#### `run`

职责：

- 从零触发当前目标与范围的数据获取 / 构建。

#### `status`

职责：

- 查看 run 状态；
- 查看当前 coverage；
- 查看哪些已产出、哪些没有。

#### `locate`

职责：

- 把 target / dimension / run 映射到本地 artifact ref 与 path。

#### `read`

职责：

- 轻量读取本地 artifacts 的片段或摘要；
- 不返回大块全量数据。

#### `explain`

职责：

- 解释 not_applicable / gap / fallback / failure 等情况；
- 说明为什么当前维度或当前路线会这样表现。

### 11.4 轻量输出 contract

CLI 默认输出应该短、小、稳。

典型结果只需要承诺：

- action
- ok / status
- target_context
- run_id
- artifact_refs / paths
- coverage summary
- short explanation

而不直接承诺大块业务数据本身。

## 12. Skill 设计

### 12.1 Skill 的职责

Skill 的职责，是教 agent 怎么使用 CLI 和本地 artifacts。

它不应该试图把整个内部文件系统背给 LLM。

### 12.2 Skill 应教什么

Skill 应该教会 agent：

- 什么时候该用这个项目；
- 支持哪些目标族；
- 各命令族分别干什么；
- 哪些结果会直接返回，哪些只会留在本地；
- 什么时候继续 locate / read / explain；
- honesty-state 该怎么理解。

### 12.3 References 包职责

references 应提供：

- 常见工作流；
- 按目标类型区分的调用示例；
- artifact 解读说明；
- 已知限制；
- troubleshooting 指引。

## 13. From-Scratch 运行流

P1 默认采用简单运行流。

### 13.1 默认路径

`agent intent -> skill 选择命令族 -> CLI 从零触发本轮 build/read -> artifacts 本地落盘 -> CLI 返回轻量结果 -> skill 视需要继续 drill-down`

### 13.2 标准 build order

上面的产品级路径，落实到 substrate 层后，仍必须能映射成 implementation planning 可依赖的 build order。

一个标准 run 应理解为：

1. 先捕获 fail-fast 的 `request`，
2. 通过共享 identity 层把输入柄 resolve 成 canonical identity，
3. route providers 并构建语义适用的 dimension artifacts，
4. 写入 / 更新 `artifact_index`，保留 artifact、coverage、source visibility 等语义，
5. 从高价值跨维度输出组装 `shared_snapshot`，
6. 当下游明确请求 packetized handoff 时，再按需构建 `rule_packet`，
7. CLI 返回轻量结果，并通过 `locate` / `read` / `explain` 支持后续 drill-down。

这是一条运行时阶段纪律，不是要求引入重型 orchestration。

### 13.3 P1 不做复用优化

P1 **不要求**：

- freshness 检查；
- reuse 检查；
- 增量构建计划；
- cache orchestration；
- latest artifact 智能复用。

这些留到后续阶段。

## 14. Honesty、状态与 Fallback

### 14.1 必须可表达的运行时状态

P1 至少应清楚表达以下状态：

- `available`
- `not_applicable`
- `source_gap`
- `runtime_failed`
- `requirement_gap`

实现内部可以再细分更多状态，但对用户 / agent 可理解的状态必须清楚保留。

### 14.2 不允许用 fake partial 糊过去

系统不能用模糊的“partial”把真实情况糊成一团。

如果某项没有满足，必须说明它到底是：

- 业务不适用；
- 主免费路线拿不到；
- 本轮执行失败；
- 需求边界尚未定义清楚。

### 14.3 fallback 纪律

允许 fallback，但必须显式。

一旦走 fallback，系统至少要能解释：

- 用了什么 fallback；
- 为什么没走主路线；
- fallback 带来了什么局限。

### 14.4 状态纪律必须服从 delivery matrix

诚实状态模型必须和 Section 7.4 的 delivery matrix 联合解释：

- 对 `must_implement` 维度，语义适配的支持目标上必须存在 runtime path 与 artifact contract，即便某次执行返回 `source_gap` 或 `runtime_failed`；
- 对 `conditional_must_implement` 维度，目标不匹配时必须显式返回 `not_applicable`，不能直接消失；
- 对 `deferred_runtime` 维度，P1 可以直接说明“runtime builder 有意 defer”，而不是假装它只是临时 missing。

### 14.5 `requirement_gap` 使用纪律

`requirement_gap` 只允许用于：规划 contract 确实还没有冻结到足以负责任实施的情况。

它**不能**偷懒替代以下状态：

- `not_applicable`，
- `source_gap`，
- `runtime_failed`，或
- 明确已 defer 的 runtime scope。

一旦 delivery matrix、applicability matrix、D16/D17 baseline reserve 已经冻结了预期行为，默认实现就应优先返回这些具体状态，而不是退回 `requirement_gap`。

## 15. 最小正式 Contract

P1 要冻结的是边界，不是一次性冻结所有内部形状。

### 15.1 Skill -> CLI contract

稳定输入语义：

- target identity 或 alias；
- 请求的动作语义族；
- 可选的维度 / run / 读取深度提示。

稳定输出语义：

- 动作状态；
- target context；
- run id 或等价引用；
- artifact refs/paths/handles；
- coverage 与 issue summary；
- short explanation。

### 15.2 CLI -> artifact contract

Artifacts 至少要支持：

1. target/run/dimension 可追索；
2. 一层最小 metadata reserve，至少保留稳定 artifact identity/ref、`coverage_status`、以及在有意义时的 source / as-of visibility；
3. CLI 稳定 locate；
4. 能保留某维度为何 available/gap/failed/not_applicable 的归因；
5. 需要时保留 uncertainty / missing-cause；
6. 对 digest-first 维度，sidecar 必须能结构化回链到人类可读 digest，并保留 `derived_metrics` reserve。

### 15.3 允许形状演化

只要上述语义 contract 成立，内部 artifact tree 允许继续调整和重组。

## 16. 明确非目标（Explicit Non-Goals）

P1 明确**不**追求：

- A 股 / H 股之外市场的主线覆盖；
- 全资产宇宙统一抽象引擎；
- 重型复用 / cache / 增量 orchestration；
- giant stdout payload CLI；
- 重型规则引擎架构；
- 对 v2 旧文件形状的绝对保留；
- 一个完整替代上层分析 agent 的投资结论引擎。

## 17. 成功标准

P1 完成的标准如下。

### 17.1 产品形态完成

项目具备清晰的 agent-facing 外形：

- 有 CLI；
- 有 `SKILL.md`；
- 有 references。

### 17.2 底座完成

Greenfield 底座真的被建出来，而不是只停在文档里：

- 共享 identity 层，并且写读边界已冻结；
- request / artifact-index / shared-snapshot 概念，并且生命周期纪律清楚；
- dimension artifact 生成，并保留 traceability / coverage / source 语义；
- downstream handoff / read boundary 纪律；
- 本地持久化模型；
- D16 main+sidecar baseline 与 D17 八块基线继续作为实现输入被保住。

### 17.3 Delivery matrix 完成

实施计划与实施结果都必须服从 Section 7.4 的 delivery matrix：

- 每个 `must_implement` 维度都已具备真实 runtime path 与 artifact contract；
- 每个 `conditional_must_implement` 维度都已具备真实 runtime path，并且支持显式 `not_applicable`；
- 每个 `deferred_runtime` 维度都被清楚标记为 defer，而不是模糊地“缺了”。

### 17.4 主链路完成

主链路真实可跑：

`skill -> CLI -> local artifact`

且基于 from-scratch 基线。

实现中还必须保留标准运行顺序：

`request -> resolve -> build -> index -> snapshot -> [optional packet] -> locate/read/explain`

P1 的主链路验收 **不要求** `rule_packet` 在每次 run 中默认生成。

### 17.5 代表性目标验收矩阵

为了让实施规划可执行而不是只停在概念层，P1 必须至少在以下代表性目标类上证明主链路。

对下表每一行，都适用以下验收规则：

- Section 7.5 里标为 `A` 的格子，必须产出非空 artifact；
- 标为 `C` 的格子，必须产出非空 artifact，或显式返回 `not_applicable` 并说明触发条件不成立；
- 标为 `G` 的格子，必须产出非空 artifact，或显式返回 `source_gap`；
- 标为 `N` 的格子，必须返回 `not_applicable`；
- 标为 `D` 的格子，必须明确解释为 P1 runtime 有意 defer。

| 代表性目标类 | 最小证明义务 |
|---|---|
| A 股 equity | `resolve -> run -> status -> locate -> read` 全链路成立；D1/D2/D3/D4/D5/D6/D7/D8/D9/D10/D11/D12/D14/D16/D17 为 `A`；D15 为 `C`；D13 为 `D` |
| H 股 equity | `resolve -> run -> status -> locate -> read` 全链路成立；D1/D2/D3/D4/D5/D8/D9/D11/D12/D14/D16/D17 为 `A`；D6/D10 为 `G`；D7/D15 为 `N`；D13 为 `D` |
| Index | `resolve -> run -> status -> locate -> read` 全链路成立；D1/D2/D5/D8/D9/D11/D12/D14/D16/D17 为 `A`；D4 为 `G`；D3/D6/D7/D10/D15 为 `N`；D13 为 `D` |
| ETF | `resolve -> run -> status -> locate -> read` 全链路成立；D1/D2/D3/D5/D6/D8/D9/D11/D12/D14/D16/D17 为 `A`；D4/D7/D10 为 `G`；D15 为 `N`；D13 为 `D` |

### 17.6 边界纪律完成

实现中真正保持：

- A/H 主范围；
- thin CLI 行为；
- 本地 artifact 真相归属；
- honesty-first 状态表达。

### 17.7 可演进性完成

实现为下一阶段保留扩展空间：

- 底座还能继续重组；
- CLI 没有被过早膨胀；
- 未来还能加 reuse/cache；
- 未来还能扩更多市场，而不必整套推翻。

## 18. 实施规划推荐顺序

因为这一阶段是底座更重要，所以实施计划建议按这个顺序组织：

1. substrate foundations；
2. artifact runtime 与 dimension builders；
3. 轻量 CLI facade；
4. `SKILL.md` 与 references。

这个顺序是有意冻结的。

因为项目现实情况是：真正缺的是底座本身。

## 19. 最终决议句

P1 是一个**底座优先、skill-backed、CLI-thin 的 A/H 数据基础设施阶段**。

它既要把此前 v2 设计资产里描述过、但尚未落地的 runtime substrate 建出来，也要把这套底座收成一个 agent 真能使用的产品外形。

底座承载真相。
CLI 负责编排与定位。
Skill 负责教 agent 如何使用两者。
