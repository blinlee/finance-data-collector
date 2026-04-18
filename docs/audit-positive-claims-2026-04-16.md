# `2026-04-16-multi-market-data-stack-prd.md` 正向断言审计

- 审计对象：`~/.openclaw/.workspace/project/finance-data-collector/2026-04-16-multi-market-data-stack-prd.md`
- 审计时间：2026-04-16
- 审计目标：逐条核查 PRD 中所有非 `无`、非纯 Gap 的**主选 / 备选 / 支持性正向断言**，判断是否存在**直接证据**。
- 约束：**只做审计，不改 PRD。**

> ⚠️ **2026-04-18 编号迁移说明**
> 
> 本审计文档生成于旧编号体系。当前 PRD 已新增：
> - `D16 = 外部宏观 / 地缘 / 政策冲击`
> - `D17 = 全球市场联动 / 海外风险偏好`
> 
> 同时旧版编号映射为：
> - **旧 D16 → 新 D12（事件与制度元数据）**
> - **旧 D17 → 新 D13（商品专项）**
> 
> 因此，本文中旧 `D16 / D17` 的正向断言与证据，阅读时必须先按上述映射转换；它们**不对应**当前新增的 `D16 / D17` 语义。

---

## 0. 审计方法与本次新增复核

本次不是复述旧调研，而是把旧材料当作**线索入口**，并做了二次核验。

### 0.1 主要依据

1. 既有研究材料：
   - `research/quant/多市场多维度数据获取调研.md`
   - `research/quant/audit/part-1-repos.md`
   - `research/quant/audit/part-2-skills-services.md`
   - `research/quant/audit/part-3-judgement-audit.md`
2. 本次新增直接复核：
   - 下载并检查 `akshare-1.18.55` wheel
   - 下载并检查 `efinance-0.5.8` wheel
   - 下载并检查 `thsdk-1.7.18` sdist
   - 本地检查已安装 `yfinance 1.2.2` 的 `Ticker` 能力面
   - 复核 `stock-sdk` README 的方法列表

### 0.2 本次新增复核到的关键直接证据

#### A. `akshare`
本次直接在 wheel 中看到了以下港股 / 港股通 / 情绪 / 估值 / 盈利预测相关模块：

- `stock_hk_famous_spot_em`
- `stock_hk_growth_comparison_em`
- `stock_hk_valuation_comparison_em`
- `stock_hk_hot_rank_em`
- `stock_hk_hot_rank_detail_em`
- `stock_hk_hot_rank_detail_realtime_em`
- `stock_hsgt_fund_flow_summary_em`
- `stock_hsgt_fund_min_em(symbol="南向资金")`
- `stock_hk_ggt_components_em`
- `stock_hsgt_stock_statistics_em(symbol="南向持股")`
- `stock_hsgt_institution_statistics_em(market="南向持股")`
- `stock_hk_fhpx_detail_ths`
- `stock_hk_valuation_baidu`
- `stock_hk_profit_forecast_et`

这意味着：**港股 D7-D10 的若干条目，在这版 PRD 中并不是空口推断，而是能在 AkShare 包内找到直接函数证据。**

#### B. `efinance`
本次直接在 wheel 里复核到：

- `get_quote_history(..., market_type=Hongkong / US_stock)` 的函数注释与示例
- `get_realtime_quotes('港股'/'美股')`
- `common/config.py` 中 `Hongkong = "HK"`、`US_stock = "UsStock"`

这足以支撑：**港股 / 美股的基础行情、历史 K 线并非只停留在 README 文案。**

#### C. `yfinance`
本次本地直接检查 `yfinance.Ticker` 能力面，可见：

- `history`
- `info`
- `news`
- `recommendations`
- `recommendations_summary`
- `dividends`
- `splits`
- `calendar`
- `earnings*`
- `financials` / `balance_sheet` / `cash_flow`

这足以支撑**美股主路径**的大部分 D1-D5 / D11 / D12 / D16 表述。

