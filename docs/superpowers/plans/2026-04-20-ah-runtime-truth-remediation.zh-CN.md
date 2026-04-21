# A/H Runtime 真相整改实施计划

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标：** 从 A/H 默认 runtime 主链中移除 representative/demo 假数据路径，恢复一个与冻结 v2 文档对齐、可联网核验、具备时效性感知的真数据 collector runtime。

**架构思路：** 尽量保留现有 schema / builder / handoff 骨架，只替换虚假的默认执行主链。实施顺序按层推进：先拆假默认路径，再恢复 A/H 核心真数据维度，再修 handoff truth 与 contract 漂移，最后用反作弊与外部现实核验测试把口子封死。

**技术栈：** Python 3、pytest、现有 `finance_data_collector` 的 runtime/models/providers 分层、公开市场数据适配链（`akshare` 及现有/公开来源集成）、现有 CLI / e2e / model / runtime 测试体系。

---

## 文件结构 / 职责映射

### runtime 编排与 truth 聚合
- 修改：`src/finance_data_collector/runtime/orchestrator.py`
  - 从默认路径移除 representative/default artifact 注入
  - 只允许真实执行结果或诚实的空/错状态进入 artifact
  - 统一维度 truth、dataset truth 与 handoff truth
- 修改：`src/finance_data_collector/runtime/explain.py`
  - 如有需要，使 explain/read 语义与新 truth 状态保持一致
- 修改：`src/finance_data_collector/runtime/readers.py`
  - 如有需要，保证 reader 能处理移除 fake body 后的 artifact

### provider 路由与执行
- 修改：`src/finance_data_collector/providers/registry.py`
  - 从 A/H 默认主链移除 demo-fixture 默认路由
  - 为本轮 scope 内维度编码真实 primary/fallback 选择
- 修改：`src/finance_data_collector/providers/ah_public.py`
  - 对本轮 scope 内维度，把治理壳 helper 升级为真实 fetch helper / execution function
- 修改：`src/finance_data_collector/providers/jin10.py`
  - 为 D16 等场景补足/修正真实执行路径
- 修改：`src/finance_data_collector/providers/global_regime.py`
  - 保留并扩展 D17 的真实 normalize / derived 逻辑，去掉 representative 依赖
- 修改：`src/finance_data_collector/providers/governance.py`
  - 在路由纠偏后，保持 runtime-state 推导诚实

