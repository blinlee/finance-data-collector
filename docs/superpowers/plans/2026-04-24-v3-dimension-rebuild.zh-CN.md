# V3 维度重建实施计划

> **给 agentic workers：** 必须使用 `superpowers:subagent-driven-development`（若可用 subagent）或 `superpowers:executing-plans` 执行本计划。步骤统一使用 checkbox（`- [ ]`）追踪。

**Goal：** 以 V3 冻结维度契约为唯一准绳，重建当前 `finance-data-collector` 仓库；删除污染性/伪完整行为，把 D11 移出本轮，并恢复 route 正确、数据真实、新鲜、正确的 runtime 输出。

**Architecture：** 工作分五层推进：Phase 0 审计、排毒删除、保留组重建、删除重建组恢复、最终验收。把 grouped family tests 拆成按维度归属的 truth-oriented tests，这样每个维度都能在 TDD 下独立推进，而不会再被旧 family 文件拖回脏兼容。runtime/handoff 外壳只保留那些还能诚实承接 provenance 的部分；其余消费链要按 V3 与新 truth model 重写。

**Tech Stack：** Python 3、pytest、现有 `finance_data_collector` runtime/provider/model 层、V3 冻结文档、仓库内已有公开数据接入（`akshare`、Tencent/Eastmoney public routes、Jin10、FRED、yfinance、现有 governance helpers）、git。

---

## 文件结构 / 责任分布

### 审计产物与验收治理
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
  - Phase 0 主输出；每个维度统一模板：retained assets / deletions / route proof / runtime impact / test impact
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
  - 所有纳入维度的 route/source/freshness 证明表
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
  - 明确列出删掉 vs 重写的文件、函数、tests
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
  - 最终验收清单，并把“fresh data”按 provider/维度族落成具体标准

### 维度模块
- Modify: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Modify: `src/finance_data_collector/dimensions/d2_price_window.py`
- Modify: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Modify: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Modify: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Modify: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Modify: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Modify: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Modify: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Modify: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Delete: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Create: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/dimensions/d16_external_context.py`
- Modify: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Modify: `src/finance_data_collector/dimensions/__init__.py`

### Provider 与 runtime truth 链
- Modify: `src/finance_data_collector/providers/registry.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/providers/jin10.py`
- Modify: `src/finance_data_collector/providers/global_regime.py`
- Modify: `src/finance_data_collector/providers/governance.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `src/finance_data_collector/runtime/handoff.py`
- Modify: `src/finance_data_collector/runtime/shared_snapshot.py`
- Modify: `src/finance_data_collector/runtime/rule_packet.py`
- Modify: `src/finance_data_collector/runtime/readers.py`
- Modify: `src/finance_data_collector/cli.py`

### Model / contract 面
- Modify: `src/finance_data_collector/models/artifact_index.py`
- Modify: `src/finance_data_collector/models/shared_snapshot.py`
- Modify: `src/finance_data_collector/models/rule_packet.py`
- Modify: `src/finance_data_collector/models/common.py`
  - 仅当 freshness helper 真需要抽公共层时才动

### 测试体系重建
- Delete: `tests/dimensions/test_d1_d4_structured_family.py`
- Delete: `tests/dimensions/test_d5_d8_context_family.py`
- Delete: `tests/dimensions/test_d9_d11_digest_family.py`
- Delete: `tests/dimensions/test_d12_d15_metadata_family.py`
- Create: `tests/dimensions/test_d1_quote_snapshot.py`
- Create: `tests/dimensions/test_d2_price_window.py`
- Create: `tests/dimensions/test_d3_fundamentals.py`
- Create: `tests/dimensions/test_d4_valuation_ratios.py`
- Create: `tests/dimensions/test_d5_industry_board_concept.py`
- Create: `tests/dimensions/test_d6_fund_flow.py`
- Create: `tests/dimensions/test_d7_market_structure.py`
- Create: `tests/dimensions/test_d8_market_heat.py`
- Create: `tests/dimensions/test_d9_news_digest.py`
- Create: `tests/dimensions/test_d10_research_digest.py`
- Create: `tests/dimensions/test_d12_event_rule_metadata.py`
- Create: `tests/dimensions/test_d13_commodity_special.py`
- Create: `tests/dimensions/test_d14_index_benchmark.py`
- Create: `tests/dimensions/test_d15_convertible_linkage.py`
- Modify: `tests/dimensions/test_d16_external_context.py`
- Modify: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Modify / Create runtime/provider/model/e2e/cli 对应测试文件，与英文源一致

---

### Task 1：建立 Phase 0 审计包与固定模板

**Files：**
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`（仅在需要互链时）

- [ ] **Step 1：先写失败版文档骨架**  
建立统一 section 标题，只放模板，不填内容。

- [ ] **Step 2：验证模板仍未完成**  
Run: `rg -n "TODO|TEMPLATE|freshness gate|route proof" docs/audit/2026-04-24-v3-*.md`

Expected：能搜到模板标记，说明后续必须补完。

- [ ] **Step 3：先补 acceptance checklist**  
把“fresh data”按 Jin10 digest、quote snapshot、D17 block、not_applicable/unresolved 逐类写清。

- [ ] **Step 4：补全 Phase 0 summary 模板**  
D1-D17 每个维度都用相同模板，后面审计直接填事实。

- [ ] **Step 5：再跑 grep**  
Run: `rg -n "TODO|TEMPLATE" docs/audit/2026-04-24-v3-*.md`

Expected：不再有 TODO/TEMPLATE。

- [ ] **Step 6：Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md
git commit -m "docs: add V3 rebuild audit pack"
```

