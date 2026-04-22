# Finance Data Collector A股 Phase-1 本地 Artifact 终态字段参考（D1-D17）

- 状态：Draft for review
- 日期：2026-04-22
- 适用范围：`finance-data-collector` A股 phase-1
- 配套文档：
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
  - `docs/superpowers/specs/2026-04-22-finance-data-collector-a-share-p1-library-swap-design.zh-CN.md`

---

## 0. 这份文档解决什么问题

V2 三件套已经定义了：
- 为什么有 D1-D17；
- 哪些维度是 JSON、哪些维度是 Markdown + sidecar；
- 每个维度大概要承担什么语义。

但它们还**没有把“最终保存到本地的文件到底长什么样”写到足够具体**。

这份文档就是为了解决这个落地空白：

> **把 A 股 phase-1 的 17 个维度，最终在本地落盘时的文件形态、字段层级、字段含义、推荐指标，全部明确下来。**

这不是“当前代码长什么样”的机械抄录，
而是朕结合：
- V2 三件套语义；
- 当前 runtime model（`StructuredDimensionArtifact` / `DigestDimensionSidecar`）；
- A 股 phase-1 的换库纠偏 spec；
- 真正实现时最需要避免的歧义；

给出的**终态字段参考**。

---

## 1. 使用原则（先看这个）

### 1.1 本文里的 JSON 都是 **JSONC 说明稿**

为了把注释写全，本文中的代码块使用 **JSONC 风格**（带 `//` 注释）。

**真正落盘到本地的运行时文件必须是纯 JSON，不能带注释。**

也就是说：
- 本文 = 设计参考 / 字段说明
- 本地 artifact = 无注释 JSON

### 1.2 这份文档统一采用当前 runtime 的 concrete envelope

V2 contract 早期草案更偏“平铺式 envelope”，
而当前项目里真正已经存在、并且更适合继续演进的 concrete model 是：

- 结构化维度：`StructuredDimensionArtifact`
- digest sidecar：`DigestDimensionSidecar`

所以本文的 concrete 决策是：

1. **结构化 JSON 维度**统一采用 `metadata + state + data + derived_metrics` 这一套 concrete envelope；
2. **digest-first 维度**主文件继续是 Markdown，配套 JSON sidecar 统一采用 `metadata + entries + source_breakdown + top_topics + derived_metrics` 这一套 concrete envelope；
3. 原来 V2 contract 里“某维度 data 内含 derived_metrics block”的语义要求，在 concrete persistence 上**统一落到顶层 `derived_metrics` 字段**，避免 `data.derived_metrics` 和顶层 `derived_metrics` 双写打架；
4. D9 / D10 / D11 / D16 的 JSON sidecar 统一用 `entry_id` 做本地 canonical key；旧草案里提过的 `event_id` / `report_id` / `topic_id`，在 concrete 落盘时不再各玩各的，而是折叠进 `entry_id` 命名语义里。

### 1.3 全维度共享的验收底线

不管是 JSON 主文件还是 Markdown + JSON sidecar，最终都必须满足：

- 数据必须 **真实**；
- 数据必须 **正确**；
- 数据必须 **新鲜**（属于当前 run）；
- 数据必须 **联网核验**；
- 禁止 placeholder / sample / representative / scaffold / 旧 run payload 冒充正式结果。

---

## 2. 全局文件总表

