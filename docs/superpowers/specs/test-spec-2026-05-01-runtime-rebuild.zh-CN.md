# Test SPEC —— finance-data-collector runtime 重构

- 日期：2026-05-01
- 项目根路径：`/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- 关联 PRD：`docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
- 状态：Draft for review

## 1. 目的与权威性

本 SPEC 是针对已批准 PRD 的 runtime 重构实现权威文档。

本轮工作的权威顺序：
1. 已批准的英文 PRD
2. 已批准的英文 SPEC
3. 已批准的英文 PLAN
4. 当前代码 / tests / docs

如果当前代码与本 SPEC 冲突，除非有明确批准的偏离，否则实现与 review 应以已批准的 PRD + SPEC 为准。

## 2. 与 PRD 的范围关系

本 SPEC 将已批准 PRD 翻译成以下实现权威：

- 仓库级 runtime substrate 重塑
- 17 维 runtime ownership 建立
- 当前 live 波次（`D1/D2/D7/D10/D12/D16/D17`）迁移
- 最终消除 central runtime monolith 的真相所有权
- 建立防止 giant-file runtime 复发的治理规则

本 SPEC **不**授权：

- 超出已批准迁移波次之外的新 live 维度开发
- provider 平台过度抽象
- 除为 ownership-preserving migration 必需外的 persistence model 重设计
- 超出已批准 runtime 重构目标之外的推测性框架工程

## 3. 架构决策记录（ADR）

### ADR-001 —— Runtime 真相转为维度所有
决策：
- 维度 runtime 真相必须由维度专属 runtime 模块持有，而不是由 central runtime monolith 文件持有。

原因：
- 17 个维度之间语义差异很大。
- central runtime truth 已经造成维护与 AI 执行失败模式。

结果：
- `dimensions/` 将成为维度 runtime ownership 的正式归属层，或成为维度主模块组的正式中心。

### ADR-002 —— 共享 runtime 层必须刻意保持很薄
决策：
- 共享 runtime 代码只能保留薄工具层，不能长成通用 provider 抽象平台或 central truth manager。

原因：
- provider 天然异构，不适合被强行统一抽象。
- 过度抽象只会换个更优雅的名字制造新的复杂度。

结果：
- 共享层可以提供 HTTP/retry/cache/attempt metadata/normalize helper，但不能拥有 provider truth orchestration。

### ADR-003 —— Orchestrator 只做路由与交付编排
决策：
- orchestrator 可以路由、迭代、组装交付对象，但不能拥有维度 truth、provider fallback truth 或维度 payload assembly。

原因：
- 当前 orchestrator 已经演化成 runtime 系统的隐藏业务剧本。

结果：
- 任何把维度特有逻辑重新塞回 orchestrator 的设计，都视为 out of spec。

### ADR-004 —— 先立完整 17 维 substrate，再迁 live 波次
决策：
- 重构后的 runtime substrate 必须服务完整 17 维体系，虽然本阶段只迁 7 个已 live 维度。

原因：
- 防止再次造出一个只适配当前 live 子集的局部架构。

结果：
- 非 live 维度也必须在本阶段拥有正式 runtime ownership slot，即使它们没有 live provider/data implementation。

### ADR-005 —— 权威要最小但明确，不能过度冻死
决策：
- 本 SPEC 只定义防止隐藏再中心化所需的最小权威边界与最小契约，同时保留多种合理实现路径的空间。

原因：
- 这轮重构必须足够严格以防 drift，但又不能 rigid 到因为前期某个冻结判断失误，就逼后续实现机械性跑偏。

结果：
- 本 SPEC 中的 contract 应被理解为最小必要 shape/semantics，而不是强制引入多余框架仪式。

### ADR-006 —— Registry 与 dimension-result envelope 必须可机审
决策：
- Registry entries 与 dimension results 必须暴露最小可检查 envelope，使 audit、cutover review 与 downstream consumption 不需要依赖 hidden central glue。

原因：
- 如果 registry/result shape 不能被机器和 reviewer 稳定检查，实现就可能表面合规、实则通过 packet/snapshot/index glue 或名义 placeholder registration 重新中央化。

结果：
- registry 与 dimension-result 的最小 contract，不是约定俗成，而是正式 authority surface。

## 4. 需求集合

