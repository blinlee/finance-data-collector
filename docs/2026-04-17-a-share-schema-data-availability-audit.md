# A 股 phase 1 schema 可获取性审计（面向 schema freeze 落地性）

- 审计时间：2026-04-17
- 审计对象：
  - PRD：`/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/2026-04-16-multi-market-data-stack-prd.md`
  - schema freeze：`/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`
- 审计范围：仅 A 股 phase 1；重点审计 D1、D2、D3、D4、D5、D6、D7、D8、D9 sidecar、D10 sidecar、D11 sidecar、D12、D13、D15、D16
- 审计原则：
  1. 先按 PRD 确认 A 股主选 / 备选技术栈。
  2. 再按 schema freeze 拆 block 与最小必需字段。
  3. 只写“已有证据支持 / 高概率可实现但待二验 / 当前无明确证据”三档。
  4. 不把本地推导字段伪装成上游直出字段。

---

## 0. 结论先行

### 0.1 总体判断

**结论：A 股 phase 1 可以落地，但只能算“块级大体可落地、叶子字段不能全量按当前 freeze 原样硬冻”。**

更准确地说：

- **D1 / D2 / D5 / D7 / D16**：落地度较高，主骨架已经有较强公开证据支撑。
- **D3 / D6 / D9 / D10 / D15**：可以做，但必须承认部分字段要么依赖跨 block 拼装，要么依赖本地派生，要么主选服务缺少公开字段 contract。
- **D4 / D8 / D12 / D13 / D11**：当前 schema 写得偏满，尤其把很多“可计算摘要值 / 语义评分 / 规则常量 / 未来披露日期”写成了像上游直出字段一样，这是本轮最大风险。

### 0.2 PRD 对 A 股主栈的审计结论

PRD 对 A 股的主骨架判断基本成立：

- `akshare`：A 股最强，尤其是 **D1-D8、D13、D15、D16** 中的结构化公开数据块。
- `adata`：在 **板块 / 概念 / 资金流 / 热度 / 北向 / 龙虎榜补位** 上很有价值。
- `efinance`：更适合作为 **D1 / D2 / D15 / D16 fallback**，尤其对实时快照、指数、可转债基础行情有补位价值。
- `mx-search` / `mx-data` / `mx-xuangu`：**方向对，但公开文档更像路由能力说明，不是字段级 contract**。做 D9/D10 很强，但直接支撑 schema freeze 的字段审计时，证据强度不如 `akshare` 这类有明确接口名与返回列的库。
- `thsdk`：**D12 增强层很强，但它给的是原始盘中/深度/竞价/大单数据，不是现成的 summary score。** 也就是说，D12 目前冻结的是“摘要结果”，而不是上游原始可直接直出的字段。

### 0.3 最大问题维度

问题最大的是以下 5 组：

1. **D4_valuation_ratios**：`ev_ebitda`、`fcf_yield` 这类高级估值指标，没有看到与 A 股主栈匹配的稳定直出证据。
2. **D8_market_heat**：`score`、`theme_heat`、`discussion_heat` 是“情绪归一化结果”，目前更多像自研评分，不是上游字段。
3. **D12_intraday_compact**：`open_auction_strength`、`close_auction_strength`、`bid_ask_imbalance` 等是摘要指标，不是 `thsdk` 原生字段。
4. **D13_corporate_actions**：`next_report_date`、`price_limit_pct` 若按“逐股上游字段”理解，证据不够硬；更像规则映射或事件推断。
5. **D11_sentiment_scores**：PRD 已明确 A 股阶段一不冻结；schema 若强冻数值分数，会制造伪确定性。

---

## 1. 审计口径与证据等级

### 1.1 证据等级

- **A｜已有明确证据支持**：公开 README / 文档中能看到明确接口名、用途、样例字段或返回列。
- **B｜高概率可实现，但需二次验证**：已有相邻能力或路由说明，能推断可拿到，但公开字段 contract 不够硬。
- **C｜当前无明确证据**：没有看到可直接支撑该字段的明确接口 / 样例，应降级或改 optional。

### 1.2 冻结建议口径

- **可冻结**：当前 block 与最小必需字段可由主 / 备栈稳定支撑。
- **需降级**：block 应保留，但部分叶子需移入 `derived_*` / `extensions` / `optional`。
- **需改成 optional**：字段存在明显证据缺口，不应作为 phase 1 最小必需字段。

---

## 2. PRD 中 A 股主选 / 备选技术栈（仅保留本次审计相关）