但本次对 `0700.HK` 的当日实取，返回 `Too Many Requests. Rate limited. Try after a while.`。因此：

- **库能力存在** ≠ **我今天已经直接实取证了港股 ticker 的实际返回完整度**。
- 所以 PRD 里凡是把 `yfinance` 写成**港股 D4/D5/D12/D16 的硬主选**，证据强度要降一档。

#### D. `thsdk`
本次直接在 sdist / PyPI 内容中复核到：

- `market_data_future`
- `big_order_flow`
- `call_auction_anomaly`
- `news`
- `corporate_action`
- `market_data_hk/us/future/...`

这足以支撑：

- 盘中增强 / 终端能力
- 通用资讯 / 行情查询
- 部分公司行为 / corporate action

但**没有同等直接、可读的人类文档证据**证明它已经明确覆盖：

- 期货合约规格
- 换月规则
- 交割制度元数据

所以 PRD 中凡是把 `thsdk` 直接写成**期货 D16 的完整主选**，力度偏满。

#### E. `stock-sdk`
本次直接在 README 复核到：

- `getHKQuotes` / `getUSQuotes`
- `getHKHistoryKline` / `getUSHistoryKline`
- 技术指标方法
- `getFuturesInventorySymbols`
- `getFuturesInventory`
- `getComexInventory`
- `getFundFlow`
- `getTradingCalendar`

这足以支撑：

- 跨市场行情 / K 线 / 技术指标
- 商品专项里的**库存类能力**

但对“交割 / 换月 / 合约制度元数据全套”仍不能一口气写满。

---

## 1. 总结论

### 1.1 总体判断

PRD 的主方向**没有跑偏**：

- A 股：`akshare` / `adata` / `东财接口组合` / `thsdk` 的分工基本站得住。
- 港股：`efinance`、`akshare`、`thsdk`、官方服务层能支撑不少条目，但 **`yfinance` 作为港股 D4/D5/D12/D16 的硬主选，证据不够硬。**
- 美股：Yahoo 路线（`yfinance` + `yahoo-finance2`）证据最稳。
- 商品期货：`thsdk` 适合盘口/实时/终端增强，`stock-sdk` 适合库存类专项；但 **D11 / D16 仍有写满问题。**

### 1.2 审计结果概览

本次把 **核心总表 + 四个非 Gap 冻结矩阵** 共 **63 条正向条目**逐条过了一遍：

- **直接证据可支撑当前写法**：48 条
- **有直接证据，但当前写法偏满，建议降级/改写**：15 条
- **需要直接推翻成相反结论**：0 条

换句话说：

> **这版 PRD 不是“方向错了”，而是“少数关键行写得比证据更满”。**

---

## 2. 逐条核查摘要（核心 63 条）

判定口径：

- `✅`：当前写法可由直接证据支撑
- `⚠️`：存在直接证据，但当前写法偏满，建议降级
- `🧭`：输出层/架构决策表述，外部 provider 证据不完全适用，但参考实现本身可证

### 2.1 §6 冻结技术栈总表（10 条）

| ID | 位置 | 当前条目 | 结论 | 简述 |
|---|---|---|---|---|
| S6-01 | §6 L142 | `akshare` | ⚠️ | A 股强证据明确；但“最强”与 D11/D16/D17 总表铺开偏满 |
| S6-02 | §6 L143 | `adata` | ✅ | README / 代码树直接支撑 A 股 D1/D2/D3/D7/D8/D9/D10 |
| S6-03 | §6 L144 | `efinance` | ✅ | wheel 直接支撑 HK/US/futures market type、历史 K 线、实时行情 |
| S6-04 | §6 L145 | `yfinance` | ⚠️ | 美股能力强证据足；港股 ticker 侧今日未直接实取证 |
| S6-05 | §6 L146 | `thsdk` | ⚠️ | 行情 / news / 终端增强可证；D16 泛化过宽 |
| S6-06 | §6 L147 | `stock-sdk` | ✅ | README 直接列出 HK/US 行情、K 线、指标、库存、日历 |
| S6-07 | §6 L148 | `yahoo-finance2` | ✅ | repo services 直接支撑 data/fundamentals/earnings/dividends/news |
| S6-08 | §6 L149 | 东财 / 亿牛 / 新浪 / 天天基金接口组合 | ✅ | `investool` 代码树直接支撑估值 / 盈利预测 / 评级 |
| S6-09 | §6 L150 | 东方财富官方 OpenClaw Skills | ⚠️ | 股票侧服务能力可证；港/美股 D11/D12 粒度未公开写透 |
| S6-10 | §6 L151 | Finnhub API + Adanos | ✅ | OpenStock 直接支撑 Finnhub + Adanos 新闻/社交链路 |

