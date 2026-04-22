# A股 phase-1 本地 artifact 字段技术栈可达性核查

> 产出日期：2026-04-22（Asia/Shanghai）

## 0. 说明

### 0.1 本次核查范围
- 仅覆盖当前已经冻结的 **A 股 phase-1 本地 artifact 字段参考**。
- 对照文件：
  1. `local-artifact-field-reference.zh-CN.md`
  2. `2026-04-18-multi-market-data-stack-prd-v2.md`
  3. `2026-04-18-multi-market-execution-artifact-contract-v2.md`
  4. `2026-04-18-d16-d17-supplement-design-v2.md`
  5. `2026-04-21-ah-v2-frozen-techstack-reference-links.md`
- **统计口径**：按 D1-D17 的业务字段（leaf field）统计；统一 artifact envelope（如 artifact_id/version/created_at 等）不纳入本次 provider 可达性计数。
- 对 D9 / D10 / D11 / D16：主 Markdown 正文是渲染产物；本审计主要核 sidecar/index JSON 字段。
- 对 D13：A 股 phase-1 已冻结为 **N/A**；本表仍保留字段行，只用于明确“当前不应进 A 股主采集链”。

### 0.2 证据来源等级
- `official`：官方文档 / 官方 API reference。
- `package_doc`：官方 package docstring、README、包源码接口说明、冻结 skill/client 文档。
- `frozen_route`：冻结 reference-links 文档或项目内冻结 route family（尤其 Jin10 / mx-family endpoint）。
- `public_example`：公开示例、真实列名抽样、README 样例返回。
- `inference`：基于公开路由能力边界做的保守推断；用于说明“不能直拿 / 证据不足 / 需要本地拼算”。

### 0.3 结果标签说明
- `yes`：provider / route / 方法可直接给出该字段语义。
- `semantic_yes`：字段名不完全一致，但 provider 有**语义等价**的直接字段或单路由命中语义。
- `no`：当前冻结主/次选不能直接给；如果要保留，需要本地计算 / 聚合 / 标签化 / 规则推断。
- `unclear`：可能存在可行路径，但冻结证据链不足，不应对 implementer 承诺。
- **汇总表里的“直接可拿字段数” = `yes + semantic_yes`。**

## 1. 总表

| 维度 | 主文件 / sidecar | 首选技术栈 | 次选技术栈 | 字段总数 | 首选直接可拿字段数 | 次选直接可拿字段数 | 高风险字段数 | 备注 |
|---|---|---|---:|---:|---:|---:|---:|---|
| D1 | D1_quote_snapshot.json | akshare | adata | 26 | 21 | 18 | 6 | 行情/盘口稳，状态块弱 |
| D2 | D2_price_window.json | akshare | adata | 20 | 16 | 16 | 0 | 最稳的一维 |
| D3 | D3_fundamentals.json | akshare | mx-data + adata | 32 | 21 | 20 | 12 | 公司画像字段缺口明显 |
| D4 | D4_valuation_ratios.json | akshare | mx-data + public-combo | 20 | 16 | 16 | 4 | 估值稳，FCF/股息率弱 |
| D5 | D5_industry_board_concept.json | adata | akshare + mx-xuangu | 24 | 10 | 12 | 11 | 分类稳，peer/context 弱 |
| D6 | D6_fund_flow.json | adata | akshare + mx-data | 20 | 13 | 14 | 5 | 净流入稳，买卖拆分弱 |
| D7 | D7_market_structure.json | akshare + adata | mx-data + thsdk | 32 | 25 | 17 | 7 | 结构主干稳，文本拆解弱 |
| D8 | D8_market_heat.json | adata | akshare + mx-data | 13 | 3 | 4 | 10 | 热度可做，宽度是本地统计 |
| D9 | D9_news_events.md + D9_news_events_index.json | mx-search | mx-data + thsdk | 16 | 6 | 6 | 8 | 索引条目可做，聚合字段非直出 |
| D10 | D10_research_digest.md + D10_research_index.json | mx-search + public-combo | mx-data | 21 | 9 | 9 | 10 | target price / rating_action 高风险 |
| D11 | D11_sentiment_digest.md + D11_sentiment_scores.json | self-built crawler aggregation | mx-search + D9 | 22 | 5 | 5 | 15 | 情绪主题全靠本地聚合 |
| D12 | D12_event_rule_metadata.json | akshare | mx-search + thsdk | 27 | 17 | 9 | 14 | 规则块不该放采集层 |
| D13 | D13_commodity_special.json | N/A (A股 phase-1 frozen as N) | N/A | 8 | 0 | 0 | 8 | A股 phase-1 frozen N |
| D14 | D14_index_benchmark.json | akshare | mx-data + efinance | 20 | 6 | 6 | 14 | spot 稳，breadth/分位弱 |
| D15 | D15_convertible_bond_linkage.json | akshare | mx-data + efinance | 25 | 16 | 8 | 8 | 映射稳，存量余额/双低/YTM 弱 |
| D16 | D16_external_macro_geopolitical_context.md + D16_external_macro_events_index.json | Jin10 public-only + multi-search | mx-search + web/media | 19 | 8 | 6 | 11 | 事件素材稳，影响渠道是本地标签 |
| D17 | D17_global_regime_factor_board.json | yfinance + FRED + akshare + Jin10 ETF | FinanceDataReader + efinance + stock-sdk | 80 | 36 | 30 | 26 | latest-value 稳，派生因子与 ETF USD flow 弱 |

## 2. 字段级详细核查

### D1

