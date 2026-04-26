# 2026-04-24 V3 Deletion Matrix

- Date: 2026-04-24
- Project: `finance-data-collector`
- Doc type: deletion / retention decision matrix for the V3 rebuild
- Status: Task 2 findings present; continue maintaining during Task 3+
- Authority chain:
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`

---

## 1. 使用原则

1. 先问“这块资产会不会继续教错后人”，再问“能不能省点改动”。
2. 命中删除触发条件时，默认删，不做温柔 patch。
3. “可保留”不等于“整块保留”；只要 helper、tests、runtime adapter 继续传播错误 contract，就要拆开判。
4. 所有保留项都必须同时满足：V3 对齐、route 可追溯、不会继续污染 runtime / tests。

---

## 2. 维度处置矩阵

| 范围 | 当前周期默认动作 | 直接删除触发条件 | 仅可保留的前提 | 伴随改写 / 删除范围 |
|---|---|---|---|---|
| D1 | delete-and-rebuild | 快照字段与 V3 结构不一致；把旧缓存或 fixture 冒充实时；runtime 继续消费旧 shape | 只保留可证明与 V3 字段族和 route 完全一致的最小证据片段 | `dimensions/d1_*`、D1 tests、`runtime/live_fetch.py`、`runtime/orchestrator.py` |
| D2 | delete-and-rebuild | 历史窗口 / 分时窗口混写；窗口元数据缺失；用本地重采样假装 provider 分时 | 仅可保留与 `recent_bars` / `intraday_window` 冻结结构一致的无污染辅助逻辑 | `dimensions/d2_*`、D2 tests、runtime 相关分支 |
| D3 | delete-and-rebuild | 发行人画像、财务、披露元数据混成杂项桶；报告期口径漂移 | 仅保留可逐项回链的字段映射片段 | `dimensions/d3_*`、provider adapter、D3 tests |
| D4 | delete-and-rebuild | 估值与财务比率来源不清；本地比率未申报；TTM / 静态 / 报告期混写 | 仅保留经核证的字段映射和无污染计算工具 | `dimensions/d4_*`、provider adapter、D4 tests |
| D5 | delete-and-rebuild | 行业 / 板块 / 概念边界混乱；主板块选择逻辑误导后续实现 | 仅保留明确区分 classification family 的安全映射 | `dimensions/d5_*`、provider adapter、D5 tests |
| D6 | delete-and-rebuild | 资金流窗口与净流入层级对不上；总量字段掩盖分层缺失 | 仅保留已核证窗口映射和无污染数值换算 | `dimensions/d6_*`、provider adapter、D6 tests |
| D7 | retain-and-rebuild | 任一结构族伪装成普通资金流或 route 不可追；旧 helper 洗掉适用性与披露日期 | 只保留与北向/南向/两融/龙虎榜/股东/质押/结构元数据边界一致的片段 | `dimensions/d7_*`、runtime 分支、route truth tests |
| D8 | delete-and-rebuild | 热度榜与广度统计混淆；单榜单截图式输出冒充全市场情绪 | 仅保留可证明字段边界与观察日语义的逻辑 | `dimensions/d8_*`、provider adapter、D8 tests |
| D9 | delete-and-rebuild | digest-first 维度被 JSON sidecar 反客为主；摘要无原始条目证据 | 仅保留能证明 Markdown 主腿与条目回链的安全片段 | `dimensions/d9_*`、orchestrator locator、digest tests |
| D10 | retain-and-rebuild | 研报、评级、预测字段混成新闻列表；旧 digest 缺失 forecast / revision 边界 | 只保留可证明与冻结研究链一致的条目/sidecar 结构 | `dimensions/d10_*`、runtime 分支、D10 tests |
| D11 | delete-only | Concrete D11 residues still exist in the dedicated builder, orchestrator matrices/build path/shared-snapshot projection, registry default-mainline vocabulary, grouped/runtime/provider/e2e/CLI tests, and operator-facing reference docs | 本周期不保留任何可运行 D11 实现；仅保留未来独立设计所需的冻结语义文档引用 | `src/finance_data_collector/dimensions/d11_sentiment_digest.py`、`runtime/orchestrator.py`、`providers/registry.py`、`models/shared_snapshot.py`、`tests/dimensions/test_d9_d11_digest_family.py`、`tests/runtime/test_orchestrator.py`、`tests/providers/test_runtime_routes.py`、`tests/e2e/test_representative_targets.py`、`tests/cli/test_cli_smoke.py`、`references/quickstart.md`、`references/known-limitations.md` |
| D12 | retain-and-rebuild | 事件与制度元数据退化成杂项桶；普通新闻混入；适用性语义不清 | 只保留动作、日历、制度三族边界清楚且 route 可追的片段 | `dimensions/d12_*`、runtime 分支、D12 tests |
| D13 | delete-and-rebuild | 当前 A 股 phase-1 之外仍输出伪商品 payload；`not_applicable` 语义丢失 | 仅保留 `applicability_context` 骨架和 scope registry | `dimensions/d13_*`、`dimensions/__init__.py`、runtime 分支、D13 tests |
| D14 | delete-and-rebuild | D14 与 D17 边界混淆；breadth 原始 schema 重新灌回 D14；registry 常量被当 live 字段 | 仅保留 benchmark registry 与 provider adapter 的安全接口 | `dimensions/d14_*`、provider adapter、runtime 分支、D14 tests |
| D15 | delete-and-rebuild | 条件性判断缺失；无映射时仍输出 payload；正股数据冒充转债数据 | 仅保留映射判定与安全 canonical mapping 片段 | `dimensions/d15_*`、provider adapter、runtime 分支、D15 tests |
| D16 | retain-and-rebuild | sidecar 继续夺走主 artifact；宏观条目无法回链 Jin10 主链；coverage 乐观漂移 | 只保留 Markdown 主腿、sidecar 索引结构、Jin10 主链对齐逻辑 | `dimensions/d16_*`、`providers/jin10.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D16 tests |
| D17 | retain-and-rebuild | global board 只剩 spot 值却宣称 full；gated provider 被洗平；honesty layer 丢失 | 只保留可证明 block coverage / governance / unresolved 语义的聚合骨架 | `dimensions/d17_*`、`providers/global_regime.py`、runtime 分支、D17 tests |