### R-001 —— 仓库级 runtime ownership map 必须明确
仓库必须暴露出清晰 ownership model，其中：
- `dimensions/` 持有维度 runtime truth
- `runtime/` 持有 orchestration、lifecycle 与薄 shared runtime support
- `providers/` 被限制为薄 provider support/helpers，不能升级成 truth center
- `models/` 持有结构定义，不持有 runtime execution
- `resolve/` 只持有 target/identity resolution
- CLI 只持有 invocation

### R-002 —— 每个维度都必须拥有正式 runtime ownership slot
全部 17 个维度都必须在重构后的结构中拥有正式 runtime ownership slot。

对非 live 维度而言，最低支持标准是：
- 显式 runtime registration/ownership
- 显式 execution path classification（`live`、`stub` 或 `not_applicable`/等价）
- 显式 output/schema ownership
- 不再隐藏依赖 central runtime monolith 文件

本阶段不要求非 live 维度拥有 live provider/data implementation。

### R-003 —— 当前 live 波次必须迁移到新 substrate
本阶段必须迁移以下维度：
- D1
- D2
- D7
- D10
- D12
- D16
- D17

对每个已迁移 live 维度，runtime truth 都必须脱离旧 central monolith path。

### R-004 —— 维度 runtime 模块必须拥有完整维度执行链
对每个维度，正式 ownership chain 必须覆盖：
- acquisition/fetch responsibility
- truth assembly responsibility
- frozen schema/artifact output responsibility

物理文件布局可以不同，但这些职责不能继续模糊地分裂在维度表层与 central runtime monolith 之间。

### R-005 —— Orchestrator 不得拥有维度业务真相
Orchestrator 可以：
- 读 registry
- 路由到 dimension owners
- 协调 lifecycle
- persist artifacts
- 基于维度产物生成 index/snapshot/packet

Orchestrator 不可以：
- 为某维度定义 provider routes
- 组装维度 truth
- 编码维度 fallback semantics
- 在交付阶段补齐维度字段

### R-006 —— 共享 runtime 代码必须保持很薄
共享 runtime 模块只允许包含低语义、可复用支撑，例如：
- HTTP/retry/timeout wrappers
- cache utilities
- provider-attempt metadata helpers
- common normalization helpers
- common exceptions

共享 runtime 模块不得演化成：
- unified provider abstraction platform
- central dimension truth builder
- hidden global fetch pipeline

### R-007 —— Provider-specific route logic 默认留在维度本地
对于异构 provider/source（如 akshare、yfinance、efinance、eastmoney、jin10 等），其 route 细节默认留在维度拥有的 runtime 模块中；只有 truly low-semantic 且可复用的小工具，才允许进入共享层。

这里有一个实用判定：如果移除 dimension names / business branches 后，这个 helper 仍然 genuinely useful，它才可能算 thin shared support；如果它编码了 source preference、fallback priority、field completion logic 或 dimension-specific route choice，它就不算 thin，必须留在 dimension-local。
### R-008 —— Shared delivery objects 只能消费维度产物
`artifact_index`、`shared_snapshot`、`packet` 及相关交付层对象，必须消费维度产出的正式结果。
它们不得变成替代 truth source，也不得依赖 central runtime 的隐藏中间 payload 作为真相。

Downstream consumers 只允许读取：
- 已声明的 dimension-result envelope fields
- 冻结的 dimension artifact payloads

不得读取 owner-internal state、临时局部变量或未声明的 intermediate payload structure 来恢复业务语义。

### R-009 —— Brownfield 迁移必须把当前 live 行为当作 discovered truth
迁移过程中，当前 live 行为必须被视作 discovered brownfield truth，除非某个偏离被明确记录并批准。

如果 frozen docs 与当前 live runtime behavior 出现分歧，迁移过程必须显式暴露并解决，而不是静默选边。

### R-010 —— Central monolithic runtime truth 必须被消除
最终状态必须移除永久性的 duplicate runtime truth path。
在完成态：
- 不得有 central file 继续作为多个无关职责的隐式 execution truth
- 已迁移 live 维度不得继续依赖旧 monolith path 作为 authoritative truth
- 临时桥接要么被删除，要么缩为极小且显式、带删除条件的短期 shim

### R-011 —— 反复发治理必须内建在设计里
重构后的结构必须内建治理约束，防止 giant-file runtime ownership 再次复发。这些约束必须足够强，能直接支持后续 review 与 plan gate。

