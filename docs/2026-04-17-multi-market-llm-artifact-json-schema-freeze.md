# 多市场 LLM Execution Artifact JSON Schema Freeze

> 文档性质：phase 1 schema 冻结草案
> 
> 目标：冻结 `finance-data-collector` → `invest-analysis` 多大师分析链路中，**运行时要直接消费的 JSON artifact** 格式。

---

## 1. 目标与范围

这份文档只回答一件事：

> **phase 1 里，哪些 JSON 文件是正式 contract，它们到底长什么样。**

### 1.1 本次冻结范围

本次冻结以下 JSON 文件：

1. `request.json`
2. `artifact_index.json`
3. `shared_canonical_identity_registry.json`（共享资产）
4. `shared_snapshot.json`
5. `dimensions/*.json` 主文件：
   - `D1_quote_snapshot.json`
   - `D2_price_window.json`
   - `D3_fundamentals.json`
   - `D4_valuation_ratios.json`
   - `D5_industry_board_concept.json`
   - `D6_fund_flow.json`
   - `D7_market_structure.json`
   - `D8_market_heat.json`
   - `D12_event_rule_metadata.json`
   - `D13_commodity_special.json`
   - `D14_index_benchmark.json`
   - `D15_convertible_bond_linkage.json`
   - `D17_global_regime_factor_board.json`
6. `D9/D10/D11/D16` 的可选 JSON sidecar：
   - `D9_news_events_index.json`
   - `D10_research_index.json`
   - `D11_sentiment_scores.json`
   - `D16_external_macro_events_index.json`
7. `masters/<master_id>/rule_packet.json`（兼容层 contract）

### 1.2 本次不冻结

以下内容本次不展开：

1. 除 D16 主 Markdown 的固定 section skeleton 以外的 `*.md` 正文写作细则
2. `raw/*` 原始抓取缓存
3. `masters/<master_id>/opinion.json`
4. `final.json`
5. `report_payload.json`
6. D17 运维型支撑文件（如 `D17_provider_priority_matrix.json`、`D17_provider_health.json`）

这些对象后续可单独再冻。

### 1.3 三份文档的职责边界（冻结）

- **PRD**：项目顶层设计框架，定义市场范围、维度边界、技术栈冻结原则与主从关系。
- **`D16 + D17 外部上下文与全球因子板接入设计`**：D16 / D17 的专项补充设计，负责 source 设计、provider 组合、phase 1 落地路径与 unresolved item。
- **本 schema 文档**：execution artifact contract，负责明确字段、块结构、文件命名与本地落盘方式。

本 schema 文档**不得**反向重定义 PRD 的维度边界，也**不负责**替代 D16 / D17 专项补充设计去讨论 provider 取数路线。

---

## 2. 总体原则

### 2.1 phase 1 主原则

- **canonical execution form = JSON / Markdown**
- JSON 优先服务 packet builder、shared snapshot builder、下游 LLM
- Markdown 优先服务新闻 / 研报 / 情绪类 digest
- `Parquet` 不作为 phase 1 canonical handoff

### 2.2 JSON 顶层纪律

所有本次冻结的 JSON 文件都遵守以下规则：

1. 编码：UTF-8
2. 不允许注释
3. 时间统一为 ISO 8601 / RFC 3339 字符串
4. 日期统一为 `YYYY-MM-DD`
5. 路径统一使用**相对 run 目录**的相对路径
6. **已有文件兼容优先**：`request.json`、`shared_snapshot.json`、`rule_packet.json` 先贴现有 `invest-analysis` contract，不做无必要 top-level 重构
7. **新文件再用新 contract**：如 `artifact_index.json`、`dimensions/*.json` 可使用新的 `schema_version`
8. 维度 JSON 采用**块级冻结、叶子字段最小必需**策略：先冻结 block 结构与最低必填字段，再为后续补充字段留优雅扩展位

### 2.3 通用枚举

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

### 2.4 字段存在性与默认值纪律（新增冻结）

本轮开始，全部 schema 统一采用以下四级口径：

| 级别 | 含义 | 是否必须出现在最终 artifact | 默认值策略 |
|---|---|---|---|
| `R0 = required_strict` | 必填且语义关键 | **必须** | **禁止隐式默认**，必须由 producer 显式给出 |
| `R1 = required_with_default` | 必填但允许序列化阶段自动补齐 | **必须** | 可按本节规则自动填默认值 |
| `R2 = required_block_nullable_leaf` | 结构块必须保留，但叶子可空 | **块必须出现** | block 保留；不可得 leaf 填 `null` |
| `O1 = omittable_optional` | 可选扩展位 | **可以省略** | 省略优先；若出现必须符合 schema |

#### 2.4.1 全局默认值规则

| 类型 / 场景 | 默认值 | 说明 |
|---|---|---|
| list / array | `[]` | 用于“当前没有条目”而不是未知 |
| object / map（已知要保留结构） | `{}` | 仅用于 block 存在但当前未冻结具体 leaf，或空索引对象 |
| scalar 数值 / 比率 / 金额 / 分数 | `null` | **禁止**用 `0` 伪装“未知 / 暂无数据” |
| string（语义关键字段） | **无默认值** | 例如 `artifact_id`、`dimension_id`、`title`、`ticker`、`provider` 必须显式给出 |
| boolean（适用性 / 开关） | **无通用默认值** | 只有在业务语义明确时才能写 `false`；未知不用 `false` 伪装 |
| `coverage_status` | `missing` | 仅用于 R1 场景下自动补值；若业务上明确“不适用”，必须显式写 `not_applicable` |
| `derived_*` / 派生字段 | `null` | 表示“字段语义成立，但本轮未稳定产出” |

#### 2.4.2 `null` / 空数组 / 空对象 / 省略 的区别

1. **`null`**：字段语义成立，但当前值不可得或本轮未产出。
2. **`[]`**：字段是条目集合，当前确认“没有条目”。
3. **`{}`**：结构块必须保留，但当前还没有冻结具体 leaf，或该对象本身就是空索引容器。
4. **省略**：只允许用于 `O1 = omittable_optional` 字段；核心 contract 不得靠“省略”逃避结构责任。

#### 2.4.3 `missing` 与 `not_applicable` 的区别

- `missing`：该字段 / 维度 / artifact **本应适用**，但当前没拿到。
- `not_applicable`：该字段 / 维度 / artifact **在业务语义上就不适用**。

例如：
- A 股普通股票没有可转债映射 → `D15.mapping.is_applicable = false`，并在 `linkage_summary.signal` 中体现 `not_applicable`
- 某股票本应有 D9 新闻，但本轮源没拿到 → `coverage_status = missing`

---

## 3. 文件命名冻结