### 2.2 §8 A 股矩阵（15 条）

| ID | 位置 | 当前条目 | 结论 | 简述 |
|---|---|---|---|---|
| A8-D1 | §8 L199 | D1 `akshare` / `adata` | ✅ | A 股代码/元数据双路线证据充分 |
| A8-D2 | §8 L200 | D2 `akshare` / `adata` | ✅ | `stock_zh_a_spot_em` + `adata` 行情接口都有直接证据 |
| A8-D3 | §8 L201 | D3 `akshare` / `adata` | ✅ | 历史 K 线 / 分时可证 |
| A8-D4 | §8 L202 | D4 `akshare` / `adata` | ✅ | `akshare` 三表/摘要/指标更强；`adata` 作为补位可成立 |
| A8-D5 | §8 L203 | D5 `akshare` + 本地计算 / 公开接口组合 | ✅ | `China Stock Analysis` + `investool` 共同支撑 |
| A8-D6 | §8 L204 | D6 本地计算 / `stock-sdk` | ✅ | 技术指标按派生计算处理，证据与定义一致 |
| A8-D7 | §8 L205 | D7 `adata` / `akshare` | ✅ | `adata` 概念/行业/板块直接证据更强；`akshare` 可补位 |
| A8-D8 | §8 L206 | D8 `adata` / `akshare`(候选) | ✅ | `adata` 资金流强证据；`akshare` 包内也有资金流函数 |
| A8-D9 | §8 L207 | D9 `adata` / `thsdk` | ⚠️ | `adata` 强证据明确；`thsdk` 对北向/融资融券/龙虎榜全套无同强证据 |
| A8-D10 | §8 L208 | D10 `adata` / `akshare`(候选) | ✅ | `adata` 热度/情绪直接证据足；`akshare` 也有 hot_rank 系列 |
| A8-D11 | §8 L209 | D11 官方 Skills / `thsdk` | ⚠️ | `thsdk` 可证 news，但“公告/事件”全套不够直接 |
| A8-D12 | §8 L210 | D12 接口组合 / 官方 Skills | ✅ | `investool` + 官方服务层都能支撑 |
| A8-D14 | §8 L212 | D14 `thsdk` / `akshare`(候选) | ✅ | `thsdk` 盘中增强证据足；`akshare` 候选写法可接受 |
| A8-D15 | §8 L213 | D15 自研报告层 / `China Stock Analysis` | 🧭 | 输出层决策；参考实现证据充分 |
| A8-D16 | §8 L214 | D16 `akshare`(候选) / `thsdk` | ⚠️ | 两边都有事件/公司行为零散证据，但当前行把范围揉得过满 |

### 2.3 §9 港股矩阵（15 条）

