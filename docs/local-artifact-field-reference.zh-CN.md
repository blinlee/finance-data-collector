# Finance Data Collector 本地 Artifact 字段冻结参考（D1-D17）

- 状态：Draft for review
- 日期：2026-04-22
- 定位：长期冻结性参考文件
- 当前覆盖范围：先落 A 股 phase-1；文件位置与命名按长期总参考来定，不再挂在某一轮 spec 任务名下
- 配套文档：
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
  - `docs/2026-04-21-ah-v2-frozen-techstack-reference-links.md`
  - `docs/superpowers/specs/2026-04-22-finance-data-collector-a-share-p1-library-swap-design.zh-CN.md`

---

## 0. 这份文件的角色

这份文件不再服务某一轮临时 spec，而是作为：

> **本地 runtime artifact 最终长相的长期冻结参考。**

它解决的核心问题是：

- V2 三件套已经说明了维度语义和文件家族；
- 但还没有把“最终落到本地的文件字段到底长什么样”冻结到足够细；
- 开发时很容易因为字段名、字段层级、sidecar 形态、MD/JSON 分工不清而再次漂移。

所以本文只做一件事：

> **把 D1-D17 的本地落盘形态、字段层级、字段含义、MD/JSON 分工，按长期参考文件的标准写清楚。**

---

## 1. 本文的硬规则

### 1.1 本文里的 JSON 都是 JSONC 说明稿

为了写清字段备注，本文代码块使用 **JSONC**（带 `//` 注释）。

真实落盘到本地的文件必须是：
- 纯 JSON
- 不带注释

### 1.2 统一采用当前 runtime 的 concrete envelope

本文不继续停留在早期 contract 的抽象层，而直接采用当前项目里已经成型的 concrete 持久化模型：

- 结构化维度 → `StructuredDimensionArtifact`
- digest sidecar → `DigestDimensionSidecar`

也就是说：
- 结构化维度统一走 `metadata + state + data`
- digest-first 维度统一走 `Markdown 主文 + JSON sidecar`

### 1.3 默认只保留“接口可直接拿到”的字段

这是本文最重要的冻结原则之一：

- **优先保留上游接口能直接返回的字段**；
- **不鼓励在本地 artifact 中塞大量二次派生、本地计算指标**；
- 本地计算模块（ratio、score、label、percentile、zscore、cross-block spread、综合判断）后续应单独建设，不和采集落盘层混在一起。

允许保留的“已派生字段”只有一类：
- **上游接口本身就直接返回的字段**。

例如：
- `change_pct`
- `pe_ttm`
- `gross_margin_pct`
- `conversion_premium_pct`

这类虽然语义上是“比率/衍生值”，但如果是 provider 直接给的，就仍然属于可落盘字段。

### 1.4 `derived_metrics` 不作为本轮主承载区

为避免混乱，本文冻结如下纪律：

- 结构化主文件中 **不主动设计大量本地 `derived_metrics`**；
- digest sidecar 中 **不主动设计大量条目级/整表级本地 `derived_metrics`**；
- 如果某维度未来确实需要补一个 `derived_metrics` block，默认也应由**独立派生模块**负责，而不是采集模块在落盘时顺手计算。

因此本文的大多数示例里：
- 要么不写 `derived_metrics`
- 要么保留为空对象 `{}` 的保留位

### 1.5 全维度统一验收底线

不管是 JSON 主文件还是 Markdown + JSON sidecar，统一通过线只有一条：

- 数据必须 **真实**；
- 数据必须 **正确**；
- 数据必须 **新鲜**；
- 数据必须 **联网核验**；
- 不能用 placeholder / sample / representative / scaffold / 旧 run payload 糊弄。

---

## 2. 全局文件总表

| 维度 | 本地主文件 | 格式 | 是否有 sidecar | 说明 |
|---|---|---|---|---|
| D1 | `dimensions/D1_quote_snapshot.json` | JSON | 否 | 行情快照 |
| D2 | `dimensions/D2_price_window.json` | JSON | 否 | 历史价格窗口 / intraday |
| D3 | `dimensions/D3_fundamentals.json` | JSON | 否 | 基本面 |
| D4 | `dimensions/D4_valuation_ratios.json` | JSON | 否 | 估值 / 财务比率 |
| D5 | `dimensions/D5_industry_board_concept.json` | JSON | 否 | 行业 / 板块 / 概念 |
| D6 | `dimensions/D6_fund_flow.json` | JSON | 否 | 资金流 |
| D7 | `dimensions/D7_market_structure.json` | JSON | 否 | 市场结构 |
| D8 | `dimensions/D8_market_heat.json` | JSON | 否 | 市场热度 |
| D9 | `dimensions/D9_news_events.md` | Markdown | `D9_news_events_index.json` | 新闻 / 公告 / 事件 digest |
| D10 | `dimensions/D10_research_digest.md` | Markdown | `D10_research_index.json` | 研报 / 评级 / 预测 digest |
| D11 | `dimensions/D11_sentiment_digest.md` | Markdown | `D11_sentiment_scores.json` | 舆情 / 话题 digest |
| D12 | `dimensions/D12_event_rule_metadata.json` | JSON | 否 | 事件 / 制度元数据 |
| D13 | `dimensions/D13_commodity_special.json` | JSON | 否 | 商品专项边界位 |
| D14 | `dimensions/D14_index_benchmark.json` | JSON | 否 | 内部 benchmark / regime 观察 |
| D15 | `dimensions/D15_convertible_bond_linkage.json` | JSON | 否 | 可转债联动 |
| D16 | `dimensions/D16_external_macro_geopolitical_context.md` | Markdown | `D16_external_macro_events_index.json` | 外部冲击解释 digest |
| D17 | `dimensions/D17_global_regime_factor_board.json` | JSON | 否 | 全球因子板 |

---

## 2.1 维度级最终冻结技术栈（与飞书字段明细表对齐）

