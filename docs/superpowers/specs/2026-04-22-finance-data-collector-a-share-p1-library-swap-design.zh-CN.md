# Finance Data Collector A股 Phase-1 v2 换库设计说明书

- 状态：Draft for review
- 日期：2026-04-22
- 项目：`finance-data-collector`
- 下游消费方：`invest-analysis`
- 范围类型：仅 A 股 phase-1、v2 对齐、以换库 / provider 替换为核心
- 语言说明：英文版是执行真源；本文是中文镜像，供审阅与沟通

## 0. 本轮目的与背景

本轮工作开始时，**其实已经做完过一轮开发**。

问题不在于“完全没做”，而在于那一轮做完之后发现了本 spec 现在要纠正的核心问题：

- 库和 provider 链路使用得很乱；
- 多个维度没有按冻结的 v2 标准技术栈来做，而是混入了漂移出来的本地习惯或错误选型；
- 有些 runtime 路径在结构上看起来像完成了，但并没有达到“真实、正确、新鲜、可联网核验”的标准。

所以，这份 spec 的目的不是重新发明一个新产品，
而是把 **A 股 phase-1 的实现重新拉回到批准标准上**，重点做四件事：

1. 明确纠正错误的库 / provider 使用；
2. 明确区分 **彻底删除重构** 和 **保留骨架补丁修复** 的维度，避免开发时再次混淆；
3. 冻结每个维度的最小数据、落盘方式与 honest-state 规则；
4. 统一验收基线：数据必须 **真实、正确、新鲜、联网核验通过，且绝不允许用占位符糊弄**。

应把这份文档理解为：**下一轮 A 股 phase-1 构建的纠偏 + 冻结 spec**，不是从零开始的 greenfield 产品宣讲稿。

***

## 1. 文档角色

这份 spec 定义的是 **A 股 phase-1 运行时刷新** 的正式实现目标。

它的职责刻意收窄为三件事：

1. 尽量保持现有外层 runtime / CLI / artifact 行为稳定；
2. 把各维度的 provider 链修回到 v2 三件套冻结口径；
3. 冻结每个 A 股维度到底要拿什么、怎么落盘、状态怎么判、怎么验收。

这份文档**不是**：

- 一份新的 substrate 重设计；
- 一份新的 `request` / `artifact_index` / `shared_snapshot` / `rule_packet` 架构方案；
- 一份现状漂移考古报告；
- 一份新的多市场总设计。

一句话：

> 这轮核心就是 **换库 + 修正维度 truth**，并在尽量不动外壳的前提下把 runtime 拉回 v2 轨道。

***

## 2. 真源层级

本工作流的实现权威顺序如下：

1. `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
2. `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
3. `docs/2026-04-18-d16-d17-supplement-design-v2.md`
4. `docs/2026-04-21-ah-v2-frozen-techstack-reference-links.md`
5. 本 spec
6. 代码

解释纪律：

- v2 三件套仍然是语义与 contract 真源；
- 本 spec 只是把实现目标收口到 **A 股 phase-1**；
- 代码不能反过来推翻冻结文档；
- 如果本 spec 必须偏离 v2 外层 contract，必须显式写成 override，不能静默修改。

***

## 3. 已批准的设计约束

### 3.1 外壳尽量不动

已批准的架构口径是：

- 保持外层 runtime shell 和 artifact / CLI 家族基本稳定；
- 用薄 provider-adapter 的方式重建或修补维度内部；
- 对已有价值骨架的维度做 repair；
- 对漂移太重或太弱的维度直接按目标态重写。

### 3.2 逐维度继承 v2 三件套

每个维度都必须明确继承 v2 三件套中的这几件事：

- 这个维度为什么存在；
- 它至少要拿哪些数据 / 信息；
- 它要落到哪类 artifact；
- 它应该走什么 provider chain。

### 3.3 以语义正确、功能正确为准

实现**不需要**为了赢而机械复刻历史 leaf 字段名。

实现**必须**做到：

- 语义对齐；
- 功能闭环；
- 下游可消费。

只要语义和功能不丢，允许使用等价但更合理的局部 shape。

### 3.4 禁止把这轮带向 substrate 过度设计

这轮不应主动去重设计：

- `request.json`
- `artifact_index.json`
- `shared_snapshot.json`
- `rule_packet.json`
- 默认 packet 生成策略
- child 的读取哲学

除非换库本身逼着我们做兼容修正，否则这些对象在外部行为上应尽量维持现状。

### 3.5 本 spec 不写历史漂移章节

这是一份**目标态冻结文档**，不是现状漂移复盘文档。

因此本 spec 不给每个维度写 `current drift` / `现状漂移` 章节。

### 3.6 D6 是硬核心维度

`D6` 在 A 股 phase-1 里是强制 **Level-1** 验收维度。

在 artifact-state 层，它可以诚实返回 `partial` 或 `source_gap`。
执行过程中仍可能出现 runtime failure，但在本 spec 中这类情况归入运行诊断语义，不单独作为冻结的 artifact-state 标签。
`D6` **不能**在设计上被降级成“以后再说”的软目标。

***

## 4. 范围与非目标