### R-012 —— 最小接口权威必须明确
重构后的设计必须定义以下最小 contract surface：
- dimension registry entries
- dimension runtime owner entrypoints
- execution-path classification semantics
- downstream delivery 消费的 dimension output artifact shape
- allowed error/empty/not-supported semantics

该要求是刻意“最小化”的：它存在是为了防止隐藏 glue 设计失控，而不是为了强制上重框架。

### R-013 —— Canonical downstream truth boundary 必须明确
Dimension output artifacts 是下游交付层唯一 authoritative downstream truth。

Raw provider payload、fetched intermediate payload、debug/support payload 可以存在，但：
- 它们不是 authoritative downstream truth
- 下游层不得从它们中反推缺失业务语义
- 除非先经过 dimension-owned truth assembly，否则它们只能作为 support/debug material

### R-014 —— 迁移 cutover 权威必须明确
重构后的设计必须定义以下最小 cutover authority：
- 单个已迁移维度何时可切为 canonical
- 仓库级 final cutover 何时允许
- retire 旧 truth path 之前所需证据
- rollback 如何被限制在 migration-only use

### R-015 —— Non-live dimension contract 必须明确
对任何 non-live 维度，重构后的设计仍必须提供最小可用 contract，包括：
- registry presence
- callable owner path
- explicit execution classification/status
- explicit output placeholder/absence contract
- `stub` / `not_applicable` / 等价状态的 explicit reason semantics

`stub` 与 `not_applicable` 结果必须返回与 live dimensions 相同的 top-level dimension-result envelope，而不是逼 orchestrator 再写 special case。

### R-016 —— 模块级 scope boundary 必须明确
除了全局 in-scope/out-of-scope 之外，重构后的设计还必须把主要仓库区域的 module-level non-goals 讲清楚，避免实现仅因“全局范围理解过松”而 drift。

### R-017 —— Test topology 必须与 runtime topology 对齐
重构后的仓库必须把 runtime/control-plane 验证与 dimension semantic 验证清晰分开。

至少要求：
- `tests/runtime` 只负责 orchestration、lifecycle、persistence/control-plane surfaces、shared execution governance、runtime profile/budget 行为、selected-dimension gating
- `tests/dimensions` 必须负责 dimension artifact truth、schema semantics、coverage/missing-reason honesty、uncertainty flags、dimension-local fallback semantics，以及在 dimension artifacts 中暴露的 provider-governance visibility
- dimension business-truth regression 不得默认继续写在 `run_collection` 级测试里，除非测试目的明确就是 orchestration integration
- 对已迁移维度，任何新加的 dimension semantic regression test 默认必须落到 `tests/dimensions/<dimension>/...`；只有在断言目标明确是 orchestration/integration contract 时，runtime-level test 才允许覆盖同一路径

### R-018 —— Runtime test suites 不得继续充当 central-monolith 代理
重构后的 test topology 不得继续保留 giant runtime test files，作为旧 runtime monolith 的隐式替身。

至少要求：
- 文件名必须真实反映其 dimension/concern scope
- orchestration、artifact readers/control-plane、shared registry、runtime profile/budgeting、route-governance 等 concern class，不得长期混在同一个 runtime test file 里
- 与实际 scope 不匹配的 legacy filename 属于 non-compliant，迁移时必须重命名或拆分

## 5. 必需的组件形态

## 5.1 维度所有的 runtime 层
重构后的仓库必须暴露出维度所有的 runtime 模块，使每个维度正式拥有：
- fetch/acquisition
- truth assembly
- output/schema mapping

本 SPEC 不强制最终精确文件名，但必须保证维度 ownership 无歧义。

## 5.2 轻量 orchestration 层
重构后的 `runtime/` 层必须包含：
- orchestration entrypoints
- dimension registry wiring
- lifecycle control
- delivery-object assembly order
- 仅 very-thin shared runtime helpers

## 5.3 轻量 provider-support 层
重构后的 `providers/` 层可以包含：
- 薄 provider helpers
- provider metadata/governance helper structures
- 狭义可复用 source utilities

但它不得成为维度 runtime truth 的 canonical center。

## 5.4 正式 dimension registry
必须存在 registry-like 机制，使 orchestrator 能发现全部 17 个维度的 owner。
该机制必须支持 `live`、`stub` 与 `not_applicable`/等价 execution path，且不得把逻辑重新藏回 central file。