| 文件 | 说明 |
|---|---|
| `request.json` | 当前 run 的输入定义 |
| `artifact_index.json` | 当前 run 的 artifact 总索引 |
| `shared_snapshot.json` | 共享分析视图 |
| `dimensions/D1_quote_snapshot.json` | D1 主执行文件 |
| `dimensions/D2_price_window.json` | D2 主执行文件 |
| `dimensions/D3_fundamentals.json` | D3 主执行文件 |
| `dimensions/D4_valuation_ratios.json` | D4 主执行文件 |
| `dimensions/D5_industry_board_concept.json` | D5 主执行文件 |
| `dimensions/D6_fund_flow.json` | D6 主执行文件 |
| `dimensions/D7_market_structure.json` | D7 主执行文件 |
| `dimensions/D8_market_heat.json` | D8 主执行文件 |
| `dimensions/D9_news_events.md` | D9 主 Markdown 文件 |
| `dimensions/D9_news_events_index.json` | D9 可选索引 sidecar |
| `dimensions/D10_research_digest.md` | D10 主 Markdown 文件 |
| `dimensions/D10_research_index.json` | D10 可选索引 sidecar |
| `dimensions/D11_sentiment_digest.md` | D11 主 Markdown 文件 |
| `dimensions/D11_sentiment_scores.json` | D11 可选 JSON sidecar |
| `dimensions/D12_event_rule_metadata.json` | D12 主执行文件 |
| `dimensions/D13_commodity_special.json` | D13 主执行文件 |
| `dimensions/D14_index_benchmark.json` | D14 主执行文件 |
| `dimensions/D15_convertible_bond_linkage.json` | D15 主执行文件 |
| `dimensions/D16_external_macro_geopolitical_context.md` | D16 主 Markdown 文件 |
| `dimensions/D16_external_macro_events_index.json` | D16 可选索引 sidecar |
| `dimensions/D17_global_regime_factor_board.json` | D17 主执行文件 |
| `masters/<master_id>/rule_packet.json` | 大师专属 packet |

---

## 4. 通用对象定义

### 4.1 `target_context`

```json
{
  "market": "cn_a",
  "asset_type": "equity",
  "canonical_id": "equity.cn.600519",
  "symbol": "SH600519",
  "display_name": "贵州茅台",
  "exchange": "SSE",
  "currency": "CNY",
  "timezone": "Asia/Shanghai"
}
```

字段定义：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `market` | string | 是 | `cn_a` / `hk` / `us` / `commodity_futures` / `commodity_spot` |
| `asset_type` | string | 是 | `equity` / `index` / `fund` / `bond` / `convertible_bond` / `futures` / `spot` |
| `canonical_id` | string | 是 | 全局稳定主键，例如 `equity.cn.600519` |
| `symbol` | string | 是 | 统一展示码 |
| `display_name` | string | 是 | 人类可读展示名 |
| `exchange` | string | 否 | 交易所代码 |
| `currency` | string | 否 | 货币 |
| `timezone` | string | 否 | 时区 |

### 4.2 `time_range`

```json
{
  "start_date": "2026-04-01",
  "end_date": "2026-04-17",
  "as_of": "2026-04-17T15:00:00+08:00"
}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `start_date` | string | 是 | ISO 日期 |
| `end_date` | string | 是 | ISO 日期 |
| `as_of` | string | 是 | 本次数据观测时间 |

### 4.3 `source_entry`

```json
{
  "provider": "akshare",
  "role": "primary",
  "dataset": "stock_zh_a_spot_em"
}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `provider` | string | 是 | `akshare` / `adata` / `yfinance` / `mx-search` / `mx-data` 等 |
| `role` | string | 是 | `primary` / `fallback` / `enrichment` |
| `dataset` | string | 否 | provider 内部数据集名 |

### 4.4 通用维度 JSON envelope

所有 `dimensions/*.json` 主文件统一使用以下顶层 envelope：

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "run_id": "run_xxx",
  "artifact_id": "D1.quote_snapshot",
  "dimension_id": "D1",
  "title": "实时行情 / 快照",
  "generated_at": "2026-04-17T15:00:00+08:00",
  "target": {},
  "time_range": {},
  "coverage_status": "full",
  "sources": [],
  "summary": {
    "one_liner": "...",
    "key_points": [],
    "numeric_highlights": {}
  },
  "data": {},
  "missing_data_flags": [],
  "uncertainty_flags": []
}
```

顶层字段冻结如下：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema_version` | string | 是 | 固定 `2026-04-17.multi-market-v1` |
| `run_id` | string | 是 | 当前 run id |
| `artifact_id` | string | 是 | 如 `D1.quote_snapshot` |
| `dimension_id` | string | 是 | `D1` ~ `D17` |
| `title` | string | 是 | 人类可读标题 |
| `generated_at` | string | 是 | 生成时间 |
| `target` | object | 是 | 见 `target_context` |
| `time_range` | object | 是 | 见 `time_range` |
| `coverage_status` | string | 是 | 见枚举 |
| `sources` | array | 是 | `source_entry[]` |
| `summary.one_liner` | string | 是 | 一句话摘要 |
| `summary.key_points` | string[] | 是 | 关键 bullet |
| `summary.numeric_highlights` | object | 是 | 关键数值快照 |
| `data` | object | 是 | 维度专属 payload |
| `missing_data_flags` | string[] | 是 | 缺失字段标记 |
| `uncertainty_flags` | string[] | 是 | 不确定性标记 |

---

## 5. `request.json` schema

### 5.1 兼容策略

`request.json` 是 `invest-analysis` 现有文件，当前由 `NormalizedRequest.model_dump()` 直接写出。

因此 phase 1 冻结原则是：

> **保持现有 top-level shape 不动。**

不要在这里直接塞入：
- `run_id`
- `target`
- `dimensions`
- `source_policy`
- 多市场扩展对象

这些信息如确有需要，应优先进入：
- `artifact_index.json`
- `shared_snapshot.json` 的新增兼容字段
- 或维度文件本身

### 5.2 顶层结构（兼容现状）

```json
{
  "schema_version": "2026-04-10.round-one",
  "tickers": ["NVDA"],
  "start_date": "2025-01-01",
  "end_date": "2025-03-31",
  "selected_analysts": ["warren_buffett", "technical_analyst"]
}
```

### 5.3 字段冻结

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema_version` | string | 是 | 保持现有 `2026-04-10.round-one` |
| `tickers` | string[] | 是 | 当前 runtime 仍按单 ticker 使用；phase 1 保持兼容 |
| `start_date` | string | 是 | ISO 日期 |
| `end_date` | string | 是 | ISO 日期 |
| `selected_analysts` | string[] | 是 | 当前 run 计划执行的大师列表 |

### 5.4 phase 1 约束

1. `request.json` 本次**不做 top-level 重构**。
2. 多市场 / 多维度语义不直接压进 `request.json`。
3. 如未来确需升级，应单独开 `request.json v2` 迁移，不在本轮 schema freeze 里偷偷改。

### 5.5 `request.json` 字段存在性冻结

| 字段 | 存在级别 | 缺省处理 |
|---|---|---|
| `schema_version` | `R0` | 不可缺省 |
| `tickers` | `R0` | 不可缺省；必须显式给出非空列表 |
| `start_date` | `R0` | 不可缺省 |
| `end_date` | `R0` | 不可缺省 |
| `selected_analysts` | `R0` | 不可缺省；即使未来允许空跑，也必须显式给出 |

结论：
- `request.json` **没有可自动补默认值的顶层字段**。
- 这一层宁可报错，也不要偷偷补默认，避免入口语义漂移。
---

## 6. `artifact_index.json` schema

### 6.1 顶层结构

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "run_id": "run_xxx",
  "generated_at": "2026-04-17T15:10:00+08:00",
  "request_ref": "request.json",
  "shared_snapshot_ref": "shared_snapshot.json",
  "artifacts": []
}
```