### 4.1 范围内

本 spec 覆盖：

- **A 股 phase-1** runtime 路径；
- `D1` 到 `D17` 的逐维度 provider 替换 / 修补；
- 这些维度的 artifact 落点预期；
- honest-state 规则；
- 维度级验收标准。

### 4.2 范围外

本 spec 不覆盖：

- 新的多市场总计划；
- 更深一层的 runtime substrate 重设计；
- 新的 agent 产品形态；
- 最终报告生成；
- 与换库无关的策略研究。

### 4.3 范围判断原则

遇到取舍时，正确的问题是：

> 这个改动，能不能帮助 A 股 phase-1 从正确的 provider 家族拿到正确的数据，并诚实落成 artifact？

如果不能，它就不应成为本 spec 的设计主线。

***

## 5. 兼容策略与显式 Override

### 5.1 基线：compatibility-first

A 股 phase-1 默认继续把 v2 外层 contract 家族当兼容基线：

- `request`
- `artifact_index`
- `shared_snapshot`
- `dimensions/*`
- `rule_packet`
- CLI 语义，如 `run / status / locate / read / explain`

### 5.2 允许改的内容

本 spec 允许在以下场景做局部调整：

- provider 替换；
- 单个维度内部 block 的重整；
- 语义不变前提下的等价字段命名；
- 更严格的 honest-state 规则；
- 更明确的最小必要信号。

### 5.3 不允许随意改的内容

本 spec 不授权随意重设计：

- runtime 对象角色；
- 文件家族词汇；
- packet / snapshot / index 生命周期；
- downstream 接口哲学。

### 5.4 本 spec 的显式 override

本 spec 只批准以下几类显式 override：

1. **范围 override**：从多市场 v2 收口为 **A 股 phase-1**；
2. **验证 override**：以语义正确、功能正确优先于字面字段名复刻；
3. **substrate 纪律 override**：本工作流里不主动重设计 `request` / `artifact_index` / `shared_snapshot` / `rule_packet`。

除此之外，不默认授权其他 contract 偏离。

***

## 6. 实施分组、执行动作与验收层级

### 6.1 为什么要写这一节

这一节的目的就是**消灭实现歧义**。
本工作流里，每个维度只能被分到一种执行动作里：

1. `full_rebuild` —— 退役 / 删除旧实现路径，按冻结目标重新搭；
2. `retain_and_patch` —— 保留当前有价值骨架，逐项审 required blocks / fields / provider truth，把缺的和错的补齐；
3. `boundary_only` —— 保留维度槽位和诚实边界，但不伪装成前线已交付。

开发过程中**不能**因为“补起来麻烦”就把一个 `retain_and_patch` 维度临时改成 `full_rebuild`。
如果分组要变，必须回到设计层显式改口径。

### 6.2 彻底删除重构组（`full_rebuild`）

这些维度必须按 **删除 / 退役旧实现，重新构建** 的方式处理。
原因很直接：当前实现距离冻结目标已经足够远，再在旧路径上修修补补，反而更容易把开发带偏。

默认开发指令：
- 不要把旧 provider 路径当作可靠起点；
- 直接按冻结目标重建 provider chain 和 artifact semantics；
- 只有当局部代码片段明确服务于新目标且不会把旧漂移带回来时，才允许复用。

维度如下：

- `D1`
- `D2`
- `D3`
- `D4`
- `D5`
- `D6`
- `D8`
- `D9`
- `D11`
- `D14`
- `D15`

### 6.3 保留骨架补丁修复组（`retain_and_patch`）

这些维度属于 **功能形态已经比较接近目标，不应从零推倒重来** 的组。
对它们，正确动作是保留现有骨架，然后逐项检查还有哪些 required blocks / fields / provider 用法缺失或错误，再补齐和修正。

默认开发指令：
- 只要当前骨架在语义上已经接近目标，就保留它；
- 逐项审 required blocks、required fields、section skeleton、provider chain、honesty states；
- 缺字段补字段，缺 block 补 block，provider 用错就修 provider；
- 除非证明现有骨架不可用，否则不要把这些维度升级成 full rewrite。

维度如下：

- `D7`
- `D10`
- `D12`
- `D16`
- `D17`

### 6.4 边界组（`boundary_only`）

- `D13`

`D13` 仍保留在完整维度词汇表里，但在 A 股 phase-1 中不是前线交付对象，不能伪装成已完成覆盖。

### 6.5 逐维度执行动作总表