- 主文件：`D1_quote_snapshot.json`
- 首选：`akshare`
- 次选：`adata`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `quote.last_price` | 最新成交价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.prev_close` | 昨收价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.open` | 开盘价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.high` | 最高价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.low` | 最低价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.change_amount` | 涨跌额 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.change_pct` | 涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.volume_shares` | 成交量（股） | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.turnover_cny` | 成交额（人民币） | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.quote_timestamp` | 行情时间戳 | akshare | semantic_yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 的盘口快照时刻 / 取数时 observed_at` | adata | unclear | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | akshare 侧可用盘口时间或抓取时刻近似；adata 文档未明确给出更新时间字段。 |
| `quote.trade_date` | 交易日期 | akshare | semantic_yes | akshare / 东方财富 | `snapshot 交易日可由 stock_bid_ask_em 当日盘中快照语义承接` | adata | semantic_yes | adata.stock.market | `list_market_current(code_list=[...]) + 当日交易日语义` | no | inference | 是“当次快照所属交易日”语义，不是单独返回列。 |
| `quote.currency` | 报价币种 | akshare | no | akshare | `—` | adata | no | adata | `—` | yes | inference | A股人民币报价属于市场常量，应由本地常量补，不是 provider 返回列。 |
| `orderbook_lite.bids[].level` | 盘口档位 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.bids[].price` | 价格 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.bids[].volume_shares` | 成交量（股） | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.asks[].level` | 盘口档位 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.asks[].price` | 价格 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.asks[].volume_shares` | 成交量（股） | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.best_bid` | 最优买价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.best_ask` | 最优卖价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `trading_status.market_status` | 市场状态 | akshare | no | akshare / 东方财富 | `stock_bid_ask_em(symbol); stock_tfp_em(date)` | adata | no | adata.stock.market | `list_market_current(); get_market_five()` | yes | inference | 需要把交易所时段、停牌表、涨跌停规则或名单做本地判定，不是单一 provider 直出字段。 |
| `trading_status.session_phase` | 交易时段阶段 | akshare | no | akshare / 东方财富 | `stock_bid_ask_em(symbol); stock_tfp_em(date)` | adata | no | adata.stock.market | `list_market_current(); get_market_five()` | yes | inference | 需要把交易所时段、停牌表、涨跌停规则或名单做本地判定，不是单一 provider 直出字段。 |
| `trading_status.is_halted` | 是否停牌 | akshare | semantic_yes | akshare / 东方财富 | `stock_tfp_em(date) 按股票代码过滤停复牌列表` | adata | no | adata.stock.market | `—` | no | package_doc | 停牌语义可由停复牌列表承接；未停牌需要本地用“未命中列表”解释。 |
| `trading_status.halt_reason` | 停牌原因 | akshare | semantic_yes | akshare / 东方财富 | `stock_tfp_em(date) 的停牌原因字段` | adata | no | adata.stock.market | `—` | no | package_doc | 仅停牌标的可直接拿到；非停牌标的为空值需要本地处理。 |
| `trading_status.tradable` | 当前是否可交易 | akshare | no | akshare / 东方财富 | `stock_bid_ask_em(symbol); stock_tfp_em(date)` | adata | no | adata.stock.market | `list_market_current(); get_market_five()` | yes | inference | 需要把交易所时段、停牌表、涨跌停规则或名单做本地判定，不是单一 provider 直出字段。 |
| `trading_status.limit_state` | 涨跌停状态 | akshare | no | akshare / 东方财富 | `stock_bid_ask_em(symbol); stock_tfp_em(date)` | adata | no | adata.stock.market | `list_market_current(); get_market_five()` | yes | inference | 需要把交易所时段、停牌表、涨跌停规则或名单做本地判定，不是单一 provider 直出字段。 |

### 3. 维度结论
- 首选能稳覆盖 quote 与五档盘口；交易状态块明显超出公开快照能力。
- `market_status/session_phase/tradable/limit_state` 应下沉为本地规则层，不宜要求 provider 直出。

### D2

- 主文件：`D2_price_window.json`
- 首选：`akshare`
- 次选：`adata`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `recent_bars.frequency` | 窗口频率 | akshare | no | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | no | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据，不是行情 provider 直出列。 |
| `recent_bars.adjustment` | 复权方式 | akshare | no | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | no | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据，不是行情 provider 直出列。 |
| `recent_bars.bars[].date` | 日期 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].open` | 开盘价 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].high` | 最高价 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].low` | 最低价 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].close` | 收盘/最新收盘 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].volume_shares` | 成交量（股） | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].turnover_cny` | 成交额（人民币） | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].change_pct` | 涨跌幅 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `intraday_window.frequency` | 窗口频率 | akshare | no | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | no | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据，不是行情 provider 直出列。 |
| `intraday_window.session_date` | 分时会话日期 | akshare | semantic_yes | akshare | `stock_zh_a_hist_min_em() 的首/末 bar 日期` | adata | semantic_yes | adata.stock.market | `get_market_min() 的 trade_time 日期` | no | inference | 属于从同一分时窗口直接取日期，不涉及跨表计算。 |
| `intraday_window.bars[].timestamp` | 时间戳 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].open` | 开盘价 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].high` | 最高价 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].low` | 最低价 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].close` | 收盘/最新收盘 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].volume_shares` | 成交量（股） | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].turnover_cny` | 成交额（人民币） | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.coverage_note` | 覆盖说明 | akshare | no | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | no | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据，不是行情 provider 直出列。 |

### 3. 维度结论
- D2 设计整体稳，OHLCV 与分时窗口两条腿都成熟。
- `frequency/adjustment/coverage_note` 属本地窗口元数据，不应拿 provider 直出要求约束。

### D3

- 主文件：`D3_fundamentals.json`
- 首选：`akshare`
- 次选：`mx-data + adata`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `issuer_profile.company_name_cn` | 公司中文名 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query（公司简介/主营业务）` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.security_name` | 证券简称 | akshare | yes | akshare | `stock_individual_info_em(symbol) 或 stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `adata.stock.code / mx-data company profile` | no | package_doc | 证券简称可直接取。 |
| `issuer_profile.listing_date` | 上市日期 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query（公司简介/主营业务）` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.listing_board` | 上市板块 | akshare | semantic_yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol) 的 所属市场` | mx-data + adata | unclear | mx-data + adata | `—` | no | package_doc | 能拿到“所属市场”，但“板块”口径可能仍需本地映射。 |
| `issuer_profile.industry_level1` | 一级行业 | akshare | no | akshare | `stock_profile_cninfo(symbol) / stock_board_industry_cons_em()` | mx-data + adata | yes | adata.stock.info | `get_industry_sw(stock_code)` | yes | package_doc | adata 直接给申万行业层级；akshare 侧通常只能拿单层行业或需本地映射。 |
| `issuer_profile.industry_level2` | 二级行业 | akshare | no | akshare | `stock_profile_cninfo(symbol) / stock_board_industry_cons_em()` | mx-data + adata | yes | adata.stock.info | `get_industry_sw(stock_code)` | yes | package_doc | adata 直接给申万行业层级；akshare 侧通常只能拿单层行业或需本地映射。 |
| `issuer_profile.province` | 所在省份 | akshare | no | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol) 仅给注册地址/办公地址整串` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（地区字段缺少冻结样例）` | yes | inference | 当前冻结主/次选都没有稳定“省/市分拆字段”；需要本地从地址字符串拆解。 |
| `issuer_profile.city` | 所在城市 | akshare | no | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol) 仅给注册地址/办公地址整串` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（地区字段缺少冻结样例）` | yes | inference | 当前冻结主/次选都没有稳定“省/市分拆字段”；需要本地从地址字符串拆解。 |
| `issuer_profile.website` | 官网 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query（公司简介/主营业务）` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.business_scope` | 主营/经营范围 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query（公司简介/主营业务）` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.controlling_shareholder` | 控股股东 | akshare | no | akshare | `stock_profile_cninfo(symbol) 未稳定覆盖这些列` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（可能可搜到，但冻结证据不足）` | yes | inference | 当前冻结证据链不足，不能当成直接可得字段。 |
| `issuer_profile.actual_controller` | 实际控制人 | akshare | no | akshare | `stock_profile_cninfo(symbol) 未稳定覆盖这些列` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（可能可搜到，但冻结证据不足）` | yes | inference | 当前冻结证据链不足，不能当成直接可得字段。 |
| `issuer_profile.employee_count` | 员工数 | akshare | no | akshare | `stock_profile_cninfo(symbol) 未稳定覆盖这些列` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（可能可搜到，但冻结证据不足）` | yes | inference | 当前冻结证据链不足，不能当成直接可得字段。 |
| `core_financials.report_period` | 报告期 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) 的列期末` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).report_date` | no | package_doc | 报告期可直接取。 |
| `core_financials.report_type` | 报告类型 | akshare | no | akshare | `stock_financial_abstract() 需要从 period/表类型本地理解` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).report_type` | no | package_doc | 次腿 adata 直出报告类型；主腿需本地归纳。 |
| `core_financials.reporting_currency` | 披露币种 | akshare | no | akshare | `—` | mx-data + adata | no | mx-data + adata | `—` | yes | inference | A股财报币种通常默认人民币，属于本地常量/治理字段，不是冻结 provider 直出列。 |
| `core_financials.revenue_cny` | 营业收入 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.net_profit_cny` | 归母净利润 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.net_profit_ex_nonrecurring_cny` | 扣非净利润 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.operating_cashflow_cny` | 经营现金流净额 | akshare | yes | akshare / 东方财富 | `stock_cash_flow_sheet_by_report_em(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query（经营现金流）` | no | package_doc | adata core 只有 per-share / ratio；总额更适合由 mx-data 补。 |
| `core_financials.total_assets_cny` | 总资产 | akshare | yes | akshare / 东方财富 | `stock_balance_sheet_by_report_em(symbol)` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（报表总额字段未在 adata core 直出）` | no | package_doc | 主腿可直取；次腿 adata core 没有同级总额表。 |
| `core_financials.total_liabilities_cny` | 总负债 | akshare | yes | akshare / 东方财富 | `stock_balance_sheet_by_report_em(symbol)` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（报表总额字段未在 adata core 直出）` | no | package_doc | 主腿可直取；次腿 adata core 没有同级总额表。 |
| `core_financials.shareholders_equity_cny` | 股东权益 | akshare | yes | akshare / 东方财富 | `stock_balance_sheet_by_report_em(symbol)` | mx-data + adata | unclear | mx-data + adata | `mx-data /api/claw/query（报表总额字段未在 adata core 直出）` | no | package_doc | 主腿可直取；次腿 adata core 没有同级总额表。 |
| `core_financials.eps_basic` | 基本每股收益 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.bps` | 每股净资产 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.gross_margin_pct` | 毛利率 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.net_margin_pct` | 净利率 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `reporting_meta.latest_report_disclosure_date` | 最新披露日 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).notice_date` | no | package_doc | 披露日可直接取。 |
| `reporting_meta.fiscal_year` | 财年 | akshare | semantic_yes | akshare | `report_period 年份` | mx-data + adata | semantic_yes | adata.stock.finance | `report_date 年份` | no | inference | 财年是报告期的直接语义展开。 |
| `reporting_meta.audited` | 是否审计 | akshare | no | akshare | `—` | mx-data + adata | unclear | mx-data + adata | `—` | yes | inference | 当前冻结主/次选均缺少稳定直出证据。 |
| `reporting_meta.accounting_standard` | 会计准则 | akshare | no | akshare | `—` | mx-data + adata | unclear | mx-data + adata | `—` | yes | inference | 当前冻结主/次选均缺少稳定直出证据。 |
| `reporting_meta.source_statement_date` | 源报表日期 | akshare | semantic_yes | akshare | `报表/披露 notice_date` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).notice_date` | no | package_doc | 可用披露/公告日期承接。 |

### 3. 维度结论
- 财务核心数值可由 akshare/adata 覆盖，但公司画像治理字段（控股股东、实际控制人、员工数、省/市）证据薄。
- 建议把 `province/city/controlling_shareholder/actual_controller/employee_count/audited/accounting_standard` 下轮收口或移出采集层。

### D4

- 主文件：`D4_valuation_ratios.json`
- 首选：`akshare`
- 次选：`mx-data + public-combo`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `valuation.total_market_cap_cny` | 总市值 | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query 或同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.free_float_market_cap_cny` | 流通市值 | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query 或同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pe_ttm` | PE(TTM) | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query 或同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pe_lyr` | 静态PE | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query 或同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pb` | PB | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query 或同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.ps_ttm` | PS(TTM) | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query 或同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pcf_operating_ttm` | 市现率/经营现金流市值比 | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query 或同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.dividend_yield_ttm_pct` | 股息率(TTM) | akshare | no | akshare | `未见稳定 TTM 股息率直出函数` | mx-data + public-combo | unclear | mx-data + public-combo | `mx-data /api/claw/query（冻结证据不足）` | yes | inference | 更适合作为衍生/研究层字段，不宜默认承诺。 |
| `profitability.roe_ttm_pct` | ROE(TTM) | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query（东财主指标）` | no | package_doc | 可由主指标表直接取。 |
| `profitability.roa_ttm_pct` | ROA(TTM) | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query（东财主指标）` | no | package_doc | 可由主指标表直接取。 |
| `profitability.gross_margin_pct` | 毛利率 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query（东财主指标）` | no | package_doc | 可由主指标表直接取。 |
| `profitability.net_margin_pct` | 净利率 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query（东财主指标）` | no | package_doc | 可由主指标表直接取。 |
| `profitability.operating_margin_pct` | 营业利润率 | akshare | unclear | akshare | `stock_financial_analysis_indicator(symbol)` | mx-data + public-combo | unclear | mx-data + public-combo | `mx-data /api/claw/query` | no | inference | 冻结证据未明确该字段是否稳定直出。 |
| `growth.revenue_yoy_pct` | 营收同比 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query（东财主指标）` | no | package_doc | 可由主指标表直接取。 |
| `growth.net_profit_yoy_pct` | 净利同比 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query（东财主指标）` | no | package_doc | 可由主指标表直接取。 |
| `growth.eps_yoy_pct` | EPS同比 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query` | no | package_doc | EPS 同比通常在主指标表可直取。 |
| `cashflow_quality.operating_cashflow_cny` | 经营现金流净额 | akshare | yes | akshare / 东方财富 | `stock_cash_flow_sheet_by_report_em(symbol)` | mx-data + public-combo | semantic_yes | mx-data + public-combo | `mx-data /api/claw/query（经营现金流）` | no | package_doc | 总额口径主腿最稳。 |
| `cashflow_quality.free_cashflow_cny` | 自由现金流 | akshare | no | akshare / 东方财富 | `stock_cash_flow_sheet_by_report_em(symbol)` | mx-data + public-combo | no | mx-data + public-combo | `mx-data /api/claw/query` | yes | inference | 通常需要把现金流量表多个原始项目做本地拼算；当前冻结主/次选都不应宣称可直接拿。 |
| `cashflow_quality.ocf_to_revenue_pct` | 经营现金流/营收 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query（东财主指标）` | no | package_doc | 可由主指标表直接取。 |
| `cashflow_quality.capex_cny` | 资本开支 | akshare | no | akshare / 东方财富 | `stock_cash_flow_sheet_by_report_em(symbol)` | mx-data + public-combo | no | mx-data + public-combo | `mx-data /api/claw/query` | yes | inference | 通常需要把现金流量表多个原始项目做本地拼算；当前冻结主/次选都不应宣称可直接拿。 |