---

## 3. 共享层 companion rewrite matrix

| 共享面 | 默认动作 | 直接删除 / 重写触发条件 | 仅可保留的前提 |
|---|---|---|---|
| `providers/registry.py` | selective rewrite | 默认 provider 栈与冻结设计冲突；D11 仍被注册；gated provider 语义被抹平 | 仅保留与冻结 provider stack 一致的映射 |
| `providers/governance.py` | selective rewrite | attempted / gated / unavailable 语义不足；runtime 无法看见真实 provider 状态 | 仅保留能诚实暴露治理状态的逻辑 |
| `runtime/live_fetch.py` | rewrite where polluted | fixture / placeholder / pseudo-live fallback 仍能走到生产路径 | 仅保留真实抓取主链和干净窗口装配逻辑 |
| `runtime/orchestrator.py` | rewrite where polluted | 继续固化旧 locator、旧 packet、旧 dimension state 口径 | 仅保留与冻结 artifact ownership 一致的拼装逻辑 |
| `runtime/explain.py` / `runtime/handoff.py` | selective rewrite | partial / gated / unresolved 被乐观摘要洗平 | 仅保留诚实 surfacing 逻辑 |
| `runtime/shared_snapshot.py` / `runtime/rule_packet.py` / `models/*` | selective rewrite | 共享对象继续承载旧兼容字段且与冻结 contract 漂移 | 仅保留最小 identity、必要 provenance 和冻结 contract 字段 |
| `cli.py` | selective rewrite | CLI 仍暴露 D11 或把假完成文案当成功口径 | 仅保留与当前周期 scope 一致的命令/文案 |
| `tests/dimensions/*` | delete then rebuild by ownership | grouped family tests 或旧断言继续替污染实现背书 | 仅保留与单维 ownership、route truth、honest failure 一致的测试 |
| `tests/runtime/*` / `tests/providers/*` / `tests/e2e/*` / `tests/cli/*` | selective rewrite | 仍验证旧 contract；与最终 run truth 冲突；无法拦截 fake-complete | 仅保留能反映冻结 truth 的 guardrails |

### D11 concrete deletion inventory (Task 3 output)

| Surface | Delete in Task 4 | Companion rewrite required | Adjacent contamination to track |
|---|---|---|---|
| `src/finance_data_collector/dimensions/d11_sentiment_digest.py` | Delete the whole module, including `derive_d11_runtime_payload_from_research_entries()` and `build_d11()` | Remove or split `tests/dimensions/test_d9_d11_digest_family.py` so D9/D10 ownership survives without D11 | D10 currently feeds this module; leaving the helper behind would preserve a shadow D11 path |
| `src/finance_data_collector/runtime/orchestrator.py` | Delete D11 imports, `_DELIVERY_MATRIX` / `_APPLICABILITY_MATRIX` entries, `_DIGEST_DIMENSIONS` membership, the D10→D11 build block, `news_or_sentiment.sentiment_digest`, and D11 participation in dataset coverage | Rewrite runtime/shared-snapshot expectations and artifact-count assumptions in affected tests/docs | This file is the main truth-chain contaminant: if any D11 branch remains here, handoff/snapshot/status surfaces will keep reporting D11 |
| `src/finance_data_collector/providers/registry.py` | Remove D11 from `_DEFAULT_MAINLINE_DIMENSIONS` so route planning no longer falls back to the default `akshare` mainline route | Rewrite provider-route tests that still expect D11 to resolve as a mainline dimension | D11 vocabulary survives even without explicit provider mapping because the registry currently grants it generic mainline status |
| `src/finance_data_collector/models/shared_snapshot.py` + orchestrator snapshot projection | Keep the model only if it no longer receives a D11 section; delete the D11 projection from runtime output, not the whole model | Rewrite shared-snapshot/runtime expectations around `news_or_sentiment` coverage semantics after D11 removal | `runtime/explain.py`, `runtime/handoff.py`, and `runtime/rule_packet.py` do not need direct D11 string edits, but they consume the records/snapshot emitted here |
| `tests/runtime/test_orchestrator.py`, `tests/providers/test_runtime_routes.py`, `tests/e2e/test_representative_targets.py` | Delete D11-specific assertions and route/status expectations | Replace them with post-D11 scope truth, especially around non-equity `not_attempted_yet` sets and runtime available-dimension sets | These tests currently defend D11 as both live and applicable across target classes |
| `tests/cli/test_cli_smoke.py`, `references/quickstart.md`, `references/known-limitations.md` | Delete D11 live-runtime claims and any artifact-count wording that depends on D11 remaining in the indexed set | Rewrite operator docs so the CLI story reflects the post-D11 scope instead of the pre-removal runtime | CLI command code is currently neutral, but the tested operator collateral still tells users D11 is restored/provider-backed |

