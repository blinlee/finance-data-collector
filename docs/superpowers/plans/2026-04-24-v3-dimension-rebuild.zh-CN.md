# V3 维度重建实施计划

> **给 agentic workers：** 必须使用 `superpowers:subagent-driven-development`（若可用 subagent）或 `superpowers:executing-plans` 执行本计划。步骤统一使用 checkbox（`- [ ]`）追踪。

**Goal：** 以 V3 冻结维度契约为唯一准绳，重建 `finance-data-collector`；移除污染性 / 伪完整行为，把 D11 移出本轮，并恢复 route 正确、数据真实、新鲜、表达诚实的 runtime 输出。

**Architecture：** 工作分六层推进：Phase 0 审计、D11 删除、delete-and-rebuild 组的 Phase-1 排毒、逐维重建、共享治理 / runtime 真相链收口、最终验收。所有保留/重建维度都要有独立 ownership test；所有 delete-and-rebuild 维度都必须先证明旧实现表面被清掉，再允许新 builder 通过。

**Tech Stack：** Python 3、pytest、现有 `finance_data_collector` runtime/provider/model 层、V3 冻结文档、仓库内现有公开数据接入（`akshare`、Tencent/Eastmoney public routes、Jin10、FRED、yfinance、governance helpers）、git。

## 执行铁律

这份 plan 继承一条不可谈判的总法：

> `docs/finance-data-collector-final-freeze-V3.md` 是实现与最终验收的唯一默认真相。

除非实现过程中拿出了可复核的明确证据，证明 V3 在某个具体点上写错、失效或现实不可行，否则执行者必须严格服从 V3。

这份 plan 也必须显式防御这个仓库过去的常见失败模式：

- 用假数据把 tests 糊绿；
- 用 placeholder 假装完整；
- 发明并不存在的 library / route / provider 假设；
- spec 写得太松，导致执行时可以偷换语义；
- tests 只验大 shape，不验真实 truth。

因此，下面每个主要 task，默认都带着这 5 条执行要求：

1. 字段级 truth；
2. route 级 truth；
3. provenance 诚实；
4. 反假验收；
5. 偏离必须有证据。

这里的“route 级 truth”，也包含 V3 已经明确冻结的 library / module / function-chain truth。执行者不能为了更容易把测试跑绿，就静默替换成 ad-hoc scraping、拍脑袋库、或更方便但未冻结的 unofficial path。

“tests 通过”是必要条件，但绝不是充分条件。

## V3 schema 细节必须落在哪

V3 冻结文档里的 schema 细节粒度并不统一，这些细节不能漂浮在执行资产之外。

它们必须同时落在三层：

1. **V3 frozen design**：继续作为最终字段矩阵与语义的最高权威；
2. **Spec**：负责写清 schema ownership、artifact placement、route obedience、sidecar 边界与 deviation 规则；
3. **Plan**：负责把 schema truth 翻译成 task-level execution gates，避免执行者用“维度基本可用”这种模糊话术交差。

具体说：

- 仓库级的 schema / contract 总法，应该写在 spec；
- 每个维度在执行层必须满足什么，应该写进 plan；
- digest-first 维度，plan 里也必须显式点名 sidecar / index / schema 责任；
- JSON-main 维度，plan 里也必须明确要求 field-family 级验收，而不是只看 artifact 存不存在。

执行者不得把 V3 的详细 schema，当成“实现时自己再去随缘读”的可选材料。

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

## 全局执行纪律（适用于每个 task）