### 3. 维度结论
- 估值主干（市值、PE/PB/PS/市现率）稳定。
- `dividend_yield_ttm_pct/free_cashflow_cny/capex_cny/operating_margin_pct` 是当前最应收口的字段。

### D5

- 主文件：`D5_industry_board_concept.json`
- 首选：`adata`
- 次选：`akshare + mx-xuangu`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `industry.classification_system` | 分类体系 | adata | semantic_yes | adata.stock.info | `get_industry_sw(stock_code) -> 申万行业语义` | akshare + mx-xuangu | semantic_yes | akshare + mx-xuangu | `akshare 行业板块族 + 本地选择体系名` | no | package_doc | 分类体系名本质是 provider family 的治理常量。 |
| `industry.level1_name` | 一级分类名 | adata | yes | adata.stock.info | `get_industry_sw(stock_code)` | akshare + mx-xuangu | semantic_yes | akshare | `stock_board_industry_cons_em(symbol) / stock_board_industry_name_em()` | no | package_doc | adata 直出申万层级更稳。 |
| `industry.level2_name` | 二级分类名 | adata | yes | adata.stock.info | `get_industry_sw(stock_code)` | akshare + mx-xuangu | semantic_yes | akshare | `stock_board_industry_cons_em(symbol) / stock_board_industry_name_em()` | no | package_doc | adata 直出申万层级更稳。 |
| `industry.level3_name` | 三级分类名 | adata | no | adata.stock.info | `get_industry_sw(stock_code) 仅稳到一/二级` | akshare + mx-xuangu | unclear | akshare + mx-xuangu | `—` | yes | inference | 三级行业当前冻结证据不足。 |
| `industry.industry_code` | 行业代码 | adata | yes | adata.stock.info | `get_industry_sw(stock_code).sw_code` | akshare + mx-xuangu | semantic_yes | akshare | `行业板块代码 / 板块编码` | no | package_doc | 主腿可直取申万 code。 |
| `industry.as_of_date` | 截至日期/观察日期 | adata | no | adata.stock.info | `get_industry_sw(stock_code)` | akshare + mx-xuangu | no | akshare | `stock_board_industry_cons_em(symbol)` | yes | inference | 分类归属通常无单独 as_of_date 返回列，需要以抓取日治理。 |
| `boards.primary_board` | 主板块 | adata | no | adata.stock.info | `get_plate_east(stock_code)` | akshare + mx-xuangu | no | akshare + mx-xuangu | `行业/概念板块成员 + 选股结果` | yes | inference | “主板块”是本地从多个 membership 里做优先级选择，不是 provider 直出。 |
| `boards.memberships[].board_type` | 板块类型 | adata | yes | adata.stock.info | `get_plate_east(stock_code) / get_concept_ths(stock_code) / get_concept_east(stock_code)` | akshare + mx-xuangu | yes | akshare + mx-xuangu | `stock_board_industry_cons_em() / stock_board_concept_cons_em() / mx-xuangu` | no | package_doc | 板块/概念归属及原因标签可直接取。 |
| `boards.memberships[].board_name` | 板块名称 | adata | yes | adata.stock.info | `get_plate_east(stock_code) / get_concept_ths(stock_code) / get_concept_east(stock_code)` | akshare + mx-xuangu | yes | akshare + mx-xuangu | `stock_board_industry_cons_em() / stock_board_concept_cons_em() / mx-xuangu` | no | package_doc | 板块/概念归属及原因标签可直接取。 |
| `boards.memberships[].board_code` | 板块代码 | adata | yes | adata.stock.info | `get_plate_east(stock_code) / get_concept_ths(stock_code) / get_concept_east(stock_code)` | akshare + mx-xuangu | yes | akshare + mx-xuangu | `stock_board_industry_cons_em() / stock_board_concept_cons_em() / mx-xuangu` | no | package_doc | 板块/概念归属及原因标签可直接取。 |
| `boards.memberships[].board_rank_by_turnover` | 板块按成交额排名 | adata | no | adata | `get_plate_east()/get_concept_ths() 不直出这些行情排序字段` | akshare + mx-xuangu | unclear | akshare + mx-xuangu | `akshare 行情板块族 / mx-xuangu（冻结证据不足）` | yes | inference | 更像行情/热度横截面，需要额外板块行情表或跨维度拼接。 |
| `boards.memberships[].board_return_20d_pct` | 板块20日涨跌幅 | adata | no | adata | `get_plate_east()/get_concept_ths() 不直出这些行情排序字段` | akshare + mx-xuangu | unclear | akshare + mx-xuangu | `akshare 行情板块族 / mx-xuangu（冻结证据不足）` | yes | inference | 更像行情/热度横截面，需要额外板块行情表或跨维度拼接。 |
| `boards.memberships[].is_primary` | 是否主板块/主概念 | adata | no | adata | `get_plate_east(stock_code)` | akshare + mx-xuangu | no | akshare + mx-xuangu | `板块列表 + 本地规则` | yes | inference | 是否主板块是本地优先级选择结果。 |
| `concepts.memberships[].concept_name` | 概念名称 | adata | yes | adata.stock.info | `get_plate_east(stock_code) / get_concept_ths(stock_code) / get_concept_east(stock_code)` | akshare + mx-xuangu | yes | akshare + mx-xuangu | `stock_board_industry_cons_em() / stock_board_concept_cons_em() / mx-xuangu` | no | package_doc | 板块/概念归属及原因标签可直接取。 |
| `concepts.memberships[].concept_code` | 概念代码 | adata | yes | adata.stock.info | `get_plate_east(stock_code) / get_concept_ths(stock_code) / get_concept_east(stock_code)` | akshare + mx-xuangu | yes | akshare + mx-xuangu | `stock_board_industry_cons_em() / stock_board_concept_cons_em() / mx-xuangu` | no | package_doc | 板块/概念归属及原因标签可直接取。 |
| `concepts.memberships[].heat_rank` | 热度排名 | adata | no | adata | `get_plate_east()/get_concept_ths() 不直出这些行情排序字段` | akshare + mx-xuangu | unclear | akshare + mx-xuangu | `akshare 行情板块族 / mx-xuangu（冻结证据不足）` | yes | inference | 更像行情/热度横截面，需要额外板块行情表或跨维度拼接。 |
| `concepts.memberships[].reason_tag` | 入选/归属原因 | adata | yes | adata.stock.info | `get_plate_east(stock_code) / get_concept_ths(stock_code) / get_concept_east(stock_code)` | akshare + mx-xuangu | yes | akshare + mx-xuangu | `stock_board_industry_cons_em() / stock_board_concept_cons_em() / mx-xuangu` | no | package_doc | 板块/概念归属及原因标签可直接取。 |
| `peer_context.peer_universe_name` | peer 宇宙名称 | adata | no | adata | `—` | akshare + mx-xuangu | no | mx-xuangu | `stock-screen + 本地标注` | yes | inference | peer 宇宙与布尔标记属于本地 peer 选择/标注结果，不是 provider 直出。 |
| `peer_context.peer_count` | peer 数量 | adata | no | adata | `—` | akshare + mx-xuangu | no | mx-xuangu | `stock-screen + 本地标注` | yes | inference | peer 宇宙与布尔标记属于本地 peer 选择/标注结果，不是 provider 直出。 |
| `peer_context.selected_peers[].canonical_id` | 本地标准ID | adata | no | adata | `—` | akshare + mx-xuangu | no | akshare + mx-xuangu | `—` | yes | inference | canonical_id 是本地标准化主键。 |
| `peer_context.selected_peers[].symbol` | 代码/交易符号 | adata | no | adata | `—` | akshare + mx-xuangu | yes | mx-xuangu | `stock-screen /api/claw/stock-screen` | no | package_doc | peer 结果最适合由 mx-xuangu 直接给。 |
| `peer_context.selected_peers[].display_name` | 显示名称 | adata | no | adata | `—` | akshare + mx-xuangu | yes | mx-xuangu | `stock-screen /api/claw/stock-screen` | no | package_doc | peer 结果最适合由 mx-xuangu 直接给。 |
| `peer_context.selected_peers[].same_industry` | 是否同业 | adata | no | adata | `—` | akshare + mx-xuangu | no | mx-xuangu | `stock-screen + 本地标注` | yes | inference | peer 宇宙与布尔标记属于本地 peer 选择/标注结果，不是 provider 直出。 |
| `peer_context.selected_peers[].same_primary_board` | 是否同主板块 | adata | no | adata | `—` | akshare + mx-xuangu | no | mx-xuangu | `stock-screen + 本地标注` | yes | inference | peer 宇宙与布尔标记属于本地 peer 选择/标注结果，不是 provider 直出。 |

### 3. 维度结论
- 分类与概念归属主干稳定，adata 在申万层级上最有优势。
- peer_context 与 board 热度/20日回报字段更像下游分析层，当前不应在采集落盘层强承诺。

### D6

