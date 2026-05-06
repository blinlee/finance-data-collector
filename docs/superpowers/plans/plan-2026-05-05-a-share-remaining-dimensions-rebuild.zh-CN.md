# PLAN — finance-data-collector A 股剩余维度重建

> 英文 canonical 文件：`docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.md`
> 中文镜像：`docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.zh-CN.md`
> 状态：草稿
> 本文件是执行交接层（execution handoff layer）。

## 目标

执行已批准的 A 股剩余维度重建，并确保：
- 在冻结版 V3 contract 下重建 `D3/D4/D5/D6/D8/D9/D14/D15`
- 保持维度自有的 runtime truth
- 默认将实现工作限制在 `src/finance_data_collector/dimensions/`
- 禁止把维度逻辑静默重新集中到 `runtime/`、`runtime/support/`、`providers/` 或 `orchestrator`
- 禁止在 `src/finance_data_collector/dimensions/` 下再造新的跨维度 truth center
- 产出 reviewer 可直接发现的 evidence bundles，证据强度足以支撑按 schema 级别、对照冻结版 V3 的最终验收

## 实施真相层级（Implementation Truth Hierarchy）
1. PRD
2. TEST-SPEC
3. PLAN
4. 当前 code / tests / docs

## Canonical / Mirror 规则
- 本工作流中，`docs/superpowers/` 下的文件是唯一 canonical authored artifacts。
- 任何 `.omx/plans/*` 文件都只是镜像式 handoff bridge，不得覆盖 canonical 的 PRD / TEST-SPEC / PLAN 组合。

## 绑定文档与产物
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- PLAN: `docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/optimization-audit-v3.md`
  - `docs/trading-calendar-module-design.md`

## 已陈旧 / 被替代的 Artifacts
- `docs/superpowers/plans/plan-2026-05-01-runtime-rebuild.md`
- `docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
- 任何绑定到 `.worktrees/fdc-v3-rebuild-20260426` 的旧执行笔记

## 全局执行规则（Global Execution Rules）
1. **维度 owner 默认优先**
   - 本轮默认只允许修改 `src/finance_data_collector/dimensions/`。
   - 任何非 `dimensions/` 改动都属于 exception-class change，必须产出 `non-dimensions-exception.json`。
2. **不得建立跨维度 truth center**
   - 任何 task 都不得在 `src/finance_data_collector/dimensions/` 下新增共享语义 / truth hub。
   - 每个 task 只能修改当前维度 owner 文件，以及明确声明的薄层、中立 helper。
3. **每个 task 都必须遵守固定执行关卡顺序**
   - 每个 implementation task 必须按如下顺序执行：
     1. 读取冻结输入
     2. 新增 / 更新 TDD
     3. 实现代码
     4. 运行 verification commands
     5. spec review
     6. code review
     7. 写 evidence bundle + 更新 manifest
     8. 只有 completion gate 全部满足后才能收口
4. **不允许用“默认继承”方式省略执行契约**
   - 禁止使用 “same as T03” / “same regime as T05” / “as applicable” 之类的简写替代明确约束。
5. **manifest 可发现性必须在每个 task 内完成，而不是留到最后**
   - 每个维度 task 在收口时，都必须更新 `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`。
6. **最终审计是真任务，不是结尾叙述**
   - 任何 C/H 级发现都会强制返工，返工后必须重新跑完整 final audit。

## 任务清单

### Task T01: 为剩余 wave 建立执行基线与 touched-surface inventory

**目标：**
- 在任何重建工作开始前，为剩余 A 股维度建立执行基线。

**来源 / 任务存在原因：**
- PRD 与 TEST-SPEC 都要求在动手实现之前先完成边界纪律、冻结 route 可追责性、证据可发现性与 anti-drift 保护。

**依赖：**
- Approved PRD
- Approved TEST-SPEC

**涉及文件：**
- 新建：
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/inventory.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/in-scope-dimension-matrix.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json`
  - `tests/runtime/test_a_share_execution_baseline.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T01.json`
- 修改：
  - 默认不要求修改现有文件
- 测试：
  - `tests/runtime/test_a_share_execution_baseline.py`

**对应 Requirements：**
- RQ-001
- RQ-001A
- RQ-004
- RQ-015
- RQ-017

**对应 Acceptance Criteria：**
- AC-001
- AC-004
- AC-010
- AC-014

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `## 6A. Wave acceptance baseline`
  - `### RQ-001`, `### RQ-001A`, `### RQ-004`, `### RQ-015`, `### RQ-017`
  - `### AC-001`, `### AC-004`, `### AC-010`, `### AC-014`
  - `## 7. Components / modules`
  - `## 9. Data flow`
  - `## 13. Verification strategy`
- 先读现有代码：
  - `src/finance_data_collector/dimensions/`
  - `src/finance_data_collector/runtime/`
  - `src/finance_data_collector/providers/`
  - `src/finance_data_collector/runtime/orchestrator.py`