**动代码前必须读的冻结资产：**
- `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
- `docs/finance-data-collector-final-freeze-V3.md`
- 当前 task 对应的 `docs/audit/2026-04-24-v3-route-proof-matrix.md`、`docs/audit/2026-04-24-v3-deletion-matrix.md`、`docs/audit/2026-04-24-v3-acceptance-checklist.md` 条目

**每个 task 都必须遵守的硬规则：**
- 以 V3 为唯一默认真相。当前 code/tests 与 V3 冲突时，默认是 code/tests 错，不是 V3 错。
- frozen route 具有约束力。**禁止**静默换到邻近 route family、方便的 wrapper、Tencent/Eastmoney 替代链，或仅凭本地 heuristic 拼出来的“近似实现”。
- 如果 frozen route / field 真做不出来，必须停下并补显式 evidence packet；不能在代码里私下 improvising 一个“差不多”的实现。
- frozen 字段名与 nesting 必须逐字遵守。tests 给 drifted field / drifted shape 发绿灯，不算成功。
- tests 必须证明 route truth、schema truth、freshness、honest partial/missing；不能只证明 payload 看起来像真的。
- partial 只在诚实表达时才可接受；“partial but acceptable” 不等于 “rebuild complete”。
- delete-and-rebuild task 要连 polluted runtime / consumer compatibility 一起删；除非 spec 明确允许，否则不要靠 legacy helper/backfill 保住旧 truth。

---

### Task 1：建立 Phase 0 审计包与固定模板

**Files：**
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`（仅在需要互链时）

**必读 / 绑定上下文：**
- spec 的第 5、6、10、11、12 节
- V3 里全部 17 个维度的 rows / field matrix
- 这份 audit pack 不是模板占位，而是后续所有 task 不能靠猜来补 spec 约束的正式控制资产。

**本 task 产物必须显式容纳：**
- 每维度的 route-proof 栏位；
- 每维度的 freshness gate；
- 每维度的 schema/field 验收钩子；
- 后续若 frozen requirement 无法实现时要落的 evidence-packet 栏位。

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

**必读 / 绑定上下文：**
- V3 中 D7 / D10 / D12 / D16 / D17 的 rows / field matrix
- spec 第 4.1、7、9、11、12 节

**审计输出必须逐维写清：**
- frozen route family 与批准 fallback 链；
- 必须保留/重建的 frozen field families；
- 当前哪些 helper/tests 可留、哪些是污染源；
- 后续实现要怎样证明 route-correct / schema-correct / fresh / honest 才算过关。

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

**必读 / 绑定上下文：**
- spec 第 4.2、6、8、9、10、11 节
- V3 中 D1/D2/D3/D4/D5/D6/D8/D9/D13/D14/D15 的 rows / field matrix

**这份审计只有在逐维写清以下内容时才算完成：**
- 要删的 exact polluted surfaces；
- 后续 rebuild 必须 obey 的 frozen route / field obligations；
- 必须一起清掉的 legacy runtime / consumer branches；
- 重建前已能看到的 schema drift / route drift 现状。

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

**必读 / 绑定上下文：**
- spec 第 4.3、6.1-6.3、10、11、12 节
- audit pack 中 D11 的条目

**这里的“删除完成”必须同时满足：**
- D11 不再存在于 runnable code、route registry、runtime vocabulary、CLI messaging、tests；
- 没有残留 compatibility branch 把 D11 当 latent/live dimension 留着；
- 后续 task 不需要再猜 D11 是否仍在 scope。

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

**必读 / 绑定上下文：**
- spec 第 9.2-9.3、11.7-11.10 节
- acceptance checklist 中对应维度的 rows

**这些新测试文件不是纯文件移动，后续必须能承载：**
- frozen schema / field names 的精确断言；
- route/source truth 断言；
- anti-fake 行为断言；
- honest partial/missing/not-applicable 断言；
- 旧表面已被删除的断言。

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

**必读 / 绑定上下文：**
- spec 第 6、8、9.1-9.3、10、11 节
- deletion matrix 与 route-proof matrix 里 delete-group 的条目

**排毒完成不只意味着删 builder，还必须连带清掉：**
- shared registry/governance 里错误的 future route defaults；
- runtime/rule-packet/orchestrator 中继续制度化旧 schema 的 consumer truth 分支；
- 会让后续 rebuild 看起来绿，但其实没 obey V3 的 compatibility helper。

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

**必读 / 绑定上下文：**
- V3 与 rebuild spec 里 D16 的 sections
- frozen Jin10 主链与 search-backed evidence leg 要求
- audit pack 中 D16 的 acceptance / route-proof 条目

**实现必须显式证明：**
- Jin10 路由本身的 route truth；
- search-backed evidence chain 是已实现还是有 evidence packet 才能偏离；
- `affected_markets`、event metadata 等字段是真实推导，不是硬编码 universal 值；
- `date` 等 frozen fields、coverage/freshness 语义、honest partial 行为都被 tests 卡住。

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact legacy surfaces / retained assumptions that must not survive。