| ID | 位置 | 当前条目 | 结论 | 简述 |
|---|---|---|---|---|
| HK-D1 | §9 L223 | D1 `efinance` / `stock-sdk` | ✅ | `efinance` HK market type + `stock-sdk` HK code list/quotes 均可证 |
| HK-D2 | §9 L224 | D2 `efinance` / `thsdk` | ✅ | `efinance` 港股实时行情与 `thsdk` 终端行情都可证 |
| HK-D3 | §9 L225 | D3 `efinance` / `stock-sdk` | ✅ | 历史 K 线证据充分 |
| HK-D4 | §9 L226 | D4 `yfinance` / 官方 Skills | ⚠️ | `yfinance` 库能力可见，但港股 ticker 基本面今日未直接实取证 |
| HK-D5 | §9 L227 | D5 `yfinance` / 官方 Skills | ⚠️ | 估值/比率能力方向对，但港股硬主选证据仍偏薄 |
| HK-D6 | §9 L228 | D6 本地计算 / `stock-sdk` | ✅ | 定义与工具能力一致 |
| HK-D7 | §9 L229 | D7 `akshare` | ✅ | wheel 直接出现 `stock_hk_famous_spot_em`、行业/估值对比函数 |
| HK-D8 | §9 L230 | D8 `akshare` | ✅ | `stock_hsgt_fund_flow_summary_em`、`stock_hsgt_fund_min_em` 直接支撑 |
| HK-D9 | §9 L231 | D9 `akshare` | ✅ | 港股通成份股、南向持股、机构统计函数都已在包内直接找到 |
| HK-D10 | §9 L232 | D10 `akshare` | ✅ | 港股人气榜、历史趋势、实时变动函数直接存在 |
| HK-D11 | §9 L233 | D11 官方 Skills / `thsdk` | ⚠️ | 股票侧资讯服务可证；港股事件流粒度仍偏服务化、未公开写透 |
| HK-D12 | §9 L234 | D12 官方 Skills / `yfinance` | ⚠️ | 两边都有能力线索，但都不足以支撑“硬冻结主选”口吻 |
| HK-D14 | §9 L236 | D14 `thsdk` / `stock-sdk` | ✅ | 增强层保留合理，证据也够 |
| HK-D15 | §9 L237 | D15 自研报告层 | 🧭 | 输出层决策，不是 data provider 断言 |
| HK-D16 | §9 L238 | D16 `yfinance`(候选) | ⚠️ | `dividends/splits/calendar` 方法存在，但港股公司行为当日未直接实取证 |

### 2.4 §10 美股矩阵（14 条）

| ID | 位置 | 当前条目 | 结论 | 简述 |
|---|---|---|---|---|
| US-D1 | §10 L247 | D1 `yfinance` / `yahoo-finance2` | ✅ | 双 Yahoo 路线元数据可证 |
| US-D2 | §10 L248 | D2 `yfinance` / `yahoo-finance2` | ✅ | 实时/快照能力方向充分 |
| US-D3 | §10 L249 | D3 `yfinance` / `stock-sdk` | ✅ | 历史 K 线 / 分时能力明确 |
| US-D4 | §10 L250 | D4 `yfinance` / `yahoo-finance2` | ✅ | fundamentals / issuer info 证据充分 |
| US-D5 | §10 L251 | D5 `yfinance` / `yahoo-finance2` | ✅ | 估值 / 财务比率证据充分 |
| US-D6 | §10 L252 | D6 本地计算 / `stock-sdk` | ✅ | 定义合理 |
| US-D7 | §10 L253 | D7 `yfinance` / `yahoo-finance2` | ✅ | sector / industry 组件直接可见 |
| US-D10 | §10 L256 | D10 Finnhub API + Adanos | ✅ | OpenStock 明确就是这套组合 |
| US-D11 | §10 L257 | D11 `yfinance` / 官方 Skills | ✅ | `yfinance` news 能力直接可见 |
| US-D12 | §10 L258 | D12 `yfinance` / `yahoo-finance2` | ✅ | earnings / recommendations 证据充分 |
| US-D13 | §10 L259 | D13 Finnhub API + Adanos | ✅ | 社交 / 新闻情绪主路径证据明确 |
| US-D14 | §10 L260 | D14 `thsdk` / `stock-sdk` | ✅ | 增强层工具能力直接可见 |
| US-D15 | §10 L261 | D15 自研报告层 / `US Stock Analysis` | 🧭 | 输出层决策；参考实现证据充分 |
| US-D16 | §10 L262 | D16 `yfinance` / `yahoo-finance2` | ✅ | dividends / splits / calendar 证据充分 |

