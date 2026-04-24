# V3 维度重建实施计划

> **给 agentic workers：** 必须使用 `superpowers:subagent-driven-development`（若可用 subagent）或 `superpowers:executing-plans` 执行本计划。步骤统一使用 checkbox（`- [ ]`）追踪。

**Goal：** 以 V3 冻结维度契约为唯一准绳，重建 `finance-data-collector`；移除污染性 / 伪完整行为，把 D11 移出本轮，并恢复 route 正确、数据真实、新鲜、表达诚实的 runtime 输出。

**Architecture：** 工作分六层推进：Phase 0 审计、D11 删除、delete-and-rebuild 组的 Phase-1 排毒、逐维重建、共享治理 / runtime 真相链收口、最终验收。所有保留/重建维度都要有独立 ownership test；所有 delete-and-rebuild 维度都必须先证明旧实现表面被清掉，再允许新 builder 通过。

**Tech Stack：** Python 3、pytest、现有 `finance_data_collector` runtime/provider/model 层、V3 冻结文档、仓库内现有公开数据接入（`akshare`、Tencent/Eastmoney public routes、Jin10、FRED、yfinance、governance helpers）、git。

---

## 文件结构 / 责任分布

### 审计与验收产物
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`

### 维度模块分组
- 保留并重建：D7 / D10 / D12 / D16 / D17
- 先排毒再重建：D1 / D2 / D3 / D4 / D5 / D6 / D8 / D9 / D13 / D14 / D15
- 本轮删除：D11
- Modify: `src/finance_data_collector/dimensions/__init__.py`

### Provider / runtime 真相链
- Modify: `providers/registry.py` `providers/governance.py` `providers/ah_public.py` `providers/jin10.py` `providers/global_regime.py`
- Modify: `runtime/live_fetch.py` `runtime/orchestrator.py` `runtime/explain.py` `runtime/handoff.py` `runtime/shared_snapshot.py` `runtime/rule_packet.py` `runtime/readers.py`
- Modify: `cli.py`

### Model / contract 面
- Modify: `models/artifact_index.py` `models/shared_snapshot.py` `models/rule_packet.py`
- `models/common.py` 仅在 freshness helper 确实需要抽公共层时才动

### 测试归属图
- 删除 grouped legacy files：
  - `tests/dimensions/test_d1_d4_structured_family.py`
  - `tests/dimensions/test_d5_d8_context_family.py`
  - `tests/dimensions/test_d9_d11_digest_family.py`
  - `tests/dimensions/test_d12_d15_metadata_family.py`
- 所有维度改成一维一文件：D1 / D2 / D3 / D4 / D5 / D6 / D7 / D8 / D9 / D10 / D12 / D13 / D14 / D15 / D16 / D17 各自对应 `tests/dimensions/test_*.py`

---

### Task 1：建立 Phase 0 审计包与固定模板

**Files：**
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`（仅在需要互链时）

- [ ] **Step 1：先写失败版文档骨架**
- [ ] **Step 2：验证模板仍未完成**

Run: `rg -n "TODO|TEMPLATE|freshness gate|route proof" docs/audit/2026-04-24-v3-*.md`

Expected：能搜到模板标记。

- [ ] **Step 3：先补 acceptance checklist**
- [ ] **Step 4：补全 D1-D17 的统一模板**
- [ ] **Step 5：再跑 grep**

Run: `rg -n "TODO|TEMPLATE" docs/audit/2026-04-24-v3-*.md`

Expected：没有 TODO/TEMPLATE。

- [ ] **Step 6：Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md
git commit -m "docs: add V3 rebuild audit pack"
```

### Task 2：执行 retained 维度的 Phase 0 审计

目标维度：D7 / D10 / D12 / D16 / D17

- [ ] **Step 1：把 retained assets / route proof / freshness 要求写进 audit 包**
- [ ] **Step 2：把不能保留的 helper/tests 填进 deletion matrix**
- [ ] **Step 3：检查五个维度 section 是否齐全**

Run: `rg -n "## D7|## D10|## D12|## D16|## D17" docs/audit/2026-04-24-v3-phase0-audit-summary.md`

- [ ] **Step 4：Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md
git commit -m "docs: audit retain-group dimensions for V3 rebuild"
```

### Task 3：执行 delete-and-rebuild 维度 + D11 的 Phase 0 审计

- [ ] **Step 1：把 D1-D6 / D8 / D9 / D13 / D14 / D15 的污染面逐条记清**
- [ ] **Step 2：把 D11 删除范围单独列清**
- [ ] **Step 3：记录 D13 当前 inline scaffold 缺口**
- [ ] **Step 4：先 grep D11**