### 6.2 `artifacts[]` 单条结构

```json
{
  "artifact_id": "D9.news_events",
  "dimension_id": "D9",
  "title": "新闻 / 公告 / 事件摘要",
  "format": "markdown",
  "path": "dimensions/D9_news_events.md",
  "execution_role": "llm_ready_context",
  "coverage_status": "partial",
  "included_in_shared_snapshot": true,
  "included_in_rule_packets": ["news_sentiment_analyst", "sentiment_analyst"],
  "sources": ["mx-search", "mx-data"],
  "as_of": "2026-04-17T15:00:00+08:00"
}
```

### 6.3 字段冻结

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `artifact_id` | string | 是 | 如 `D1.quote_snapshot` |
| `dimension_id` | string | 是 | `D1` ~ `D17` |
| `title` | string | 是 | artifact 名称 |
| `format` | string | 是 | `json` / `markdown` |
| `path` | string | 是 | 相对 run 目录路径 |
| `execution_role` | string | 是 | 见枚举 |
| `coverage_status` | string | 是 | 见枚举 |
| `included_in_shared_snapshot` | boolean | 是 | 是否被 snapshot 汇总 |
| `included_in_rule_packets` | string[] | 是 | 会消费该 artifact 的 master 列表 |
| `sources` | string[] | 是 | provider 简名列表 |
| `as_of` | string | 是 | 数据观测时间 |

### 6.4 `artifact_index.json` 字段存在性冻结

#### 顶层字段

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `schema_version` | `R0` | 无 |
| `run_id` | `R0` | 无 |
| `generated_at` | `R0` | 无 |
| `request_ref` | `R0` | 无 |
| `shared_snapshot_ref` | `R0` | 无 |
| `artifacts` | `R1` | `[]` |

#### `artifacts[]` 单条字段

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `artifact_id` | `R0` | 无 |
| `dimension_id` | `R0` | 无 |
| `title` | `R0` | 无 |
| `format` | `R0` | 无 |
| `path` | `R0` | 无 |
| `execution_role` | `R0` | 无 |
| `coverage_status` | `R0` | 无（不得靠默认掩盖覆盖状态） |
| `included_in_shared_snapshot` | `R0` | 无（必须显式 true/false） |
| `included_in_rule_packets` | `R1` | `[]` |
| `sources` | `R1` | `[]` |
| `as_of` | `R0` | 无 |

补充纪律：
- `artifact_index.json` 是 **发现层 / 编排层索引**，不是 child master 的直接分析输入。
- orchestration / packet builder 可以读取 `artifact_index.json` 做 artifact 发现与路由；child master 不应把它当成“目录浏览器”。

### 6.5 `shared_canonical_identity_registry.json`（共享资产）

### 6.5.1 定位与路径

- 这是 **run 外共享资产**，默认路径冻结为：`artifacts/shared/shared_canonical_identity_registry.json`
- 它不挂在 `artifacts/runs/<run_id>/` 内，不属于任何单次 run 的私有产出
- 写入责任归 **identity builder / adapter onboarding 层**；artifact builder、packet builder、child master 一律只读

### 6.5.2 顶层结构

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "generated_at": "2026-04-17T15:05:00+08:00",
  "records": [
    {
      "canonical_id": "equity.cn.600519",
      "symbol": "SH600519",
      "display_name": "贵州茅台",
      "asset_type": "equity",
      "market": "cn_a",
      "exchange": "SSE",
      "provider_symbols": {
        "akshare": "600519",
        "efinance": "600519"
      },
      "primary_source": "akshare",
      "fallback_sources": ["efinance"],
      "snapshot_capability": true,
      "history_capability": true,
      "updated_at": "2026-04-17T15:00:00+08:00"
    }
  ]
}
```

### 6.5.3 字段冻结

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema_version` | string | 是 | 共享 registry 版本 |
| `generated_at` | string | 是 | registry 生成时间 |
| `records` | object[] | 是 | registry 记录列表 |
| `records[].canonical_id` | string | 是 | 全局稳定主键 |
| `records[].symbol` | string | 是 | 统一展示码 |
| `records[].display_name` | string | 是 | 展示名 |
| `records[].asset_type` | string | 是 | 资产类型 |
| `records[].market` | string | 是 | 市场 |
| `records[].exchange` | string | 否 | 交易所 |
| `records[].provider_symbols` | object | 是 | provider 原始 symbol map |
| `records[].primary_source` | string | 是 | 当前主源 |
| `records[].fallback_sources` | string[] | 是 | fallback 源 |
| `records[].snapshot_capability` | boolean | 是 | 是否支持 snapshot |
| `records[].history_capability` | boolean | 是 | 是否支持 history |
| `records[].updated_at` | string | 是 | 该记录最近更新时间 |

### 6.5.4 使用纪律

- `dimensions/*.json`、`shared_snapshot.json`、`rule_packet.json` 只保留最小 identity 片段：`canonical_id` / `symbol` / `display_name`
- `provider_symbols` 不得被重新散落回各维度 artifact；如确需回查，统一回 registry
- 跨维度 join、packet build 与 provider 替换，默认按 `canonical_id` 连接

---

## 7. `shared_snapshot.json` schema

### 7.1 兼容策略

`shared_snapshot.json` 是 `invest-analysis` 当前最核心的数据快照文件。

因此 phase 1 冻结原则是：

> **保留现有 top-level 结构，新增能力优先通过嵌套 additive 字段接入。**

也就是说：
- 保留现有 `market_data` / `financial_data` / `news_or_sentiment` / `metadata` / `data_sources` / `coverage`
- 不把它重构成另一个完全不同的“维度总索引 JSON”
- 多市场、多维度文件引用如需加入，优先挂到 `metadata` / `coverage` 这类兼容位置

### 7.2 顶层结构（兼容现状 + 最小增量）

```json
{
  "schema_version": "2026-04-10.round-one",
  "run_id": "run_xxx",
  "request_ref": "request.json",
  "generated_at": "2026-04-17T15:15:00+08:00",
  "market_data": {},
  "financial_data": {},
  "news_or_sentiment": {},
  "metadata": {
    "run_id": "run_xxx",
    "ticker": "NVDA",
    "selected_analysts": ["warren_buffett", "technical_analyst"],
    "snapshot_immutable": true,
    "shared_inputs_precomputed": true,
    "packet_builders_must_remain_snapshot_only": true,
    "target_context": {},
    "dimension_artifacts": []
  },
  "data_sources": {},
  "coverage": {
    "ticker": "NVDA",
    "request_window": {
      "start_date": "2025-01-01",
      "end_date": "2025-03-31"
    },
    "datasets": {},
    "dimensions": {
      "D1": "full",
      "D2": "full",
      "D9": "partial"
    }
  }
}
```