| 维度 | 最终冻结技术栈 |
|---|---|
| D1 | `akshare`（`trading_status.tradable` 叠加 `交易日历 + akshare`） |
| D2 | `akshare` |
| D3 | `akshare` |
| D4 | `akshare`（`valuation.dividend_yield_ttm_pct` 例外走 `mx-data /api/claw/query`） |
| D5 | `akshare（industry.level3_name 例外走 mx-xuangu）` |
| D6 | `akshare` |
| D7 | `akshare` |
| D8 | `Eastmoney direct route + akshare zt/dt pools + akshare THS tech ranking` |
| D9 | `mx-search + web/media` |
| D10 | `mx-search + public-combo` |
| D11 | `mx-search + web/media` |
| D12 | `akshare` |
| D13 | `N/A（A股 phase-1 frozen as N）` |
| D14 | `akshare` |
| D15 | `akshare` |
| D16 | `Jin10 public-only + multi-search` |
| D17 | `yfinance + FRED + akshare + Jin10 ETF` |

---

## 3. 结构化 JSON 维度的统一 envelope

以下 envelope 适用于：
- D1 / D2 / D3 / D4 / D5 / D6 / D7 / D8 / D12 / D13 / D14 / D15 / D17

```jsonc
{
  "metadata": {
    "artifact_id": "D1.quote_snapshot", // artifact 唯一 ID，建议 <dimension>.<slug>
    "dimension_id": "D1", // 维度编号
    "title": "Quote Snapshot", // 给人看的标题
    "family": "structured_first", // 结构化维度固定写 structured_first
    "path": "dimensions/D1_quote_snapshot.json", // run 目录内相对路径
    "ref": "dimensions/D1_quote_snapshot.json", // 引用路径；当前通常与 path 相同
    "run_id": "run_20260422_600519_xxx", // 本次 run ID
    "generated_at": "2026-04-22T18:30:00+08:00", // 文件生成时间
    "as_of": "2026-04-22T18:29:12+08:00", // 数据观测时点；没有明确值时可空
    "target_context": {
      "canonical_id": "cn_a.equity.600519", // 全系统 join 主键
      "symbol": "600519", // 展示码
      "display_name": "贵州茅台", // 展示名
      "asset_type": "equity", // 资产类型
      "market": "cn_a", // 市场
      "exchange": "SSE", // 交易所，可空
      "currency": "CNY", // 币种，可空
      "timezone": "Asia/Shanghai" // 时区，可空
    }
  },
  "coverage_status": "available", // available / partial / source_gap / not_applicable / not_attempted_yet / gated_before_enablement
  "runtime_mode": "real_fetch", // real_fetch / representative_fixture / deferred_runtime
  "runtime_state": "available", // 运行态说明
  "message": "live data captured successfully", // 一句话运行说明
  "source_providers": ["akshare"], // 真正产出本文件的 provider
  "fixture_source_providers": [], // 只有 fixture/demo 才应非空
  "attempted_providers": ["akshare", "adata"], // 本轮尝试过的 provider
  "provider_attempts": [
    {
      "provider": "akshare", // provider 名
      "route_role": "mainline_public", // mainline_public / gated_fallback / demo_fixture / not_applicable
      "attempted": true, // 是否真的调用过
      "outcome": "available", // available / insufficient / runtime_failed / not_attempted / gated_before_enablement / not_applicable / demo_fixture
      "detail": "quote endpoint returned usable payload" // 细节说明
    }
  ],
  "state": {
    "coverage_status": "available", // 必须与顶层 coverage_status 对齐
    "missing_reasons": [], // 缺块原因，例如 ["orderbook not returned by provider"]
    "uncertainty_flags": [], // 不确定性标记，例如 ["fallback_used", "stale_quote"]
    "fallback": null // fallback 上下文；没用 fallback 则为 null
  },
  "sources": [
    {
      "provider_id": "akshare", // provider ID
      "family_name": "akshare", // provider family
      "role": "primary", // primary / fallback / enrichment
      "activation_policy": "always_on", // 激活策略；实际值以代码枚举为准
      "provenance": "live_public", // 来源性质
      "note": "primary A-share live route" // 补充说明
    }
  ],
  "data": {} // 维度事实主体；本文冻结的重点就在这里
}
```

### 3.1 结构化 envelope 的关键解释

- `metadata.target_context` 是最小 identity 真源，**不要**把 provider 原始 symbol 映射散落回每个 artifact。
- `coverage_status` 描述用户面最终可用性。
- `runtime_state` 描述本次执行过程真实发生了什么。
- `data` 放**事实上游字段**；不要顺手塞本地评分、标签和综合判断。

---

## 4. digest-first 维度 sidecar 的统一 envelope

以下 envelope 适用于：
- D9 / D10 / D11 / D16 的 JSON sidecar

