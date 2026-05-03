# A股 phase-1 本地 artifact 字段技术栈可达性核查

> 产出日期:2026-04-22(Asia/Shanghai)

## 0. 说明

### 0.1 本次核查范围
- 仅覆盖当前已经冻结的 **A 股 phase-1 本地 artifact 字段参考**。
- 对照文件:
  1. `local-artifact-field-reference.zh-CN.md`
  2. `2026-04-18-multi-market-data-stack-prd-v2.md`
  3. `2026-04-18-multi-market-execution-artifact-contract-v2.md`
  4. `2026-04-18-d16-d17-supplement-design-v2.md`
  5. `2026-04-21-ah-v2-frozen-techstack-reference-links.md`
- **统计口径**:按 D1-D17 的业务字段(leaf field)统计;统一 artifact envelope(如 artifact_id/version/created_at 等)不纳入本次 provider 可达性计数。
- 对 D9 / D10 / D11 / D16:主 Markdown 正文是渲染产物;本审计主要核 sidecar/index JSON 字段。
- 对 D13:A 股 phase-1 已冻结为 **N/A**;本表仍保留字段行,只用于明确"当前不应进 A 股主采集链"。

### 0.1A 第二轮复核说明
- 本段为**第二轮字段可达性复核**,仅回头复核上一轮被判为 `no` / `unclear` 或已被点名为高风险的字段。
- 本轮口径:补做广泛联网取证;有明确 route / method / 真实返回列名才翻案;翻不了案则强化"为什么拿不到"的证据链。

### 0.2 证据来源等级
- `official`:官方文档 / 官方 API reference。
- `package_doc`:官方 package docstring、README、包源码接口说明、冻结 skill/client 文档。
- `frozen_route`:冻结 reference-links 文档或项目内冻结 route family(尤其 Jin10 / mx-family endpoint)。
- `public_example`:公开示例、真实列名抽样、README 样例返回。
- `inference`:基于公开路由能力边界做的保守推断;用于说明"不能直拿 / 证据不足 / 需要本地拼算"。

### 0.3 结果标签说明
- `yes`:provider / route / 方法可直接给出该字段语义。
- `semantic_yes`:字段名不完全一致,但 provider 有**语义等价**的直接字段或单路由命中语义。
- `no`:当前冻结主/次选不能直接给;如果要保留,需要本地计算 / 聚合 / 标签化 / 规则推断。
- `local_compute`:存在相关接口或近邻字段,但需要本地拆分 / 单位归一 / 名单命中 / 映射 / 轻量计算后才能落到冻结字段;不属于 provider 直出。
- `unclear`:可能存在可行路径,但冻结证据链不足,不应对 implementer 承诺。
- `no`:语义上不存在稳定承接路径,或即使做本地计算也不应承诺该字段。
- **汇总表里的"直接可拿字段数" = `yes + semantic_yes`。`local_compute` 不计入直接可拿。**

## 1. 总表

| 维度 | 主文件 / sidecar | 最终冻结技术栈 | 能力审计次选/补源 | 字段总数 | 首选直接可拿字段数 | 次选直接可拿字段数 | 高风险字段数 | 备注 |
|---|---|---|---|---:|---:|---:|---:|---|
| D1 | D1_quote_snapshot.json | akshare | adata | 24 | 21 | 18 | 4 | 行情/盘口稳,`tradable` 走交易日历 + akshare |
| D2 | D2_price_window.json | akshare | adata | 20 | 16 | 16 | 0 | 最稳的一维 |
| D3 | D3_fundamentals.json | akshare | mx-data + adata | 31 | 23 | 20 | 9 | 基本面主干统一走 akshare |
| D4 | D4_valuation_ratios.json | akshare | mx-data + public-combo | 20 | 17 | 16 | 3 | `dividend_yield_ttm_pct` 冻结走 `mx-data /api/claw/query` |
| D5 | D5_industry_board_concept.json | akshare（industry.level3_name 例外走 mx-xuangu） | adata + mx-xuangu | 20 | 11 | 12 | 6 | 行业/板块/概念归属主干保留；peer_context 整块移除，补行业内位置字段 |
| D6 | D6_fund_flow.json | akshare | adata + mx-data | 20 | 13 | 14 | 5 | 资金流冻结主腿统一为 akshare |
| D7 | D7_market_structure.json | akshare | mx-data + thsdk | 30 | 25 | 17 | 5 | 结构主干统一走 akshare |
| D8 | D8_market_heat.json | Eastmoney direct route + akshare zt/dt pools + akshare THS tech ranking | adata + mx-data | 13 | 5 | 4 | 8 | 热度字段走 akshare；基础宽度走东财直连；涨跌停/连板与1个月新高新低走 akshare 轻聚合 |
| D9 | D9_news_events.md + D9_news_events_index.json | mx-search + web/media | akshare + thsdk | 16 | 6 | 6 | 8 | 索引条目可做,聚合字段非直出 |
| D10 | D10_research_digest.md + D10_research_index.json | mx-search + public-combo | mx-data | 20 | 11 | 9 | 7 | 维度内技术栈已统一,`forecast_revision_direction` 已移出 phase-1 冻结 |
| D11 | D11_sentiment_digest.md + D11_sentiment_scores.json | mx-search + web/media | D9 sidecar reuse | 22 | 5 | 5 | 15 | 现冻结口径按搜索聚合 + 本地归并理解 |
| D12 | D12_event_rule_metadata.json | akshare | mx-search + thsdk | 23 | 17 | 9 | 10 | 事件主干保留,规则类字段已删除 4 项 |
| D13 | D13_commodity_special.json | N/A（A股 phase-1 frozen as N） | N/A | 8 | 0 | 0 | 8 | A股 phase-1 frozen N |
| D14 | D14_index_benchmark.json | akshare | mx-data + efinance | 40 | 36 | 28 | 4 | 新版 D14：5宽基 + 4风格 + 4内部观察；风格代理已冻结，observation 为本地派生 |
| D15 | D15_convertible_bond_linkage.json | akshare | mx-data + efinance | 25 | 20 | 8 | 4 | 次腿仍弱,主腿先统一 akshare |
| D16 | D16_external_macro_geopolitical_context.md + D16_external_macro_events_index.json | Jin10 public-only + multi-search | multi-search + web/media | 19 | 8 | 6 | 11 | 事件素材稳,影响渠道是本地标签 |
| D17 | D17_global_regime_factor_board.json | yfinance + FRED + akshare + Jin10 ETF | FinanceDataReader + efinance + stock-sdk | 80 | 36 | 30 | 26 | latest-value 稳,派生因子与 ETF USD flow 弱 |

## 2. 字段级详细核查

> 说明：字段级表中的“首选技术栈 / 次选技术栈”保留的是**能力审计口径**（即当时用于核查可达性的主/次来源）；
> 本轮新增并收口的“最终冻结技术栈”以**本节顶部汇总表 + 飞书多维表格**为准。两者不一致时，以最终冻结口径为准。

### D1