### 2.5 §11 大宗商品期货矩阵（9 条）

| ID | 位置 | 当前条目 | 结论 | 简述 |
|---|---|---|---|---|
| FUT-D1 | §11 L271 | D1 `thsdk` / `efinance` | ✅ | futures market data + futures data 双路线可证 |
| FUT-D2 | §11 L272 | D2 `thsdk` / `efinance` | ✅ | 盘口 / 实时 / 期货行情支撑充分 |
| FUT-D3 | §11 L273 | D3 `thsdk` / `efinance` | ✅ | 历史 K 线 / 分时可证 |
| FUT-D6 | §11 L276 | D6 本地计算 / `stock-sdk` | ✅ | 定义合理 |
| FUT-D11 | §11 L281 | D11 `thsdk` | ⚠️ | 可证 news，但“期货新闻/公告/事件主路径”写法偏满 |
| FUT-D14 | §11 L284 | D14 `thsdk` / `stock-sdk` | ✅ | 深度 / Tick / 竞价等增强层证据足 |
| FUT-D15 | §11 L285 | D15 自研报告层 | 🧭 | 输出层决策，不是 provider 断言 |
| FUT-D16 | §11 L286 | D16 `thsdk` / `stock-sdk` | ⚠️ | 目前更像“部分制度/基础信息候选”，不足以写成完整合约元数据主选 |
| FUT-D17 | §11 L287 | D17 `stock-sdk` | ⚠️ | 库存类能力直接可证；“交割等”写法偏满 |

---

## 3. 证据不足 / 需改写的正向断言（逐条给出位置 + 当前写法 + 证据状态 + 建议改法）

> 这里只列需要改写的条目。未列出的，按上节摘要视为当前写法可接受。

### 3.1 技术栈总表与总述层

| ID | 位置 | 当前写法 | 证据状态 | 建议改法 |
|---|---|---|---|---|
| S6-01 | §6 L142 | ``akshare``：`A股最强；期货/商品为候选；D1-D6、D11、D16、D17候选` | A 股强证据明确；但“最强”是比较判断，且 D11/D16/D17 在总表里一次性铺满，超出当前直接证据粒度 | 改成：`A股强主候选；港股/期货/商品能力需按维度单独冻结，暂不在总表一次性铺满 D11/D16/D17` |
| S6-04 | §6 L145 | ``yfinance``：`美股 / 全球 ticker / 港股 ticker 候选；D1-D5、D7、D11、D12、D16` | 美股线证据充分；但港股 ticker 今日未直接实取证，且 HK D12/D16 强度不足 | 改成：`美股 / 全球 ticker 主候选；港股 ticker 仅候选，HK D12/D16 待实测补证` |
| S6-05 | §6 L146 | ``thsdk``：`A股 / 港股 / 美股 / 期货 / 外汇 | D2、D3、D11、D14、D16` | D2/D3/D11/D14 充分；D16 的“事件与制度元数据”表述太宽，尤其放到期货侧时证据不够细 | 改成：`D2、D3、D11、D14 直接可证；D16 仅保留 corporate_action / 部分制度元数据候选` |
| S6-09 | §6 L150 | `东方财富官方 OpenClaw Skills | A股 / 港股 / 美股 | D11、D12` | 股票侧服务能力没问题；但公开材料对港/美股公告/研报粒度没有逐项写透 | 改成：`股票侧 D11/D12 服务层候选；A股证据最强，港/美股按服务补位理解，不宜写成库级硬覆盖` |
| N6-01 | §6.1 L155-L157 | `akshare 本轮必须重新进入主栈`；`A股能力最实` | 方向成立，但“必须”“最实”都带决策/比较色彩，不是直接事实 | 改成：`基于已核项目源与包级证据，akshare 应恢复为 A 股主候选之一；多市场/商品维度仍需按维度冻结` |
| N6-02 | §6.1 L167-L170 | ``stock-sdk`` 与 ``yahoo-finance2`` 是“公开证据最硬”的补充路线 | 两者都是强补充候选，但“最硬”是排名判断，当前没有显式 benchmark | 改成：`都是公开证据较强的补充路线` |

