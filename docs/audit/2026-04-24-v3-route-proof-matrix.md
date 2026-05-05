# 2026-04-24 V3 Route Proof Matrix

- Date: 2026-04-24
- Project: `finance-data-collector`
- Doc type: frozen route proof matrix / freshness and provenance control sheet
- Status: Task 2 findings present; continue maintaining during Task 3+
- Authority chain:
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`

---

## 1. 使用原则

1. 每一行都按“字段族”而不是“维度大名”验 route。
2. `Frozen route family` 写冻结主腿；`Proof required` 写审计时必须找到的代码 / runtime / artifact 证据。
3. `Freshness gate` 不是泛泛说“尽量新”，而是说明当前值、窗口值、报告期值、榜单值分别怎么判。
4. `Local-derived boundary` 必须把本地派生字段圈出来，不能让它们冒充 provider 直出。
5. 如果代码最终不得不偏离本表，必须在后续审计里留下例外审批和原因。
6. 对 delete-only 维度，`Frozen route family` 列可临时改写为“residual surface under deletion proof”，用于记录待删除的现存代码/测试/文档暴露面，而不是未来保留的 frozen source leg。

---

## 2. Route proof matrix

| 维度 | 字段族 | Frozen route family | Proof required | Freshness gate | Local-derived boundary |
|---|---|---|---|---|---|
| D1 | `quote` | `akshare stock_bid_ask_em(symbol)` / `stock_zh_a_spot_em()` | 代码入口、provider 调用点、runtime 产物字段能回链到快照路由 | 以本次 run 抓取时刻为准；不得用上次 run 结果冒充当前快照 | `observed_at`、交易日归并、展示格式属于本地治理 |
| D1 | `order_book` + `trading_status/meta` | 同 D1 快照家族 | 必须证明盘口与状态来自同一快照家族或诚实标 `missing` | 盘口与状态不得比 `quote.last_price` 更旧 | 停牌解释、状态标签翻译属于本地治理，不是 provider 原始列 |
| D2 | `recent_bars` | `akshare stock_zh_a_hist()` | 日线窗口字段与窗口配置都可追溯 | 依据窗口结束日与 run 时间判新鲜，不得混入旧样本 | `frequency`、`adjustment` 为本地窗口元数据 |
| D2 | `intraday_window` | `akshare stock_zh_a_hist_min_em()` | 分时序列字段与时间戳来源清楚 | 当日 / 近窗口分时必须与抓取日对应 | 分时切片、窗口裁剪属于本地治理 |
| D3 | `issuer_profile` | `stock_profile_cninfo(symbol)` + `stock_individual_info_em(symbol)` + 控制权路由 | 公司画像字段逐项可回链 | 公司资料允许非 tick 级 freshness，但必须标清观察/披露时间 | `listing_board` 映射、canonical id 映射属于本地治理 |
| D3 | `core_financials` + `reporting_meta` | 冻结财务表家族 + cninfo / akshare 披露元数据 | 报告期、币种、最新披露日期都能回链 | 必须按最新已披露报告期，不得把旧期包装成 current | 报告期归一化、字段命名映射属于本地治理 |
| D4 | `valuation` | `stock_value_em(symbol)` + 冻结补充估值路由 | 估值主字段可追到冻结估值主腿 | 快照型估值按 run 时点；财务口径按报告期显式标注 | 市值换算、币种统一、本地兜底禁止冒充直出 |
| D4 | `profitability` / `growth` / `cashflow_quality` | 冻结财务指标家族 | 比率字段与报告期 / 财务口径有证据 | 以最新已披露期为准，不得和 D1/D2 的实时语义混写 | 本地计算比率必须显式标 `local_derived` |
| D5 | `industry` | `stock_board_industry_*` / `get_industry_sw(stock_code)` / `stock_individual_info_em()` | 行业层级与分类体系都可追溯 | 行业归属按本次观察日，不得混入历史层级快照而不注明 | classification family、层级整形、主行业挑选属于本地治理 |
| D5 | `boards.memberships` / concepts | `get_plate_east(stock_code)` / `get_concept_ths(stock_code)` / `get_concept_east(stock_code)` | 每个 membership 都能追路由 | 板块/概念榜单日期明确 | `primary_board` 优先级规则属于本地治理 |
| D6 | `security_flow` | `stock_individual_fund_flow(stock, market)` | 各窗口资金流层级字段可追溯 | 以最新资金流记录日期为准；多窗口不得复用同一单点值 | `window` 命名与 total 合并属于本地治理 |
| D6 | `sector_flow` / 大单分层 | 冻结板块资金流家族 | 板块净流入、排名、分层字段有路由证据 | 观察日期要显式落盘 | 聚合排名、本地换名规则必须申报 |
| D7 | `northbound` | `stock_hsgt_individual_em()` / `stock_hsgt_individual_detail_em()` | 持仓股数、市值、1d 变动、披露日全部可回链 | 以最新披露日/统计日为准 | `applicable` 资格判断属于本地治理，不得伪装成 provider 列 |
| D7 | `southbound` | `stock_hk_ggt_components_em()` + 南向持股统计家族 | 成份资格和持仓数据分开证明 | 名单日期与持仓统计日期都要可见 | 南向适用性规则、本地白名单属于治理层 |
| D7 | `margin` | 冻结两融 / 卖空路由家族 | 融资、融券、卖空字段能追到对应路由 | 统计日必须显式；不得混不同日期 | 本地标准化字段要申报 |
| D7 | `dragon_tiger` | 龙虎榜事件与席位明细家族 | 事件、席位、净买卖额都可回链 | 以榜单发布日期 / 交易日为准 | 本地摘要、事件分组属于治理层 |
| D7 | `shareholder_changes` / `pledge` / `seat_or_structure_meta` | cninfo / akshare 结构性公告家族 | 每类结构字段分别有 route 证据 | 以公告日 / 观察日为准 | 风险标签、结构说明属于本地派生 |
| D8 | `heat_rank` | `stock_hot_rank_em()` + `stock_hot_search_baidu()` + 板块热度路由 | 个股热度、搜索热度、板块热度分开取证 | 榜单时间窗必须可见 | 本地热度归并、展示排名规则要申报 |
| D8 | `market_breadth` | Eastmoney breadth direct route + `stock_zt_pool_em(date)` 等 | 上涨/下跌/平盘、涨跌停、新高新低来源清楚 | 必须是本交易日或明确观察日 | `up_ratio`、breadth 标签等为本地派生 |
| D9 | `entries[]` | `POST /finskillshub/api/claw/news-search` + linked web/media evidence | 标题、来源、日期、event_time、evidence 链可追溯 | 条目必须落在目标时间窗，不得拿旧 digest 复写 | `entry_id`、`md_anchor`、event retag 属于本地治理 |
| D9 | `source_breakdown` / digest meta | 同 D9 主检索链 + 本地 digest 聚合 | 来源拆解与 coverage 统计可从原始条目反推 | digest 统计与主条目时间窗一致 | 聚类、coverage 归并、不确定性标记为本地派生 |
| D10 | `entries[]` | `stock_research_report_em(symbol)` + Eastmoney report list family | 机构、评级、日期、标题可回链 | 研报时间窗必须显式 | `entry_id`、`md_anchor` 为本地生成 |
| D10 | `forecast` / `rating_action` / revisions | 冻结公开研报 / 预测补充路由 | 目标价、FY1/FY2 EPS、修正方向分别取证 | 预测必须带期别与日期，不得无时点裸值 | 本地提炼出的修正摘要必须申报 |
| D10 | digest meta | 同 D10 主链 + 本地 digest 聚合 | digest 主文、sidecar、来源拆解一致 | digest 只覆盖本次拉取窗口 | 聚合总结、coverage 标记为本地派生 |
| D11 | delete-only builder / artifact pair | `src/finance_data_collector/dimensions/d11_sentiment_digest.py::derive_d11_runtime_payload_from_research_entries()` + `build_d11()` | Must prove the module still writes `D11_sentiment_digest.md` / `D11_sentiment_scores.json` and still turns D10 research items into D11 payloads | 本周期不适用 | `top_topics` / sentiment scores are entirely local-derived from D10 research in the current code, so the whole surface must be removed rather than relabeled |
| D11 | delete-only runtime vocabulary / shared snapshot projection | `runtime/orchestrator.py` (`_DELIVERY_MATRIX`, `_APPLICABILITY_MATRIX`, `_DIGEST_DIMENSIONS`, `_shared_snapshot_sections()`, dataset coverage) + `providers/registry.py` default-mainline fallback | Must prove D11 still appears in route planning, applicability, `news_or_sentiment.sentiment_digest`, and shared-snapshot dataset coverage | 本周期不适用 | `runtime/explain.py` / `runtime/handoff.py` / `runtime/rule_packet.py` have no direct D11 literal, but they inherit D11 truth indirectly from orchestrator-emitted records |
| D11 | delete-only test / operator surface | `tests/dimensions/test_d9_d11_digest_family.py`, `tests/runtime/test_orchestrator.py`, `tests/providers/test_runtime_routes.py`, `tests/e2e/test_representative_targets.py`, `tests/cli/test_cli_smoke.py`, `references/quickstart.md`, `references/known-limitations.md` | Must prove user docs and automated tests still claim D11 is alive before deletion starts | 本周期不适用 | No “local-derived allowance” exists for this row: any live D11 claim in tests/docs is out-of-scope contamination |
| D12 | `actions / buybacks / share_unlocks` | `stock_fhps_detail_em()` / `stock_dividend_cninfo()` / `stock_repurchase_em()` / restricted-release family | 行动类型、日期、状态、金额/比例字段可回链 | 以公告日 / 记录日 / 解禁日为准 | 统一状态语义、事件归并为本地治理 |
| D12 | `earnings_calendar` | 冻结财报披露日历家族 | 披露日与状态来源清楚 | 以最新披露计划 / 实际披露日为准 | 日历状态解释属于本地治理 |
| D12 | `trading_rules` | 冻结制度 / 融券 / 风险警示治理链 | 适用性和制度字段可追溯 | 制度类允许较低更新频率，但必须显式观察日 | `applicable`、规则归并属于本地治理 |
| D13 | `applicability_context` | `asset_applicability_rule(dimension="D13", target_asset_type)` | 必须证明当前仅产出适用性上下文 | 与目标资产类型同步 | 全部字段都属于治理层，不得伪装成 provider 直出 |
| D14 | `broad_market_benchmarks` | local benchmark registry + CN/HK/US benchmark adapter family | registry 选择与实时取值两段都可追溯 | 基准值以本次 run 时点；registry 变更按配置版本 | registry 字段与 provider 值必须分开标注 |
| D14 | `style_benchmarks` + `internal_regime_observation` | style benchmark adapter family + local regime aggregation | 风格基准与 regime 提示取证清楚 | 风格基准观察日明确；regime 解释依赖的数据窗明确 | `market_regime_hint` 属于本地派生，不是 provider 直出 |
| D15 | `mapping` | `bond_zh_cov_info_ths()` / `bond_cov_comparison()` + canonical mapping | 是否存在映射、映射来源、置信度都可回链 | 以最新可用映射表为准 | canonical id、mapping confidence 属于本地治理 |
| D15 | `convertible_snapshot` / `premium_metrics` / `linkage_summary` | 冻结可转债快照 / 比较路由家族 | 转债价格、转股价值、溢价率、联动摘要可追溯 | 快照字段按 run 时点；联动摘要按观察窗 | 溢价率推导、linkage summary 解释属于本地派生 |
| D16 | `entries[]` | Jin10 public-only route family (`calendar + jiedu / event / flash / holiday / xnews`) + approved search support | 标题、时间、摘要、`jin10://calendar/*` / `jin10://jiedu/*` / `jin10://event/*` / xnews URL 证据链可回链 | 事件必须落在 sidecar `coverage_window`（72h rolling）内；不得拿旧宏观摘要复用；无时间戳的 section literal 不得单独撑起 72h 可用性 | `event_id`、`md_anchor`、region/category tagging、window-based literal withholding 属于本地治理 |
| D16 | `derived_metrics` / `section_coverage` | Jin10 主链 + local digest aggregation | 四个 section 的 coverage、顶层 derived metrics、`source_breakdown` / `top_topics` / `linked_d9_event_ids` / `coverage_window` 可从原始条目反推；当 D9 digest 不可用时必须显式公开 `linked_d9_event_ids` 未建立而不是假装已实现 | section coverage 与 72h digest 窗口一致；`source_breakdown.effective_item_count` 必须反映窗口过滤后仍有效的条目数；缺腿时必须诚实降级为 `partial` | 风险偏向、紧急度评分、coverage 归并、topic 聚合、D9 linkage honesty flag 都属于本地派生 |
| D17 | `equity_indices` / `index_futures` | `yfinance.download()` + `akshare.index_global_spot_em()` 等冻结全局行情路由 | 每个 block 的列表条目、最新值、窗口值都有证据 | spot 值与窗口值要分开判 freshness | `display_name`、region、target_market、window return 为本地聚合/派生 |
| D17 | `volatility` / `fx` / `rates` / `commodities` | `yfinance` + `fred` + approved commodity/public routes | 各 block 核心字段与 series id / symbol 可回链 | 宏观 series 必须带最近 observation date | 债券利差、归一化标签属于本地派生 |
| D17 | `etf_flows` / `relative_value_factors` / `derived_metrics` / honesty layer | `jin10_etf_flows` + local derived board aggregation + governance metadata | gated provider、`block_coverage`、`unresolved_items`、`provider_governance` 必须可见 | gated provider 不得被当作 stale available；derived metrics 依赖的输入窗口清楚 | relative-value factors、risk mode、honesty layer 汇总都属于本地派生，但必须诚实公开 |