- 主文件:`D1_quote_snapshot.json`
- 最终冻结技术栈:`akshare`（`trading_status.tradable` 例外走 `交易日历 + akshare`）
- 能力审计次选/补源:`adata`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `quote.last_price` | 最新成交价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.prev_close` | 昨收价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.open` | 开盘价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.high` | 最高价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.low` | 最低价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.change_amount` | 涨跌额 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.change_pct` | 涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.volume_shares` | 成交量(股) | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.turnover_amount` | 成交额 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 或 stock_zh_a_spot_em()` | adata | yes | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | 单值行情字段可直接取。 |
| `quote.quote_timestamp` | 行情时间戳 | akshare | semantic_yes | akshare / 东方财富 | `stock_bid_ask_em(symbol) 的盘口快照时刻 / 取数时 observed_at` | adata | no | adata.stock.market | `list_market_current(code_list=[...])` | no | package_doc | `list_market_current()` 现有证据只支持行情值,不见明确更新时间列;若用 observed_at,那是本地治理,不算 provider 直出。 |
| `quote.trade_date` | 交易日期 | akshare | semantic_yes | akshare / 东方财富 | `snapshot 交易日可由 stock_bid_ask_em 当日盘中快照语义承接` | adata | semantic_yes | adata.stock.market | `list_market_current(code_list=[...]) + 当日交易日语义` | no | inference | 是"当次快照所属交易日"语义,不是单独返回列。 |
| `quote.currency` | 报价币种 | akshare + xq | yes | 雪球实时 quote | `stock_individual_spot_xq(symbol)` 返回字段 `货币` | adata | local_compute | adata | `-` | no | local_smoke | 当前冻结口径直接走雪球 quote 的 `货币` 字段；A股= CNY，港股双柜台可按实际 tradable symbol 区分 CNY/HKD。 |
| `orderbook_lite.bids[].level` | 盘口档位 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.bids[].price` | 价格 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.bids[].volume_shares` | 成交量(股) | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.asks[].level` | 盘口档位 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.asks[].price` | 价格 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.asks[].volume_shares` | 成交量(股) | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.best_bid` | 最优买价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `orderbook_lite.best_ask` | 最优卖价 | akshare | yes | akshare / 东方财富 | `stock_bid_ask_em(symbol)` | adata | yes | adata.stock.market | `get_market_five(stock_code)` | no | package_doc | 五档盘口可直接取。 |
| `trading_status.is_halted` | 是否停牌 | akshare | semantic_yes | akshare / 东方财富 | `stock_tfp_em(date) 按股票代码过滤停复牌列表` | adata | no | adata.stock.market | `-` | no | package_doc | 停牌语义可由停复牌列表承接;未停牌需要本地用"未命中列表"解释。 |
| `trading_status.halt_reason` | 停牌原因 | akshare | semantic_yes | akshare / 东方财富 | `stock_tfp_em(date) 的停牌原因字段` | adata | no | adata.stock.market | `-` | no | package_doc | 仅停牌标的可直接拿到;非停牌标的为空值需要本地处理。 |
| `trading_status.tradable` | 当前是否可交易 | akshare | local_compute | akshare / 东方财富 | `stock_bid_ask_em(symbol); stock_tfp_em(date)` | adata | local_compute | adata.stock.market | `list_market_current(); get_market_five()` | yes | inference | 需要把交易所时段、停牌表、涨跌停规则或名单做本地判定,不是单一 provider 直出字段。 |
| `trading_status.limit_state` | 涨跌停状态 | akshare | local_compute | akshare / 东方财富 | `stock_bid_ask_em(symbol); stock_tfp_em(date)` | adata | local_compute | adata.stock.market | `list_market_current(); get_market_five()` | yes | inference | 需要把交易所时段、停牌表、涨跌停规则或名单做本地判定,不是单一 provider 直出字段。 |

### 3. 维度结论
- 首选能稳覆盖 quote 与五档盘口;交易状态块明显超出公开快照能力。
- `tradable/limit_state` 应下沉为本地规则层,不宜要求 provider 直出。

### D2

- 主文件:`D2_price_window.json`
- 最终冻结技术栈:`akshare`
- 能力审计次选/补源:`adata`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `recent_bars.frequency` | 窗口频率 | akshare | local_compute | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | local_compute | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据,不是行情 provider 直出列。 |
| `recent_bars.adjustment` | 复权方式 | akshare | local_compute | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | local_compute | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据,不是行情 provider 直出列。 |
| `recent_bars.bars[].date` | 日期 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].open` | 开盘价 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].high` | 最高价 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].low` | 最低价 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].close` | 收盘/最新收盘 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].volume_shares` | 成交量(股) | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].turnover_amount` | 成交额 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `recent_bars.bars[].change_pct` | 涨跌幅 | akshare | yes | akshare | `stock_zh_a_hist(symbol, period="daily")` | adata | yes | adata.stock.market | `get_market(stock_code, k_type=1)` | no | package_doc | 日线字段可直接取。 |
| `intraday_window.frequency` | 窗口频率 | akshare | local_compute | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | local_compute | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据,不是行情 provider 直出列。 |
| `intraday_window.session_date` | 分时会话日期 | akshare | semantic_yes | akshare | `stock_zh_a_hist_min_em() 的首/末 bar 日期` | adata | semantic_yes | adata.stock.market | `get_market_min() 的 trade_time 日期` | no | inference | 属于从同一分时窗口直接取日期,不涉及跨表计算。 |
| `intraday_window.bars[].timestamp` | 时间戳 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].open` | 开盘价 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].high` | 最高价 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].low` | 最低价 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].close` | 收盘/最新收盘 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].volume_shares` | 成交量(股) | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.bars[].turnover_amount` | 成交额 | akshare | yes | akshare | `stock_zh_a_hist_min_em(symbol, period="1")` | adata | yes | adata.stock.market | `get_market_min(stock_code)` | no | package_doc | 分时窗口字段可直接取。 |
| `intraday_window.coverage_note` | 覆盖说明 | akshare | local_compute | akshare | `stock_zh_a_hist(); stock_zh_a_hist_min_em()` | adata | local_compute | adata.stock.market | `get_market(); get_market_min()` | yes | inference | 这是窗口/渲染元数据,不是行情 provider 直出列。 |

### 3. 维度结论
- D2 设计整体稳,OHLCV 与分时窗口两条腿都成熟。
- `frequency/adjustment/coverage_note` 属本地窗口元数据,不应拿 provider 直出要求约束。

### D3

- 主文件:`D3_fundamentals.json`
- 最终冻结技术栈:`akshare`
- 能力审计次选/补源:`mx-data + adata`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `issuer_profile.company_name_cn` | 公司中文名 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query(公司简介/主营业务)` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.security_name` | 证券简称 | akshare | yes | akshare | `stock_individual_info_em(symbol) 或 stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | adata.stock.code | `adata.stock.code` | no | package_doc | 证券简称可直接取。 |
| `issuer_profile.listing_date` | 上市日期 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query(公司简介/主营业务)` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.listing_board` | 上市板块 | akshare | semantic_yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol) 的 所属市场` | mx-data + adata | unclear | mx-data + adata | `-` | no | local_smoke | 直接询问"上市板块"仍未打出冻结列;可能存在近义入口,但现证据仍不足以升级。 |
| `issuer_profile.province` | 所在省份 | akshare | local_compute | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol) 仅给注册地址/办公地址整串` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 省份)` | yes | local_smoke | 第三轮轻量复核已直接命中 `省份=贵州`。 |
| `issuer_profile.city` | 所在城市 | akshare | local_compute | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol) 仅给注册地址/办公地址整串` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S2 命中 城市)` | yes | local_smoke | 第三轮轻量复核已直接命中 `城市=遵义市`。 |
| `issuer_profile.website` | 官网 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query(公司简介/主营业务)` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.business_scope` | 主营/经营范围 | akshare | yes | akshare / 巨潮资讯 | `stock_profile_cninfo(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query(公司简介/主营业务)` | no | package_doc | 公司画像字段可由公司资料页直接取。 |
| `issuer_profile.controlling_shareholder` | 控股股东 | akshare | semantic_yes | akshare / 巨潮资讯专题统计 | `stock_hold_control_cninfo(symbol="全部") 按证券代码过滤并取最新变动日期;字段=直接控制人名称` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 控股股东名称)` | no | local_smoke | 第三轮轻量复核已直接命中 `控股股东名称`。 |
| `issuer_profile.actual_controller` | 实际控制人 | akshare | yes | akshare / 巨潮资讯专题统计 | `stock_hold_control_cninfo(symbol="全部") 按证券代码过滤并取最新变动日期;字段=实际控制人名称` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 实际控制人)` | no | local_smoke | 第三轮轻量复核已直接命中 `实际控制人`。 |
| `issuer_profile.employee_count` | 员工数 | akshare | local_compute | akshare | `stock_profile_cninfo(symbol) 未稳定覆盖这些列` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 员工总数)` | yes | local_smoke | 第三轮轻量复核已直接命中 `员工总数`。 |
| `core_financials.report_period` | 报告期 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) 的列期末` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).report_date` | no | package_doc | 报告期可直接取。 |
| `core_financials.report_type` | 报告类型 | akshare | no | akshare | `stock_financial_abstract() 需要从 period/表类型本地理解` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).report_type` | no | package_doc | 次腿 adata 直出报告类型;主腿需本地归纳。 |
| `core_financials.reporting_currency` | 披露币种 | cn_a equity freeze rule | local_compute | A股 phase-1 冻结规则 | `if target_context.market == "cn_a" and asset_type == "equity": "CNY"` | mx-data + adata | local_compute | mx-data + adata | `-` | yes | inference | 当前 A股 phase-1 冻结口径直接固定为 `CNY`；这是范围内规则，不伪装成 provider 直出列。 |
| `core_financials.revenue` | 营业收入 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.net_profit` | 归母净利润 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.net_profit_ex_nonrecurring` | 扣非净利润 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.operating_cashflow` | 经营现金流净额 | akshare | yes | akshare / 东方财富 | `stock_cash_flow_sheet_by_report_em(symbol)` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query(经营现金流)` | no | package_doc | adata core 只有 per-share / ratio;总额更适合由 mx-data 补。 |
| `core_financials.total_assets` | 总资产 | akshare | yes | akshare / 东方财富 | `stock_balance_sheet_by_report_em(symbol)` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 资产总计)` | no | local_smoke | 第三轮轻量复核已直接命中 `资产总计`。 |
| `core_financials.total_liabilities` | 总负债 | akshare | yes | akshare / 东方财富 | `stock_balance_sheet_by_report_em(symbol)` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 负债合计)` | no | local_smoke | 第三轮轻量复核已直接命中 `负债合计`。 |
| `core_financials.shareholders_equity` | 股东权益 | akshare | yes | akshare / 东方财富 | `stock_balance_sheet_by_report_em(symbol)` | mx-data + adata | yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 股东权益合计)` | no | local_smoke | 第三轮轻量复核已直接命中 `股东权益合计`。 |
| `core_financials.eps_basic` | 基本每股收益 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `core_financials.bps` | 每股净资产 | akshare | yes | akshare / 东方财富 | `stock_financial_abstract(symbol) / stock_financial_analysis_indicator(symbol)` | mx-data + adata | yes | adata.stock.finance + mx-data | `get_core_index(stock_code)` | no | package_doc | 核心指标字段可直接取。 |
| `reporting_meta.latest_report_disclosure_date` | 最新披露日 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).notice_date` | no | package_doc | 披露日可直接取。 |
| `reporting_meta.fiscal_year` | 财年 | akshare | semantic_yes | akshare | `report_period 年份` | mx-data + adata | semantic_yes | adata.stock.finance | `report_date 年份` | no | inference | 财年是报告期的直接语义展开。 |
| `reporting_meta.audited` | 是否审计 | akshare | local_compute | akshare | `-` | mx-data + adata | semantic_yes | mx-data + adata | `mx-data /api/claw/query(S1 命中 审计意见类别)` | yes | local_smoke | 已命中 `审计意见类别`,可稳定映射为 audited 语义。 |
| `reporting_meta.source_statement_date` | 源报表日期 | akshare | semantic_yes | akshare | `报表/披露 notice_date` | mx-data + adata | yes | adata.stock.finance | `get_core_index(stock_code).notice_date` | no | package_doc | 可用披露/公告日期承接。 |

### 3. 维度结论
- 财务核心数值可由 akshare/adata 覆盖;第二轮复核后,`actual_controller` 与 `controlling_shareholder` 已能由巨潮专题统计表承接。
- 仍建议把 `province/city/employee_count/audited` 下轮收口或移出采集层;这些字段在当前冻结主/次选里依旧偏弱。

### D4

- 主文件:`D4_valuation_ratios.json`
- 最终冻结技术栈:`akshare`（`valuation.dividend_yield_ttm_pct` 例外走 `mx-data /api/claw/query`）
- 能力审计次选/补源:`mx-data + public-combo`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `valuation.total_market_cap` | 总市值 | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | public-combo | `同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.free_float_market_cap` | 流通市值 | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | public-combo | `同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pe_ttm` | PE(TTM) | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | public-combo | `同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pe_lyr` | 静态PE | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | public-combo | `同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pb` | PB | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | public-combo | `同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.ps_ttm` | PS(TTM) | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | public-combo | `同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.pcf_operating_ttm` | 市现率/经营现金流市值比 | akshare | yes | akshare / 东方财富 | `stock_value_em(symbol)` | mx-data + public-combo | yes | public-combo | `同源东财估值页` | no | package_doc | 估值主字段可直接取。 |
| `valuation.dividend_yield_ttm_pct` | 股息率(TTM) | akshare | local_compute | akshare | `未见稳定 TTM 股息率直出函数` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(S1 命中 股息率(TTM))` | yes | local_smoke | 第三轮轻量复核已直接命中 `股息率(TTM)`。 |
| `profitability.roe_ttm_pct` | ROE(TTM) | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(东财主指标)` | no | package_doc | 可由主指标表直接取。 |
| `profitability.roa_ttm_pct` | ROA(TTM) | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(东财主指标)` | no | package_doc | 可由主指标表直接取。 |
| `profitability.gross_margin_pct` | 毛利率 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(东财主指标)` | no | package_doc | 可由主指标表直接取。 |
| `profitability.net_margin_pct` | 净利率 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(东财主指标)` | no | package_doc | 可由主指标表直接取。 |
| `profitability.operating_margin_pct` | 营业利润率 | akshare | yes | akshare / 新浪财经财务分析 | `stock_financial_analysis_indicator(symbol)` 返回列 `营业利润率(%)` | mx-data + public-combo | semantic_yes | mx-data + public-combo | `mx-data /api/claw/query(S1 命中 营业利润/营业总收入)` | no | local_smoke | 已命中 `营业利润/营业总收入`,与 operating margin 语义等价。 |
| `growth.revenue_yoy_pct` | 营收同比 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(东财主指标)` | no | package_doc | 可由主指标表直接取。 |
| `growth.net_profit_yoy_pct` | 净利同比 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(东财主指标)` | no | package_doc | 可由主指标表直接取。 |
| `growth.eps_yoy_pct` | EPS同比 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query` | no | package_doc | EPS 同比通常在主指标表可直取。 |
| `cashflow_quality.free_cashflow` | 自由现金流 | akshare | local_compute | akshare / 东方财富 | `stock_cash_flow_sheet_by_report_em(symbol)` | mx-data + public-combo | local_compute | mx-data + public-combo | `mx-data /api/claw/query` | yes | inference | 通常需要把现金流量表多个原始项目做本地拼算;当前冻结主/次选都不应宣称可直接拿。 |
| `cashflow_quality.ocf_to_revenue_pct` | 经营现金流/营收 | akshare | yes | akshare / 东方财富 | `stock_financial_analysis_indicator(symbol) / stock_financial_abstract(symbol)` | mx-data + public-combo | yes | mx-data + public-combo | `mx-data /api/claw/query(东财主指标)` | no | package_doc | 可由主指标表直接取。 |
| `cashflow_quality.capex` | 资本开支 | akshare | local_compute | akshare / 东方财富 | `stock_cash_flow_sheet_by_report_em(symbol)` | mx-data + public-combo | local_compute | mx-data + public-combo | `mx-data /api/claw/query` | yes | inference | 通常需要把现金流量表多个原始项目做本地拼算;当前冻结主/次选都不应宣称可直接拿。 |

### 3. 维度结论
- 估值主干(市值、PE/PB/PS/市现率)稳定;第二轮复核后 `operating_margin_pct` 已有明确主腿落点。
- `dividend_yield_ttm_pct/free_cashflow/capex` 仍是当前最应收口的字段。

### D5

- 主文件:`D5_industry_board_concept.json`
- 最终冻结技术栈:`akshare（industry.level3_name 例外走 mx-xuangu）`
- 能力审计次选/补源:`adata + mx-xuangu`
- 口径更新：本轮已移除 `peer_context.*` 与 `boards.memberships[].is_primary`；D5 最终只承载行业 / 板块 / 概念归属，以及目标股在所属行业中的位置字段。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `industry.classification_system` | 分类体系 | akshare | semantic_yes | akshare / 东方财富行业板块族 | `stock_individual_info_em(symbol) + stock_board_industry_name_em()` | adata | semantic_yes | adata.stock.info | `get_industry_sw(stock_code)` | no | package_doc | 分类体系名按冻结主腿统一收口到 akshare；本质仍是治理常量。 |
| `industry.level1_name` | 一级分类名 | akshare | semantic_yes | akshare / 东方财富行业板块族 | `stock_individual_info_em(symbol) + stock_board_industry_name_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_industry_sw(stock_code)` | no | package_doc | 冻结主腿统一收口到 akshare；若后续要申万严口径，可再单独讨论。 |
| `industry.level2_name` | 二级分类名 | akshare | semantic_yes | akshare / 东方财富行业板块族 | `stock_individual_info_em(symbol) + stock_board_industry_name_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_industry_sw(stock_code)` | no | package_doc | 冻结主腿统一收口到 akshare。 |
| `industry.level3_name` | 三级分类名 | mx-xuangu | yes | mx-xuangu | `mx-xuangu /api/claw/stock-screen(S9 命中 东财行业分类三级)` | akshare | no | akshare | `-` | no | local_smoke | 当前以 mx-xuangu 命中东财行业分类三级更硬；akshare 不作为冻结主腿。 |
| `industry.industry_code` | 行业代码 | akshare | semantic_yes | akshare / 东方财富行业板块族 | `行业板块代码 / 板块编码` | adata + mx-xuangu | yes | adata.stock.info | `get_industry_sw(stock_code).sw_code` | no | package_doc | 主腿统一收口到 akshare。 |
| `industry.as_of_date` | 截至日期/观察日期 | local_compute | local_compute | runtime governance | `observed_at / 抓取时间` | akshare | local_compute | akshare | `stock_board_industry_cons_em(symbol)` | yes | inference | 不视为 provider 直出字段，按本次抓取/观察时间治理。 |
| `industry.rank_by_market_cap` | 行业内按总市值排名 | akshare | local_compute | akshare / 东方财富行业板块成份 + A股实时行情 | `stock_board_industry_cons_em(symbol) + stock_zh_a_spot_em()` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local ranking` | yes | local_smoke | 目标股在所属行业样本内按总市值排序后的位置。 |
| `industry.rank_by_turnover` | 行业内按成交额排名 | akshare | local_compute | akshare / 东方财富行业板块成份 + A股实时行情 | `stock_board_industry_cons_em(symbol) + stock_zh_a_spot_em()` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local ranking` | yes | local_smoke | 目标股在所属行业样本内按成交额排序后的位置。 |
| `industry.rank_by_change_pct` | 行业内按当日涨跌幅排名 | akshare | local_compute | akshare / 东方财富行业板块成份 + A股实时行情 | `stock_board_industry_cons_em(symbol) + stock_zh_a_spot_em()` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local ranking` | yes | local_smoke | 目标股在所属行业样本内按当日涨跌幅排序后的位置。 |
| `industry.peer_count` | 行业样本数 | akshare | local_compute | akshare / 东方财富行业板块成份 | `stock_board_industry_cons_em(symbol) + count(*)` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local count` | yes | local_smoke | 所属行业可比样本数量，用于解释行业内排名口径。 |
| `boards.primary_board` | 主板块 | akshare + local_compute | local_compute | akshare / 行业与概念 memberships | `行业/概念板块成员 + 本地优先级规则` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local selection` | yes | inference | 从板块 memberships 按本地优先级规则选择主板块，不是 provider 直出。 |
| `boards.memberships[].board_type` | 板块类型 | akshare | yes | akshare / 东方财富板块族 | `stock_board_industry_cons_em() / stock_board_concept_cons_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_plate_east/get_concept_*` | no | package_doc | 板块/概念归属主干字段保留。 |
| `boards.memberships[].board_name` | 板块名称 | akshare | yes | akshare / 东方财富板块族 | `stock_board_industry_cons_em() / stock_board_concept_cons_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_plate_east/get_concept_*` | no | package_doc | 板块/概念归属主干字段保留。 |
| `boards.memberships[].board_code` | 板块代码 | akshare | yes | akshare / 东方财富板块族 | `stock_board_industry_cons_em() / stock_board_concept_cons_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_plate_east/get_concept_*` | no | package_doc | 板块/概念归属主干字段保留。 |
| `boards.memberships[].board_rank_by_turnover` | 目标股在该板块内按成交额排名 | akshare | local_compute | akshare / 东方财富板块成份 + 个股实时行情 | `stock_board_industry_cons_em(symbol) / stock_board_concept_cons_em(symbol) + stock_zh_a_spot_em()` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local ranking` | yes | local_smoke | 定义已收紧为目标股在板块成份股内的成交额排名，不再解释为板块榜单自身排名。 |
| `boards.memberships[].board_return_20d_pct` | 板块20日涨跌幅 | akshare | local_compute | akshare / 东方财富板块历史行情 | `stock_board_industry_hist_em(symbol, start_date, end_date) / stock_board_concept_hist_em(symbol, start_date, end_date)` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local 20d return` | yes | package_doc | 定义为所属板块 20 个交易日区间涨跌幅；主腿走 akshare 板块历史行情后本地计算。 |
| `concepts.memberships[].concept_name` | 概念名称 | akshare | yes | akshare / 东方财富概念板块族 | `stock_board_concept_cons_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_concept_ths/get_concept_east` | no | package_doc | 概念归属主干字段保留。 |
| `concepts.memberships[].concept_code` | 概念代码 | akshare | yes | akshare / 东方财富概念板块族 | `stock_board_concept_cons_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_concept_ths/get_concept_east` | no | package_doc | 概念归属主干字段保留。 |
| `concepts.memberships[].heat_rank` | 概念榜单当前排名 | akshare | local_compute | akshare / 东方财富概念板块榜 | `stock_board_concept_name_em() + local rank mapping` | mx-xuangu | local_compute | mx-xuangu | `stock-screen + local mapping` | yes | local_smoke | 冻结为概念榜单当前排名口径，不再解释为股票人气榜或抽象热度分。 |
| `concepts.memberships[].reason_tag` | 入选/归属原因 | akshare | yes | akshare / 东方财富概念板块族 | `stock_board_concept_cons_em()` | adata + mx-xuangu | yes | adata.stock.info | `get_concept_ths/get_concept_east` | no | package_doc | 概念归属原因字段保留。 |