### 3.2 A 股矩阵

| ID | 位置 | 当前写法 | 证据状态 | 建议改法 |
|---|---|---|---|---|
| A8-D9 | §8 L207 | `D9 主选 adata；备选 thsdk`，并把 D9 定义成 `交易席位 / 北向 / 融资融券 / 龙虎榜` 整包 | `adata` 足够；`thsdk` 直接证据主要是 big order / depth / wencai / news，没有同强证据证明它已覆盖北向/融资融券/龙虎榜全套 | 改成：`主选 adata；备选 thsdk（仅终端增强候选，不等于已覆盖北向/融资融券/龙虎榜全套）` |
| A8-D11 | §8 L209 | `D11 主选 东方财富官方 Skills；备选 thsdk` | `thsdk` 直接可证的是 news；“公告 / 事件”全套并未同强证成 | 改成：`备选 thsdk（偏 news / 终端资讯补位）` |
| A8-D16 | §8 L214 | `D16 主选 akshare（候选）；备选 thsdk`，说明中混写 `分红/财报日历等` | `akshare` 有分红/披露/业绩类零散函数；`thsdk` 有 corporate_action；但目前不足以把整条 D16 写成平滑完整主/备选 | 改成：`akshare（分红/披露/业绩类候选）；thsdk（corporate_action 补位）`，避免把 D16 当成已闭环的一整条 |

### 3.3 港股矩阵

| ID | 位置 | 当前写法 | 证据状态 | 建议改法 |
|---|---|---|---|---|
| HK-D4 | §9 L226 | `D4 主选 yfinance；备选 东方财富官方 OpenClaw Skills` | `yfinance` 库能力面存在，但本次对 `0700.HK` 的当日请求遭 429，未能把港股 issuer / fundamentals 做到当日实取证；官方 Skills 也未在公开文档里细到 HK issuer info 字段级 | 改成：`主选 yfinance（候选）；备选 东方财富官方 OpenClaw Skills（服务补位）` |
| HK-D5 | §9 L227 | `D5 主选 yfinance；备选 东方财富官方 OpenClaw Skills` | 方向可理解，但“硬主选”证据不足；更稳的是“候选” | 改成：`主选 yfinance（候选）；备选 东方财富官方 OpenClaw Skills（服务补位）` |
| HK-D11 | §9 L233 | `D11 主选 东方财富官方 OpenClaw Skills；备选 thsdk` | 服务层可以保留；但 `thsdk` 更像 news/终端资讯，不应被读成完整港股公告/事件链路 | 改成：`主选 东方财富官方 OpenClaw Skills（服务层）；备选 thsdk（news 补位）` |
| HK-D12 | §9 L234 | `D12 主选 东方财富官方 OpenClaw Skills；备选 yfinance` | 两边都不是“港股研报/评级/盈利预测”那种非常硬的库级直接证据；目前更像服务/候选并存 | 改成：`主选 东方财富官方 OpenClaw Skills（候选）；备选 yfinance（候选）` |
| HK-D16 | §9 L238 | `D16 主选 yfinance（候选）` | 候选方向可接受；但说明里最好明确“待实测港股公司行为覆盖” | 改成：`主选 yfinance（候选，待实测港股 company actions / calendar 覆盖）` |

### 3.4 商品期货矩阵