| 维度 | Action | 开发指令 |
|---|---|---|
| `D1` | `full_rebuild` | 删除 / 退役旧 quote path，按批准 provider chain 重建 snapshot 路线 |
| `D2` | `full_rebuild` | 删除 / 退役旧 price-window path，干净重建 recent bars + intraday 语义 |
| `D3` | `full_rebuild` | 删除 / 退役旧 fundamentals path，重建 issuer/profile/reporting 语义 |
| `D4` | `full_rebuild` | 删除 / 退役旧 valuation path，重建 valuation/profitability/growth/cashflow 这四块 |
| `D5` | `full_rebuild` | 删除 / 退役旧 positioning path，重建 industry/board/concept/peer 语义 |
| `D6` | `full_rebuild` | 删除 / 退役旧 fund-flow path，重建 security/sector/major-order 三层资金流 truth |
| `D7` | `retain_and_patch` | 保留 market-structure 骨架，逐项审 6 个 required sub-meanings，并补齐缺块 / 缺字段 / provider truth |
| `D8` | `full_rebuild` | 删除 / 退役旧 heat path，重建 heat-rank/breadth/derived-metrics truth |
| `D9` | `full_rebuild` | 删除 / 退役旧 news digest path，围绕真实 target-facing retrieval 重建 digest + event index |
| `D10` | `retain_and_patch` | 保留 research-digest 骨架，补 report/rating/forecast 字段与 sidecar truth |
| `D11` | `full_rebuild` | 删除 / 退役旧 sentiment path，基于真实文本证据重建 topic-first digest + structured sidecar |
| `D12` | `retain_and_patch` | 保留 metadata family，审 A 股相关 blocks，并补 metadata 字段 / contract 缺口 |
| `D13` | `boundary_only` | 只保留维度槽位和诚实边界，不做前线交付伪装 |
| `D14` | `full_rebuild` | 删除 / 退役旧 benchmark path，重建 A 股内部 benchmark/breadth truth |
| `D15` | `full_rebuild` | 删除 / 退役旧 linkage path，按 applicability-first 逻辑重建可转债联动语义 |
| `D16` | `retain_and_patch` | 保留 digest/sidecar 骨架，补固定 section skeleton、anchors 和缺失 external-event 字段 |
| `D17` | `retain_and_patch` | 保留 factor-board 骨架，补 required blocks、provider truth 和 derived factor 覆盖 |

### 6.6 验收层级（仅用于规划与 review 顺序，不代表质量高低）

这些层级**不是不同质量档位**。
全部维度都共用同一条全局通过线：数据必须真实、正确、新鲜、联网核验、禁止占位符作弊。

之所以分层，只是为了让计划编排和 review 更顺：

- Level 1 = 核心结构化 runtime 面；
- Level 2 = digest-first 维度，需要同时看 Markdown 主文和 drill-down 证据；
- Level 3 = 最容易在适用性 / 语义边界上作弊的维度；
- Level 4 = 只看边界诚实。

#### Level 1 —— 硬核心 runtime 验收

- `D1`
- `D2`
- `D3`
- `D4`
- `D5`
- `D6`
- `D8`
- `D14`
- `D17`

这些维度必须有真实 runtime path 和真实 artifact truth。

#### Level 2 —— digest-first 证据验收

- `D9`
- `D10`
- `D11`
- `D16`

这些维度必须同时具备可读 digest 和可 drill-down 的 sidecar 证据。

#### Level 3 —— 语义边界验收

- `D7`
- `D12`
- `D15`

这些维度最容易在适用性或语义边界上被做假。

#### Level 4 —— 边界诚实性验收

- `D13`

这个维度只要求边界诚实，禁止假完成。

***

## 7. 逐维度冻结的统一纪律

本 spec 对每个维度只回答 6 个问题：

1. 这个维度回答什么问题？
2. 它至少要拿哪些数据 / 信息？
3. 它该走什么 provider chain？
4. 它该落到哪里？
5. honest runtime state 怎么判？
6. 怎么验收它真的闭环？

本 spec 刻意不添加第 7 个“现状漂移”问题。

***

## 8. 逐维度冻结说明

## 8.1 D1 —— Quote Snapshot

### 目标语义

`D1` 回答的是 A 股目标的当前可交易快照问题：

- 最新可用报价是什么；
- 当前交易时段 / 状态是什么；
- 能拿到什么级别的 orderbook-lite 信息。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `quote`
- `orderbook-lite`
- `trading_status`

最小必要事实包括：

- 最新成交价或报价基准；
- 昨收；
- 开 / 高 / 低（若上游可得）；
- 涨跌或涨跌幅语义；
- 成交额 / 成交量类活跃度信息；
- bid/ask 或等价 top-of-book-lite 语义；
- 交易时段 / 停牌 / 盘前 / 收盘语义；
- provider 观测时间。

### 目标库链

- **Primary**：`akshare`
- **Fallback**：`adata`
- **Blocker**：两条链都拿不到可用且非占位的快照

### artifact 落点

- 主文件：`D1_quote_snapshot.json`
- 家族：structured JSON artifact
- 局部 shape 可以调整，但必须保住上面 3 个语义 block。

### 状态判定

- `available`：核心 quote 可用，trading status 明确，且不是“时间戳新 + 数值全 0”的假实时快照；
- `partial`：quote 真值存在，但 `orderbook-lite` 或 `trading_status` 之一明显不完整；
- `source_gap`：批准库链都拿不到可用快照；
- `not_applicable`：不应成为普通 A 股股票前线路径的常态状态。

### 验收标准

通过的 `D1` 必须证明：

- artifact 里是真实行情，不是零值壳；
- 非交易时段是显式表达，而不是伪造活跃行情；
- `status/read/explain` 能追到 provider 与观测时间。

***