| 维度 | PRD 主选 | PRD 备选 | 审计备注 |
|---|---|---|---|
| D1 | `akshare` | `adata` | `efinance` 也有强补位价值 |
| D2 | `akshare` | `adata` | `efinance` 也能补位 |
| D3 | `akshare` | `mx-data` + `adata` | `akshare` 公开字段证据最强 |
| D4 | `akshare` | `mx-data` + 东财/亿牛/新浪/天天基金公开接口组合 | 高级估值字段仍偏弱 |
| D5 | `adata` | `akshare` + `mx-xuangu` | `adata` 对板块/概念更“硬” |
| D6 | `adata` | `akshare` + `mx-data` | 个股/板块/北向较强，全市场主力净流入偏弱 |
| D7 | `akshare` + `adata` | `mx-data` + `thsdk` | `akshare` 实际比 PRD 里写得还强 |
| D8 | `adata` | `akshare` + `mx-data` | 热度榜可拿，情绪分数不硬 |
| D9 | `mx-search` | `mx-data` + `thsdk` | 但字段级证据反而 `akshare` 公告接口更硬 |
| D10 | `mx-search` + 东财/亿牛/新浪/天天基金公开接口组合 | `mx-data` | 研报与盈利预测能做，但 target_price 不稳 |
| D11 | 无（阶段一不冻结） | 无 | schema 不应强冻分数 |
| D12 | `thsdk` | `akshare`（候选） | 原始盘中数据强，summary 字段弱 |
| D13 | `akshare` | `mx-search` + `thsdk` | 公司行为强，制度规则弱 |
| D15 | `akshare` | `mx-data` + `efinance` | benchmark 强，breadth 多为派生 |
| D16 | `akshare` | `mx-data` + `efinance` | A 股里最完整的“条件性维度”之一 |

---

## 3. 逐维度 / 逐 block 审计表

> 说明：
> - “最小必需字段”只写 freeze 当前真正影响可落地的关键叶子。
> - “主选可获取性 / 备选可获取性”里会明确标记 A / B / C。
> - 若需要跨多个接口拼装，也会明确写出，不伪装成单接口直出。

### 3.1 D1 `quote_snapshot.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D1 | `quote` | `last_price/prev_close/open/high/low/change_abs/change_pct/volume/amount` | **A**。`akshare.stock_zh_a_spot_em`、`stock_zh_a_hist` 系列可支撑快照核心价格量额；`stock_individual_info_em`可补静态信息 | **A**。`adata.stock.market.list_market_current()`、`efinance.stock.get_quote_snapshot()` / `get_realtime_quotes()` 公开样例字段完整 | **可冻结** |
| D1 | `session` | `status/limit_up/limit_down` | **B**。`akshare` 对 `status` 没看到强字段 contract；涨停价/跌停价也不是其 A 股主快照接口的硬证据 | **A**。`efinance.stock.get_quote_snapshot()` 样例明确有 `涨停价/跌停价`；`status` 可按交易时段推断 | **需降级**：`limit_up/limit_down` 可保留；`status` 建议标注 `derived_from_market_clock` |
| D1 | `market_micro` | `turnover_rate/amplitude_pct/bid_ask_spread_pct` | **B**。`turnover_rate`、`amplitude_pct` 在东财/快照系里可拿；`bid_ask_spread_pct` 没看到 `akshare` 主路径直出 | **A/B**。`adata.stock.market.get_market_five()`、`efinance.stock.get_quote_snapshot()` 有买一卖一价量，可本地算 `bid_ask_spread_pct` | **需降级**：`bid_ask_spread_pct` 应标明 `derived_locally` 或 optional |

**判断**：D1 主体没问题，但它不是“全靠 akshare 一把梭”。`bid_ask_spread_pct` 属于派生字段，`limit_up/limit_down` 更适合由 `efinance`/五档补位。

---

### 3.2 D2 `price_window.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D2 | `bars` | `ts/open/high/low/close/volume/amount` | **A**。`akshare.stock_zh_a_hist` 明确支撑日线；分时/分钟线也有对应路线 | **A**。`adata` 有日/分时行情；`efinance.stock.get_quote_history()` 公开支持 `1/5/15/30/60/101(日)` | **可冻结** |
| D2 | `window_stats` | `return_pct/max_drawdown_pct/avg_volume/volatility_proxy` | **A(派生)**。可直接由 `bars` 计算 | **A(派生)** | **可冻结**，但应标记 `derived_locally=true` |

**判断**：D2 没有实质障碍，是 A 股最稳的一维。真正要控制的是窗口长度与分钟粒度，不是字段可得性。

---