Run: `rg -n "D11|build_d11|d11_" src/finance_data_collector tests`

- [ ] **Step 5：Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md
git commit -m "docs: audit rebuild-group and D11 deletion scope"
```

### Task 4：删除 D11

- [ ] **Step 1：写失败测试，证明 D11 还活着**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -v`

- [ ] **Step 3：删除 D11 builder + runtime wiring + route + CLI 文案**
- [ ] **Step 4：再 grep D11**

Run: `rg -n "D11|build_d11|d11_" src/finance_data_collector tests`

- [ ] **Step 5：重跑 targeted tests，应 PASS**
- [ ] **Step 6：Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/providers/registry.py src/finance_data_collector/runtime/explain.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py
git rm src/finance_data_collector/dimensions/d11_sentiment_digest.py tests/dimensions/test_d9_d11_digest_family.py
git commit -m "refactor: remove D11 from the V3 rebuild cycle"
```

### Task 5：把 grouped family tests 拆成一维一文件

- [ ] **Step 1：先建各维度的失败测试文件**
- [ ] **Step 2：跑 `pytest tests/dimensions -q`，确认现在 fail**
- [ ] **Step 3：删掉 grouped family files**
- [ ] **Step 4：把新文件补到 collect clean 的状态**
- [ ] **Step 5：重跑 collection**
- [ ] **Step 6：Commit**

```bash
git add tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/dimensions/test_d7_market_structure.py tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py
git rm tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py
git commit -m "test: split dimension suites by V3 ownership"
```

### Task 6：执行 delete-and-rebuild 组的 Phase-1 排毒

- [ ] **Step 1：写失败测试，锁旧实现必须先消失**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py -v`

- [ ] **Step 3：清掉 D1-D6 / D8 / D9 / D13 / D14 / D15 的旧 builder/helper/runtime branch**
- [ ] **Step 4：用 grep 证明旧表面已不存在**

Run: `rg -n "build_d1|build_d2|build_d3|build_d4|build_d5|build_d6|build_d8|build_d9|build_d13|build_d14|build_d15|legacy|compat" src/finance_data_collector/runtime src/finance_data_collector/dimensions`

- [ ] **Step 5：重跑 targeted tests，应 PASS**
- [ ] **Step 6：Commit**

```bash
git add src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/dimensions/d6_fund_flow.py src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/dimensions/d13_commodity_special.py src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/dimensions/d15_convertible_linkage.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-phase0-audit-summary.md
git commit -m "refactor: decontaminate delete-and-rebuild dimensions"
```

### Task 7：重建 D16 external context

- [ ] **Step 1：写失败测试，锁 D16 的 route truth / coverage / freshness**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

- [ ] **Step 3：重建 D16 fetch + builder 逻辑**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D16 external context"
```

### Task 8：重建 D17 global regime factor board

- [ ] **Step 1：写失败测试，锁 block_coverage / unresolved / freshness / local-derived disclosure**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py -v`

- [ ] **Step 3：重建 D17 provider aggregation + builder semantics**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/global_regime.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/rule_packet.py tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D17 factor board"
```

### Task 9：重建 D12 event rule metadata

- [ ] **Step 1：写失败测试，锁 D12 metadata truth**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d12_event_rule_metadata.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py -v`

- [ ] **Step 3：把 D12 收成 rule/metadata-only**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/explain.py tests/dimensions/test_d12_event_rule_metadata.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py
git commit -m "feat: rebuild D12 metadata"
```

### Task 10：重建 D7 market structure

- [ ] **Step 1：写失败测试，锁 D7 route truth / freshness / honest degradation**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

- [ ] **Step 3：用真实 source payload 重建 D7**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D7 market structure"
```

### Task 11：重建 D10 research digest

- [ ] **Step 1：写失败测试，锁 D10 route truth / freshness / honest degradation**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

- [ ] **Step 3：仅用冻结研究/预测/评级源重建 D10**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D10 research digest"
```

### Task 12：重建 D1 quote snapshot

- [ ] **Step 1：写失败测试，锁 D1 route truth / freshness / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d1_quote_snapshot.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D1**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d1_quote_snapshot.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D1 quote snapshot"
```

### Task 13：重建 D2 price window

- [ ] **Step 1：写失败测试，锁 D2 route truth / freshness / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d2_price_window.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D2**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d2_price_window.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D2 price window"
```

### Task 14：重建 D3 fundamentals

- [ ] **Step 1：写失败测试，锁 D3 route truth / freshness / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d3_fundamentals.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D3**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d3_fundamentals.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D3 fundamentals"
```