| 维度 | 本地主文件 | 格式 | 是否还有 sidecar | 说明 |
|---|---|---|---|---|
| D1 | `dimensions/D1_quote_snapshot.json` | JSON | 否 | 行情快照 |
| D2 | `dimensions/D2_price_window.json` | JSON | 否 | 历史价格窗口 + intraday |
| D3 | `dimensions/D3_fundamentals.json` | JSON | 否 | 基本面 |
| D4 | `dimensions/D4_valuation_ratios.json` | JSON | 否 | 估值 / 财务比率 |
| D5 | `dimensions/D5_industry_board_concept.json` | JSON | 否 | 行业 / 板块 / 概念 |
| D6 | `dimensions/D6_fund_flow.json` | JSON | 否 | 资金流 |
| D7 | `dimensions/D7_market_structure.json` | JSON | 否 | 市场结构 |
| D8 | `dimensions/D8_market_heat.json` | JSON | 否 | 市场热度 |
| D9 | `dimensions/D9_news_events.md` | Markdown | `D9_news_events_index.json` | 新闻 / 公告 / 事件 digest |
| D10 | `dimensions/D10_research_digest.md` | Markdown | `D10_research_index.json` | 研报 / 评级 digest |
| D11 | `dimensions/D11_sentiment_digest.md` | Markdown | `D11_sentiment_scores.json` | 舆情 / 话题 digest |
| D12 | `dimensions/D12_event_rule_metadata.json` | JSON | 否 | 事件 / 制度元数据 |
| D13 | `dimensions/D13_commodity_special.json` | JSON | 否 | 商品专项（A 股 phase-1 边界位） |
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
    "artifact_id": "D1.quote_snapshot", // 本地 artifact 唯一 ID；建议 <dimension>.<slug>
    "dimension_id": "D1", // 维度编号
    "title": "Quote Snapshot", // 给人看的标题，不参与 join
    "family": "structured_first", // 结构化维度固定写 structured_first
    "path": "dimensions/D1_quote_snapshot.json", // 当前 run 目录内的相对路径
    "ref": "dimensions/D1_quote_snapshot.json", // 对外引用路径；当前阶段通常与 path 相同
    "run_id": "run_20260422_600519_xxx", // 本次 run 的唯一 ID
    "generated_at": "2026-04-22T18:30:00+08:00", // 文件生成时间
    "as_of": "2026-04-22T18:29:12+08:00", // 数据观测时点；没有明确观测时点时可空
    "target_context": {
      "canonical_id": "cn_a.equity.600519", // 全系统 join 主键
      "symbol": "600519", // 展示码
      "display_name": "贵州茅台", // 展示名
      "asset_type": "equity", // 资产类型；A股个股通常是 equity
      "market": "cn_a", // 市场
      "exchange": "SSE", // 交易所，可空
      "currency": "CNY", // 币种，可空
      "timezone": "Asia/Shanghai" // 时区，可空
    }
  },
  "coverage_status": "available", // 面向用户的覆盖状态：available / partial / source_gap / not_applicable
  "runtime_mode": "real_fetch", // real_fetch / representative_fixture / deferred_runtime
  "runtime_state": "available", // 当前运行态，通常与 coverage_status 协同解释
  "message": "live quote captured successfully", // 人类可读的一句话说明
  "source_providers": ["akshare"], // 最终真正产出此 artifact 的 provider
  "fixture_source_providers": [], // 只有 demo/fixture 场景才应该非空
  "attempted_providers": ["akshare", "adata"], // 本轮所有尝试过的 provider
  "provider_attempts": [
    {
      "provider": "akshare", // provider 名
      "route_role": "mainline_public", // mainline_public / gated_fallback / demo_fixture / not_applicable
      "attempted": true, // 本轮是否真的尝试过
      "outcome": "available", // available / insufficient / runtime_failed / not_attempted / gated_before_enablement / not_applicable / demo_fixture
      "detail": "stock snapshot returned usable quote" // 补充说明
    }
  ],
  "state": {
    "coverage_status": "available", // 必须与顶层 coverage_status 对齐
    "missing_reasons": [], // 缺块原因，例如 ["orderbook unavailable from provider"]
    "uncertainty_flags": [], // 不确定性标记，例如 ["stale_quote", "fallback_used"]
    "fallback": null // 若启用 fallback，可写 provider 级 fallback 上下文；没用则 null
  },
  "sources": [
    {
      "provider_id": "akshare", // provider ID
      "family_name": "akshare", // provider family，可与 provider_id 相同
      "role": "primary", // primary / fallback / enrichment
      "activation_policy": "always_on", // provider 激活策略；实际值以实现枚举为准
      "provenance": "live_public", // 来源性质，例如 live_public / derived_local / gated_service
      "note": "primary A-share snapshot route" // 补充说明
    }
  ],
  "data": {}, // 维度原始/半结构化事实主体；下面 17 个维度主要就是定义这里
  "derived_metrics": {} // 所有本地派生指标统一放这里，避免写成 data.derived_metrics 与顶层重复
}
```

### 3.1 结构化 envelope 关键解释

- `metadata.target_context` 是最小 identity 真身，**不要**把 provider 原始 symbol 映射散落回每个 artifact。
- `coverage_status` 解释“这个维度最终对用户能不能用”。
- `runtime_state` 解释“本次运行实际发生了什么”。
- `source_providers` 只记最终成功上屏的源；`attempted_providers` 记录全部尝试；`provider_attempts` 记录最细粒度尝试日志。
- `data` 放**事实**；`derived_metrics` 放**本地计算出来的指标、标签、比较值、spread、ratio**。

---

## 4. digest-first 维度 sidecar 的统一 envelope

以下 envelope 适用于：
- D9 / D10 / D11 / D16 的 JSON sidecar

```jsonc
{
  "metadata": {
    "artifact_id": "D9.news_events_index", // 本地 sidecar 唯一 ID；建议 <dimension>.<slug>
    "dimension_id": "D9", // 维度编号
    "title": "News Events Index", // 人类可读标题
    "family": "digest_first", // digest sidecar 固定写 digest_first
    "path": "dimensions/D9_news_events_index.json", // sidecar 相对路径
    "ref": "dimensions/D9_news_events_index.json", // sidecar 引用路径
    "digest_ref": "dimensions/D9_news_events.md", // 对应主 Markdown 文件路径
    "run_id": "run_20260422_600519_xxx", // 本次 run ID
    "generated_at": "2026-04-22T18:30:00+08:00", // sidecar 生成时间
    "as_of": "2026-04-22T18:29:12+08:00", // 数据观测时点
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
  "runtime_state": "available", // 当前运行态
  "message": "digest and sidecar built from live sources", // 人类可读说明
  "source_providers": ["mx-search"], // 成功产出 sidecar 的 provider
  "fixture_source_providers": [], // fixture provider 列表
  "attempted_providers": ["mx-search", "thsdk"], // 全部尝试 provider
  "provider_attempts": [
    {
      "provider": "mx-search",
      "route_role": "mainline_public",
      "attempted": true,
      "outcome": "available",
      "detail": "returned usable item list"
    }
  ],
  "missing_reasons": [], // sidecar 缺项原因
  "uncertainty_flags": [], // 不确定性标记
  "fallback": null, // fallback 上下文
  "sources": [
    {
      "provider_id": "mx-search",
      "family_name": "mx-search",
      "role": "primary",
      "activation_policy": "always_on",
      "provenance": "live_service",
      "note": "target-facing search source"
    }
  ],
  "entries": [
    {
      "entry_id": "event:mx-search:20260422:001", // 本地 canonical entry key；所有 digest 维度统一用这个
      "title": "公司发布 2025 年报", // 条目标题
      "source": "上交所公告", // 条目来源
      "md_anchor": "#公司发布-2025-年报", // 必须能回链 Markdown 主文中的锚点
      "date": "2026-04-22", // 事件日期；没有则可空
      "event_time": "2026-04-22T09:10:00+08:00", // 更细时间；没有则可空
      "event_type": "announcement", // D9 常用；其他维度可以为空
      "institution": null, // D10 常用；其他维度通常为空
      "rating": null, // D10 常用
      "rating_action": null, // D10 常用
      "topic": null, // D11 常用
      "topic_scope": null, // D11 常用；target_linked / market_wide
      "stance": null, // D11 常用；bullish / bearish / mixed / neutral_or_mixed
      "mention_count": null, // D11 常用；提及次数
      "region": null, // D16 常用
      "category": null, // D16 常用
      "impact_channels": [], // D16 常用；事件如何影响市场，例如 ["rates", "risk_appetite"]
      "affected_markets": [], // D16 常用；受影响市场，例如 ["cn_a", "hk", "us"]
      "evidence_refs": ["raw/mx-search/20260422/abc.json"], // 回溯原始证据的相对路径或 ID
      "summary": "年报披露超预期，利润增速改善。", // 本条简短摘要
      "derived_metrics": {
        "importance": 0.86 // 条目级派生指标，维度不同可放不同字段
      }
    }
  ],
  "source_breakdown": [
    {
      "source": "mx-search", // 来源名
      "type": "search_result", // 来源类型，例如 search_result / forum / media / official_announcement
      "item_count": 10, // 原始抓取数量
      "effective_item_count": 6 // 过滤去重后真正用于 digest 的数量
    }
  ],
  "top_topics": [], // D11 重点使用；其他维度通常留空
  "linked_d9_event_ids": [], // D11 等维度可回链 D9 事件
  "coverage_window": "2026-04-15~2026-04-22", // 覆盖时间窗说明
  "derived_metrics": {
    "entry_count": 6 // sidecar 层汇总指标
  }
}
```

### 4.1 digest sidecar 关键解释

- `entry_id` 是本地统一 canonical 条目 ID，**不再为每个 digest 维度单独发明 event_id / report_id / macro_id 顶层字段**。
- 真正的“这是新闻事件、这是研报、这是宏观事件”的语义，放在：
  - `event_type`
  - `institution / rating / rating_action`
  - `topic / topic_scope / stance`
  - `region / category / impact_channels / affected_markets`
- `source_breakdown` 是每个 digest-first 维度都值得保留的治理字段，因为它直接回答“这份 digest 到底基于多少可用原始材料”。

---

## 5. Markdown 主文件的通用纪律（D9 / D10 / D11 / D16）

Markdown 主文件不需要 JSON envelope，但必须遵守：

1. 主文是**给人和 LLM 直接读**的；
2. sidecar 每个条目都必须能通过 `md_anchor` 回链主文；
3. 主文不能是空 scaffold；
4. digest 内容必须来自真实联网材料，而不是模板段落；
5. 对 D11 / D16 这类维度，主文的章节 skeleton 是冻结的，不能自由发挥导致结构漂移。

---

# 6. D1 — `D1_quote_snapshot.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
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
    "change_amount": 15.70, // 相对昨收涨跌额
    "change_pct": 0.939, // 相对昨收涨跌幅，单位 %
    "volume_shares": 3520180, // 成交股数
    "turnover_cny": 5943000000, // 成交额，人民币
    "amplitude_pct": 1.454, // (high-low)/prev_close * 100
    "turnover_rate_pct": 0.28, // 换手率，单位 %；拿不到可空
    "limit_up_price": 1839.53, // 涨停价，普通 A 股通常 = prev_close * 1.1
    "limit_down_price": 1505.07, // 跌停价
    "quote_timestamp": "2026-04-22T14:56:12+08:00", // provider 报价时间
    "trade_date": "2026-04-22", // 所属交易日
    "currency": "CNY" // 币种
  },
  "orderbook_lite": {
    "bids": [
      {"level": 1, "price": 1687.90, "volume_shares": 3200}, // 买一
      {"level": 2, "price": 1687.80, "volume_shares": 1800}
    ],
    "asks": [
      {"level": 1, "price": 1688.10, "volume_shares": 2100}, // 卖一
      {"level": 2, "price": 1688.20, "volume_shares": 1700}
    ],
    "best_bid": 1687.90, // 最优买价
    "best_ask": 1688.10, // 最优卖价
    "spread": 0.20, // 买一卖一价差
    "spread_bps": 1.18, // 价差基点
    "total_bid_volume_shares": 5000, // 当前展示层累计买量
    "total_ask_volume_shares": 3800 // 当前展示层累计卖量
  },
  "trading_status": {
    "market_status": "trading", // trading / closed / pre_open / midday_break / auction / halted
    "session_phase": "continuous_auction", // 连续竞价 / 集合竞价 / 午休等
    "is_halted": false, // 是否停牌
    "halt_reason": null, // 停牌原因；无则为空
    "tradable": true, // 当前是否可交易
    "limit_state": "normal", // normal / limit_up / limit_down
    "stale_quote": false, // 报价是否陈旧
    "source_delay_seconds": 3 // 观测到的源延迟秒数；拿不到可空
  }
}
```

## 6.2 推荐 `derived_metrics`

```jsonc
{
  "gap_from_prev_close_pct": 0.939, // 与昨收偏离
  "intraday_range_pct": 1.454, // 日内振幅
  "book_imbalance_ratio": 0.136, // (bid-ask)/(bid+ask)
  "turnover_velocity_label": "high", // 低/中/高活跃度标签
  "quote_quality_label": "usable_live_snapshot" // 当前快照质量标签
}
```

---

# 7. D2 — `D2_price_window.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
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
        "change_pct": 0.939
      }
    ]
  },
  "intraday_window": {
    "frequency": "1m", // 1m / 5m；拿不到可空或 coverage 降级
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
    "coverage_note": "latest trading session intraday bars" // 覆盖说明
  }
}
```

## 7.2 推荐 `derived_metrics`

```jsonc
{
  "return_1d_pct": 0.939,
  "return_5d_pct": 2.184,
  "return_20d_pct": 5.621,
  "return_60d_pct": 11.302,
  "ma5": 1668.2,
  "ma10": 1651.9,
  "ma20": 1624.4,
  "ma60": 1516.8,
  "vs_ma20_pct": 3.91,
  "vs_ma60_pct": 11.28,
  "high_20d": 1695.2,
  "low_20d": 1548.0,
  "realized_vol_20d_pct": 21.4 // 20日实现波动率，可空
}
```

---

# 8. D3 — `D3_fundamentals.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
- 执行动作：`full_rebuild`