- 主文件：`D6_fund_flow.json`
- 首选：`adata`
- 次选：`akshare + mx-data`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `security_flow.as_of_date` | 截至日期/观察日期 | adata | semantic_yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code) 的最新 trade_date` | akshare + mx-data | semantic_yes | akshare | `stock_individual_fund_flow(stock, market) 的最新日期` | no | package_doc | 可由最新资金流记录日期承接。 |
| `security_flow.windows[].window` | 资金流窗口 | adata | no | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | no | akshare | `stock_individual_fund_flow(stock, market)` | yes | inference | 窗口名（1d/3d/5d/10d）是本地渲染元数据。 |
| `security_flow.windows[].net_inflow_main_cny` | 主力净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_super_large_cny` | 超大单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_large_cny` | 大单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_medium_cny` | 中单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_small_cny` | 小单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_total_cny` | 总净流入 | adata | no | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | no | akshare | `stock_individual_fund_flow(stock, market)` | yes | inference | 需要对主力/超大/大/中/小净流入做本地合并或统一口径换算。 |
| `sector_flow.sector_name` | 板块名称 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.sector_net_inflow_cny` | 板块净流入 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.sector_rank_by_inflow` | 板块净流入排名 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.related_board_flows[].board_name` | 板块名称 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.related_board_flows[].net_inflow_cny` | 净流入 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.related_board_flows[].rank_by_inflow` | 按净流入排名 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `major_order_flow.buy_large_order_cny` | 大单买入额 | adata | no | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | no | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向“净额/净占比”，没有稳定的买卖拆分直出列。 |
| `major_order_flow.sell_large_order_cny` | 大单卖出额 | adata | no | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | no | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向“净额/净占比”，没有稳定的买卖拆分直出列。 |
| `major_order_flow.net_large_order_cny` | 大单净额 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code).lg_net_inflow` | akshare + mx-data | semantic_yes | akshare | `stock_individual_fund_flow(stock, market) 的大单/主力净流入` | no | package_doc | 大单净额可直取。 |
| `major_order_flow.buy_ratio_pct` | 买入占比 | adata | no | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | no | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向“净额/净占比”，没有稳定的买卖拆分直出列。 |
| `major_order_flow.sell_ratio_pct` | 卖出占比 | adata | no | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | no | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向“净额/净占比”，没有稳定的买卖拆分直出列。 |
| `major_order_flow.net_ratio_pct` | 净占比 | adata | no | adata | `—` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market) 的净占比字段` | no | package_doc | adata 源没有直出净占比，但 akshare 可补。 |

### 3. 维度结论
- 个股/板块净流入主骨架可用。
- `net_inflow_total_cny` 与买卖拆分字段缺少直出证据，建议降级为本地衍生或删除。

### D7

- 主文件：`D7_market_structure.json`
- 首选：`akshare + adata`
- 次选：`mx-data + thsdk`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `northbound.applicable` | 是否适用 | akshare + adata | unclear | akshare | `缺稳定全量北向可投名单路由` | mx-data + thsdk | unclear | mx-data + thsdk | `—` | yes | inference | 是否“北向适用”不应由持仓榜单反推。 |
| `northbound.holding_shares` | 持股股数 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（北向持股/增减持）` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.holding_value_cny` | 持股市值 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（北向持股/增减持）` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.holding_change_shares_1d` | 1日持股变动股数 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（北向持股/增减持）` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.holding_change_value_cny_1d` | 1日持股市值变动 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（北向持股/增减持）` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.disclosure_date` | 披露日期 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（北向持股/增减持）` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `margin.financing_balance_cny` | 融资余额 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query（融资融券）` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.financing_change_1d_cny` | 融资余额1日变动 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query（融资融券）` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.securities_lending_balance_cny` | 融券余额 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query（融资融券）` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.securities_lending_change_1d_cny` | 融券余额1日变动 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query（融资融券）` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.margin_buy_amount_cny` | 融资买入额 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query（融资融券）` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.short_sell_amount_cny` | 融券卖出额 | akshare + adata | unclear | akshare / 交易所 | `detail 表更常见是融券卖出量而非金额` | mx-data + thsdk | unclear | mx-data + thsdk | `—` | yes | inference | 金额口径未见冻结直出证据。 |
| `dragon_tiger.latest_listed_date` | 最近上榜日期 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（龙虎榜）` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.listed_reason` | 上榜原因 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（龙虎榜）` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.buy_top5_total_cny` | 买入前五合计 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（龙虎榜）` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.sell_top5_total_cny` | 卖出前五合计 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（龙虎榜）` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.net_buy_cny` | 净买入额 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（龙虎榜）` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.top_seats[]` | 龙虎榜席位明细列表 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query（龙虎榜）` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `shareholder_changes.recent_changes[].date` | 日期 | akshare + adata | yes | akshare / 同花顺 | `stock_shareholder_change_ths(symbol)` | mx-data + thsdk | unclear | mx-data + thsdk | `—` | no | package_doc | 日期与股东名可直取。 |
| `shareholder_changes.recent_changes[].holder_name` | 股东名称 | akshare + adata | yes | akshare / 同花顺 | `stock_shareholder_change_ths(symbol)` | mx-data + thsdk | unclear | mx-data + thsdk | `—` | no | package_doc | 日期与股东名可直取。 |
| `shareholder_changes.recent_changes[].action_type` | 动作类型 | akshare + adata | no | akshare / 同花顺 | `stock_shareholder_change_ths(symbol) 仅给“增持38.11万”这类字符串` | mx-data + thsdk | unclear | mx-data + thsdk | `—` | yes | inference | 需要从文本中拆动作/数量，或补充别的表。 |
| `shareholder_changes.recent_changes[].shares_changed` | 变动股数 | akshare + adata | no | akshare / 同花顺 | `stock_shareholder_change_ths(symbol) 仅给“增持38.11万”这类字符串` | mx-data + thsdk | unclear | mx-data + thsdk | `—` | yes | inference | 需要从文本中拆动作/数量，或补充别的表。 |
| `shareholder_changes.recent_changes[].pct_of_total_share_cap` | 占总股本比例 | akshare + adata | no | akshare / 同花顺 | `stock_shareholder_change_ths(symbol) 仅给“增持38.11万”这类字符串` | mx-data + thsdk | unclear | mx-data + thsdk | `—` | yes | inference | 需要从文本中拆动作/数量，或补充别的表。 |
| `pledge.pledged_share_pct_of_total` | 质押占总股本比 | akshare + adata | yes | akshare / 东方财富 | `stock_gpzy_individual_pledge_ratio_detail_em(symbol) / stock_gpzy_pledge_ratio_em()` | mx-data + thsdk | unclear | mx-data | `mx-data /api/claw/query（股权质押）` | no | package_doc | 质押比率字段有公开表。 |
| `pledge.pledged_share_pct_of_holder` | 质押占持股比 | akshare + adata | yes | akshare / 东方财富 | `stock_gpzy_individual_pledge_ratio_detail_em(symbol) / stock_gpzy_pledge_ratio_em()` | mx-data + thsdk | unclear | mx-data | `mx-data /api/claw/query（股权质押）` | no | package_doc | 质押比率字段有公开表。 |
| `pledge.latest_disclosure_date` | pledge.latest_disclosure_date | akshare + adata | yes | akshare / 东方财富 | `stock_gpzy_individual_pledge_ratio_detail_em(symbol) / stock_gpzy_pledge_ratio_em()` | mx-data + thsdk | unclear | mx-data | `mx-data /api/claw/query（股权质押）` | no | package_doc | 质押比率字段有公开表。 |
| `pledge.risk_label` | 风险标签 | akshare + adata | no | akshare | `pledge ratio tables` | mx-data + thsdk | no | mx-data | `mx-data /query` | yes | inference | 风险标签是本地阈值判断，不是 provider 直出。 |
| `seat_or_structure_meta.free_float_shares` | 流通股本 | akshare + adata | yes | akshare | `stock_individual_info_em(symbol) 的流通股` | mx-data + thsdk | yes | adata.stock.info | `get_stock_shares(stock_code, is_history=False)` | no | package_doc | 流通股本可直接取。 |
| `seat_or_structure_meta.top10_shareholders[].holder_name` | 股东名称 | akshare + adata | yes | akshare / 新浪 | `stock_main_stock_holder(stock)` | mx-data + thsdk | unclear | mx-data + thsdk | `mx-data /api/claw/query（前十大股东）` | no | package_doc | 前十大股东字段可直接取。 |
| `seat_or_structure_meta.top10_shareholders[].holding_pct` | 持股比例 | akshare + adata | yes | akshare / 新浪 | `stock_main_stock_holder(stock)` | mx-data + thsdk | unclear | mx-data + thsdk | `mx-data /api/claw/query（前十大股东）` | no | package_doc | 前十大股东字段可直接取。 |
| `seat_or_structure_meta.restricted_unlock_calendar[]` | 后续解禁日历列表 | akshare + adata | yes | akshare / 东方财富 | `stock_restricted_release_queue_em(symbol) / stock_restricted_release_detail_em(start_date, end_date)` | mx-data + thsdk | unclear | mx-data + thsdk | `公告搜索/解禁查询` | no | package_doc | 解禁批次列表有直接路由。 |
| `seat_or_structure_meta.governance_flags[]` | 治理/结构风险标记列表 | akshare + adata | no | akshare + adata | `—` | mx-data + thsdk | no | mx-data + thsdk | `—` | yes | inference | 治理 flags 是本地规则引擎/风控标签，不是 provider 原始字段。 |

### 3. 维度结论
- 北向、两融、龙虎榜主字段可落。
- 股东变动动作/数量拆分、融券卖出金额、治理 flags 仍高风险；这些字段不该被描述成“公开接口现成列”。

### D8

- 主文件：`D8_market_heat.json`
- 首选：`adata`
- 次选：`akshare + mx-data`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `heat_rank.target_popularity_rank` | 目标股票人气排名 | adata | yes | adata.sentiment.hot | `hot_rank_100_ths() / pop_rank_100_east()` | akshare + mx-data | yes | akshare | `stock_hot_rank_em()` | no | package_doc | 个股热度榜字段可直接拿。 |
| `heat_rank.target_popularity_score` | 目标股票人气分值 | adata | yes | adata.sentiment.hot | `hot_rank_100_ths() / pop_rank_100_east()` | akshare + mx-data | yes | akshare | `stock_hot_rank_em()` | no | package_doc | 个股热度榜字段可直接拿。 |
| `heat_rank.board_heat_rank` | 相关板块热度排名 | adata | yes | adata.sentiment.hot | `hot_concept_20_ths(plate_type)` | akshare + mx-data | semantic_yes | mx-data / akshare | `mx-data /api/claw/query（板块热度）` | no | package_doc | 板块热度排名有直表。 |
| `heat_rank.search_heat_rank` | 搜索热度排名 | adata | no | adata.sentiment.hot | `—` | akshare + mx-data | yes | akshare | `stock_hot_search_baidu(symbol="A股", date, time)` | no | package_doc | 搜索热度更适合由百度热搜/搜索榜承接。 |
| `market_breadth.up_count` | 上涨家数 | adata | no | adata | `—` | akshare + mx-data | no | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果，不是冻结 provider 单表直出。 |
| `market_breadth.down_count` | 下跌家数 | adata | no | adata | `—` | akshare + mx-data | no | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果，不是冻结 provider 单表直出。 |
| `market_breadth.flat_count` | 平盘家数 | adata | no | adata | `—` | akshare + mx-data | no | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果，不是冻结 provider 单表直出。 |
| `market_breadth.limit_up_count` | 涨停家数 | adata | no | adata | `—` | akshare + mx-data | no | akshare | `stock_zt_pool_em(date); stock_zt_pool_dtgc_em(date)` | yes | inference | 虽然可从涨停/跌停池 row count 得到，但仍是本地计数，不属于 provider 单字段直出。 |
| `market_breadth.limit_down_count` | 跌停家数 | adata | no | adata | `—` | akshare + mx-data | no | akshare | `stock_zt_pool_em(date); stock_zt_pool_dtgc_em(date)` | yes | inference | 虽然可从涨停/跌停池 row count 得到，但仍是本地计数，不属于 provider 单字段直出。 |
| `market_breadth.advancing_ratio_pct` | 上涨占比 | adata | no | adata | `—` | akshare + mx-data | no | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果，不是冻结 provider 单表直出。 |
| `market_breadth.above_ma20_ratio_pct` | 站上MA20占比 | adata | no | adata | `—` | akshare + mx-data | no | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果，不是冻结 provider 单表直出。 |
| `market_breadth.above_ma60_ratio_pct` | 站上MA60占比 | adata | no | adata | `—` | akshare + mx-data | no | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果，不是冻结 provider 单表直出。 |
| `market_breadth.max_consecutive_limit_up` | 最大连板数 | adata | no | adata | `—` | akshare + mx-data | no | akshare | `stock_zt_pool_em(date)` | yes | inference | 需要对涨停池“连板数”字段做本地 max 聚合。 |

### 3. 维度结论
- 个股热度、板块热度、搜索热度三件套基本能拼出来。
- 市场宽度整块仍是横截面统计，不适合继续伪装成 provider 直出字段。

### D9

- 主文件：`D9_news_events.md`
- sidecar：`D9_news_events_index.json`
- 首选：`mx-search`
- 次选：`mx-data + thsdk`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | mx-search | no | mx-search | `—` | mx-data + thsdk | no | mx-data + thsdk | `—` | yes | inference | digest 渲染/索引主键，属于本地生成字段。 |
| `entries[].title` | 标题 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query; thsdk.news(text_id=0x3805/0x3814)` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].source` | 来源 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query; thsdk.news(text_id=0x3805/0x3814)` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].md_anchor` | Markdown 锚点 | mx-search | no | mx-search | `—` | mx-data + thsdk | no | mx-data + thsdk | `—` | yes | inference | digest 渲染/索引主键，属于本地生成字段。 |
| `entries[].date` | 日期 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query; thsdk.news(text_id=0x3805/0x3814)` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].event_time` | 事件时间 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query; thsdk.news(text_id=0x3805/0x3814)` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].event_type` | 事件类型 | mx-search | no | mx-search | `informationType 仅到 NEWS/ANNOUNCEMENT/REPORT 粗类` | mx-data + thsdk | no | mx-data + thsdk | `新闻/公告检索仍需本地再分类` | yes | package_doc | 当前 event_type 过于业务化，需要本地 re-tag。 |
| `entries[].summary` | 摘要 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query; thsdk.news(text_id=0x3805/0x3814)` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].evidence_refs[]` | 证据引用列表 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query; thsdk.news(text_id=0x3805/0x3814)` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `source_breakdown[].source` | 来源 | mx-search | no | mx-search | `news-search + local aggregation` | mx-data + thsdk | no | mx-data + thsdk | `query/news + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联，不是搜索 provider 直出字段。 |
| `source_breakdown[].type` | 来源类型 | mx-search | no | mx-search | `news-search + local aggregation` | mx-data + thsdk | no | mx-data + thsdk | `query/news + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联，不是搜索 provider 直出字段。 |
| `source_breakdown[].item_count` | 原始条目数 | mx-search | no | mx-search | `news-search + local aggregation` | mx-data + thsdk | no | mx-data + thsdk | `query/news + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联，不是搜索 provider 直出字段。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | mx-search | no | mx-search | `news-search + local aggregation` | mx-data + thsdk | no | mx-data + thsdk | `query/news + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联，不是搜索 provider 直出字段。 |
| `top_topics[]` | 高频主题列表 | mx-search | no | mx-search | `news-search + local aggregation` | mx-data + thsdk | no | mx-data + thsdk | `query/news + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联，不是搜索 provider 直出字段。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | mx-search | no | mx-search | `news-search + local aggregation` | mx-data + thsdk | no | mx-data + thsdk | `query/news + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联，不是搜索 provider 直出字段。 |
| `coverage_window` | 覆盖窗口 | mx-search | no | mx-search | `news-search + local aggregation` | mx-data + thsdk | no | mx-data + thsdk | `query/news + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联，不是搜索 provider 直出字段。 |

### 3. 维度结论
- 标题/来源/日期/摘要/Evidence 可直接承接；这维度本质更像“搜索结果索引”。
- `event_type` 与 breakdown/topics/coverage 都应被视为本地 digest 组装层字段。

### D10

- 主文件：`D10_research_digest.md`
- sidecar：`D10_research_index.json`
- 首选：`mx-search + public-combo`
- 次选：`mx-data`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | mx-search + public-combo | no | mx-search + public-combo | `—` | mx-data | no | mx-data | `—` | yes | inference | digest 索引字段，本地生成即可。 |
| `entries[].title` | 标题 | mx-search + public-combo | yes | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) / POST /news-search` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].source` | 来源 | mx-search + public-combo | yes | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) / POST /news-search` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].md_anchor` | Markdown 锚点 | mx-search + public-combo | no | mx-search + public-combo | `—` | mx-data | no | mx-data | `—` | yes | inference | digest 索引字段，本地生成即可。 |
| `entries[].date` | 日期 | mx-search + public-combo | yes | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) / POST /news-search` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].institution` | 机构名 | mx-search + public-combo | yes | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) / POST /news-search` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].rating` | 评级 | mx-search + public-combo | yes | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) / POST /news-search` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].rating_action` | 评级动作 | mx-search + public-combo | unclear | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) 未稳定直出评级变动` | mx-data | unclear | mx-data | `query（冻结证据不足）` | no | public_example | 当前冻结证据链不足，不能承诺可直接拿。 |
| `entries[].summary` | 摘要 | mx-search + public-combo | yes | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) / POST /news-search` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].evidence_refs[]` | 证据引用列表 | mx-search + public-combo | yes | 东财研报公开页 / mx-search | `stock_research_report_em(symbol) / POST /news-search` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].target_price_cny` | 目标价 | mx-search + public-combo | unclear | public-combo | `东财公开研报列表未稳定直出目标价` | mx-data | unclear | mx-data | `query（冻结证据不足）` | no | public_example | 目标价是当前最明显的高风险缺口之一。 |
| `entries[].eps_fy1` | FY1 EPS 预测 | mx-search + public-combo | yes | 东财研报公开页 | `stock_research_report_em(symbol) 的 年度盈利预测-收益 列` | mx-data | semantic_yes | mx-data | `query（研报盈利预测）` | no | public_example | FY1/FY2 EPS/收益预测有直列。 |
| `entries[].eps_fy2` | FY2 EPS 预测 | mx-search + public-combo | yes | 东财研报公开页 | `stock_research_report_em(symbol) 的 年度盈利预测-收益 列` | mx-data | semantic_yes | mx-data | `query（研报盈利预测）` | no | public_example | FY1/FY2 EPS/收益预测有直列。 |
| `entries[].forecast_revision_direction` | 预测修正方向 | mx-search + public-combo | no | 东财研报公开页 | `stock_research_report_em(symbol)` | mx-data | no | mx-data | `研报 query + local compare` | yes | inference | 需要比较本期 vs 上期研报预测值后才能得出“上修/下修”。 |
| `source_breakdown[].source` | 来源 | mx-search + public-combo | no | mx-search + public-combo | `report search + local aggregation` | mx-data | no | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `source_breakdown[].type` | 来源类型 | mx-search + public-combo | no | mx-search + public-combo | `report search + local aggregation` | mx-data | no | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `source_breakdown[].item_count` | 原始条目数 | mx-search + public-combo | no | mx-search + public-combo | `report search + local aggregation` | mx-data | no | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | mx-search + public-combo | no | mx-search + public-combo | `report search + local aggregation` | mx-data | no | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `top_topics[]` | 高频主题列表 | mx-search + public-combo | no | mx-search + public-combo | `report search + local aggregation` | mx-data | no | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | mx-search + public-combo | no | mx-search + public-combo | `report search + local aggregation` | mx-data | no | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `coverage_window` | 覆盖窗口 | mx-search + public-combo | no | mx-search + public-combo | `report search + local aggregation` | mx-data | no | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |

### 3. 维度结论
- 研报标题、机构、评级、日期、FY1/FY2 预测已有明确落点。
- `target_price_cny`、`rating_action`、`forecast_revision_direction` 是当前 D10 最大 blocker。

### D11

- 主文件：`D11_sentiment_digest.md`
- sidecar：`D11_sentiment_scores.json`
- 首选：`self-built crawler aggregation`
- 次选：`mx-search + D9`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | digest 渲染键，本地生成即可。 |
| `entries[].title` | 标题 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | mx-search + D9 | yes | mx-search + D9 | `news-search / D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].source` | 来源 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | mx-search + D9 | yes | mx-search + D9 | `news-search / D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].md_anchor` | Markdown 锚点 | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | digest 渲染键，本地生成即可。 |
| `entries[].date` | 日期 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | mx-search + D9 | yes | mx-search + D9 | `news-search / D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].topic` | 话题 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `entries[].topic_scope` | 话题范围 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `entries[].stance` | 情绪/立场 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `entries[].mention_count` | 提及次数 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `entries[].summary` | 摘要 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | mx-search + D9 | yes | mx-search + D9 | `news-search / D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].evidence_refs[]` | 证据引用列表 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | mx-search + D9 | yes | mx-search + D9 | `news-search / D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `source_breakdown[].source` | 来源 | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | 属于本地统计/关联字段。 |
| `source_breakdown[].type` | 来源类型 | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | 属于本地统计/关联字段。 |
| `source_breakdown[].item_count` | 原始条目数 | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | 属于本地统计/关联字段。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | 属于本地统计/关联字段。 |
| `top_topics[].topic` | 话题 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `top_topics[].topic_scope` | 话题范围 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `top_topics[].stance` | 情绪/立场 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `top_topics[].mention_count` | 提及次数 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `top_topics[].llm_digest` | 话题摘要 | self-built crawler aggregation | no | self-built crawler | `local topic clustering / sentiment tagging` | mx-search + D9 | no | mx-search + D9 | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物，不是单条 provider 直出字段。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | 属于本地统计/关联字段。 |
| `coverage_window` | 覆盖窗口 | self-built crawler aggregation | no | self-built crawler aggregation | `—` | mx-search + D9 | no | mx-search + D9 | `—` | yes | inference | 属于本地统计/关联字段。 |