### 3.3 D3 `fundamentals.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D3 | `company_profile` | `entity_name/short_name/industry/business_summary/listing_date/website` | **A**。`akshare.stock_profile_cninfo` 公开字段含 `公司名称/A股简称/所属行业/上市日期/官方网站/主营业务/机构简介`；`stock_individual_info_em` 也能补行业/上市时间 | **B**。`adata.stock.finance.get_core_index()` 明确只给核心财务，不给三大表详细数据；`mx-data` 路由到财报/基本面，但公开字段 contract 不足 | **可冻结** |
| D3 | `financial_highlights` | `revenue_ttm/net_income_ttm/gross_margin_ttm/roe_ttm/debt_to_equity/free_cash_flow_ttm` | **A/B**。`akshare.stock_financial_abstract`、`stock_financial_analysis_indicator_em` 对 `revenue/net_income/gross_margin/ROE` 有强证据；`debt_to_equity` 高概率能从分析指标/资产负债表字段拼出；`free_cash_flow_ttm` **没有看到明确直出字段**，大概率需从现金流表派生 | **B**。备选路线能补财报口径，但字段粒度证据弱于 `akshare` | **需降级**：`free_cash_flow_ttm` 改 optional 或 `derived_metrics.free_cash_flow_ttm` |
| D3 | `statement_highlights` | `report_period/revenue/net_income/operating_cash_flow/free_cash_flow` | **A/B**。`akshare.stock_profit_sheet_by_report_em`、`stock_cash_flow_sheet_by_report_em` 对 `revenue/net_income/operating_cash_flow` 证据强；`free_cash_flow` 仍需派生 | **B** | **需降级**：`free_cash_flow` 不宜作为最小必需叶子 |

**判断**：D3 整体是可做的，而且比 PRD 表述更稳。真正的问题只在 **FCF 不该假装是上游直出字段**。

---

### 3.4 D4 `valuation_ratios.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D4 | `current` | `pe_ttm/pb/ps_ttm/ev_ebitda/fcf_yield` | **A/C**。`akshare.stock_value_em` 明确有 `PE(TTM)/市净率/市销率`；但 **没看到 `EV/EBITDA`、`FCF Yield` 明确直出证据**。`efinance.stock.get_base_info()` 也只强证 `PE/PB` | **B/C**。PRD 备选里 `mx-data`、东财/亿牛/新浪/天天基金组合有“估值”能力，但公开字段级 contract 不足以审计到 `ev_ebitda/fcf_yield` | **需降级** |
| D4 | `history` | `date/pe_ttm/pb/ps_ttm` | **A**。`akshare.stock_value_em` 明确说明“单次获取指定 symbol 的所有历史数据”，字段含 `PE(TTM)/市净率/市销率` | **B**。`mx-data` 可能有历史估值，但公开证据不如 `akshare` 硬 | **可冻结** |

**判断**：D4 不是整维度不能做，而是 **高级估值叶子写得过满**。当前能硬支撑的是 `pe_ttm/pb/ps_ttm` 及其历史序列。

---

### 3.5 D5 `industry_board_concept.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D5 | `classifications` | `industry/boards/concepts` | **A**。`adata` README 明确有行业/概念/概念成分/概念行情、同花顺与东财概念接口；`efinance.stock.get_belong_board()` 也可补板块归属 | **A/B**。`akshare.stock_board_industry_*`、`stock_board_concept_*` 路线存在；`mx-xuangu` 从定位上强相关，但公开字段 contract 偏弱 | **可冻结** |
| D5 | `peer_snapshot` | `symbol/name/change_pct/pe_ttm` | **B**。成分股与涨跌幅可直接拿，`pe_ttm` 需要与 D4 估值数据 join；不是单接口直出 | **B**。备选也要跨接口拼装 | **需降级**：允许保留，但注明跨维度拼装 |
| D5 | `board_metrics` | `board_change_pct/leader_symbol` | **A/B**。板块涨跌幅有强证据；`leader_symbol` 更像“板块内涨幅领先股”，需要从成分股行情派生，不是上游固定字段 | **B** | **需降级**：`leader_symbol` 建议改 `derived_leader_symbol` |

**判断**：D5 的块级结构没问题，问题在于 **peer / leader 其实是 join 结果，不是单源直出**。

---

### 3.6 D6 `fund_flow.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D6 | `security_flow` | `main_net_inflow/super_large_order_net_inflow/large_order_net_inflow` | **A/B**。`adata.stock.market.get_capital_flow_min()` / `get_capital_flow()` 明确是个股资金流；`akshare.stock_individual_fund_flow` 也有强支持 | **A/B**。`akshare` 补位强；`mx-data` 公开字段 contract 偏弱 | **可冻结** |
| D6 | `board_flow` | `board_name/board_net_inflow` | **A**。`adata.stock.market.all_capital_flow_east()` 明确是概念/板块近 N 日资金流；`akshare.stock_sector_fund_flow_rank` 也可补 | **A/B** | **可冻结** |
| D6 | `market_flow` | `northbound_net_inflow/market_main_net_inflow` | **A/C**。`adata.sentiment.north.north_flow_current/min/flow()` 对北向净流入证据强；**但 `market_main_net_inflow` 没看到同等硬度的 A 股全市场主力净流入口径接口** | **B/C**。`mx-data` 或许可做，但公开字段 contract 不够 | **需降级**：`market_main_net_inflow` 改 optional |