## 5.5 最小接口权威
本轮重构至少必须定义以下 contract surfaces。

### Registry entry 最小 contract
每个 dimension registry entry 至少必须能标识：
- dimension identity
- owner path/owner binding
- execution classification（`live`、`stub`、`not_applicable` 或批准的等价命名）
- 若交付编排需要，则包含 output mode/classification
- canonical output kind
- cutover state（`legacy`、`bridged`、`canonical_new` 或批准的等价命名）
- migration-wave applicability

本 SPEC 不强制一种唯一数据结构，但这些语义必须存在、可检查，并且可对完整 17 维执行 machine-auditable 审计。

为满足合规要求，这些 registry 语义必须能从单一、可枚举审计的 authority surface 中被发现，而不是要求 reviewer 从多处文件、注释或隐式约定中自行重建。

### Dimension owner entrypoint 最小 contract
每个 dimension owner 都必须暴露可调用 entrypoint 或等价 invocation surface，它接收 normalized runtime target context，并返回 formal dimension result。

具体采用 function/class/module 哪种形态可以不同，但 owner path 必须显式可调用，不能依赖隐藏的 central-file business glue。

### Execution classification 最小语义
至少：
- `live` 表示该维度在本阶段具备 active runtime acquisition/truth/output path
- `stub` 表示该维度属于相关 target class / architecture slot，但本阶段尚未提供 full live acquisition implementation
- `not_applicable` 表示该维度被正式定义了，但当前 target/context 即使在成熟架构下也不适用

如果 classification 取决于 target/context，可在 runtime 中计算，但结果语义必须在返回的 dimension result 中保持显式。

允许使用等价命名，但语义不得实质改变。
如果使用 approved equivalent naming，则同一 auditable authority surface 中必须显式提供它与本 SPEC canonical terms 的映射关系。

### Dimension result 最小 contract
一个 dimension result 至少必须携带：
- `dimension`
- `status`
- `output_artifact`
- `output_schema_version`
- 当结果为 `stub`、`not_applicable`、empty、unsupported 或受控失败时，对应的 `reason_code` 与/或 `reason_details`
- `provider_trace`，或当其不相关时显式声明 absence

具体 object/schema 可以不同，但 downstream delivery 必须能消费它，而不需要从 hidden payload 重新推导业务真相。

下游消费者所需的全部 delivery-visible business semantics，都必须体现在 `output_artifact`（或其声明 schema）中，不得藏在 debug/support/raw-reference fields 中。
Support/debug fields 按规则一律 non-authoritative，不得成为 downstream 语义解释所必需的来源。

同一层级的 top-level envelope，必须同时适用于 live、`stub` 与 `not_applicable` 结果。

### Error / empty / unsupported 最小语义
设计至少必须区分：
- valid live output
- valid but empty result
- stub result
- not-applicable result
- unsupported/unavailable/failed path（如相关）

具体表示方式可不同，但这些语义不能继续隐含不明。

## 5.6 模块级 scope boundary
重构后的设计必须保留以下 boundary intent：

| 区域 | 可以拥有 | 本轮不得拥有 |
|---|---|---|
| `dimensions/` | dimension acquisition、dimension truth assembly、dimension output/schema ownership | unrelated dimensions 的 central orchestration |
| `runtime/` | lifecycle、routing、registry wiring、delivery coordination、thin runtime helpers | dimension-specific truth assembly、provider-route truth、hidden business completion glue、在 packet/snapshot/index assembly 期间解释维度语义或补 business fields |
| `providers/` | thin provider helpers、metadata、narrow reusable source helpers | canonical dimension truth ownership、heavy provider unification framework |
| `models/` | shared structure/type definitions | runtime execution ownership |
| `resolve/` | target normalization 与 identity resolution | dimension acquisition/business semantics |
| CLI/entry layer | invocation 与 user-facing entry behavior | dimension truth ownership 或 provider-route business logic |

这些边界在“意图层”上具有权威性，同时保留合理实现变化空间。

## 6. 执行流权威定义

授权执行流如下：
1. CLI/external entry 接收请求
2. `resolve/` 建立 normalized target + canonical identity context
3. orchestrator 读取 registry 并选择合适的 dimension owner path
4. dimension owner 执行 acquisition + truth assembly + output shaping
5. dimension owner 返回正式的 dimension output artifact(s)
6. orchestrator 仅基于维度产物协调 persist 与 shared delivery objects