- 先读现有测试：
  - `tests/dimensions/`
  - `tests/runtime/`
- 冻结约束：
  - in-scope wave 仅包含 `D3/D4/D5/D6/D8/D9/D14/D15`
  - 默认实现面是 `src/finance_data_collector/dimensions/`
  - 非 `dimensions/` 改动都属于 exception-class changes，必须显式声明
  - baseline 必须可被机器审计，不能只停留在聊天说明里

**需新增 / 更新的 TDD 测试：**
- baseline inventory 是否存在的 artifact-schema validation
- manifest discoverability validation
- in-scope dimension registration shape validation

**实施顺序：**
1. 从 PRD + TEST-SPEC 中提取剩余 wave 的范围与边界 obligations。
2. 新增或更新 `tests/runtime/test_a_share_execution_baseline.py`，让 baseline inventory、root manifest、pre-wave file snapshot 与 git baseline 都能由一个固定 test surface 校验。
3. 生成 baseline inventory、touched-surface inventory、runtime-boundary baseline、pre-wave file snapshot 与 git baseline anchors。
4. 运行 task-local verification commands。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. 在 spec review 通过后执行 code review。
7. 将 baseline artifacts 写入磁盘，并写出 `final-audit/task-ledger/T01.json`，记录 T01 的精确 touched files 与任何 exception-proof refs。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/runtime/test_a_share_execution_baseline.py`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD，再进入评审。
- 若 spec review 失败：返回实现，重新跑 TDD，再重新做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重新做 code review。
- 若 artifact validation 失败：返回实现 / artifact generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- 必需 artifacts 已写入磁盘
- `final-audit/task-ledger/T01.json` 已写出，且包含 task 级 touched-file evidence
- bundle root 与 manifest 在 canonical 路径上可被稳定发现

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T02: 冻结共享 evidence schema 与 exception-path enforcement

**目标：**
- 实现整轮共用的 artifact / evidence contract，用于强制字段块级 proof、exception-class proof，以及 reviewer discoverability。

**来源 / 任务存在原因：**
- TEST-SPEC 已经把 evidence layout、field-block proof、非 `dimensions/` exception proof，以及 machine-auditable discoverability 从“可选”提升为“强制”。

**依赖：**
- T01

**涉及文件：**
- 新建：
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/schema/field-block-trace.schema.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/schema/non-dimensions-exception.schema.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/schema/acceptance-checklist.schema.json`
  - `scripts/plan_artifacts/build_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/validate_a_share_dimension_bundle.py`
  - `tests/runtime/test_a_share_dimension_bundle_validation.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T02.json`
- 修改：
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
- 测试：
  - 本 task 新建的 schema validation targets

**对应 Requirements：**
- RQ-001A
- RQ-007
- RQ-008
- RQ-011
- RQ-015

**对应 Acceptance Criteria：**
- AC-005B
- AC-006
- AC-007
- AC-010

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-007`, `### RQ-008`, `### RQ-011`, `### RQ-015`
  - `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-010`
  - `### 7.4 Reviewer evidence artifacts`
  - `### 8.2 Reviewer evidence bundle contract`
  - `### 8.3 Exception artifact minimum contract`
  - `### 8.4A Frozen-route and field-block proof unit contract`
- 先读现有代码 / 测试：
  - `tests/runtime/test_a_share_execution_baseline.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/inventory.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json`
  - `scripts/fdc`
  - `scripts/dev-python`
- 冻结约束：
  - `field-block-trace.json` 是 canonical 且强制的 applicable frozen field-block proof 载体
  - 一旦触碰非 `dimensions/` 文件，就必须有 `non-dimensions-exception.json`
  - 缺失 field-block proof 必须直接导致 acceptance fail
  - 本 task 创建的 schema definitions 将成为后续所有下游 task 的硬约束

**需新增 / 更新的 TDD 测试：**
- `field-block-trace.json` 的 schema validation
- `non-dimensions-exception.json` 的 schema validation
- `acceptance-checklist.json` 的 schema validation
- manifest 对这些文件的引用校验
- 新增 `scripts/plan_artifacts/*.py` 的 bundle-builder / bundle-validator contract tests