## 8.2 D2 —— Price Window

### 目标语义

`D2` 回答的是近期价格时间窗问题：

- 目标最近一段时间走了什么；
- 当前能拿到怎样的 intraday window；
- 可以从这些窗口里派生出哪些短周期价格信号。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `recent_bars`
- `intraday_window`
- `derived_price_metrics`

最小必要事实包括：

- 最近日线 / bar 序列；
- 上游支持时的 intraday/minute 窗口；
- 近期收益类指标；
- moving-average 或等价短周期位置指标。

### 目标库链

- **Primary**：`akshare`
- **Fallback**：`adata`
- **Blocker**：两条链都拿不到可用近期 bar 序列

### artifact 落点

- 主文件：`D2_price_window.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：recent bar truth 存在，且 intraday 语义也存在；
- `partial`：recent/daily bar 真实可用，但 intraday 覆盖缺失或很弱；
- `source_gap`：批准库链拿不到可用价格窗口；
- `not_applicable`：不应成为 A 股前线路径常态状态。

### 验收标准

通过的 `D2` 必须证明：

- recent bars 外部可核验且内部自洽；
- intraday 有则落地，无则诚实报缺；
- derived metrics 来自真实落盘 bar，而不是代表性假 payload。

***

## 8.3 D3 —— Fundamentals

### 目标语义

`D3` 回答的是发行人基本面问题：

- 这个发行人是谁；
- 最新财务画像大概如何；
- 数据对应哪个报告期 / 报告语境。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `issuer_profile`
- `core_financials`
- `reporting_meta`

最小必要事实包括：

- 公司 / 发行人身份信息；
- 上市 / 基本资料；
- 最新报告期锚点；
- 至少一组 headline financial facts；
- 报告日期或报告期上下文。

### 目标库链

- **Primary**：`akshare`
- **Fallback**：`adata`
- **Blocker**：拿不到 profile + reporting-aware financials 组合

### artifact 落点

- 主文件：`D3_fundamentals.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：profile、reporting\_meta、headline financials 都成立；
- `partial`：profile 有，但财务深度或 reporting\_meta 明显不足；
- `source_gap`：批准链拿不到可用基本面包；
- `not_applicable`：仅对确实不具备发行人语义的目标类适用。

### 验收标准

通过的 `D3` 必须证明：

- 它不是只剩行业 + 上市日的空壳；
- 报告期上下文明确；
- 下游能区分 profile truth 和 financial truth。

***

## 8.4 D4 —— Valuation Ratios

### 目标语义

`D4` 回答的是估值 / 质量问题：

- 当前估值面长什么样；
- 盈利、成长、现金流质量能看到什么。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `valuation`
- `profitability`
- `growth`
- `cashflow_quality`

最小必要事实包括：

- PE/PB 类估值信号；
- 至少 1 个盈利能力信号；
- 至少 1 个成长或趋势信号；
- 上游支持时至少 1 个现金流质量或等价质量信号。

### 目标库链

- **Primary**：`akshare`
- **Fallback**：`mx-data` + 公共接口组合
- **Blocker**：估值 truth 太薄，无法和空壳区分

### artifact 落点

- 主文件：`D4_valuation_ratios.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：估值 truth 存在，且各必需语义 block 至少都有最小信号；
- `partial`：估值主干有，但支持 block 明显薄弱；
- `source_gap`：批准链拿不到可信估值包；
- `not_applicable`：不应成为普通 A 股股票常态状态。

### 验收标准

通过的 `D4` 必须证明：

- 它不是只有 PE/PB 的半空壳；
- ratio truth 可回溯到批准 provider family；
- 缺块会诚实报缺，不会拿 placeholder 填平。

***

## 8.5 D5 —— Industry / Board / Concept

### 目标语义

`D5` 回答的是市场定位问题：

- 目标属于什么行业；
- 它处在哪些板块 / 主题 / 概念里；
- 有什么 peer context。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `industry`
- `boards`
- `concepts`
- `peer_context`

最小必要事实包括：

- 至少 1 个行业分类；
- 至少 1 个板块 / 主题锚点；
- 批准链支持时的概念归属；
- 足够支持下游比较的 peer 或同板块上下文。

### 目标库链

- **Primary**：`adata`
- **Fallback**：`akshare`
- **Blocker**：拿不到可用的板块 / 概念定位包

### artifact 落点

- 主文件：`D5_industry_board_concept.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：行业、板块 / 主题、peer\_context 都成立，且概念在支持时可见；
- `partial`：行业 / 板块有，但概念或 peer context 明显弱；
- `source_gap`：批准链拿不到可用定位包；
- `not_applicable`：不应成为 A 股前线路径常态状态。

### 验收标准

通过的 `D5` 必须证明：

- 它不是只有单个行业标签；
- 概念缺失会诚实表达；
- peer context 足够结构化，能支撑后续比较分析。

***

## 8.6 D6 —— Fund Flow

### 目标语义

`D6` 回答的是资金流问题：

- 个股层面资金流怎么看；
- 周边行业 / 板块资金流怎么看；
- 大单 / 主力 / 等价大额流向怎么看。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `security_flow`
- `sector_flow`
- `major_order_flow`