---

## 4. Phase 0 结论出口

后续 Task 2 / Task 3 在补证据时，必须至少形成四类结论：

1. 哪些资产可继续保留；
2. 哪些资产只能 retain responsibility but delete code skeleton；
3. 哪些资产直接删除；
4. 哪些 runtime / tests 是必须伴随改写面。

这四类结论都必须回填到本矩阵，不得只在聊天里口头说明。

---

## 5. Task 2 retained-group sharpening (delete vs retain, current code)

| Scope | Safe to retain now | Must still be rebuilt / deleted despite retain-group classification | Shared runtime/test implication |
|---|---|---|---|
| D7 | Keep the real fetch helpers for northbound, margin, dragon-tiger, shareholder changes, and pledge in `runtime/live_fetch.py` as evidence-bearing assets | Rebuild the dimension contract in `dimensions/d7_market_structure.py`; add frozen `southbound`; remove zero-valued pledge fallbacks; delete the current mixed-use `seat_or_structure_meta` skeleton | `runtime/live_fetch.py` and `tests/providers/test_runtime_routes.py` must prove southbound absence and honest partial coverage instead of block-count optimism |
| D10 | Keep the digest writer/sidecar skeleton in `dimensions/d10_research_digest.py` and the `stock_research_report_em` entry fetcher | Delete the current forecast packing into generic `derived_metrics`; rebuild target-price / EPS / revision fields and digest meta families; remove D10→D11 coupling as an accepted runtime pattern | `runtime/orchestrator.py` and retained-dimension tests must stop treating D11 derivation from D10 as acceptable collateral behavior |
| D12 | Keep the earnings-calendar normalizer and the verified dividend/bonus action mapper | Rebuild buybacks, unlocks, other-corporate-actions, and true trading-rule subtrees; delete the current idea that any populated subset is enough for `AVAILABLE`; explicitly remove empty-placeholder contract surfaces such as `contract_specs`, `rolling_schedule`, and `delivery_rules` from any appearance of A-share completeness | `runtime/live_fetch.py`, `runtime/orchestrator.py`, and D12 tests need block-by-block coverage expectations rather than whole-dimension optimism |
| D16 | Keep the Jin10 public collectors, digest-first builder, and `section_coverage` honesty logic | Rebuild missing digest meta families, enrichment/evidence-chain breadth, and the hard-coded affected-market behavior where it overstates scope | D16 tests should preserve honest section-level partial states while rejecting missing frozen meta families |
| D17 | Keep `providers/global_regime.py`, `build_d17()`, the block-coverage logic, unresolved-items registry, and provider-governance surfacing | Rebuild equity-source precedence disclosure and fallback surfacing; do not delete the honesty layer while tightening route-truth semantics | Shared runtime/provider tests must verify primary-vs-fallback ownership instead of only shape presence |
| `runtime/live_fetch.py` (retained-group surfaces) | Keep the live route collectors that already expose real upstream evidence for D7/D10/D12/D16/D17 | Delete retained-group fake-complete patterns: zero-valued fallback payloads, block-count coverage shortcuts, and field packing that hides provider-direct vs local-derived boundaries | Companion rewrite is mandatory because the retained-group truth chain currently lives here |
| `runtime/orchestrator.py` (retained-group wiring) | Keep the basic one-dimension-one-builder orchestration flow | Rebuild retained-group applicability and dimension coupling: D10 still feeds D11, and retained builders are still invoked in ways that blur gated vs source-gap vs not-applicable truth | Route-truth/runtime tests must be rewritten alongside retained-dimension rebuilds; the current orchestrator cannot be accepted as a stable retainable surface |