### 3. 维度结论
- D5 最终只保留行业 / 板块 / 概念归属，以及目标股在所属行业中的位置字段。
- `peer_context.*` 与 `boards.memberships[].is_primary` 已从最终版移除，避免中间态结构与重复表达污染采集落盘层。
- 冻结主腿整体收口到 `akshare`；仅 `industry.level3_name` 例外走 `mx-xuangu`。

### D6

- 主文件:`D6_fund_flow.json`
- 最终冻结技术栈:`akshare`
- 能力审计次选/补源:`adata + mx-data`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `security_flow.as_of_date` | 截至日期/观察日期 | adata | semantic_yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code) 的最新 trade_date` | akshare + mx-data | semantic_yes | akshare | `stock_individual_fund_flow(stock, market) 的最新日期` | no | package_doc | 可由最新资金流记录日期承接。 |
| `security_flow.windows[].window` | 资金流窗口 | adata | local_compute | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | local_compute | akshare | `stock_individual_fund_flow(stock, market)` | yes | inference | 窗口名(1d/3d/5d/10d)是本地渲染元数据。 |
| `security_flow.windows[].net_inflow_main` | 主力净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_super_large` | 超大单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_large` | 大单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_medium` | 中单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_small` | 小单净流入 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market)` | no | package_doc | 净流入分层字段可直接取。 |
| `security_flow.windows[].net_inflow_total` | 总净流入 | adata | local_compute | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | local_compute | akshare | `stock_individual_fund_flow(stock, market)` | yes | inference | 需要对主力/超大/大/中/小净流入做本地合并或统一口径换算。 |
| `sector_flow.sector_name` | 板块名称 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.sector_net_inflow` | 板块净流入 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.sector_rank_by_inflow` | 板块净流入排名 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.related_board_flows[].board_name` | 板块名称 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.related_board_flows[].net_inflow` | 净流入 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `sector_flow.related_board_flows[].rank_by_inflow` | 按净流入排名 | adata | yes | adata.stock.market.concept_capital_flow | `all_capital_flow_east(days_type)` | akshare + mx-data | yes | akshare / mx-data | `stock_sector_fund_flow_rank(indicator, sector_type)` | no | package_doc | 板块资金流可直接取。 |
| `major_order_flow.buy_large_order` | 大单买入额 | adata | local_compute | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | local_compute | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向"净额/净占比",没有稳定的买卖拆分直出列。 |
| `major_order_flow.sell_large_order` | 大单卖出额 | adata | local_compute | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | local_compute | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向"净额/净占比",没有稳定的买卖拆分直出列。 |
| `major_order_flow.net_large_order` | 大单净额 | adata | yes | adata.stock.market.capital_flow | `get_capital_flow(stock_code).lg_net_inflow` | akshare + mx-data | semantic_yes | akshare | `stock_individual_fund_flow(stock, market) 的大单/主力净流入` | no | package_doc | 大单净额可直取。 |
| `major_order_flow.buy_ratio_pct` | 买入占比 | adata | local_compute | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | local_compute | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向"净额/净占比",没有稳定的买卖拆分直出列。 |
| `major_order_flow.sell_ratio_pct` | 卖出占比 | adata | local_compute | adata.stock.market.capital_flow | `get_capital_flow(stock_code)` | akshare + mx-data | local_compute | akshare + mx-data | `stock_individual_fund_flow(stock, market); mx-data /query` | yes | inference | 当前冻结主/次选都偏向"净额/净占比",没有稳定的买卖拆分直出列。 |
| `major_order_flow.net_ratio_pct` | 净占比 | adata | no | adata | `-` | akshare + mx-data | yes | akshare | `stock_individual_fund_flow(stock, market) 的净占比字段` | no | package_doc | adata 源没有直出净占比,但 akshare 可补。 |

### 3. 维度结论
- 个股/板块净流入主骨架可用。
- `net_inflow_total` 与买卖拆分字段缺少直出证据,建议降级为本地衍生或删除。

### D7