```jsonc
{
  "metadata": {
    "artifact_id": "D9.news_events_index", // sidecar 唯一 ID
    "dimension_id": "D9", // 维度编号
    "title": "News Events Index", // 标题
    "family": "digest_first", // digest sidecar 固定写 digest_first
    "path": "dimensions/D9_news_events_index.json", // sidecar 相对路径
    "ref": "dimensions/D9_news_events_index.json", // sidecar 引用路径
    "digest_ref": "dimensions/D9_news_events.md", // 对应主 Markdown 路径
    "run_id": "run_20260422_600519_xxx", // 本次 run ID
    "generated_at": "2026-04-22T18:30:00+08:00", // 生成时间
    "as_of": "2026-04-22T18:29:12+08:00", // 观测时点
    "target_context": {
      "canonical_id": "cn_a.equity.600519",
      "symbol": "600519",
      "display_name": "贵州茅台",
      "asset_type": "equity",
      "market": "cn_a",
      "exchange": "SSE",
      "currency": "CNY",
      "timezone": "Asia/Shanghai"
    }
  },
  "coverage_status": "available", // available / partial / source_gap / not_applicable
  "runtime_mode": "real_fetch", // real_fetch / representative_fixture / deferred_runtime
  "runtime_state": "available", // 运行态
  "message": "digest and sidecar built from live sources", // 一句话说明
  "source_providers": ["mx-search"], // 真正产出 sidecar 的 provider
  "fixture_source_providers": [],
  "attempted_providers": ["mx-search", "thsdk"],
  "provider_attempts": [
    {
      "provider": "mx-search",
      "route_role": "mainline_public",
      "attempted": true,
      "outcome": "available",
      "detail": "returned usable search result list"
    }
  ],
  "missing_reasons": [], // 缺项原因
  "uncertainty_flags": [], // 不确定性标记
  "fallback": null, // fallback 上下文
  "sources": [
    {
      "provider_id": "mx-search",
      "family_name": "mx-search",
      "role": "primary",
      "activation_policy": "always_on",
      "provenance": "live_service",
      "note": "target-facing content search"
    }
  ],
  "entries": [
    {
      "entry_id": "event:mx-search:20260422:001", // 本地统一条目 ID
      "title": "公司披露 2025 年报", // 条目标题
      "source": "上交所公告", // 条目来源
      "md_anchor": "#公司披露-2025-年报", // 必须回链主 Markdown
      "date": "2026-04-22", // 事件日期；无则可空
      "event_time": "2026-04-22T09:10:00+08:00", // 更细时间；无则可空
      "event_type": "announcement", // 新闻/公告/宏观/舆情等具体类型，没有则空
      "institution": null, // D10 常用；其他维度通常为空
      "rating": null, // D10 常用
      "rating_action": null, // D10 常用
      "topic": null, // D11 常用
      "topic_scope": null, // D11 常用
      "stance": null, // D11 常用
      "mention_count": null, // D11 常用
      "region": null, // D16 常用
      "category": null, // D16 常用
      "impact_channels": [], // 只在 D16 需要时使用
      "affected_markets": [], // 只在 D16 需要时使用
      "evidence_refs": ["raw/mx-search/20260422/item_001.json"], // 原始证据路径/引用
      "summary": "条目摘要" // 简述
    }
  ],
  "source_breakdown": [
    {
      "source": "mx-search", // 来源名
      "type": "search_result", // 来源类型
      "item_count": 10, // 原始抓取数量
      "effective_item_count": 6 // 去重清洗后用于 digest 的数量
    }
  ],
  "top_topics": [], // D11 重点使用；其他维度通常留空
  "linked_d9_event_ids": [], // D11 等维度可回链 D9
  "coverage_window": "2026-04-15~2026-04-22" // sidecar 覆盖时间窗说明
}
```

### 4.1 sidecar 的关键解释

- `entry_id` 统一做本地 canonical key，避免 D9 / D10 / D11 / D16 各自发明不同 ID 体系。
- `entries` 里保留**原始条目元信息 + 主文锚点**，不在这里做复杂本地评分体系。
- `source_breakdown` 是治理字段，保留，因为它直接回答“这份 digest 实际基于多少可用材料”。

---

## 5. Markdown 主文件的通用纪律（D9 / D10 / D11 / D16）

1. 主 Markdown 是给人和 LLM 直接读的主体；
2. sidecar 每个条目必须能通过 `md_anchor` 回链主文；
3. 主文不能是空 scaffold；
4. 所有条目都必须来自真实联网材料；
5. D11 / D16 这类维度的章节 skeleton 是冻结的，不能随意漂移。

---

# 6. D1 — `D1_quote_snapshot.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 6.1 最终 `data` 形态

```jsonc
{
  "quote": {
    "last_price": 1688.00, // 最新价
    "prev_close": 1672.30, // 昨收
    "open": 1675.00, // 今开
    "high": 1692.50, // 日内最高
    "low": 1668.20, // 日内最低
    "change_amount": 15.70, // 涨跌额
    "change_pct": 0.939, // 涨跌幅；若 provider 直接返回则保留
    "volume_shares": 3520180, // 成交股数
    "turnover_amount": 5943000000, // 成交额
    "quote_timestamp": "2026-04-22T14:56:12+08:00", // 报价时间
    "trade_date": "2026-04-22", // 所属交易日
    "currency": "CNY" // 报价币种；A股示例值，冻结获取走 ak.stock_individual_spot_xq(symbol) 的 `货币`
  },
  "orderbook_lite": {
    "bids": [
      {"level": 1, "price": 1687.90, "volume_shares": 3200},
      {"level": 2, "price": 1687.80, "volume_shares": 1800}
    ],
    "asks": [
      {"level": 1, "price": 1688.10, "volume_shares": 2100},
      {"level": 2, "price": 1688.20, "volume_shares": 1700}
    ],
    "best_bid": 1687.90, // 若 provider 直接给最优买价则保留
    "best_ask": 1688.10 // 若 provider 直接给最优卖价则保留
  },
  "trading_status": {
    "is_halted": false, // 是否停牌
    "halt_reason": null, // 停牌原因
    "tradable": true, // 当前是否可交易
    "limit_state": "normal" // normal / limit_up / limit_down；若 provider 直接给则保留
  }
}
```

> `quote.currency` 当前冻结口径：直接走 `ak.stock_individual_spot_xq(symbol)` 返回字段 `货币`；港股双柜台按实际 tradable symbol 区分币种，不再用 `market -> currency` 硬编码。
>
> 本维度不冻结本地二次派生指标；振幅、盘口失衡、价差基点等留给后续派生模块。

---

# 7. D2 — `D2_price_window.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 7.1 最终 `data` 形态

```jsonc
{
  "recent_bars": {
    "frequency": "1d", // 日线窗口
    "adjustment": "forward", // 复权方式：forward / backward / raw
    "bars": [
      {
        "date": "2026-04-22",
        "open": 1675.00,
        "high": 1692.50,
        "low": 1668.20,
        "close": 1688.00,
        "volume_shares": 3520180,
        "turnover_amount": 5943000000,
        "change_pct": 0.939 // 若 provider 直接给则保留
      }
    ]
  },
  "intraday_window": {
    "frequency": "1m", // 1m / 5m / 15m 等
    "session_date": "2026-04-22",
    "bars": [
      {
        "timestamp": "2026-04-22T14:55:00+08:00",
        "open": 1687.10,
        "high": 1688.20,
        "low": 1686.90,
        "close": 1688.00,
        "volume_shares": 15200,
        "turnover_amount": 25600000
      }
    ],
    "coverage_note": "latest trading session intraday bars"
  }
}
```

> 本维度不冻结本地 MA、区间收益、实现波动率等二次计算指标。

---

# 8. D3 — `D3_fundamentals.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 8.1 最终 `data` 形态