**实施顺序：**
1. 从 TEST-SPEC 中提取 evidence 与 exception obligations。
2. 新增或更新字段块、exception 与 checklist artifacts 的 schema validation tests。
3. 实现 schema files、manifest support，以及后续维度 task 依赖的 canonical bundle-builder / bundle-validator scripts。
4. 新增或更新 tests，用 fixture bundles 证明 bundle-builder / bundle-validator 的契约成立。
5. 运行 task-local verification commands。
6. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
7. spec review 通过后执行 code review。
8. 将 schema artifacts、helper scripts 与 manifest updates 落盘，并写出 `final-audit/task-ledger/T02.json`，记录 T02 精确 touched files 及任何 exception-proof refs。
9. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/runtime/test_a_share_dimension_bundle_validation.py -k "field_block_trace or non_dimensions_exception or acceptance_checklist or bundle"`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 schema validation 失败：返回实现 / schema generation，按需要重跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- schema artifacts、bundle-builder script 与 bundle-validator script 均已写入磁盘
- `final-audit/task-ledger/T02.json` 已写出，且包含 task 级 touched-file evidence
- root manifest 保持 canonical 且可被稳定发现

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T03: 重建 D3 fundamentals

**目标：**
- 将 D3 重建为一个维度自有、schema 级、truth-backed 的 A 股 surface。

**来源 / 任务存在原因：**
- D3 承担 issuer / fundamentals truth obligations，是下游 valuation 与 market-context 维度的重要依赖。

**依赖：**
- T02

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D3/`:
  - `../final-audit/task-ledger/T03.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
- 修改：
  - `src/finance_data_collector/dimensions/d3_fundamentals.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有在 exception-class 获得论证时，才允许最小范围修改非 `dimensions/` 文件
- 测试：
  - `tests/dimensions/test_d3_fundamentals.py`

**对应 Requirements：**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D3 section and field matrix
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d3_fundamentals.py`
  - `tests/dimensions/test_d3_fundamentals.py`
- 冻结约束：
  - D3 必须继续由维度 owner 持有，而不是退回 orchestrator
  - provider-direct 与 local-derived 的 ownership 必须清楚可见
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- schema 级字段存在性与嵌套结构校验
- provider-direct vs local-derived ownership boundaries
- freshness downgrade behavior
- honest incomplete-state semantics
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D3 的 frozen field / routing obligations，写入 task notes / tests。
2. 新增或更新 TDD，覆盖 D3 frozen fields、ownership boundaries、freshness 与 incomplete-state semantics。
3. 以 `src/finance_data_collector/dimensions/d3_fundamentals.py` 为默认 truth surface 实现 D3。
4. 运行 task-local verification commands，并检查生成的 evidence bundle。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. spec review 通过后执行 code review。
7. 写出 / 刷新 `final-audit/task-ledger/T03.json` 以及 D3 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d3_fundamentals.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D3`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D3 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D3 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T03.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D3 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D3 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D3 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T03.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D3 bundle 的 registration / status
- D3 不存在未覆盖的 applicable frozen field block
- D3 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T04: 重建 D4 valuation ratios

**目标：**
- 将 D4 重建为一个维度自有、schema 级、truth-backed 的 A 股 surface。

**来源 / 任务存在原因：**
- D4 承载 valuation / ratio 层，既要与 D3 的语义保持一致，又必须保有独立的 frozen-route proof。

**依赖：**
- T03

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D4/`:
  - `../final-audit/task-ledger/T04.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
- 修改：
  - `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有经过论证的 exception-class 非 `dimensions/` 改动才允许出现
- 测试：
  - `tests/dimensions/test_d4_valuation_ratios.py`

**对应 Requirements：**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D4 section and field matrix
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
  - `tests/dimensions/test_d4_valuation_ratios.py`
- 冻结约束：
  - D4 必须继续由维度 owner 持有，而不是退回 orchestrator
  - provider-direct 与 local-derived ratio ownership 必须显式可见
  - freshness basis 与 stale downgrade behavior 必须符合冻结语义
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- D4 schema fields
- ownership boundaries
- freshness behavior
- incomplete-state semantics
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D4 的 frozen field / routing obligations，写入 task notes / tests。
2. 新增或更新 TDD，覆盖 D4 frozen fields、ownership boundaries、freshness 与 incomplete-state semantics。
3. 以 `src/finance_data_collector/dimensions/d4_valuation_ratios.py` 为默认 truth surface 实现 D4。
4. 运行 task-local verification commands，并检查生成的 evidence bundle。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. spec review 通过后执行 code review。
7. 写出 / 刷新 `final-audit/task-ledger/T04.json` 以及 D4 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d4_valuation_ratios.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D4`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D4 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D4 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T04.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D4 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D4 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D4 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T04.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D4 bundle 的 registration / status
- D4 不存在未覆盖的 applicable frozen field block
- D4 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T05: 重建 D5 industry / board / concept

**目标：**
- 在保持冻结 route truth 的前提下重建 D5，并防止隐藏式 route drift 与假单目标 truth。

**来源 / 任务存在原因：**
- D5 很容易因为 whole-market-scan shortcuts、模糊的 board / concept 语义，以及被“看起来合理”的标签掩盖的 route drift 而失真。

**依赖：**
- T04

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D5/`:
  - `../final-audit/task-ledger/T05.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