- 主文件：`D7_market_structure.json`
- 最终冻结技术栈：`akshare`
- 能力审计次选/补源：`mx-data + thsdk`
- 口径更新：D7 现按**当前 runtime 的 6 个主块平铺结构**理解与审计，重点是 northbound / margin / dragon_tiger / shareholder_changes / pledge / seat_or_structure_meta；不再把它审成第二套更细的新 schema。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `northbound.applicable` | 是否适用 | akshare + adata | local_compute | akshare + adata | `hsgt/持股榜/行业资料均缺稳定全量 eligible 名单路由` | mx-data + thsdk | local_compute | mx-data + thsdk | `-` | yes | inference | 第二轮复核确认:当前冻结主/次选都不能靠"持仓榜单"反推可投资格;HKEX 官方虽有 eligible securities xls/csv,但不在本维冻结技术栈内。 |
| `northbound.holding_shares` | 持股股数 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(北向持股/增减持)` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.holding_value` | 持股市值 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(北向持股/增减持)` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.holding_change_shares_1d` | 1日持股变动股数 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(北向持股/增减持)` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.holding_change_value_1d` | 1日持股市值变动 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(北向持股/增减持)` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `northbound.disclosure_date` | 披露日期 | akshare + adata | yes | akshare / 东方财富 | `stock_hsgt_individual_em(symbol) / stock_hsgt_individual_detail_em(symbol, start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(北向持股/增减持)` | no | package_doc | 北向持股与变动字段有公开数据表承接。 |
| `margin.financing_balance` | 融资余额 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(融资融券)` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.financing_change_1d` | 融资余额1日变动 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(融资融券)` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.securities_lending_balance` | 融券余额 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(融资融券)` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.securities_lending_change_1d` | 融券余额1日变动 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(融资融券)` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.margin_buy_amount` | 融资买入额 | akshare + adata | yes | akshare / 交易所 | `stock_margin_detail_sse(date) / stock_margin_detail_szse(date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(融资融券)` | no | package_doc | 融资融券核心余额/变动字段可直接拿。 |
| `margin.short_sell_amount` | 融券卖出额 | akshare + adata | local_compute | akshare / 交易所 | `detail 表更常见是融券卖出量而非金额` | mx-data + thsdk | local_compute | mx-data + thsdk | `-` | yes | package_doc | akshare 个股明细常见 `融券卖出量` 而非金额;backup 侧也未见冻结直出证据。 |
| `dragon_tiger.latest_listed_date` | 最近上榜日期 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(龙虎榜)` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.listed_reason` | 上榜原因 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(龙虎榜)` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.buy_top5_total` | 买入前五合计 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(龙虎榜)` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.sell_top5_total` | 卖出前五合计 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(龙虎榜)` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.net_buy` | 净买入额 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(龙虎榜)` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `dragon_tiger.top_seats[]` | 龙虎榜席位明细列表 | akshare + adata | yes | akshare / 东方财富 | `stock_lhb_detail_em(start_date, end_date); stock_lhb_stock_detail_em(symbol, date, flag)` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(龙虎榜)` | no | package_doc | 龙虎榜主字段和席位列表可直接取。 |
| `shareholder_changes.recent_changes[].date` | 日期 | akshare + adata | yes | akshare / 同花顺 | `stock_shareholder_change_ths(symbol)` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query(S3 命中 date)` | no | local_smoke | 第三轮轻量复核已直接命中 `date`。 |
| `shareholder_changes.recent_changes[].holder_name` | 股东名称 | akshare + adata | yes | akshare / 同花顺 | `stock_shareholder_change_ths(symbol)` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query(S3 命中 股东名称)` | no | local_smoke | 第三轮轻量复核已直接命中 `股东名称`。 |
| `shareholder_changes.recent_changes[].action_type` | 动作类型 | akshare + adata | local_compute | akshare / 同花顺 | `stock_shareholder_change_ths(symbol)` 当前列为 `变动股东/变动数量/交易均价/剩余股份总数/变动期间/变动途径` | mx-data + thsdk | yes | mx-data + thsdk | `mx-data /api/claw/query(S3 命中 变动方向)` | yes | local_smoke | 第三轮轻量复核已直接命中 `变动方向=增持/减持`。 |
| `shareholder_changes.recent_changes[].shares_changed` | 变动股数 | akshare + adata | local_compute | akshare / 同花顺 | `stock_shareholder_change_ths(symbol)` 当前列为 `变动股东/变动数量/交易均价/剩余股份总数/变动期间/变动途径` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(S3 命中 变动数量(万股))` | yes | local_smoke | 已命中 `变动数量(万股)`;若要标准 numeric 仍需做单位归一。 |
| `pledge.pledged_share_pct_of_total` | 质押占总股本比 | akshare + adata | yes | akshare / 东方财富 | `stock_gpzy_individual_pledge_ratio_detail_em(symbol) / stock_gpzy_pledge_ratio_em()` | mx-data + thsdk | yes | mx-data | `mx-data /api/claw/query(S4 命中 质押比例)` | no | local_smoke | 第三轮轻量复核已命中 `质押比例`。 |
| `pledge.pledged_share_pct_of_holder` | 质押占持股比 | akshare + adata | yes | akshare / 东方财富 | `stock_gpzy_individual_pledge_ratio_detail_em(symbol) / stock_gpzy_pledge_ratio_em()` | mx-data + thsdk | no | mx-data | `mx-data /api/claw/query(S4 未命中 质押占持股比)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `质押占持股比`。 |
| `pledge.latest_disclosure_date` | pledge.latest_disclosure_date | akshare + adata | yes | akshare / 东方财富 | `stock_gpzy_individual_pledge_ratio_detail_em(symbol) / stock_gpzy_pledge_ratio_em()` | mx-data + thsdk | semantic_yes | mx-data | `mx-data /api/claw/query(S4 命中 公告日期)` | no | local_smoke | 第三轮轻量复核已命中日期列,可承接 latest disclosure date 语义。 |
| `pledge.risk_label` | 风险标签 | akshare + adata | local_compute | akshare | `pledge ratio tables` | mx-data + thsdk | local_compute | mx-data | `mx-data /query` | yes | inference | 风险标签是本地阈值判断,不是 provider 直出。 |
| `seat_or_structure_meta.free_float_shares` | 流通股本 | akshare + adata | yes | akshare | `stock_individual_info_em(symbol) 的流通股` | mx-data + thsdk | yes | adata.stock.info | `get_stock_shares(stock_code, is_history=False)` | no | package_doc | 流通股本可直接取。 |
| `seat_or_structure_meta.top10_shareholders[].holder_name` | 股东名称 | akshare + adata | yes | akshare / 新浪 | `stock_main_stock_holder(stock)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(S4 命中 前十大股东名称)` | no | local_smoke | 第三轮轻量复核已命中前十大股东名称,但当前是拼串结果,需拆成数组。 |
| `seat_or_structure_meta.top10_shareholders[].holding_pct` | 持股比例 | akshare + adata | yes | akshare / 新浪 | `stock_main_stock_holder(stock)` | mx-data + thsdk | no | mx-data + thsdk | `mx-data /api/claw/query(S4 未命中 持股比例)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `持股比例`。 |
| `seat_or_structure_meta.restricted_unlock_calendar[]` | 后续解禁日历列表 | akshare + adata | yes | akshare / 东方财富 | `stock_restricted_release_queue_em(symbol) / stock_restricted_release_detail_em(start_date, end_date)` | mx-data + thsdk | semantic_yes | mx-data + thsdk | `mx-data /api/claw/query(S4 命中 限售解禁日期)` | no | local_smoke | 第三轮轻量复核已命中 `限售解禁日期`,做数组化/事件化即可。 |

### 3. 维度结论
- 北向持股、两融、龙虎榜、股东变动、质押、结构元数据这 6 个主块可以继续保留；本维度不应再被重构成新的治理中心 schema。
- `northbound.applicable` 仍不能由当前冻结栈直出；`融券卖出金额`、部分股东变动细分字段仍属于高风险或本地解释层。
- 对 D7 来说，更重要的是**保主块、少重排**，而不是继续扩写块内抽象字段。

### D8

- 主文件:`D8_market_heat.json`
- 最终冻结技术栈:`Eastmoney direct route + akshare zt/dt pools + akshare THS tech ranking`
- 能力审计次选/补源:`adata + mx-data`
- 口径更新：`market_breadth.up_count/down_count/flat_count` 冻结走东财直连；`limit_up_count/limit_down_count/max_consecutive_limit_up` 冻结走 akshare 涨跌停池轻聚合；`advancing_ratio_pct` 冻结为本地透明计算 `up/(up+down+flat)`；新增 `new_high_count_1m/new_low_count_1m` 走 akshare 同花顺技术选股榜单轻聚合，不拉全市场历史K线。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `heat_rank.target_popularity_rank` | 目标股票人气排名 | adata | yes | adata.sentiment.hot | `hot_rank_100_ths() / pop_rank_100_east()` | akshare + mx-data | yes | akshare | `stock_hot_rank_em()` | no | package_doc | 个股热度榜字段可直接拿。 |
| `heat_rank.target_popularity_score` | 目标股票人气分值 | adata | yes | adata.sentiment.hot | `hot_rank_100_ths() / pop_rank_100_east()` | akshare + mx-data | yes | akshare | `stock_hot_rank_em()` | no | package_doc | 个股热度榜字段可直接拿。 |
| `heat_rank.board_heat_rank` | 相关板块热度排名 | adata | yes | adata.sentiment.hot | `hot_concept_20_ths(plate_type)` | akshare + mx-data | semantic_yes | mx-data / akshare | `mx-data /api/claw/query(板块热度)` | no | package_doc | 板块热度排名有直表。 |
| `heat_rank.search_heat_rank` | 搜索热度排名 | adata | no | adata.sentiment.hot | `-` | akshare + mx-data | yes | akshare | `stock_hot_search_baidu(symbol="A股", date, time)` | no | package_doc | 搜索热度更适合由百度热搜/搜索榜承接。 |
| `market_breadth.up_count` | 上涨家数 | adata | local_compute | adata | `-` | akshare + mx-data | local_compute | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果,不是冻结 provider 单表直出。 |
| `market_breadth.down_count` | 下跌家数 | adata | local_compute | adata | `-` | akshare + mx-data | local_compute | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果,不是冻结 provider 单表直出。 |
| `market_breadth.flat_count` | 平盘家数 | adata | local_compute | adata | `-` | akshare + mx-data | local_compute | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果,不是冻结 provider 单表直出。 |
| `market_breadth.limit_up_count` | 涨停家数 | adata | local_compute | adata | `-` | akshare + mx-data | local_compute | akshare | `stock_zt_pool_em(date); stock_zt_pool_dtgc_em(date)` | yes | inference | 虽然可从涨停/跌停池 row count 得到,但仍是本地计数,不属于 provider 单字段直出。 |
| `market_breadth.limit_down_count` | 跌停家数 | adata | local_compute | adata | `-` | akshare + mx-data | local_compute | akshare | `stock_zt_pool_em(date); stock_zt_pool_dtgc_em(date)` | yes | inference | 虽然可从涨停/跌停池 row count 得到,但仍是本地计数,不属于 provider 单字段直出。 |
| `market_breadth.advancing_ratio_pct` | 上涨占比 | adata | local_compute | adata | `-` | akshare + mx-data | local_compute | akshare + mx-data | `all-market snapshot + local filters` | yes | inference | 都属于全市场横截面统计/技术过滤结果,不是冻结 provider 单表直出。 |
| `market_breadth.new_high_count_1m` | 1个月新高家数 | akshare | local_compute | akshare / 同花顺技术选股-创新高 | `stock_rank_cxg_ths(symbol="创月新高") + count(*)` | adata + mx-data | unclear | - | - | yes | package_doc | 直接取现成创新高榜单并计数,不拉全市场历史K线。 |
| `market_breadth.new_low_count_1m` | 1个月新低家数 | akshare | local_compute | akshare / 同花顺技术选股-创新低 | `stock_rank_cxd_ths(symbol="创月新低") + count(*)` | adata + mx-data | unclear | - | - | yes | package_doc | 直接取现成创新低榜单并计数,不拉全市场历史K线。 |
| `market_breadth.max_consecutive_limit_up` | 最大连板数 | adata | local_compute | adata | `-` | akshare + mx-data | local_compute | akshare | `stock_zt_pool_em(date)` | yes | inference | 需要对涨停池"连板数"字段做本地 max 聚合。 |

### 3. 维度结论
- 个股热度、板块热度、搜索热度三件套基本能拼出来。
- 市场宽度整块仍是横截面统计,不适合继续伪装成 provider 直出字段。
- phase-1 额外补入 `1个月新高/新低家数`,但限定为现成榜单轻聚合；`above_ma20_ratio_pct` / `above_ma60_ratio_pct` / `median_return_20d_pct` 暂不进入冻结版。

### D9

- 主文件:`D9_news_events.md`
- sidecar:`D9_news_events_index.json`
- 最终冻结技术栈:`mx-search + web/media`
- 能力审计次选/补源:`akshare + thsdk`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | mx-search | local_compute | mx-search | `-` | akshare + thsdk | local_compute | akshare + thsdk | `-` | yes | inference | digest 渲染/索引主键,属于本地生成字段。 |
| `entries[].title` | 标题 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | akshare + thsdk | yes | akshare.notice + thsdk.news | `thsdk.news(text_id=0x3805/0x3814); akshare.stock_notice_report()/stock_individual_notice_report()` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].source` | 来源 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | akshare + thsdk | yes | akshare.notice + thsdk.news | `thsdk.news(text_id=0x3805/0x3814); akshare.stock_notice_report()/stock_individual_notice_report()` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].md_anchor` | Markdown 锚点 | mx-search | local_compute | mx-search | `-` | akshare + thsdk | local_compute | akshare + thsdk | `-` | yes | inference | digest 渲染/索引主键,属于本地生成字段。 |
| `entries[].date` | 日期 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | akshare + thsdk | yes | akshare.notice + thsdk.news | `thsdk.news(text_id=0x3805/0x3814); akshare.stock_notice_report()/stock_individual_notice_report()` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].event_time` | 事件时间 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | akshare + thsdk | yes | thsdk.news + akshare.notice | `thsdk.news(text_id=0x3805/0x3814); akshare.stock_notice_report()/stock_individual_notice_report()` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].event_type` | 事件类型 | mx-search | local_compute | mx-search | `informationType 仅到 NEWS/ANNOUNCEMENT/REPORT 粗类` | akshare + thsdk | local_compute | akshare + thsdk | `公告/资讯检索仍需本地再分类` | yes | package_doc | 当前 event_type 过于业务化,需要本地 re-tag。 |
| `entries[].summary` | 摘要 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | akshare + thsdk | yes | akshare.notice + thsdk.news | `thsdk.news(text_id=0x3805/0x3814); akshare.stock_notice_report()/stock_individual_notice_report()` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `entries[].evidence_refs[]` | 证据引用列表 | mx-search | yes | mx-search | `POST /finskillshub/api/claw/news-search` | akshare + thsdk | yes | akshare.notice + thsdk.news | `thsdk.news(text_id=0x3805/0x3814); akshare.stock_notice_report()/stock_individual_notice_report()` | no | package_doc | 检索结果主字段可直接承接 digest entry。 |
| `source_breakdown[].source` | 来源 | mx-search | local_compute | mx-search | `news-search + local aggregation` | akshare + thsdk | local_compute | akshare + thsdk | `thsdk.news + notice search + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联,不是搜索 provider 直出字段。 |
| `source_breakdown[].type` | 来源类型 | mx-search | local_compute | mx-search | `news-search + local aggregation` | akshare + thsdk | local_compute | akshare + thsdk | `thsdk.news + notice search + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联,不是搜索 provider 直出字段。 |
| `source_breakdown[].item_count` | 原始条目数 | mx-search | local_compute | mx-search | `news-search + local aggregation` | akshare + thsdk | local_compute | akshare + thsdk | `thsdk.news + notice search + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联,不是搜索 provider 直出字段。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | mx-search | local_compute | mx-search | `news-search + local aggregation` | akshare + thsdk | local_compute | akshare + thsdk | `thsdk.news + notice search + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联,不是搜索 provider 直出字段。 |
| `top_topics[]` | 高频主题列表 | mx-search | local_compute | mx-search | `news-search + local aggregation` | akshare + thsdk | local_compute | akshare + thsdk | `thsdk.news + notice search + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联,不是搜索 provider 直出字段。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | mx-search | local_compute | mx-search | `news-search + local aggregation` | akshare + thsdk | local_compute | akshare + thsdk | `thsdk.news + notice search + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联,不是搜索 provider 直出字段。 |
| `coverage_window` | 覆盖窗口 | mx-search | local_compute | mx-search | `news-search + local aggregation` | akshare + thsdk | local_compute | akshare + thsdk | `thsdk.news + notice search + local aggregation` | yes | inference | 属于 digest 聚合统计或跨条目关联,不是搜索 provider 直出字段。 |