未经授权的执行流模式包括：
- central monolith 在维度 fetch 之后再组装 dimension truth
- shared snapshot/packet/index 直接消费 hidden central intermediate payloads 作为 truth
- orchestrator 偷偷补齐或修正维度语义

## 7. 迁移与兼容权威

### 7.1 迁移阶段（权威顺序）
1. 建立 repo-wide ownership map
2. 为全部 17 维建立正式 ownership slots
3. 将 7 个 live 维度迁移到新 substrate
4. 将 delivery-layer 消费切换到新的 dimension-owned outputs
5. 删除/退役旧的 central runtime truth paths

### 7.2 兼容规则
临时 dual-path operation 只允许作为迁移状态存在，不允许成为最终架构。
任何临时桥接必须声明：
- purpose
- creation reason
- owner
- deletion condition
- latest deletion phase
- review deadline 或 target milestone

### 7.3 迁移 cutover 规则
迁移设计必须同时定义 per-dimension cutover 与 repo-level final cutover。

#### Per-dimension cutover gate
某个已迁移 live 维度只有在以下条件满足后，才可被视为新路径 canonical：
- 其新 owner path 已能通过批准的 runtime flow 被调用
- 所需行为对比证据已存在
- 该维度的 downstream delivery 已消费新的 dimension-owned output
- 该维度旧 truth path 已进入 bounded retirement/bridge status
- 已存在 explicit per-dimension signoff record

某个 live 维度的最小 cutover proof 至少包括：
- artifact schema parity
- required business-field parity
- empty/missing/uncertainty semantics parity
- externally surfaced provider-governance visibility parity
- downstream packet/snapshot/index consumption proof

#### Repo-level final cutover gate
只有在以下条件满足后，才允许仓库级 final cutover：
- 全部 live-wave 维度都已通过 per-dimension cutover
- shared delivery objects 已消费新的 dimension-owned outputs
- 剩余 old central truth paths 已被删除，或被显式标记为短期桥接并附 deletion triggers

#### Rollback bound
Rollback 只允许作为 migration-phase 的有界安全动作存在，不得演化成长期开着的 dual-truth operating mode。

#### Bridge traceability rule
每个临时 bridge 都必须标识：
- old truth source
- new owner destination
- deletion trigger/phase

到 repo-level final cutover 时，任何 retained temporary runtime test monolith 都不得继续承载新加入的 cross-dimension semantic assertions。
任何临时保留的 legacy runtime test file，都必须是只读的（仅允许 deletion-oriented edits、explicit bridge coverage 或 migration-safety assertions），并声明 owner、deletion trigger 与 target removal milestone。

### 7.4 非 live 兼容规则
非 live 维度也必须通过正式的 stub / not-applicable path 参与 ownership map 与 registry。
这些 path 必须保持 callable 且语义明确，而不是只做空洞占位。

## 8. 验收标准 ID

- AC-001: 完整 17 维 runtime ownership map 已存在且无歧义。
- AC-002: 非 live 维度拥有显式 ownership/registration/execution slots，且不再依赖 hidden monolith。
- AC-003: Live 波次维度（`D1/D2/D7/D10/D12/D16/D17`）已迁移到新 substrate。
- AC-004: 每个 live 维度都有无歧义的 execution entrypoint 与 responsibility owner。
- AC-005: 不再存在某个单一 runtime ownership file 继续充当多个无关职责的隐式 truth holder。
- AC-006: Shared delivery objects 消费维度产物，而不是 hidden central runtime truth payloads。
- AC-007: 最终 live runtime truth 只有一个 canonical ownership path，且不存在无界 duplicate truth paths。
- AC-008: 临时 migration bridges 要么被删除，要么带有明确删除条件。
- AC-009: 文件体积、职责划分、central-file 防复发治理规则已建立。
- AC-010: 最小接口权威足够明确，能防止 hidden orchestrator/runtime glue truth。
- AC-011: 迁移 cutover 与 bridge-deletion authority 足够明确，能防止 indefinite dual-truth drift。
- AC-012: Canonical downstream truth boundary 已明确，能防止 intermediate payload 复活成 hidden second truth source。
- AC-013: Test topology 已把 runtime/control-plane 验证与 dimension semantic 验证清晰分离。
- AC-014: 不再存在 giant runtime test file 继续充当 cross-dimension business truth 的 central-monolith 代理。