**判断**：D6 不是“资金流拿不到”，而是 **个股 / 板块 / 北向强，全市场主力净流入这个叶子不够硬**。

---

### 3.7 D7 `market_structure.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D7 | `trading_seats` | `seat_name/trade_date/net_buy` | **A**。`akshare.stock_lhb_hyyyb_em`、`stock_lhb_traderstatistic_em`、`stock_lhb_jgmmtj_em` 明确给营业部 / 机构买卖净额 / 上榜日 | **B**。`adata.sentiment.hot.list_a_list_daily()` / `get_a_list_info()` 也有龙虎榜详情，但字段公开展示不如 `akshare` 细 | **可冻结** |
| D7 | `northbound` | `holding_value/holding_change` | **A**。`akshare.stock_hsgt_hold_stock_em`、`stock_hsgt_stock_statistics_em` 明确有持股市值与多日变化 | **A**。`adata.sentiment.north.*` 也能做北向资金流与历史流向 | **可冻结** |
| D7 | `margin_financing_securities_lending` | `financing_balance/balance_change/securities_lending_balance` | **A/B**。`akshare.stock_margin_detail_sse/szse` 明确有融资余额、融券余量/余额；`balance_change` 可由日期差分得到 | **B** | **可冻结**，但 `balance_change` 标记派生 |
| D7 | `longhubang` | `trade_date/reason/net_buy` | **A**。`akshare.stock_lhb_detail_em` 明确有 `上榜日/上榜原因/龙虎榜净买额` | **A/B**。`adata` 也能拿龙虎榜清单与个股详情 | **可冻结** |
| D7 | `shareholder_changes` | `holder_name/change_type/shares_changed` | **A**。`akshare.stock_ggcg_em`、`stock_hold_management_detail_em` 明确给 `股东名称/增减/变动数量` | **B** | **可冻结** |
| D7 | `pledge` | `pledged_ratio` | **A**。`akshare.stock_cg_equity_mortgage_cninfo` 明确有 `累计质押占总股本比例` | **B** | **可冻结** |

**判断**：D7 是本轮一个“正面超预期维度”。PRD 说 `akshare` 能覆盖多个子项，这个判断经审计是成立的，而且字段级证据足够强。

---

### 3.8 D8 `market_heat.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D8 | `heat_rank` | `rank/score` | **A/C**。`adata.sentiment.hot.pop_rank_100_east`、`hot_rank_100_ths`，以及 `akshare.stock_hot_rank_em` 都能拿 **排名**；但 `score` 没有看到对应公开字段 contract | **B/C** | **需降级**：保留 `rank`，`score` 改 optional / derived |
| D8 | `market_breadth` | `advancers/decliners/limit_up_count/limit_down_count` | **A/B**。`advancers/decliners` 可由 `adata.stock.market.list_market_current()` 或 `efinance.stock.get_realtime_quotes()` 全市场涨跌统计派生；`limit_up_count/limit_down_count` 可由 `akshare.stock_zt_pool_em` / `stock_dt_pool_em` 直接计数 | **A/B** | **可冻结**，但 `advancers/decliners` 属派生统计 |
| D8 | `sentiment_proxy` | `theme_heat/discussion_heat` | **B/C**。`akshare.stock_hot_keyword_em`、`stock_hot_tweet_xq`、`stock_hot_rank_detail_em`、`adata` 热榜接口能提供原始热度信号；但 **0-1 归一化后的 `theme_heat/discussion_heat` 属自研代理分数** | **B/C** | **需降级** |

**判断**：D8 不是不能做，而是应该拆成 **原始热度观测值** 与 **自研情绪代理分数** 两层。现在 freeze 把两层混写了。

---

### 3.9 D9 `news_events_index.json`（sidecar）

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D9 | `entries[]` | `event_id/date/event_type/title/source/importance/md_anchor` | **B**。`mx-search` 官方页公开只给出“新闻/资讯/公告/研报/政策/解读 → /news-search”路由说明，说明场景匹配，但**没有公开字段 contract** | **A/B**。`akshare.stock_notice_report` 明确可拿 `公告标题/公告类型/公告日期/网址`，足够支撑 `date/title/source(event_type可归类)`；`thsdk.news` 也可补资讯流，但字段公开证据未完全对齐 schema | **需降级** |

**具体判断**：

- `date/title/source`：可做。
- `event_type`：可由公告类型 / 内容分类规则归一化得到。
- `event_id/md_anchor`：本地生成。
- `importance`：**不是上游直出字段**，应视为本地评分，建议 optional 或明确 `derived_importance`。

---