```jsonc
{
  "issuer_profile": {
    "company_name_cn": "贵州茅台酒股份有限公司", // 公司全称
    "security_name": "贵州茅台", // 证券简称
    "listing_date": "2001-08-27", // 上市日期
    "listing_board": "main_board", // 主板 / 科创板 / 创业板 / 北交所
    "province": "贵州", // 所在省份
    "city": "遵义", // 所在城市
    "website": "https://www.moutaichina.com", // 官网
    "business_scope": "茅台酒及系列酒生产销售", // 主营业务摘要
    "controlling_shareholder": "中国贵州茅台酒厂（集团）有限责任公司", // 控股股东
    "actual_controller": "贵州省国资委", // 实际控制人
    "employee_count": 36500 // 员工数
  },
  "core_financials": {
    "report_period": "2025-12-31", // 最近报告期
    "report_type": "annual", // annual / interim / q1 / q3
    "reporting_currency": "CNY", // 披露币种；A股 phase-1 equity 冻结固定为 CNY
    "revenue": 177500000000, // 营收
    "net_profit": 89200000000, // 净利润
    "net_profit_ex_nonrecurring": 88100000000, // 扣非净利润
    "operating_cashflow": 104300000000, // 经营现金流
    "total_assets": 310000000000, // 总资产
    "total_liabilities": 68000000000, // 总负债
    "shareholders_equity": 242000000000, // 股东权益
    "eps_basic": 71.02, // 基本 EPS
    "bps": 192.7 // 每股净资产
  },
  "reporting_meta": {
    "latest_report_disclosure_date": "2026-03-30", // 最近披露日
    "fiscal_year": 2025, // 财年
    "audited": true, // 是否审计
    "source_statement_date": "2025-12-31" // 原报表日期
  }
}
```

> `core_financials.reporting_currency` 当前 A股 phase-1 冻结口径：当 `target_context.market = cn_a` 且 `asset_type = equity` 时固定写 `CNY`；这是范围内规则，不伪装成 provider 直出列。
>
> 本维度不冻结 ROE、负债率、现金流转化率等本地衍生指标；若上游接口直接给某些比率，可视为原始字段保留。

---

# 9. D4 — `D4_valuation_ratios.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 9.1 最终 `data` 形态

```jsonc
{
  "valuation": {
    "total_market_cap": 2120000000000, // 总市值
    "free_float_market_cap": 1810000000000, // 流通市值
    "pe_ttm": 24.2, // TTM PE
    "pe_lyr": 26.0, // 静态 PE
    "pb": 8.76, // PB
    "ps_ttm": 11.9, // PS(TTM)
    "pcf_operating_ttm": 20.3, // 经营现金流口径 PCF
    "dividend_yield_ttm_pct": 3.1 // 股息率
  },
  "profitability": {
    "roe_ttm_pct": 36.9, // 若 provider 直接给则保留
    "roa_ttm_pct": 28.7,
    "gross_margin_pct": 92.4,
    "net_margin_pct": 50.3,
    "operating_margin_pct": 66.1
  },
  "growth": {
    "revenue_yoy_pct": 14.6, // 若 provider 直接给则保留
    "net_profit_yoy_pct": 16.2,
    "eps_yoy_pct": 15.9
  },
  "cashflow_quality": {
    "free_cashflow": 91200000000, // 仅在上游直接给时保留
    "ocf_to_revenue_pct": 58.8, // 若 provider 直接给则保留
    "capex": 13100000000
  }
}
```

> 本维度不冻结估值分位、质量标签、综合判断等本地派生结果。

---

# 10. D5 — `D5_industry_board_concept.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 10.1 最终 `data` 形态

```jsonc
{
  "industry": {
    "classification_system": "eastmoney_industry", // 当前冻结主腿按 akshare / 东财行业板块族理解
    "level1_name": "食品饮料",
    "level2_name": "白酒",
    "level3_name": "白酒III", // 例外走 mx-xuangu
    "industry_code": "BK1575",
    "as_of_date": "2026-04-23", // 抓取/观察日期治理字段
    "rank_by_market_cap": 2,
    "rank_by_turnover": 3,
    "rank_by_change_pct": 5,
    "peer_count": 21
  },
  "boards": {
    "primary_board": "白酒Ⅲ", // 从 memberships 按本地规则选出的主板块
    "memberships": [
      {
        "board_type": "industry_board", // industry_board / concept_board / exchange_board / custom_board
        "board_name": "白酒Ⅲ",
        "board_code": "BK1575",
        "board_rank_by_turnover": 3, // 目标股在该板块成份股内按成交额排名
        "board_return_20d_pct": 6.1 // 所属板块 20 个交易日区间涨跌幅
      }
    ]
  },
  "concepts": {
    "memberships": [
      {
        "concept_name": "酿酒概念",
        "concept_code": "BK0477",
        "heat_rank": 6, // 概念板块榜单当前排名口径
        "reason_tag": "概念归属原因"
      }
    ]
  }
}
```

> D5 不再冻结 `peer_context.*`。这批中间态样本/布尔标记字段已从最终版移除；用户真正关心的位置型信息，统一落在现有 `industry.*` 与 `boards.*` 字段中。

---

# 11. D6 — `D6_fund_flow.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 11.1 最终 `data` 形态

```jsonc
{
  "security_flow": {
    "as_of_date": "2026-04-22", // 资金流所属交易日
    "windows": [
      {
        "window": "1d", // 统计窗口：1d / 3d / 5d / 10d
        "net_inflow_main": 320000000, // 主力净流入
        "net_inflow_super_large": 180000000, // 超大单净流入
        "net_inflow_large": 140000000, // 大单净流入
        "net_inflow_medium": -60000000, // 中单净流入
        "net_inflow_small": -260000000, // 小单净流入
        "net_inflow_total": null // provider 若直接给总净流入则保留
      }
    ]
  },
  "sector_flow": {
    "sector_name": "白酒", // 所属板块/行业
    "sector_net_inflow": 2800000000, // 板块净流入
    "sector_rank_by_inflow": 3, // 板块流入排名
    "related_board_flows": [
      {
        "board_name": "食品饮料",
        "net_inflow": 4500000000,
        "rank_by_inflow": 1
      }
    ]
  },
  "major_order_flow": {
    "buy_large_order": 910000000, // 大额买入
    "sell_large_order": 590000000, // 大额卖出
    "net_large_order": 320000000, // 大额净流入
    "buy_ratio_pct": 15.3, // 若 provider 直接给则保留
    "sell_ratio_pct": 9.9,
    "net_ratio_pct": 5.4
  }
}
```