### 维度 builder
- 修改：`src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- 修改：`src/finance_data_collector/dimensions/d2_price_window.py`
- 修改：`src/finance_data_collector/dimensions/d3_fundamentals.py`
- 修改：`src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- 修改：`src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- 修改：`src/finance_data_collector/dimensions/d6_fund_flow.py`
- 修改：`src/finance_data_collector/dimensions/d7_market_structure.py`
- 修改：`src/finance_data_collector/dimensions/d8_market_heat.py`
- 修改：`src/finance_data_collector/dimensions/d9_news_digest.py`
- 修改：`src/finance_data_collector/dimensions/d10_research_digest.py`
- 修改：`src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- 修改：`src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- 修改：`src/finance_data_collector/dimensions/d14_index_benchmark.py`
- 修改：`src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- 修改：`src/finance_data_collector/dimensions/d16_external_context.py`
- 修改：`src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
  - 从默认 runtime 语义中移除 representative/sample 成功路径
  - 保留 shape/contract 骨架，但输入必须是真实值或诚实 partial

### handoff 与 contract model
- 修改：`src/finance_data_collector/models/shared_snapshot.py`
  - 对齐 dataset truth 语义与 contract-facing freshness/status 字段
- 修改：`src/finance_data_collector/models/rule_packet.py`
  - 去掉 shell/integration 漂移，收回到冻结 contract 语义
- 修改：`src/finance_data_collector/models/artifact_index.py`
  - 严格保持 locator 角色，避免 truth inflation

### 测试与审计护栏
- 修改：`tests/runtime/test_orchestrator.py`
  - 用诚实 runtime 预期替换 representative-default 预期
- 修改：`tests/providers/test_runtime_routes.py`
  - 断言 A/H 默认主链不再以 demo fixture 为 mainline route
- 修改：`tests/providers/test_governance.py`
  - 断言 state derivation 与真实执行事实一致
- 修改：`tests/models/test_shared_snapshot.py`
  - 断言 dataset truth 来自 dimension truth 且具备 freshness 语义
- 修改：`tests/models/test_rule_packet.py`
  - 断言 packet 已不再是空壳，并与 contract 对齐
- 修改：`tests/dimensions/test_d1_d4_structured_family.py`
- 修改：`tests/dimensions/test_d5_d8_context_family.py`
- 修改：`tests/dimensions/test_d9_d11_digest_family.py`
- 修改：`tests/dimensions/test_d12_d15_metadata_family.py`
- 修改：`tests/dimensions/test_d16_external_context.py`
- 修改：`tests/dimensions/test_d17_global_regime_factor_board.py`
  - 不再把 representative fixture 当成功 baseline
- 修改：`tests/e2e/test_representative_targets.py`
  - 增加 A 股 / 港股代表样本的反作弊与 freshness-aware 验收
- 修改：`tests/cli/test_cli_smoke.py`
  - 保持 CLI surface 稳定，同时确保输出语义不再依赖 demo body
- 新建：`tests/e2e/test_external_truth_validation.py`
  - 增加面向代表样本的“外部真实性 + 时效性”验收测试钩子

### 实施中可能同步更新的文档
- 修改：`docs/audits/2026-04-20-full-runtime-truth-audit.md`
  - 仅在需要追加 post-fix note 时修改
- 修改：`README.md`
- 修改：`SKILL.md`
- 修改：`references/quickstart.md`
  - 如操作层行为发生明显变化，更新 runtime truth/freshness 预期

---

### Task 1：移除默认 fake runtime 路径

**Files:**
- 修改：`src/finance_data_collector/runtime/orchestrator.py`
- 修改：`src/finance_data_collector/providers/registry.py`
- 修改：`src/finance_data_collector/providers/ah_public.py`
- 修改：`tests/runtime/test_orchestrator.py`
- 修改：`tests/providers/test_runtime_routes.py`

- [ ] **Step 1：先写失败测试，证明默认 A/H runtime 不该再出现 representative body**

新增/调整测试，明确要求默认 A/H run 不能再输出 representative/sample/demo payload。

- [ ] **Step 2：运行目标测试，确认它先失败**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py -v`

Expected: FAIL，因为当前 runtime 仍允许 representative/demo 默认主链。

- [ ] **Step 3：从 orchestrator 默认路径移除 representative payload 注入**

实现最小改动，使默认 runtime 只产出真实执行结果，或诚实的空/错状态。

- [ ] **Step 4：从 provider registry 移除 demo-fixture 默认路由**

更新 registry/route helper，使 A/H 默认主链不再把 demo fixture 当默认成功路径。

- [ ] **Step 5：重跑目标测试**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py -v`

Expected: PASS。

- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/providers/registry.py src/finance_data_collector/providers/ah_public.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py
git commit -m "fix: remove fake default runtime paths"
```

### Task 2：让 truth 推导真正基于执行事实

**Files:**
- 修改：`src/finance_data_collector/providers/governance.py`
- 修改：`src/finance_data_collector/runtime/orchestrator.py`
- 修改：`tests/providers/test_governance.py`
- 修改：`tests/runtime/test_orchestrator.py`

- [ ] **Step 1：先写失败测试，卡住 fake body / fake truth 矛盾**

覆盖这些场景：
- body 在，但 `not_attempted_yet`
- dataset truth 比维度 truth 更乐观
- 只有 route plan，没有真实执行，不算成功

- [ ] **Step 2：运行目标测试，确认它先失败**

