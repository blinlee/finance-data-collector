# 多市场 Execution Artifact Contract（v2）

- 文档状态：Draft v2（重构版 runtime contract）
- 日期：2026-04-18
- 面向项目：`finance-data-collector` / `invest-analysis`
- 本文定位：**运行时 artifact / packet / snapshot / registry contract 文档**
- 主 PRD：`docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- D16 / D17 专项补充：`docs/2026-04-18-d16-d17-supplement-design-v2.md`
- 旧文保留：`docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`

---

## 1. 文档角色与范围

这份文档只回答一件事：

> **phase 1 运行时要直接消费的文件有哪些，它们如何命名、如何分工、至少要长成什么样。**

### 1.1 本文负责

- 运行时文件清单
- 通用对象与枚举
- `request.json` / `shared_canonical_identity_registry.json` / `artifact_index.json` / `shared_snapshot.json` / `rule_packet.json` contract
- 各维度主文件与 sidecar 的 block / skeleton / 最小字段约束
- child / packet builder 的读取边界

### 1.2 本文不负责

- 为什么做这些市场与维度 → 见主 PRD
- D16 / D17 的 provider 组合、route、接口、治理来源 → 见专项补充文档
- `raw/*` 的抓取策略细节
- 最终报告与 opinion 产物
- 实现代码设计与 adapter 细节

---

## 2. Artifact 系统总览

### 2.1 canonical execution form

phase 1 的 canonical execution form = **JSON / Markdown**。

原则：
- JSON：结构化 execution artifact
- Markdown：新闻 / 研报 / 情绪 / 外部冲击这类 digest-first artifact
- `Parquet`：不作为 phase 1 canonical handoff

### 2.2 运行时文件树（推荐）

```text
artifacts/
├── shared/
│   └── shared_canonical_identity_registry.json
└── runs/<run_id>/
    ├── request.json
    ├── artifact_index.json
    ├── shared_snapshot.json
    ├── dimensions/
    │   ├── D1_quote_snapshot.json
    │   ├── D2_price_window.json
    │   ├── D3_fundamentals.json
    │   ├── D4_valuation_ratios.json
    │   ├── D5_industry_board_concept.json
    │   ├── D6_fund_flow.json
    │   ├── D7_market_structure.json
    │   ├── D8_market_heat.json
    │   ├── D9_news_events.md
    │   ├── D9_news_events_index.json
    │   ├── D10_research_digest.md
    │   ├── D10_research_index.json
    │   ├── D11_sentiment_digest.md
    │   ├── D11_sentiment_scores.json
    │   ├── D12_event_rule_metadata.json
    │   ├── D13_commodity_special.json
    │   ├── D14_index_benchmark.json
    │   ├── D15_convertible_bond_linkage.json
    │   ├── D16_external_macro_geopolitical_context.md
    │   ├── D16_external_macro_events_index.json
    │   └── D17_global_regime_factor_board.json
    ├── masters/
    │   └── <master_id>/
    │       └── rule_packet.json
    └── raw/  # optional
```

### 2.3 运行时主语分工

| 文件 / 对象 | 角色 | 是否 canonical | 说明 |
|---|---|---|---|
| `shared_canonical_identity_registry.json` | 共享 identity 真源 | 是 | run 外共享资产 |
| `request.json` | run 输入定义 | 是 | 定义本轮目标与时间窗 |
| `artifact_index.json` | 发现层 / 编排层索引 | 是 | 记录有哪些 artifact、在哪里、谁会消费 |
| `shared_snapshot.json` | 共享分析视图 | 是 | 给 packet builder 与上层 orchestration 用 |
| `dimensions/*.json` | 结构化维度 artifact | 是 | 给 snapshot / packet 裁片用 |
| `dimensions/*.md` | digest 维度 artifact | 是 | 给 LLM / 人类直接阅读 |
| `masters/<master_id>/rule_packet.json` | child 直接喂数包 | 是 | child 默认先吃 packet |
| `raw/*` | 原始抓取缓存 | 否 | debug / 审计用，不主导 runtime |

---

## 3. 全局约定

### 3.1 编码与时间

1. 编码：UTF-8
2. JSON 不允许注释
3. 日期统一 `YYYY-MM-DD`
4. 时间统一 ISO 8601 / RFC 3339
5. run 内路径统一使用相对 `runs/<run_id>/` 的相对路径

### 3.2 通用枚举

#### `coverage_status`
- `full`
- `partial`
- `not_applicable`
- `missing`

#### `format`
- `json`
- `markdown`

#### `execution_role`
- `execution_input`
- `llm_ready_context`
- `shared_view_source`
- `master_packet_input`
- `debug_only`

### 3.3 字段级别约定

| 级别 | 含义 | 是否必须出现 | 默认值策略 |
|---|---|---|---|
| `R0` | required_strict | 必须 | 禁止隐式默认 |
| `R1` | required_with_default | 必须 | 可自动补默认值 |
| `R2` | required_block_nullable_leaf | block 必须 | 叶子可空 |
| `O1` | omittable_optional | 可省略 | 省略优先 |

### 3.4 默认值规则

| 类型 / 场景 | 默认值 | 说明 |
|---|---|---|
| list / array | `[]` | 表示确认当前无条目 |
| object / map（需要保留结构） | `{}` | 用于空索引对象或待扩展 block |
| scalar 数值 / 比率 / 金额 / 分数 | `null` | 不允许用 `0` 伪装未知 |
| 语义关键 string | 无默认值 | 必须显式给出 |
| `coverage_status` | `missing` | 仅限 R1 自动补值场景 |
| `derived_*` 字段 | `null` | 表示语义成立但本轮未稳定产出 |

### 3.5 `missing` 与 `not_applicable`

- `missing`：本应适用，但当前没拿到
- `not_applicable`：业务语义上就不适用

---

## 4. 通用对象

### 4.1 `target_context`

| 字段 | 类型 | 级别 | 说明 |
|---|---|---|---|
| `market` | string | R0 | `cn_a` / `hk` / `us` / `commodity_futures` / `commodity_spot` |
| `asset_type` | string | R0 | `equity` / `index` / `futures` / `spot` / `convertible_bond` ... |
| `canonical_id` | string | R0 | 全局稳定主键 |
| `symbol` | string | R0 | 统一展示码 |
| `display_name` | string | R0 | 展示名 |
| `exchange` | string | O1 | 交易所 |
| `currency` | string | O1 | 货币 |
| `timezone` | string | O1 | 时区 |

### 4.2 `time_range`

| 字段 | 类型 | 级别 | 说明 |
|---|---|---|---|
| `start_date` | string | R0 | ISO 日期 |
| `end_date` | string | R0 | ISO 日期 |
| `as_of` | string | R0 | 本次观测时间 |

### 4.3 `source_entry`

| 字段 | 类型 | 级别 | 说明 |
|---|---|---|---|
| `provider` | string | R0 | provider 名 |
| `role` | string | R0 | `primary` / `fallback` / `enrichment` |
| `dataset` | string | O1 | provider 内部数据集名 |

### 4.4 通用 JSON envelope（适用于 `dimensions/*.json`）

| 字段 | 级别 | 默认值 |
|---|---|---|
| `schema_version` | R0 | 无 |
| `run_id` | R0 | 无 |
| `artifact_id` | R0 | 无 |
| `dimension_id` | R0 | 无 |
| `title` | R0 | 无 |
| `generated_at` | R0 | 无 |
| `target` | R0 | 无 |
| `time_range` | R0 | 无 |
| `coverage_status` | R0 | 无 |
| `sources` | R1 | `[]` |
| `summary.one_liner` | R0 | 无 |
| `summary.key_points` | R1 | `[]` |
| `summary.numeric_highlights` | R1 | `{}` |
| `data` | R0 | 无 |
| `missing_data_flags` | R1 | `[]` |
| `uncertainty_flags` | R1 | `[]` |

纪律：
- `data` 的 block 要优先完整，叶子字段允许后续 additive 扩展
- API 无直接证据的字段，不得强冻为必需字段
- 需要保留但本轮无法稳定产出的字段，应进入 `derived_*` 或文档说明，不硬塞进主 contract

---

## 5. 共享资产与核心 runtime contract

### 5.1 `shared_canonical_identity_registry.json`

#### 定位
- 共享真源
- 默认路径：`artifacts/shared/shared_canonical_identity_registry.json`
- 不属于单次 run 私有输出
- 写入责任：identity builder / adapter onboarding
- artifact builder、packet builder、child master 一律只读

#### 顶层字段

| 字段 | 类型 | 级别 | 说明 |
|---|---|---|---|
| `schema_version` | string | R0 | 共享 registry 版本 |
| `generated_at` | string | R0 | 生成时间 |
| `records` | object[] | R0 | 记录列表 |

#### `records[]`

| 字段 | 类型 | 级别 | 说明 |
|---|---|---|---|
| `canonical_id` | string | R0 | 全局稳定主键 |
| `symbol` | string | R0 | 统一展示码 |
| `display_name` | string | R0 | 展示名 |
| `asset_type` | string | R0 | 资产类型 |
| `market` | string | R0 | 市场 |
| `exchange` | string | O1 | 交易所 |
| `provider_symbols` | object | R0 | provider 原始 symbol 映射 |
| `primary_source` | string | R0 | 当前主源 |
| `fallback_sources` | string[] | R1 | fallback 列表 |
| `snapshot_capability` | boolean | R0 | 是否支持 snapshot |
| `history_capability` | boolean | R0 | 是否支持 history |
| `updated_at` | string | R0 | 最近更新时间 |

#### 使用纪律
- `dimensions/*`、`shared_snapshot.json`、`rule_packet.json` 只保留最小 identity 片段：`canonical_id` / `symbol` / `display_name`
- `provider_symbols` 不得重新散落回维度 artifact
- 跨维度 join 与 provider 替换默认按 `canonical_id`

### 5.2 `request.json`

#### 定位
- run 输入定义
- phase 1 保持兼容，不做 top-level 重构

#### 顶层字段

| 字段 | 类型 | 级别 |
|---|---|---|
| `schema_version` | string | R0 |
| `tickers` | string[] | R0 |
| `start_date` | string | R0 |
| `end_date` | string | R0 |
| `selected_analysts` | string[] | R0 |

纪律：
- `tickers` 只是 run 输入柄；builder / adapter 在 route、join、artifact build 前必须先解析到 `shared_canonical_identity_registry` 中的 `canonical_id`
- `request.json` 没有可自动补默认值的顶层字段
- 宁可报错，也不要偷偷补默认值

### 5.3 `artifact_index.json`

#### 定位
- 发现层 / 编排层索引
- 不是 child master 的直接分析输入

#### 顶层字段

| 字段 | 级别 | 默认值 |
|---|---|---|
| `schema_version` | R0 | 无 |
| `run_id` | R0 | 无 |
| `generated_at` | R0 | 无 |
| `request_ref` | R0 | 无 |
| `shared_snapshot_ref` | R0 | 无 |
| `artifacts` | R1 | `[]` |

#### `artifacts[]`

| 字段 | 类型 | 级别 | 说明 |
|---|---|---|---|
| `artifact_id` | string | R0 | 如 `D9.news_events` |
| `dimension_id` | string | R0 | `D1` ~ `D17` |
| `title` | string | R0 | artifact 名称 |
| `format` | string | R0 | `json` / `markdown` |
| `path` | string | R0 | 相对 run 目录路径 |
| `execution_role` | string | R0 | 运行时角色 |
| `coverage_status` | string | R0 | 覆盖状态 |
| `included_in_shared_snapshot` | boolean | R0 | 是否进入 snapshot |
| `included_in_rule_packets` | string[] | R1 | 哪些 master 会消费 |
| `sources` | string[] | R1 | provider 列表 |
| `as_of` | string | R0 | 观测时间 |

### 5.4 `shared_snapshot.json`

#### 定位
- 共享分析视图
- 不是空索引
- 给 packet builder 与上层 orchestration 用

#### 顶层字段

| 字段 | 级别 | 默认值 |
|---|---|---|
| `schema_version` | R0 | 无 |
| `run_id` | R0 | 无 |
| `request_ref` | R0 | 无 |
| `generated_at` | R0 | 无 |
| `market_data` | R1 | `{}` |
| `financial_data` | R1 | `{}` |
| `news_or_sentiment` | R1 | `{}` |
| `metadata` | R0 | 无 |
| `data_sources` | R1 | `{}` |
| `coverage` | R0 | 无 |

#### `metadata`

| 字段 | 级别 | 默认值 |
|---|---|---|
| `run_id` | R0 | 无 |
| `ticker` | R0 | 无 |
| `selected_analysts` | R0 | 无 |
| `snapshot_immutable` | R0 | 无 |
| `shared_inputs_precomputed` | R0 | 无 |
| `packet_builders_must_remain_snapshot_only` | R0 | 无 |
| `target_context` | R1 | `{}` |
| `dimension_artifacts` | R1 | `[]` |

#### `coverage`

| 字段 | 级别 | 默认值 |
|---|---|---|
| `ticker` | R0 | 无 |
| `request_window` | R0 | 无 |
| `datasets` | R1 | `{}` |
| `dimensions` | R1 | `{}` |

#### 使用纪律
- 仍然是共享分析视图，不是空索引
- `metadata.ticker` / `coverage.ticker` 只保留兼容展示语义；内部 join 主键应落在 `metadata.target_context.canonical_id`
- 大段正文、长新闻列表、研报原文不直接灌进 snapshot 顶层
- 详细正文留在维度 Markdown 文件；snapshot 只放摘要与引用
- `dimension_artifacts` 可暴露维度引用，但不授权 child 任意扫描 `dimensions/`

### 5.5 `rule_packet.json`

#### 定位
- child master 的直接喂数文件
- phase 1 优先兼容现有 `invest-analysis` runtime

#### 顶层字段

| 字段 | 类型 | 级别 |
|---|---|---|
| `schema_version` | string | R0 |
| `master_id` | string | R0 |
| `ticker` | string | R0 |
| `time_range.start_date` | string | R0 |
| `time_range.end_date` | string | R0 |
| `input_refs.request` | string | R0 |
| `input_refs.shared_snapshot` | string | R0 |
| `input_refs.artifacts` | string[] | R1 |
| `sub_analyses` | object | R1 |
| `score` | number | R0 |
| `max_score` | number | R0 |
| `preliminary_signal` | string | R0 |
| `key_metrics` | object | R1 |
| `uncertainty_flags` | string[] | R1 |
| `missing_data_flags` | string[] | R1 |

#### 使用纪律
- child 默认先吃 packet，再参考 snapshot
- `ticker` 只保留兼容展示语义；packet 构建与 child 内部引用目标时，应以 `shared_snapshot.metadata.target_context.canonical_id`（或等价 target identity 片段）为准
- `input_refs.artifacts` 是 child 可读原始 evidence 白名单
- 不允许把 `input_refs.artifacts` 退化成“整个 dimensions 目录”

---

## 6. 维度主文件 contract（按家族组织）

### 6.1 结构化 JSON 主文件家族

| 维度 | 主文件 | 格式 | `data` 必须覆盖的 block | 备注 |
|---|---|---|---|---|
| D1 | `D1_quote_snapshot.json` | JSON | quote / orderbook-lite / trading_status | 以即时快照为主 |
| D2 | `D2_price_window.json` | JSON | recent_bars / intraday_window / derived_price_metrics | 有限窗口，不做大而全序列仓 |
| D3 | `D3_fundamentals.json` | JSON | issuer_profile / core_financials / reporting_meta | 公司画像与基本财务 |
| D4 | `D4_valuation_ratios.json` | JSON | valuation / profitability / growth / cashflow_quality | 默认优先直取上游接口口径 |
| D5 | `D5_industry_board_concept.json` | JSON | industry / boards / concepts / peer_context | 行业、板块、概念 |
| D6 | `D6_fund_flow.json` | JSON | security_flow / sector_flow / major_order_flow | 结构化资金流 |
| D7 | `D7_market_structure.json` | JSON | northbound / margin / dragon_tiger / shareholder_changes / pledge / seat_or_structure_meta | 六类子语义必须完整覆盖 |
| D8 | `D8_market_heat.json` | JSON | heat_rank / market_breadth / derived_metrics | `heat_score` 等只作为 `derived_optional` |
| D12 | `D12_event_rule_metadata.json` | JSON | actions / earnings_calendar / contract_specs / rolling_schedule / delivery_rules / trading_rules / derived_metrics | 股票场景下部分期货 block 可为 null block |
| D13 | `D13_commodity_special.json` | JSON | inventory / basis / warehouse_receipts / delivery | 商品专项主文件 |
| D14 | `D14_index_benchmark.json` | JSON | primary_benchmarks / breadth_metrics / constituent_snapshot / derived_metrics | 只服务目标市场内部 benchmark / breadth |
| D15 | `D15_convertible_bond_linkage.json` | JSON | mapping / convertible_snapshot / premium_metrics / linkage_summary | 先判 applicability，再判 coverage；`not_applicable` 不得伪装成抓取失败或阶段未冻结 |
| D17 | `D17_global_regime_factor_board.json` | JSON | equity_indices / index_futures / volatility / fx / rates / commodities / etf_flows / relative_value_factors / derived_metrics | D17 block 必须完整 |

### 6.1.1 D15 特别纪律

- 先判 applicability，再判 coverage。
- 无可转债映射 = `coverage_status: not_applicable`。
- 有映射但本轮未拿到数据 = `missing` / `partial`，不得写成 `not_applicable`。
- 市场或阶段未冻结 ≠ `not_applicable`；不得用业务不适用语义掩盖冻结范围或采集失败。

### 6.2 D17 特别纪律

#### `equity_indices`
- 条目默认携带最小 identity 片段：`canonical_id` / `symbol` / `display_name`
- 必须显式保留 `target_market`
  - 普通全球指数：`global`
  - bridge index：`cn` / `hk` / `us`
- `price_like` 派生窗口冻结为：
  - `latest_value`
  - `change_5d`
  - `change_20d`
  - `change_60d`
  - `vs_ma20_pct`
  - `vs_ma60_pct`

#### D17 其他纪律
- D17 是 global regime / factor board，不是 D14 的附录
- D14 / D17 重复 bridge indices 时，D17 仍归 `equity_indices`，不新开 block
- `fx.dxy` 当前可由 `akshare` 承接 spot，但 exact history 仍属 partial / unresolved
- `etf_flows` 与 `relative_value_factors` 不得省略，否则 D17 会退回旧的杂糅块

---

## 7. Digest 主文件与 sidecar contract

> D9 / D10 / D11 / D16 的主文件是 Markdown。这里冻结的是**主文件的运行时角色**与**可选 sidecar**，不是一般写作规范。

### 7.1 Digest 维度总表

| 维度 | 主文件 | sidecar | 主文件角色 |
|---|---|---|---|
| D9 | `D9_news_events.md` | `D9_news_events_index.json` | 目标新闻 / 公告 / 事件 digest |
| D10 | `D10_research_digest.md` | `D10_research_index.json` | 研报 / 评级 / 预测 digest |
| D11 | `D11_sentiment_digest.md` | `D11_sentiment_scores.json` | topic-first 舆情 digest |
| D16 | `D16_external_macro_geopolitical_context.md` | `D16_external_macro_events_index.json` | 外部冲击解释 digest |

### 7.2 D9 sidecar

`D9_news_events_index.json` 最小字段：
- `event_id`
- `date`
- `event_type`
- `title`
- `source`
- `md_anchor`
- `derived_metrics.importance`（可空）

### 7.3 D10 sidecar

`D10_research_index.json` 最小字段：
- `report_id`
- `date`
- `institution`
- `rating`
- `rating_action`（可空，表示上调 / 下调 / 维持等动作）
- `title`
- `source`
- `md_anchor`
- `derived_metrics.importance`（可空）

### 7.4 D11 主文件与 sidecar

#### 主文件定位
- phase 1 采用 **topic-first + crawler source + LLM digest**
- 原始事件 / 新闻主流仍归 D9
- D11 负责回答“市场围绕这些对象在怎么讨论、情绪偏哪边、分歧有多大”

#### 主文件推荐 skeleton
- `target-linked topics`
- `market-wide topics`
- `source coverage / source breakdown`
- `bullish narrative`
- `bearish narrative`
- `representative items`
- `linked D9 events`

#### sidecar：`D11_sentiment_scores.json`
最小字段：
- `coverage_status`
- `coverage_window`
- `source_breakdown[].source`
- `source_breakdown[].type`
- `source_breakdown[].item_count`
- `source_breakdown[].effective_item_count`
- `top_topics[].topic`
- `top_topics[].topic_scope`（`target_linked` / `market_wide`）
- `top_topics[].stance`
- `top_topics[].mention_count`
- `linked_d9_event_ids`
- `derived_metrics`（block 必留，叶子可空）
- `uncertainty_flags`

纪律：
- `top_topics` 从舆情文本自身生长出来，不要求先有 D9 事件
- `topic_scope` 必须保留双区语义：`target_linked` 与 `market_wide`
- `mention_count` 用于 topic-first 的 heat 排序；`stance` 用于表达话题方向，不要求退化成单一总分
- `source_breakdown.item_count / effective_item_count` 必须保留，便于表达原始覆盖与有效覆盖
- 数值情绪分数只作为 `derived_optional`
- 默认时间窗 `72h rolling` 可以体现在 `coverage_window`，但不是顶层 schema 强制写死的全局主键字段

### 7.5 D16 主文件与 sidecar

#### 主文件定位
- D16 是外部冲击解释层
- 不是 D9 的目标事件流
- 不是 D17 的结构化市场联动快照
- 主文件正式冻结为 Markdown 主文，而不是额外发明 JSON 主文件

#### 主文件固定 skeleton
- `本轮外部冲击总览`
- `宏观发布与 jiedu`
- `政策 / 地缘 / 风险事件`
- `holiday / 时间上下文`
- `长文解释与背景补证`

#### sidecar：`D16_external_macro_events_index.json`
最小字段：
- `event_id`
- `event_time`
- `region`
- `category`
- `title`
- `source`
- `impact_channels`
- `affected_markets`
- `md_anchor`
- `derived_metrics.global_risk_bias`（可空）
- `derived_metrics.urgency_score`（可空）
- `uncertainty_flags`

纪律：
- phase 1 标准运行默认产出 D16 sidecar；只有调试 / 实验态才允许省略，并且必须显式说明
- sidecar 的每条 `entries[]` 都必须能回链到主 Markdown 的 `md_anchor`
- D16 sidecar 只做索引与裁片，不替代主文

### 7.6 D9 / D10 / D11 / D16 sidecar 的字段级纪律

#### D9 / D10 共通
| 字段 | 级别 | 默认值 |
|---|---|---|
| `schema_version` | R0 | 无 |
| `run_id` | R0 | 无 |
| `artifact_id` | R0 | 无 |
| `dimension_id` | R0 | 无 |
| `entries` | R1 | `[]` |
| `derived_metrics.*` | R2 | `null` |

#### D11 / D16 额外要求
| 字段 | 级别 | 默认值 |
|---|---|---|
| `coverage_status` | R1 | `missing` |
| `derived_metrics` | R2 | block 必留，叶子默认 `null` |
| `uncertainty_flags` | R1 | `[]` |

#### D11 sidecar 最小 leaf 纪律
| 字段 | 级别 | 默认值 |
|---|---|---|
| `source_breakdown[].source` | `R0` | 无 |
| `source_breakdown[].type` | `R0` | 无 |
| `source_breakdown[].item_count` | `R1` | `0` |
| `source_breakdown[].effective_item_count` | `R1` | `0` |
| `top_topics[].topic` | `R0` | 无 |
| `top_topics[].topic_scope` | `R0` | 无 |
| `top_topics[].stance` | `R1` | `neutral_or_mixed` |
| `top_topics[].mention_count` | `R1` | `0` |

---

## 8. 运行时读取边界

### 8.1 主纪律

1. `artifact_index.json` 是发现层 / 编排层索引，不是 child master 的直接分析输入。
2. `shared_snapshot.json` 是共享分析视图，不是 child 的自由浏览入口。
3. `rule_packet.json` 是 child master 的直接喂数文件。
4. packet builder 可以读取 `shared_snapshot.json + dimensions/*` 来裁 packet。
5. child master 默认**不得**任意扫描 `dimensions/` 全目录。
6. child 若需要原始维度 artifact，只能读取 `input_refs.artifacts` 中显式列出的那些文件。
7. `metadata.packet_builders_must_remain_snapshot_only` 的正确理解是：**child 侧的消费路径必须保持 packet / snapshot 主导**；它不禁止 packet builder 在构建阶段读取被显式选中的维度 artifact。

### 8.2 设计目的

这条边界的目的不是“防工具”，而是：
- 防止 child 直接把整个 run 目录当数据湖乱翻
- 保证 packet 仍然是主交付物，不退化成“给个路径你自己找”
- 让 snapshot / packet / dimensions 各自职责清晰

---

## 9. 兼容性与冻结纪律

### 9.1 schema version

- `request.json` / `shared_snapshot.json` / `rule_packet.json`：优先兼容现有 `2026-04-10.round-one`
- 新文件：`artifact_index.json` / `dimensions/*.json` / D9-D11 / D16 sidecar / shared registry：使用 `2026-04-17.multi-market-v1`

### 9.2 通用冻结纪律

1. 维度主文件必须与维度编号严格对应。
2. 结构化维度优先保证 block 完整性；叶子字段只允许 additive 扩展。
3. 当前 API 无直接证据的字段，不得强行冻结为必需字段。
4. digest 维度主文件以 Markdown 为主，sidecar 只做索引与紧凑裁片。
5. `shared_snapshot.json` 必须继续是共享分析视图，不能退化成只有路径的空索引。
6. child 输入边界必须靠 packet / snapshot / `input_refs.artifacts` 明确表达，不能靠默认暗示。

---

## 10. 一句话收口

> **这份 contract v2 冻结的是：phase 1 运行时真正会流动的文件、字段、block 和读取边界，让主 PRD 只管方向，让专项补充文档只管 source 设计，而不再把所有东西缝在一张 schema 大网里。**