- 修改：
  - `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有经过论证的 exception-class 非 `dimensions/` 改动才允许出现
- 测试：
  - `tests/dimensions/test_d5_industry_board_concept.py`

**对应 Requirements：**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D5 section and field matrix
  - `docs/optimization-audit-v3.md`
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
  - `tests/dimensions/test_d5_industry_board_concept.py`
- 冻结约束：
  - 当 route truth 允许更紧的 targeting 时，D5 不得通过伪装成“单目标”的 whole-market scans 过关
  - route truth、ownership split 与 incomplete-state semantics 必须保持字段块级可审计
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- 精确的字段块 route ownership
- 针对 disguised whole-market scans 的 anti-pattern guardrails
- 在适用时，slow-path visibility evidence 是否存在
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D5 的 frozen field / routing obligations，写入 task notes / tests。
2. 新增或更新 TDD，覆盖 D5 route ownership、anti-scan guardrails、freshness 与 incomplete-state semantics。
3. 以 `src/finance_data_collector/dimensions/d5_industry_board_concept.py` 为默认 truth surface 实现 D5。
4. 运行 task-local verification commands，并检查生成的 evidence bundle。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. spec review 通过后执行 code review。
7. 写出 / 刷新 `final-audit/task-ledger/T05.json` 以及 D5 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d5_industry_board_concept.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D5`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D5 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D5 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T05.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D5 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D5 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D5 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T05.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D5 bundle 的 registration / status
- D5 不存在未覆盖的 applicable frozen field block
- D5 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T06: 重建 D6 fund flow

**目标：**
- 在保持冻结 route truth 的前提下重建 D6，并确保 total / aggregate fields 由本地组装时，ownership 仍然诚实清晰。

**来源 / 任务存在原因：**
- D6 是剩余结构化流向维度中，对 local aggregation honesty 与 slow-path evidence 风险最敏感的一层。

**依赖：**
- T05

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D6/`:
  - `../final-audit/task-ledger/T06.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
- 修改：
  - `src/finance_data_collector/dimensions/d6_fund_flow.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有经过论证的 exception-class 非 `dimensions/` 改动才允许出现
- 测试：
  - `tests/dimensions/test_d6_fund_flow.py`

**对应 Requirements：**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D6 section and field matrix
  - `docs/optimization-audit-v3.md`
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d6_fund_flow.py`
  - `tests/dimensions/test_d6_fund_flow.py`
- 冻结约束：
  - D6 必须显式保留 provider-direct fields 与本地组装 aggregate fields 的 ownership split
  - route truth 必须保持字段块级可审计
  - 只要 slow path 对结果有实质影响，就必须把其可见性暴露出来
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- 精确的字段块 route ownership
- local-derived aggregate declaration correctness
- slow-path visibility evidence presence
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D6 的 frozen field / routing obligations，写入 task notes / tests。
2. 新增或更新 TDD，覆盖 D6 route ownership、local-derived aggregate declaration、freshness 与 incomplete-state semantics。
3. 以 `src/finance_data_collector/dimensions/d6_fund_flow.py` 为默认 truth surface 实现 D6。
4. 运行 task-local verification commands，并检查生成的 evidence bundle。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. spec review 通过后执行 code review。
7. 写出 / 刷新 `final-audit/task-ledger/T06.json` 以及 D6 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d6_fund_flow.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D6`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D6 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D6 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T06.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D6 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D6 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D6 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T06.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D6 bundle 的 registration / status
- D6 不存在未覆盖的 applicable frozen field block
- D6 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T07: 重建 D8 market heat

**目标：**
- 重建 D8，同时保留结构化 heat semantics 与诚实的 incomplete-state handling。

**来源 / 任务存在原因：**
- D8 必须保持结构化、可验证的 heat semantics，不能退化成模糊情绪描述或缺乏依据的 heat proxies。

**依赖：**
- T06

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D8/`:
  - `../final-audit/task-ledger/T07.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
- 修改：
  - `src/finance_data_collector/dimensions/d8_market_heat.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有经过论证的 exception-class 非 `dimensions/` 改动才允许出现
- 测试：
  - `tests/dimensions/test_d8_market_heat.py`

**对应 Requirements：**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D8 section and field matrix
  - `docs/optimization-audit-v3.md`
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d8_market_heat.py`
  - `tests/dimensions/test_d8_market_heat.py`
- 冻结约束：
  - D8 必须保持结构化 heat semantics，不能塌成笼统的 market commentary
  - 冻结 route truth、freshness basis 与 incomplete-state semantics 必须保持字段块级可审计
  - 只要 slow path 有实质影响，就必须把其可见性暴露出来
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- structured heat field-block coverage
- freshness / incomplete-state behavior
- D8 的 requirement-to-verification traceability
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D8 的 frozen field / routing obligations，写入 task notes / tests。
2. 新增或更新 TDD，覆盖 D8 structured heat field blocks、freshness 与 incomplete-state semantics。
3. 以 `src/finance_data_collector/dimensions/d8_market_heat.py` 为默认 truth surface 实现 D8。
4. 运行 task-local verification commands，并检查生成的 evidence bundle。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. spec review 通过后执行 code review。
7. 写出 / 刷新 `final-audit/task-ledger/T07.json` 以及 D8 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d8_market_heat.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D8`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D8 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D8 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T07.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D8 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D8 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D8 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T07.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D8 bundle 的 registration / status
- D8 不存在未覆盖的 applicable frozen field block
- D8 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T08: 重建 D9 news / events digest