> 本维度不冻结 security_vs_sector_flow_strength、主力标签等本地解释性指标。

---

# 12. D7 — `D7_market_structure.json`

- 类型：结构化 JSON 主文件
- 执行动作：`retain_and_patch`

## 12.1 最终 `data` 形态

> 本维度按**当前仓库现状**冻结：保留 6 个主块的平铺结构，不把它重构成第二套更细的新 schema。
> 新字段允许在块内补充，但不改主层级。

```jsonc
{
  "northbound": {
    "holding_shares": 12500000, // 可直接拿到时保留
    "holding_value": 21100000000,
    "holding_change_shares": 120000,
    "holding_change_value": 203000000,
    "disclosure_date": "2026-04-22"
  },
  "margin": {
    "financing_balance": 5100000000,
    "balance_change": 82000000,
    "securities_lending_balance": 430000000,
    "securities_lending_change": -12000000,
    "margin_buy_amount": 380000000,
    "short_sell_amount": 56000000
  },
  "dragon_tiger": [
    {
      "trade_date": "2026-04-17",
      "reason": "日涨幅偏离值达7%",
      "buy_top5_total": null,
      "sell_top5_total": null,
      "net_buy": 95000000,
      "top_seats": []
    }
  ],
  "shareholder_changes": [
    {
      "date": "2026-04-10",
      "holder_name": "某机构账户",
      "action_type": "increase", // increase / decrease / other
      "shares_changed": 180000
    }
  ],
  "pledge": {
    "pledged_ratio": 0.0,
    "pledged_share_pct_of_total": 0.0,
    "pledged_share_pct_of_holder": 0.0,
    "latest_disclosure_date": null,
    "risk_label": null
  },
  "seat_or_structure_meta": {
    "free_float_shares": 914000000,
    "top10_shareholders": [
      {
        "holder_name": "中国贵州茅台酒厂（集团）有限责任公司",
        "holding_pct": 54.07
      }
    ],
    "restricted_unlock_calendar": [],
    "trading_seats": []
  }
}
```

> 冻结重点不是把 D7 做成治理中心，而是保住：北向 / 两融 / 龙虎榜 / 股东变动 / 质押 / 结构元数据 这 6 个主块。
---

# 13. D8 — `D8_market_heat.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 13.1 最终 `data` 形态

```jsonc
{
  "heat_rank": {
    "target_popularity_rank": 18, // 目标热度排名
    "target_popularity_score": 82.4, // provider 原始热度分；没有则可空
    "board_heat_rank": 5, // 所属板块热度排名
    "search_heat_rank": 12 // 搜索热度排名
  },
  "market_breadth": {
    "up_count": 3120, // 上涨家数
    "down_count": 1850, // 下跌家数
    "flat_count": 96, // 平盘家数
    "limit_up_count": 72, // 涨停家数
    "limit_down_count": 5, // 跌停家数
    "advancing_ratio_pct": 61.3, // 上涨家数占比；本地透明计算
    "new_high_count_1m": 186, // 1个月新高家数
    "new_low_count_1m": 24, // 1个月新低家数
    "max_consecutive_limit_up": 4 // 最高连板数
  }
}
```

> 本维度不冻结本地综合热度分、risk_on 标签、目标/市场背离标签，也不冻结 `above_ma20_ratio_pct` / `above_ma60_ratio_pct` / `median_return_20d_pct` 这类较重横截面统计字段。

---

# 14. D9 — `D9_news_events.md` + `D9_news_events_index.json`

- 类型：Markdown 主文 + JSON sidecar
- 执行动作：`full_rebuild`

## 14.1 主 Markdown 推荐 skeleton

1. `本轮目标相关新闻总览`
2. `公司公告与监管披露`
3. `交易异动 / 风险提示 / 监管关注`
4. `行业 / 主题联动事件`
5. `关键原文摘录`

## 14.2 sidecar 最终形态

```jsonc
{
  "entries": [
    {
      "entry_id": "event:mx-search:20260422:001", // 本地统一事件 ID
      "title": "公司披露 2025 年报并公布分红方案",
      "source": "上交所公告", // 来源站点/平台
      "md_anchor": "#公司披露-2025-年报并公布分红方案", // 主文锚点
      "date": "2026-04-22", // 事件日期
      "event_time": "2026-04-22T09:10:00+08:00", // 细时间
      "event_type": "announcement", // announcement / regulation / media / unusual_move / risk_warning
      "summary": "年报利润增长稳定，拟现金分红。", // 条目简述
      "evidence_refs": ["raw/mx-search/20260422/announcement_001.json"] // 原始证据路径
    }
  ],
  "source_breakdown": [
    {
      "source": "mx-search",
      "type": "official_announcement",
      "item_count": 12,
      "effective_item_count": 5
    }
  ],
  "top_topics": [],
  "linked_d9_event_ids": [],
  "coverage_window": "request_window"
}
```

> 本维度不在 sidecar 里冻结 importance 分、情绪提示等本地评分类字段。

---

# 15. D10 — `D10_research_digest.md` + `D10_research_index.json`

- 类型：Markdown 主文 + JSON sidecar
- 执行动作：`retain_and_patch`

## 15.1 主 Markdown 推荐 skeleton

1. `本轮研报与评级总览`
2. `核心机构观点`
3. `评级变动`
4. `盈利预测与目标价`
5. `值得继续追踪的报告`

## 15.2 sidecar 最终形态

> D10 当前仓库形态已经比较稳，这里只做轻收口，不强推第二套 schema。

```jsonc
{
  "entries": [
    {
      "entry_id": "report:citic:20260421:001",
      "title": "高端白酒景气延续，维持买入",
      "source": "Eastmoney Data Center / 个股研报",
      "md_anchor": "#高端白酒景气延续维持买入",
      "date": "2026-04-21",
      "institution": "中信证券",
      "rating": "buy",
      "rating_action": "maintain",
      "summary": "预计渠道动销稳健，利润弹性持续。",
      "evidence_refs": ["raw/research/20260421/report_001.json"],
      "target_price": 1920.0,
      "eps_fy1": 74.2,
      "eps_fy2": 81.5,
      "derived_metrics": {
        "importance": null,
        "monthly_report_count": null
      }
    }
  ],
  "source_breakdown": [
    {
      "source": "eastmoney_research",
      "type": "research_report",
      "item_count": 18,
      "effective_item_count": 7
    }
  ],
  "top_topics": [],
  "linked_d9_event_ids": [],
  "coverage_window": "last_90_days"
}
```