## 8.1 最终 `data` 形态

```jsonc
{
  "issuer_profile": {
    "company_name_cn": "贵州茅台酒股份有限公司", // 公司全称
    "security_name": "贵州茅台", // 证券简称
    "listing_date": "2001-08-27", // 上市日期
    "listing_board": "main_board", // 主板 / 科创板 / 创业板 / 北交所等
    "industry_level1": "食品饮料", // 一级行业
    "industry_level2": "白酒", // 二级行业
    "province": "贵州", // 注册地或公司所在地
    "city": "遵义", // 城市
    "website": "https://www.moutaichina.com", // 官网；拿不到可空
    "business_scope": "茅台酒及系列酒生产销售", // 主营业务摘要
    "controlling_shareholder": "中国贵州茅台酒厂（集团）有限责任公司", // 控股股东
    "actual_controller": "贵州省人民政府国有资产监督管理委员会", // 实际控制人
    "employee_count": 36500 // 员工数；拿不到可空
  },
  "core_financials": {
    "report_period": "2025-12-31", // 最近报告期
    "report_type": "annual", // annual / interim / q1 / q3
    "reporting_currency": "CNY", // 报表币种
    "revenue_ttm_cny": 177500000000, // 滚动营收
    "net_profit_ttm_cny": 89200000000, // 滚动净利润
    "net_profit_ex_nonrecurring_ttm_cny": 88100000000, // 扣非净利润
    "operating_cashflow_ttm_cny": 104300000000, // 经营现金流
    "total_assets_cny": 310000000000, // 总资产
    "total_liabilities_cny": 68000000000, // 总负债
    "shareholders_equity_cny": 242000000000, // 归母净资产或股东权益
    "eps_basic_ttm": 71.02, // 基本 EPS
    "bps": 192.7, // 每股净资产
    "gross_margin_pct": 92.4, // 毛利率
    "net_margin_pct": 50.3 // 净利率
  },
  "reporting_meta": {
    "latest_report_disclosure_date": "2026-03-30", // 最近报告披露日
    "fiscal_year": 2025, // 财年
    "audited": true, // 是否审计
    "accounting_standard": "PRC GAAP", // 会计准则
    "stale_days": 23, // 报表距离当前 run 的天数
    "source_statement_date": "2025-12-31" // 原报表日期
  }
}
```