### AC 证据矩阵

| AC | 最低证明物 |
|---|---|
| AC-001 | repo/dimension ownership map 记录 + registry coverage matrix + reviewer 能追到 17 个维度各自 owner path + single auditable authority surface reference/path |
| AC-002 | non-live dimension registry entries + callable owner-path evidence + explicit status/output placeholder contract + single auditable authority surface reference/path |
| AC-003 | migrated live-wave dimension inventory + before/after comparison records |
| AC-004 | dimension owner entrypoint evidence + runtime flow trace，证明 orchestrator 路由到了该 owner |
| AC-005 | central-runtime cleanup audit + old-central-path deletion inventory，证明不存在残余 multi-concern truth holder |
| AC-006 | delivery-layer dependency/consumption audit，证明 packet/snapshot/index 只消费正式 dimension outputs |
| AC-007 | final ownership-path audit，证明 live runtime truth 只有一条 canonical path，且无无界 duplicate truth paths |
| AC-008 | bridge inventory，且每条 bridge 都附 deletion condition/phase/trigger |
| AC-009 | approved docs 中显式 governance rule 的落点 + rebuilt structure 对这些规则的符合性证据 |
| AC-010 | minimum interface contract 定义 + evidence，证明 delivery/orchestration 不需要 hidden glue truth 就能消费 owner results + single auditable authority surface reference/path |
| AC-011 | per-dimension cutover status + repo-level final cutover evidence + bridge deletion/retirement evidence |
| AC-012 | downstream truth-boundary evidence，证明 intermediate payloads 未被消费为 authoritative truth |
| AC-013 | test ownership map，明确哪些断言归 `tests/runtime`、哪些归 `tests/dimensions`，并附代表性迁移示例 |
| AC-014 | runtime test suite inventory，证明 large mixed-scope legacy files 已被拆分、缩减或退役，不再有文件充当 cross-dimension truth proxy |

## 9. 验证策略

### 9.1 Live 波次迁移验证
对每个已迁移 live 维度，签收要求必须包含 documented before/after comparison，至少覆盖：
- artifact semantics
- route semantics
- provider-attempt semantics
- packet/snapshot/index handoff semantics
- 若存在 intentional diff，则必须显式列出

#### 行为保真与 intentional deviation 语义
本轮重构中的 behavior parity，主要以以下层面判断：
- dimension output artifact semantics
- downstream layers 消费到的 delivery-visible semantics

它**不是**指所有 internal payload 或 intermediate representation 必须逐字节完全一致。

Provider-attempt ordering、metadata 等 runtime 细节，只有在它们对外显式暴露或被 downstream 依赖时，才属于 parity-relevant。

Per-dimension cutover proof 还必须显式覆盖：
- artifact schema parity
- required business-field parity
- empty/missing/uncertainty semantics parity
- externally surfaced provider-governance visibility parity
- downstream packet/snapshot/index consumption proof

任何 intentional deviation，都必须在 before/after comparison artifact 中记录：
- rationale
- impacted semantics
- approval reference

即便是 bug fix，只要它改变了 delivery-visible semantics，也仍然视作 intentional deviation，必须被记录。

### 9.2 完整 17 维 substrate 支持验证
验证必须证明 17 个维度都已拥有：
- registry/ownership presence
- execution-path classification
- output ownership
- 后续扩展时不需要重新把 truth 塞回 hidden monolith

### 9.3 Central-truth elimination 验证
验证必须证明：
- 已迁移维度不再依赖 central monolith truth
- orchestrator 不再组装维度 truth
- shared delivery objects 不再消费 hidden central intermediate payloads 作为 truth
- 旧逻辑要么已删除，要么被显式标注为短期桥接并附删除 gate

### 9.4 治理验证
验证还必须检查：
- central runtime file 没有重新吸收多类真相职责
- 常规 dimension/provider 改动是否能局部化到 bounded modules
- shared abstractions 没有突破 thin-utility scope

### 9.5 Test-topology 验证
验证还必须检查：
- dimension semantic assertions 默认落在 `tests/dimensions`，而不是 giant runtime integration suites
- `tests/runtime` 主要覆盖 orchestration/control-plane/shared-governance concerns，而不是继续充当 dimension business truth 的默认归宿
- large mixed-scope legacy test files 已被拆分、缩减或退役
- 文件命名能真实反映实际 dimension/concern scope