### 3. 维度结论
- 标题/来源/日期/摘要/Evidence 可直接承接;这维度本质更像"搜索结果索引"。
- `event_type` 与 breakdown/topics/coverage 都应被视为本地 digest 组装层字段。

### D10

- 主文件：`D10_research_digest.md`
- sidecar：`D10_research_index.json`
- 最终冻结技术栈：`mx-search + public-combo`
- 能力审计次选/补源：`mx-data`
- 口径更新：D10 已基本按当前仓库现状定型，当前审计以 `entries[] + source_breakdown + coverage_window` 为主；`target_price / eps` 仅作为可选增强字段审看，`forecast_revision_direction` 已移出 phase-1 冻结，不再推第二套 sidecar 结构。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | akshare + public-combo | local_compute | akshare + public-combo | `-` | mx-data | local_compute | mx-data | `-` | yes | inference | digest 索引字段,本地生成即可。 |
| `entries[].title` | 标题 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol)` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].source` | 来源 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol)` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].md_anchor` | Markdown 锚点 | akshare + public-combo | local_compute | akshare + public-combo | `-` | mx-data | local_compute | mx-data | `-` | yes | inference | digest 索引字段,本地生成即可。 |
| `entries[].date` | 日期 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol)` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].institution` | 机构名 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol)` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].rating` | 评级 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol)` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].rating_action` | 评级动作 | akshare + public-combo | yes | 东方财富研报 reportapi + stock.jshtml | `https://reportapi.eastmoney.com/report/list` 原始 JSON 字段 `ratingChange`;`stock.jshtml` 页面过滤项映射 0=调高,1=调低,2=首次,3=维持,4=无 | mx-data | no | mx-data | `query(S5/S6 未命中 离散 rating_action)` | no | local_smoke | 第三轮轻量复核只能拿到一致评级/前值比较,未见稳定离散 `rating_action` 列。 |
| `entries[].summary` | 摘要 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol)` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].evidence_refs[]` | 证据引用列表 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol)` | mx-data | yes | mx-data | `POST /finskillshub/api/claw/query` | no | package_doc | 研报标题/机构/评级/日期类字段可直接拿。 |
| `entries[].target_price` | 目标价 | akshare + public-combo | semantic_yes | 东方财富研报 reportapi | `https://reportapi.eastmoney.com/report/list` 原始 JSON 字段 `indvAimPriceL` / `indvAimPriceT` | mx-data | semantic_yes | mx-data | `query(S5 命中 headName 目标价)` | no | local_smoke | 第三轮轻量复核已命中目标价,但落在 `headName`,需要轻量字段治理。 |
| `entries[].eps_fy1` | FY1 EPS 预测 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol) 的 年度盈利预测-收益 列` | mx-data | semantic_yes | mx-data | `query(研报盈利预测)` | no | public_example | FY1/FY2 EPS/收益预测有直列。 |
| `entries[].eps_fy2` | FY2 EPS 预测 | akshare + public-combo | yes | 东财研报公开页 / akshare | `stock_research_report_em(symbol) 的 年度盈利预测-收益 列` | mx-data | semantic_yes | mx-data | `query(研报盈利预测)` | no | public_example | FY1/FY2 EPS/收益预测有直列。 |
| `source_breakdown[].source` | 来源 | akshare + public-combo | local_compute | akshare + public-combo | `stock_research_report_em + local aggregation` | mx-data | local_compute | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `source_breakdown[].type` | 来源类型 | akshare + public-combo | local_compute | akshare + public-combo | `stock_research_report_em + local aggregation` | mx-data | local_compute | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `source_breakdown[].item_count` | 原始条目数 | akshare + public-combo | local_compute | akshare + public-combo | `stock_research_report_em + local aggregation` | mx-data | local_compute | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | akshare + public-combo | local_compute | akshare + public-combo | `stock_research_report_em + local aggregation` | mx-data | local_compute | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `top_topics[]` | 高频主题列表 | akshare + public-combo | local_compute | akshare + public-combo | `stock_research_report_em + local aggregation` | mx-data | local_compute | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | akshare + public-combo | local_compute | akshare + public-combo | `stock_research_report_em + local aggregation` | mx-data | local_compute | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |
| `coverage_window` | 覆盖窗口 | akshare + public-combo | local_compute | akshare + public-combo | `stock_research_report_em + local aggregation` | mx-data | local_compute | mx-data | `query + local aggregation` | yes | inference | 属于 digest 统计或跨维度关联。 |

### 3. 维度结论
- 研报标题、机构、评级、日期、FY1/FY2 预测已有明确落点；`rating_action` 与 `target_price` 也已有可承接证据。
- `forecast_revision_direction` 因需跨期比较历史研报预测值，已移出 phase-1 冻结范围，不再视为当前维度 blocker。
- 因此本维度应维持“现状主结构 + 少量增强字段”的收口方式，不需要再做一次 schema 级重排。

### D11

- 主文件:`D11_sentiment_digest.md`
- sidecar:`D11_sentiment_scores.json`
- 最终冻结技术栈:`mx-search + web/media`
- 能力审计次选/补源:`D9 sidecar reuse`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | digest 渲染键,本地生成即可。 |
| `entries[].title` | 标题 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | D9 sidecar reuse | yes | D9 sidecar reuse | `D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].source` | 来源 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | D9 sidecar reuse | yes | D9 sidecar reuse | `D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].md_anchor` | Markdown 锚点 | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | digest 渲染键,本地生成即可。 |
| `entries[].date` | 日期 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | D9 sidecar reuse | yes | D9 sidecar reuse | `D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].topic` | 话题 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `entries[].topic_scope` | 话题范围 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `entries[].stance` | 情绪/立场 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `entries[].mention_count` | 提及次数 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `entries[].summary` | 摘要 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | D9 sidecar reuse | yes | D9 sidecar reuse | `D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `entries[].evidence_refs[]` | 证据引用列表 | self-built crawler aggregation | yes | self-built crawler aggregation | `crawler raw item normalizer` | D9 sidecar reuse | yes | D9 sidecar reuse | `D9 sidecar reuse` | no | inference | 原始内容字段可由爬到的单条素材直接承接。 |
| `source_breakdown[].source` | 来源 | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | 属于本地统计/关联字段。 |
| `source_breakdown[].type` | 来源类型 | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | 属于本地统计/关联字段。 |
| `source_breakdown[].item_count` | 原始条目数 | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | 属于本地统计/关联字段。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | 属于本地统计/关联字段。 |
| `top_topics[].topic` | 话题 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `top_topics[].topic_scope` | 话题范围 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `top_topics[].stance` | 情绪/立场 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `top_topics[].mention_count` | 提及次数 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `top_topics[].llm_digest` | 话题摘要 | self-built crawler aggregation | local_compute | self-built crawler | `local topic clustering / sentiment tagging` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `search results + local clustering` | yes | inference | 这些都是聚合/聚类/立场判断产物,不是单条 provider 直出字段。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | 属于本地统计/关联字段。 |
| `coverage_window` | 覆盖窗口 | self-built crawler aggregation | local_compute | self-built crawler aggregation | `-` | D9 sidecar reuse | local_compute | D9 sidecar reuse | `-` | yes | inference | 属于本地统计/关联字段。 |

### 3. 维度结论
- 原始舆情条目可抓,但主题/立场/mention 聚合全部是本地模型层。
- D11 不应继续包装成"provider 直接给情绪评分"。

### D12