### 3.10 D10 `research_index.json`（sidecar）

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D10 | `entries[]` | `report_id/date/institution/rating/target_price/md_anchor` | **B**。`mx-search` 的“研报搜索”能力方向正确，但公开页没有字段级样例，不能直接断言 `target_price` 稳定可得 | **A/B**。`akshare.stock_research_report_em` 明确给 `机构/东财评级/日期/报告PDF链接`；`stock_profit_forecast_em/ths` 可补盈利预测，但 **`target_price` 没有在已审计公开样例中稳定出现** | **需降级** |

**具体判断**：

- `date/institution/rating`：可做。
- `report_id/md_anchor`：本地生成。
- `target_price`：当前证据不足，不应作为 phase 1 最小必需字段。

---

### 3.11 D11 `sentiment_scores.json`（sidecar）

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D11 | `scores/top_topics` | `overall_sentiment/news_sentiment/social_sentiment/buzz_level/top_topics` | **C**。PRD 已明确 A 股阶段一无稳定、经审计的情绪主路径 | **C** | **需改成 optional / 建议 phase 1 不冻结** |

**判断**：这一维最不该硬圆。若为了兼容结构保留 sidecar，建议只保留空壳 / `coverage_status=not_frozen`，不要输出看似精确的 0-1 分值。

---

### 3.12 D12 `intraday_compact.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D12 | `tick_summary` | `intraday_return_pct/first_30m_return_pct/late_session_return_pct` | **A(派生)**。`thsdk.intraday_data()`、`min_snapshot()`、`tick_level1()` 能提供分时/逐笔原始数据，摘要收益率可本地计算 | **B**。`akshare` 有分时候选，但 D12 主栈仍应是 `thsdk` | **可冻结**，需明确派生 |
| D12 | `auction_summary` | `open_auction_strength/close_auction_strength` | **B/C**。`thsdk.call_auction()`、`call_auction_anomaly()` 提供集合竞价与竞价异动原始数据，但 **没有看到 `strength` 这种现成摘要字段**；且收盘竞价强度公开证据更弱 | **C** | **需降级** |
| D12 | `depth_summary` | `bid_ask_imbalance/best_bid_volume/best_ask_volume` | **A/B**。`thsdk.depth()` 明确有买一/卖一价量，`best_bid_volume/best_ask_volume` 直出；`bid_ask_imbalance` 需本地计算 | **C** | **需降级**：不应把 `imbalance` 视为上游字段 |
| D12 | `large_order_summary` | `large_buy_count/large_sell_count/net_large_order_amount` | **A/B**。`thsdk.big_order_flow()` 明确给时间/方向/成交量/总金额，可汇总出大买/大卖次数与净额 | **C** | **可冻结**，但属摘要派生 |
| D12 | `abnormal_trades[]` | `ts/type/amount` | **A/B**。`big_order_flow()`、`call_auction_anomaly()` 能提供大单/竞价异动原始事件；`type` 需归一化 | **C** | **可冻结** |

**判断**：D12 不是字段拿不到，而是 **schema 应把它定义成“压缩摘要视图”**，不要让人误以为这些 summary score 是上游直接给的。

---

### 3.13 D13 `corporate_actions.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D13 | `actions[]` | `action_type/announcement_date/effective_date/description` | **A/B**。`akshare.stock_history_dividend_detail` 明确给 `公告日期/除权除息日/股权登记日/派息`；`stock_repurchase_em`、`stock_notice_report`、`stock_restricted_release_detail_em` 可补回购/公告/解禁等行为事件 | **B**。`mx-search` 可补事件检索；`thsdk.corporate_action()` 有“权息资料”样例 | **可冻结** |
| D13 | `earnings_calendar` | `last_report_date/next_report_date` | **A/C**。`last_report_date` 可由财报接口/公告日期拿到；**`next_report_date` 未看到强公开接口证据** | **B/C** | **需降级**：`next_report_date` 改 optional |
| D13 | `contract_specs` | `contract_multiplier/price_tick/delivery_month` | **A(null block)**。schema 已允许 A 股股票场景为空 | **A(null block)** | **可冻结**（保持 null block） |
| D13 | `rolling_schedule` | `main_contract_switch_date/next_main_contract` | **A(null block)**。A 股股票场景不适用 | **A(null block)** | **可冻结**（保持 null block） |
| D13 | `delivery_rules` | `delivery_mode/last_delivery_date` | **A(null block)**。A 股股票场景不适用 | **A(null block)** | **可冻结**（保持 null block） |
| D13 | `trading_rules` | `price_limit_pct/lot_size` | **B/C**。`lot_size=100` 可按市场制度常量给出；`price_limit_pct` 受主板/创业板/科创板/ST/上市阶段影响，**更像制度映射，不是逐股上游直出字段** | **C** | **需降级** |

**判断**：D13 block 设计本身是对的，但 **股票制度规则和公司行为事件被写在一起时，必须区分“事件数据”与“规则常量/映射”**。

---