不要凭记忆或当前 retained code/tests 重述 D16。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

- [ ] **Step 1：写失败测试，锁 D16 的 route truth / coverage / freshness**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

- [ ] **Step 3：重建 D16 fetch + builder 逻辑**
- [ ] **Step 3A：把冻结要求里的 search-backed evidence route 显式落到 provider/live_fetch 归属上，不能继续靠隐式 helper 糊过去**
- [ ] **Step 3B：证明每个必需 V3 contract 字段要么被真实填充、要么 honest partial、要么有 evidence-backed missing 理由**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D16 external context"
```

### Task 8：重建 D17 global regime factor board

**必读 / 绑定上下文：**
- V3 / rebuild spec / route-proof matrix 中 D17 的 block-family 要求
- frozen block families：indices / futures / vol / FX / rates / commodities / ETF flows / relative-value legs

**实现必须显式证明：**
- block coverage 与 unresolved-items 是诚实的；
- provider-direct vs local-derived 边界有披露；
- regime 输入是真实/新鲜的，而不是 representative approximation；
- 不存在“保住 shape 但隐藏 route/source drift”的静默 fallback。

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact legacy surfaces / retained assumptions that must not survive。

不要凭记忆或当前 retained code/tests 重述 D17。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

- [ ] **Step 1：写失败测试，锁 block_coverage / unresolved / freshness / local-derived disclosure**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py -v`

- [ ] **Step 3：重建 D17 provider aggregation + builder semantics**
- [ ] **Step 3A：逐腿强制覆盖 V3 要求的 `equity_indices[]`、`index_futures[]`、`volatility[]`、`fx[]`、`rates[]`、`commodities[]`、`etf_flows[]`、`relative_value_factors[]`，不能只做顶层 artifact 存在性**
- [ ] **Step 3B：把 volatility / FX / rates / relative-value 这几条腿的 route-proof 证据补进 audit matrix**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/global_regime.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/rule_packet.py tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D17 factor board"
```

### Task 9：重建 D12 event rule metadata

**必读 / 绑定上下文：**
- V3 / rebuild spec 中 D12 的 sections
- artifact contract 与 acceptance checklist 中 rule/metadata family 的 obligations

**实现必须显式证明：**
- 哪些 rule/metadata families 已覆盖，哪些因为证据不足而 blocked；
- 缺失 family 被 honest 地表达成 partial/unavailable，而不是静默丢掉；
- tests 不会把“partial but acceptable”直接当成“rebuild complete”。

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact legacy surfaces / retained assumptions that must not survive。

不要凭记忆或当前 retained code/tests 重述 D12。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**必读 / 绑定上下文：**
- V3 / rebuild spec 中 D7 的 sections
- route-proof matrix 里 D7 的 HK applicability / southbound / structure-metadata 要求

**实现必须显式证明：**
- HK targets 不能在 frozen D7 仍要求 southbound leg 时被整体判成 `not_applicable`；
- `seat_or_structure_meta`（或等价 frozen field family）必须由真正结构元数据 route 支撑，不能用龙虎榜席位 stats 伪装；
- route truth、freshness、honest degradation 都被 tests 卡住。

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact legacy surfaces / retained assumptions that must not survive。

不要凭记忆或当前 retained code/tests 重述 D7。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**必读 / 绑定上下文：**
- V3 / rebuild spec 中 D10 的 sections
- route-proof matrix 里 frozen research/report/rating/revision 路线

**实现必须显式证明：**
- `stock_research_report_em` 主腿 + 需要的 report-list / rating-action family 已真正落地，或有 evidence-backed 偏离说明；
- heuristic 只能作为 local-derived enrichment，不能代替 route truth；
- 就算 payload 看起来 plausibility 很高，只要 route proof 缺失，tests 也必须 fail。

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact legacy surfaces / retained assumptions that must not survive。

不要凭记忆或当前 retained code/tests 重述 D10。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

- [ ] **Step 1：写失败测试，锁 D10 route truth / freshness / honest degradation**
- [ ] **Step 2：跑 targeted tests，看它 fail**

Run: `pytest tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