### Task 2：执行保留改造组的 Phase 0 审计

**目标维度：** D7 / D10 / D12 / D16 / D17

**Files：**
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Read: 对应维度 builder、`runtime/live_fetch.py`、`runtime/orchestrator.py`、`tests/runtime/test_orchestrator.py`、`tests/providers/test_runtime_routes.py`

- [ ] **Step 1：填 D7/D10/D12/D16/D17 retained-assets**
- [ ] **Step 2：补 route proof 与 freshness 要求**
- [ ] **Step 3：把污染 helper/tests 记入 deletion matrix**
- [ ] **Step 4：检查五个维度 section 都已落地**  
Run: `rg -n "## D7|## D10|## D12|## D16|## D17" docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- [ ] **Step 5：Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md
git commit -m "docs: audit retain-group dimensions for V3 rebuild"
```

### Task 3：执行删除重建组 + D11 删除范围的 Phase 0 审计

**Files：**
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Read: D1-D6 / D8 / D9 / D11 / D14 / D15 以及相关 grouped tests、`runtime/orchestrator.py`

- [ ] **Step 1：把删除重建组的污染面逐条记清**
- [ ] **Step 2：把 D11 删除范围单独列清**
- [ ] **Step 3：记录 D13 当前 inline scaffold 缺口**
- [ ] **Step 4：在真正删除前先 grep D11**  
Run: `rg -n "D11|build_d11|d11_" src/finance_data_collector tests`
- [ ] **Step 5：Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md
git commit -m "docs: audit rebuild-group and D11 deletion scope"
```

### Task 4：把 D11 从代码库与 runtime 词表中彻底移除

**Files：**
- Delete: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/providers/registry.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `src/finance_data_collector/cli.py`
- Delete: `tests/dimensions/test_d9_d11_digest_family.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/cli/test_cli_smoke.py`
- Modify: `tests/e2e/test_representative_targets.py`

- [ ] **Step 1：先写失败测试，证明 D11 还活着**
- [ ] **Step 2：跑 targeted tests 看它 fail**  
Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -v`
- [ ] **Step 3：删除 builder、runtime wiring、route registry、CLI/help 文案中的 D11**
- [ ] **Step 4：再 grep D11**  
Run: `rg -n "D11|build_d11|d11_" src/finance_data_collector tests`
- [ ] **Step 5：重跑 targeted tests，应 PASS**
- [ ] **Step 6：Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/providers/registry.py src/finance_data_collector/runtime/explain.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py
git rm src/finance_data_collector/dimensions/d11_sentiment_digest.py tests/dimensions/test_d9_d11_digest_family.py
git commit -m "refactor: remove D11 from the V3 rebuild cycle"
```

### Task 5：把 grouped family tests 拆成按维度归属的 truth suites

**Files：**
- Delete: `tests/dimensions/test_d1_d4_structured_family.py`
- Delete: `tests/dimensions/test_d5_d8_context_family.py`
- Delete: `tests/dimensions/test_d12_d15_metadata_family.py`
- Create: D1/D2/D3/D4/D5/D6/D7/D8/D9/D10/D12/D13/D14/D15 对应单维度测试文件

- [ ] **Step 1：先建空的失败测试文件，每个维度至少一个 truth assertion**
- [ ] **Step 2：跑 `pytest tests/dimensions -q`，确认现在会 fail**
- [ ] **Step 3：删掉 legacy family files**
- [ ] **Step 4：把新文件补到 collect clean、但实现仍 fail 的状态**
- [ ] **Step 5：重跑 collection**
- [ ] **Step 6：Commit**

```bash
git add tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/dimensions/test_d7_market_structure.py tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py
git rm tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py
git commit -m "test: split dimension suites by V3 ownership"
```

### Task 6：重建 D16（Jin10-first + approved search-backed evidence）

**Files：**
- Modify: `src/finance_data_collector/dimensions/d16_external_context.py`
- Modify: `src/finance_data_collector/providers/jin10.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d16_external_context.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`

- [ ] **Step 1：写失败测试，锁住 route truth / section coverage / freshness**
- [ ] **Step 2：跑 targeted tests，看它 fail**  
Run: `pytest tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：重建 D16 fetch + builder 逻辑**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D16 on frozen Jin10 truth"
```

### Task 7：重建 D17（provider legs / local-derived 边界 / unresolved honesty）

**Files：**
- Modify: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Modify: `src/finance_data_collector/providers/global_regime.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/rule_packet.py`
- Modify: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Modify: `tests/runtime/test_live_fetch_d17.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/models/test_rule_packet.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1：写失败测试，锁 block_coverage / unresolved_items / freshness / local-derived disclosure**
- [ ] **Step 2：跑 targeted tests 看它 fail**
- [ ] **Step 3：重建 D17 provider aggregation + builder semantics**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/global_regime.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/rule_packet.py tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D17 factor board truth chain"
```

### Task 8：重建 D12，并把 D13 从 inline scaffold 升格为正式 builder

**Files：**
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Create: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify: `src/finance_data_collector/dimensions/__init__.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify/Create: D12/D13 对应 tests + runtime/model tests