### 3.14 D15 `index_benchmark.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D15 | `primary_benchmarks[]` | `symbol/name/change_pct` | **A**。`akshare.stock_zh_index_spot_em` / 指数行情路线可以支撑；`efinance` 也支持指数行情 | **A**。`efinance.stock.get_realtime_quotes('沪深系列指数')`、`get_members()` 等有强补位 | **可冻结** |
| D15 | `breadth_metrics` | `above_ma20_ratio/above_ma60_ratio` | **B**。可用指数成分 + D2 历史 K 线本地计算，但**没有看到 A 股主栈直接给这两个比率的标准接口** | **B** | **需降级**：应标记派生 |
| D15 | `constituent_snapshot` | `relative_strength_vs_benchmark` | **B**。可以由个股与 benchmark 窗口收益差计算，但不是上游直出字段 | **B** | **需降级** |

**判断**：D15 的 benchmark 快照稳，真正不稳的是 **breadth 与 RS 这种二阶指标**。

---

### 3.15 D16 `convertible_bond_linkage.json`

| 维度 | JSON block | 最小必需字段 | 主选技术栈可获取性 | 备选技术栈可获取性 | 结论 |
|---|---|---|---|---|---|
| D16 | `mapping` | `stock_symbol/convertible_bond_symbol/is_applicable` | **A**。`akshare.bond_zh_cov_info_ths`、`bond_cov_comparison`、`bond_cb_jsl` 都明确有 `正股代码/正股名称/转债代码` | **A**。`efinance.bond.get_all_base_info()` 明确有 `正股代码/正股名称/债券代码` | **可冻结** |
| D16 | `convertible_snapshot` | `last_price/amount` | **A**。`akshare.bond_zh_hs_cov_spot`、`bond_cb_jsl` 明确有现价/成交额 | **A** | **可冻结** |
| D16 | `premium_metrics` | `conversion_value/conversion_premium_pct` | **A**。`akshare.bond_zh_cov_value_analysis`、`bond_cov_comparison`、`bond_cb_jsl` 均明确有 `转股价值/转股溢价率` | **A** | **可冻结** |
| D16 | `linkage_summary` | `signal` | **A(本地归纳)**。上游数据足够，`signal` 是本地归纳结论 | **A(本地归纳)** | **可冻结** |

**判断**：D16 是 A 股 phase 1 里最适合正式冻结的条件性维度之一。只要遵守 `is_applicable=false != 抓取失败` 的纪律，这一维是成立的。

---

## 4. 高风险 schema 清单（当前写得偏满的字段 / block）

### 4.1 明显“像直出、其实更像派生”的字段

| 维度 | 字段 / block | 风险判断 | 推荐处理 |
|---|---|---|---|
| D3 | `financial_highlights.free_cash_flow_ttm` | 现有主栈缺少稳定直出证据，多半要从现金流表计算 | 移到 `derived_metrics` 或改 optional |
| D3 | `statement_highlights.free_cash_flow` | 同上 | 改 optional / derived |
| D4 | `current.ev_ebitda` | 未见 A 股主栈明确直出证据 | 改 optional |
| D4 | `current.fcf_yield` | 未见稳定直出证据 | 改 optional |
| D5 | `board_metrics.leader_symbol` | 更像从成分股涨幅排序得出 | 标记 `derived_leader_symbol` |
| D6 | `market_flow.market_main_net_inflow` | 未见与北向同等强度的全市场主力净流入口径公开接口 | 改 optional |
| D8 | `heat_rank.score` | 热榜排名有，标准化 score 无硬证据 | 改 optional / derived |
| D8 | `sentiment_proxy.*` | 更像自研情绪代理值 | 独立到 `derived_sentiment_proxy` |
| D9 | `entries[].importance` | 上游新闻/公告检索不直接给统一 importance | 改 optional / derived |
| D10 | `entries[].target_price` | 已审计公开样例未能稳定支撑 | 改 optional |
| D11 | 全部 `scores.*` | PRD 已写明阶段一不冻结 | phase 1 不冻结 |
| D12 | `auction_summary.*_strength` | `thsdk` 给原始竞价，不给强弱分数 | 改为 `derived_auction_summary` |
| D12 | `depth_summary.bid_ask_imbalance` | 需用买一/卖一量本地计算 | 标记 derived |
| D13 | `earnings_calendar.next_report_date` | 无硬证据 | 改 optional |
| D13 | `trading_rules.price_limit_pct` | 更像制度映射，不是逐股直出 | 改 `market_rules` / derived |
| D15 | `breadth_metrics.*` | 需要指数成分 + 历史 K 线计算 | 标记 derived |
| D15 | `constituent_snapshot.relative_strength_vs_benchmark` | 二阶派生指标 | 标记 derived |

### 4.2 容易混淆“上游原始字段”与“本地归纳结果”的维度