### 7.3 顶层字段冻结

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema_version` | string | 是 | 保持现有 `2026-04-10.round-one` |
| `run_id` | string | 是 | 当前 run id |
| `request_ref` | string | 是 | 相对路径，通常为 `request.json` |
| `generated_at` | string | 是 | snapshot 生成时间 |
| `market_data` | object | 是 | 保持现有主分组 |
| `financial_data` | object | 是 | 保持现有主分组 |
| `news_or_sentiment` | object | 是 | 保持现有主分组 |
| `metadata` | object | 是 | 保持现有 metadata，并允许兼容扩展 |
| `data_sources` | object | 是 | provider / inventory / 来源说明 |
| `coverage` | object | 是 | 数据覆盖情况 |

### 7.4 phase 1 允许的兼容增量

#### A. `metadata.target_context`

用于挂接多市场语义，但不破坏现有 master 对 `metadata.ticker` 的依赖。

```json
{
  "target_context": {
    "market": "cn_a",
    "asset_type": "equity",
    "canonical_id": "equity.cn.600519",
    "symbol": "SH600519",
    "display_name": "贵州茅台",
    "exchange": "SSE"
  }
}
```

#### B. `metadata.dimension_artifacts`

用于记录分维度文件引用，但不要求 child master 直接绕过 snapshot 去读全部 sidecar。

```json
[
  {
    "dimension_id": "D9",
    "artifact_id": "D9.news_events",
    "path": "dimensions/D9_news_events.md",
    "format": "markdown"
  }
]
```

#### C. `coverage.dimensions`

用于补充维度级 coverage map；与现有 `coverage.datasets` 并存，不替代。

### 7.5 共享视图纪律

1. `shared_snapshot.json` 仍然是**共享分析视图**，不是空索引。
2. 大段正文、研报原文、长新闻列表，不直接灌进 snapshot 顶层。
3. D9 / D10 / D11 的详细正文留在 Markdown 文件；snapshot 只放摘要和引用。
4. 多市场 / 多维度扩展必须优先走**additive nested fields**，不要改掉现有主骨架。
5. `shared_snapshot.json` 可以向 packet builder 暴露维度引用，但这**不等于**授权 child master 任意扫描 `dimensions/` 全目录。
6. child master 默认直接消费 `rule_packet.json`，必要时再参考 `shared_snapshot.json`；如果需要原始维度 artifact，必须走 `input_refs.artifacts` 的显式白名单。
7. 兼容字段 `metadata.packet_builders_must_remain_snapshot_only` 当前应理解为：**child 侧的消费路径必须保持 packet / snapshot 主导**；它不禁止 packet builder 在构建阶段读取被显式选中的 `dimensions/*` artifact。

### 7.6 `shared_snapshot.json` 字段存在性冻结

#### 顶层字段

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `schema_version` | `R0` | 无 |
| `run_id` | `R0` | 无 |
| `request_ref` | `R0` | 无 |
| `generated_at` | `R0` | 无 |
| `market_data` | `R1` | `{}` |
| `financial_data` | `R1` | `{}` |
| `news_or_sentiment` | `R1` | `{}` |
| `metadata` | `R0` | 无 |
| `data_sources` | `R1` | `{}` |
| `coverage` | `R0` | 无 |

#### `metadata` 下

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `run_id` | `R0` | 无 |
| `ticker` | `R0` | 无 |
| `selected_analysts` | `R0` | 无 |
| `snapshot_immutable` | `R0` | 无 |
| `shared_inputs_precomputed` | `R0` | 无 |
| `packet_builders_must_remain_snapshot_only` | `R0` | 无 |
| `target_context` | `R1` | `{}` |
| `dimension_artifacts` | `R1` | `[]` |

#### `coverage` 下

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `ticker` | `R0` | 无 |
| `request_window` | `R0` | 无 |
| `datasets` | `R1` | `{}` |
| `dimensions` | `R1` | `{}` |

---

## 8. 维度 JSON 文件 schema

以下各节只定义 `data` 字段的专属结构；其余顶层字段统一继承通用 envelope。

这里的冻结策略不是“现在就把所有 leaf field 一次性穷举完”，而是：

1. **先保证块级结构完整**：必须覆盖 PRD 矩阵中该维度的全部子语义
2. **再冻结最小必需字段**：保证 packet builder 与 LLM 分析链路可直接消费
3. **API 无直接证据的字段不强冻**：不能把拿不到的字段伪装成上游稳定直出字段
4. **不丢需求**：当前拿不到、但业务上仍想保留的字段，只保留在文档说明中标注为“延后候选（deferred candidates）”，不进入运行时 artifact 字段
5. **最后预留优雅扩展位**：允许后续在既有 block 下补字段，避免反复推倒重来

因此以下 schema 应理解为：
- **block-complete**
- **leaf-minimum-required**
- **api-evidence-first**
- 允许在 `data.derived_metrics`、`data.derived_summary`、`data.extensions` 或既有 block 下做 additive 扩展

### 8.0 字段状态约定

| 状态 | 含义 | phase 1 处理 |
|---|---|---|
| `hard_frozen` | 已有较强 API / 文档证据，或属于稳定基础字段 | 进入最小必需字段 |
| `derived_optional` | 可通过本地计算 / 摘要 / 规则映射得到，但不是上游稳定直出 | 不进最小必需字段；如实现，可放入 `derived_metrics` / `derived_summary` |
| `deferred_candidate` | 当前 API 无直接证据，但业务上仍值得保留 | 不强冻、不删除，保留在文档说明中，后续另寻实现路径 |

### 8.0.1 `dimensions/*.json` 的字段存在性与默认值冻结

#### 顶层 envelope

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `schema_version` | `R0` | 无 |
| `run_id` | `R0` | 无 |
| `artifact_id` | `R0` | 无 |
| `dimension_id` | `R0` | 无 |
| `title` | `R0` | 无 |
| `generated_at` | `R0` | 无 |
| `target` | `R0` | 无 |
| `time_range` | `R0` | 无 |
| `coverage_status` | `R0` | 无（必须显式给出） |
| `sources` | `R1` | `[]` |
| `summary.one_liner` | `R0` | 无 |
| `summary.key_points` | `R1` | `[]` |
| `summary.numeric_highlights` | `R1` | `{}` |
| `data` | `R0` | 无 |
| `missing_data_flags` | `R1` | `[]` |
| `uncertainty_flags` | `R1` | `[]` |

#### `target_context`

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `market` | `R0` | 无 |
| `asset_type` | `R0` | 无 |
| `canonical_id` | `R0` | 无 |
| `symbol` | `R0` | 无 |
| `display_name` | `R0` | 无 |
| `exchange` | `O1` | 省略优先 |
| `currency` | `O1` | 省略优先 |
| `timezone` | `O1` | 省略优先 |

#### `time_range`

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `start_date` | `R0` | 无 |
| `end_date` | `R0` | 无 |
| `as_of` | `R0` | 无 |

#### `data` 内部通用纪律

1. **凡已在 schema 中声明的顶层 block，默认按 `R2` 处理。** 也就是 block 必须存在，leaf 可以为 `null`。
2. **数组类 block 默认 `[]`，不填 `null`。**
3. **已声明 leaf 的对象 block，叶子默认 `null`，不用 `0` / `""` / `false` 伪装未知。**
4. **尚未冻结 leaf 的保留 block，可先用 `{}`。** 典型如 `auction_summary`、`breadth_metrics`、`constituent_snapshot` 这类 phase 1 仍保留扩展空间的对象。
5. **`derived_metrics` / `derived_summary` 若已在该维度 schema 中声明，则 block 必须存在，leaf 默认 `null`。**
6. **只有 `extensions` / `raw_refs` / 后续明确声明的附加位，才允许整块省略。**

### 8.1 `D1_quote_snapshot.json`

```json
{
  "data": {
    "quote": {
      "last_price": 1723.5,
      "prev_close": 1702.56,
      "open": 1710.0,
      "high": 1728.0,
      "low": 1708.5,
      "change_abs": 20.94,
      "change_pct": 1.23,
      "volume": 1234567,
      "amount": 2100000000
    },
    "session": {
      "status": "closed",
      "limit_up": null,
      "limit_down": null
    },
    "market_micro": {
      "turnover_rate": 0.84,
      "amplitude_pct": 1.14,
      "bid_ask_spread_pct": null
    }
  }
}
```

### 8.2 `D2_price_window.json`

```json
{
  "data": {
    "granularity": "1d",
    "bars": [
      {
        "ts": "2026-04-17",
        "open": 1710.0,
        "high": 1728.0,
        "low": 1708.5,
        "close": 1723.5,
        "volume": 1234567,
        "amount": 2100000000
      }
    ],
    "window_stats": {
      "return_pct": 3.5,
      "max_drawdown_pct": -2.1,
      "avg_volume": 1100000,
      "volatility_proxy": 0.18
    }
  }
}
```

冻结要求：
- `bars` 数量按 phase 1 需求限制，不做超长历史仓
- `granularity` 允许：`1d` / `1m` / `5m`

### 8.3 `D3_fundamentals.json`

```json
{
  "data": {
    "company_profile": {
      "entity_name": "贵州茅台",
      "short_name": "贵州茅台",
      "industry": "白酒",
      "business_summary": "...",
      "listing_date": "2001-08-27",
      "website": "https://..."
    },
    "financial_highlights": {
      "revenue_ttm": 174500000000,
      "net_income_ttm": 85100000000,
      "gross_margin_ttm": 0.91,
      "roe_ttm": 0.34,
      "debt_to_equity": 0.12
    },
    "statement_highlights": [
      {
        "report_period": "2025-12-31",
        "revenue": 170000000000,
        "net_income": 84000000000,
        "operating_cash_flow": 91000000000
      }
    ],
    "derived_metrics": {
      "free_cash_flow_ttm": 73000000000,
      "free_cash_flow": 72000000000
    }
  }
}
```

冻结说明：
- `company_profile`、`financial_highlights`、`statement_highlights` 的主体 block 继续冻结
- `free_cash_flow_ttm`、`free_cash_flow` 先按 `derived_optional` 处理，不作为上游直出最小必需字段

### 8.4 `D4_valuation_ratios.json`

```json
{
  "data": {
    "current": {
      "pe_ttm": 25.4,
      "pb": 8.2,
      "ps_ttm": 12.1
    },
    "history": [
      {
        "date": "2026-04-17",
        "pe_ttm": 25.4,
        "pb": 8.2,
        "ps_ttm": 12.1
      }
    ],
    "derived_metrics": {
      "ev_ebitda": null,
      "fcf_yield": null
    }
  }
}
```

冻结说明：
- phase 1 硬冻结：`pe_ttm / pb / ps_ttm` 及其 history
- `ev_ebitda`、`fcf_yield` 不再强冻为必需叶子，先作为 `derived_optional`
- 若后续找到稳定 API 或可靠计算链，再升级为正式字段

### 8.5 `D5_industry_board_concept.json`

```json
{
  "data": {
    "classifications": {
      "industry": ["白酒"],
      "boards": ["消费白马"],
      "concepts": ["高端消费"]
    },
    "peer_snapshot": [
      {
        "symbol": "SZ000858",
        "name": "五粮液",
        "change_pct": 0.85,
        "pe_ttm": 21.3
      }
    ],
    "board_metrics": {
      "board_change_pct": 1.02,
      "leader_symbol": "SH600519"
    }
  }
}
```

### 8.6 `D6_fund_flow.json`

```json
{
  "data": {
    "security_flow": {
      "main_net_inflow": 320000000,
      "super_large_order_net_inflow": 180000000,
      "large_order_net_inflow": 90000000
    },
    "board_flow": {
      "board_name": "白酒",
      "board_net_inflow": 1200000000
    },
    "market_flow": {
      "northbound_net_inflow": null,
      "market_main_net_inflow": 3500000000
    }
  }
}
```

### 8.7 `D7_market_structure.json`

```json
{
  "data": {
    "trading_seats": [
      {
        "seat_name": "机构专用",
        "trade_date": "2026-04-17",
        "net_buy": 95000000
      }
    ],
    "northbound": {
      "holding_value": 12000000000,
      "holding_change": 300000000
    },
    "margin_financing_securities_lending": {
      "financing_balance": 2800000000,
      "balance_change": 120000000,
      "securities_lending_balance": null
    },
    "longhubang": [
      {
        "trade_date": "2026-04-17",
        "reason": "日涨幅偏离值达7%",
        "net_buy": 95000000
      }
    ],
    "shareholder_changes": [
      {
        "holder_name": "...",
        "change_type": "减持",
        "shares_changed": 1200000
      }
    ],
    "pledge": {
      "pledged_ratio": 0.0
    }
  }
}
```

冻结要求：
- D7 必须完整覆盖：**交易席位 / 北向 / 融资融券 / 龙虎榜 / 增减持 / 质押** 六类子语义
- 叶子字段可继续补充，但顶层 block 不应缺块

### 8.8 `D8_market_heat.json`

```json
{
  "data": {
    "heat_rank": {
      "rank": 5
    },
    "market_breadth": {
      "advancers": 3200,
      "decliners": 1800,
      "limit_up_count": 78,
      "limit_down_count": 6
    },
    "derived_metrics": {
      "heat_score": null,
      "theme_heat": null,
      "discussion_heat": null
    }
  }
}
```

冻结说明：
- `rank` 与 breadth 统计可作为 phase 1 主冻结对象
- `score / theme_heat / discussion_heat` 不强冻为 API 直出字段，先作为 `derived_optional`

### 8.9 `D12_event_rule_metadata.json`

```json
{
  "data": {
    "actions": [
      {
        "action_type": "dividend",
        "announcement_date": "2026-04-15",
        "effective_date": "2026-05-10",
        "description": "每10股派30元"
      }
    ],
    "earnings_calendar": {
      "last_report_date": "2026-03-31"
    },
    "contract_specs": {
      "contract_multiplier": null,
      "price_tick": null,
      "delivery_month": null
    },
    "rolling_schedule": {
      "main_contract_switch_date": null,
      "next_main_contract": null
    },
    "delivery_rules": {
      "delivery_mode": null,
      "last_delivery_date": null
    },
    "trading_rules": {
      "lot_size": 100
    },
    "derived_metrics": {
      "next_report_date": null,
      "price_limit_pct": null
    }
  }
}
```

冻结要求：
- D12 必须完整覆盖：**公司行为 / 财报日历 / 合约规格 / 换月 / 交割 / 制度规则**
- 股票场景下 `contract_specs` / `rolling_schedule` / `delivery_rules` 可为 null block，但结构要预留
- `next_report_date`、`price_limit_pct` 先按 `derived_optional` / `rule_mapped` 处理，不强冻为上游直出字段

### 8.10 `D13_commodity_special.json`

```json
{
  "data": {
    "inventory": {
      "latest_value": 120000,
      "unit": "吨",
      "change_wow": -0.03
    },
    "basis": {
      "latest_basis": 85.0,
      "basis_rate": 0.012
    },
    "warehouse_receipts": {
      "latest_count": 1800,
      "change_wow": 120
    },
    "delivery": {
      "near_month_pressure": "low"
    }
  }
}
```

### 8.11 `D14_index_benchmark.json`

```json
{
  "data": {
    "broad_market_benchmarks": {
      "sse_composite": {
        "last_price": 4093.25,
        "change_pct": -0.32,
        "turnover_cny": 1234396207619,
        "volume_shares": 671166092
      },
      "szse_component": {
        "last_price": 15043.45,
        "change_pct": -0.88,
        "turnover_cny": 1570096212349,
        "volume_shares": 761022818
      },
      "chinext_index": {
        "last_price": 3720.25,
        "change_pct": -0.87,
        "turnover_cny": 745896070643,
        "volume_shares": 240499020
      },
      "star50_index": {
        "last_price": 1432.59,
        "change_pct": -1.28,
        "turnover_cny": 96366136986,
        "volume_shares": 11446540
      },
      "bse_50_index": {
        "last_price": 1378.03,
        "change_pct": -3.04,
        "turnover_cny": 19065160000,
        "volume_shares": 7516551
      }
    },
    "style_benchmarks": {
      "csi_2000_index": {
        "last_price": 3485.39,
        "change_pct": -1.59,
        "turnover_cny": 599510100000,
        "volume_shares": 372202242
      },
      "growth_index": {
        "last_price": 3916.58,
        "change_pct": -0.43,
        "turnover_cny": 237320786193,
        "volume_shares": 62737680
      },
      "value_index": {
        "last_price": 4599.36,
        "change_pct": 0.15,
        "turnover_cny": 132241255271,
        "volume_shares": 131723586
      },
      "dividend_index": {
        "last_price": 3284.40,
        "change_pct": 0.70,
        "turnover_cny": 39801230380,
        "volume_shares": 38930563
      }
    },
    "internal_regime_observation": {
      "growth_vs_value_change_spread_pct": -0.58,
      "dividend_vs_growth_change_spread_pct": 1.13,
      "dominant_style_hint": "dividend_over_growth",
      "market_regime_hint": "style_split"
    }
  }
}
```

冻结说明：
- D14 A 股当前正式冻结为 **宽基 benchmark + 风格 benchmark + 内部 regime 观察** 三块，不再冻结 breadth / constituent / percentile 扩写
- 风格代理正式固定为：`growth_index = 全指成长(000057)`、`value_index = 全指价值(000058)`、`dividend_index = 红利指数(000015)`
- `internal_regime_observation.*` 全部视为本地派生，不得伪装成上游稳定直出字段
- D14 只服务**目标市场内部** benchmark / regime，不承载全球 cross-market 指标；外部联动转入 D17

### 8.12 `D15_convertible_bond_linkage.json`

```json
{
  "data": {
    "mapping": {
      "stock_symbol": "SH600519",
      "convertible_bond_symbol": null,
      "is_applicable": false
    },
    "convertible_snapshot": {
      "last_price": null,
      "amount": null
    },
    "premium_metrics": {
      "conversion_value": null,
      "conversion_premium_pct": null
    },
    "linkage_summary": {
      "signal": "not_applicable"
    }
  }
}
```

冻结要求：
- 若维度不适用，`mapping.is_applicable=false`
- 不得把 `not_applicable` 伪装成抓取失败

### 8.13 `D17_global_regime_factor_board.json`

```json
{
  "data": {
    "equity_indices": [
      {
        "canonical_id": "index.us.sp500",
        "symbol": "^GSPC",
        "display_name": "S&P 500",
        "target_market": "us",
        "region": "US",
        "price_like": {
          "latest_value": 5188.0,
          "change_5d": -0.82,
          "change_20d": 1.74,
          "change_60d": 6.21,
          "vs_ma20_pct": -0.34,
          "vs_ma60_pct": 2.15
        },
        "provider": "yfinance"
      }
    ],
    "index_futures": [
      {
        "canonical_id": "futures.us.es_continuous",
        "symbol": "ES=F",
        "display_name": "E-mini S&P 500",
        "region": "US",
        "last": 5231.25,
        "change_pct": -0.64,
        "provider": "akshare"
      }
    ],
    "volatility": {
      "vix": {
        "canonical_id": "vol.us.vix",
        "symbol": "^VIX",
        "display_name": "CBOE Volatility Index",
        "last": 18.2,
        "change_pct": 1.4,
        "provider": "yfinance"
      }
    },
    "fx": {
      "dxy": {
        "canonical_id": "fx.us.dxy",
        "symbol": "DXY",
        "display_name": "US Dollar Index",
        "last": 104.6,
        "change_pct": 0.21,
        "is_proxy": false,
        "provider": "akshare"
      },
      "broad_usd_proxy": {
        "canonical_id": "fx.us.broad_usd_proxy",
        "symbol": "DTWEXBGS",
        "display_name": "Broad USD Index Proxy",
        "series": "DTWEXBGS",
        "last": 123.4,
        "change_pct": 0.08,
        "is_proxy": true,
        "provider": "fred"
      }
    },
    "rates": {
      "us2y": {
        "canonical_id": "rate.us.2y",
        "symbol": "UST2Y",
        "display_name": "US 2Y Treasury Yield",
        "series": "DGS2",
        "last": 4.71,
        "unit": "pct",
        "provider": "fred"
      },
      "us10y": {
        "canonical_id": "rate.us.10y",
        "symbol": "UST10Y",
        "display_name": "US 10Y Treasury Yield",
        "series": "DGS10",
        "last": 4.32,
        "unit": "pct",
        "provider": "fred"
      }
    },
    "commodities": [
      {
        "canonical_id": "commodity.xauusd.futures",
        "symbol": "GC=F",
        "display_name": "Gold",
        "category": "precious_metal",
        "last": 2388.2,
        "change_pct": 0.45,
        "provider": "akshare"
      },
      {
        "canonical_id": "commodity.brent.futures",
        "symbol": "BZ=F",
        "display_name": "Brent",
        "category": "energy",
        "last": 84.6,
        "change_pct": -0.37,
        "provider": "akshare"
      }
    ],
    "etf_flows": [
      {
        "canonical_id": "etf.us.gld",
        "symbol": "GLD",
        "display_name": "SPDR Gold Shares",
        "metric": "holdings_ton",
        "latest_value": 874.3,
        "change_1d": -1.2,
        "as_of_date": "2026-04-17",
        "provider": "jin10_datacenter_etf"
      }
    ],
    "relative_value_factors": {
      "gold_silver_ratio": 79.6,
      "us10y_minus_us2y_bps": -39,
      "brent_wti_spread": 3.3
    },
    "derived_metrics": {
      "global_risk_mode": null,
      "asia_open_pressure": null,
      "commodity_shock_signal": null
    }
  }
}
```

冻结说明：
- D17 是 **global regime / factor board** 层，不是目标市场内部 benchmark 层
- D17 主文件必须与专项补充设计保持一致，至少覆盖：`equity_indices`、`index_futures`、`volatility`、`fx`、`rates`、`commodities`、`etf_flows`、`relative_value_factors`
- D17 条目默认与共享 canonical identity / instrument registry 对齐；artifact 内只保留最小 identity 片段：`canonical_id` / `symbol` / `display_name`
- `equity_indices` 必须显式保留 `target_market`：普通全球指数写 `global`，bridge index 写 `cn` / `hk` / `us`
- D14 / D17 如存在重复 bridge indices，D17 仍归 `equity_indices` 块，不单独新开 top-level block
- `equity_indices` 的 `price_like` 机械派生窗口冻结为：`latest_value` / `change_5d` / `change_20d` / `change_60d` / `vs_ma20_pct` / `vs_ma60_pct`
- `rates` 以 FRED 为官方主腿；`fx.dxy` 当前可由 `akshare` 承接 spot，但 exact `DXY` history 仍属 partial / unresolved
- `etf_flows` 与 `relative_value_factors` 不得继续省略，否则 D17 会退回成旧的“macro markers 杂糅块”
- `global_risk_mode` 等标签先视为 `derived_optional`

---

## 9. D9 / D10 / D11 / D16 JSON sidecar schema

### 9.1 `D9_news_events_index.json`

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "run_id": "run_xxx",
  "artifact_id": "D9.news_events_index",
  "dimension_id": "D9",
  "entries": [
    {
      "event_id": "evt_001",
      "date": "2026-04-17",
      "event_type": "news",
      "title": "...",
      "source": "证券时报",
      "md_anchor": "#evt_001"
    }
  ],
  "derived_metrics": {
    "importance": null
  }
}
```

冻结说明：
- `event_id/date/event_type/title/source/md_anchor` 可作为 phase 1 主冻结字段
- `importance` 先视为本地评分 / 排序结果，不强冻为上游直出字段

### 9.2 `D10_research_index.json`

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "run_id": "run_xxx",
  "artifact_id": "D10.research_index",
  "dimension_id": "D10",
  "entries": [
    {
      "report_id": "rpt_001",
      "date": "2026-04-17",
      "institution": "中信证券",
      "rating": "buy",
      "md_anchor": "#rpt_001"
    }
  ],
  "derived_metrics": {
    "target_price": null
  }
}
```

冻结说明：
- `date/institution/rating` 可作为 phase 1 主冻结字段
- `target_price` 当前证据不够硬，先降级为 `derived_optional`；若后续仍想保留，只在文档说明中标注为 `deferred_candidate`

### 9.3 `D11_sentiment_scores.json`

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "run_id": "run_xxx",
  "artifact_id": "D11.sentiment_scores",
  "dimension_id": "D11",
  "coverage_status": "partial",
  "coverage_window": {
    "start": "2026-04-14T15:00:00+08:00",
    "end": "2026-04-17T15:00:00+08:00"
  },
  "source_breakdown": [
    {
      "source": "reuters",
      "type": "news",
      "item_count": 36,
      "effective_item_count": 24
    },
    {
      "source": "xueqiu",
      "type": "social",
      "item_count": 180,
      "effective_item_count": 95
    }
  ],
  "top_topics": [
    {
      "topic": "业绩超预期",
      "topic_scope": "target_linked",
      "stance": "bullish",
      "mention_count": 84
    },
    {
      "topic": "风险偏好回升",
      "topic_scope": "market_wide",
      "stance": "bullish",
      "mention_count": 51
    }
  ],
  "linked_d9_event_ids": ["evt_001"],
  "derived_metrics": {
    "overall_sentiment": null,
    "social_sentiment": null,
    "news_sentiment": null,
    "buzz_level": null,
    "controversy_level": null,
    "confidence": null
  },
  "uncertainty_flags": [
    "source_bias_possible",
    "bot_noise_possible"
  ]
}
```

冻结说明：
- D11 phase 1 采用 **digest-first** 设计：主文件是 `D11_sentiment_digest.md`，sidecar 只负责给 packet builder / snapshot 提供紧凑可裁信息
- `coverage_window` 默认按 **72h rolling** 理解；若后续按市场交易时段细化，只视为实现优化
- `top_topics`、`source_breakdown`、`linked_d9_event_ids` 可作为 phase 1 的主冻结对象；其中 `top_topics` 应支持 `target_linked` / `market_wide` 双区语义
- `source_breakdown` 默认体现 **news main leg + social enhancement**，不把社交噪音误写成唯一主语
- `overall_sentiment`、`social_sentiment`、`news_sentiment`、`buzz_level`、`controversy_level`、`confidence` 一律先视为 `derived_optional`
- D11 是**舆情解释层**，不是 D9 的原始新闻事件流，也不是 D12 的制度 / 公司行为元数据层
- A 股 / 港股如无稳定来源，可允许 `coverage_status=missing|partial`；不能为了“看起来完整”伪造分数

### 9.4 `D16_external_macro_events_index.json`

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "run_id": "run_xxx",
  "artifact_id": "D16.external_macro_events_index",
  "dimension_id": "D16",
  "coverage_status": "partial",
  "entries": [
    {
      "event_id": "ext_evt_001",
      "event_time": "2026-04-17T22:30:00+00:00",
      "region": "Middle East",
      "category": "geopolitical",
      "title": "...",
      "source": "Reuters",
      "impact_channels": ["oil", "risk_sentiment"],
      "affected_markets": ["cn_a", "hk", "us", "commodity_futures"],
      "md_anchor": "#ext_evt_001"
    }
  ],
  "derived_metrics": {
    "global_risk_bias": null,
    "urgency_score": null
  },
  "uncertainty_flags": [
    "headline_interpretation_risk"
  ]
}
```

冻结说明：
- D16 phase 1 采用 **digest-first** 设计：主文件是 `D16_external_macro_geopolitical_context.md`，sidecar 只负责给 packet builder / snapshot 提供紧凑可裁信息
- D16 主 Markdown 的固定 section skeleton 至少包含：`本轮外部冲击总览`、`宏观发布与 jiedu`、`政策 / 地缘 / 风险事件`、`holiday / 时间上下文`、`长文解释与背景补证`
- `event_time`、`region`、`category`、`impact_channels`、`affected_markets`、`md_anchor` 可作为 phase 1 的主冻结字段
- sidecar 里的每条 `entries[]` 都必须能回链到主 Markdown 的 `md_anchor`
- D16 是**外部冲击解释层**，不是 D9 的目标事件流，也不是 D17 的结构化市场联动快照
- `global_risk_bias`、`urgency_score` 一律先视为 `derived_optional`

### 9.5 D9 / D10 / D11 / D16 sidecar 的字段存在性冻结

#### D9 / D10 共通规则

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `schema_version` | `R0` | 无 |
| `run_id` | `R0` | 无 |
| `artifact_id` | `R0` | 无 |
| `dimension_id` | `R0` | 无 |
| `entries` | `R1` | `[]` |
| `derived_metrics.*` | `R2` | `null` |

#### D11 sidecar

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `schema_version` | `R0` | 无 |
| `run_id` | `R0` | 无 |
| `artifact_id` | `R0` | 无 |
| `dimension_id` | `R0` | 无 |
| `coverage_status` | `R1` | `missing` |
| `coverage_window` | `O1` | 省略优先 |
| `source_breakdown` | `R1` | `[]` |
| `top_topics` | `R1` | `[]` |
| `linked_d9_event_ids` | `R1` | `[]` |
| `derived_metrics` | `R2` | block 必留，叶子默认 `null` |
| `uncertainty_flags` | `R1` | `[]` |

#### D16 sidecar

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `schema_version` | `R0` | 无 |
| `run_id` | `R0` | 无 |
| `artifact_id` | `R0` | 无 |
| `dimension_id` | `R0` | 无 |
| `coverage_status` | `R1` | `missing` |
| `entries` | `R1` | `[]` |
| `derived_metrics` | `R2` | block 必留，叶子默认 `null` |
| `uncertainty_flags` | `R1` | `[]` |

补充纪律：
- 如果 `coverage_status = missing`，允许集合字段按空集合补齐。
- 如果 `coverage_status = not_applicable`，必须有明确业务理由，不能把“源没拿到”写成不适用。
- D11 / D16 的 `derived_metrics` 即使全是 `null` 也应保留 block，方便 packet builder 稳定读取。

---

## 10. `rule_packet.json` schema（兼容层冻结）

### 10.1 设计原则

`rule_packet.json` 当前必须优先兼容 `invest-analysis` 现有 runtime。

因此 phase 1 冻结为：

> **保持现有 round-one 核心字段不动，只允许在 `input_refs` 和 `sub_analyses` 内吸收多市场新 artifact。**

### 10.2 顶层结构

```json
{
  "schema_version": "2026-04-10.round-one",
  "master_id": "technical_analyst",
  "ticker": "SH600519",
  "time_range": {
    "start_date": "2026-04-01",
    "end_date": "2026-04-17"
  },
  "input_refs": {
    "request": "request.json",
    "shared_snapshot": "shared_snapshot.json",
    "artifacts": [
      "dimensions/D1_quote_snapshot.json",
      "dimensions/D2_price_window.json"
    ]
  },
  "sub_analyses": {},
  "score": 3.2,
  "max_score": 5.0,
  "preliminary_signal": "positive_with_caution",
  "key_metrics": {},
  "uncertainty_flags": [],
  "missing_data_flags": []
}
```

### 10.3 顶层字段冻结

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema_version` | string | 是 | 暂保持 `2026-04-10.round-one` 兼容值 |
| `master_id` | string | 是 | 大师 id |
| `ticker` | string | 是 | 当前分析主标的 |
| `time_range` | object | 是 | `start_date` / `end_date` |
| `input_refs` | object | 是 | request/shared_snapshot/维度文件引用 |
| `sub_analyses` | object | 是 | deterministic precompute 结果 |
| `score` | number | 是 | 当前 master 评分 |
| `max_score` | number | 是 | 满分 |
| `preliminary_signal` | string | 是 | 现有 signal enum |
| `key_metrics` | object | 是 | 给 child 直接用的关键指标 |
| `uncertainty_flags` | string[] | 是 | 不确定性标记 |
| `missing_data_flags` | string[] | 是 | 缺失标记 |

### 10.4 `rule_packet.json` 字段存在性冻结

| 字段 | 存在级别 | 默认值 |
|---|---|---|
| `schema_version` | `R0` | 无 |
| `master_id` | `R0` | 无 |
| `ticker` | `R0` | 无 |
| `time_range.start_date` | `R0` | 无 |
| `time_range.end_date` | `R0` | 无 |
| `input_refs.request` | `R0` | 无 |
| `input_refs.shared_snapshot` | `R0` | 无 |
| `input_refs.artifacts` | `R1` | `[]` |
| `sub_analyses` | `R1` | `{}` |
| `score` | `R0` | 无 |
| `max_score` | `R0` | 无 |
| `preliminary_signal` | `R0` | 无 |
| `key_metrics` | `R1` | `{}` |
| `uncertainty_flags` | `R1` | `[]` |
| `missing_data_flags` | `R1` | `[]` |

补充纪律：
- `rule_packet.json` 是 child master 的直接喂数文件，**不允许靠省略核心字段来节省篇幅**。
- 如果某个 master 当前没有 `sub_analyses` 或 `key_metrics`，也应保留空对象，而不是省略整个 key。
- child master 默认只读 `rule_packet.json` + `shared_snapshot.json`；如确需查看原始维度文件，必须仅限 `input_refs.artifacts` 中显式列出的那些 artifact。
- `input_refs.artifacts` 是 child 的原始 evidence 白名单，不得把它退化成“把整个 dimensions 目录都塞进去”。

---

## 11. 必须遵守的冻结纪律

1. **现有文件保持兼容 schema_version：**
   - `request.json` → `2026-04-10.round-one`
   - `shared_snapshot.json` → `2026-04-10.round-one`
   - `rule_packet.json` → `2026-04-10.round-one`
2. **新文件使用新 schema_version：**
   - `artifact_index.json` / `dimensions/*.json` / D9-D11 / D16 JSON sidecar → `2026-04-17.multi-market-v1`
3. phase 1 不允许把 `Parquet` 写进 canonical schema 文档作为主交付格式
4. D9 / D10 / D11 / D16 主文件是 Markdown，不是 JSON；JSON sidecar 仅作索引 / 紧凑裁片 / 可选派生分数补充
5. D17 主文件是 JSON，因为它承担结构化 cross-market snapshot，不走 digest-first 主路径
6. `shared_snapshot.json` 必须继续是共享分析视图，不能退化成只有路径的空索引
7. 维度主文件必须与维度编号**一一严格对应**
8. 维度 JSON schema 优先保证 **block 完整性**；叶子字段后续只允许 additive 扩展，不允许随意改 block 语义
9. **当前 API 无直接证据的字段，不得强行冻结为必需字段；可在文档说明中标记为 `deferred_candidate`，但不要把它混进运行时 artifact contract。**
---

## 12. 下一步建议

基于这份 schema freeze，下一步应继续写：

1. `shared_snapshot_builder` 的生成规则
2. `artifact_index.json` 的 validator
3. 各维度 adapter → JSON artifact 的字段映射表
4. `rule_packet_builder` 如何从 `shared_snapshot.json + dimensions/*` 裁出各大师 packet

---

## 13. 一句话收口

这份文档冻结的是：

> **phase 1 多市场每日分析系统里，哪些 JSON 文件是正式执行 contract，以及它们必须长成什么样。**
