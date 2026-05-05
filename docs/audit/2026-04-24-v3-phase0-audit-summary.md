# 2026-04-24 V3 Phase 0 Audit Summary

- Date: 2026-04-24
- Project: `finance-data-collector`
- Doc type: Phase 0 audit control sheet / dimension-by-dimension review pack
- Status: Task 2 findings present; continue maintaining during Task 3+
- Authority chain:
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
  - `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`

---

## 1. 这份文档解决什么问题

它不是执行结果汇总，而是 **Phase 0 的固定审计收口板**。

它先把 17 维和共享层按冻结口径排好：

- 当前周期是 retain-and-rebuild、delete-and-rebuild，还是 delete-only；
- 每个维度真正要检查的是哪些字段族；
- 哪些行为属于假完成；
- 哪些 runtime / test 伴随面必须一起改。

后续 Task 2 / Task 3 只是在这份板子上补证据、写结论，不再临场发明审计口径。

---

## 2. 当前周期处置总览

### 2.1 retain-and-rebuild

- D7
- D10
- D12
- D16
- D17

### 2.2 delete-and-rebuild

- D1
- D2
- D3
- D4
- D5
- D6
- D8
- D9
- D13
- D14
- D15

### 2.3 delete-only in this cycle

- D11

---

## 3. 17 维审计总表