- [ ] **Step 1：写失败测试，锁 D12 metadata truth + D13 builder ownership**
- [ ] **Step 2：跑 targeted tests，看它 fail**
- [ ] **Step 3：重建 D12，创建 D13 builder，保留当前 scope 的 honest not_applicable 最小契约**  
同时更新 `dimensions/__init__.py`，让 D13 有正式模块出口，并彻底避免 D11 路径以隐式 export 方式回流。
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/dimensions/d13_commodity_special.py src/finance_data_collector/dimensions/__init__.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/explain.py tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py
git commit -m "feat: rebuild D12 and formalize D13 builder"
```

### Task 9：重建 D10 与 D7（保留组剩余两维）

**Files：**
- Modify: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Modify: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Create: `tests/dimensions/test_d10_research_digest.py`
- Create: `tests/dimensions/test_d7_market_structure.py`
- Create: `tests/runtime/test_live_fetch_d10.py`
- Create: `tests/runtime/test_live_fetch_d7.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1：写失败测试，锁 D10/D7 的 route truth、freshness、honest degradation**
- [ ] **Step 2：跑 targeted tests，看它 fail**
- [ ] **Step 3：重建 D10/D7**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild retained D10 and D7 dimensions"
```

### Task 10：重建结构化骨架批次（D1-D6）

- [ ] **Step 1：为 D1-D6 各写失败测试，拒绝 fake-complete，要求 real/fresh/correct 或 honest degrade**
- [ ] **Step 2：跑 targeted tests，看它 fail**
- [ ] **Step 3：按 V3 重建 D1-D6**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

Run: `pytest tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

### Task 11：重建上下文/摘要批次（D8-D9）

- [ ] **Step 1：写失败测试，锁 D8 breadth ownership 与 D9 digest/source truth**
- [ ] **Step 2：跑 targeted tests，看它 fail**
- [ ] **Step 3：重建 D8/D9**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

Run: `pytest tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

### Task 12：重建条件/特殊批次（D13-D15）

- [ ] **Step 1：写失败测试，锁 D13 scope truth、D14 benchmark route、D15 applicability**
- [ ] **Step 2：跑 targeted tests，看它 fail**
- [ ] **Step 3：重建 D13/D14/D15**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

Run: `pytest tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

### Task 13：校准共享 provider registry 与 governance truth

**Files：**
- Modify: `src/finance_data_collector/providers/registry.py`
- Modify: `src/finance_data_collector/providers/governance.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/providers/test_governance.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-acceptance-checklist.md`

- [ ] **Step 1：写失败测试，锁共享 route ownership / attempt evidence / runtime-state derivation**
- [ ] **Step 2：跑 targeted tests，看它 fail**  
Run: `pytest tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`
- [ ] **Step 3：重建 registry/governance truth 逻辑**  
把共享 route 归属、provider-attempt evidence、runtime-state derivation、freshness/provenance handling 收回到重建后的统一真相。
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/providers/registry.py src/finance_data_collector/providers/governance.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/live_fetch.py tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md
git commit -m "feat: realign provider registry and governance truth"
```

### Task 14：重建 runtime consumer chain / handoff truth / CLI messaging

**Files：**
- Modify: `runtime/orchestrator.py` `runtime/handoff.py` `runtime/shared_snapshot.py` `runtime/rule_packet.py` `runtime/readers.py` `runtime/explain.py` `cli.py`
- Modify: `models/shared_snapshot.py` `models/rule_packet.py` `models/artifact_index.py`
- Modify: runtime/model/cli 对应 tests

- [ ] **Step 1：写失败测试，锁 provenance、freshness surfacing、handoff truth**
- [ ] **Step 2：跑 targeted tests，看它 fail**
- [ ] **Step 3：重建 runtime/handoff/CLI surface**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

Run: `pytest tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py -v`

### Task 15：跑全量验收，回填 audit pack，并冻结本轮重建

**Files：**
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`（仅在需要互链时）

- [ ] **Step 1：跑 focused non-network suite**  
Run: `pytest tests/dimensions tests/runtime tests/providers tests/models tests/cli -v`
- [ ] **Step 2：跑 external-truth suite**  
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

- D11 已在 audit pack 中被明确标为 delete-only，并且不再出现在 runtime truth；
- acceptance checklist 已把 freshness 按维度族写成具体门槛；
- route-proof matrix 已记录所有冻结 route 及任何例外审批；
- 每个维度都有 dedicated ownership test file；
- 不允许通过发明数据满足 shape 或 demo 预期。

## Ready-for-execution 口径

Plan complete and saved to `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`. Ready to execute.