## 8.2 推荐 `derived_metrics`

```jsonc
{
  "revenue_yoy_pct": 14.6,
  "net_profit_yoy_pct": 16.2,
  "roe_ttm_pct": 36.9,
  "debt_to_asset_pct": 21.9,
  "cashflow_to_profit_ratio": 1.17,
  "financial_quality_label": "high_quality"
}
```

---

# 9. D4 — `D4_valuation_ratios.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
- 执行动作：`full_rebuild`

## 9.1 最终 `data` 形态

```jsonc
{
  "valuation": {
    "total_market_cap_cny": 2120000000000, // 总市值
    "free_float_market_cap_cny": 1810000000000, // 流通市值
    "pe_ttm": 24.2, // TTM PE
    "pe_lyr": 26.0, // 静态 PE；拿不到可空
    "pb": 8.76, // PB
    "ps_ttm": 11.9, // PS(TTM)
    "pcf_operating_ttm": 20.3, // 经营现金流口径 PCF
    "dividend_yield_ttm_pct": 3.1 // 股息率
  },
  "profitability": {
    "roe_ttm_pct": 36.9,
    "roa_ttm_pct": 28.7,
    "gross_margin_pct": 92.4,
    "net_margin_pct": 50.3,
    "operating_margin_pct": 66.1
  },
  "growth": {
    "revenue_yoy_pct": 14.6,
    "net_profit_yoy_pct": 16.2,
    "eps_yoy_pct": 15.9,
    "revenue_cagr_3y_pct": 13.4,
    "net_profit_cagr_3y_pct": 14.1
  },
  "cashflow_quality": {
    "operating_cashflow_ttm_cny": 104300000000,
    "free_cashflow_ttm_cny": 91200000000,
    "ocf_to_revenue_pct": 58.8,
    "ocf_to_netprofit_ratio": 1.17,
    "capex_ttm_cny": 13100000000
  }
}
```

## 9.2 推荐 `derived_metrics`

```jsonc
{
  "valuation_percentile_in_peer_group": 0.74, // 同行业估值分位
  "profitability_label": "very_strong",
  "growth_label": "stable_high_growth",
  "cashflow_quality_label": "excellent",
  "valuation_judgement": "not_cheap_but_quality_supported"
}
```

---

# 10. D5 — `D5_industry_board_concept.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
- 执行动作：`full_rebuild`

## 10.1 最终 `data` 形态

```jsonc
{
  "industry": {
    "classification_system": "sw", // 申万/中信/东财等
    "level1_name": "食品饮料",
    "level2_name": "白酒",
    "level3_name": null, // 没有则空
    "industry_code": "801120", // 对应行业编码
    "as_of_date": "2026-04-22"
  },
  "boards": {
    "primary_board": "白酒板块", // 最主要板块
    "memberships": [
      {
        "board_type": "industry_board", // industry_board / style_board / exchange_board / custom_board
        "board_name": "白酒板块",
        "board_code": "BK0475",
        "board_rank_by_turnover": 5, // 当前板块按成交额排名
        "board_return_20d_pct": 6.1, // 板块 20 日涨跌幅
        "is_primary": true // 是否主板块
      }
    ]
  },
  "concepts": {
    "memberships": [
      {
        "concept_name": "高端消费",
        "concept_code": "GN0001",
        "heat_rank": 12, // 概念热度排名；拿不到可空
        "reason_tag": "消费升级" // 加入该概念的解释性标签
      }
    ]
  },
  "peer_context": {
    "peer_universe_name": "A-share white liquor peers", // 该 peer 集合的名称
    "peer_count": 18, // 同组样本数
    "selected_peers": [
      {
        "canonical_id": "cn_a.equity.000858",
        "symbol": "000858",
        "display_name": "五粮液",
        "same_industry": true,
        "same_primary_board": true
      }
    ],
    "target_rank_by_market_cap": 1, // 在 peer group 中按市值排名
    "target_rank_by_return_20d": 4 // 在 peer group 中按 20 日收益排名
  }
}
```