**目标：**
- 重建 D9，同时保持 digest-first artifact semantics、provenance visibility，以及诚实的 incomplete-state handling。

**来源 / 任务存在原因：**
- D9 是 digest-first surface，最容易在语义权威分层、来源可见性与 sidecar integrity 上发生漂移，因此必须显式冻结。

**依赖：**
- T07

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D9/`:
  - `../final-audit/task-ledger/T08.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
- 修改：
  - `src/finance_data_collector/dimensions/d9_news_digest.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有经过论证的 exception-class 非 `dimensions/` 改动才允许出现
- 测试：
  - `tests/dimensions/test_d9_news_digest.py`

**对应 Requirements：**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-012
- RQ-013
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-012
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-012`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-012`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D9 section and field matrix
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d9_news_digest.py`
  - `tests/dimensions/test_d9_news_digest.py`
- 冻结约束：
  - D9 必须保持 digest-first
  - sidecar / index / metadata surfaces 不得被静默压平或丢弃
  - provenance 必须保持可见
  - 对 digest-first output 来说，semantic-authority seam 必须显式存在
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- digest-first preservation
- sidecar / index integrity
- provenance visibility
- semantic-authority seam preservation
- partial truth 下的 incomplete-state semantics
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D9 的 frozen field / routing obligations，写入 task notes / tests。
2. 新增或更新 TDD，覆盖 D9 的 digest-first 保持、provenance visibility、semantic-authority separation 与 incomplete-state semantics。
3. 以 `src/finance_data_collector/dimensions/d9_news_digest.py` 为默认 truth surface 实现 D9。
4. 运行 task-local verification commands，并检查生成的 evidence bundle。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. spec review 通过后执行 code review。
7. 写出 / 刷新 `final-audit/task-ledger/T08.json` 以及 D9 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d9_news_digest.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D9`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D9 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D9 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T08.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D9 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D9 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D9 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T08.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D9 bundle 的 registration / status
- D9 不存在未覆盖的 applicable frozen field block
- D9 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T09: 重建 D14 narrow benchmark / regime observation

**目标：**
- 重建 D14，并确保其范围严格保持狭义且冻结。

**来源 / 任务存在原因：**
- 在剩余维度中，D14 的 scope-creep 风险最高，必须严格限定在冻结版窄 benchmark / regime-observation surface 内。

**依赖：**
- T08

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D14/`:
  - `../final-audit/task-ledger/T09.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
- 修改：
  - `src/finance_data_collector/dimensions/d14_index_benchmark.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有经过论证的 exception-class 非 `dimensions/` 改动才允许出现
- 测试：
  - `tests/dimensions/test_d14_index_benchmark.py`

**对应 Requirements：**
- RQ-001A
- RQ-002
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-002
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-002`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-002`, `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D14 section and field matrix
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d14_index_benchmark.py`
  - `tests/dimensions/test_d14_index_benchmark.py`
- 冻结约束：
  - D14 必须严格停留在已批准的 A 股内部 benchmark / regime-observation surface 内
  - D14 不得扩展成 generalized benchmark analytics、cross-market regime modeling 或更广义的 research augmentation
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- D14 scope narrowness
- field-block proof coverage
- 在 D14 声明的 freshness basis 下，freshness failure 的行为
- 若冻结版 D14 surface 无法完整实现且会违反 route truth 时，系统应如何落到 incomplete-state
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D14 的 frozen field / routing obligations，写入 task notes / tests。
2. 新增或更新 TDD，覆盖 D14 narrowness、field-block coverage、freshness 与 incomplete-state semantics。
3. 以 `src/finance_data_collector/dimensions/d14_index_benchmark.py` 为默认 truth surface 实现 D14。
4. 运行 task-local verification commands，并检查生成的 evidence bundle。
5. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
6. spec review 通过后执行 code review。
7. 写出 / 刷新 `final-audit/task-ledger/T09.json` 以及 D14 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
8. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d14_index_benchmark.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D14`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D14 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D14 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T09.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D14 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D14 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D14 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T09.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D14 bundle 的 registration / status
- D14 不存在未覆盖的 applicable frozen field block
- D14 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T10: 重建 D15 convertible linkage

**目标：**
- 重建 D15，并让 authoritative-linkage ownership 与 state-matrix closure 全程可审计。

**来源 / 任务存在原因：**
- 在剩余维度中，D15 是 linkage-authority drift、隐藏语义中心化，以及 terminal-state semantics 错误风险最高的一层。

**依赖：**
- T09

**涉及文件：**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D15/`:
  - `../final-audit/task-ledger/T10.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json`（如适用）
  - `d15-review-matrix.json`