> `target_price / eps_fy1 / eps_fy2` 作为可选增强字段保留；`forecast_revision_direction` 在 phase-1 不冻结。
---

# 16. D11 — `D11_sentiment_digest.md` + `D11_sentiment_scores.json`

- 类型：Markdown 主文 + JSON sidecar
- 执行动作：`full_rebuild`

## 16.1 主 Markdown 固定 skeleton

1. `target-linked topics`
2. `market-wide topics`
3. `source coverage / source breakdown`
4. `bullish narrative`
5. `bearish narrative`
6. `representative items`
7. `linked D9 events`

## 16.2 sidecar 最终形态

```jsonc
{
  "entries": [
    {
      "entry_id": "sent:forum:20260422:001", // 本地统一舆情条目 ID
      "title": "白酒板块资金回流讨论",
      "source": "东方财富股吧", // 舆情来源
      "md_anchor": "#白酒板块资金回流讨论",
      "date": "2026-04-22",
      "topic": "白酒板块资金回流", // 话题名
      "topic_scope": "target_linked", // target_linked / market_wide
      "stance": "bullish", // bullish / bearish / mixed / neutral_or_mixed
      "mention_count": 126, // 讨论提及次数
      "summary": "讨论集中在消费复苏和机构加仓。",
      "evidence_refs": ["raw/crawler/20260422/forum_001.json"]
    }
  ],
  "source_breakdown": [
    {
      "source": "股吧",
      "type": "forum",
      "item_count": 320,
      "effective_item_count": 128
    },
    {
      "source": "财经媒体",
      "type": "media",
      "item_count": 58,
      "effective_item_count": 32
    }
  ],
  "top_topics": [
    {
      "topic": "白酒板块资金回流",
      "topic_scope": "target_linked",
      "stance": "bullish",
      "mention_count": 126,
      "llm_digest": "讨论集中在资金回流、渠道改善和估值修复。" // 如果 D11 主方案天然包含 LLM digest，可保留
    }
  ],
  "linked_d9_event_ids": [
    "event:mx-search:20260422:001"
  ],
  "coverage_window": "72h_rolling"
}
```

> 本维度不冻结 sentiment_balance_score、attention_concentration_score、divergence_score 等本地评分。

---

# 17. D12 — `D12_event_rule_metadata.json`

- 类型：结构化 JSON 主文件
- 执行动作：`retain_and_patch`

## 17.1 最终 `data` 形态

> D12 按当前仓库已成型结构冻结：`actions` 保持扁平列表，`earnings_calendar` 保持真实披露字段，`contract_specs / rolling_schedule / delivery_rules` 保持轻量兼容块。

```jsonc
{
  "actions": [
    {
      "action_type": "dividend",
      "announcement_date": "2026-04-17",
      "record_date": null,
      "ex_date": null,
      "effective_date": null,
      "cash_dividend_per_10_shares": 279.93,
      "cash_dividend_per_share": 27.993,
      "description": "10派279.93元(含税)",
      "latest_notice_date": "2026-04-17",
      "report_period": "2025-12-31",
      "status": "董事会决议通过"
    }
  ],
  "earnings_calendar": {
    "last_report_period": "2025-12-31",
    "last_disclosure_date": "2026-04-17",
    "next_report_period": "2026-03-31",
    "next_disclosure_date": "2026-04-25",
    "schedule": [
      {
        "report_period": "2026-03-31",
        "scheduled_disclosure_date": "2026-04-25",
        "actual_disclosure_date": null,
        "final_disclosure_date": "2026-04-25",
        "status": "scheduled"
      }
    ]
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
    "market": "cn_a",
    "currency": "CNY",
    "lot_size": 100,
    "marginable": true,
    "short_selling_allowed": true,
    "risk_warning_board": false
  }
}
```

> `marginable / short_selling_allowed / risk_warning_board` 可保留，但都视作**轻量补充字段**，不能反过来重塑 D12 的主结构。
---

# 18. D13 — `D13_commodity_special.json`

- 类型：结构化 JSON 主文件
- 执行动作：`boundary_only`

## 18.1 最终 `data` 形态

```jsonc
{
  "applicability_context": {
    "applicable": false, // 明确不适用
    "reason": "commodity_special is not applicable to cn_a equity target", // 不适用原因
    "expected_asset_types": ["commodity_futures", "commodity_spot"], // 真正适用的资产类型
    "current_target_asset_type": "equity" // 当前目标资产类型
  },
  "inventory": null,
  "basis": null,
  "warehouse_receipts": null,
  "delivery": null
}
```

> D13 对 A 股 phase-1 是 honest `not_applicable`，不是 source_gap。

---

# 19. D14 — `D14_index_benchmark.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 19.1 最终 `data` 形态

```jsonc
{
  "broad_market_benchmarks": {
    "sse_composite": {
      "last_price": 4093.25,
      "change_pct": -0.32,
      "turnover_amount": 1234396207619,
      "volume_shares": 671166092
    },
    "szse_component": {
      "last_price": 15043.45,
      "change_pct": -0.88,
      "turnover_amount": 1570096212349,
      "volume_shares": 761022818
    },
    "chinext_index": {
      "last_price": 3720.25,
      "change_pct": -0.87,
      "turnover_amount": 745896070643,
      "volume_shares": 240499020
    },
    "star50_index": {
      "last_price": 1432.59,
      "change_pct": -1.28,
      "turnover_amount": 96366136986,
      "volume_shares": 11446540
    },
    "bse_50_index": {
      "last_price": 1378.03,
      "change_pct": -3.04,
      "turnover_amount": 19065160000,
      "volume_shares": 7516551
    }
  },
  "style_benchmarks": {
    "csi_2000_index": {
      "last_price": 3485.39,
      "change_pct": -1.59,
      "turnover_amount": 599510100000,
      "volume_shares": 372202242
    },
    "growth_index": {
      "last_price": 3916.58,
      "change_pct": -0.43,
      "turnover_amount": 237320786193,
      "volume_shares": 62737680
    },
    "value_index": {
      "last_price": 4599.36,
      "change_pct": 0.15,
      "turnover_amount": 132241255271,
      "volume_shares": 131723586
    },
    "dividend_index": {
      "last_price": 3284.40,
      "change_pct": 0.70,
      "turnover_amount": 39801230380,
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
```