## 10.2 推荐 `derived_metrics`

```jsonc
{
  "board_count": 1,
  "concept_count": 3,
  "peer_group_market_cap_percentile": 1.0,
  "peer_group_return_20d_percentile": 0.78,
  "positioning_label": "industry_leader_with_high_theme_relevance"
}
```

---

# 11. D6 — `D6_fund_flow.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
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
        "net_inflow_total_cny": 0 // 若按分项平衡后计算可得；拿不到可空
      }
    ]
  },
  "sector_flow": {
    "sector_name": "白酒", // 目标所属板块/行业
    "sector_net_inflow_cny": 2800000000, // 所属板块净流入
    "sector_rank_by_inflow": 3, // 在所有板块中的流入排名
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
    "buy_ratio_pct": 15.3, // 大单买入额 / 成交额
    "sell_ratio_pct": 9.9, // 大单卖出额 / 成交额
    "net_ratio_pct": 5.4 // 大单净流入额 / 成交额
  }
}
```

## 11.2 推荐 `derived_metrics`

```jsonc
{
  "net_inflow_turnover_ratio_pct": 5.4, // 主力净流入占成交额比例
  "flow_trend_5d_label": "improving", // 5日趋势标签
  "security_vs_sector_flow_strength": 1.32, // 个股相对板块的资金流强度比
  "main_force_dominance_label": "strong_inflow" // 主力主导方向标签
}
```

---

# 12. D7 — `D7_market_structure.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
- 执行动作：`retain_and_patch`

## 12.1 最终 `data` 形态

```jsonc
{
  "northbound": {
    "applicable": true, // 是否适用于北向持股语义
    "holding_shares": 12500000, // 北向持股数量
    "holding_value_cny": 21100000000, // 北向持股市值
    "holding_change_shares_1d": 120000, // 单日变动
    "holding_change_value_cny_1d": 203000000, // 单日变动市值
    "disclosure_date": "2026-04-22" // 数据披露日期
  },
  "margin": {
    "financing_balance_cny": 5100000000, // 融资余额
    "financing_change_1d_cny": 82000000, // 融资余额单日变化
    "securities_lending_balance_cny": 430000000, // 融券余额
    "securities_lending_change_1d_cny": -12000000, // 融券余额单日变化
    "margin_buy_amount_cny": 380000000, // 融资买入额
    "short_sell_amount_cny": 56000000 // 融券卖出额
  },
  "dragon_tiger": {
    "latest_listed_date": null, // 最近龙虎榜日期；若近期无上榜则空
    "listed_reason": null, // 上榜原因
    "buy_top5_total_cny": null, // 龙虎榜买前五合计
    "sell_top5_total_cny": null, // 龙虎榜卖前五合计
    "net_buy_cny": null, // 龙虎榜净买入
    "top_seats": [] // 营业部/机构席位列表
  },
  "shareholder_changes": {
    "recent_changes": [
      {
        "date": "2026-04-10",
        "holder_name": "某机构账户",
        "action_type": "increase", // increase / decrease / pledge_release / other
        "shares_changed": 180000,
        "pct_of_total_share_cap": 0.014
      }
    ]
  },
  "pledge": {
    "pledged_share_pct_of_total": 0.0, // 占总股本比例
    "pledged_share_pct_of_holder": 0.0, // 占持股比例
    "latest_disclosure_date": null,
    "risk_label": "low" // low / medium / high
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
    "governance_flags": [] // 结构性风险或治理标签
  }
}
```

## 12.2 推荐 `derived_metrics`

```jsonc
{
  "northbound_signal": "steady_accumulation",
  "leverage_signal": "mildly_risk_on",
  "dragon_tiger_heat_label": "none_recently",
  "pledge_risk_label": "low",
  "structure_risk_summary": "clean_structure"
}
```

---

# 13. D8 — `D8_market_heat.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
- 执行动作：`full_rebuild`

## 13.1 最终 `data` 形态

```jsonc
{
  "heat_rank": {
    "target_popularity_rank": 18, // 目标热度排名
    "target_popularity_score": 82.4, // provider 原始热度分；拿不到可空
    "board_heat_rank": 5, // 所属板块热度排名
    "consecutive_limit_up_rank": null, // 若不适用则空
    "search_heat_rank": 12 // 搜索热度排名；拿不到可空
  },
  "market_breadth": {
    "up_count": 3120, // 上涨家数
    "down_count": 1850, // 下跌家数
    "flat_count": 96, // 平盘家数
    "limit_up_count": 72, // 涨停家数
    "limit_down_count": 5, // 跌停家数
    "advancing_ratio_pct": 61.3, // 上涨家数占比
    "above_ma20_ratio_pct": 57.1, // 站上 MA20 的股票占比；拿不到可空
    "above_ma60_ratio_pct": 49.8, // 站上 MA60 的股票占比；拿不到可空
    "max_consecutive_limit_up": 4 // 最高连板数
  }
}
```

## 13.2 推荐 `derived_metrics`

```jsonc
{
  "heat_score": 79.2, // 综合热度分；非空时必须可追溯
  "breadth_score": 73.0, // 宽度得分
  "target_heat_label": "hot", // cold / warm / hot / overheated
  "market_regime_label": "risk_on", // risk_on / neutral / risk_off
  "target_vs_market_divergence": "target_hotter_than_market" // 目标与市场热度是否背离
}
```