| 维度 | 冻结语义 / 主形态 | 当前周期处置 | 字段族验收门 | 反造假检查 | 伴随改写范围 |
|---|---|---|---|---|---|
| D1 实时行情 / 快照 | 即时交易状态；JSON 主 | delete-and-rebuild | `quote` 单值快照、`order_book` 轻量盘口、`trading_status/meta` 时间与停复牌语义都要分别验；不得只验一个 `last_price` | 禁止把旧快照缓存冒充当前值；禁止本地拼五档盘口；禁止用推断状态代替 provider 明示状态 | `dimensions/d1_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D1 维度测试、e2e truth 测试 |
| D2 历史 K 线 / 分时 | 时间序列价格窗口；JSON 主 | delete-and-rebuild | `recent_bars` 窗口元数据、`recent_bars.bars[]` 日线字段、`intraday_window` 分时字段必须分开验；窗口频率/复权配置要诚实标注 | 禁止拿单日快照补历史窗口；禁止把本地重采样伪装成 provider 原生分钟线；禁止把旧日线样本当当前窗口 | `dimensions/d2_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D2 维度测试、e2e truth 测试 |
| D3 基本面 / 发行人信息 | 主体画像与核心财务轮廓；JSON 主 | delete-and-rebuild | `issuer_profile`、`core_financials`、`reporting_meta` 三族分别验；公司资料、财务数据、披露元数据不能混成一个“基础信息块” | 禁止用网页文案拼公司画像而不留来源；禁止把过期财报当最新期；禁止把本地映射字段伪装成 provider 原始字段 | `dimensions/d3_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D3 维度测试 |
| D4 估值 / 财务比率 | 估值、盈利、成长、现金流质量；JSON 主 | delete-and-rebuild | `valuation`、`profitability`、`growth`、`cashflow_quality` 四族分别验；估值口径与财务口径要分开写清报告期 | 禁止用单一路由假装覆盖全部比率；禁止把本地计算比率伪装成 provider 直出；禁止混淆 TTM / 静态 / 报告期口径 | `dimensions/d4_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D4 维度测试 |
| D5 行业 / 板块 / 概念 | 行业、板块、概念归属；JSON 主 | delete-and-rebuild | `industry`、`boards.memberships`、`comparative context` 需要分族验；分类体系、层级、主板块选择逻辑要单独证明 | 禁止把行业/概念/题材混成一个列表；禁止用本地优先级规则冒充 provider 原始归属；禁止丢掉 classification family | `dimensions/d5_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、D5 维度测试 |
| D6 资金流 | 个股与板块资金流；JSON 主 | delete-and-rebuild | `security_flow`、`sector_flow`、`large-order split` / `window meta` 分开验；窗口名是治理元数据，不等于 provider 字段 | 禁止只保留总净流入却宣称覆盖主力/超大/大/中/小单；禁止把本地合并 total 伪装成直出列；禁止拿单日值冒充多窗口 | `dimensions/d6_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、D6 维度测试 |
| D7 市场结构类 | 结构性参与者 / 制度信号；JSON 主 | retain-and-rebuild | `northbound`、`southbound`、`margin`、`dragon_tiger`、`shareholder_changes`、`pledge`、`seat_or_structure_meta` 七族分别验；保留责任，不保留旧骨架 | 禁止用资格推断替代成份股/持仓证明；禁止拿普通资金流伪装成结构信号；禁止把公告整理字段伪装成 provider 原始列 | `dimensions/d7_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、`tests/dimensions/test_d7_*`、`tests/providers/test_runtime_routes.py` |
| D8 市场情绪 / 热度 | 热度与市场广度；JSON 主 | delete-and-rebuild | `heat_rank`、`market_breadth`、`breadth governance meta` 分开验；个股热度、板块热度、广度统计不能互相代打 | 禁止把新闻情绪当市场广度；禁止把单个榜单截图结果写成全市场 breadth；禁止伪造 limit-up / new-high 统计 | `dimensions/d8_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、D8 维度测试 |
| D9 新闻 / 公告 / 事件 | 目标相关正式信息流；Markdown 主 / digest-first | delete-and-rebuild | `entries[]`、`source_breakdown`、`coverage / digest meta` 三族分别验；Markdown 主文必须保留主腿 | 禁止用 sidecar JSON 代替 digest 主文；禁止把模型概述冒充原始事件摘要；禁止失去 `event_time` / `evidence` 回链 | `dimensions/d9_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、digest 维度测试、e2e truth 测试 |
| D10 研报 / 评级 / 盈利预测 | 机构研究与预测；Markdown 主 / digest-first | retain-and-rebuild | `entries[]`、`forecast fields`、`revision / digest summary` 分开验；研究条目、目标价、EPS 预测和修正信号不能混写 | 禁止把新闻稿当研报；禁止把本地评分伪装成机构评级；禁止只保留标题列表却宣称已覆盖预测字段 | `dimensions/d10_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D10 维度测试、route truth 测试 |
| D11 社交 / 新闻情绪 | 社交讨论与情绪 digest；Markdown 主 / digest-first | delete-only | 本周期只验删除边界：必须逐文件证明 D11 仍存在于 builder、runtime vocabulary、shared snapshot、operator docs 与 tests；未来字段族仅作为后续独立设计参考保留为 `entries[]`、`source_breakdown`、`top_topics` | 禁止借“先保留壳子”继续留 runtime 分支；禁止把 D11 混进 D9/D16；禁止继续产生看似 live 的舆情 digest；禁止继续把 D10 研报代理包装成 D11 | `src/finance_data_collector/dimensions/d11_sentiment_digest.py`、`runtime/orchestrator.py`（`_DELIVERY_MATRIX` / `_APPLICABILITY_MATRIX` / `_DIGEST_DIMENSIONS` / D10→D11 build path / shared snapshot projection）、`providers/registry.py`、`models/shared_snapshot.py`、`tests/dimensions/test_d9_d11_digest_family.py`、`tests/runtime/test_orchestrator.py`、`tests/providers/test_runtime_routes.py`、`tests/e2e/test_representative_targets.py`、`tests/cli/test_cli_smoke.py`、`references/quickstart.md`、`references/known-limitations.md` |
| D12 事件与制度元数据 | 公司行动、披露日历、交易制度；JSON 主 | retain-and-rebuild | `actions / buybacks / share_unlocks`、`earnings_calendar`、`trading_rules` 三族分别验；制度元数据不能变成杂项桶 | 禁止把普通新闻塞进 D12；禁止把适用性判断伪装成 provider 原始字段；禁止把历史行动漏掉状态/日期语义 | `dimensions/d12_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、`runtime/explain.py`、D12 维度测试 |
| D13 商品专项 | 当前 A 股 phase-1 仅保留适用性上下文；JSON 主 | delete-and-rebuild | 仅验 `applicability_context`：`applicable`、`reason`、`expected_asset_types[]`、`current_target_asset_type`；不允许假装已有商品实体 payload | 禁止输出空壳商品数据集；禁止把“不适用”写成“缺失待补”；禁止让 D13 从 contract 中消失 | `dimensions/d13_*`、`dimensions/__init__.py`、`runtime/orchestrator.py`、D13 维度测试 |
| D14 市场内部指数 / 基准 / regime | 市场内部 benchmark 与风格观察；JSON 主 | delete-and-rebuild | `broad_market_benchmarks`、`style_benchmarks`、`internal_regime_observation` 三族分别验；breadth 原始 schema 不得重新并回 D14 | 禁止用 D17 全球板代替 D14；禁止把本地 regime 标签伪装成 provider 字段；禁止把 registry 常量写成 live 行情 | `dimensions/d14_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D14 维度测试 |
| D15 可转债联动 | 映射存在时的条件维度；JSON 主 | delete-and-rebuild | `mapping`、`convertible_snapshot`、`premium_metrics`、`linkage_summary` 四族分别验；先验适用性，再验 payload | 禁止在无映射时输出空对象冒充 partial；禁止把正股数据回填成转债快照；禁止伪造 premium 指标 | `dimensions/d15_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D15 维度测试 |
| D16 外部宏观 / 地缘 / 政策冲击 | 外部解释层；Markdown 主 / digest-first | retain-and-rebuild | `entries[]`、`source_breakdown`、`derived_metrics / section_coverage` 三族分别验；Markdown 主文与 sidecar 索引边界必须明确 | 禁止用 sidecar 抢主 artifact；禁止把 search hit 标题拼成宏观 digest；禁止把 holiday / policy / explainer coverage 伪装成 full | `dimensions/d16_*`、`providers/jin10.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D16 truth 测试 |
| D17 全球联动 / factor board | 全球 cross-asset 板；JSON 主 | retain-and-rebuild | `equity_indices`、`index_futures`、`volatility`、`fx`、`rates`、`commodities`、`etf_flows / relative_value_factors / derived_metrics`、`honesty layer` 八族分别验 | 禁止只拿 spot 值却宣称完成窗口字段；禁止把 gated provider 洗成 available；禁止丢失 `block_coverage` / `unresolved_items` / `provider_governance` | `dimensions/d17_*`、`providers/global_regime.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、`runtime/rule_packet.py`、D17 truth 测试 |

---

## 4. 共享层 Phase 0 审计面

| 共享面 | Phase 0 要回答的问题 | 默认动作 |
|---|---|---|
| `src/finance_data_collector/providers/` | 默认 provider 栈、治理策略、gated provider 是否和冻结口径一致 | 不一致即列入 companion rewrite |
| `runtime/live_fetch.py` | 是否仍存在 fixture / pseudo-live / fallback 冒充真数据 | 一经发现，优先删而不是补丁修修补补 |
| `runtime/orchestrator.py` | 是否把污染 contract 制度化；artifact locator 是否指向正确主产物 | 有漂移就进入重写名单 |
| `runtime/explain.py` / `runtime/handoff.py` | partial / missing / gated 是否能被看见 | 洗平真相即进入重写名单 |
| `runtime/shared_snapshot.py` / `runtime/rule_packet.py` / `models/*` | 合约字段、最小 identity、provenance 是否被保留 | 旧兼容壳常驻则进入重写名单 |
| `cli.py` | 用户看到的维度范围、状态文案、D11 排除是否正确 | 错误范围提示视为共享层污染 |
| `tests/dimensions` / `tests/runtime` / `tests/providers` / `tests/e2e` / `tests/cli` | 测试是否仍在给旧 contract 背书 | 不可信测试先删再重建 |

---

## 5. Phase 0 预期产出

审计完成时，这份文档应能支持四类正式结论：

1. retainable assets list
2. retain-and-rebuild assets list
3. direct deletion list
4. mandatory companion rewrite list

同时必须补齐：

- 每个维度的冻结字段族证据入口；
- 每个维度的反造假检查结果；
- 每个维度对 runtime / tests 的伴随改写要求；
- D11 删除边界的完整 inventory。

---

## 6. Task 2 retained-and-rebuild audit findings (current code, evidence-backed)

The findings below record the current retained-group code reality for D7 / D10 / D12 / D16 / D17 and should be maintained as the living audit layer for later rebuild tasks.

## D7

- **What is actually implemented now**
  - `src/finance_data_collector/dimensions/d7_market_structure.py::build_d7()` only projects six blocks: `northbound`, `margin`, `dragon_tiger`, `shareholder_changes`, `pledge`, and `seat_or_structure_meta`.
  - `src/finance_data_collector/runtime/live_fetch.py::fetch_a_share_d7_runtime_payload()` only fetches CN A-share equity data via `_fetch_a_share_northbound()`, `_fetch_a_share_margin()`, `_fetch_a_share_dragon_tiger()`, `_fetch_a_share_shareholder_changes()`, and `_fetch_a_share_pledge()`.
  - `seat_or_structure_meta` is currently filled from the dragon-tiger tuple payload, not from a dedicated free-float / top-shareholder / unlock route family.
- **Whether current routes match frozen route truth**
  - Partial match only. Northbound, margin, dragon-tiger, shareholder-change, and pledge families have real fetchers.
  - Frozen `southbound` is missing entirely from both the runtime payload and the builder contract.
  - Frozen structure metadata (free float, top shareholders, limited-share structure) is not implemented as its own route-backed subtree.
  - Applicability is inconsistent: `build_d7()` marks CN funds as applicable, but the live fetch path only supports CN A-share equities.
- **Fake-complete / polluted / stale / local-derived-boundary risks**
  - `_fetch_a_share_pledge()` emits zero-valued fallback payloads (`mx_data_empty_current_pledge_query`, `cross_source_empty_current_pledge_query`) when the current query is empty; this is a fake-complete risk because an empty observation becomes a synthetic zero state.
  - Coverage is derived from a populated-block count, so the absence of `southbound` is invisible to the current builder.
  - `seat_or_structure_meta` is polluted by mixed ownership: the name suggests structure metadata, but the runtime currently feeds mostly dragon-tiger seat metadata.
  - Freshness is only partially surfaced through ad hoc trade-date fields inside blocks; there is no retained-group proof that all structure blocks share the correct disclosure date semantics.
- **Retain / rebuild judgment**
  - **Partially reusable only.** Retain the real fetchers for northbound, margin, dragon-tiger, shareholder changes, and pledge as evidence-bearing assets.
  - Rebuild the dimension contract, add frozen `southbound`, split structure metadata away from dragon-tiger payloads, and remove zero-valued fake-complete fallbacks.

## D10

- **What is actually implemented now**
  - `src/finance_data_collector/dimensions/d10_research_digest.py::build_d10()` writes a Markdown digest plus JSON sidecar from a single `entries` list.
  - The normalized entry schema currently keeps `entry_id`, `title`, `source`, `date`, `institution`, `rating`, `rating_action`, `summary`, `evidence_refs`, and generic `derived_metrics`.
  - `src/finance_data_collector/runtime/live_fetch.py::_fetch_a_share_research_digest_entries()` only uses `ak.stock_research_report_em(symbol)` and converts yearly forecast values into generic `derived_metrics` keys such as `forecast_2025_profit` / `forecast_2026_pe`.
- **Whether current routes match frozen route truth**
  - Partial match only. The core entry list route (`stock_research_report_em`) is live and reusable.
  - Frozen forecast / target-price / revision truth is not implemented as first-class fields. There is no current route integration for the `reportapi.eastmoney.com/report/list` family that the frozen matrix uses for `target_price` and stable `rating_action` / revision evidence.
  - Frozen digest meta fields (`source_breakdown`, `top_topics`, `linked_d9_event_ids`, `coverage_window`) are absent from the current sidecar contract.
  - Only A-share equity gets live data; `runtime/orchestrator.py` still builds empty source-gap D10 artifacts for other applicable/gated classes instead of a dedicated retained-group gating surface.
- **Fake-complete / polluted / stale / local-derived-boundary risks**
  - Forecast payload is hidden inside generic `derived_metrics` instead of frozen entry fields, so local interpretation and provider-direct values are not cleanly separated.
  - `rating_action` is inferred heuristically from title/rating text, not proven from a dedicated provider field.
  - There is no explicit `coverage_window`; digest freshness is therefore implied by provider ordering rather than encoded truth.
  - `runtime/orchestrator.py` still derives D11 sentiment payload from D10 research entries, so D10 remains coupled to a delete-only dimension.
- **Retain / rebuild judgment**
  - **Partially reusable only.** Retain the digest-first artifact skeleton and the `stock_research_report_em` entry fetcher.
  - Rebuild the entry schema around frozen forecast fields, add digest meta families, and cut the D10→D11 coupling in runtime orchestration.

## D11

- **RED state proved before this update**
  - Before Task 3 was completed, the audit pack only said “delete D11” at a generic level.
  - It did **not** enumerate the concrete residual files now carrying D11 truth: the dedicated builder module, orchestrator matrices/build path, shared-snapshot projection, provider registry fallback, operator-facing CLI docs, or the specific ownership/runtime/provider/e2e/CLI tests that still assert D11 is alive.
- **What is actually implemented now**
  - `src/finance_data_collector/dimensions/d11_sentiment_digest.py` still owns a dedicated D11 artifact pair (`D11_sentiment_digest.md`, `D11_sentiment_scores.json`) and still exposes both `derive_d11_runtime_payload_from_research_entries()` and `build_d11()`.
  - The current runtime path is not an independent sentiment source family. `derive_d11_runtime_payload_from_research_entries()` derives a topic-first sentiment payload entirely from D10 retained research entries, so D11 is still materially coupled to D10.
  - `src/finance_data_collector/runtime/orchestrator.py` still imports/builds D11, keeps D11 in `_DELIVERY_MATRIX`, `_APPLICABILITY_MATRIX`, and `_DIGEST_DIMENSIONS`, projects D11 into `news_or_sentiment.sentiment_digest`, and counts D11 inside shared-snapshot dataset coverage.
  - `src/finance_data_collector/providers/registry.py` still keeps D11 inside `_DEFAULT_MAINLINE_DIMENSIONS`; because D11 has no explicit provider override, `resolve_runtime_routes()` falls back to the default `("akshare",)` route for D11.
  - `src/finance_data_collector/models/shared_snapshot.py` still validates the shared `news_or_sentiment` section that currently receives a D11 projection from the orchestrator.
  - Operator docs and tests still advertise D11 as a live runtime surface: `references/quickstart.md`, `references/known-limitations.md`, `tests/cli/test_cli_smoke.py`, `tests/runtime/test_orchestrator.py`, `tests/providers/test_runtime_routes.py`, `tests/e2e/test_representative_targets.py`, and `tests/dimensions/test_d9_d11_digest_family.py`.
- **Concrete D11 deletion inventory for Task 4**

| Residual surface | Current evidence | Why it must be deleted or rewritten | Companion rewrite that Task 4 cannot skip |
|---|---|---|---|
| Dedicated builder / artifact ownership | `src/finance_data_collector/dimensions/d11_sentiment_digest.py:27-28,314,492,536-537` | D11 still materializes its own Markdown + sidecar artifacts and still claims a formal dimension id. This is incompatible with delete-only scope. | Delete `tests/dimensions/test_d9_d11_digest_family.py` or split out the remaining D9/D10 ownership coverage into non-D11 suites. |
| D10→D11 runtime synthesis | `src/finance_data_collector/runtime/orchestrator.py:1545-1553` plus `src/finance_data_collector/dimensions/d11_sentiment_digest.py:314-489` | D11 is still constructed from D10 research entries, so the retained D10 runtime path is currently contaminated by a delete-only downstream dimension. | Rewrite D10 runtime expectations so “D10 succeeded” no longer implies “D11 was derived as collateral output.” |
| Runtime vocabulary / applicability / digest classification | `src/finance_data_collector/runtime/orchestrator.py:97-98,118-119,137-138,156-157,175-176,187`; `src/finance_data_collector/providers/registry.py:167-184,220-232` | D11 is still treated as must-implement, applicable across multiple target classes, and default-mainline in route planning. That keeps D11 alive even before any artifact is read. | Update route-truth and status expectations after removal; otherwise stale tests will keep demanding D11 state rows. |
| Shared snapshot truth chain | `src/finance_data_collector/runtime/orchestrator.py:1077,1165-1177,1255-1267`; `src/finance_data_collector/models/shared_snapshot.py:68,87` | Shared snapshot still publishes `news_or_sentiment.sentiment_digest` and counts D11 in dataset coverage, so downstream consumers still see D11 as part of runtime truth. | Rewrite shared-snapshot/runtime tests and downstream consumer expectations around `news_or_sentiment` dataset coverage after D11 disappears. |
| Specific tests that keep D11 alive | `tests/dimensions/test_d9_d11_digest_family.py:11-13,277-544`; `tests/runtime/test_orchestrator.py:20,251-341`; `tests/providers/test_runtime_routes.py:87`; `tests/e2e/test_representative_targets.py:105-106` | These tests explicitly require D11 artifacts, D11 route planning, or D11 statuses for non-equity targets. They will block deletion unless rewritten or removed. | Replace grouped assertions with post-D11 scope truth: D10 survives, D11 does not. |
| Operator-facing CLI collateral | `references/quickstart.md:97`; `references/known-limitations.md:117-128`; `tests/cli/test_cli_smoke.py:79,93` | User-facing docs still describe D11 as provider-backed/currently restored. That is a direct scope violation even if the CLI command list itself is neutral. | Rewrite documentation and CLI smoke assertions to describe the post-D11 runtime surface, including the reduced artifact vocabulary/count. |

- **Explain / handoff / packet note**
  - `runtime/explain.py`, `runtime/handoff.py`, `runtime/rule_packet.py`, and `models/rule_packet.py` currently contain **no direct D11 literal**.
  - Their D11 contamination is indirect: they consume `DimensionRecord` / shared-snapshot truth emitted by `runtime/orchestrator.py`. Task 4 therefore does not need bespoke D11 string deletions in those files, but it must update any expectations/tests that still assume orchestrator emits a D11 record.
- **Retain / rebuild judgment**
  - **Nothing production-facing is retainable for D11 in this cycle.** Delete the builder, route vocabulary, shared-snapshot projection, operator-doc claims, and D11-specific tests.
  - The only thing worth retaining is the frozen semantic reference in design docs for a future independent D11 line; that is documentation scope only, not runnable code or runtime vocabulary.

## D12

- **What is actually implemented now**
  - `src/finance_data_collector/dimensions/d12_event_rule_metadata.py::build_d12()` projects `actions`, `earnings_calendar`, `contract_specs`, `rolling_schedule`, `delivery_rules`, and `trading_rules`.
  - `src/finance_data_collector/runtime/live_fetch.py::fetch_a_share_d12_runtime_payload()` only fetches `_fetch_a_share_actions()` and `_fetch_a_share_earnings_calendar()`, then injects local `_a_share_trading_rules()` and top-level derived metrics such as `price_limit_pct`.
  - `_fetch_a_share_actions()` is currently a dividend/bonus/capitalization mapper over `stock_fhps_detail_em(symbol)` only.
- **Whether current routes match frozen route truth**
  - Partial match only. Dividend/corporate-action history and earnings-calendar fetching are real.
  - Frozen `buybacks`, `share_unlocks`, and `other_corporate_actions` route families are not implemented.
  - Frozen trading-rule truth (`marginable`, `short_selling_allowed`, `risk_warning_board`, applicability governance fields) is not implemented; current `trading_rules` only contains `lot_size`, `currency`, and `market`.
  - For A-share equity, `contract_specs`, `rolling_schedule`, and `delivery_rules` are just empty placeholders, not real route-backed payloads.
- **Fake-complete / polluted / stale / local-derived-boundary risks**
  - `build_d12()` marks the whole dimension `AVAILABLE` as soon as any action/calendar payload exists, even when large frozen subtrees are missing.
  - Empty placeholder blocks for futures-oriented fields can be mistaken for a deliberate complete contract instead of an unfinished retained-group boundary.
  - `price_limit_pct` lives in top-level `derived_metrics`, not in a frozen trading-rule subtree, so the local-derived boundary is not where the frozen contract expects it.
- **Retain / rebuild judgment**
  - **Partially reusable only.** Retain the earnings-calendar normalization and the verified dividend/action mapping.
  - Rebuild the D12 block ownership, add real buyback/unlock/rule routes, and downgrade coverage honestly when only a subset of the frozen families is present.

## D16

- **What is actually implemented now**
  - `src/finance_data_collector/runtime/live_fetch.py::fetch_external_runtime_bundle()` always calls `_fetch_jin10_macro_bundle()` for D16.
  - `_fetch_jin10_macro_bundle()` pulls from Jin10 calendar, event, flash, holiday, and xnews endpoints, then adds local region/category/impact/risk heuristics.
  - `src/finance_data_collector/dimensions/d16_external_context.py::build_d16()` writes a Markdown digest and sidecar with `entries`, top-level `derived_metrics`, `section_coverage`, and top-level `uncertainty_flags`.
- **Whether current routes match frozen route truth**
  - Partial match only. Jin10 public route families are genuinely wired, and the digest-first main/sidecar boundary is in place.
  - Frozen multi-search / web-media enhancement is not implemented as a real current-code route family.
  - Frozen digest meta families (`source_breakdown`, `top_topics`, `linked_d9_event_ids`, `coverage_window`) are absent from the current sidecar model.
  - Evidence references are mostly Jin10 synthetic refs or xnews URLs; there is no current-code proof of the broader frozen evidence-chain design.
- **Fake-complete / polluted / stale / local-derived-boundary risks**
  - Region, category, impact-channel, affected-market, risk-bias, and urgency tagging are local-derived, but current output does not clearly distinguish those local tags from provider-direct fields at the field-family level.
  - `affected_markets` is hard-coded to `['cn_a', 'hk']`, which can overstate cross-market impact truth.
  - Section coverage is honest and reusable, but it currently measures only the implemented Jin10-derived buckets, not the full frozen enrichment surface.
- **Retain / rebuild judgment**
  - **Good skeleton, partial route coverage.** Retain the digest-first builder, the section-coverage honesty layer, and the Jin10 public collectors.
  - Rebuild the enrichment/meta families and make the local-derived boundary explicit per frozen field family.

## D17

- **What is actually implemented now**
  - `src/finance_data_collector/runtime/live_fetch.py::fetch_external_runtime_bundle()` merges yfinance, FRED, Akshare, and Jin10 ETF inputs into `global_inputs`.
  - `src/finance_data_collector/providers/global_regime.py::build_global_regime_board()` normalizes `equity_indices`, `index_futures`, `volatility`, `fx`, `rates`, `commodities`, `etf_flows`, and `relative_value_factors`, then adds `provider_governance`, `unresolved_items`, and `block_coverage`.
  - `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py::build_d17()` is a thin wrapper over that provider-layer board.
- **Whether current routes match frozen route truth**
  - This is the closest retained dimension to the frozen route truth. All eight frozen block families plus the honesty layer exist in current code.
  - Current route drift still exists: equity indices may be backfilled from FRED (`fetch_external_runtime_bundle()` merges `fred_bundle['equity_indices']`), while the frozen matrix treats FRED primarily as a rates / VIX fallback layer.
  - DXY history remains unresolved and can fall back to `broad_usd_proxy`; the code is honest about that through `unresolved_items`, but the route family is still only partially at frozen strength.
- **Fake-complete / polluted / stale / local-derived-boundary risks**
  - The honesty layer is a real retained asset, but provider merging can still hide when a block is using fallback rather than the preferred frozen path.
  - Some Akshare futures/commodity entries fall back from `最新价` to `昨结/昨收价` and only expose that through `observation_type`; consumers can still over-read them as current if runtime/tests do not enforce the distinction.
  - Local-derived factors are explicit (`derived_by: local_derived`), which is good; the remaining risk is route precedence, not hidden derivation.
- **Retain / rebuild judgment**
  - **Mostly retainable.** Retain `providers/global_regime.py`, the external runtime merge helpers, and the honesty/governance structure.
  - Rebuild only the source-precedence surfacing, fallback disclosure, and acceptance tests around frozen route preference.