- 修改：
  - `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - 只有经过论证的 exception-class 非 `dimensions/` 改动才允许出现
- 测试：
  - `tests/dimensions/test_d15_convertible_linkage.py`

**对应 Requirements：**
- RQ-001A
- RQ-003
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-014
- RQ-014A
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-003
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-011
- AC-011A
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-003`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-014`, `### RQ-014A`, `### RQ-016`, `### RQ-017`
  - `### AC-003`, `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-011`, `### AC-011A`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `### 7.3 Shared runtime support`
  - `### 7.4 Reviewer evidence artifacts`
  - `### 8.2 Reviewer evidence bundle contract`
  - `### 8.3 Exception artifact minimum contract`
  - `### 8.5 D15 conditional-state verification contract`
  - `### 8.6 Freshness declaration contract`
  - `### 10.4 D15 failure handling`
  - `## 13. Verification strategy`
  - `## 15. Coverage gaps`
- 支撑文档：
  - `docs/finance-data-collector-final-freeze-V3.md` — D15 section and field matrix
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/inventory.json`
  - `docs/issues/2026-04-22-600519-v2-17-dimension-issue.md`
- 现有代码 / 测试：
  - `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
  - `tests/dimensions/test_d15_convertible_linkage.py`
- 冻结约束：
  - D15 authoritative linkage 不能基于 heuristic，也不能藏在 shared helpers 里
  - syntax-level normalization 与 semantic linkage ownership 必须分开
  - D15 必须按要求证明 mapping-present、mapping-absent、ambiguous / conflicting，以及 post-discovery failure branches
  - `600519` 是 mapping-absent / `not_applicable` 的 proof target，不能再被拿来充当 mapping-present live proof target
  - 必须另外指定并验证一个显式的 mapping-present live target
  - ambiguous / conflicting 与 post-discovery provider-failure branches 可以使用 controlled proof，但对应 command / test path 与 matrix evidence refs 必须在这里先冻结，而不是实现时临时猜
  - 未声明 exception proof 时，不得修改未来其他维度的 owner 文件
  - 不得在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**需新增 / 更新的 TDD 测试：**
- D15 authoritative-linkage ownership
- D15 state-matrix branches
- D15 incomplete-state distinctions
- explicit mapping-present live-target coverage
- explicit mapping-absent live-target coverage
- ambiguous / conflicting 与 post-discovery failure branches 的 controlled-proof coverage
- 禁止隐藏 shared linkage machinery 的防线
- 禁止跨维度语义中心化的防线