> 说明：
> - `derived_metrics` 这个 block 本身是必需的；
> - 但其中某些 leaf（如 `heat_score`）可以在 phase-1 先允许为空；
> - 一旦非空，就必须能回溯到 `heat_rank + market_breadth` 的已落盘事实。

---

# 14. D9 — `D9_news_events.md` + `D9_news_events_index.json`

- 类型：Markdown 主文 + JSON sidecar
- A 股适用性：适用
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
      "entry_id": "event:mx-search:20260422:001", // 本地事件条目 ID
      "title": "公司披露 2025 年报并公布分红方案",
      "source": "上交所公告", // 来源站点或 provider
      "md_anchor": "#公司披露-2025-年报并公布分红方案", // 回链主文
      "date": "2026-04-22",
      "event_time": "2026-04-22T09:10:00+08:00",
      "event_type": "announcement", // announcement / regulation / media / unusual_move / risk_warning
      "summary": "年报利润增长稳定，拟现金分红。", // 条目简述
      "evidence_refs": ["raw/mx-search/20260422/announcement_001.json"],
      "derived_metrics": {
        "importance": 0.92, // 事件重要度
        "target_relevance": 1.0, // 与目标直接相关程度
        "sentiment_hint": "positive" // 粗粒度情绪提示
      }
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
  "top_topics": [], // D9 默认留空
  "linked_d9_event_ids": [], // D9 自己通常留空
  "coverage_window": "request_window", // 通常写 request_window 或明确时间窗
  "derived_metrics": {
    "entry_count": 5,
    "announcement_count": 2,
    "regulation_event_count": 1,
    "media_event_count": 2
  }
}
```

---

# 15. D10 — `D10_research_digest.md` + `D10_research_index.json`

- 类型：Markdown 主文 + JSON sidecar
- A 股适用性：适用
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
      "entry_id": "report:citic:20260421:001", // 本地研报条目 ID
      "title": "高端白酒景气延续，维持买入",
      "source": "中信证券研报库",
      "md_anchor": "#高端白酒景气延续维持买入",
      "date": "2026-04-21",
      "institution": "中信证券", // 机构名
      "rating": "buy", // 评级
      "rating_action": "maintain", // maintain / upgrade / downgrade / initiate
      "summary": "预计渠道动销稳健，利润弹性持续。",
      "evidence_refs": ["raw/mx-search/20260421/report_001.json"],
      "derived_metrics": {
        "importance": 0.84,
        "target_price_cny": 1920.0, // 目标价
        "eps_fy1": 74.2, // FY1 EPS 预测
        "eps_fy2": 81.5, // FY2 EPS 预测
        "forecast_revision_direction": "up" // 上调 / 下调 / 维持
      }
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
  "coverage_window": "last_90_days", // 研报通常用更长时间窗
  "derived_metrics": {
    "entry_count": 7,
    "buy_or_equivalent_count": 5,
    "average_target_price_cny": 1886.0,
    "consensus_direction": "constructive"
  }
}
```

---

# 16. D11 — `D11_sentiment_digest.md` + `D11_sentiment_scores.json`

- 类型：Markdown 主文 + JSON sidecar
- A 股适用性：适用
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
      "entry_id": "sent:forum:20260422:001", // 本地舆情条目 ID
      "title": "白酒板块资金回流讨论",
      "source": "东方财富股吧", // 论坛/媒体/社交平台来源
      "md_anchor": "#白酒板块资金回流讨论",
      "date": "2026-04-22",
      "topic": "白酒板块资金回流", // 话题名
      "topic_scope": "target_linked", // target_linked / market_wide
      "stance": "bullish", // bullish / bearish / mixed / neutral_or_mixed
      "mention_count": 126, // 提及次数
      "summary": "讨论集中在消费复苏和机构加仓。",
      "evidence_refs": ["raw/crawler/20260422/forum_001.json"],
      "derived_metrics": {
        "confidence": 0.77,
        "novelty": 0.43, // 相比前几日是否出现新叙事
        "noise_risk": 0.31 // 噪音风险
      }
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
      "llm_digest": "讨论集中在资金回流、渠道改善和估值修复。"
    },
    {
      "topic": "消费复苏不及预期",
      "topic_scope": "market_wide",
      "stance": "bearish",
      "mention_count": 87,
      "llm_digest": "担忧宏观消费恢复力度不够。"
    }
  ],
  "linked_d9_event_ids": [
    "event:mx-search:20260422:001" // 与 D9 事件的回链
  ],
  "coverage_window": "72h_rolling", // 舆情推荐用 rolling 时间窗
  "derived_metrics": {
    "sentiment_balance_score": 0.28, // 正负叙事平衡值
    "attention_concentration_score": 0.62, // 关注是否高度集中在少数话题
    "narrative_divergence_score": 0.41, // 多空分歧程度
    "overall_sentiment_label": "mildly_bullish"
  }
}
```

---

# 17. D12 — `D12_event_rule_metadata.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用但部分 block 为保留位
- 执行动作：`retain_and_patch`

## 17.1 最终 `data` 形态

```jsonc
{
  "actions": {
    "dividends": [
      {
        "announcement_date": "2026-03-30",
        "record_date": "2026-06-15",
        "ex_date": "2026-06-16",
        "cash_dividend_per_share_cny": 27.6,
        "stock_bonus_ratio": 0.0,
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
        "report_period": "2026-Q1",
        "expected_disclosure_date": "2026-04-28",
        "actual_disclosure_date": null,
        "status": "scheduled" // scheduled / released / delayed
      }
    ],
    "latest_report_date": "2026-03-30"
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
    "t_plus_rule": "T+1", // A股常规 T+1
    "lot_size_shares": 100, // 一手股数
    "price_limit_pct": 10.0, // 涨跌停限制；ST 可能不同
    "marginable": true, // 是否融资融券标的
    "short_selling_allowed": true, // 是否允许融券做空
    "northbound_eligible": true, // 是否北向可交易
    "risk_warning_board": false // 是否 ST / *ST / 风险警示
  }
}
```