### 3. 维度结论
- 原始舆情条目可抓，但主题/立场/mention 聚合全部是本地模型层。
- D11 不应继续包装成“provider 直接给情绪评分”。

### D12

- 主文件：`D12_event_rule_metadata.json`
- 首选：`akshare`
- 次选：`mx-search + thsdk`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `actions.dividends[].announcement_date` | 公告日 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].record_date` | 股权登记日 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].ex_date` | 除权除息日 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].cash_dividend_per_share_cny` | 每股现金分红 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].stock_bonus_ratio` | 送转比例 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].progress_stage` | 进度阶段 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.buybacks[]` | 回购事件列表 | akshare | yes | akshare / 东方财富 | `stock_repurchase_em()` | mx-search + thsdk | semantic_yes | mx-search | `公告/回购搜索` | no | package_doc | 回购事件有专表。 |
| `actions.share_unlocks[]` | 限售解禁事件列表 | akshare | yes | akshare / 东方财富 | `stock_restricted_release_detail_em(start_date, end_date) / stock_restricted_release_queue_em(symbol)` | mx-search + thsdk | semantic_yes | mx-search | `公告/解禁搜索` | no | package_doc | 解禁事件有专表。 |
| `actions.other_corporate_actions[]` | 其他公司行动列表 | akshare | semantic_yes | akshare / 东方财富 + 巨潮 | `stock_notice_report(); stock_individual_notice_report(); stock_tfp_em()` | mx-search + thsdk | semantic_yes | mx-search + thsdk | `公告搜索 / corporate_action` | no | package_doc | catch-all 事件列表可搜到，但需要本地再统一 schema。 |
| `earnings_calendar.scheduled_reports[].report_period` | 报告期 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | unclear | mx-search + thsdk | `公告/财报搜索` | no | package_doc | 主腿有稳定预约披露表；次腿更偏搜索补位。 |
| `earnings_calendar.scheduled_reports[].expected_disclosure_date` | 预计披露日 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | unclear | mx-search + thsdk | `公告/财报搜索` | no | package_doc | 主腿有稳定预约披露表；次腿更偏搜索补位。 |
| `earnings_calendar.scheduled_reports[].actual_disclosure_date` | 实际披露日 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | unclear | mx-search + thsdk | `公告/财报搜索` | no | package_doc | 主腿有稳定预约披露表；次腿更偏搜索补位。 |
| `earnings_calendar.scheduled_reports[].status` | 状态 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | unclear | mx-search + thsdk | `公告/财报搜索` | no | package_doc | 主腿有稳定预约披露表；次腿更偏搜索补位。 |
| `earnings_calendar.latest_report_date` | earnings_calendar.latest_report_date | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | unclear | mx-search + thsdk | `公告/财报搜索` | no | package_doc | 主腿有稳定预约披露表；次腿更偏搜索补位。 |
| `contract_specs.applicable` | 是否适用 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `contract_specs.note` | 说明 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `rolling_schedule.applicable` | 是否适用 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `rolling_schedule.note` | 说明 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `delivery_rules.applicable` | 是否适用 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `delivery_rules.note` | 说明 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `trading_rules.t_plus_rule` | T+规则 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `trading_rules.lot_size_shares` | 交易手数 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `trading_rules.price_limit_pct` | 涨跌停幅度 | akshare | no | akshare | `—` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 这是交易/合约规则元数据，应落到规则库或治理层，不应伪装成采集 provider 直出字段。 |
| `trading_rules.marginable` | 是否可融资融券 | akshare | semantic_yes | akshare / 深交所 + 平安 | `stock_margin_underlying_info_szse(date) / stock_margin_ratio_pa(symbol, date)` | mx-search + thsdk | no | mx-search + thsdk | `—` | no | package_doc | 可由融资融券标的名单语义承接，但不是统一单列。 |
| `trading_rules.short_selling_allowed` | 是否可卖空/融券 | akshare | semantic_yes | akshare / 深交所 + 平安 | `stock_margin_underlying_info_szse(date) / stock_margin_ratio_pa(symbol, date)` | mx-search + thsdk | no | mx-search + thsdk | `—` | no | package_doc | 可由融资融券标的名单语义承接，但不是统一单列。 |
| `trading_rules.northbound_eligible` | 是否北向可投 | akshare | no | akshare | `hsgt 家族缺少全量 eligible route` | mx-search + thsdk | no | mx-search + thsdk | `—` | yes | inference | 当前冻结主/次选都没有稳定“北向可投全量名单”直出到该字段。 |
| `trading_rules.risk_warning_board` | 是否风险警示板 | akshare | semantic_yes | akshare / 东方财富 | `stock_zh_a_st_em() 按股票代码命中风险警示板` | mx-search + thsdk | no | mx-search + thsdk | `—` | no | package_doc | 需要用名单命中解释，仍属语义承接。 |