- 主文件：`D12_event_rule_metadata.json`
- 最终冻结技术栈：`akshare`
- 能力审计次选/补源：`mx-search + thsdk`
- 口径更新：D12 现按**当前已实现结构**审计：`actions[] + earnings_calendar + contract_specs + rolling_schedule + delivery_rules + trading_rules`。其中前两块是事实主干，后三块以轻量兼容保留位理解，不再审成一套独立规则中心。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `actions.dividends[].announcement_date` | 公告日 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].record_date` | 股权登记日 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].ex_date` | 除权除息日 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].cash_dividend_per_share` | 每股现金分红 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].stock_bonus_ratio` | 送转比例 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.dividends[].progress_stage` | 进度阶段 | akshare | yes | akshare / 东财 + 巨潮 | `stock_fhps_detail_em(symbol) / stock_dividend_cninfo(symbol)` | mx-search + thsdk | semantic_yes | thsdk + mx-search | `thsdk.corporate_action(stock_code); 公告搜索` | no | package_doc | 分红送配日程与每股分红可直接取。 |
| `actions.buybacks[]` | 回购事件列表 | akshare | yes | akshare / 东方财富 | `stock_repurchase_em()` | mx-search + thsdk | semantic_yes | mx-search | `公告/回购搜索` | no | package_doc | 回购事件有专表。 |
| `actions.share_unlocks[]` | 限售解禁事件列表 | akshare | yes | akshare / 东方财富 | `stock_restricted_release_detail_em(start_date, end_date) / stock_restricted_release_queue_em(symbol)` | mx-search + thsdk | semantic_yes | mx-search | `公告/解禁搜索` | no | package_doc | 解禁事件有专表。 |
| `actions.other_corporate_actions[]` | 其他公司行动列表 | akshare | semantic_yes | akshare / 东方财富 + 巨潮 | `stock_notice_report(); stock_individual_notice_report(); stock_tfp_em()` | mx-search + thsdk | semantic_yes | mx-search + thsdk | `公告搜索 / corporate_action` | no | package_doc | catch-all 事件列表可搜到,但需要本地再统一 schema。 |
| `earnings_calendar.scheduled_reports[].report_period` | 报告期 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | no | mx-search + thsdk | `公告/财报搜索(S12 返回公告全文)` | no | local_smoke | backup 更像搜索补位,不是稳定结构化财报日历表。 |
| `earnings_calendar.scheduled_reports[].expected_disclosure_date` | 预计披露日 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | no | mx-search + thsdk | `公告/财报搜索(S12 返回公告全文)` | no | local_smoke | backup 更像搜索补位,不是预约披露 schedule 表。 |
| `earnings_calendar.scheduled_reports[].actual_disclosure_date` | 实际披露日 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | no | mx-search + thsdk | `公告/财报搜索(S12 返回公告全文)` | no | local_smoke | backup 可搜到公告,但不是稳定直列/直表。 |
| `earnings_calendar.scheduled_reports[].status` | 状态 | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | no | mx-search + thsdk | `公告/财报搜索` | no | inference | 搜索结果缺少稳定状态枚举;thsdk 公开能力也更偏 `corporate_action`。 |
| `earnings_calendar.latest_report_date` | earnings_calendar.latest_report_date | akshare | yes | akshare / 巨潮资讯 | `stock_report_disclosure(market, period)` | mx-search + thsdk | no | mx-search + thsdk | `公告/财报搜索(S12 返回公告全文)` | no | local_smoke | backup 可搜到 notice,但不是 provider 直出结构字段。 |
| `contract_specs.applicable` | 是否适用 | akshare | local_compute | akshare | `-` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | yes | inference | 这是交易/合约规则元数据,应落到规则库或治理层,不应伪装成采集 provider 直出字段。 |
| `contract_specs.note` | 说明 | akshare | local_compute | akshare | `-` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | yes | inference | 这是交易/合约规则元数据,应落到规则库或治理层,不应伪装成采集 provider 直出字段。 |
| `rolling_schedule.applicable` | 是否适用 | akshare | local_compute | akshare | `-` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | yes | inference | 这是交易/合约规则元数据,应落到规则库或治理层,不应伪装成采集 provider 直出字段。 |
| `rolling_schedule.note` | 说明 | akshare | local_compute | akshare | `-` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | yes | inference | 这是交易/合约规则元数据,应落到规则库或治理层,不应伪装成采集 provider 直出字段。 |
| `delivery_rules.applicable` | 是否适用 | akshare | local_compute | akshare | `-` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | yes | inference | 这是交易/合约规则元数据,应落到规则库或治理层,不应伪装成采集 provider 直出字段。 |
| `delivery_rules.note` | 说明 | akshare | local_compute | akshare | `-` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | yes | inference | 这是交易/合约规则元数据,应落到规则库或治理层,不应伪装成采集 provider 直出字段。 |
| `trading_rules.marginable` | 是否可融资融券 | akshare | semantic_yes | akshare / 深交所 + 平安 | `stock_margin_underlying_info_szse(date) / stock_margin_ratio_pa(symbol, date)` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | no | package_doc | 可由融资融券标的名单语义承接,但不是统一单列。 |
| `trading_rules.short_selling_allowed` | 是否可卖空/融券 | akshare | semantic_yes | akshare / 深交所 + 平安 | `stock_margin_underlying_info_szse(date) / stock_margin_ratio_pa(symbol, date)` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | no | package_doc | 可由融资融券标的名单语义承接,但不是统一单列。 |
| `trading_rules.risk_warning_board` | 是否风险警示板 | akshare | semantic_yes | akshare / 东方财富 | `stock_zh_a_st_em() 按股票代码命中风险警示板` | mx-search + thsdk | local_compute | mx-search + thsdk | `-` | no | package_doc | 需要用名单命中解释,仍属语义承接。 |

### 3. 维度结论
- 公司行动与财报预约表可落，仍是 D12 的事实主干。
- `contract_specs / rolling_schedule / delivery_rules` 应继续以轻量兼容块看待，不应被过度扩写成主承载区。
- 交易规则块已进一步收缩；当前保留的 `marginable / short_selling_allowed / risk_warning_board` 仅按轻量补充字段理解。

### D13

- 主文件:`D13_commodity_special.json`
- 最终冻结技术栈:`N/A（A股 phase-1 frozen as N）`
- 能力审计次选/补源:`N/A`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `applicability_context.applicable` | 是否适用 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |
| `applicability_context.reason` | 原因 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |
| `applicability_context.expected_asset_types[]` | 预期适用资产类型列表 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |
| `applicability_context.current_target_asset_type` | 当前标的资产类型 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |
| `inventory` | 库存 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |
| `basis` | 基差 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |
| `warehouse_receipts` | 仓单 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |
| `delivery` | 交割规则 | N/A (A股 phase-1 frozen as N) | local_compute | N/A | `A股 phase-1 frozen as N` | N/A | local_compute | N/A | `-` | yes | inference | A股 phase-1 里 D13 已冻结为不适用维度;这些字段不应进入 A 股采集落盘层。 |

### 3. 维度结论
- A股 phase-1 中 D13 已冻结为不适用。
- 最正确的动作不是找 provider 补字段,而是保持整维度不进入 A 股主采集链。

### D14

- 主文件:`D14_index_benchmark.json`
- 最终冻结技术栈:`akshare`
- 能力审计次选/补源:`mx-data + efinance`
- 口径更新：D14 A 股先收成**宽基 + 风格 + 内部 regime 观察**；不再继续冻结 breadth / constituent / percentile 扩写。风格代理正式冻结为：`growth_index=全指成长(000057)`、`value_index=全指价值(000058)`、`dividend_index=红利指数(000015)`。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `broad_market_benchmarks.sse_composite.last_price` | 上证指数最新值 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 本轮本地实测已命中 `000001 / 上证指数`。 |
| `broad_market_benchmarks.sse_composite.change_pct` | 上证指数1日涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 与最新值同路由直取。 |
| `broad_market_benchmarks.sse_composite.turnover_amount` | 上证指数成交额 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交额`。 |
| `broad_market_benchmarks.sse_composite.volume_shares` | 上证指数成交量 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交量`。 |
| `broad_market_benchmarks.szse_component.last_price` | 深证成指最新值 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 本轮本地实测已命中 `399001 / 深证成指`。 |
| `broad_market_benchmarks.szse_component.change_pct` | 深证成指1日涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 与最新值同路由直取。 |
| `broad_market_benchmarks.szse_component.turnover_amount` | 深证成指成交额 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交额`。 |
| `broad_market_benchmarks.szse_component.volume_shares` | 深证成指成交量 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交量`。 |
| `broad_market_benchmarks.chinext_index.last_price` | 创业板指最新值 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 本轮本地实测已命中 `399006 / 创业板指`。 |
| `broad_market_benchmarks.chinext_index.change_pct` | 创业板指1日涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 与最新值同路由直取。 |
| `broad_market_benchmarks.chinext_index.turnover_amount` | 创业板指成交额 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交额`。 |
| `broad_market_benchmarks.chinext_index.volume_shares` | 创业板指成交量 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交量`。 |
| `broad_market_benchmarks.star50_index.last_price` | 科创50最新值 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 本轮本地实测已命中 `000688 / 科创50`。 |
| `broad_market_benchmarks.star50_index.change_pct` | 科创501日涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 与最新值同路由直取。 |
| `broad_market_benchmarks.star50_index.turnover_amount` | 科创50成交额 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交额`。 |
| `broad_market_benchmarks.star50_index.volume_shares` | 科创50成交量 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | yes | efinance | `stock.get_realtime_quotes()` | no | local_smoke | akshare 返回列 `成交量`。 |
| `broad_market_benchmarks.bse_50_index.last_price` | 北证50最新值 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 本轮本地实测已命中 `899050 / 北证50`; Sina 路线未命中。 |
| `broad_market_benchmarks.bse_50_index.change_pct` | 北证501日涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 主腿以 akshare/EM 为准。 |
| `broad_market_benchmarks.bse_50_index.turnover_amount` | 北证50成交额 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 主腿以 akshare/EM 为准。 |
| `broad_market_benchmarks.bse_50_index.volume_shares` | 北证50成交量 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | efinance | `stock.get_realtime_quotes()` | no | local_smoke | 主腿以 akshare/EM 为准。 |
| `style_benchmarks.csi_2000_index.last_price` | 中证2000最新值 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | mx-data + efinance | `realtime quotes` | no | local_smoke | 本轮本地实测已命中 `932000 / 中证2000`。 |
| `style_benchmarks.csi_2000_index.change_pct` | 中证20001日涨跌幅 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | mx-data + efinance | `realtime quotes` | no | local_smoke | 与最新值同路由直取。 |
| `style_benchmarks.csi_2000_index.turnover_amount` | 中证2000成交额 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | mx-data + efinance | `realtime quotes` | no | local_smoke | akshare 返回列 `成交额`。 |
| `style_benchmarks.csi_2000_index.volume_shares` | 中证2000成交量 | akshare | yes | akshare / 东方财富 | `stock_zh_index_spot_em(symbol="沪深重要指数")` | mx-data + efinance | unclear | mx-data + efinance | `realtime quotes` | no | local_smoke | akshare 返回列 `成交量`。 |
| `style_benchmarks.growth_index.last_price` | 全指成长最新值 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指成长(000057)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | 已正式冻结 `growth_index=全指成长`。 |
| `style_benchmarks.growth_index.change_pct` | 全指成长1日涨跌幅 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指成长(000057)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | 与最新值同路由直取。 |
| `style_benchmarks.growth_index.turnover_amount` | 全指成长成交额 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指成长(000057)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | Sina 实测返回 `成交额`。 |
| `style_benchmarks.growth_index.volume_shares` | 全指成长成交量 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指成长(000057)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | Sina 实测返回 `成交量`。 |
| `style_benchmarks.value_index.last_price` | 全指价值最新值 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指价值(000058)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | 已正式冻结 `value_index=全指价值`。 |
| `style_benchmarks.value_index.change_pct` | 全指价值1日涨跌幅 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指价值(000058)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | 与最新值同路由直取。 |
| `style_benchmarks.value_index.turnover_amount` | 全指价值成交额 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指价值(000058)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | Sina 实测返回 `成交额`。 |
| `style_benchmarks.value_index.volume_shares` | 全指价值成交量 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `全指价值(000058)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | Sina 实测返回 `成交量`。 |
| `style_benchmarks.dividend_index.last_price` | 红利指数最新值 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `红利指数(000015)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | 已正式冻结 `dividend_index=红利指数`。 |
| `style_benchmarks.dividend_index.change_pct` | 红利指数1日涨跌幅 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `红利指数(000015)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | 与最新值同路由直取。 |
| `style_benchmarks.dividend_index.turnover_amount` | 红利指数成交额 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `红利指数(000015)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | Sina 实测返回 `成交额`。 |
| `style_benchmarks.dividend_index.volume_shares` | 红利指数成交量 | akshare | yes | akshare / 新浪财经 | `stock_zh_index_spot_sina()` 过滤 `红利指数(000015)` | mx-data + efinance | semantic_yes | mx-data + efinance | `realtime quotes` | no | local_smoke | Sina 实测返回 `成交量`。 |
| `internal_regime_observation.growth_vs_value_change_spread_pct` | 成长-价值涨跌幅差 | akshare | local_compute | akshare | `growth_index.change_pct - value_index.change_pct` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 派生差值,不是 provider 直出。 |
| `internal_regime_observation.dividend_vs_growth_change_spread_pct` | 红利-成长涨跌幅差 | akshare | local_compute | akshare | `dividend_index.change_pct - growth_index.change_pct` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 派生差值,不是 provider 直出。 |
| `internal_regime_observation.dominant_style_hint` | 主导风格提示 | akshare | local_compute | akshare | `-` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 解释型标签,不是 provider 直出。 |
| `internal_regime_observation.market_regime_hint` | 市场 regime 提示 | akshare | local_compute | akshare | `-` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 解释型标签,不是 provider 直出。 |

### 3. 维度结论
- D14 A 股 phase-1 正式收口为：**5 个宽基 + 4 个风格 + 4 个内部观察字段**。
- akshare 已足够承接宽基五件套与 `中证2000`; 风格三条则以已冻结 proxy（全指成长 / 全指价值 / 红利指数）承接。
- `internal_regime_observation.*` 全部是本地派生,不得伪装成 provider 直出。
- breadth / constituent / percentile / weight 这一整块不再作为 D14 当前冻结承载区。 |

### D15