## 10. 必需验证产物

实现必须能够产出至少以下验证物：

1. live 维度迁移 before/after 对比记录
2. 全 17 维 ownership coverage 记录
3. central-runtime cleanup audit / bridge-deletion 记录
4. dimension registry coverage matrix
5. dimension ownership map / repo ownership map 记录
6. old-central-path deletion inventory
7. bridge inventory（附 expiry/deletion trigger）
8. test ownership map（`tests/runtime` vs `tests/dimensions`）
9. runtime test suite split/reduction inventory（针对 legacy monolith files）
10. live migration wave 的 per-dimension cutover signoff records（至少包含：dimension、old/new path reference、parity evidence refs、intentional deviation refs（如有）、signoff owner/status）
11. legacy runtime test monolith disposition inventory（`retained temporarily` / `split` / `retired`），以及 temporary case 的 reason 与 deletion trigger

这些产物的目标，是证明 architecture authority 与 migration closure，而不是把实现风格过度写死。

## 11. 防复发治理规则

### G-AR-001 —— Central runtime files 不得重新吸收维度真相
新增维度 truth 逻辑默认必须落到维度 owner 模块，而不是 central files。

### G-AR-002 —— 必须存在文件体积治理
建议 runtime ownership 文件治理门槛：
- 0–400 行：正常
- 400–800 行：警惕
- 800–1200 行：必须在 review 中解释
- >1200 行：默认异常，除非专项审查通过
- 3000+ 行：视为治理失败信号

这些门槛是治理触发器，不是形式主义。

### G-AR-003 —— 必须存在职责数治理
单文件不得长期同时拥有多类无关职责，例如：
- provider acquisition
- fallback/governance truth
- dimension truth assembly
- orchestration
- persistence/index wiring

### G-AR-004 —— 共享抽象准入必须从严
任何新增共享抽象都必须证明：
- 存在真实的多维复用
- 语义差异足够低
- 维护成本确实低于维度本地 ownership

### G-AR-005 —— Review 必须包含反复发检查
未来 review gate 必须检查：
- central-file regrowth
- unnecessary shared abstraction
- false provider unification
- cross-layer leakage
- undeleted temporary bridges
- 已超过 declared review deadline 或 target milestone 的 stale temporary bridges

### G-AR-006 —— Runtime tests 不得重新把维度真相中央化
`run_collection`-level 与 orchestrator-level tests 属于 integration/control-plane tests，不得继续充当 dimension semantic regressions 的默认归宿。

Dimension payload truth、coverage semantics、missing reasons、uncertainty flags、dimension-local fallback semantics，以及 provider-governance visibility，默认都必须进入 `tests/dimensions` 的 per-dimension suites，除非断言目标本身就是 orchestration 或 cross-artifact handoff。

对已迁移维度，任何新加 semantic regression test 默认都必须落到 `tests/dimensions/<dimension>/...`；只有当断言目标本身是 orchestration/integration behavior 时，才允许在 runtime-level tests 镜像该路径。

### G-AR-007 —— Runtime test files 必须保持 bounded concern scope
任何单个 runtime test file，都不得长期混装多个无关 concern class，例如：
- orchestration flow
- artifact readers/control-plane
- shared registry persistence
- runtime profile/budgeting
- route-governance mechanics
- cross-dimension business-truth semantics

Large mixed-scope legacy files 必须在迁移过程中被拆分、缩减或退役。

### G-AR-008 —— Test file naming 必须真实反映 scope
Test filename 必须匹配其真实的 dimension/concern scope。
误导性的 legacy filename 是治理失败信号，因为它会隐藏真实 ownership，并鼓励后续 scope creep。

## 12. Coverage gaps / deferred items

本阶段有意延后的内容：
- 非 live 维度的新 live acquisition
- broad provider-platform redesign
- broad persistence redesign
- broad test-platform rewrite

这些 defer 不会降低本阶段对“完整 17 维 substrate ownership map 必须建立”的要求。

## 13. 最终实现权威总结

只有当本轮重构产出一个仓库级 runtime substrate：维度 truth 正式归维度所有、orchestration 变瘦、shared runtime support 保持很薄、7 个当前 live 维度完成迁移并有行为保真证据、17 个维度全部拥有正式 ownership slot、旧的 central monolithic runtime truth path 被真正退役而不是被 cosmetically wrapped，本 SPEC 才算满足。