### 3. 维度结论
- 公司行动与财报预约表可落。
- 交易规则块（T+、手数、涨跌停、northbound_eligible）应迁到规则库/治理层，而不是采集层。

### D13

- 主文件：`D13_commodity_special.json`
- 首选：`N/A (A股 phase-1 frozen as N)`
- 次选：`N/A`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `applicability_context.applicable` | 是否适用 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |
| `applicability_context.reason` | 原因 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |
| `applicability_context.expected_asset_types[]` | 预期适用资产类型列表 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |
| `applicability_context.current_target_asset_type` | 当前标的资产类型 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |
| `inventory` | 库存 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |
| `basis` | 基差 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |
| `warehouse_receipts` | 仓单 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |
| `delivery` | 交割规则 | N/A (A股 phase-1 frozen as N) | no | N/A | `A股 phase-1 frozen as N` | N/A | no | N/A | `—` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度；这些字段不应进入 A 股采集落盘层。 |

### 3. 维度结论
- A股 phase-1 中 D13 已冻结为不适用。
- 最正确的动作不是找 provider 补字段，而是保持整维度不进入 A 股主采集链。

### D14

- 主文件：`D14_index_benchmark.json`
- 首选：`akshare`
- 次选：`mx-data + efinance`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `primary_benchmarks.selected_indices[].canonical_id` | 本地标准ID | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 这些是 benchmark 选择/标准化治理字段，不是 provider 直出。 |
| `primary_benchmarks.selected_indices[].symbol` | 代码/交易符号 | akshare | semantic_yes | akshare / 东方财富 | `stock_zh_index_spot_em() 的 代码/名称` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes / members` | no | package_doc | 代码/名称可由指数行情表承接。 |
| `primary_benchmarks.selected_indices[].display_name` | 显示名称 | akshare | semantic_yes | akshare / 东方财富 | `stock_zh_index_spot_em() 的 代码/名称` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes / members` | no | package_doc | 代码/名称可由指数行情表承接。 |
| `primary_benchmarks.selected_indices[].relation` | 与标的关系 | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 这些是 benchmark 选择/标准化治理字段，不是 provider 直出。 |
| `primary_benchmarks.selected_indices[].latest_value` | 最新值 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | mx-data + efinance | `mx-data /api/claw/query 或 efinance.stock.get_realtime_quotes()` | no | package_doc | 指数现价与1日涨跌幅可直接取。 |
| `primary_benchmarks.selected_indices[].change_1d_pct` | 1日涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | mx-data + efinance | `mx-data /api/claw/query 或 efinance.stock.get_realtime_quotes()` | no | package_doc | 指数现价与1日涨跌幅可直接取。 |
| `primary_benchmarks.selected_indices[].change_20d_pct` | 20日涨跌幅 | akshare | no | akshare | `index_zh_a_hist(symbol)` | mx-data + efinance | no | mx-data + efinance | `get_quote_history(index_code)` | yes | inference | 需要指数历史序列本地计算20日涨跌幅。 |
| `primary_benchmarks.primary_index_symbol` | 主基准指数代码 | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 这些是 benchmark 选择/标准化治理字段，不是 provider 直出。 |
| `breadth_metrics.up_down_ratio` | 涨跌家数比 | akshare | no | akshare | `index constituent + all-stock history` | mx-data + efinance | no | mx-data + efinance | `members + history + local aggregation` | yes | inference | 都属于 benchmark 宇宙横截面统计或技术过滤结果，不是单表直出。 |
| `breadth_metrics.new_high_count_20d` | 20日新高家数 | akshare | no | akshare | `index constituent + all-stock history` | mx-data + efinance | no | mx-data + efinance | `members + history + local aggregation` | yes | inference | 都属于 benchmark 宇宙横截面统计或技术过滤结果，不是单表直出。 |
| `breadth_metrics.new_low_count_20d` | 20日新低家数 | akshare | no | akshare | `index constituent + all-stock history` | mx-data + efinance | no | mx-data + efinance | `members + history + local aggregation` | yes | inference | 都属于 benchmark 宇宙横截面统计或技术过滤结果，不是单表直出。 |
| `breadth_metrics.above_ma20_ratio_pct` | 站上MA20占比 | akshare | no | akshare | `index constituent + all-stock history` | mx-data + efinance | no | mx-data + efinance | `members + history + local aggregation` | yes | inference | 都属于 benchmark 宇宙横截面统计或技术过滤结果，不是单表直出。 |
| `breadth_metrics.above_ma60_ratio_pct` | 站上MA60占比 | akshare | no | akshare | `index constituent + all-stock history` | mx-data + efinance | no | mx-data + efinance | `members + history + local aggregation` | yes | inference | 都属于 benchmark 宇宙横截面统计或技术过滤结果，不是单表直出。 |
| `breadth_metrics.median_return_20d_pct` | 20日收益中位数 | akshare | no | akshare | `index constituent + all-stock history` | mx-data + efinance | no | mx-data + efinance | `members + history + local aggregation` | yes | inference | 都属于 benchmark 宇宙横截面统计或技术过滤结果，不是单表直出。 |
| `constituent_snapshot.target_in_benchmarks[].benchmark_symbol` | 基准代码 | akshare | yes | akshare / 中证指数 | `index_stock_cons(symbol)` | mx-data + efinance | yes | efinance | `stock.get_members(index_code)` | no | package_doc | 成分归属可直接取。 |
| `constituent_snapshot.target_in_benchmarks[].included` | 是否纳入成分 | akshare | yes | akshare / 中证指数 | `index_stock_cons(symbol)` | mx-data + efinance | yes | efinance | `stock.get_members(index_code)` | no | package_doc | 成分归属可直接取。 |
| `constituent_snapshot.target_in_benchmarks[].weight_pct` | 权重 | akshare | no | akshare | `index_stock_cons(symbol)` | mx-data + efinance | no | mx-data + efinance | `get_members(index_code) + local calc` | yes | inference | 权重/分位/比较说明当前都需要额外数据或本地计算，不应当成直出字段。 |
| `constituent_snapshot.target_in_benchmarks[].percentile_return_20d` | 20日收益分位 | akshare | no | akshare | `index_stock_cons(symbol)` | mx-data + efinance | no | mx-data + efinance | `get_members(index_code) + local calc` | yes | inference | 权重/分位/比较说明当前都需要额外数据或本地计算，不应当成直出字段。 |
| `constituent_snapshot.target_in_benchmarks[].percentile_turnover` | 换手分位 | akshare | no | akshare | `index_stock_cons(symbol)` | mx-data + efinance | no | mx-data + efinance | `get_members(index_code) + local calc` | yes | inference | 权重/分位/比较说明当前都需要额外数据或本地计算，不应当成直出字段。 |
| `constituent_snapshot.comparison_note` | 比较说明 | akshare | no | akshare | `index_stock_cons(symbol)` | mx-data + efinance | no | mx-data + efinance | `get_members(index_code) + local calc` | yes | inference | 权重/分位/比较说明当前都需要额外数据或本地计算，不应当成直出字段。 |