---

## 3. 例外审批栏位

后续 Task 2 / Task 3 如发现冻结路由不可达或冻结字段语义必须修订，必须追加以下信息：

- 偏离的维度与字段族
- 原冻结 route family
- 新 route family
- 证明旧 route 不可用 / 不合理的证据
- 对字段语义、artifact 边界、tests 的影响
- 审核结论与日期

---

## 4. Task 2 evidence-backed retained-group route findings

| Dimension | Frozen field family | Current code evidence | Current verdict | Freshness / honesty finding | Task 2 implication |
|---|---|---|---|---|---|
| D7 | `northbound` | `runtime/live_fetch.py::_fetch_a_share_northbound`; surfaced by `fetch_a_share_d7_runtime_payload()` and `build_d7()` | **Match** | Latest disclosure/trade dates are surfaced inside the block, but still need block-level freshness assertions in tests | Retain this fetcher as an evidence-bearing asset |
| D7 | `margin` | `runtime/live_fetch.py::_fetch_a_share_margin`; surfaced by `fetch_a_share_d7_runtime_payload()` and `build_d7()` | **Match** | Statistics dates are present, but retained tests still need to prove date honesty per block | Retain this fetcher as an evidence-bearing asset |
| D7 | `dragon_tiger` | `runtime/live_fetch.py::_fetch_a_share_dragon_tiger`; surfaced by `fetch_a_share_d7_runtime_payload()` and `build_d7()` | **Match** | Trade-date/event-date fields exist, but seat-level freshness semantics are not yet acceptance-tested | Retain this fetcher as an evidence-bearing asset |
| D7 | `shareholder_changes` | `runtime/live_fetch.py::_fetch_a_share_shareholder_changes`; surfaced by `fetch_a_share_d7_runtime_payload()` and `build_d7()` | **Match** | Disclosure-date fields are present, but runtime/tests do not yet prove per-family date semantics | Retain this fetcher as an evidence-bearing asset |
| D7 | `pledge` | `runtime/live_fetch.py::_fetch_a_share_pledge`; surfaced by `fetch_a_share_d7_runtime_payload()` and `build_d7()` | **Partial match / fake-complete risk** | Zero-valued fallback payloads can turn an empty observation into a synthetic current state | Retain the real route collector, but delete zero-valued fallback behavior before reuse |
| D7 | `southbound` | No `southbound` subtree in `dimensions/d7_market_structure.py`; no southbound fetcher in `runtime/live_fetch.py` | **Mismatch** | Missing block is currently invisible to the populated-block coverage logic | Mandatory rebuild item; current retained skeleton is incomplete against frozen truth |
| D7 | `seat_or_structure_meta` | Builder exposes the subtree, but runtime currently fills it from the dragon-tiger tuple payload rather than dedicated structure routes | **Mismatch / polluted boundary** | Structure metadata is mixed with seat-event data, so local aggregation boundaries are not trustworthy | Split this subtree from dragon-tiger handling before reuse |
| D10 | `entries[]` core research rows | `runtime/live_fetch.py::_fetch_a_share_research_digest_entries()` uses `ak.stock_research_report_em(symbol)`; `dimensions/d10_research_digest.py::build_d10()` persists the digest/sidecar | **Partial match** | The digest has no explicit `coverage_window`; freshness is implied by provider ordering only | Retain the entry fetcher and digest writer, but rebuild frozen window metadata |
| D10 | `target_price` / `eps_fy1` / `eps_fy2` / `forecast_revision_direction` | Current code stores annual forecast values only inside generic `derived_metrics`; there is no `reportapi.eastmoney.com/report/list` integration in current runtime | **Mismatch** | Provider-direct forecast truth and local revision inference are not separated cleanly | Rebuild the sidecar schema and route family, do not treat current forecast packing as retainable truth |
| D10 | digest meta (`source_breakdown`, `top_topics`, `linked_d9_event_ids`, `coverage_window`) | No such fields in `dimensions/d10_research_digest.py::build_d10()` | **Missing** | Missing digest meta can make a retained digest look complete when it is only a title list plus generic metrics | Add explicit digest-meta families in rebuild; keep current markdown/sidecar skeleton only |
| D12 | `actions` | `runtime/live_fetch.py::_fetch_a_share_actions()`; normalized by `dimensions/d12_event_rule_metadata.py` | **Partial match** | Action dates are surfaced, but coverage is still upgraded to `AVAILABLE` on any populated subset | Retain this route-backed subtree, but rebuild per-family coverage semantics |
| D12 | `earnings_calendar` | `runtime/live_fetch.py::_fetch_a_share_earnings_calendar()`; normalized by `dimensions/d12_event_rule_metadata.py` | **Partial match** | Calendar dates are surfaced, but the dimension still overstates completeness when sibling field families are absent | Retain this route-backed subtree, but rebuild per-family coverage semantics |
| D12 | `buybacks` / `share_unlocks` / `other_corporate_actions` | No current fetchers for `stock_repurchase_em`, restricted-release routes, or notice-based other-action normalization in the retained D12 path | **Missing** | The current dimension can look complete while several frozen action families are absent | Mandatory rebuild item inside the retain group |
| D12 | `trading_rules` | Current runtime only injects local `lot_size` / `currency` / `market`; no current fetch for frozen `marginable`, `short_selling_allowed`, or `risk_warning_board` truth | **Mismatch** | Local rule placeholders are not clearly disclosed as partial governance-only data | Rebuild the rule subtree and surface local-derived governance explicitly |
| D16 | `entries[]` + top-level `section_coverage` | `runtime/live_fetch.py::_fetch_jin10_macro_bundle()` + `dimensions/d16_external_context.py::build_d16()` | **Match with honest partial handling** | Section coverage is now persisted per section and the live e2e accepts `partial` when holiday / explainer legs are absent instead of faking completeness | Retain builder + honesty layer as the rebuilt baseline |
| D16 | digest meta (`source_breakdown`, `top_topics`, `linked_d9_event_ids`, `coverage_window`) | `D16ExternalContextSidecar` now persists these fields; `runtime/live_fetch.py::_fetch_jin10_macro_bundle()` emits a 72h `coverage_window`, fans the single-date Jin10 calendar/event APIs across every touched date in that window before dedupe, and recomputes aggregated breakdown/topic metadata; `runtime/orchestrator.py` now marks D9 linkage as unavailable when the D9 digest is decontaminated | **Closed in Task 7** | Freshness is explicit through the sidecar window, `effective_item_count` reflects post-window truth, and empty D9 links are now honest about why they are empty | Keep these fields as first-class acceptance gates for later runtime work |
| D16 | enrichment / evidence chain | Calendar rows now add `jiedu` helper evidence refs; xnews detail extraction now surfaces `published_at`; live tests assert the Jin10 public-only evidence chain without pretending non-Jin10 enrichment exists | **Jin10 route truth closed for phase 1** | Local category/region/impact tagging remains local-derived, but provider-direct evidence is now explicit in the sidecar | Preserve the Jin10-only truth chain and treat broader web/media enrichment as a later enhancement, not a hidden substitute |
| D17 | `equity_indices` / `index_futures` / `commodities` | `runtime/live_fetch.py::fetch_external_runtime_bundle()` + `providers/global_regime.py::build_global_regime_board()` + `dimensions/d17_global_regime_factor_board.py::build_d17()` | **Closed in Task 8** | Equity blocks now preserve per-field provenance plus `provider_resolution`, so primary-vs-fallback ownership stays explicit when non-primary windows backfill the primary snapshot leg | Keep the board skeleton and treat route-precedence disclosure as a permanent acceptance gate |
| D17 | `volatility` / `fx` / `rates` | `runtime/live_fetch.py::fetch_external_runtime_bundle()` + `providers/global_regime.py::build_global_regime_board()` | **Closed in Task 8** | Honest partial / fallback surfacing now survives normalization and downstream packet/snapshot projection through explicit `source_resolution` metadata for volatility and FX, while `unresolved_items` remains visible | Preserve this honesty layer and keep fallback-resolution assertions in runtime/e2e coverage |
| D17 | `etf_flows` / `relative_value_factors` / honesty layer | `providers/global_regime.py` preserves `provider_governance`, `block_coverage`, `unresolved_items`, and local-derived factor attribution | **Matches frozen honesty intent** | Governance and local-derived disclosure are real retained assets today | Retain these surfaces; tighten acceptance tests rather than deleting them |