### Task 15：重建 D4 valuation ratios

- [ ] **Step 1：写失败测试，锁 D4 route truth / freshness / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d4_valuation_ratios.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D4**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d4_valuation_ratios.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D4 valuation ratios"
```

### Task 16：重建 D5 industry / board / concept

- [ ] **Step 1：写失败测试，锁 D5 route truth / freshness / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d5_industry_board_concept.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D5**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d5_industry_board_concept.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D5 industry board concept"
```

### Task 17：重建 D6 fund flow

- [ ] **Step 1：写失败测试，锁 D6 route truth / freshness / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D6**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d6_fund_flow.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D6 fund flow"
```

### Task 18：重建 D8 market heat

- [ ] **Step 1：写失败测试，锁 D8 route/source truth / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d8_market_heat.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D8**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d8_market_heat.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D8 market heat"
```

### Task 19：重建 D9 news digest

- [ ] **Step 1：写失败测试，锁 D9 route/source truth / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D9**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D9 news digest"
```

### Task 20：重建 D13 commodity-special

- [ ] **Step 1：写失败测试，锁 D13 builder ownership / boundary truth / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d13_commodity_special.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py tests/runtime/test_orchestrator.py -v`
- [ ] **Step 3：把 D13 重建成 first-class builder，当前 scope 只输出 honest `not_applicable + applicability_context`**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d13_commodity_special.py src/finance_data_collector/dimensions/__init__.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/explain.py tests/dimensions/test_d13_commodity_special.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py tests/runtime/test_orchestrator.py
git commit -m "feat: rebuild D13 commodity special"
```

### Task 21：重建 D14 index benchmark

- [ ] **Step 1：写失败测试，锁 D14 route truth / applicability / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d14_index_benchmark.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D14**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d14_index_benchmark.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D14 index benchmark"
```

### Task 22：重建 D15 convertible linkage

- [ ] **Step 1：写失败测试，锁 D15 applicability / route truth / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D15**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d15_convertible_linkage.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D15 convertible linkage"
```

### Task 23：校准共享 provider registry 与 governance truth

- [ ] **Step 1：写失败测试，锁 shared route ownership / attempt evidence / runtime-state derivation**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`
- [ ] **Step 3：重建 registry/governance truth logic**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/providers/registry.py src/finance_data_collector/providers/governance.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/live_fetch.py tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md
git commit -m "feat: realign provider registry and governance truth"
```

### Task 24：重建 runtime consumer chain / handoff truth / CLI messaging

- [ ] **Step 1：写失败测试，锁 provenance / freshness surfacing / handoff truth**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py -v`
- [ ] **Step 3：重建 runtime / handoff / CLI surfaces**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/handoff.py src/finance_data_collector/runtime/shared_snapshot.py src/finance_data_collector/runtime/rule_packet.py src/finance_data_collector/runtime/readers.py src/finance_data_collector/runtime/explain.py src/finance_data_collector/cli.py src/finance_data_collector/models/shared_snapshot.py src/finance_data_collector/models/rule_packet.py src/finance_data_collector/models/artifact_index.py tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py
git commit -m "feat: align runtime consumer chain with V3 rebuild truth"
```

### Task 25：跑全量验收，回填 audit pack，并冻结本轮重建

- [ ] **Step 1：跑 focused non-network suite**
Run: `pytest tests/dimensions tests/runtime tests/providers tests/models tests/cli -v`
- [ ] **Step 2：跑 external-truth acceptance suite**
Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py -v`
- [ ] **Step 3：回填 audit pack 最终事实**
- [ ] **Step 4：最后 grep 一次 forbidden fake-complete 模式**
Run: `rg -n "placeholder|representative_fixture|demo_fixture|fake payload|pseudo-live" src/finance_data_collector tests`
- [ ] **Step 5：Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md
git commit -m "docs: freeze V3 rebuild acceptance results"
```

---

## 最终验收前检查

正式执行前，必须保证：

- D11 已在 audit pack 中明确标为 delete-only，并且不再出现在 runtime truth；
- delete-and-rebuild 维度开始实现前，Phase-1 排毒必须已经完成；
- acceptance checklist 已把 freshness 按维度族写成具体门槛；
- route-proof matrix 已记录所有冻结 route 与任何例外审批；
- 每个维度都有 dedicated ownership test file；
- 每个 delete-and-rebuild 维度都已经证明旧表面先被移除，再接受新 builder；
- 不允许通过发明数据满足 shape 或 demo 预期。

## Ready-for-execution 口径

Plan complete and saved to `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`. Ready to execute.