最小必要事实包括：

- 至少 1 组个股层 flow view；
- 至少 1 组行业 / 板块 flow context；
- 至少 1 组大单 / 主力 / 等价方向性 flow；
- 时间窗或观测时间上下文。

### 目标库链

- **Primary**：`adata`
- **Fallback**：`akshare`
- **Blocker**：两条链都拿不到可用 security-flow artifact

### artifact 落点

- 主文件：`D6_fund_flow.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：三大语义 block 都成立；
- `partial`：只成立了 1\~2 个 block，没有形成完整三块资金流视图；
- `source_gap`：批准链都拿不到可用 artifact；
- `not_applicable`：不允许作为 A 股 phase-1 前线语义的战略性降级。

### 验收标准

通过的 `D6` 必须证明：

- 它真的有 runtime path；
- 落的是结构化资金流 truth，不是空壳；
- 个股、板块、大单三层语义是分开的；
- 缺口是诚实暴露，而不是被降级隐藏。

***

## 8.7 D7 —— Market Structure

### 目标语义

`D7` 回答的是 A 股市场结构问题，这些问题不是 quote / flow / heat 能覆盖的。

### 最小必需数据 / 信息

artifact 在语义上必须保住 v2 冻结的 6 个子语义：

- `northbound`
- `margin`
- `dragon_tiger`
- `shareholder_changes`
- `pledge`
- `seat_or_structure_meta`

最小必要事实要求：当前 target/date scope 内真正可得的子区块要有结构化证据。
即便某些叶子为空，也必须保留 block 级语义。

### 目标库链

- **Primary**：`akshare` + `adata`
- **Fallback**：`mx-data` + `thsdk`
- **Blocker**：拿不到可用 market-structure package

### artifact 落点

- 主文件：`D7_market_structure.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：6 个子语义都作为真实结构化 block 保留下来，并在当前 run 内尽可能填真值；
- `partial`：语义框架完整，但只有部分子区块有真实值；
- `source_gap`：批准链拿不到可用 package；
- `not_applicable`：只用于真的不具备 A 股 market-structure 语义的目标类。

### 验收标准

通过的 `D7` 必须证明：

- 它不是把热度 / 资金流 / 新闻改名叫 structure；
- 6 个冻结子语义仍然可见；
- 空子区块是显式的，不会被静默删掉。

***

## 8.8 D8 —— Market Heat

### 目标语义

`D8` 回答的是 A 股热度 / 情绪代理问题：

- 目标在市场关注里热不热；
- 全市场 breadth 怎么样；
- 能否诚实给出一个 derived heat 解释。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `heat_rank`
- `market_breadth`
- `derived_metrics`

最小必要事实包括：

- 目标排名 / 人气类信号；
- 市场宽度 / breadth 指标；
- 必需的 `derived_metrics` block；若其中产出非空 derived heat interpretation，必须可追溯到已落盘事实。

### 目标库链

- **Primary**：`adata`
- **Fallback**：`akshare` + `mx-data`
- **Blocker**：拿不到可用 heat/breadth package

### artifact 落点

