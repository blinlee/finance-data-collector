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
| D14 | `dimensions/D14_index_benchmark.json` | JSON | 否 | 内部 benchmark / breadth |
| D15 | `dimensions/D15_convertible_bond_linkage.json` | JSON | 否 | 可转债联动 |
| D16 | `dimensions/D16_external_macro_geopolitical_context.md` | Markdown | `D16_external_macro_events_index.json` | 外部冲击解释 digest |
| D17 | `dimensions/D17_global_regime_factor_board.json` | JSON | 否 | 全球因子板 |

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
    "turnover_cny": 5943000000, // 成交额
    "quote_timestamp": "2026-04-22T14:56:12+08:00", // 报价时间
    "trade_date": "2026-04-22", // 所属交易日
    "currency": "CNY" // 币种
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
    "market_status": "trading", // trading / closed / pre_open / auction / midday_break / halted
    "session_phase": "continuous_auction", // 交易阶段
    "is_halted": false, // 是否停牌
    "halt_reason": null, // 停牌原因
    "tradable": true, // 当前是否可交易
    "limit_state": "normal" // normal / limit_up / limit_down；若 provider 直接给则保留
  }
}
```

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
        "turnover_cny": 5943000000,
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
        "turnover_cny": 25600000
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
    "industry_level1": "食品饮料", // 一级行业
    "industry_level2": "白酒", // 二级行业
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
    "reporting_currency": "CNY", // 报表币种
    "revenue_cny": 177500000000, // 营收
    "net_profit_cny": 89200000000, // 净利润
    "net_profit_ex_nonrecurring_cny": 88100000000, // 扣非净利润
    "operating_cashflow_cny": 104300000000, // 经营现金流
    "total_assets_cny": 310000000000, // 总资产
    "total_liabilities_cny": 68000000000, // 总负债
    "shareholders_equity_cny": 242000000000, // 股东权益
    "eps_basic": 71.02, // 基本 EPS
    "bps": 192.7, // 每股净资产
    "gross_margin_pct": 92.4, // 若 provider 直接给则保留
    "net_margin_pct": 50.3 // 若 provider 直接给则保留
  },
  "reporting_meta": {
    "latest_report_disclosure_date": "2026-03-30", // 最近披露日
    "fiscal_year": 2025, // 财年
    "audited": true, // 是否审计
    "accounting_standard": "PRC GAAP", // 会计准则
    "source_statement_date": "2025-12-31" // 原报表日期
  }
}
```

> 本维度不冻结 ROE、负债率、现金流转化率等本地衍生指标；若上游接口直接给某些比率，可视为原始字段保留。

---

# 9. D4 — `D4_valuation_ratios.json`

- 类型：结构化 JSON 主文件
- 执行动作：`full_rebuild`

## 9.1 最终 `data` 形态

```jsonc
{
  "valuation": {
    "total_market_cap_cny": 2120000000000, // 总市值
    "free_float_market_cap_cny": 1810000000000, // 流通市值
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
    "operating_cashflow_cny": 104300000000,
    "free_cashflow_cny": 91200000000, // 仅在上游直接给时保留
    "ocf_to_revenue_pct": 58.8, // 若 provider 直接给则保留
    "capex_cny": 13100000000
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
    "classification_system": "sw", // 申万/中信/东财等
    "level1_name": "食品饮料",
    "level2_name": "白酒",
    "level3_name": null,
    "industry_code": "801120",
    "as_of_date": "2026-04-22"
  },
  "boards": {
    "primary_board": "白酒板块", // 主板块
    "memberships": [
      {
        "board_type": "industry_board", // industry_board / style_board / exchange_board / custom_board
        "board_name": "白酒板块",
        "board_code": "BK0475",
        "board_rank_by_turnover": 5, // 若 provider 直接给则保留
        "board_return_20d_pct": 6.1, // 若 provider 直接给则保留
        "is_primary": true
      }
    ]
  },
  "concepts": {
    "memberships": [
      {
        "concept_name": "高端消费",
        "concept_code": "GN0001",
        "heat_rank": 12, // 若 provider 直接给则保留
        "reason_tag": "消费升级" // 若 provider 直接给或原始文本可抽取再保留
      }
    ]
  },
  "peer_context": {
    "peer_universe_name": "A-share white liquor peers", // peer 集名称
    "peer_count": 18, // 样本数
    "selected_peers": [
      {
        "canonical_id": "cn_a.equity.000858",
        "symbol": "000858",
        "display_name": "五粮液",
        "same_industry": true,
        "same_primary_board": true
      }
    ]
  }
}
```