Run: `pytest tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: FAIL，因为当前 truth 仍会被假 body/route metadata 抬高。

- [ ] **Step 3：修 truth derivation 逻辑**

实现最小改动，让维度/runtimestate 严格由执行事实而不是 representative body presence 推导。

- [ ] **Step 4：重跑目标测试**

Run: `pytest tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: PASS。

- [ ] **Step 5：提交**

```bash
git add src/finance_data_collector/providers/governance.py src/finance_data_collector/runtime/orchestrator.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py
git commit -m "fix: derive runtime truth from execution facts"
```

### Task 3：修复 Phase-1 核心 A/H 维度（D1 D2 D3 D4 D5 D8 D14）

**Files:**
- 修改：`src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- 修改：`src/finance_data_collector/dimensions/d2_price_window.py`
- 修改：`src/finance_data_collector/dimensions/d3_fundamentals.py`
- 修改：`src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- 修改：`src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- 修改：`src/finance_data_collector/dimensions/d8_market_heat.py`
- 修改：`src/finance_data_collector/dimensions/d14_index_benchmark.py`
- 修改：`src/finance_data_collector/providers/ah_public.py`
- 修改：`tests/dimensions/test_d1_d4_structured_family.py`
- 修改：`tests/dimensions/test_d5_d8_context_family.py`
- 修改：`tests/e2e/test_representative_targets.py`

- [ ] **Step 1：先写失败测试，要求 phase-1 维度只能 real-or-honest-empty**

测试必须拒绝 representative literal 作为成功输出，只允许真实值或诚实 partial/empty 状态。

- [ ] **Step 2：运行目标测试，确认它先失败**

Run: `pytest tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL，因为当前维度仍依赖 representative/sample 行为。

- [ ] **Step 3：先实现 D1/D2/D3/D4 的 real fetch-backed 或 honest-empty 行为**

基于现有公开链路，移除 representative 成功 body。

- [ ] **Step 4：再实现 D5/D8/D14 的 real fetch-backed 或 honest-empty 行为**

保留 schema shape，但值必须来自真实执行或显式诚实状态。

- [ ] **Step 5：重跑目标测试**

Run: `pytest tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: PASS。

- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/providers/ah_public.py tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py
git commit -m "feat: restore phase-1 ah runtime truth dimensions"
```

### Task 4：修复 Phase-2 市场结构维度（D6 D7 D12 D15）

**Files:**
- 修改：`src/finance_data_collector/dimensions/d6_fund_flow.py`
- 修改：`src/finance_data_collector/dimensions/d7_market_structure.py`
- 修改：`src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- 修改：`src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- 修改：`src/finance_data_collector/providers/ah_public.py`
- 修改：`tests/dimensions/test_d12_d15_metadata_family.py`
- 修改：`tests/dimensions/test_d5_d8_context_family.py`
- 修改：`tests/e2e/test_representative_targets.py`

- [ ] **Step 1：先写失败测试，卡住 D6/D7/D12 真执行语义和 D15 applicability 规则**

显式覆盖：
- 有 mapping 的 A 股
- 无 mapping 的 A 股
- 非适用港股

- [ ] **Step 2：运行目标测试，确认它先失败**

Run: `pytest tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL，因为当前实现仍偏 placeholder/applicability 错位。

- [ ] **Step 3：先修 D15 applicability**

先把无 mapping A 股 / 非适用港股 拉回 contract 正确语义，再继续补 fetch 行为。

- [ ] **Step 4：实现 D6/D7/D12 的 real-or-honest-empty 行为**

保留 schema 和 v2 语义，但移除治理标签式“假成功”。

- [ ] **Step 5：重跑目标测试**

Run: `pytest tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: PASS。

- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/dimensions/d6_fund_flow.py src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/dimensions/d15_convertible_linkage.py src/finance_data_collector/providers/ah_public.py tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py
git commit -m "feat: restore phase-2 ah structure dimensions"
```

### Task 5：修复 Phase-3 信息/上下文维度（D9 D10 D11 D16 D17）

**Files:**
- 修改：`src/finance_data_collector/dimensions/d9_news_digest.py`
- 修改：`src/finance_data_collector/dimensions/d10_research_digest.py`
- 修改：`src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- 修改：`src/finance_data_collector/dimensions/d16_external_context.py`
- 修改：`src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- 修改：`src/finance_data_collector/providers/jin10.py`
- 修改：`src/finance_data_collector/providers/global_regime.py`
- 修改：`tests/dimensions/test_d9_d11_digest_family.py`
- 修改：`tests/dimensions/test_d16_external_context.py`
- 修改：`tests/dimensions/test_d17_global_regime_factor_board.py`
- 修改：`tests/e2e/test_representative_targets.py`

- [ ] **Step 1：先写失败测试，明确 D9-D11/D16/D17 不能再以 representative 内容算成功**

额外加一条 D17 断言：即使某些 block 是 honest partial，也仍必须以冻结的 8-block floor 为整改目标。

- [ ] **Step 2：运行目标测试，确认它先失败**

Run: `pytest tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL，因为当前 digest/context 输出仍依赖 representative 默认值。

- [ ] **Step 3：实现 D9/D10/D11 的 real-source 或 honest-partial 行为**

保留 digest shape，但输入 item 必须是真 source item，或显式诚实 empty/partial。

- [ ] **Step 4：实现 D16/D17 的 real-source 或 honest-partial 行为**

利用 Jin10/global-regime provider 路径与现有 normalize/derived 逻辑，保留冻结 D17 8-block baseline。

- [ ] **Step 5：重跑目标测试**

Run: `pytest tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/e2e/test_representative_targets.py -v`

Expected: PASS。

- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/dimensions/d11_sentiment_digest.py src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/providers/global_regime.py tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/e2e/test_representative_targets.py
git commit -m "feat: restore phase-3 context dimensions"
```

### Task 6：修复 shared snapshot / rule packet / artifact contract 漂移，并补齐 D13 在 A/H 范围内的 truth 收口

**Files:**
- 修改：`src/finance_data_collector/models/shared_snapshot.py`
- 修改：`src/finance_data_collector/models/rule_packet.py`
- 修改：`src/finance_data_collector/models/artifact_index.py`
- 修改：`src/finance_data_collector/runtime/orchestrator.py`
- 修改：`src/finance_data_collector/dimensions/base.py`
- 修改：`tests/models/test_shared_snapshot.py`
- 修改：`tests/models/test_rule_packet.py`
- 修改：`tests/models/test_artifact_index.py`
- 修改：`tests/models/test_dimension_artifact_contracts.py`
- 修改：`tests/e2e/test_representative_targets.py`

- [ ] **Step 1：先写失败测试，要求 handoff truth 与 D13 scope handling 都 contract-faithful**

覆盖：
- dataset truth 来自 dimensions
- packet 不再是 shell
- snapshot/packet/index 一致
- 最终语义要收回 frozen contract，而不是永久 shim
- D13 在 A/H 范围内必须收口为显式的 frozen-contract-consistent 状态，不能继续保持模糊 deferred scaffold

- [ ] **Step 2：运行目标测试，确认它先失败**

Run: `pytest tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL，因为当前仍存在 drift/shell 行为。

- [ ] **Step 3：先修 shared snapshot truth aggregation**

让 dataset truth 和 freshness-facing 语义都来自 dimension execution truth。

- [ ] **Step 4：再修 rule packet、artifact index 与 D13 A/H truth alignment**

把 runtime-facing 语义收回 frozen execution contract；任何 compatibility shim 都只能算过渡态。同时确保 D13 在 A/H 范围内被明确表达为 `not_applicable` 或其他符合 frozen contract 的状态，而不是继续活在模糊 deferred scaffold 里。

- [ ] **Step 5：重跑目标测试**

Run: `pytest tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py -v`

Expected: PASS。

- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/models/shared_snapshot.py src/finance_data_collector/models/rule_packet.py src/finance_data_collector/models/artifact_index.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/dimensions/base.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py
git commit -m "fix: align runtime handoff artifacts with truth contract"
```

### Task 7：安装 freshness-aware 外部现实核验护栏

**Files:**
- 新建：`tests/e2e/test_external_truth_validation.py`
- 修改：`tests/e2e/test_representative_targets.py`
- 修改：`tests/cli/test_cli_smoke.py`
- 修改：`README.md`
- 修改：`SKILL.md`
- 修改：`references/quickstart.md`

- [ ] **Step 1：先写失败测试，定义外部真实性 + 时效性验收标准**

测试/辅助逻辑需断言：
- 正确 symbol/topic
- 正确时间窗口语义
- freshness 可见
- 当前值不是旧值/样本值/伪当前值

- [ ] **Step 2：运行目标测试，确认它先失败**

Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py tests/cli/test_cli_smoke.py -v`

Expected: FAIL，因为当前 runtime / 文档尚未把这条标准真正落实为硬要求。

- [ ] **Step 3：实现支撑外部核验的最小 runtime/test 证据面**

只添加必要支撑，让生成结果、测试、操作指引都足以核验“正确性 + 时效性”。

- [ ] **Step 4：更新 operator 文档**

明确写清：只有内部测试通过，不构成完成；必须附带外部现实核验证据。

- [ ] **Step 5：重跑目标测试**

Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py tests/cli/test_cli_smoke.py -v`

Expected: PASS。

- [ ] **Step 6：提交**

```bash
git add tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py tests/cli/test_cli_smoke.py README.md SKILL.md references/quickstart.md
git commit -m "test: add external truth and freshness acceptance guardrails"
```

### Task 8：跑最终验证闭环

**Files:**
- 修改：`docs/audits/2026-04-20-full-runtime-truth-audit.md`（仅当追加 post-remediation note 有价值时）

- [ ] **Step 1：跑全套关键回归**

Run:
```bash
pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py tests/e2e/test_external_truth_validation.py tests/cli/test_cli_smoke.py -v
```

Expected: PASS。

- [ ] **Step 2：跑 1 个 A 股 + 1 个港股代表样本的真实 CLI/e2e 验收**

执行明确的 repo entrypoint，并保留后续联网核验所需证据：

```bash
python -m finance_data_collector.cli run 600519 --root-dir tmp/acceptance-a-share
python -m finance_data_collector.cli run 00700.HK --root-dir tmp/acceptance-hk
```

如果到实施时仓库已统一采用其他代表目标 harness，必须先在实现分支把本步骤更新为具体命令，再宣称 final verification。

- [ ] **Step 3：做人手外部现实 spot check**

对生成结果到外部来源做核验，确认：
- 值是真的
- 值在声明语义下足够新鲜
- 若有偏差，可解释且可接受

- [ ] **Step 4：如有必要，补一小段 post-remediation audit note**

只追加事实性验证结论，不重写原始审计叙事。

- [ ] **Step 5：提交**

```bash
git add docs/audits/2026-04-20-full-runtime-truth-audit.md
git commit -m "docs: record runtime truth remediation verification"
```

（如果不需要 audit addendum，就跳过这个 commit，并在实施时以其他方式保存验收证据。）

---

## 给执行者的实施提醒

- 严格 TDD：每个切片先写/调 failing tests，再落实现。
- 不要重新打开 v2 设计语义。代码和冻结 v2 文档冲突时，修代码。
- 与其假装成功，不如诚实 empty/partial/error。
- representative/demo fixture 若必须保留，也只能存在于隔离的非默认开发场景，绝不能再漏回默认 runtime。
- 任何 compatibility shim 都必须被视为过渡态，并注明这一点。
- D17 可 block-level partial，但整改目标仍保留冻结的 phase-1 8-block floor。
- 外部现实核验是 release-blocking，不是可选项。

---

## 建议执行顺序

1. Task 1
2. Task 2
3. Task 3
4. Task 4
5. Task 5
6. Task 6
7. Task 7
8. Task 8