- 主文件：`D8_market_heat.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：目标 heat 与 market breadth 都成立，且必需的 `derived_metrics` block 存在；若其中有非空 derived interpretation，也必须有事实依据；
- `partial`：只拿到了 heat 或 breadth 其中一侧，或缺少必需的 `derived_metrics` block；
- `source_gap`：批准链拿不到可用 heat 语义；
- `not_applicable`：不应成为 A 股前线路径常态状态。

### 验收标准

通过的 `D8` 必须证明：

- 它不是把成交额代理改名成 heat；
- breadth 与 target heat 同时可见；
- `derived_metrics` block 是必需的；
- 非空 derived heat 输出在 phase-1 中可以是可选增强，但一旦存在必须诚实。

***

## 8.9 D9 —— News / Events Digest

### 目标语义

`D9` 回答的是目标自身新闻 / 公告 / 事件流问题：

- 围绕目标，发生了什么值得先看；
- 有哪些公告和事件需要串起来看；
- 背后对应哪些可钻取 source items。

### 最小必需数据 / 信息

主文 + sidecar 在语义上必须覆盖：

- 目标相关新闻；
- 公告 / 事件时间线；
- 可回溯的 event entries。

最小 sidecar 字段包括：

- `event_id`
- `date`
- `event_type`
- `title`
- `source`
- `md_anchor`
- 支持时的 importance 类 derived metric。

### 目标库链

- **Primary**：`mx-search`
- **Fallback**：`mx-data` + `thsdk`
- **Blocker**：批准链拿不到可用目标事件流

### artifact 落点

- 主文件：`D9_news_events.md`
- Sidecar：`D9_news_events_index.json`
- 家族：digest-first artifact + drill-down index

### 状态判定

- `available`：主文有真实目标事件内容，sidecar 能反查；
- `partial`：内容真实但过薄、单源、或 event typing 不完整；
- `source_gap`：批准链拿不到可用事件流；
- `not_applicable`：不应成为 A 股前线路径常态状态。

### 验收标准

通过的 `D9` 必须证明：

- Markdown 主文不是 scaffold 段落；
- sidecar 能回链主文；
- 条目存在来自真实 retrieval，而不是 representative default。

***

## 8.10 D10 —— Research Digest

### 目标语义

`D10` 回答的是机构研究 / 评级 / 预测问题：

- 当前能看到哪些研报和评级；
- 重点机构在说什么；
- 这些条目怎么被下游继续钻取。

### 最小必需数据 / 信息

主文 + sidecar 在语义上必须覆盖：

- report entries；
- rating entries；
- 上游支持时的 forecast entries。

最小 sidecar 字段包括：

- `report_id`
- `date`
- `institution`
- `rating`
- 支持时的 `rating_action`
- `title`
- `source`
- `md_anchor`
- 支持时的 importance 类 derived metric。

### 目标库链

- **Primary**：`mx-search` + 公共研报接口组合
- **Fallback**：`mx-data`
- **Blocker**：批准链拿不到可用 research/rating 流

### artifact 落点

- 主文件：`D10_research_digest.md`
- Sidecar：`D10_research_index.json`
- 家族：digest-first artifact + drill-down index

### 状态判定

- `available`：主文有真实 research items，sidecar 有结构化 drill-down 元数据；
- `partial`：条目真实，但深度 / 覆盖 / 字段完整度弱；
- `source_gap`：批准链拿不到可用 research stream；
- `not_applicable`：不应成为普通 A 股股票常态状态。

### 验收标准

通过的 `D10` 必须证明：

- 它有真实 report/rating 证据，不是空壳 digest；
- sidecar 能支持机构 / 日期 / 评级粒度查询；
- 它没有退化成下游不可钻取的一段泛化总结。

***

## 8.11 D11 —— Sentiment Digest

### 目标语义

`D11` 回答的是 topic-first sentiment 问题：

- 市场围绕目标在讨论什么；
- bullish / bearish narrative 各是什么；
- topic mix 与 source coverage 如何。

### 最小必需数据 / 信息

主文 + sidecar 在语义上必须覆盖：

- target-linked topics；
- market-wide topics；
- source breakdown；
- bullish narrative；
- bearish narrative；
- representative items；
- 与 D9 的事件链接（若存在）。

最小 sidecar 字段包括：

- `coverage_status`
- `coverage_window`
- `source_breakdown`
- `top_topics`
- `linked_d9_event_ids`
- `derived_metrics`
- `uncertainty_flags`

### 目标库链

- **Primary**：自建 crawler aggregation
- **Fallback**：`mx-search` + `D9` 事件链接
- **Blocker**：拿不到可用文本语料

### artifact 落点

- 主文件：`D11_sentiment_digest.md`
- Sidecar：`D11_sentiment_scores.json`
- 家族：digest-first artifact + topic-first structured sidecar

### 状态判定

- `available`：主文基于真实文本证据生成，sidecar 保留 source/topic coverage；
- `partial`：topic extraction 真实，但过薄、单源、或 target-linked / market-wide 分离不稳定；
- `source_gap`：批准链拿不到可用语料；
- `not_applicable`：不应成为 A 股前线路径常态状态。

### 验收标准

通过的 `D11` 必须证明：

- 它不是把 D10 研报内容改写成 sentiment；
- topics 真从文本里长出来；
- source coverage 与 uncertainty 都可见。

***

## 8.12 D12 —— Event / Rule Metadata

### 目标语义

`D12` 回答的是 A 股 phase-1 下的结构化事件 / 制度元数据问题。

### 最小必需数据 / 信息

artifact 在语义上必须保住 v2 contract 家族：

- `actions`
- `earnings_calendar`
- `contract_specs`
- `rolling_schedule`
- `delivery_rules`
- `trading_rules`
- `derived_metrics`

对于 A 股前线路径，真正的活动中心是 `actions`、`earnings_calendar`、`trading_rules`。
期货定向的 block 在当前 A 股目标下允许显式为空 / null block。

### 目标库链

- **Primary**：`akshare`
- **Fallback**：`mx-search` + `thsdk`
- **Blocker**：拿不到可用的 structured metadata package

### artifact 落点

- 主文件：`D12_event_rule_metadata.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：A 股相关 metadata block 成立，且完整 contract 家族在结构上仍可见；
- `partial`：语义框架在，但 A 股相关 metadata 明显不全；
- `source_gap`：批准链拿不到可用 metadata；
- `not_applicable`：不应成为普通 A 股股票常态状态。

### 验收标准

通过的 `D12` 必须证明：

- 它是一个真正的 metadata artifact，而不是零散字段包；
- A 股相关 block 真有内容；
- 期货专属 block 的空值是诚实处理，不是假填。

***

## 8.13 D13 —— Commodity Special

### 目标语义

`D13` 继续保留为商品专项词汇槽位。
它不是 A 股 phase-1 的前线维度。

### 最小必需数据 / 信息

本 spec 不额外给 A 股前线路径施加 `D13` 数据建设要求。

### 目标库链

- A 股 phase-1 前线不激活。

### artifact 落点