1. **D8**：热榜、讨论榜、概念热度是上游原始信号；`theme_heat` / `discussion_heat` 是本地模型层。
2. **D12**：`thsdk` 提供 tick / depth / 竞价 / 大单原始数据；schema 里写的是 compact summary。
3. **D15**：benchmark 行情是上游原始字段；宽度与相对强弱是二阶统计。
4. **D13**：公司行为是事件数据；交易规则是制度映射，不应混成“同一种上游字段”。

---

## 5. 建议修改列表（给主控的可执行修订建议）

### 建议 1：把“本地派生指标”从“上游直出字段”里拆出来

**建议落地：** 在 D3 / D4 / D8 / D12 / D15 统一新增一个可选 block，例如：

```json
"derived_metrics": {
  "free_cash_flow_ttm": ...,
  "fcf_yield": ...,
  "heat_score": ...,
  "bid_ask_imbalance": ...,
  "above_ma20_ratio": ...
}
```

**原因：**

- 当前 freeze 最大问题不是 block 方向错，而是把很多派生摘要写成了像上游天然字段。
- 只要把 provenance 拆清楚，schema 会立刻优雅很多，也更利于后续 validator 与 packet builder。

### 建议 2：D11 phase 1 不要硬冻数值情绪分数

**建议落地：**

- phase 1 直接把 `D11_sentiment_scores.json` 改为 optional sidecar；
- 若保留，则只允许：
  - `coverage_status: "not_frozen"`
  - `top_topics: []`
  - 或者 `scores: null`

**原因：**

- PRD 已写明 A 股阶段一没有稳定、经审计的情绪主路径。
- 现在硬冻 0-1 分值，只会制造伪精确度。

### 建议 3：D13 应拆成“事件数据”与“制度规则”两层

**建议落地：**

将：
- `actions`
- `earnings_calendar`

保留在 `corporate_actions`

将：
- `trading_rules.price_limit_pct`
- `trading_rules.lot_size`

改成：

```json
"market_rules": {
  "lot_size": 100,
  "price_limit_policy": "main_board_10pct_or_board_specific_rule",
  "source": "exchange_rule_mapping"
}
```

**原因：**

- `price_limit_pct` 对 A 股不是一个无脑逐股固定值。
- 用 `policy` / `mapping` 表达，会比现在的假精确数字更稳。

### 建议 4：D4 先只硬冻 `pe_ttm/pb/ps_ttm`，把高级估值指标延后

**建议落地：**

- phase 1 `current` 最小必需字段收缩为：`pe_ttm/pb/ps_ttm`
- `ev_ebitda/fcf_yield` 改 optional
- `history` 保留 `pe_ttm/pb/ps_ttm`

**原因：**

- 这与目前 `akshare.stock_value_em` 的公开能力高度一致。
- 不会为了“看起来专业”而写入拿不稳的字段。

### 建议 5：D9 / D10 sidecar 先只冻“索引字段”，不强冻评分或目标价

**建议落地：**

- D9 index 最小字段：`event_id/date/event_type/title/source/md_anchor`
- D10 index 最小字段：`report_id/date/institution/rating/md_anchor`
- `importance`、`target_price` 均改 optional

**原因：**

- 当前公开证据足够支撑“索引化引用”，不足以支撑“统一评分 / 目标价”作为最小必需字段。

---

## 6. 最终冻结建议（按维度汇总）

| 维度 | 最终建议 |
|---|---|
| D1 | **可冻结**；`bid_ask_spread_pct` 标记 derived/optional |
| D2 | **可冻结**；`window_stats` 标记 derived |
| D3 | **可冻结但需轻度降级**；把 FCF 相关移到 optional / derived |
| D4 | **需降级**；只硬冻 `pe_ttm/pb/ps_ttm` 与其 history |
| D5 | **可冻结但需注明跨接口拼装**；`leader_symbol` 属 derived |
| D6 | **可冻结但需降级一个叶子**；`market_main_net_inflow` 改 optional |
| D7 | **可冻结**；是 A 股 phase 1 强维度 |
| D8 | **需降级**；热榜可冻，情绪 score / proxy 不宜硬冻 |
| D9 sidecar | **需降级**；importance 不应强冻 |
| D10 sidecar | **需降级**；target_price 不应强冻 |
| D11 sidecar | **phase 1 不冻结** 或仅保留空壳 optional |
| D12 | **可保 block，不可把 summary 当直出字段** |
| D13 | **部分冻结**；事件数据可冻，规则字段应改表达方式 |
| D15 | **可冻 benchmark，不可硬冻 breadth/RS 为直出字段** |
| D16 | **可冻结**；条件性适用表达已足够优雅 |

---

## 7. 证据锚点（本轮实际审计到的公开接口）

### 7.1 `akshare`（A 股主骨架）