> 本维度不冻结 peer percentile、定位标签等本地比较结果。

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
        "net_inflow_main_cny": 320000000, // 主力净流入
        "net_inflow_super_large_cny": 180000000, // 超大单净流入
        "net_inflow_large_cny": 140000000, // 大单净流入
        "net_inflow_medium_cny": -60000000, // 中单净流入
        "net_inflow_small_cny": -260000000, // 小单净流入
        "net_inflow_total_cny": null // provider 若直接给总净流入则保留
      }
    ]
  },
  "sector_flow": {
    "sector_name": "白酒", // 所属板块/行业
    "sector_net_inflow_cny": 2800000000, // 板块净流入
    "sector_rank_by_inflow": 3, // 板块流入排名
    "related_board_flows": [
      {
        "board_name": "食品饮料",
        "net_inflow_cny": 4500000000,
        "rank_by_inflow": 1
      }
    ]
  },
  "major_order_flow": {
    "buy_large_order_cny": 910000000, // 大额买入
    "sell_large_order_cny": 590000000, // 大额卖出
    "net_large_order_cny": 320000000, // 大额净流入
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

```jsonc
{
  "northbound": {
    "applicable": true, // 是否适用北向持股语义
    "holding_shares": 12500000, // 北向持股数量
    "holding_value_cny": 21100000000, // 北向持股市值
    "holding_change_shares_1d": 120000, // 单日变动数量
    "holding_change_value_cny_1d": 203000000, // 单日变动市值
    "disclosure_date": "2026-04-22" // 披露日期
  },
  "margin": {
    "financing_balance_cny": 5100000000, // 融资余额
    "financing_change_1d_cny": 82000000, // 融资单日变化
    "securities_lending_balance_cny": 430000000, // 融券余额
    "securities_lending_change_1d_cny": -12000000, // 融券单日变化
    "margin_buy_amount_cny": 380000000, // 融资买入额
    "short_sell_amount_cny": 56000000 // 融券卖出额
  },
  "dragon_tiger": {
    "latest_listed_date": null, // 最近龙虎榜日期
    "listed_reason": null, // 上榜原因
    "buy_top5_total_cny": null, // 买前五合计
    "sell_top5_total_cny": null, // 卖前五合计
    "net_buy_cny": null, // 龙虎榜净买入
    "top_seats": [] // 席位列表
  },
  "shareholder_changes": {
    "recent_changes": [
      {
        "date": "2026-04-10",
        "holder_name": "某机构账户",
        "action_type": "increase", // increase / decrease / other
        "shares_changed": 180000,
        "pct_of_total_share_cap": 0.014
      }
    ]
  },
  "pledge": {
    "pledged_share_pct_of_total": 0.0, // 质押股数占总股本比例
    "pledged_share_pct_of_holder": 0.0, // 质押占持股比例
    "latest_disclosure_date": null,
    "risk_label": "low" // 若 provider 直接给则保留；否则可去掉
  },
  "seat_or_structure_meta": {
    "free_float_shares": 914000000, // 流通股本
    "top10_shareholders": [
      {
        "holder_name": "中国贵州茅台酒厂（集团）有限责任公司",
        "holding_pct": 54.07
      }
    ],
    "restricted_unlock_calendar": [], // 限售解禁日历
    "governance_flags": [] // 若 provider 直接给或规则明确时保留
  }
}
```

> 本维度最重要的是 6 个语义块保住，不做额外本地结构风险评分。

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
    "advancing_ratio_pct": 61.3, // 上涨家数占比；若 provider 直接给则保留
    "above_ma20_ratio_pct": 57.1, // 若 provider 直接给则保留
    "above_ma60_ratio_pct": 49.8, // 若 provider 直接给则保留
    "max_consecutive_limit_up": 4 // 最高连板数
  }
}
```

> 本维度不冻结本地综合热度分、risk_on 标签、目标/市场背离标签。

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

```jsonc
{
  "entries": [
    {
      "entry_id": "report:citic:20260421:001", // 本地统一研报条目 ID
      "title": "高端白酒景气延续，维持买入",
      "source": "中信证券研报库", // 报告来源
      "md_anchor": "#高端白酒景气延续维持买入",
      "date": "2026-04-21", // 报告日期
      "institution": "中信证券", // 机构名
      "rating": "buy", // 评级
      "rating_action": "maintain", // maintain / upgrade / downgrade / initiate
      "summary": "预计渠道动销稳健，利润弹性持续。",
      "evidence_refs": ["raw/mx-search/20260421/report_001.json"],
      "target_price_cny": 1920.0, // 若报告元数据直接给则保留
      "eps_fy1": 74.2, // 若报告元数据直接给则保留
      "eps_fy2": 81.5, // 若报告元数据直接给则保留
      "forecast_revision_direction": "up" // 若报告元数据直接给则保留
    }
  ],
  "source_breakdown": [
    {
      "source": "mx-search",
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

> 本维度不冻结机构一致性评分、重要度分、共识方向等本地计算结果。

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

```jsonc
{
  "actions": {
    "dividends": [
      {
        "announcement_date": "2026-03-30", // 公告日
        "record_date": "2026-06-15", // 股权登记日
        "ex_date": "2026-06-16", // 除权除息日
        "cash_dividend_per_share_cny": 27.6, // 每股现金分红
        "stock_bonus_ratio": 0.0, // 送转比例
        "progress_stage": "approved" // announced / approved / implemented
      }
    ],
    "buybacks": [], // 回购事项
    "share_unlocks": [], // 解禁事项
    "other_corporate_actions": [] // 其他公司行为
  },
  "earnings_calendar": {
    "scheduled_reports": [
      {
        "report_period": "2026-Q1", // 报告期
        "expected_disclosure_date": "2026-04-28", // 预计披露日
        "actual_disclosure_date": null, // 实际披露日
        "status": "scheduled" // scheduled / released / delayed
      }
    ],
    "latest_report_date": "2026-03-30" // 最近披露的报告日
  },
  "contract_specs": {
    "applicable": false, // A股个股通常不适用期货 contract specs
    "note": "reserved block for cross-market contract-family compatibility"
  },
  "rolling_schedule": {
    "applicable": false,
    "note": "reserved block for futures-style rolling schedule compatibility"
  },
  "delivery_rules": {
    "applicable": false,
    "note": "reserved block for futures-style delivery semantics"
  },
  "trading_rules": {
    "t_plus_rule": "T+1", // A股 T+1
    "lot_size_shares": 100, // 一手股数
    "price_limit_pct": 10.0, // 涨跌停限制
    "marginable": true, // 是否融资融券标的
    "short_selling_allowed": true, // 是否允许融券做空
    "northbound_eligible": true, // 是否北向可交易
    "risk_warning_board": false // 是否风险警示板
  }
}
```

> 本维度不冻结 next_action_date、rule_complexity_label 等本地总结字段。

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
  "primary_benchmarks": {
    "selected_indices": [
      {
        "canonical_id": "cn_a.index.000300",
        "symbol": "CSI300",
        "display_name": "沪深300",
        "relation": "broad_market", // broad_market / style / sector_proxy / risk_proxy
        "latest_value": 3852.2,
        "change_1d_pct": 0.83,
        "change_20d_pct": 4.36
      },
      {
        "canonical_id": "cn_a.index.000905",
        "symbol": "CSI500",
        "display_name": "中证500",
        "relation": "mid_cap",
        "latest_value": 5820.5,
        "change_1d_pct": 1.12,
        "change_20d_pct": 5.02
      }
    ],
    "primary_index_symbol": "CSI300" // 默认主 benchmark
  },
  "breadth_metrics": {
    "up_down_ratio": 1.69, // 上涨/下跌家数比；若 provider 直接给则保留
    "new_high_count_20d": 268, // 20日新高家数
    "new_low_count_20d": 44, // 20日新低家数
    "above_ma20_ratio_pct": 57.1, // 若 provider 直接给则保留
    "above_ma60_ratio_pct": 49.8,
    "median_return_20d_pct": 2.4 // 若 provider 直接给则保留
  },
  "constituent_snapshot": {
    "target_in_benchmarks": [
      {
        "benchmark_symbol": "CSI300",
        "included": true,
        "weight_pct": 4.21, // 指数权重
        "percentile_return_20d": null, // 本地分位不建议默认保留
        "percentile_turnover": null
      }
    ],
    "comparison_note": "target is a heavyweight constituent in major broad benchmarks"
  }
}
```

> 本维度不冻结 relative_strength、alignment label 等本地比较标签。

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
    "outstanding_amount_cny": 7800000000 // 存续规模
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

```jsonc
{
  "entries": [
    {
      "entry_id": "macro:jin10:20260422:001", // 本地统一宏观事件 ID
      "title": "美国 CPI 高于预期",
      "source": "Jin10 calendar + jiedu", // 主来源
      "md_anchor": "#美国-cpi-高于预期",
      "date": "2026-04-22",
      "event_time": "2026-04-22T20:30:00+08:00",
      "region": "US", // 事件区域
      "category": "macro_release", // macro_release / policy / geopolitics / risk_event / holiday / xnews
      "impact_channels": ["rates", "usd", "risk_appetite"], // 若上游结构化路由可直接支持则保留
      "affected_markets": ["us", "hk", "cn_a"], // 受影响市场
      "summary": "高于预期的通胀可能压制风险偏好，并推升长端利率。",
      "evidence_refs": ["raw/jin10/calendar/20260422/cpi_001.json"]
    }
  ],
  "source_breakdown": [
    {
      "source": "jin10_flash",
      "type": "macro_flash",
      "item_count": 24,
      "effective_item_count": 8
    },
    {
      "source": "jin10_calendar",
      "type": "macro_release",
      "item_count": 7,
      "effective_item_count": 5
    },
    {
      "source": "xnews",
      "type": "long_form_explanation",
      "item_count": 3,
      "effective_item_count": 2
    }
  ],
  "top_topics": [],
  "linked_d9_event_ids": [],
  "coverage_window": "last_72h_plus_key_upcoming_events"
}
```

> 本维度不冻结 aggregate risk bias、urgency score 等本地汇总分，除非未来明确由独立解释模块负责。

---

# 22. D17 — `D17_global_regime_factor_board.json`

- 类型：结构化 JSON 主文件
- 执行动作：`retain_and_patch`

## 22.1 最终 `data` 形态

```jsonc
{
  "equity_indices": {
    "as_of": "2026-04-22T18:20:00+08:00", // 观测时点
    "entries": [
      {
        "canonical_id": "global.index.sp500",
        "symbol": "^GSPC",
        "display_name": "S&P 500",
        "target_market": "global", // global / cn / hk / us
        "latest_value": 5230.4,
        "change_1d_pct": 0.56,
        "change_5d_pct": 1.82,
        "change_20d_pct": 3.14,
        "change_60d_pct": 7.98,
        "vs_ma20_pct": null, // 若 provider 直接给才保留；否则留空或不写
        "vs_ma60_pct": null,
        "provider": "yfinance"
      },
      {
        "canonical_id": "cn_a.index.000300",
        "symbol": "CSI300",
        "display_name": "沪深300",
        "target_market": "cn",
        "latest_value": 3852.2,
        "change_1d_pct": 0.83,
        "change_5d_pct": 1.94,
        "change_20d_pct": 4.36,
        "change_60d_pct": 8.12,
        "vs_ma20_pct": null,
        "vs_ma60_pct": null,
        "provider": "akshare"
      }
    ]
  },
  "index_futures": {
    "entries": [
      {
        "symbol": "ES=F",
        "display_name": "E-mini S&P 500 Futures",
        "underlying": "S&P 500",
        "latest_value": 5242.5,
        "change_1d_pct": 0.61,
        "open_interest": null,
        "provider": "yfinance"
      }
    ]
  },
  "volatility": {
    "vix": {
      "symbol": "^VIX",
      "latest_value": 14.8,
      "change_1d_pct": -3.2,
      "change_5d_pct": -8.4,
      "provider": "yfinance"
    }
  },
  "fx": {
    "dxy": {
      "symbol": "DXY",
      "latest_value": 104.2,
      "change_1d_pct": 0.35,
      "change_5d_pct": 0.84,
      "is_proxy": false, // 若走 broad USD proxy，则写 true
      "provider": "akshare"
    },
    "usdcnh": {
      "symbol": "USDCNH",
      "latest_value": 7.248,
      "change_1d_pct": 0.22,
      "provider": "yfinance"
    }
  },
  "rates": {
    "us2y": {
      "series": "DGS2",
      "latest_value_pct": 4.71,
      "provider": "fred",
      "as_of_date": "2026-04-21"
    },
    "us10y": {
      "series": "DGS10",
      "latest_value_pct": 4.31,
      "provider": "fred",
      "as_of_date": "2026-04-21"
    }
  },
  "commodities": {
    "wti": {
      "symbol": "CL=F",
      "latest_value": 79.3,
      "unit": "USD/bbl",
      "change_1d_pct": 1.02,
      "change_20d_pct": 4.11,
      "provider": "yfinance"
    },
    "brent": {
      "symbol": "BZ=F",
      "latest_value": 83.1,
      "unit": "USD/bbl",
      "change_1d_pct": 0.96,
      "change_20d_pct": 3.88,
      "provider": "yfinance"
    },
    "gold": {
      "symbol": "GC=F",
      "latest_value": 2388.6,
      "unit": "USD/oz",
      "change_1d_pct": 0.41,
      "change_20d_pct": 5.12,
      "provider": "yfinance"
    },
    "silver": {
      "symbol": "SI=F",
      "latest_value": 28.9,
      "unit": "USD/oz",
      "change_1d_pct": 0.63,
      "change_20d_pct": 8.14,
      "provider": "yfinance"
    }
  },
  "etf_flows": {
    "gld": {
      "symbol": "GLD",
      "flow_1d_usd": 180000000,
      "flow_5d_usd": 430000000,
      "holdings_tonnes": 835.2,
      "provider": "jin10_etf"
    },
    "slv": {
      "symbol": "SLV",
      "flow_1d_usd": -32000000,
      "flow_5d_usd": 15000000,
      "holdings_tonnes": 13892.4,
      "provider": "jin10_etf"
    }
  },
  "relative_value_factors": {
    "gold_silver_ratio": null, // 默认不建议本地现算；只有上游直接给时才保留
    "us10y_minus_2y_bp": null,
    "brent_wti_spread": null
  }
}
```

> D17 里最容易掺入本地计算。本文冻结纪律是：
> - 因子原始事实块保留；
> - ratio / spread / label 这类字段默认不主动本地计算；
> - 如果未来某些 factor 明确改由独立派生模块负责，再单独冻结。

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