- 全局词汇里仍保留 `D13_commodity_special.json` 家族；
- 本 spec 不要求 A 股前线 builder。

### 状态判定

- `not_applicable`：A 股前线路径默认诚实状态；
- `available`：不得通过假壳 artifact 伪造。

### 验收标准

通过的 A 股 phase-1 实现只需证明：`D13` 的边界被诚实保留，没有被伪装成已交付覆盖。

***

## 8.14 D14 —— Internal Benchmark / Breadth

### 目标语义

`D14` 回答的是 A 股内部 benchmark 问题：

- A 股核心 benchmark 语境是什么；
- 市场 breadth 怎么样；
- 目标相对内部市场语境处于什么位置。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `primary_benchmarks`
- `breadth_metrics`
- `constituent_snapshot`
- `derived_metrics`

最小必要事实包括：

- 至少 1 组 A 股内部 benchmark；
- breadth / width 指标；
- constituent 或目标相对 benchmark 的上下文；
- 支持时的 derived internal-market summary。

### 目标库链

- **Primary**：`akshare`
- **Fallback**：`mx-data` + `efinance`
- **Blocker**：拿不到可用 A 股内部 benchmark package

### artifact 落点

- 主文件：`D14_index_benchmark.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：内部 benchmark、breadth、目标相对上下文都成立；
- `partial`：benchmark truth 有，但 breadth 或 constituent/relative context 弱；
- `source_gap`：批准链拿不到可用 package；
- `not_applicable`：不应成为 A 股前线路径常态状态。

### 验收标准

通过的 `D14` 必须证明：

- 它严格留在 A 股内部市场范围；
- 它没有坍塌成 D17 式全球 regime 内容；
- breadth 与 benchmark 语义同时可见。

***

## 8.15 D15 —— Convertible Bond Linkage

### 目标语义

`D15` 回答的是股票目标与可转债联动问题。
前提是该股票真的存在可转债映射语义。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖：

- `mapping`
- `convertible_snapshot`
- `premium_metrics`
- `linkage_summary`

最小必要事实包括：

- 是否存在有效映射；
- 若存在，对应转债 identity；
- 转债侧 snapshot / 定价上下文；
- 支持时的 premium / spread / linkage interpretation。

### 目标库链

- **Primary**：`akshare`
- **Fallback**：`mx-data` + `efinance`
- **Blocker**：映射存在，但拿不到转债侧事实

### artifact 落点

- 主文件：`D15_convertible_bond_linkage.json`
- 家族：structured JSON artifact

### 状态判定

- 先判 applicability，再判 coverage；
- `not_applicable`：目标根本不存在有效可转债映射；
- `available`：映射成立，且转债侧与 linkage facts 都成立；
- `partial`：映射成立，但联动全貌只拿到一部分；
- `source_gap`：映射存在，但批准链拿不到所需下游 truth。

### 验收标准

通过的 `D15` 必须证明：

- `not_applicable` 只用于真正业务不适用；
- mapping existence 是显式可见的；
- source weakness 不会被 `not_applicable` 掩盖。

***

## 8.16 D16 —— External Macro / Geopolitical Context

### 目标语义

`D16` 回答的是外部冲击解释层问题：

- 哪些宏观、政策、地缘、日历事件正在影响 A 股目标所处环境；
- 这些事件应该怎样被组织成下游可消费的解释上下文。

`D16` 不是 D9 的目标新闻流，也不是 D17 的因子板结构。

### 最小必需数据 / 信息

主文 + sidecar 在语义上必须覆盖：

- 宏观发布及其 `jiedu`；
- 政策 / 地缘 / 风险事件；
- holiday / 时间上下文；
- 长文解释 / 背景补证。

最小 sidecar 字段包括：

- `event_id`
- `event_time`
- `region`
- `category`
- `title`
- `source`
- `impact_channels`
- `affected_markets`
- `md_anchor`
- 支持时的 `derived_metrics.global_risk_bias`
- 支持时的 `derived_metrics.urgency_score`
- `uncertainty_flags`

### 目标库链

- **Primary**：基于 Jin10 public-only 冻结 routes + 多源搜索 / 媒体补强的自建 external macro event aggregation
- **Fallback**：`mx-search` + web/media retrieval
- **Blocker**：Jin10/frozen-route 家族与补强链都拿不到可用 digest corpus

### artifact 落点

- 主文件：`D16_external_macro_geopolitical_context.md`
- Sidecar：`D16_external_macro_events_index.json`
- 家族：digest-first + structured event index
- 必需 Markdown section skeleton（冻结来源：`docs/2026-04-18-d16-d17-supplement-design-v2.md` 第 3.6 节）：`本轮外部冲击总览` / `宏观发布与 jiedu` / `政策 / 地缘 / 风险事件` / `holiday / 时间上下文` / `长文解释与背景补证`

### 状态判定

- `available`：主文有真实外部冲击内容，sidecar 能结构化钻取；
- `partial`：主文真实，但某个必需语义切片明显偏薄；
- `source_gap`：批准链拿不到可用 external-shock corpus；
- `not_applicable`：不允许作为普通 A 股前线路径常态状态。

### 验收标准

通过的 `D16` 必须证明：

- 它不是脱离 source events 的模糊 essay；
- 必需的 5 段 Markdown skeleton 不是只形式存在，而是每段都有真实内容支撑；
- sidecar entries 能回链主文。

***

## 8.17 D17 —— Global Regime / Factor Board

### 目标语义

`D17` 回答的是围绕 A 股目标的 global regime 问题。
它必须继续是一张真实多源因子板，不能退化成泛化 global context JSON。

### 最小必需数据 / 信息

artifact 在语义上必须覆盖 v2 要求的 **8 个因子 block + 必需的** **`derived_metrics`** **block**：

- `equity_indices`
- `index_futures`
- `volatility`
- `fx`
- `rates`
- `commodities`
- `etf_flows`
- `relative_value_factors`
- `derived_metrics`

最小必要事实至少包括：

- 主要全球股指；
- 主要股指期货；
- `VIX`；
- `DXY` 或显式标注的 broad-USD proxy；
- 美国 `2Y` / `10Y` 利率；
- `WTI` / `Brent` / `Gold` / `Silver`；
- `GLD` / `SLV` ETF flows；
- `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI`。

### 目标库链

- **Primary**：`yfinance` + FRED + `akshare` + Jin10 DataCenter ETF + local derived layer
- **Fallback**：`FinanceDataReader` + `efinance` + `stock-sdk`
- **Blocker**：因子板无法维持所需语义 block 家族

### artifact 落点

- 主文件：`D17_global_regime_factor_board.json`
- 家族：structured JSON artifact

### 状态判定

- `available`：8 个因子 block + 必需的 `derived_metrics` block 都被表示出来，且整张板子真实可用于 global regime 判断；
- `partial`：板子是真实的，但某些必需因子 block 或 `derived_metrics` block 仍不完整、未收口或依赖 proxy；
- `source_gap`：批准链无法维持一张可用因子板；
- `not_applicable`：不允许作为普通 A 股前线路径常态状态。

### 验收标准

通过的 `D17` 必须证明：

- 它仍是一张 factor board，而不是 loose global summary；
- 8 个必需因子 block + 必需的 `derived_metrics` block 都清晰存在；
- relative-value factors 是从真实落盘事实本地派生出来的；
- 像 DXY history exactness、backup weakness 这种 unresolved 点会被诚实暴露，不会被隐藏。

***

## 9. 跨维度 Honest Rules

以下规则对全部维度生效：

1. 文件存在不等于 `available`；
2. 时间戳新不等于 payload 真实；
3. `not_applicable` 只用于真正业务不适用；
4. `partial` 可以接受，但必须是“真实但不完整”；
5. `source_gap` 表示目标本应支持，但批准 provider 链没能拿到足够 truth；
6. digest 维度必须同时有可读主文和可 drill-down 的证据；
7. structured 维度必须保住必需语义 block，即便某些叶子为空；
8. 本 spec 冻结的 artifact-state 词汇表只有 `available` / `partial` / `source_gap` / `not_applicable`；运行时执行失败可以出现在诊断层，但不单独作为这里的 artifact-state 标签。

***

## 10. 通用验收纪律

### 10.1 全维度统一通过线

不论属于哪个组、哪个 level，全部维度都必须通过同一条验收基线：

- 数据必须 **真实**；
- 数据必须 **正确**；
- 数据必须 **新鲜，属于当前 run 的事实**；
- 验收必须包含 **联网核验**，要对照当前 provider 实时响应或当前公共网页 / 来源证据；
- placeholder、sample、representative、scaffold、旧 run 复制 payload，统统不算数。

### 10.2 Provider truth 与联网核验

验收必须确认 artifact 来自批准的 provider family 或显式允许的 fallback。
而且这一步必须是**联网完成**的：不能只看本地 shape 好不好看，必须核对当前 provider 响应或当前公开来源证据。

### 10.3 Artifact truth 与正确性

验收必须确认 artifact 真回答了该维度问题，而不是空壳、representative payload、陈旧结果复用或改名 placeholder。

### 10.4 新鲜度纪律

验收必须验证 freshness，而不只是验证结构完整。
一个 payload 不能因为“看起来很完整”就通过。
如果当前 run 不能证明自己的时间锚点和 live-source 证据，它就不是通过品。

### 10.5 Downstream usability

验收必须确认：

- artifact 可定位；
- `read` / `explain` 仍有意义；
- 后续 packet / snapshot / report 流程可以消费它，而不需要重新发明 substrate 语义。

### 10.6 Anti-cheating

以下情况一律不算通过：

- 空 scaffold digest；
- 零值占位被当作 live data；
- 仅凭文件存在就标 `available`；
- 旧 payload 冒充当前 run 的新鲜 truth；
- 字段名看似相近、实则语义错误的 artifact。

***

## 11. 一句话收口

这份 A 股 phase-1 spec 冻结的是一套 **compatibility-first、v2 对齐、以换库为核心** 的设计：尽量保持外层 runtime shape 稳定，把各维度 provider truth 修回正确链路，以语义正确和诚实 artifact 为验收基准，而不是被“看起来完整”的壳子骗过。