| ID | 位置 | 当前写法 | 证据状态 | 建议改法 |
|---|---|---|---|---|
| FUT-D11 | §11 L281 | `D11 主选 thsdk`，说明为 `现阶段先由终端型 Python SDK 承接` | `thsdk` 的 news 是直接可证，但“商品期货新闻 / 公告 / 事件主路径”未被直接分市场证成 | 改成：`主选 thsdk（通用 news 候选）`，或进一步降级为“阶段一不冻结” |
| FUT-D16 | §11 L286 | `D16 主选 thsdk；备选 stock-sdk`，说明含 `合约规格、换月、交割等` | `thsdk` 直接可证的是 future market query + corporate_action；`stock-sdk` 可证的是交易日历 / 库存，不足以支撑“合约规格、换月、交割全套” | 改成：`主选 thsdk（部分合约基础信息候选）；备选 stock-sdk（交易日历 / 库存类补位）` |
| FUT-D17 | §11 L287 | `D17 主选 stock-sdk`，说明为 `库存/交割等商品专项更明确地出现在 stock-sdk 路线` | `stock-sdk` 对库存类证据非常硬；但“交割等”没有同等直接证据 | 改成：`库存类商品专项更明确地出现在 stock-sdk 路线；交割/换月仍待补证` |

### 3.5 最终总结层（派生性支持断言）

| ID | 位置 | 当前写法 | 证据状态 | 建议改法 |
|---|---|---|---|---|
| N13-01 | §13.1-§13.3 L323-L336 | `A股主 Python 库... / 跨市场 Python fallback... / 服务依赖冻结...` | 这些句子本质上是**冻结决策**，不是公开事实本身；其中部分上游行又是 `⚠️` 状态 | 改成在标题或句首加：`基于上表的冻结决策（非纯事实复述）`，避免被读成“证据已经完全证明只能这样选” |

---

## 4. 我认为当前最值得立刻修的地方（按优先级）

### P1：必须先修

1. **港股 D4 / D5 / D12 / D16**
   - 核心问题：`yfinance` 被写成了过硬的主选，但今天没有把 HK ticker 实取证做实。
   - 风险：后续实现者会误以为港股 fundamentals / valuation / ratings / company actions 已经被 Yahoo 路线实锤。

2. **商品期货 D16**
   - 核心问题：把 `合约规格、换月、交割` 一股脑写给 `thsdk` / `stock-sdk`，超出当前直接证据。
   - 风险：后续实现会把制度元数据闭环当成已冻结事实。

3. **A 股 D9 的 `thsdk` 备选口径**
   - 核心问题：`thsdk` 终端增强能力强，但没有直接证据支撑它是北向/融资融券/龙虎榜的整包备选。

### P2：建议同步修

4. **§6 总表里 `akshare` / `yfinance` / `thsdk` / 官方 Skills 的总表铺法**
   - 总表的好处是概览，但现在四行都有“比局部矩阵写得更满”的问题。
   - 建议：总表只保留最稳能力，剩余维度交给矩阵逐行冻结。

5. **§13 最终冻结结论的语气**
   - 建议明确标注为“冻结决策”，而不是“证据事实”。

---

## 5. 可直接给 PRD 作者的简短结论

如果只给一句话：

> **这版 PRD 的主方向是对的，真正要修的不是路线，而是把少数“写得过满”的条目降回证据能承受的力度；重点是港股 Yahoo 主选口径、A 股 D9 的 `thsdk` 备选口径，以及商品期货 D16/D17 的制度元数据写法。**

如果再补一句：

> **AkShare 在港股 D7-D10 上，这次反而比旧版想象得更有直接证据；真正证据偏薄的不是这里，而是把 Yahoo / THS / 官方服务层写成“某些港股与期货制度维度的硬主选”。**

---

## 6. 附：本次复核中最关键的“新发现”

1. **AkShare 港股侧证据比旧调研显得更硬**：
   - 不是只有“知名港股”样本；还直接看到了港股人气榜、历史趋势、实时变动、南向资金分时、南向持股、机构统计、港股分红派息、港股估值、港股盈利预测等函数。
   - 这意味着：**港股 D7-D10 写 `akshare` 是站得住的。**

2. **真正偏薄的是港股 Yahoo 主选口径**：
   - 库能力没问题，但“港股实际返回完整度”今天没有被直接做实。

3. **商品期货制度元数据仍没被做实**：
   - `thsdk` 更像通用 future market query + 终端增强；
   - `stock-sdk` 更像库存类商品专项；
   - 把“换月/交割/合约规格”一口气写满，证据仍然不够。