> D14 A 股当前正式冻结为：**5 个宽基 benchmark + 4 个风格 benchmark + 4 个内部 regime 观察字段**。  
> 风格代理正式固定为：`growth_index = 全指成长(000057)`、`value_index = 全指价值(000058)`、`dividend_index = 红利指数(000015)`。  
> 本维度不再冻结 breadth、constituent snapshot、percentile、relative_strength label 等扩写块。

---

# 20. D15 — `D15_convertible_bond_linkage.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 20.1 最终 `data` 形态

```jsonc
{
  "mapping": {
    "applicable": true, // 是否存在有效转债映射
    "mapping_source": "akshare", // 映射来源
    "mapping_confidence": 0.98, // 若 provider/映射过程有明确可信度则保留
    "stock_canonical_id": "cn_a.equity.600XXX",
    "stock_symbol": "600XXX",
    "bond_canonical_id": "cn_a.convertible_bond.110XXX",
    "bond_symbol": "110XXX",
    "bond_display_name": "XX转债"
  },
  "convertible_snapshot": {
    "last_price": 132.50, // 转债价格
    "conversion_price": 98.40, // 转股价
    "conversion_value": 121.30, // 若 provider 直接给则保留
    "pure_bond_value": 108.20, // 若 provider 直接给则保留
    "remaining_years": 4.3, // 剩余年限
    "maturity_date": "2030-08-15", // 到期日
    "credit_rating": "AAA", // 信用评级
    "outstanding_amount": 7800000000 // 存续规模
  },
  "premium_metrics": {
    "conversion_premium_pct": 9.23, // 转股溢价率；若上游直接给则保留
    "pure_bond_premium_pct": 22.45, // 纯债溢价率
    "double_low_score": 141.73, // 若上游直接给则保留
    "yield_to_maturity_pct": 1.84 // 到期收益率
  },
  "linkage_summary": {
    "stock_change_1d_pct": 1.20, // 正股单日变动
    "bond_change_1d_pct": 0.48, // 转债单日变动
    "strong_redemption_flag": false, // 是否存在强赎提示
    "resale_flag": false, // 是否存在回售提示
    "linkage_note": "bond tracks stock but premium remains elevated" // 若上游直接给摘要可保留；否则可省略
  }
}
```

> 本维度不冻结 premium zscore、套利窗口标签、相关性标签等本地计算字段。

---

# 21. D16 — `D16_external_macro_geopolitical_context.md` + `D16_external_macro_events_index.json`

- 类型：Markdown 主文 + JSON sidecar
- 执行动作：`retain_and_patch`

## 21.1 主 Markdown 固定 skeleton

1. `本轮外部冲击总览`
2. `宏观发布与 jiedu`
3. `政策 / 地缘 / 风险事件`
4. `holiday / 时间上下文`
5. `长文解释与背景补证`

## 21.2 sidecar 最终形态

> D16 当前仓库的重心是：**事件条目 + 解释型 derived metrics**。冻结稿按这个现状收，不再把重点放到 topic 聚合面板。

```jsonc
{
  "entries": [
    {
      "event_id": "jin10-calendar-1165535",
      "title": "美国 当周API原油库存 至4月17日",
      "source": "jin10_calendar",
      "md_anchor": "#jin10-calendar-1165535",
      "event_time": "2026-04-22 04:30",
      "region": "US",
      "category": "macro_release",
      "impact_channels": ["commodities"],
      "affected_markets": ["cn_a", "hk"],
      "summary": null,
      "evidence_refs": ["jin10://calendar/1165535"],
      "uncertainty_flags": []
    }
  ],
  "derived_metrics": {
    "global_risk_bias": "mixed",
    "urgency_score": 0.5,
    "section_coverage": {
      "macro_releases": "available",
      "policy_or_geopolitical": "available",
      "holiday_time_context": "available",
      "background_explainers": "available"
    }
  },
  "source_breakdown": [],
  "top_topics": [],
  "linked_d9_event_ids": [],
  "coverage_window": null
}
```

> `source_breakdown / top_topics / linked_d9_event_ids / coverage_window` 允许保留为空位，但不是 D16 当前冻结重点。
---

# 22. D17 — `D17_global_regime_factor_board.json`

- 类型：结构化 JSON 主文件
- 执行动作：`retain_and_patch`

## 22.1 最终 `data` 形态

> D17 必须按当前实现的 **block/list 结构** 冻结，不改造成另一套展示层 schema。
> 重点保留：`block_coverage`、各事实块、`relative_value_factors`、以及 unresolved / uncertainty 语义。