### 3. 维度结论
- 基准指数 spot 与成分归属稳定。
- breadth/分位/权重/20日统计都依赖本地横截面运算，应明确标成分析层而非采集直出。

### D15

- 主文件：`D15_convertible_bond_linkage.json`
- 首选：`akshare`
- 次选：`mx-data + efinance`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mapping.applicable` | 是否适用 | akshare | semantic_yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | semantic_yes | efinance + mx-data | `bond.get_base_info(code)` | no | package_doc | 是否存在转债映射可由转债主表命中语义承接。 |
| `mapping.mapping_source` | mapping.mapping_source | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.mapping_confidence` | mapping.mapping_confidence | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.stock_canonical_id` | 正股标准ID | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.stock_symbol` | 正股代码 | akshare | yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | yes | efinance | `bond.get_base_info(code)` | no | package_doc | 映射对可直接拿。 |
| `mapping.bond_canonical_id` | 转债标准ID | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.bond_symbol` | 转债代码 | akshare | yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | yes | efinance | `bond.get_base_info(code)` | no | package_doc | 映射对可直接拿。 |
| `mapping.bond_display_name` | 转债名称 | akshare | yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | yes | efinance | `bond.get_base_info(code)` | no | package_doc | 映射对可直接拿。 |
| `convertible_snapshot.last_price` | 最新成交价 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.conversion_price` | 转股价 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /api/claw/query（冻结证据不足）` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.conversion_value` | 转股价值 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /api/claw/query（冻结证据不足）` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.pure_bond_value` | 纯债价值 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /api/claw/query（冻结证据不足）` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.remaining_years` | 剩余期限 | akshare | no | akshare | `bond_zh_cov_info(symbol).EXPIRE_DATE` | mx-data + efinance | no | efinance | `bond.get_base_info(code).到期日期` | yes | inference | 需要用 maturity_date - today 做本地换算。 |
| `convertible_snapshot.maturity_date` | 到期日 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.credit_rating` | 信用评级 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.outstanding_amount_cny` | 存量余额/剩余规模 | akshare | no | akshare | `bond_zh_cov_info(symbol) 只有 ACTUAL_ISSUE_SCALE（发行规模）` | mx-data + efinance | no | efinance | `bond.get_base_info(code) 只有 发行规模(亿)` | yes | package_doc | “发行规模”不能误写成“当前存量余额”。 |
| `premium_metrics.conversion_premium_pct` | 转股溢价率 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /api/claw/query（冻结证据不足）` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `premium_metrics.pure_bond_premium_pct` | 纯债溢价率 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /api/claw/query（冻结证据不足）` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `premium_metrics.double_low_score` | 双低分 | akshare | no | akshare | `默认公开主表未稳定直出这两个字段` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /query（证据不足）` | yes | inference | 当前冻结证据不足，不应承诺。 |
| `premium_metrics.yield_to_maturity_pct` | 到期收益率 | akshare | no | akshare | `默认公开主表未稳定直出这两个字段` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /query（证据不足）` | yes | inference | 当前冻结证据不足，不应承诺。 |
| `linkage_summary.stock_change_1d_pct` | 正股1日涨跌幅 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /api/claw/query（冻结证据不足）` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `linkage_summary.bond_change_1d_pct` | 转债1日涨跌幅 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取；次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `linkage_summary.strong_redemption_flag` | 强赎标记 | akshare | yes | akshare / 东财 | `bond_zh_cov_info(symbol) 的 IS_REDEEM / IS_SELLBACK` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /query（可能可搜）` | no | public_example | 主腿可直取。 |
| `linkage_summary.resale_flag` | 回售标记 | akshare | yes | akshare / 东财 | `bond_zh_cov_info(symbol) 的 IS_REDEEM / IS_SELLBACK` | mx-data + efinance | unclear | mx-data + efinance | `mx-data /query（可能可搜）` | no | public_example | 主腿可直取。 |
| `linkage_summary.linkage_note` | 联动说明 | akshare | no | akshare | `—` | mx-data + efinance | no | mx-data + efinance | `—` | yes | inference | 联动摘要是本地解释字段。 |

### 3. 维度结论
- 转债映射、价格、转股价/转股价值/纯债价值/主要溢价率有落点。
- `outstanding_amount_cny/double_low_score/yield_to_maturity_pct` 不应继续放在“默认可采”清单里。

### D16