- 主文件:`D15_convertible_bond_linkage.json`
- 最终冻结技术栈:`akshare`
- 能力审计次选/补源:`mx-data + efinance`

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mapping.applicable` | 是否适用 | akshare | semantic_yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | semantic_yes | efinance + mx-data | `bond.get_base_info(code)` | no | package_doc | 是否存在转债映射可由转债主表命中语义承接。 |
| `mapping.mapping_source` | mapping.mapping_source | akshare | local_compute | akshare | `-` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.mapping_confidence` | mapping.mapping_confidence | akshare | local_compute | akshare | `-` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.stock_canonical_id` | 正股标准ID | akshare | local_compute | akshare | `-` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.stock_symbol` | 正股代码 | akshare | yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | yes | efinance | `bond.get_base_info(code)` | no | package_doc | 映射对可直接拿。 |
| `mapping.bond_canonical_id` | 转债标准ID | akshare | local_compute | akshare | `-` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 属于本地标准化/置信度治理字段。 |
| `mapping.bond_symbol` | 转债代码 | akshare | yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | yes | efinance | `bond.get_base_info(code)` | no | package_doc | 映射对可直接拿。 |
| `mapping.bond_display_name` | 转债名称 | akshare | yes | akshare / 同花顺 + 东财 | `bond_zh_cov_info_ths() / bond_cov_comparison()` | mx-data + efinance | yes | efinance | `bond.get_base_info(code)` | no | package_doc | 映射对可直接拿。 |
| `convertible_snapshot.last_price` | 最新成交价 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取;次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.conversion_price` | 转股价 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `mx-data /api/claw/query(S7 命中 转股价格)` | no | local_smoke | 第三轮轻量复核已直接命中 `转股价格`。 |
| `convertible_snapshot.conversion_value` | 转股价值 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | no | mx-data + efinance | `mx-data /api/claw/query(S7/S8 未命中)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `转股价值`。 |
| `convertible_snapshot.pure_bond_value` | 纯债价值 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | no | mx-data + efinance | `mx-data /api/claw/query(S7/S8 未命中)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `纯债价值`。 |
| `convertible_snapshot.remaining_years` | 剩余期限 | akshare | yes | akshare / 集思录可转债 | `bond_cb_jsl()` 字段 `剩余年限` | mx-data + efinance | no | efinance | `bond.get_base_info(code).到期日期` | no | package_doc | 第二轮复核确认 akshare 已封装 JSL 列 `剩余年限`,主腿不必再用到期日做本地换算。 |
| `convertible_snapshot.maturity_date` | 到期日 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取;次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.credit_rating` | 信用评级 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取;次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `convertible_snapshot.outstanding_amount` | 存量余额/剩余规模 | akshare | semantic_yes | akshare / 集思录可转债 | `bond_cb_jsl()` 字段 `剩余规模` | mx-data + efinance | no | efinance | `bond.get_base_info(code) 只有 发行规模(亿)` | no | package_doc | 第二轮复核确认 akshare/JSL 已直出"剩余规模";与 `outstanding_amount` 语义等价,若统一仅需做单位归一,不涉及多源拼算。 |
| `premium_metrics.conversion_premium_pct` | 转股溢价率 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | no | mx-data + efinance | `mx-data /api/claw/query(S7/S8 未命中)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `转股溢价率`。 |
| `premium_metrics.pure_bond_premium_pct` | 纯债溢价率 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | no | mx-data + efinance | `mx-data /api/claw/query(S7/S8 未命中)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `纯债溢价率`。 |
| `premium_metrics.double_low_score` | 双低分 | akshare | yes | akshare / 集思录可转债 | `bond_cb_jsl()` 字段 `双低` | mx-data + efinance | no | mx-data + efinance | `mx-data /api/claw/query(S8 未命中 双低)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `双低`。 |
| `premium_metrics.yield_to_maturity_pct` | 到期收益率 | akshare | semantic_yes | akshare / 集思录可转债 | `bond_cb_jsl()` 字段 `到期税前收益` | mx-data + efinance | no | mx-data + efinance | `mx-data /api/claw/query(S8 未命中 到期收益率)` | no | local_smoke | 第三轮轻量复核直接询问后仍未命中 `到期收益率`。 |
| `linkage_summary.stock_change_1d_pct` | 正股1日涨跌幅 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `mx-data /api/claw/query(S7 命中 正股涨跌幅)` | no | local_smoke | 第三轮轻量复核已直接命中 `正股涨跌幅`。 |
| `linkage_summary.bond_change_1d_pct` | 转债1日涨跌幅 | akshare | yes | akshare / 东财 + 同花顺 | `bond_cov_comparison(); bond_zh_cov_info(symbol, indicator="基本信息"); bond_zh_cov_value_analysis(symbol)` | mx-data + efinance | yes | mx-data + efinance | `bond.get_realtime_quotes(); bond.get_base_info(code)` | no | package_doc | 主腿可直接取;次腿 efinance 对估值/溢价字段覆盖较弱。 |
| `linkage_summary.strong_redemption_flag` | 强赎标记 | akshare | yes | akshare / 东财 | `bond_zh_cov_info(symbol) 的 IS_REDEEM / IS_SELLBACK` | mx-data + efinance | semantic_yes | mx-data + efinance | `mx-data /api/claw/query(S7 命中 强赎公告日)` | no | local_smoke | 已命中强赎公告信号,可由是否存在有效强赎公告承接布尔语义。 |
| `linkage_summary.resale_flag` | 回售标记 | akshare | yes | akshare / 东财 | `bond_zh_cov_info(symbol) 的 IS_REDEEM / IS_SELLBACK` | mx-data + efinance | no | mx-data + efinance | `mx-data /api/claw/query(S8 仅命中 条款全文)` | no | local_smoke | 仅命中 `条件回售条款`,不是当前是否触发的 resale flag。 |
| `linkage_summary.linkage_note` | 联动说明 | akshare | local_compute | akshare | `-` | mx-data + efinance | local_compute | mx-data + efinance | `-` | yes | inference | 联动摘要是本地解释字段。 |

### 3. 维度结论
- 转债映射、价格、转股价/转股价值/纯债价值/主要溢价率有落点;第二轮复核后,`remaining_years/outstanding_amount/double_low_score/yield_to_maturity_pct` 也已能由 akshare 封装的 JSL 主表承接。
- D15 当前更大的限制反而在次腿 `mx-data + efinance` 仍缺少这些估值/剩余规模类字段,而不是主腿本身。

### D16

- 主文件：`D16_external_macro_geopolitical_context.md`
- sidecar：`D16_external_macro_events_index.json`
- 最终冻结技术栈：`Jin10 public-only + multi-search`
- 能力审计次选/补源：`multi-search + web/media`
- 口径更新：D16 现按**当前 sidecar 现状**审计：核心是 `entries[]` 与解释型 `derived_metrics`（如 `global_risk_bias / urgency_score / section_coverage`）；`source_breakdown / top_topics / linked_d9_event_ids / coverage_window` 只作为附属聚合位，不再当主冻结承载区。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `entries[].entry_id` | 本地条目ID | Jin10 public-only + multi-search | local_compute | Jin10 public-only + multi-search | `-` | multi-search + web/media | local_compute | multi-search + web/media | `-` | yes | inference | digest 渲染字段,本地生成。 |
| `entries[].title` | 标题 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | multi-search + web/media | yes | multi-search + web/media | `multi-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].source` | 来源 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | multi-search + web/media | yes | multi-search + web/media | `multi-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].md_anchor` | Markdown 锚点 | Jin10 public-only + multi-search | local_compute | Jin10 public-only + multi-search | `-` | multi-search + web/media | local_compute | multi-search + web/media | `-` | yes | inference | digest 渲染字段,本地生成。 |
| `entries[].date` | 日期 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | multi-search + web/media | yes | multi-search + web/media | `multi-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].event_time` | 事件时间 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | multi-search + web/media | yes | multi-search + web/media | `multi-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].region` | 区域/国家 | Jin10 public-only + multi-search | semantic_yes | Jin10 calendar/events | `/get/data?date=...&category=cj ; /get/event?date=...&category=cj` | multi-search + web/media | no | multi-search + web/media | `multi-search(当前结果无稳定 country/region)` | no | local_smoke | 当前 backup 更像全文搜索,不是宏观结构表,未见稳定 `country/region`。 |
| `entries[].category` | 类别 | Jin10 public-only + multi-search | semantic_yes | Jin10 calendar/events | `/get/data?date=...&category=cj ; /get/event?date=...&category=cj` | multi-search + web/media | no | multi-search + web/media | `multi-search(当前结果无稳定 category)` | no | local_smoke | 当前 backup 更像全文搜索,不是宏观结构表,未见稳定 `category`。 |
| `entries[].impact_channels[]` | 影响渠道列表 | Jin10 public-only + multi-search | local_compute | Jin10 | `flash/calendar/event/xnews + local tagging` | multi-search + web/media | local_compute | multi-search + web/media | `search result + local tagging` | yes | inference | 影响渠道/受影响市场属于本地 tagging,不是 Jin10 直出字段。 |
| `entries[].affected_markets[]` | 受影响市场列表 | Jin10 public-only + multi-search | local_compute | Jin10 | `flash/calendar/event/xnews + local tagging` | multi-search + web/media | local_compute | multi-search + web/media | `search result + local tagging` | yes | inference | 影响渠道/受影响市场属于本地 tagging,不是 Jin10 直出字段。 |
| `entries[].summary` | 摘要 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | multi-search + web/media | yes | multi-search + web/media | `multi-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `entries[].evidence_refs[]` | 证据引用列表 | Jin10 public-only + multi-search | yes | Jin10 route family | `get_flash_list; /get/data; /get/event; xnews details` | multi-search + web/media | yes | multi-search + web/media | `multi-search / web article search` | no | frozen_route | Jin10 主路由能直接给标题/时间/摘要/证据链接。 |
| `source_breakdown[].source` | 来源 | Jin10 public-only + multi-search | local_compute | Jin10 routes | `route family + local aggregation` | multi-search + web/media | local_compute | multi-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `source_breakdown[].type` | 来源类型 | Jin10 public-only + multi-search | local_compute | Jin10 routes | `route family + local aggregation` | multi-search + web/media | local_compute | multi-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `source_breakdown[].item_count` | 原始条目数 | Jin10 public-only + multi-search | local_compute | Jin10 routes | `route family + local aggregation` | multi-search + web/media | local_compute | multi-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `source_breakdown[].effective_item_count` | 有效条目数 | Jin10 public-only + multi-search | local_compute | Jin10 routes | `route family + local aggregation` | multi-search + web/media | local_compute | multi-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `top_topics[]` | 高频主题列表 | Jin10 public-only + multi-search | local_compute | Jin10 routes | `route family + local aggregation` | multi-search + web/media | local_compute | multi-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `linked_d9_event_ids[]` | 关联新闻事件ID列表 | Jin10 public-only + multi-search | local_compute | Jin10 routes | `route family + local aggregation` | multi-search + web/media | local_compute | multi-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |
| `coverage_window` | 覆盖窗口 | Jin10 public-only + multi-search | local_compute | Jin10 routes | `route family + local aggregation` | multi-search + web/media | local_compute | multi-search + web/media | `search + local aggregation` | yes | inference | 都是 digest 聚合统计或跨维度关联字段。 |

### 3. 维度结论
- Jin10 route family 足以承接标题/时间/区域/摘要等外部事件素材。
- `impact_channels/affected_markets`、`source_breakdown`、`top_topics`、`coverage_window` 属于 **v2 明确保留的 explainability / 聚合切片**，但来源上应诚实标注为本地解释/聚合层，不伪装成 Jin10 原生字段。
- D16 的冻结重点应放在**事件条目本身**与 `derived_metrics.section_coverage / global_risk_bias / urgency_score` 这类现有解释型字段，而不是继续扩写新的 digest 聚合面板。

### D17

- 主文件：`D17_global_regime_factor_board.json`
- 最终冻结技术栈：`yfinance + FRED + akshare + Jin10 ETF`
- 能力审计次选/补源：`FinanceDataReader + efinance + stock-sdk`
- 口径更新：D17 现按**当前 runtime 的 block/list 结构**审计：`block_coverage`、`equity_indices[]`、`index_futures[]`、`volatility`、`fx`、`rates`、`commodities[]`、`etf_flows[]`、`relative_value_factors`、`unresolved_items`。不再按展示层 `entries[] + entity-keyed object` 的目标态来审。