## 17.2 推荐 `derived_metrics`

```jsonc
{
  "next_corporate_action_date": "2026-06-16",
  "days_to_next_earnings": 6,
  "rule_complexity_label": "standard_cn_a_equity",
  "event_density_90d": 3 // 近90天公司行为密度
}
```

---

# 18. D13 — `D13_commodity_special.json`

- 类型：结构化 JSON 主文件
- A 股适用性：**不适用（边界位）**
- 执行动作：`boundary_only`

## 18.1 最终 `data` 形态

```jsonc
{
  "applicability_context": {
    "applicable": false, // 明确不适用
    "reason": "commodity_special is not applicable to cn_a equity target", // 不适用原因
    "expected_asset_types": ["commodity_futures", "commodity_spot"], // 这个维度真正期待的资产类型
    "current_target_asset_type": "equity" // 当前目标资产类型
  },
  "inventory": null, // A股个股 phase-1 不填
  "basis": null, // A股个股 phase-1 不填
  "warehouse_receipts": null, // A股个股 phase-1 不填
  "delivery": null // A股个股 phase-1 不填
}
```

## 18.2 推荐 `derived_metrics`

```jsonc
{}
```

> 说明：
> - D13 对 A 股 phase-1 不是“抓取失败”，而是**业务不适用**；
> - 所以应明确落成一个 honest `not_applicable` artifact，而不是不落文件或伪装成 source_gap。

---

# 19. D14 — `D14_index_benchmark.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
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
    "up_down_ratio": 1.69, // 上涨/下跌家数比
    "new_high_count_20d": 268, // 20日新高家数
    "new_low_count_20d": 44, // 20日新低家数
    "above_ma20_ratio_pct": 57.1,
    "above_ma60_ratio_pct": 49.8,
    "median_return_20d_pct": 2.4 // 市场中位数 20 日涨跌幅
  },
  "constituent_snapshot": {
    "target_in_benchmarks": [
      {
        "benchmark_symbol": "CSI300",
        "included": true,
        "weight_pct": 4.21, // 目标在该指数中的权重
        "percentile_return_20d": 0.74, // 相对指数成分股的收益分位
        "percentile_turnover": 0.68 // 相对成分股换手分位
      }
    ],
    "comparison_note": "target is a heavyweight constituent in major broad benchmarks"
  }
}
```

## 19.2 推荐 `derived_metrics`

```jsonc
{
  "relative_strength_vs_primary_benchmark_20d_pct": 1.26,
  "breadth_regime_label": "healthy_risk_on",
  "target_outperforming_primary_benchmark": true,
  "benchmark_alignment_label": "leader_with_market_support"
}
```

---

# 20. D15 — `D15_convertible_bond_linkage.json`

- 类型：结构化 JSON 主文件
- A 股适用性：条件性适用
- 执行动作：`full_rebuild`

## 20.1 最终 `data` 形态

```jsonc
{
  "mapping": {
    "applicable": true, // 是否存在有效可转债映射
    "mapping_source": "akshare", // 映射来源
    "mapping_confidence": 0.98, // 映射可信度
    "stock_canonical_id": "cn_a.equity.600XXX",
    "stock_symbol": "600XXX",
    "bond_canonical_id": "cn_a.convertible_bond.110XXX",
    "bond_symbol": "110XXX",
    "bond_display_name": "XX转债"
  },
  "convertible_snapshot": {
    "last_price": 132.50, // 转债现价
    "conversion_price": 98.40, // 转股价
    "conversion_value": 121.30, // 按正股价格计算的转股价值
    "pure_bond_value": 108.20, // 纯债价值
    "remaining_years": 4.3, // 剩余年限
    "maturity_date": "2030-08-15", // 到期日
    "credit_rating": "AAA", // 信用评级
    "outstanding_amount_cny": 7800000000 // 存续规模
  },
  "premium_metrics": {
    "conversion_premium_pct": 9.23, // 转股溢价率
    "pure_bond_premium_pct": 22.45, // 纯债溢价率
    "double_low_score": 141.73, // 双低值（常见策略指标）
    "yield_to_maturity_pct": 1.84 // 到期收益率；拿不到可空
  },
  "linkage_summary": {
    "stock_change_1d_pct": 1.20,
    "bond_change_1d_pct": 0.48,
    "correlation_20d": 0.72, // 20 日联动相关性
    "strong_redemption_flag": false, // 是否触发强赎相关风险
    "resale_flag": false, // 是否接近回售情形
    "linkage_note": "bond tracks stock but premium remains elevated" // 一句解释
  }
}
```

## 20.2 推荐 `derived_metrics`

```jsonc
{
  "arbitrage_window_label": "watch_but_not_obvious", // 是否存在明显套利窗口
  "premium_zscore": 1.12, // 溢价率相对历史的 zscore
  "strong_redemption_risk_label": "low",
  "linkage_strength_label": "moderately_strong"
}
```

> 若 `mapping.applicable = false`：
> - `coverage_status` 应为 `not_applicable`
> - `convertible_snapshot / premium_metrics / linkage_summary` 可以留空对象或 null
> - 但必须把 `mapping` 和 `reason` 解释清楚，不能伪装成 source_gap

---

# 21. D16 — `D16_external_macro_geopolitical_context.md` + `D16_external_macro_events_index.json`

- 类型：Markdown 主文 + JSON sidecar
- A 股适用性：适用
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
      "entry_id": "macro:jin10:20260422:001", // 本地宏观事件 ID
      "title": "美国 CPI 高于预期",
      "source": "Jin10 calendar + jiedu", // 主来源
      "md_anchor": "#美国-cpi-高于预期",
      "date": "2026-04-22",
      "event_time": "2026-04-22T20:30:00+08:00",
      "region": "US", // 事件所在区域
      "category": "macro_release", // macro_release / policy / geopolitics / risk_event / holiday / xnews
      "impact_channels": ["rates", "usd", "risk_appetite"], // 影响链路
      "affected_markets": ["us", "hk", "cn_a"], // 受影响市场
      "summary": "高于预期的通胀可能压制风险偏好，并推升长端利率。",
      "evidence_refs": ["raw/jin10/calendar/20260422/cpi_001.json"],
      "derived_metrics": {
        "global_risk_bias": "risk_off", // 风险偏好方向
        "urgency_score": 0.91, // 紧急程度
        "surprise_direction": "hotter_than_expected", // 是否超预期偏鹰
        "policy_direction_hint": "hawkish" // 政策方向提示
      }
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
  "top_topics": [], // D16 默认留空；重点在 event index 而不是舆情 topic
  "linked_d9_event_ids": [], // D16 通常不直接回链 D9
  "coverage_window": "last_72h_plus_key_upcoming_events", // 推荐覆盖窗口
  "derived_metrics": {
    "aggregate_risk_bias": "mixed_to_risk_off", // 本轮整体风险偏好方向
    "max_urgency_score": 0.91, // 最高紧急度
    "macro_release_count": 5,
    "geopolitical_event_count": 2,
    "holiday_context_present": true
  }
}
```