```jsonc
{
  "block_coverage": {
    "equity_indices": "available",
    "index_futures": "available",
    "volatility": "partial",
    "fx": "available",
    "rates": "available",
    "commodities": "available",
    "etf_flows": "gated_before_enablement",
    "relative_value_factors": "available"
  },
  "equity_indices": [
    {
      "canonical_id": "index.us.gspc",
      "symbol": "^GSPC",
      "display_name": "S&P 500",
      "target_market": "us",
      "region": "US",
      "provider": "fred",
      "price_like": {
        "as_of_date": "2026-04-21",
        "latest_value": 7064.01,
        "change_5d": 1.3869,
        "change_20d": 7.3395,
        "change_60d": 2.1459,
        "vs_ma20_pct": 4.7337,
        "vs_ma60_pct": 3.8259,
        "provider_observed_at": "2026-04-22T00:50:34.824747+00:00"
      }
    }
  ],
  "index_futures": [
    {
      "canonical_id": "futures.us.es_continuous",
      "symbol": "ES=F",
      "display_name": "E-mini S&P 500",
      "region": "US",
      "last": 7134.38,
      "change_pct": 0.48,
      "observation_type": "latest",
      "provider": "akshare",
      "provider_observed_at": "2026-04-22T00:51:14.165551+00:00"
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
      "last": 98.34,
      "change_pct": -0.05,
      "provider": "akshare",
      "provider_observed_at": "2026-04-22T00:51:14.162793+00:00"
    },
    "broad_usd_proxy": {
      "canonical_id": "fx.us.broad_usd_proxy",
      "symbol": "DTWEXBGS",
      "display_name": "Broad USD Index Proxy",
      "series": "DTWEXBGS",
      "last": 118.0795,
      "is_proxy": true,
      "provider": "fred",
      "as_of_date": "2026-04-17"
    }
  },
  "rates": {
    "us2y": {
      "canonical_id": "rate.us.2y",
      "series": "DGS2",
      "last": 4.71,
      "unit": "pct",
      "provider": "fred"
    },
    "us10y": {
      "canonical_id": "rate.us.10y",
      "series": "DGS10",
      "last": 4.31,
      "unit": "pct",
      "provider": "fred"
    }
  },
  "commodities": [
    {
      "canonical_id": "commodity.wti.futures",
      "symbol": "CL=F",
      "display_name": "WTI",
      "category": "energy",
      "last": 89.48,
      "change_pct": -0.21,
      "provider": "akshare",
      "history_status": "partial"
    }
  ],
  "etf_flows": [],
  "relative_value_factors": {
    "gold_silver_ratio": null,
    "us10y_minus_2y_bp": null,
    "brent_wti_spread": null
  },
  "unresolved_items": {
    "exact_dxy_history": {
      "activation_policy": "default_partial",
      "status": "partial"
    },
    "jin10_etf_governance_gate": {
      "activation_policy": "gated_before_enablement",
      "status": "gated_before_enablement"
    }
  }
}
```

> D17 最忌讳把事实层改造成产品展示层。当前阶段应优先保住 list/block 结构、local-derived 正式职责，以及 partial / gated / unresolved 语义。
---

## 23. `entry_id` 命名建议（digest sidecar）

为了让 D9 / D10 / D11 / D16 统一：

- D9：`event:<source>:<yyyymmdd>:<seq_or_external_id>`
- D10：`report:<institution_or_source>:<yyyymmdd>:<seq>`
- D11：`sent:<source>:<yyyymmdd>:<seq>`
- D16：`macro:<source>:<yyyymmdd>:<seq_or_external_id>`

目的：
- 本地 sidecar 统一索引；
- 便于去重、回链、审计；
- 不再让不同 digest 维度各自定义 ID 体系。

---

## 23.1 本轮复核结论：字段去重与语义归属

本轮针对冻结稿做了一次“语义重复 / 高相似字段”复核，结论如下。

### A. 已确认应去重的块

1. **行业归属只留 D5，不在 D3 重复保留**  
   - `issuer_profile.industry_level1` / `issuer_profile.industry_level2` 删除；
   - 行业、板块、概念统一由 `D5_industry_board_concept.json` 承载。

2. **原始财务金额留 D3，比率留 D4，不双写**  
   - `core_financials.gross_margin_pct` / `core_financials.net_margin_pct` 删除；
   - `cashflow_quality.operating_cashflow` 删除；
   - 原则：D3 放报表原始金额与基础报表字段，D4 放估值 / 盈利能力 / 增长 / 现金流质量比率。

3. **全市场 breadth 分层：D8 保热度横截面，D14 收窄为内部 benchmark / regime 观察**  
   - `D8.market_breadth.above_ma20_ratio_pct` / `above_ma60_ratio_pct` 删除；
   - D14 不再默认承载 benchmark breadth / constituent percentile 扩写，当前冻结聚焦宽基、风格与 regime 观察。

4. **明显属于本地派生占位的空字段，不默认冻结**  
   - 旧版 `D14.constituent_snapshot.*` / percentile / breadth 扩写默认删除；
   - 以后若独立派生模块正式接管，再单独冻结。

### B. 复核后允许保留、但需明确边界的相似块

1. **D1 quote vs D2 bars**：允许共存  
   - D1 是“当前快照”；
   - D2 是“时间窗口序列”；
   - 虽然都有 OHLC / volume，但 grain 不同，不视作重复。

2. **D14 benchmark vs D17 global regime board**：允许共存  
   - D14 解决“与目标标的直接比较的内部 benchmark 语义”；
   - D17 解决“全球风险因子与跨市场观察板”；
   - 允许都出现指数字段，但职责不同，不合并。

3. **D9 target-linked events vs D16 external macro events**：允许共存  
   - D9 面向目标自身与行业事件；
   - D16 面向外部宏观 / 地缘 / 政策冲击；
   - 不合并，但禁止互相复制同一条 event。

### C. 后续冻结执行规则

- **公司静态画像** → D3
- **行业 / 板块 / 概念归属** → D5
- **报表原始金额 / 原始财务字段** → D3
- **估值 / 盈利能力 / 增长 / 现金流质量比率** → D4
- **目标热度 / 市场热度横截面** → D8
- **benchmark / regime 比较语义** → D14
- **全球风险因子板** → D17

判断口径只用一句：

> **同一语义只认一个主归属块；别的维度除非粒度不同或职责不同，否则不重复冻结。**

---

## 24. 对后续实现的直接要求

1. 结构化维度统一采用第 3 节 envelope；
2. digest sidecar 统一采用第 4 节 envelope；
3. 各维度主要只替换 `data` 或 `entries/source_breakdown/top_topics` 的具体内容；
4. 不允许某个维度再私造另一套 envelope；
5. 默认优先保留上游可直接拿到的字段；
6. 本地二次派生模块与采集落盘层分离；
7. D9 / D10 / D11 / D16 的主 Markdown 不能是空 scaffold；
8. D13 在 A 股 phase-1 必须保留 honest `not_applicable` 文件，不得缺席；
9. 所有通过验收的 artifact，都必须能被证明来自**真实、正确、新鲜、联网核验过**的数据。

---

## 25. 一句话收口

这份文件的目标，就是把“**D1-D17 最终保存到本地时，文件到底长什么样**”冻结下来：

- 位置从临时 spec 区移出；
- 命名改成长期参考文件；
- 结构化维度统一 envelope；
- digest-first 维度统一主文 + sidecar；
- 尽量只保留接口能直接拿到的字段；
- 避免把本地二次派生逻辑混进采集落盘层。