- D1：`stock_zh_a_spot_em`
- D3：`stock_profile_cninfo`、`stock_individual_info_em`、`stock_financial_abstract`、`stock_financial_analysis_indicator_em`、`stock_profit_sheet_by_report_em`、`stock_cash_flow_sheet_by_report_em`
- D4：`stock_value_em`
- D5：`stock_board_industry_name_em` / `stock_board_industry_cons_em` / `stock_board_concept_name_em` / `stock_board_concept_cons_em`
- D6：`stock_individual_fund_flow`、`stock_sector_fund_flow_rank`
- D7：`stock_lhb_detail_em`、`stock_lhb_hyyyb_em`、`stock_lhb_jgmmtj_em`、`stock_lhb_traderstatistic_em`、`stock_hsgt_hold_stock_em`、`stock_hsgt_stock_statistics_em`、`stock_margin_detail_sse`、`stock_margin_detail_szse`、`stock_ggcg_em`、`stock_hold_management_detail_em`、`stock_cg_equity_mortgage_cninfo`
- D8：`stock_hot_rank_em`、`stock_hot_up_em`、`stock_hot_keyword_em`、`stock_hot_tweet_xq`、`stock_hot_rank_detail_em`、`stock_zt_pool_em`、`stock_dt_pool_em`
- D9：`stock_notice_report`
- D10：`stock_research_report_em`、`stock_profit_forecast_em`、`stock_profit_forecast_ths`
- D13：`stock_history_dividend_detail`、`stock_repurchase_em`、`stock_restricted_release_detail_em`
- D16：`bond_zh_hs_cov_spot`、`bond_zh_cov_value_analysis`、`bond_cov_comparison`、`bond_zh_cov_info_ths`、`bond_cb_jsl`

### 7.2 `adata`（板块 / 资金 / 热度 / 北向补位）

README 可审计到的公开能力：

- 实时行情：`stock.market.list_market_current()`、`get_market_five()`、`get_market_bar()`
- 个股资金流：`stock.market.get_capital_flow_min()`、`get_capital_flow()`
- 概念资金流：`stock.market.all_capital_flow_east()`
- 北向资金：`sentiment.north.north_flow_current()`、`north_flow_min()`、`north_flow()`
- 热度：`sentiment.hot.pop_rank_100_east`、`hot_rank_100_ths()`、`hot_concept_20_ths()`
- 龙虎榜：`sentiment.hot.list_a_list_daily()`、`get_a_list_info()`
- 财务：`stock.finance.get_core_index()`（但 README 明写“三大报表详细数据暂不提供”）

### 7.3 `efinance`（fallback / 指数 / 可转债补位）

公开文档可审计到：

- `stock.get_quote_snapshot()`：有 `最新价/昨收/今开/最高/最低/涨停价/跌停价/买卖盘`
- `stock.get_realtime_quotes()`：支持 `沪深A股`、`可转债`、`行业板块`、`概念板块`、`指数`
- `stock.get_quote_history()`：支持日/周/月/分钟线
- `stock.get_base_info()`：有 `市盈率(动)/市净率/行业/总市值/ROE/净利润/毛利率`
- `stock.get_members()`：指数成分股
- `bond.get_all_base_info()`：有 `债券代码/债券名称/正股代码/正股名称/评级/规模/日期`

### 7.4 `thsdk`（D12 增强层）

公开说明可审计到：

- `intraday_data()`：日内分时
- `min_snapshot()`：历史分时
- `tick_level1()` / `tick_super_level1()`：逐笔 / 超级盘口
- `depth()`：5 档深度
- `call_auction()` / `call_auction_anomaly()`：集合竞价 / 竞价异动
- `big_order_flow()`：大单数据
- `corporate_action()`：权息资料

**关键审计结论**：它给的是原始增强数据，不是 schema 当前写的 summary strength score。

### 7.5 `mx-search` / `mx-data` / `mx-xuangu`

东方财富官方工具说明页公开可审计到：

- `mx-xuangu`：选股 / 成分股 / 条件筛选 → `/stock-screen`
- `mx-search`：新闻 / 资讯 / 消息 / 公告 / 研报 / 政策 / 解读 → `/news-search`
- `mx-data`：股价 / 市值 / PE / 财报 / 盈利 / 利润 / 收入 / 资金流向 / 基本面 → `/query`

**关键审计结论**：

- 能证明“能力方向”，不能直接证明“冻结字段级 contract”。
- 因此它们适合做 phase 1 官方增强层，但不应单独承担字段级 schema 落地证明责任。

---

## 8. 一句话收口

**A 股 phase 1 不是不能做，而是必须把“可直接抓到的字段”与“需要本地计算/归一化/规则映射的字段”分开写。**

按这个原则修一次 schema，整个 freeze 会从“有些叶子偏虚”变成“块级稳定、落地可信、后续可扩展”。
