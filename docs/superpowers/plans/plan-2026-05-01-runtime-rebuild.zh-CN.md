# PLAN —— finance-data-collector runtime 重构

- 日期：2026-05-01
- 项目根路径：`/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Canonical PRD：`docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
- Canonical SPEC：`docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
- 状态：Draft for approval

## 1. 执行意图

本 PLAN 把已批准的 PRD 与 SPEC 翻译成 runtime substrate 重构的执行顺序。

目标不是顺手“清理一下文件”，而是：
- 按维度所有重建 runtime ownership
- 保住当前 live 波次的外部行为
- 建立完整 17 维 substrate authority
- 消除 central runtime truth ownership
- 同时消除会把 runtime 拖回 monolith 的 test-topology 漂移

## 2. 执行纪律

1. **英文文档才是权威**
   - 实现、review、audit 全部以英文 PRD / SPEC / PLAN 为准。
   - 中文镜像只供阅读。

2. **TDD-first**
   - 每个 task 先定义或迁移验证面，再做大规模实现移动。
   - 没有通过该 task 的验证，就不算完成。

3. **禁止隐藏 dual-truth 扩散**
   - 临时 bridge 只允许在 SPEC 明确授权的位置存在。
   - 任何 task 都不得引入一个未追踪的第二真相路径。

4. **禁止 speculative frameworking**
   - 不得构建超出 SPEC 允许范围的通用 provider 平台、DSL 或重型抽象系统。

5. **新测试必须立刻遵守目标 topology**
   - 对已迁移维度，任何新加 semantic regression 默认必须进入 `tests/dimensions/...`
   - runtime-level 新增只保留给 orchestration / control-plane / integration 断言。

## 3. 必需执行产物

在最终 closure 前，整个实现序列必须能产出以下产物：
- registry authority surface reference/path
- dimension-result contract authority surface reference/path
- 17 维 registry coverage matrix
- live-wave per-dimension cutover signoff records
- migrated live 维度的 before/after parity evidence
- old-central-path deletion inventory
- 带 owner + deletion trigger + target milestone 的 bridge inventory
- test ownership map（`tests/runtime` vs `tests/dimensions`）
- legacy runtime test monolith disposition inventory
- 对照 PRD + SPEC 的最终 audit 报告

### Execution artifact format requirements
本 PLAN 中要求的每个 artifact，都必须：
- 写入 implementation 定义的单一 canonical execution-artifact storage root
- 使用一套 canonical schema/template family，覆盖 inventories、matrices、parity reports、signoffs、bridge records 与 audit outputs
- 遵守 reviewer-discoverable 且 machine-auditable 的稳定 filename convention
- 真正落盘，而不是只存在于 chat 或 scratch
- 在适用时同时满足 reviewer-auditable 与 machine-auditable
- 结构足够一致，使后续 task 与 final audit 不需要重新解释

每个 required artifact 至少必须包含：
- artifact name
- originating task number
- date
- owner
- scope
- source inputs / compared inputs（如适用）
- completion status
- explicit pass/fail findings（如适用）

Implementation 必须提供 checked-in artifact schema/template specification，以及配套的 command-backed validation target。
Final audit 必须执行该 validation target，并记录所使用的确切 command/script target。

如果某个 task 的 required artifact 只存在于 narrative notes、chat output 或 non-canonical scratch files，则该 task 不算完成。

## 4. Task 顺序

## Task 1 —— 建立执行基线与 inventory

### 目标
建立控制本轮重构所需的 baseline inventory，避免隐藏 drift。

### 必需输出
- runtime ownership inventory
- 当前 live-wave entrypoint inventory
- legacy truth-path inventory
- test monolith inventory
- candidate registry authority surface location proposal
- repo-wide ownership map draft
- initial bridge inventory seed
- initial 17-dimension owner-slot baseline matrix

### 必需工作
- 盘点当前 runtime entrypoints 与实际 ownership paths
- 枚举当前 live-wave 维度及其 active runtime truth paths
- 明确 central truth 还躺在哪里，包括但不限于：
  - `runtime/live_fetch.py`
  - `runtime/orchestrator.py`
  - 以及其他仍在充当 hidden truth carrier 的 helper 路径
- 识别 legacy runtime test monolith，并给出 disposition candidate：
  - split
  - retain temporarily
  - retire

### 验证
- 在项目 docs/work artifacts 下产出书面 inventory，作为实现证据
- 验证 inventory 覆盖全部 17 个维度和完整 current live wave
- 确保 inventory artifacts 遵守 section 3 的 execution artifact format requirements

### 完成门槛
只有当后续 tasks 与 reviews 都能引用一个 concrete inventory baseline 时，Task 1 才算完成。
Task 1 的 artifact set 必须记录：用于生成或验证 inventories 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 2 —— 建立单一可审计 authority surfaces

### 目标
建立 SPEC 要求的可审计 authority surfaces，用于：
- registry semantics
- dimension-result minimum contract

### 必需输出
- registry authority surface
- dimension-result contract authority surface
- 若使用 equivalent naming，则提供 explicit mapping
- module ownership / boundary record
- checked-in canonical execution-artifact schema/template spec，且路径稳定
- 在后续 task artifacts 产生前就已建立 artifact validation command/script target

### 必需工作
- 为完整 17 维建立单一、可枚举审计的 registry authority surface
- 为 dimension-result minimum contract 建立可审计 authority surface
- registry authority surface 至少要表达：
  - dimension id
  - owner binding
  - execution classification
  - canonical output kind
  - cutover state
  - migration-wave applicability
- dimension-result contract 至少要表达：
  - `dimension`
  - `status`
  - `output_artifact`
  - `output_schema_version`
  - `reason_code` / `reason_details`
  - `provider_trace` 或 declared absence

### TDD 期望
- 新增或迁移测试/检查，使 authority surfaces 的 discoverability 和 structural inspectability 可验证
- 在 authority surfaces 真正落地前，不得进入 broad migration

### 验证
- authority surfaces 具有稳定 file path / module path reference
- 通过测试或检查证明：这些语义不是 reviewer 靠 scattered conventions 自己拼出来的
- module ownership / boundary record 明确映射 `dimensions/`、`runtime/`、`providers/`、`models/`、`resolve/` 与 CLI 的 allowed vs forbidden responsibilities
- 全部 17 个 dimension identifiers 的 canonical list 必须直接从 registry authority surface 中枚举，不得另有隐式 governing list

### 完成门槛
只有当项目真的拥有 auditable authority surfaces，而不是只有叙述式架构宣称时，Task 2 才算完成。
在 module ownership / boundary record 形成并可 review 前，不得展开 migration。
Task 2 的 artifact set 必须记录：用于验证 authority surfaces 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 3 —— 为完整 17 维建立 owner slots，但不扩 live 范围

### 目标
在大规模 live-wave migration 之前，先确保全部 17 维都有 explicit runtime ownership slots。

### 必需输出
- 完整 17 维 registry coverage
- 显式 `live` / `stub` / `not_applicable` paths
- 对全部维度统一的 top-level result envelope

### 必需工作
- 在 auditable registry surface 中注册全部 17 个维度
- 确保 non-live 维度返回与 live 维度同一层级的 result envelope
- 确保 stub/not-applicable path 是 callable 且 explicit 的
- **不得** 在本 task 中顺手扩展 non-live 维度的 live acquisition

### 验证
- registry coverage matrix 证明 17 维全部已存在
- 测试或结构检查证明 non-live owners 不需要 orchestrator special casing
- 测试或结构检查证明每个 registered owner path（`live`、`stub`、`not_applicable`）都从 owner path 自身或 contract-authorized shared constructor 发出由 Task 2 authority surface 定义的 canonical dimension-result envelope，且不存在超出该 authority surface 的 runtime/orchestrator/shared-helper envelope reconstruction

### 完成门槛
只有当 full-17 substrate presence 建立完成，且不是假 placeholder / hidden central fallback 时，Task 3 才算完成。
Task 3 若未成功执行 registry coverage、non-live owner special-casing validation，以及 canonical dimension-result envelope validation commands/checks，并把结果记录进 artifact set，则不得收口。
Task 3 的 artifact set 必须记录：用于 owner-slot validation 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 4 —— 迁移 D1 到 dimension-owned runtime

### 目标
把 D1 runtime truth 从 central monolith path 迁出，放入 dimension-owned execution path。

### 必需工作
- 将 D1 acquisition / truth assembly / output ownership 迁到 dimension-owned runtime structure
- 保住 downstream-visible semantics
- 切换 D1 的 downstream delivery，使其消费新的 dimension-owned output
- 如确有必要，旧 central path 只能以 tracked migration bridge 形式短期保留
- 将 D1 semantic regression coverage 迁入或新增到 `tests/dimensions`

### 必需 parity proof
- artifact schema parity
- required business-field parity
- empty/missing/uncertainty semantics parity
- externally surfaced provider-governance visibility parity
- packet/snapshot/index consumption proof

Parity proof 必须基于同一 fixture/input set 对 old-path 与 new-path 结果做比较，并对每个 required category 明确记录：
- identical
- intentionally different
- not applicable

任何 non-identical case 都必须附 explanation。
如果 required business fields 或 externally visible semantics 存在 unresolved unexplained differences，则该维度不得 signoff cutover。
在条件允许时，parity coverage 必须包含 representative success / empty / missing / error / uncertainty fixtures，而不是只抽 happy path。

### 验证
- 相关 tests 通过
- D1 cutover signoff record 生成完成
- parity evidence 遵守 section 3 的 execution artifact format requirements

### 完成门槛
只有当 D1 已满足 SPEC cutover 规则、且 downstream delivery 已切到新路径时，Task 4 才算完成。
Task 4 的 artifact set 必须记录：用于 parity proof 与 cutover validation 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 5 —— 迁移 D2 到 dimension-owned runtime

沿用 Task 4 的执行模式与门槛，作用于 D2，并要求在 D2 被视为 canonical 前完成 downstream delivery cutover。
Task 5 的 artifact set 必须记录：用于 parity proof 与 cutover validation 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 6 —— 迁移 D7 到 dimension-owned runtime

沿用 Task 4 的执行模式与门槛，作用于 D7，并要求在 D7 被视为 canonical 前完成 downstream delivery cutover。
Task 6 的 artifact set 必须记录：用于 parity proof 与 cutover validation 的 exact command/script targets、invocation date、exit status 与 output path。

### 特别注意
- 不得把 D7-specific source/fallback semantics 再藏进 shared helpers
- 迁移后的测试必须优先落入 dimension-scoped suites，而不是 runtime monolith suites

---

## Task 7 —— 迁移 D10 到 dimension-owned runtime

沿用 Task 4 的执行模式与门槛，作用于 D10，并要求在 D10 被视为 canonical 前完成 downstream delivery cutover。
Task 7 的 artifact set 必须记录：用于 parity proof 与 cutover validation 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 8 —— 迁移 D12 到 dimension-owned runtime

沿用 Task 4 的执行模式与门槛，作用于 D12，并要求在 D12 被视为 canonical 前完成 downstream delivery cutover。
Task 8 的 artifact set 必须记录：用于 parity proof 与 cutover validation 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 9 —— 迁移 D16 到 dimension-owned runtime

沿用 Task 4 的执行模式与门槛，作用于 D16，并要求在 D16 被视为 canonical 前完成 downstream delivery cutover。
Task 9 的 artifact set 必须记录：用于 parity proof 与 cutover validation 的 exact command/script targets、invocation date、exit status 与 output path。

### 特别注意
- 保住 externally surfaced provider-governance / trace semantics（如适用）
- 保住 downstream digest / packet / snapshot compatibility under new ownership

---

## Task 10 —— 迁移 D17 到 dimension-owned runtime

沿用 Task 4 的执行模式与门槛，作用于 D17，并要求在 D17 被视为 canonical 前完成 downstream delivery cutover。
Task 10 的 artifact set 必须记录：用于 parity proof 与 cutover validation 的 exact command/script targets、invocation date、exit status 与 output path。

### 特别注意
- 保住 staged / deferred semantics 中对下游可见的部分
- 不得把 D17 逻辑重新藏回 orchestrator 或 packet assembly glue

---

## Task 11 —— Repo-wide delivery cleanup 与 orchestrator simplification

### 目标
在各维度 cutover 完成后，统一清理 orchestrator 与 delivery layers，确保仓库级运行路径只消费 declared dimension results，不残留 central glue。

### 必需工作
- 删除对 owner-internal state 与 hidden intermediate payload structures 的依赖
- 确保 packet/snapshot/index assembly 不再解释 dimension business semantics，也不再补 business fields
- 确保 orchestrator 只保留 routing / lifecycle / delivery coordination

### 验证
- downstream truth-boundary checks 通过
- orchestrator integration tests 能通过，且不依赖 hidden central truth reconstruction
- 不允许 runtime/orchestrator/delivery module 为 dimension-owned outputs 中不存在的 business fields 做补写
- 不允许 runtime/orchestrator/delivery module 脱离 authority surfaces 的 declared routing metadata，直接基于 dimension-specific business meaning 分支
- 不允许 dimension owners 之外的 shared helper 或 runtime-adjacent support module 解释 dimension-specific business semantics、推导 missing business fields，或代表 downstream assembly 重构 canonical dimension truth
- truth-boundary checks 必须覆盖 indirect helper paths，而不只是名义上叫 `runtime/orchestrator/delivery` 的模块
- 以上约束必须由 explicit negative tests 与/或 static audit checks 覆盖

### 完成门槛
只有当 delivery layers 不再充当第二真相组装器时，Task 11 才算完成。
Task 11 若未成功执行 truth-boundary validation commands/checks 与 orchestrator integration checks，并把结果记录进 artifact set，则不得收口。
Task 11 的 artifact set 必须记录：用于 truth-boundary validation 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 12 —— 退役 central runtime truth paths

### 目标
删除或硬性收缩旧的 central monolith truth paths。

### 必需工作
- 能删的旧逻辑直接删
- 确需保留的 temporary bridges，必须全部带上：
  - owner
  - creation reason
  - deletion trigger
  - target milestone
- 产出 old-central-path deletion inventory

### 验证
- 任一已迁移 live 维度都不再依赖 old central path 作为 authoritative truth
- bridge inventory 完整且可 review
- bridge inventory 为每个 bridge 记录 current state（`open`、`triggered`、`expired`、`removed`）以及 last-reviewed date

### 完成门槛
只有当 central runtime truth 不再以无界 operating mode 存在时，Task 12 才算完成。
任何处于 `triggered` 或 `expired` 状态的 bridge，若未被删除或未附书面例外，都会阻塞下一 task。
Task 12 的 artifact set 必须记录：用于 bridge review 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 13 —— 重塑 tests，使其符合目标 topology

### 目标
让 test topology 与重构后的 runtime topology 对齐。

### 必需工作
- 将 migrated dimensions 的 semantic assertions 迁入 `tests/dimensions`
- 拆分或缩减 legacy runtime monolith suites
- 确保 retained temporary runtime test monolith files 处于只读状态，仅允许授权的 migration-safety 变更
- 更新 test ownership map
- 更新 legacy runtime test monolith disposition inventory

### 本 task 的结果顺序
1. 把已迁移维度的 semantic assertions 从 legacy mixed runtime suites 迁出去
2. 按 concern class 拆 orchestration/runtime integration tests
3. 把 remediation suites 收缩到 remediation / migration scope
4. 对任何实际 scope 被隐藏的 legacy runtime test file，执行 rename 或 retire

任何临时保留的 legacy runtime test file，都必须声明 owner、deletion trigger 与 target removal milestone。

### 验证
- 不再有新的 migrated-dimension semantic regression 默认落在 runtime monolith suites
- retained temporary legacy runtime test files 中，不存在 migration start 之后新增的 cross-dimension semantic assertions
- test ownership map 与 disposition inventory 为最新状态
- 必须存在 command/static audit check，用于枚举 retained frozen legacy runtime test files，并在新增 test cases/assertions 超出允许 migration-safety patterns 时直接失败
- 该 audit check 必须消费一个 checked-in rule source，用来定义 allowed file set 与 allowed migration-safety change classes

任何 retained temporary legacy runtime test file，都冻结为不得新增 semantic coverage；仅允许 remove、relocate 或 narrow preserve pre-existing migration-safety assertions。
任何这类变更，都必须在同一变更中把 owner、reason、deletion trigger 与 target removal milestone 写入 disposition inventory。
禁止向 retained legacy runtime test files 新增 cross-dimension semantic assertions。

### 完成门槛
只有当 test topology 不再结构性鼓励 runtime re-centralization 时，Task 13 才算完成。
Task 13 的 artifact set 必须记录：用于 freeze enforcement 与 topology validation 的 exact command/script targets、invocation date、exit status 与 output path。

---

## Task 14 —— Final cutover closure 与 full audit

### 目标
对照 canonical PRD 与 SPEC，完成最终闭环验证。

### 必需工作
- 验证所有 live-wave dimensions 都拥有 per-dimension cutover signoff
- 验证 repo-level final cutover 条件已满足
- 验证每一个 remaining bridge 都要么已删除，要么附带 current reviewed status 的 current written exception，且不存在仍处于 closure-blocking state 的 bridge
- 验证每个 written exception 都记录在 execution-artifact root 下 canonical checked-in exception inventory/schema 中，而不是散落在 ad hoc documents 里
- 验证每个 written exception 都包含 owner、approver/reviewer、date、reason 与 next review date，并且在 final closure 时仍然是 current 的
- 验证 retained temporary runtime test monolith 没有违反 final-cutover freeze rule
- 将最终 audit report 写盘

### Final audit 必须显式检查
- PRD scope compliance
- SPEC authority surface compliance
- 17-dimension registry coverage
- dimension-result envelope compliance
- downstream truth-boundary compliance
- central runtime truth retirement
- bridge inventory completeness 与 staleness status
- test topology compliance
- legacy runtime test monolith disposition compliance
- central-file regrowth / multi-concern ownership check
- shared abstraction thinness check
- runtime file-size governance exception inventory
- 对任何 deletion trigger 已满足、owner 缺失、或 target milestone 缺失/过期且无书面例外的 bridge，必须直接判定为 failure
- 对任何在 final closure 时仍处于 `triggered` 或 `expired` 状态、且未删除也无书面例外的 bridge，必须直接判定为 failure
- 若任何被依赖的 written exception 不在 canonical execution-artifact exception record set 中，也必须直接判定为 failure

### Rework 规则
如果 final audit 对 canonical PRD 或 SPEC 发现任何 critical/high violation：
- implementation 不算完成
- 必须先完成所需 rework
- 然后重新执行 final audit

### 完成门槛
只有当本轮重构通过了对 canonical PRD + SPEC 的 full-audit closure、repo-level final cutover 已满足，且不存在 closure-blocking state 的 bridge（`triggered`、`expired`、satisfied deletion trigger、missing owner、missing/past-due milestone），除非附有 current written exception，且其中记录了 owner、approver/reviewer、review date、reason 与 next review date 时，Task 14 才算完成。
Task 14 的 artifact set 必须记录：用于 final audit validation 的 exact command/script targets、invocation date、exit status 与 output path。

## 5. 建议的验证命令 / 检查面

每个 required validation surface 都必须落到一个命名清楚、可重复执行的 command 或 script target；若为生成式命令，也必须显式文档化到可供 reviewer 复用的程度。
Final audit 必须引用每个 required validation surface 所使用的确切 command 或 script target。
Manual reviewer judgment 可以补充，但不能替代本 PLAN 要求的 command-backed validation。

本 PLAN 默认要求以下 command-backed validation surfaces：
- migrated dimensions 的 targeted pytest runs
- runtime/control-plane pytest runs
- registry coverage checks
- artifact parity checks
- cutover signoff evidence generation
- final audit generation

如果某个验证命令当前还不存在，那么补出这个验证面本身就是对应 task 的一部分，不是 optional follow-up。

## 6. Review 与执行纪律

- 每个 task 完成后，必须按 canonical SPEC 过 review，之后才能进入下一 task。
- 窄范围 reviewer findings 应尽量现场修复，不要不必要地在角色间来回反弹。
- 不得仅凭“代码已经移动了”就宣称 task 完成，必须附上该 task 要求的 evidence artifacts。
- 当前 task 没过 completion gate 前，下一个 task 不得启动。

## 7. Handoff 意图

本 PLAN 在批准后，将作为 downstream execution 的顺序权威：
- task 有边界
- 验证有落点
- 最终有 full-audit closure loop

它不是实现本身，而是实现顺序与收口方式的权威。