- [ ] **Step 3：仅用冻结研究/预测/评级源重建 D10**
- [ ] **Step 3A：把冻结要求里的 multi-search / research search-backed 路线显式实现并验证，不能让 route ownership 继续停留在 implied 状态**
- [ ] **Step 3B：证明 digest-main + sidecar schema 责任与 V3 完全一致，而不是塌成模糊 markdown 输出**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D10 research digest"
```

### Task 12：重建 D1 quote snapshot

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D1 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D1 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆重述整个维度。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D2 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D2 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain 与 approved fallback semantics；
- exact required field names / nesting；
- exact provenance / freshness / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D2。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D3 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D3 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D3。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D4 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D4 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D4。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D5 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D5 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D5。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D6 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D6 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D6。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D8 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D8 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D8。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D9 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D9 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D9。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

- [ ] **Step 1：写失败测试，锁 D9 route/source truth / old-surface removal**
- [ ] **Step 2：跑 targeted tests，看它 fail**
Run: `pytest tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`
- [ ] **Step 3：在排毒后的基线上重建 D9**
- [ ] **Step 3A：把冻结要求里的 news-search / search-backed route 显式实现并验证，不能继续用 public-only shortcut 冒充完成**
- [ ] **Step 4：重跑 targeted tests，应 PASS**
- [ ] **Step 5：Commit**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D9 news digest"
```

### Task 20：重建 D13 commodity-special

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D13 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D13 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen applicability / boundary semantics；
- exact required field names / nesting；
- exact honest `not_applicable` / `applicability_context` expectations for current scope；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D13。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D14 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D14 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact applicability / freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D14。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**编码前必须读：**
- `docs/finance-data-collector-final-freeze-V3.md` 中 D15 的 sections / field matrix
- `docs/audit/2026-04-24-v3-route-proof-matrix.md` 与 `docs/audit/2026-04-24-v3-acceptance-checklist.md` 中 D15 条目

**写生产代码前，必须先从 V3 原文抽到失败测试和 task notes 里的内容：**
- exact frozen route / function chain；
- exact required field names / nesting；
- exact applicability / freshness / provenance / honest-partial expectations；
- exact old surfaces that must disappear from consumer/runtime truth。

不要凭记忆或当前代码重述 D15。只要 V3 与当前 code/tests 冲突，就让 tests 站在 V3 一边，并把 code/tests 视为错误，除非 evidence packet 明确批准偏离。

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

**必读 / 绑定上下文：**
- rebuild spec 中 provider/governance 相关章节
- 在 Task 1-22 完成后，完整的 route-proof matrix 与 acceptance checklist

**这一 task 的目标是让共享真相服从已经冻结好的逐维事实：**
- shared registry/governance 不能再私自发明与 V3 或审计结论冲突的 future defaults；
- provider attempts / route disclosure / runtime-state derivation 必须暴露真实执行链；
- 如果共享真相层继续把 legacy semantics 保活，tests 必须 fail。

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

**必读 / 绑定上下文：**
- rebuild spec 中 runtime/consumer 相关章节
- 已完成的 acceptance checklist / route-proof matrix
- Task 7-23 已经建立的逐维真相

**这一 task 不能把 legacy truth 从 consumer 面偷偷带回来：**
- runtime / handoff / CLI / model surfaces 必须暴露 rebuilt V3 semantics，而不是旧 compatibility names / 旧 consumer expectations；
- provenance / freshness / honest-partial state 必须一路穿透到下游 handoff surfaces；
- 如果 legacy consumer fields 静默 backfill 覆盖 rebuilt truth，tests 必须 fail。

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

**必读 / 绑定上下文：**
- rebuild spec 中 success conditions 与 hard acceptance criteria
- 在全部实现 task 完成后更新过的 audit pack

**最终验收要证明的是仓库真相，不是单纯 tests 变绿：**
- 每个 retained / rebuilt 维度都对其声明 scope 做到 route-correct、real、fresh、correct、honest；
- 每个 exception / partial case 都有显式 audit evidence；
- production surfaces 里不存在 fake-complete / pseudo-live / representative-fixture 残留；
- audit pack 写的是最终事实，而不是过时计划期假设。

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