| 字段路径 | 字段语义 | 首选技术栈 | 首选是否可直接拿到 | 首选具体来源 | 首选方法/函数/endpoint/route | 次选技术栈 | 次选是否可直接拿到 | 次选具体来源 | 次选方法/函数/endpoint/route | 是否需要本地计算 | 证据级别 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `equity_indices.as_of` | 统一 snapshot 日期 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 是统一 snapshot 的本地锚点日期。 |
| `equity_indices.entries[].canonical_id` | 本地标准ID | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `equity_indices.entries[].symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / akshare | `yfinance.download(tickers) / index_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `fdr.DataReader(symbol); stock-sdk.getUSQuotes()` | no | official | 交易符号可直接取。 |
| `equity_indices.entries[].display_name` | 显示名称 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `equity_indices.entries[].target_market` | 目标市场 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `equity_indices.entries[].latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / akshare | `yfinance.download(tickers) 最后收盘 / index_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `fdr.DataReader(symbol); stock-sdk.getUSQuotes()` | no | official | 最新值可直接取。 |
| `equity_indices.entries[].change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | semantic_yes | akshare | `index_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getUSQuotes()/getSimpleQuotes() changePercent` | no | package_doc | 若走 yfinance history 则会退化成本地算;冻结组合里 akshare/stock-sdk 可直接补。 |
| `equity_indices.entries[].change_5d_pct` | 5日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].change_60d_pct` | 60日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].vs_ma20_pct` | 相对MA20偏离 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].vs_ma60_pct` | 相对MA60偏离 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `download(tickers, period=...)` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getUSHistoryKline()` | yes | inference | 都需要历史序列本地窗口计算。 |
| `equity_indices.entries[].provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 都是本地标准化/渲染治理字段。 |
| `index_futures.entries[].symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 期货代码可直接取。 |
| `index_futures.entries[].display_name` | 显示名称 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 属于本地命名/治理字段。 |
| `index_futures.entries[].underlying` | 对应标的 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 属于本地命名/治理字段。 |
| `index_futures.entries[].latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `index_futures.entries[].change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 1日涨跌幅可直接取。 |
| `index_futures.entries[].open_interest` | 持仓量 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 持仓量` | FinanceDataReader + efinance + stock-sdk | no | stock-sdk | `getGlobalFuturesSpot()(README 未明确持仓量列)` | no | package_doc | 本地可查 stock-sdk registry README 未见 open interest 证据;backup 不宜继续保留为 unclear。 |
| `index_futures.entries[].provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 属于本地命名/治理字段。 |
| `volatility.vix.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance | `download(["^VIX"])` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('VIX')` | no | official | VIX 代码可直接取。 |
| `volatility.vix.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance | `download(["^VIX"]) 最后收盘` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('VIX')` | no | official | 最新值可直接取。 |
| `volatility.vix.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `download(["^VIX"]) 只能拿原始时间序列` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader | `DataReader('VIX')` | yes | official | 当前冻结文档明确 VIX backup 仍偏弱,不应把窗口涨跌幅当直出。 |
| `volatility.vix.change_5d_pct` | 5日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `download(["^VIX"]) 只能拿原始时间序列` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader | `DataReader('VIX')` | yes | official | 当前冻结文档明确 VIX backup 仍偏弱,不应把窗口涨跌幅当直出。 |
| `volatility.vix.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `fx.dxy.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `index_global_spot_em() 识别 UDI / 美元指数` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('^NYICDX') 或 FRED broad USD proxy` | no | package_doc | symbol 可直接给;backup 仍需区分 exact vs proxy。 |
| `fx.dxy.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `index_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('^NYICDX') / FRED proxy` | no | package_doc | 主腿 exact spot 更稳;backup 可能退化为 proxy。 |
| `fx.dxy.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `index_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader | `DataReader('^NYICDX') 需本地算` | no | inference | backup 侧更多是价格序列,需本地计算 1d pct,不宜继续保留为 unclear。 |
| `fx.dxy.change_5d_pct` | 5日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | akshare | `spot only; exact history unresolved` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader | `^NYICDX / DTWEXBGS proxy` | yes | inference | exact DXY history 仍是 frozen unresolved item,不能承诺直取 5d change。 |
| `fx.dxy.is_proxy` | 是否代理指标 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 这是本地治理标签,用来区分 exact DXY vs broad USD proxy。 |
| `fx.dxy.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `fx.usdcnh.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / FinanceDataReader | `currency ticker / DataReader("USD/CNH")` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('USD/CNH')` | no | package_doc | 汇率符号可直接取。 |
| `fx.usdcnh.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | yfinance / FinanceDataReader | `currency series latest close` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('USD/CNH')` | no | package_doc | 最新值可直接取。 |
| `fx.usdcnh.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance | `currency history` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader | `DataReader('USD/CNH')` | yes | inference | 当前冻结证据主要是价格序列,不是直出的 1d pct 字段。 |
| `fx.usdcnh.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `rates.us2y.series` | 序列ID | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations?series_id=DGS2|DGS10` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 主腿是官方 series id;backup 只能给等价收益率代码。 |
| `rates.us2y.latest_value_pct` | 最新利率值 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations latest value` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 最新利率值可直接取。 |
| `rates.us2y.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `rates.us2y.as_of_date` | 截至日期/观察日期 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations date` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader latest index date` | no | official | 观测日期可直接取。 |
| `rates.us10y.series` | 序列ID | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations?series_id=DGS2|DGS10` | FinanceDataReader + efinance + stock-sdk | semantic_yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 主腿是官方 series id;backup 只能给等价收益率代码。 |
| `rates.us10y.latest_value_pct` | 最新利率值 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations latest value` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader('US2YT' / 'US10YT')` | no | official | 最新利率值可直接取。 |
| `rates.us10y.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `rates.us10y.as_of_date` | 截至日期/观察日期 | yfinance + FRED + akshare + Jin10 ETF | yes | FRED official series | `fred/series/observations date` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader | `DataReader latest index date` | no | official | 观测日期可直接取。 |
| `commodities.wti.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('CL=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.wti.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('CL=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.wti.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 单位是本地常量/映射,不是 provider 字段。 |
| `commodities.wti.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.wti.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算;文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.wti.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `commodities.brent.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('BZ=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.brent.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('BZ=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.brent.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 单位是本地常量/映射,不是 provider 字段。 |
| `commodities.brent.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.brent.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算;文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.brent.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `commodities.gold.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('GC=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.gold.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('GC=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.gold.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 单位是本地常量/映射,不是 provider 字段。 |
| `commodities.gold.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.gold.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算;文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.gold.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `commodities.silver.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare / yfinance | `futures_global_spot_em() / futures symbol mapping` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('SI=F'); getGlobalFuturesSpot()` | no | package_doc | 符号可直接取。 |
| `commodities.silver.latest_value` | 最新值 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em()` | FinanceDataReader + efinance + stock-sdk | yes | FinanceDataReader + stock-sdk | `DataReader('SI=F'); getGlobalFuturesSpot()` | no | package_doc | 最新值可直接取。 |
| `commodities.silver.unit` | 单位 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 单位是本地常量/映射,不是 provider 字段。 |
| `commodities.silver.change_1d_pct` | 1日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | yes | akshare | `futures_global_spot_em() 的 涨跌幅` | FinanceDataReader + efinance + stock-sdk | semantic_yes | stock-sdk | `getGlobalFuturesSpot()` | no | package_doc | 主腿 spot 有直出涨跌幅。 |
| `commodities.silver.change_20d_pct` | 20日涨跌幅 | yfinance + FRED + akshare + Jin10 ETF | local_compute | akshare | `spot + history unresolved/partial` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + stock-sdk | `DataReader(symbol) / getGlobalFuturesKline()` | yes | inference | 需要历史序列本地计算;文档也明确 WTI history 等仍有 partial 风险。 |
| `commodities.silver.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `etf_flows.gld.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/dates?category=etf&attr_id=1|2 + reports/list_v2` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | ETF 符号可直接取。 |
| `etf_flows.gld.flow_1d_usd` | 1日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | local_compute | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值,不是 USD flow` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | v2 下该块结构保留，但当前仍受 governance gate + local derive 约束，不能写成 fully hardened direct。 |
| `etf_flows.gld.flow_5d_usd` | 5日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | local_compute | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值,不是 USD flow` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | v2 下该块结构保留，但当前仍受 governance gate + local derive 约束，不能写成 fully hardened direct。 |
| `etf_flows.gld.holdings_tonnes` | ETF持仓吨数 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/list_v2 的 总库存` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | 持仓吨数可直接取;backup 无同类路由。 |
| `etf_flows.gld.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `etf_flows.slv.symbol` | 代码/交易符号 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/dates?category=etf&attr_id=1|2 + reports/list_v2` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | ETF 符号可直接取。 |
| `etf_flows.slv.flow_1d_usd` | 1日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | local_compute | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值,不是 USD flow` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | v2 下该块结构保留，但当前仍受 governance gate + local derive 约束，不能写成 fully hardened direct。 |
| `etf_flows.slv.flow_5d_usd` | 5日ETF流量(USD) | yfinance + FRED + akshare + Jin10 ETF | local_compute | Jin10 DataCenter ETF | `list_v2 直出的是 总库存 / 增持减持 / 总价值,不是 USD flow` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | yes | frozen_route | v2 下该块结构保留，但当前仍受 governance gate + local derive 约束，不能写成 fully hardened direct。 |
| `etf_flows.slv.holdings_tonnes` | ETF持仓吨数 | yfinance + FRED + akshare + Jin10 ETF | yes | Jin10 DataCenter ETF | `reports/list_v2 的 总库存` | FinanceDataReader + efinance + stock-sdk | no | FinanceDataReader + efinance + stock-sdk | `secondary frozen stack 无 ETF flow route` | no | frozen_route | 持仓吨数可直接取;backup 无同类路由。 |
| `etf_flows.slv.provider` | 来源 provider 标签 | yfinance + FRED + akshare + Jin10 ETF | local_compute | yfinance + FRED + akshare + Jin10 ETF | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | 本地 provider 标签。 |
| `relative_value_factors.gold_silver_ratio` | 金银比 | yfinance + FRED + akshare + Jin10 ETF | local_compute | local derived layer | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | v2 明确将其冻结为 D17 的正式 local-derived 责任，不应再写成“未启用”或“仅 direct 才保留”。 |
| `relative_value_factors.us10y_minus_2y_bp` | 10Y-2Y 利差(bp) | yfinance + FRED + akshare + Jin10 ETF | local_compute | local derived layer | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | v2 明确将其冻结为 D17 的正式 local-derived 责任，不应再写成“未启用”或“仅 direct 才保留”。 |
| `relative_value_factors.brent_wti_spread` | Brent-WTI 价差 | yfinance + FRED + akshare + Jin10 ETF | local_compute | local derived layer | `-` | FinanceDataReader + efinance + stock-sdk | local_compute | FinanceDataReader + efinance + stock-sdk | `-` | yes | inference | v2 明确将其冻结为 D17 的正式 local-derived 责任，不应再写成“未启用”或“仅 direct 才保留”。 |

### 3. 维度结论
- D17 的“最新值类”字段整体可拿；而多窗口变化率、MA 相对位、ETF USD flow 与 relative factors 在 v2 下应以 **local-derived / partial / gated** 语义诚实保留，而不是因为非 direct 就从冻结结构中删掉。
- 本维度应坚持 block/list 事实层，不应为了展示便利重塑 schema。
- 最该持续保留的是：exact DXY history、VIX backup depth、Jin10 ETF governance gate、ETF USD flow、20d/60d/MA 派生字段，以及 unresolved / partial / gated 语义。

## 4. 全局结论

- **最稳的维度**：D2（价格窗口）、D4 主干估值、D10 当前研报主结构、D12 的公司行动日历，以及第二轮补证后的 D15 主腿转债映射/溢价/JSL 指标主干。
- **明显超前于当前技术栈能力或不该继续扩写的字段**：D3 省市/员工数/审计治理字段、D6 买卖大单拆分、D12 交易规则块的制度常量、D14 breadth/分位。
- **最该在主参考文档下一轮继续收口的字段族**：
  - D3：`province/city/employee_count/audited`
  - D4：`dividend_yield_ttm_pct/free_cashflow/capex`
  - D6：`net_inflow_total` 与 `buy/sell_large_order_*`
  - D12：交易规则块中的制度常量字段（但不再重塑主结构）
  - D14：`breadth_metrics.*`、`weight_pct`、`percentile_*`
  - D17：重点继续校准 `partial / gated / local-derived` 语义与 unresolved 表达，而不是回退其冻结骨架。
- **不该继续伪装成“采集层直出”的字段类型**：
  - digest 聚合统计（`source_breakdown.*` / `top_topics*` / `coverage_window`）
  - 本地主键/锚点/标准化 ID（`entry_id` / `md_anchor` / `canonical_id` 等）
  - 规则判断 / 风险标签 / relation / note 类字段
  - 所有需要窗口计算或横截面聚合的 percentile / MA / ratio / spread / breadth 字段
- **当前最重要的结构纪律**：D7 保 6 主块、D12 保现实现实主干、D16 保事件条目 + 解释型 derived metrics、D17 保 block/list + unresolved discipline。
- **D17 仍需显式保留 unresolved discipline**：exact DXY history、VIX backup depth、Jin10 ETF governance gate、ETF USD flow 不要被写成“已完全闭环”。
- **D13 对 A 股 phase-1 的正确处理** 不是继续补 provider，而是继续保持 `N/A`。