---

# 22. D17 — `D17_global_regime_factor_board.json`

- 类型：结构化 JSON 主文件
- A 股适用性：适用
- 执行动作：`retain_and_patch`

## 22.1 最终 `data` 形态

```jsonc
{
  "equity_indices": {
    "as_of": "2026-04-22T18:20:00+08:00", // 本因子板观测时点
    "entries": [
      {
        "canonical_id": "global.index.sp500",
        "symbol": "^GSPC",
        "display_name": "S&P 500",
        "target_market": "global", // global / cn / hk / us；bridge index 不能省略
        "latest_value": 5230.4,
        "change_1d_pct": 0.56,
        "change_5d_pct": 1.82,
        "change_20d_pct": 3.14,
        "change_60d_pct": 7.98,
        "vs_ma20_pct": 1.72,
        "vs_ma60_pct": 5.21,
        "provider": "yfinance"
      },
      {
        "canonical_id": "cn_a.index.000300",
        "symbol": "CSI300",
        "display_name": "沪深300",
        "target_market": "cn", // D17 中允许 bridge index，但仍挂在 equity_indices 内
        "latest_value": 3852.2,
        "change_1d_pct": 0.83,
        "change_5d_pct": 1.94,
        "change_20d_pct": 4.36,
        "change_60d_pct": 8.12,
        "vs_ma20_pct": 2.23,
        "vs_ma60_pct": 4.88,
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
        "open_interest": null, // 拿不到可空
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
      "is_proxy": false, // 若用 broad USD proxy，应写 true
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
  }
}
```

## 22.2 推荐 `derived_metrics`

```jsonc
{
  "gold_silver_ratio": 82.65, // 金银比
  "us10y_minus_2y_bp": -40.0, // 10Y - 2Y 利差，单位 bp
  "brent_wti_spread": 3.8, // Brent-WTI 价差
  "equity_vol_consistency_label": "risk_on_consistent", // 股指与 VIX 是否一致
  "dollar_liquidity_signal": "mild_tightening", // 美元/利率方向对流动性的提示
  "cross_asset_regime_label": "soft_risk_on_with_firm_dollar" // 跨资产 regime 总结
}
```

> D17 注意：
> - D17 的必需事实块是 **8 个因子块 + 顶层 `derived_metrics`**；
> - 不能把 D17 写成一团“global summary”；
> - 也不能把 D14 的内部 benchmark 语义和 D17 的全球因子板混在一起。

---

## 23. `entry_id` 命名建议（digest sidecar）

为了让 D9 / D10 / D11 / D16 不再各玩各的，建议统一：

- D9：`event:<source>:<yyyymmdd>:<seq_or_external_id>`
- D10：`report:<institution_or_source>:<yyyymmdd>:<seq>`
- D11：`sent:<source>:<yyyymmdd>:<seq>`
- D16：`macro:<source>:<yyyymmdd>:<seq_or_external_id>`

这样做的好处：
- 本地 sidecar 统一字段名；
- 不同 digest 维度的条目可以稳定索引、去重、回链；
- 不需要继续发明 `event_id/report_id/topic_id/macro_id` 四套平行字段。

---

## 24. 这份参考对实现的直接要求

后续实现与验收，至少要满足：

1. 所有结构化维度统一采用第 3 节 envelope；
2. 所有 digest sidecar 统一采用第 4 节 envelope；
3. 各维度只替换 `data / derived_metrics / entries / source_breakdown / top_topics` 的维度内容；
4. 不允许某个维度私自造另一套 envelope；
5. 任何新增字段都必须先判断：
   - 是事实字段 → 放 `data`
   - 是派生字段 → 放 `derived_metrics`
   - 是 digest 条目字段 → 放 `entries[].*`
   - 是 provider 治理信息 → 放 `provider_attempts` / `sources`
6. D9 / D10 / D11 / D16 的主 Markdown 不能是空 scaffold；
7. D13 对 A 股 phase-1 必须保留 honest `not_applicable` 文件，不得缺席；
8. 所有通过验收的 artifact，都必须能被证明来自**真实、正确、新鲜、联网核验过**的数据。

---

## 25. 一句话收口

这份文档的作用，就是把 V2 三件套里还没写清的那层“**本地最终文件到底长什么样**”真正冻结下来：

- 结构化维度统一 envelope；
- digest-first 维度统一 sidecar；
- 17 个维度逐个给出 final local shape；
- 每个关键字段都写清楚是什么意思；
- 实现时不再允许“我以为这个字段应该长这样”的自由发挥。