- 主文件：`D16_external_macro_geopolitical_context.md`
- sidecar：`D16_external_macro_events_index.json`
- 首选：`Jin10 public-only + multi-search`
- 次选：`mx-search + web/media`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | Jin10 public-only + multi-search | no | Jin10 public-only + multi-search | `—` | mx-search + web/media | no | mx-search + web/media | `—` | yes | inference | digest 渲染字段，本地生成。 |
| `entries[].title` | 标题 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | mx-search + web/media | yes | mx-search + web/media | `news-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].source` | 来源 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | mx-search + web/media | yes | mx-search + web/media | `news-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].md_anchor` | Markdown 锚点 | Jin10 public-only + multi-search | no | Jin10 public-only + multi-search | `—` | mx-search + web/media | no | mx-search + web/media | `—` | yes | inference | digest 渲染字段，本地生成。 |
| `entries[].date` | 日期 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | mx-search + web/media | yes | mx-search + web/media | `news-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].event_time` | 事件时间 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | mx-search + web/media | yes | mx-search + web/media | `news-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].region` | 区域/国家 | Jin10 public-only + multi-search | semantic_yes | Jin10 calendar/events | `/get/data?date=...&category=cj ; /get/event?date=...&category=cj` | mx-search + web/media | unclear | mx-search + web/media | `search results 仅部分会给国家/类型` | no | frozen_route | calendar/events route 自带 country/category；flash/xnews 仍可能需要本地统一。 |
| `entries[].category` | 类别 | Jin10 public-only + multi-search | semantic_yes | Jin10 calendar/events | `/get/data?date=...&category=cj ; /get/event?date=...&category=cj` | mx-search + web/media | unclear | mx-search + web/media | `search results 仅部分会给国家/类型` | no | frozen_route | calendar/events route 自带 country/category；flash/xnews 仍可能需要本地统一。 |
| `entries[].impact_channels[]` | 影响渠道列表 | Jin10 public-only + multi-search | no | Jin10 | `flash/calendar/event/xnews + local tagging` | mx-search + web/media | no | mx-search + web/media | `search result + local tagging` | yes | inference | 影响渠道/受影响市场属于本地 tagging，不是 Jin10 直出字段。 |
| `entries[].affected_markets[]` | 受影响市场列表 | Jin10 public-only + multi-search | no | Jin10 | `flash/calendar/event/xnews + local tagging` | mx-search + web/media | no | mx-search + web/media | `search result + local tagging` | yes | inference | 影响渠道/受影响市场属于本地 tagging，不是 Jin10 直出字段。 |
| `entries[].summary` | 摘要 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | mx-search + web/media | yes | mx-search + web/media | `news-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].evidence_refs[]` | 证据引用列表 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | mx-search + web/media | yes | mx-search + web/media | `news-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `source_breakdown[].source` | 来源 | Jin10 public-only + multi-search | no | Jin10 routes | `route family + local aggregation` | mx-search + web/media | no | mx-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `source_breakdown[].type` | 来源类型 | Jin10 public-only + multi-search | no | Jin10 routes | `route family + local aggregation` | mx-search + web/media | no | mx-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `source_breakdown[].item_count` | 原始条目数 | Jin10 public-only + multi-search | no | Jin10 routes | `route family + local aggregation` | mx-search + web/media | no | mx-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | Jin10 public-only + multi-search | no | Jin10 routes | `route family + local aggregation` | mx-search + web/media | no | mx-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `top_topics[]` | 高频主题列表 | Jin10 public-only + multi-search | no | Jin10 routes | `route family + local aggregation` | mx-search + web/media | no | mx-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | Jin10 public-only + multi-search | no | Jin10 routes | `route family + local aggregation` | mx-search + web/media | no | mx-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `coverage_window` | 覆盖窗口 | Jin10 public-only + multi-search | no | Jin10 routes | `route family + local aggregation` | mx-search + web/media | no | mx-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |

### 3. 维度结论
- Jin10 route family 足以承接标题/时间/国家/摘要等外部事件素材。
- `impact_channels/affected_markets` 与 digest breakdown 都是本地解释层，不应假装是 Jin10 原生字段。

### D17

- 主文件：`D17_global_regime_factor_board.json`
- 首选：`yfinance + FRED + akshare + Jin10 ETF`
- 次选：`FinanceDataReader + efinance + stock-sdk`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `equity_indices.as_of` | 统一 snapshot 日期 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 是统一 snapshot 的本地锚点日期。 |
| `equity_indices.entries[].canonical_id` | 本地标准ID | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `equity_indices.entries[].symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / akshare | `yfinance.download(tickers) / index_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `fdr.DataReader(symbol); stock-sdk.getUSQuotes()` | no | official | 交易符号可直接取。 |
| `equity_indices.entries[].display_name` | 显示名称 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `equity_indices.entries[].target_market` | 目标市场 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `equity_indices.entries[].latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / akshare | `yfinance.download(tickers) 最后收盘 / index_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `fdr.DataReader(symbol); stock-sdk.getUSQuotes()` | no | official | 最新值可直接取。 |
| `equity_indices.entries[].change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | semantic_yes | akshare | `index_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getUSQuotes()/getSimpleQuotes() changePercent` | no | package_doc | 若走 yfinance history 则会退化成本地算；冻结组合里 akshare/stock-sdk 可直接补。 |
| `equity_indices.entries[].change_5d_pct` | 5日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].change_60d_pct` | 60日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].vs_ma20_pct` | 相对MA20偏离 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].vs_ma60_pct` | 相对MA60偏离 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `index_futures.entries[].symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 期货代码可直接取。 |
| `index_futures.entries[].display_name` | 显示名称 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 属于本地命名/治理字段。 |
| `index_futures.entries[].underlying` | 对应标的 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 属于本地命名/治理字段。 |
| `index_futures.entries[].latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `index_futures.entries[].change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 1日涨跌幅可直接取。 |
| `index_futures.entries[].open_interest` | 持仓量 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 持仓量` | FinanceDataReader + efinance + stock-sdk | unclear | stock-sdk | `getGlobalFuturesSpot()（README 未明确持仓量列）` | no | package_doc | 主腿可取；次腿证据偏弱。 |
| `index_futures.entries[].provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 属于本地命名/治理字段。 |
| `volatility.vix.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance | `download(["^VIX"])` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('VIX')` | no | official | VIX 代码可直接取。 |
| `volatility.vix.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance | `download(["^VIX"]) 最后收盘` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('VIX')` | no | official | 最新值可直接取。 |
| `volatility.vix.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `download(["^VIX"]) 只能拿原始时间序列` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader | `DataReader('VIX')` | yes | official | 当前冻结文档明确 VIX backup 仍偏弱，不应把窗口涨跌幅当直出。 |
| `volatility.vix.change_5d_pct` | 5日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `download(["^VIX"]) 只能拿原始时间序列` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader | `DataReader('VIX')` | yes | official | 当前冻结文档明确 VIX backup 仍偏弱，不应把窗口涨跌幅当直出。 |
| `volatility.vix.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `fx.dxy.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `index_global_spot_em() 识别 UDI / 美元指数` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('^NYICDX') 或 FRED broad USD proxy` | no | package_doc | symbol 可直接给；backup 仍需区分 exact vs proxy。 |
| `fx.dxy.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `index_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('^NYICDX') / FRED proxy` | no | package_doc | 主腿 exact spot 更稳；backup 可能退化为 proxy。 |
| `fx.dxy.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `index_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | unclear | FinanceDataReader | `DataReader('^NYICDX') 需本地算` | no | package_doc | 主腿可直取；backup 不稳。 |
| `fx.dxy.change_5d_pct` | 5日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | akshare | `spot only; exact history unresolved` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader | `^NYICDX / DTWEXBGS proxy` | yes | inference | exact DXY history 仍是 frozen unresolved item，不能承诺直取 5d change。 |
| `fx.dxy.is_proxy` | 是否代理指标 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 这是本地治理标签，用来区分 exact DXY vs broad USD proxy。 |
| `fx.dxy.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `fx.usdcnh.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / FinanceDataReader | `currency ticker / DataReader("USD/CNH")` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('USD/CNH')` | no | package_doc | 汇率符号可直接取。 |
| `fx.usdcnh.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / FinanceDataReader | `currency series latest close` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('USD/CNH')` | no | package_doc | 最新值可直接取。 |
| `fx.usdcnh.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance | `currency history` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader | `DataReader('USD/CNH')` | yes | inference | 当前冻结证据主要是价格序列，不是直出的 1d pct 字段。 |
| `fx.usdcnh.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `rates.us2y.series` | 序列ID | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations?series_id=DGS2|DGS10` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 主腿是官方 series id；backup 只能给等价收益率代码。 |
| `rates.us2y.latest_value_pct` | 最新利率值 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations latest value` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 最新利率值可直接取。 |
| `rates.us2y.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `rates.us2y.as_of_date` | 截至日期/观察日期 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations date` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader latest index date` | no | official | 观测日期可直接取。 |
| `rates.us10y.series` | 序列ID | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations?series_id=DGS2|DGS10` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 主腿是官方 series id；backup 只能给等价收益率代码。 |
| `rates.us10y.latest_value_pct` | 最新利率值 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations latest value` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 最新利率值可直接取。 |
| `rates.us10y.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `rates.us10y.as_of_date` | 截至日期/观察日期 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations date` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader latest index date` | no | official | 观测日期可直接取。 |
| `commodities.wti.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('CL=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.wti.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('CL=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.wti.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 单位是本地常量/映射，不是 provider 字段。 |
| `commodities.wti.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.wti.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算；文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.wti.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `commodities.brent.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('BZ=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.brent.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('BZ=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.brent.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 单位是本地常量/映射，不是 provider 字段。 |
| `commodities.brent.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.brent.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算；文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.brent.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `commodities.gold.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('GC=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.gold.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('GC=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.gold.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 单位是本地常量/映射，不是 provider 字段。 |
| `commodities.gold.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.gold.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算；文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.gold.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `commodities.silver.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('SI=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.silver.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('SI=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.silver.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 单位是本地常量/映射，不是 provider 字段。 |
| `commodities.silver.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.silver.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | no | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算；文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.silver.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `etf_flows.gld.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/dates?category=etf&attr_id=1|2 + reports/list_v2` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | ETF 符号可直接取。 |
| `etf_flows.gld.flow_1d_usd` | 1日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | no | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值，不是 USD flow` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | 当前字段设计超前于冻结路由能力。 |
| `etf_flows.gld.flow_5d_usd` | 5日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | no | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值，不是 USD flow` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | 当前字段设计超前于冻结路由能力。 |
| `etf_flows.gld.holdings_tonnes` | ETF持仓吨数 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/list_v2 的 总库存` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | 持仓吨数可直接取；backup 无同类路由。 |
| `etf_flows.gld.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `etf_flows.slv.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/dates?category=etf&attr_id=1|2 + reports/list_v2` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | ETF 符号可直接取。 |
| `etf_flows.slv.flow_1d_usd` | 1日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | no | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值，不是 USD flow` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | 当前字段设计超前于冻结路由能力。 |
| `etf_flows.slv.flow_5d_usd` | 5日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | no | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值，不是 USD flow` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | 当前字段设计超前于冻结路由能力。 |
| `etf_flows.slv.holdings_tonnes` | ETF持仓吨数 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/list_v2 的 总库存` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | 持仓吨数可直接取；backup 无同类路由。 |
| `etf_flows.slv.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | no | yfinance + FRED + akshare + Jin10 ETF | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 本地 provider 标签。 |
| `relative_value_factors.gold_silver_ratio` | 金银比 | yfinance + FRED + akshare + Jin10 ETF | no | local derived layer (not enabled in current field ref) | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 当前字段参考明确写了“默认不建议本地现算；只有上游直接给时才保留”。现冻结主/次选都不是 direct field。 |
| `relative_value_factors.us10y_minus_2y_bp` | 10Y-2Y 利差(bp) | yfinance + FRED + akshare + Jin10 ETF | no | local derived layer (not enabled in current field ref) | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 当前字段参考明确写了“默认不建议本地现算；只有上游直接给时才保留”。现冻结主/次选都不是 direct field。 |
| `relative_value_factors.brent_wti_spread` | Brent-WTI 价差 | yfinance + FRED + akshare + Jin10 ETF | no | local derived layer (not enabled in current field ref) | `—` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `—` | yes | inference | 当前字段参考明确写了“默认不建议本地现算；只有上游直接给时才保留”。现冻结主/次选都不是 direct field。 |

### 3. 维度结论
- D17 的“最新值类”字段整体可拿，但大量变化率/MA/ETF flow USD/relative factor 字段并非 direct。
- 最该收口的是：exact DXY history、VIX backup depth、ETF USD flow、20d/60d/MA 派生字段。

## 4. 全局结论

- **最稳的维度**：D2（价格窗口）、D4 主干估值、D12 的公司行动日历、D15 的转债映射/溢价主干。
- **明显超前于当前技术栈能力的字段**：D3 公司画像治理字段、D6 买卖大单拆分、D8 市场宽度、D10 target price / rating_action、D12 交易规则块、D14 breadth/分位、D17 多窗口变化率/MA/ETF USD flow/relative factors。
- **最该在主参考文档下一轮收口的字段族**：
  - D3：`province/city/controlling_shareholder/actual_controller/employee_count/audited/accounting_standard`
  - D4：`dividend_yield_ttm_pct/free_cashflow_cny/capex_cny/operating_margin_pct`
  - D6：`net_inflow_total_cny` 与 `buy/sell_large_order_*`
  - D10：`target_price_cny/rating_action/forecast_revision_direction`
  - D12：`contract_specs/*`、`rolling_schedule/*`、`delivery_rules/*`、`trading_rules.*` 大部分字段
  - D14：`breadth_metrics.*`、`weight_pct`、`percentile_*`
  - D15：`outstanding_amount_cny/double_low_score/yield_to_maturity_pct`
  - D17：`change_5d/20d/60d`、`vs_ma20/vs_ma60`、`flow_1d_usd/flow_5d_usd`、`relative_value_factors.*`
- **不该继续伪装成“采集层直出”的字段类型**：
  - digest 聚合统计（`source_breakdown.*` / `top_topics*` / `coverage_window`)
  - 本地主键/锚点/标准化 ID（`entry_id` / `md_anchor` / `canonical_id`）
  - 规则判断 / 风险标签 / relation / note 类字段
  - 所有需要窗口计算或横截面聚合的 percentile / MA / ratio / spread / breadth 字段
- **D17 仍需显式保留 unresolved discipline**：exact DXY history、VIX backup depth、ETF USD flow 不要被写成“已完全闭环”。
- **D13 对 A 股 phase-1 的正确处理** 不是继续补 provider，而是继续保持 `N/A`。
