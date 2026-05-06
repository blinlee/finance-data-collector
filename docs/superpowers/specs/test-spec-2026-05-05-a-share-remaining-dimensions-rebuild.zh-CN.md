# TEST-SPEC — finance-data-collector A 股剩余维度重建

> 英文 canonical 文件：`docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
> 中文镜像：`docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.zh-CN.md`
> 状态：待评审草稿

## 1. 与 PRD 的关系

### 上游 PRD
- `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`

### 从 PRD 继承的范围
本 SPEC 将已获批准的 PRD 落成实现层的权威依据，覆盖以下 A 股维度的重建：

- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15

本 SPEC 同时继承 PRD 中以下已冻结的边界，不得擅自改动：

- 本轮仅处理 A 股
- D11 属于本轮明确排除项
- D13 在当前阶段因 A 股适用性原因被排除
- D14 仅限于冻结版 V3 中 A 股内部 benchmark / regime-observation surface
- D15 仍然是条件性维度，能否验收取决于 authoritative mapping semantics，而非启发式关联
- 必须满足 live truth、freshness、reviewer traceability，以及有证据支撑的 exception handling

## 2. 权威顺序 / 优先级

本轮工作的权威顺序如下：
1. 已批准的英文 PRD
2. 已批准的英文 SPEC
3. 已批准的英文 PLAN
4. 当前代码 / tests / docs

如果现有代码或测试与本 SPEC 冲突，在没有通过文档规定的例外流程获得明确批准前，实施与评审都必须以已批准的 PRD + SPEC 为准。

## 3. 目的与实现授权

本 SPEC 定义了在冻结 V3 契约下，重建剩余 A 股维度的实现权威。

它要回答的问题包括：
- 剩余维度应如何建模，才能让下游执行只依赖一个 truth source
- 共享的 V3 维度语义，与市场特定的实现逻辑，应如何明确分层
- 本轮哪些模块边界、contracts、evidence bundles、freshness rules 和 exception semantics 具备权威性

本 SPEC **不** 授权以下行为：
- 重新打开 PRD scope
- 在本轮加入港股 / 美股 live 交付
- 超出薄层 support helper 范围的大规模 provider-platform abstraction 工作
- 静默替换 route
- 只满足 artifact 外形、却不满足冻结 truth 的薄壳式收口

## 4. 架构决策记录（ADR）

### ADR-001 — 共享维度语义继续作为全局权威；市场实现继续作为本地权威
**决策：**
冻结版 V3 中的维度语义、字段语义、artifact 语义与验收语义，继续作为共享权威层；A 股 provider route、fetch choreography、fallback 行为与字段落地方式，继续归属市场本地实现权威。

**驱动因素：**
- PRD 已明确要求保护共享语义与市场实现之间的分界面。
- 之前 live wave 的失败已经证明：一旦让某个市场的实现反过来定义共享语义，未来跨市场扩展一定会被污染。

**备选方案：**
- 先做完整的跨市场抽象
- 直接做 A 股专用实现，不显式保留分界面

**选择原因：**
这样既保留未来 HK/US 的扩展缝，又不会在本轮强行制造假的统一抽象。

**影响：**
- 共享语义放在冻结文档 / 维度 contract / artifact 规则中。
- A 股特有的 route truth 放在维度自有的 runtime 实现和维度级 helper 中。

### ADR-002 — 维度自有的 runtime truth 仍是唯一可接受的 truth center
**决策：**
每个重建维度都必须自行负责 acquisition、truth assembly 与最终 output shaping。orchestrator 与 shared 层不得吸收维度业务 truth。

**驱动因素：**
- 之前的 runtime monolith 已经证明中央化 truth 很容易悄悄漂移。
- 剩余维度差异足够大，重新把 truth 集中到中央 runtime，只会重演同样的问题。

**影响：**
- 每个重建维度都必须有显式的 owner module surface。
- shared helpers 可以保留为薄层，但维度 truth 必须留在本地。

### ADR-003 — 冻结 route truth 只能通过显式、带证据的 exception 被替代
**决策：**
默认情况下，V3 冻结下来的 route / function / method chain 就是权威依据。任何 route exception 都必须显式声明、可供 reviewer 审计，并且与发布后果绑定。

**驱动因素：**
- 过去的漂移往往从“临时为了方便换个 route”开始。
- PRD 明确要求 route correctness 高于 convenience。

**影响：**
- route substitution 绝不能隐式发生。
- exception artifacts 必须成为一等实施产物。

### ADR-004 — freshness 由维度类别决定，而不是套一条全局时效规则
**决策：**
freshness 必须按维度类别声明并执行。

**驱动因素：**
- 实时行情、交易日数据、财报期数据、事件日历、digest-first artifacts 的 freshness 语义本来就不同。
- PRD 已将 freshness 提升为一等验收关注点。

**影响：**
- 每个重建维度都必须声明自己的 freshness basis。
- 评审证据必须能说明本次应用的是哪条 staleness rule。

### ADR-005 — reviewer 可发现性属于产品质量要求；证据布局本身也是 SPEC 关心事项
**决策：**
每个 in-scope 维度都必须产出一份 reviewer 能稳定找到的 evidence bundle。PRD 只要求具备这个性质；本 SPEC 负责定义最低结构要求。

**驱动因素：**
- reviewer 已明确反馈：证据的可发现性不能再模糊。
- PRD 有意没有冻结具体模板，需要 SPEC 在此层收口。

**影响：**
- 每个 in-scope 维度必须有一份稳定 evidence bundle。
- 后续 PLAN 必须进一步定义生成步骤与校验步骤。

## 5. Requirement 编号

### RQ-001 — 本 SPEC 仅适用于已批准的 A 股重建波次
本 SPEC 仅适用于以下 A 股交付范围：
- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15

本轮不授权 HK/US live 扩展。

### RQ-001A — 本轮以维度开发为先，而不是以 runtime substrate 扩张为先
本轮默认的实现载体应是各 in-scope 维度自己的 Python surface。
除非某个极窄的 runtime 改动是为了维持已冻结的 contract 而绝对必要，并被明确论证为 exception，否则本轮不授权借机扩张 runtime substrate、增加 orchestrator 功能，或引入新的 central runtime business logic。

基于当前项目代码现状，剩余维度的重建必须默认假定：现有 runtime entry / registry chain 已足以作为默认集成路径。
因此，剩余维度的实现默认只应修改 `src/finance_data_collector/dimensions/`。
只有在现有 runtime surface 无法承载已批准的 dimension-owned result 时，才允许做最小化、保持 contract 不变的 runtime 适配。

凡是为了 in-scope 维度实现而触碰 `src/finance_data_collector/dimensions/` 之外的文件，都属于 exception-class change，必须在通过评审前提供 reviewer 可审计的证明。
最低要求包括：
- touched-file inventory
- 文件分类（`contract-carrying`、`shared-support`，或其他获批的 exception class）
- 为什么只改 `dimensions/` 不足以完成工作
- 具体承接或保留的是哪条冻结 contract
- 明确声明：没有把维度专属 business logic 挪进去
未声明的非 `dimensions/` 实现改动，在本 SPEC 下自动判定为 fail。

### RQ-002 — D14 必须保持狭义且冻结的范围
本轮 D14 的实现仅限于冻结版 V3 中 A 股内部 benchmark / regime-observation surface。
不得扩展为：
- generalized benchmark analytics
- cross-market regime modeling
- discretionary research features
- 超出冻结 D14 surface 的 narrative macro augmentation

### RQ-003 — D15 必须使用 authoritative conditional-linkage semantics
只有在 approved route truth 下存在 authoritative convertible linkage 时，D15 才能进入真实数据路径。
基于 heuristic linkage、推断 linkage、convenience mapping 或 name-based approximation 的做法，都不构成权威依据。

### RQ-004 — 每个重建维度都必须有显式 owner surface
每个 in-scope 维度都必须在仓库中暴露一个显式的 dimension-owned runtime surface，负责：
- acquisition / fetch
- truth assembly
- output artifact shaping
- 冻结版 applicability / incomplete-state semantics

### RQ-004A — 共享语义权威与市场本地实现权威必须明确分层
实现必须严格保留以下 ownership seam：
- shared authority 持有 dimension semantics、field semantics、artifact semantics，以及 applicability / incomplete-state 的含义
- market-local authority 持有 provider routes、acquisition choreography、市场特有 identity realization，以及 local derivation

market-local code 可以实现冻结语义，但不得重新定义或篡改 shared contract meaning。

### RQ-005 — 输出语义必须继续由维度 owner 持有，而不是由 orchestrator 持有
orchestrator 可以：
- route
- 调用 dimension owner
- 协调 persistence
- 基于 dimension outputs 组装下游 delivery objects

但 orchestrator 不可以：
- 定义 dimension route truth
- patch 业务字段
- 重新解释 dimension applicability semantics
- 在 packet / snapshot / index 装配时凭空补全缺失 truth
- 承载维度专属 fetch logic
- 承载维度专属 field shaping logic
- 承载维度专属 business fallback logic

### RQ-006 — shared helpers 必须保持薄层且不承载语义
shared runtime / provider helpers 允许承担：
- HTTP transport
- retries / timeouts
- 低语义 normalization utilities
- caching helpers
- 通用 parsing primitives
- reviewer / support metadata helpers
- 通用、contract-neutral 的 calendar / time / http / path primitives

但它们不得演化为：
- 跨维度 truth center
- 隐蔽的 provider arbitration layer
- 通用 route ownership engine
- 维度运行时 business logic 的垃圾堆
- 替代 dimension-owned fetch / truth / output code 的补丁层
- 维度专属数据采集、数据拼接、字段映射或维度内语义判断的归宿
- 维度专属 route tables 或 field matrices 的归宿
- 维度专属 fallback chains 或 linkage resolution 的归宿
- 维度 owner 之外的 business completion logic 或 multi-endpoint stitching 的归宿

### RQ-007 — 冻结 route truth 必须在字段块层面显式可审计
对每个重建维度，冻结版 V3 的 route truth 必须被表达得足够清楚，使 reviewer 能判断：
- 哪个 route / function family 才是权威来源
- 哪些字段是 provider-direct
- 哪些字段是 local-derived
- incomplete-state fallback 从哪里开始

### RQ-008 — exception handling 必须产出 reviewer 可审计的 exception artifacts
如果任何冻结要求或 route 无法按原样落地，实现必须输出一个维度级 exception artifact，为 reviewer 判断提供足够证据。
具体 schema 见下文的 evidence contract。

### RQ-009 — 每个重建维度都必须声明 freshness basis
每个 in-scope 维度必须声明一个 freshness basis，可取值包括：
- `real-time`
- `trading-day`
- `filing-period`
- `event-time`
- `digest-window`
- 其他在评审中被明确批准的类型

### RQ-010 — freshness enforcement 必须与维度类别语义一致
维度声明的 freshness basis 必须驱动：
- reviewer 对证据的预期
- stale data 的拒绝或降级行为
- 在无法获取及时 truth 时，系统应落到哪种 incomplete-state semantics

### RQ-011 — 每个 in-scope 维度都必须有 reviewer 可发现的 evidence bundle
每个 in-scope 维度都必须产出一份稳定的 evidence bundle，其中必须能追溯到：
- governing V3 section(s)
- 相关 frozen obligations
- live verification evidence
- freshness basis 与实际应用的 staleness rule
- exception artifact(s)，如有

### RQ-012 — digest-first 维度必须继续保持 digest-first
像 D9 这样的 digest-first 维度，不能被压扁成只有 JSON 外壳的薄壳实现；如果冻结版 V3 预期的是 markdown / digest-led surface，就必须保持这一形态。

### RQ-013 — applicable、partial、missing、unresolved、not_applicable 等状态必须诚实区分
实现必须保留冻结版 V3 中对这些状态的语义区分，不能把多个失败或缺失状态压扁成一个简化 flag。

### RQ-014 — D15 的状态矩阵必须显式且可测试
D15 至少必须显式支持并验证以下状态：
- authoritative mapping available → real conditional path eligible
- no authoritative mapping → `not_applicable`
- ambiguous / conflicting mapping → 使用冻结版 incomplete-state semantics
- provider failure after mapping discovery → 使用冻结版 incomplete-state semantics
- route-block after mapping discovery → 使用冻结版 incomplete-state semantics

### RQ-014A — 语法层标准化与语义层 linkage ownership 必须分开
实现必须明确区分：
- 语法层 / 通用输入标准化，可位于 shared 或 resolve-layer code
- 市场 / 维度 owner 持有的 semantic identity resolution、symbol/code realization，以及 authoritative linkage resolution

对 D15 而言，authoritative convertible linkage resolution 必须落在显式命名的 market / dimension-owned route truth 下，不能藏在通用 cross-dimension inference 或隐蔽的 shared linkage machinery 中。

### RQ-015 — reviewer evidence discoverability 必须跨维度稳定一致
reviewer 不应每看一个维度都重新猜一次证据放在哪里，或者不同维度的证明结构为何不一样。
可发现性必须稳定，而且可被机器审计。

### RQ-016 — 慢路径不可被忽略
本轮不要求做到极致优化，但对于明显偏慢的维度 fetch path，不能一句“后续再说”带过。
如果路径明显偏慢且本轮未优化，evidence bundle 或 exception / governance note 必须把这一点明确暴露出来供 reviewer 判断。

### RQ-017 — 已知 anti-pattern 在重建实现中一律禁止回归
至少不得重新引入以下问题：
- 把 weekday 当作 trading day 的 heuristics
- 明明 source 侧支持过滤，却先扫全市场再本地过滤
- 到处复制、彼此不共享的 fallback chains
- 用 fake completeness 掩盖 honest incompleteness
- 跳过 source docs / source code / route validation 导致的 route drift

## 6. Acceptance Criterion 编号

### AC-001 — 范围纪律
本轮只实现已批准的 A 股维度 `D3/D4/D5/D6/D8/D9/D14/D15`。

### AC-002 — D14 狭义范围纪律
D14 的实现与证据都不得超出冻结版 V3 中 A 股内部 benchmark / regime-observation surface。

### AC-003 — D15 authoritative-linkage 纪律
D15 不得依赖 heuristic 或 convenience linkage 进入真实路径。

### AC-004 — 维度 owner 纪律
每个 in-scope 维度都必须有清晰的 owner surface，负责 fetch、truth assembly 与 output shaping。

### AC-004A — 共享语义与市场本地落地的分层纪律
共享语义必须稳定停留在 shared authority layer，而市场本地实现仅限于 route / provider / acquisition / local-realization 相关职责。
任何市场本地实现都不得重新定义 shared field meaning、artifact meaning 或 applicability / incomplete-state meaning。

### AC-005 — orchestrator 薄层纪律
不得把维度专属的业务 truth 重新集中到 orchestrator 或 delivery assembly 层。

### AC-005A — shared helper 薄层纪律
shared helpers 必须保持薄层、非语义化。
它们不得吸收 provider arbitration truth、维度语义解释、applicability semantics、linkage semantics 或隐蔽的 business completion logic。
只要 reviewer 发现任何 shared / runtime / provider 文件新增了某个 in-scope 维度的 route tables、field matrices、fallback chains、linkage resolution、business completion，或 multi-endpoint stitching 逻辑，就应直接判 fail。

### AC-005B — 不得继续长出新的 runtime monolith
本轮不能靠继续膨胀 central runtime scripts，把维度工作塞进新的混合职责 monolith 里完成。
每个维度的业务逻辑必须留在 dimension-owned code 中，而不是继续堆进 orchestrator 或其他 shared runtime 文件。
对 reviewer 而言，本轮默认的 passing pattern 是：维度专属 fetch、stitching、shaping 以及维度内 fallback 行为都位于 `src/finance_data_collector/dimensions/`；如确有 runtime 改动，也只能是窄范围、用于承载 contract 的适配，而不是新的维度逻辑容器。
任何 in-scope 实现只要触碰 `dimensions/` 之外的文件，就必须附带规定的 exception-class proof bundle；否则即使 tests 全绿，仍然视为失败。

### AC-006 — route truth 纪律
每个重建维度都必须能对照冻结版 route truth 被审计，并能区分 provider-direct 与 local-derived。

### AC-007 — exception 纪律
任何无法按原样实现的冻结要求，都必须产出 reviewer 可审计的 exception artifact。

### AC-008 — freshness 声明纪律
每个重建维度都必须声明 freshness basis，并执行与之兼容的 staleness rule。

### AC-009 — live verification 纪律
每个重建维度都必须有 reviewer 可审计的 live verification evidence，足以支撑其宣称的 truth surface。

### AC-010 — reviewer traceability 纪律
每个 in-scope 维度都必须能从 V3 obligations 稳定追溯到实现证据，而且 reviewer 能直接发现这条链路。

### AC-011 — D15 条件状态纪律
D15 必须显式验证：
- authoritative mapping present
- mapping absent → `not_applicable`
- ambiguous / conflicting mapping
- provider failure after mapping discovery
- route-block after mapping discovery
并在需要时使用正确的冻结版 incomplete-state semantics。

### AC-011A — D15 linkage ownership 纪律
D15 的 authoritative linkage resolution 必须能被评审清楚地归属到某个显式命名的 market / dimension authority surface，而不是藏在 shared inference 或 generic orchestration glue 中。

### AC-012 — digest-first 保持纪律
digest-first surfaces 必须在实质上符合冻结版 artifact 预期，不能退化成名义上“有个壳”的实现。

### AC-013 — honest incomplete-state 纪律
凡是冻结版 V3 要求区分的 applicable / partial / missing / unresolved / not_applicable 语义，必须继续保留，不得混为一谈。

### AC-014 — anti-pattern 防回归纪律
重建后的实现不得重新引入上一轮 live wave 已识别的已知坏模式。

### AC-015 — 慢路径可见性纪律
明显偏慢的维度路径，要么被改进，要么被明确暴露在 reviewer evidence 中。

## 6A. 本轮验收基线

本节是本轮工作的显式验收基线。
它刻意写成 reviewer-facing checklist，直接从冻结 truth source 推导出来，必须与详细 AC 条款、evidence-bundle contract、D15 review matrix 以及 requirement-to-verification mapping 一并阅读。

### 6A.1 route 正确性
实现必须使用冻结版 V3 中的 route / function / method chain，除非团队能够明确证明该冻结 route 客观上已经损坏、不可用，或原文写错。
不得为了方便而静默更换 route。

### 6A.2 只接受有 truth 支撑的数据
输出必须由真实 endpoint data 支撑。
实现不得使用 placeholders、fake payloads、捏造的字段值、冒充 live 输出的静态 fixtures，或看起来结构完整、实则不真实的 shells。

### 6A.3 freshness 与“非空”无关
系统不得把过期缓存、历史样例或旧数据包装成当前 live truth。
字段“有值”并不代表可接受；如果底层 truth 已经过期、日期基准错位，或不满足当前 surface 所宣称的 freshness，就不能视为通过。

### 6A.4 字段值必须语义正确
字段值必须在 target、market、timestamp / date basis、单位、route family，以及 provider-direct / local-derived ownership 等方面都语义正确。
仅仅“语法上合法”不够；若含义错了，仍然不通过。

### 6A.5 失败与 incomplete-state 必须诚实呈现
当完整 truth surface 无法获得时，系统必须按冻结版 partial / missing / unresolved / uncertainty semantics 收口，而不是假装完整。
本质不同的 incomplete states 不得被压扁成一个 generic outcome。

### 6A.6 顶层消费链必须保持干净
runtime output 必须保留 provenance 与 source distinctions，而不是在顶层 assembly layer 被统一洗平。
顶层 contract 不得把历史上的 contract pollution 固化下来。

### 6A.7 验证必须可信，而不是只看 shape 过绿
一套测试是否通过，只有在它能够证明 truth alignment，而不只是证明 shape 合法时，才有意义。
tests 与 review evidence 必须共同证明：重建后的 surfaces 保住了 truth、语义与冻结边界。

### 6A.8 冻结版 V3 是硬验收基线
最终验收必须以冻结版 V3 文档作为硬基线。
对每个重建 surface，评审都必须指出：其受哪个 V3 section 约束、适用哪些 frozen field-matrix obligations，以及受哪些 frozen route / library / function-chain constraints 绑定。
如果代码和 tests 全绿，但结果已经偏离冻结版 V3，仍然不能通过验收。

### 6A.9 验收要落到 schema 级，而不只是维度级
验收必须落到 schema 级。
对每个重建维度，实现及其 proof set 都必须证明：
- 必需的 frozen fields 存在
- 字段名和嵌套结构符合冻结 schema
- ownership 正确
- applicable / partial / missing / unresolved 语义被保留
- 任何 digest-first 细节都被放在正确的 sidecar / index / metadata surface，而不是被静默丢弃

### 6A.10 无法满足冻结要求时，必须有 evidence packet
如果某项冻结 obligations 无法按原文落地，仓库不得静默缩小 scope。
必须生成一份 reviewer 可审计的 evidence packet，明确说明：
- 哪个 frozen field、route 或 obligation 无法实现
- 已尝试过哪些 implementation paths
- 哪些 provider / runtime 证据证明了 blocker 的存在
- 当前准确采取了什么 fallback behavior
- 如果 V3 本身疑似写错，建议如何修正文档
没有这份 packet，“实现不了”不能作为合法收口理由。

## 7. 组件 / 模块

### 7.1 Canonical documents
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- PLAN: `docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.md`（待编写）

### 7.2 维度 owner modules
预期的权威实现面位于 `src/finance_data_collector/dimensions/`。
本 SPEC 不强制规定每种职责必须拆成单独文件，但每个 in-scope 维度都必须暴露清晰的 owner entrypoint 与清晰的 runtime responsibility boundary。
对本轮而言，默认开发主战场是 dimension-owned Python modules，而不是 central runtime layer。

本轮目标维度族包括：
- `d3_*`
- `d4_*`
- `d5_*`
- `d6_*`
- `d8_*`
- `d9_*`
- `d14_*`
- `d15_*`

### 7.3 Shared runtime support
预期的 shared utilities 可放在：
- `src/finance_data_collector/runtime/support/`
- `src/finance_data_collector/providers/`

前提是这些 helpers 必须保持薄层、非语义化。
本轮不把 `src/finance_data_collector/runtime/` 视为 in-scope 维度实现的主要开发目标。
只有在需要维持冻结的外部 contract、移除遗留 central-truth leakage，或支撑已授权的薄层协调行为时，才允许进行窄范围 runtime 改动。
在当前项目拓扑下，runtime 只被视为 orchestration 与 shared support 的承载层，而不是剩余维度重建逻辑的默认归宿。

### 7.4 Reviewer evidence artifacts
本 SPEC 要求在 canonical execution-artifact root 下，为每个 in-scope 维度各放置一份 evidence bundle：
- `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/`

在该 root 下，reviewer discoverability 必须通过以下机制保持稳定：
- 每个维度一个 bundle 目录，以 dimension id 作为键
- 一个根 manifest 文件，固定命名为 `bundle-manifest.json`
- 稳定的 bundle naming，让 reviewer 不用猜目录名或 artifact type

根 manifest `bundle-manifest.json` 必须是 JSON，并且对每个 in-scope 维度至少包含以下字段：
- `dimension_id`
- `bundle_dir`
- `trace_file`
- `field_block_trace_file`
- `live_verification_file`
- `freshness_file`
- `exception_files`
- `status`
- `last_updated_at`

每个维度 bundle 至少必须包含这些锚点文件：
- `trace.json`
- `field-block-trace.json`
- `live-verification.json`
- `freshness.json`
- `acceptance-checklist.json`
- `exceptions/`（目录；没有 exception artifact 时也可为空）

如果该维度的实现曾触碰任何非 `dimensions/` 文件，该 bundle 还必须包含 `non-dimensions-exception.json`。

PLAN 可以进一步定义生成命令与逐步流程，但不得迁移这个 canonical root、改名 canonical root manifest，或删除这组强制锚点文件。

## 8. 接口 / 契约

### 8.1 Dimension owner entrypoint contract
每个 in-scope 维度都必须暴露一个可调用的 runtime surface：接收 normalized target context，返回符合当前维度架构的正式 dimension result artifact，或 digest / output pair。
该 owner surface 也是本轮默认承载 per-dimension fetch logic、truth assembly、output shaping 与 dimension-local fallback handling 的地方。
除非确有显式声明的窄范围 contract-carrying runtime adaptation，否则每个剩余维度都应当能够在不修改 shared support 之外的 runtime layer 的前提下完成核心实现。

owner 最低职责包括：
- 消费 input target normalization 的结果
- 组织维度 fetch 流程
- 持有 route / fallback truth ownership
- 生成最终 output
- 显式表达 status / incomplete-state semantics

### 8.2 Reviewer evidence bundle contract
每个 in-scope 维度都必须有一份 evidence bundle，至少稳定指向以下内容：
- governing V3 section(s)
- 本次实现使用的 frozen route family / route notes
- live verification evidence
- freshness basis 与 staleness rule
- exception artifact(s)，如有
- acceptance checklist / trace anchor

此外，discoverability 还必须通过以下方式稳定：
- 根 manifest `bundle-manifest.json` 指向所有 in-scope 维度 bundle
- bundle 目录与核心 evidence files 命名稳定
- 不允许按维度临时改放位置，让 reviewer 每次重新猜路径

最低锚点文件语义要求如下：
- `trace.json` 必须标明 governing V3 sections、frozen obligations、authoritative route family，以及 owner surface
- `field-block-trace.json` 必须提供 §8.4A 要求的字段块粒度证明单元
- `live-verification.json` 必须标明 target、source / endpoint、fetch timestamp 与 proof sample
- `freshness.json` 必须标明 freshness basis、stale rule、observed recency basis，以及 freshness 不满足时的 downgrade / outcome
- `acceptance-checklist.json` 必须把适用的 AC IDs 映射到 pass / fail / incomplete，并附 evidence refs；如果任何 applicable field block 缺少 §8.4A 要求的证明，必须直接 fail
- `non-dimensions-exception.json`（如需要）必须满足 RQ-001A 中对 exception-class proof 的要求

### 8.3 Exception artifact 最低契约
每个 exception artifact 至少必须记录：
- dimension id
- 有争议的 frozen obligation 或 route
- 已尝试的 implementation path(s)
- 具体的 failure / mismatch evidence
- 当前 fallback 或 blocked behavior
- 建议的 release consequence（如 `partial`、`blocked` 等）
- 是否建议修正 V3 文档

### 8.4 Live verification evidence 最低契约
每条 live verification record 至少必须记录：
- dimension id
- 用于验证的 target identity
- provider 或 endpoint source
- fetch timestamp
- 足以供 reviewer 审计的 artifact / value sample
- freshness basis 的上下文

### 8.4A 冻结 route 与字段块证明单元契约
对于每个 in-scope 维度中的每个适用 frozen field block，evidence bundle 都必须至少给出一条字段块粒度的 proof row，或一个被明确认定等价的证明单元。
每条 proof row 至少必须映射：
- frozen obligation id 或 field-block identifier
- governing V3 section / field-matrix anchor
- authoritative route 或 family
- provider-direct vs local-derived ownership
- proof reference(s)
- fallback boundary / first incomplete-state boundary
- status（`covered`、`not_applicable`、`exception`，或其他获批状态）

该证明单元的 canonical 位置是 `field-block-trace.json`。
只要任何 applicable frozen field block 在该证明单元中缺失覆盖，该维度就不能通过验收。
只给粗粒度 bundle summary 不足以满足要求。

### 8.5 D15 条件状态验证契约
D15 的验证必须显式证明一个或多个代表性 target，或受控状态用例，覆盖以下分支：
- authoritative mapping success
- no authoritative mapping
- ambiguous / conflicting mapping，或等价的受控证明条件
- mapping 发现后 provider failure 或 route-block 的情况（如可自然复现，或能通过受控测试路径模拟）

此外，D15 bundle 还必须包含一份面向 reviewer 的 `d15-review-matrix.json`，对每个必需分支记录：
- `branch_name`
- `trigger_condition`
- `expected_terminal_state`
- `proof_mode`（`live` 或 `controlled`）
- `governing_v3_trace`
- `required_evidence_refs`
- `linkage_authority_surface`（精确到 owner module / function / route）

如果某个分支使用 controlled proof，则该 matrix 及其关联证据必须说明：受控触发机制是什么，以及为什么在本轮评审中该分支不以 live proof 作为权威路径。

### 8.6 Freshness declaration contract
每个 in-scope 维度都必须声明：
- freshness basis
- stale threshold 或 stale-evaluation rule
- 无法满足 freshness 时的 downgrade behavior

### 8.7 Downstream truth boundary contract
下游 delivery surfaces 只能消费正式的 dimension outputs 及其声明语义，不得依赖隐藏的中间 payloads。

## 9. 数据流

本轮的权威数据流如下：
1. request 通过既有 CLI / runtime entry 进入系统
2. target 被解析为 normalized identity context
3. orchestrator 将请求路由到 dimension owner
4. dimension owner 执行 provider fetch / route truth / local derivation
5. dimension owner 产出带显式状态语义的最终 artifact(s)
6. reviewer evidence bundle 由同一条权威路径生成或刷新
7. downstream delivery layers 只消费正式的 dimension outputs

以下数据流模式属于未授权行为：
- central runtime / business glue 在维度 fetch 完成后重写 dimension truth
- downstream layers 通过 debug / raw payload 反推业务 truth
- evidence bundles 靠手工编写，且无法回链到真实 runtime outputs

## 10. 失败 / 错误处理

### 10.1 冻结 route 失效
当冻结 route 无法按原样实现时：
- 不得静默替换成 convenience routes
- 必须产出 exception artifact
- 必须暴露正确的 release consequence
- 必须保留 reviewer traceability

### 10.2 incomplete-state 处理
当无法获得完整 truth 时，必须依据冻结版语义落到正确状态之一：
- `partial`
- `missing`
- `unresolved`
- `not_applicable`
- 或其他已批准 surface states

### 10.3 freshness 失效
如果某维度违反了自己声明的 freshness rule：
- 不得把 stale truth 当作 current truth 展示
- 必须按照该维度声明的规则降级或标记为 incomplete
- 必须在 reviewer evidence 中显式暴露这一点

### 10.4 D15 的失败处理
对 D15：
- no authoritative mapping → `not_applicable`
- ambiguous / conflicting mapping → 使用 D15 review matrix 中显式命名的 incomplete-state semantics
- mapping 已发现，但 provider / route 失败 → 使用 D15 review matrix 中显式命名的 incomplete-state semantics

### 10.5 慢路径处理
如果某条明显偏慢的路径在本轮无法合理优化：
- 不得隐瞒
- 必须在 evidence / governance 输出中清楚暴露
- 必须确保后续 PLAN 写明如何评审该问题

## 11. 兼容性 / 迁移

### 11.1 Brownfield 兼容性
本 SPEC 假设仓库已经存在既有维度 surfaces 和之前 live wave 的重建模式。
剩余维度的工作必须接入这个 brownfield 现实，而不是假装仓库是 greenfield。

### 11.2 跨市场兼容边界
本轮必须保留未来扩展到 HK / US 的缝，但当前阶段不要求 live HK / US 交付，也不要求先完成共享跨市场抽象或跨市场 parity。

### 11.3 延续上一轮 live wave 的 anti-pattern 经验
上一轮 live wave 的已知教训，属于本轮迁移权威的一部分；只有在保持薄层、非语义化的前提下，才允许把这些经验沉淀成可复用 rules / helpers。

## 12. 验收语义

### 12.1 Pass 语义
某个维度只有在其 frozen obligations、route truth、freshness basis 与 reviewer evidence 都被充分满足时，才算通过。

### 12.2 Partial 语义
某个维度只有在 incomplete-state semantics 明确、且 reviewer 能看见的前提下，才可能被部分接受；不能借 nominally complete structure 掩盖不完整事实。

### 12.3 Blocked 语义
当某项必需的 frozen obligation 无法满足，且在不进一步设计 / 审批的情况下也无法用 release-compatible incomplete-state 合法收口时，该维度即为 blocked。

### 12.4 Review discoverability 语义
如果证据虽然“技术上存在”，但 reviewer 无法稳定找到，或无法可靠地与该维度的 V3 obligations 对应起来，则视为不可接受。

## 13. 验证策略

### 13.1 验证层次
每个 in-scope 维度的验证至少必须包括：
- structural / schema verification
- route-truth verification
- live verification
- freshness verification
- incomplete-state verification（如适用）
- reviewer traceability verification

### 13.2 按维度类别划分的验证目标
- **D3 / D4 / D5 / D6 / D8 / D14**：以 structured artifact verification 为主
- **D9**：以 digest-first artifact verification 为主，并补充 sidecar / metadata checks
- **D15**：既要做 structured artifact verification，也要做 conditional-state matrix verification

### 13.3 测试拓扑规则
维度语义回归测试默认应位于 `tests/dimensions/...`，而不是泛化放进 runtime integration suites；除非该断言的目标本身就是 orchestration / integration behavior。

### 13.4 证据生成规则
live verification 与 exception evidence 必须具有足够的可复现性，以便后续 PLAN 明确写出具体命令和输出路径。

## 14. Requirement-to-verification mapping

| Requirement ID | Acceptance Criterion ID | Verification Method | Evidence / Command expectation |
|---|---|---|---|
| RQ-001 | AC-001 | scope audit | canonical PRD/SPEC/PLAN + dimension inventory |
| RQ-001A | AC-005B | topology/boundary audit + exception-class proof audit | dimensions-first implementation shape + declared non-dimensions touches |
| RQ-002 | AC-002 | design/review audit | D14 trace row + evidence bundle |
| RQ-003 | AC-003 | targeted semantic tests + live verification | D15 mapping-state evidence |
| RQ-004 | AC-004 | code inspection + targeted tests | owner entrypoint references |
| RQ-004A | AC-004A | seam audit + targeted tests | semantic-authority vs market-local-authority proof |
| RQ-005 | AC-005 | orchestration audit | no business-truth patching in orchestrator |
| RQ-006 | AC-005A / AC-005B | helper-boundary audit + touched-file classification audit | shared-helper scope inspection + explicit fail-condition check |
| RQ-007 | AC-006 | route-truth review + field-block proof audit | V3 mapping + trace bundle + field-block-trace coverage |
| RQ-008 | AC-007 | exception artifact validation | exception bundle existence + schema check |
| RQ-009 | AC-008 | freshness declaration audit | per-dimension freshness metadata |
| RQ-010 | AC-008 / AC-013 | stale / incomplete behavior tests | stale-path evidence or controlled proof |
| RQ-011 | AC-010 | evidence-bundle audit | reviewer-discoverable bundle per dimension + canonical anchor files |
| RQ-012 | AC-012 | artifact-shape and content review | D9 digest artifact + sidecar |
| RQ-013 | AC-013 | semantic-state tests | partial / missing / unresolved / not_applicable checks |
| RQ-014 | AC-011 | D15 state-matrix verification | explicit state proof set |
| RQ-014A | AC-011A | ownership audit + targeted tests | linkage ownership proof + named authority surface in D15 matrix |
| RQ-015 | AC-010 | discoverability audit | stable path / index references |
| RQ-016 | AC-015 | runtime timing evidence | timing notes in evidence bundle |
| RQ-017 | AC-014 | anti-pattern audit + targeted tests | route/date/filter/fallback checks |

## 15. 覆盖缺口

在 SPEC 草稿阶段，当前允许保留的 coverage gaps 仅包括：
- 每个维度 live verification 的具体命令集推迟到 PLAN 收口
- D15 某些 failure branches 的 controlled test mechanics，可能要在实现探索后才能最终冻结到 PLAN
- 各维度 stale threshold 的具体数值，可能还需要一次结合实现现实的校准，但 freshness-basis contract 本身已在这里冻结

上述 gaps 都不意味着对应的 acceptance property 可以被跳过。

## 16. 评审备注

### Architect
待评审。

### Critic（批评者评审位）
待评审。

### 补充评审人
尚未请求。

## 17. 用户审批

- 审批人：待定
- 审批时间：待定
- 备注：待定