**实施顺序：**
1. 在编码前，先从 PRD + TEST-SPEC 中提取 D15 的 frozen field / routing obligations，写入 task notes / tests。
2. 先冻结 D15 的 proof set：一个显式 mapping-present live target、一个显式 mapping-absent live target（`600519`），以及用于 ambiguous / conflicting 与 post-discovery provider-failure / route-block branches 的 controlled-proof paths。
3. 新增或更新 TDD，覆盖 D15 authoritative-linkage ownership、state-matrix branches、incomplete-state distinctions、hidden-linkage prohibition，以及上述 proof-set targets / paths。
4. 以 `src/finance_data_collector/dimensions/d15_convertible_linkage.py` 为默认 truth surface 实现 D15。
5. 生成全部 D15 reviewer evidence artifacts，包括 `d15-review-matrix.json`，并为每个分支绑定具体的 `proof_mode`、`trigger_condition`、`required_evidence_refs` 与 `linkage_authority_surface`。
6. 运行 task-local verification commands，并检查生成的 evidence bundle。
7. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 test evidence 执行 spec review。
8. spec review 通过后执行 code review。
9. 写出 / 刷新 `final-audit/task-ledger/T10.json` 以及 D15 所需的全部 evidence artifacts，并更新 `bundle-manifest.json`。
10. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d15_convertible_linkage.py`
- `scripts/fdc run 000651 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D15`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D15`
- `scripts/test tests/dimensions/test_d15_convertible_linkage.py -k "ambiguous or provider_failure or route_block"`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D15 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D15 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T10.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D15 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D15 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json --require-d15-matrix`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**失败回路：**
- 若 TDD 失败：返回实现，修复后重新跑 TDD。
- 若 spec review 失败：返回实现，重新跑 TDD，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 TDD、spec review，再重做 code review。
- 若 evidence bundle validation 失败：返回实现 / evidence generation，按需要重新跑 TDD 与两个 review gates。

**完成闸门：**
- TDD 通过
- spec review 通过
- code review 通过
- D15 bundle 的所有 anchor files 均已写入磁盘
- `final-audit/task-ledger/T10.json` 已写出，且包含 task 级 touched-file evidence
- `bundle-manifest.json` 已登记 D15 bundle 的 registration / status
- D15 不存在未覆盖的 applicable frozen field block
- D15 的 `acceptance-checklist.json` 已完全收口
- 任何非 `dimensions/` 改动都已由 `non-dimensions-exception.json` 完整论证
- `d15-review-matrix.json` 不只是存在，而且确实证明了所有要求的 D15 branches
- 一个 mapping-present live proof target 与一个 mapping-absent live proof target 都已被证据覆盖，并在 matrix 中有明确引用
- ambiguous / conflicting 与 post-discovery failure branches 都有已声明的 controlled-proof paths，并在 matrix 中提供具体 refs
- 没有未声明的其他维度 owner 文件被修改
- 没有在 `src/finance_data_collector/dimensions/` 下引入跨维度 truth center

**解锁下一任务规则：**
- 在本 task 完整通过 completion gate 前，后续 task 一律不得启动。

### Task T11: 跨 wave 审计、anti-drift 收口与最终验收报告

**目标：**
- 对整轮剩余维度实现进行一次完整审计，严格对照 canonical PRD 与 TEST-SPEC，写出持久化 audit report，并对任何 C/H 级问题强制返工。

**来源 / 任务存在原因：**
- 前面的 task 都不能自证“整轮闭环已完成”。T11 是最终 stop gate，负责检查 touched-file ownership、runtime-boundary drift、field-block proof completeness，以及最终验收完整性。

**依赖：**
- T10

**涉及文件：**
- 新建：
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-report.md`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-summary.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-touched-file-ledger.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/touched-file-ownership-audit.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/runtime-boundary-audit.json`
  - `scripts/plan_artifacts/audit_a_share_wave.py`
  - `tests/runtime/test_a_share_wave_final_audit.py`
- 修改：
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
- 测试：
  - 本 task 新建或此前已建立的 full-wave audit validation targets

**对应 Requirements：**
- RQ-001
- RQ-001A
- RQ-002
- RQ-003
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-012
- RQ-013
- RQ-014
- RQ-014A
- RQ-015
- RQ-016
- RQ-017

**对应 Acceptance Criteria：**
- AC-001
- AC-002
- AC-003
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-011
- AC-011A
- AC-012
- AC-013
- AC-014
- AC-015

**编码前必读 / 冻结输入：**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001`, `### RQ-001A`, `### RQ-002`, `### RQ-003`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-012`, `### RQ-013`, `### RQ-014`, `### RQ-014A`, `### RQ-015`, `### RQ-016`, `### RQ-017`
  - `### AC-001`, `### AC-002`, `### AC-003`, `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-011`, `### AC-011A`, `### AC-012`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.1 Frozen-route failure`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.4 D15 failure handling`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
  - `## 14. Requirement-to-verification mapping`
  - `## 15. Coverage gaps`
- 支撑文档：
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/` 下的全部 dimension evidence bundles
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json`
- 现有代码 / 测试：
  - T01-T10 所有 touched files
  - T01-T10 所有新增 / 修改过的 task-relevant test suites
  - `scripts/plan_artifacts/build_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/validate_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/audit_a_share_wave.py`
- 冻结约束：
  - 要审计整套实现，而不是只看最后一段 diff
  - 任意 C/H 级发现都会强制返工
  - 返工后必须重新跑完整 final audit
  - 只有 final audit 报告无 C/H 级问题，整轮工作才算完成
  - final audit 必须证明不存在未声明的非 `dimensions/` 改动
  - final audit 必须证明 `src/finance_data_collector/dimensions/` 下没有新增跨维度 truth center
  - final audit 必须证明没有把新的维度专属逻辑重新集中到 `runtime/`、`runtime/support/`、`providers/` 或 `orchestrator`

**需新增 / 更新的 TDD 测试：**
- 基于 manifest traversal 的 final audit validation
- field-block proof coverage 的 final audit validation
- exception-class proof coverage 的 final audit validation
- discoverability 与 checklist completeness 的 final audit validation
- 未声明非 `dimensions/` 改动的 final audit validation
- 不得在 `runtime/`、`runtime/support/`、`providers/` 或 `orchestrator` 中出现新的维度专属逻辑
- 不得在 `src/finance_data_collector/dimensions/` 下出现新的跨维度 truth center
- D14 scope boundary integrity 的 final audit validation
- D15 linkage-authority integrity 的 final audit validation

**实施顺序：**
1. 收集 T01-T10 的全部产物，包括 bundle-manifest registrations、evidence bundles、tests、exception artifacts，以及每个 task 的精确 touched-file set。
2. 生成 `task-touched-file-ledger.json`，作为整轮工作的 canonical touched-file ledger；按 `task_id` 分组，记录精确 touched files，并为 T01-T10 中每一个非 `dimensions/` 改动提供明确的 exception-proof refs。
3. 基于当前 repo 状态，以及 `execution-baseline/pre-wave-file-snapshot.json` 与 `execution-baseline/git-baseline.json` 这两个冻结基线，推导实际 wave touched-file set，并与 `task-touched-file-ledger.json` 中记录的并集进行比对；只要发现未声明 delta，就在进入 ownership review 前直接判 audit fail。
4. 基于已经对齐过的 touched-file universe 生成 `touched-file-ownership-audit.json`，为每个 touched file 做 owner-zone 分类；任何非 `dimensions/` 改动若缺少 exception-proof linkage，都必须 fail。
5. 基于 reconciled touched-file universe 与 `execution-baseline/runtime-boundary-baseline.json` 生成 `runtime-boundary-audit.json`；仅对 T01-T10 触及的 `runtime/`、`runtime/support/`、`providers/` 与 `orchestrator` 路径进行对比，只对本轮新引入的 forbidden recentralization patterns 判 fail。
6. 运行 full-wave verification commands。
7. 严格基于第 3-5 步的 audit / test results，以及第 6 步的 full-wave verification outputs，生成 `final-audit-summary.json` 与 `final-audit-report.md`；在这些检查完成前，不得预先宣称 pass。
8. 基于 canonical PRD、canonical TEST-SPEC、当前 task 定义、相关 code/diff 与 full-wave test / audit evidence 执行 spec review。
9. spec review 通过后执行 code review。
10. 如果 review 修复改变了任何 verification outputs，就要刷新并重写持久化 final-audit artifacts。
11. 如果 T11 驱动的返工触碰了 T01-T10 所有者范围内的文件，则必须重新打开受影响的 task，重建其 task ledger entries、evidence bundles、`bundle-manifest.json` registrations，以及依赖这些变化的 verification evidence，然后再重新跑 T11。
12. 只要存在任何 C/H 级问题，就必须返工实现，并从头重新跑完整 final audit。
13. 只有 completion gate 全部满足后，才允许关闭该 task。

**验证命令：**
- `scripts/test tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py`
- `scripts/test tests/runtime/test_a_share_dimension_bundle_validation.py tests/runtime/test_a_share_wave_final_audit.py`
- `scripts/dev-python scripts/plan_artifacts/audit_a_share_wave.py --root docs/execution-artifacts/a-share-remaining-dimensions-rebuild --baseline docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json --pre-wave-snapshot docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json --git-baseline docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json --task-ledger-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger --final-audit-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit`

**Spec Review 输入：**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- full-wave test evidence
- full-wave audit evidence

**失败回路：**
- 若 TDD / full verification 失败：返回实现，修复后重新跑 full verification，再进入评审。
- 若 spec review 失败：返回实现，重新跑 full verification，再重做 spec review。
- 若 code review 失败：返回实现，重新跑 full verification、spec review，再重做 code review。
- 若 final audit 发现 repo / baseline reality 与 `task-touched-file-ledger.json` 存在 touched-file delta：直接判 audit fail，修补受影响 task 的 ledger coverage 后，从头重跑完整 final audit。
- 若 T11 驱动的返工触碰了 T01-T10 owner 范围内的文件：必须先重建受影响 task 的 ledger entries、evidence bundles、manifest registrations 与依赖验证证据，再重新跑 T11。
- 若 final audit 发现任何 C/H 级问题：返回实现，修复后从头重跑完整 final audit。
- 若 final audit artifacts 不完整或不可发现：返回实现 / evidence generation，按需要重新跑 full verification 与两个 review gates。

**完成闸门：**
- TDD / full verification 通过
- spec review 通过
- code review 通过
- full audit report 已写入磁盘
- full audit 报告中不存在任何 C-level 或 H-level issue
- task-ledger 并集与实际 wave touched-file set 完全一致，不存在未声明 delta
- touched-file ownership audit 已完成，且 reviewer 可稳定发现
- runtime-boundary audit 已完成，且 reviewer 可稳定发现
- 不存在未声明的非 `dimensions/` 改动
- `src/finance_data_collector/dimensions/` 下不存在跨维度 truth center

**解锁下一任务规则：**
- 不再有后续 task。只有当本 task 完整通过 completion gate，整个 PLAN 才算完成。

## 验证矩阵

| Task | Primary Verification Surface |
| --- | --- |
| T01 | baseline inventory + manifest validation |
| T02 | schema validation + evidence contract tests |
| T03 | D3 tests + D3 evidence bundle |
| T04 | D4 tests + D4 evidence bundle |
| T05 | D5 tests + D5 evidence bundle |
| T06 | D6 tests + D6 evidence bundle |
| T07 | D8 tests + D8 evidence bundle |
| T08 | D9 tests + D9 digest evidence |
| T09 | D14 tests + D14 evidence bundle |
| T10 | D15 tests + D15 review matrix |
| T11 | full audit report + rework loop |

## Ralph / Team 后续提示
- Ralph entry：只有在 PLAN review 与 user approval 完成后才生成
- Team entry：下游实现必须只消费英文 canonical PRD / SPEC / PLAN
- Verification path：以 manifest-driven evidence root 为主线，结合 per-task verification commands 与 final audit command

## 评审备注
- Architect：待评审
- Reviewer：待评审

## 审批信息
- 审批人：待定
- 审批时间：待定
- 备注：待定
