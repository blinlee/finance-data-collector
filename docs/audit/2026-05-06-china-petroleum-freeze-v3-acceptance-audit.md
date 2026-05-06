# 2026-05-06 China Petroleum Freeze V3 Acceptance Audit

- 项目：`finance-data-collector`
- 冻结基线：`docs/finance-data-collector-final-freeze-V3.md`
- 审计对象：**中国石油**（A 股常用代码 `601857`，规范化结果 `SH601857` / `canonical_id=equity.cn.601857`）
- 审计范围：`D1 D2 D3 D4 D5 D6 D7 D8 D9 D10 D12 D14 D15 D16 D17`（按要求排除 `D11`、`D13`）
- 审计方式：实际运行维度模块、检查落盘 artifact、联网复核 provider 数据、不采信仓库内既有审计结论

---

## 总结论

**结论：FAIL**

不建议按 Freeze V3 对中国石油 A 股链路验收通过。

核心原因不是“有几个小缺口”，而是：

1. **整包 acceptance run 未能稳定完成**：完整 run 未生成 `artifact_index.json`、`shared_snapshot.json`、`rule_packet`，只停在半成品目录。
2. **多维度仍是实质性 partial / fail**：`D2/D5/D6/D7/D8/D15/D17` 都存在字段缺失、冻结路由偏离、语义错误或 honesty state 冲突。
3. **新鲜度与真实性存在维度级不一致**：有些维度数据本身是真实的，但不是按冻结路由拿到；有些维度虽然落盘成功，但用的是陈旧锚点或缺块状态。
4. **条件维度语义没有守住**：`D15` 明明应诚实返回 `not_applicable`，却把 `runtime_state` 写成了 `source_gap`。

可视作通过或接近通过的只有：`D4`、`D10`、`D12`、`D14`；`D3`、`D9`、`D16` 只能算条件通过；其余关键维度不足以支持冻结验收。

---

## 逐维度矩阵

说明：
- `✓` = 基本通过
- `△` = 部分通过 / 有明显保留
- `✗` = 不通过

| 维度 | 字段完整性 | 冻结路由 | 语义 | 数据真实性 | 新鲜度 | 结论 |
|---|---|---|---|---|---|---|
| D1 | △ 主要快照字段齐，但依赖 fallback | ✗ 实际走 `eastmoney_public + tencent_quote`，偏离冻结 `akshare stock_bid_ask_em/spot` 主路由 | △ 数据值自洽，但主路由失效后靠 fallback 顶上 | △ 数值可信，且与当日估值/收盘价自洽；但独立 `akshare` spot 复核当场连接失败 | ✓ `trade_date=2026-05-06` | **条件通过** |
| D2 | ✗ `intraday_window` 整块缺失 | ✓ 仍是 `akshare` 路由 | ✗ 冻结要求日线+分时；当前只有 `recent_bars` | △ 日线真实；分时探针也出现连接失败，说明至少是未稳定收口 | △ 日线新鲜；分时缺失 | **FAIL** |
| D3 | ✗ 缺 `latest_report_disclosure_date`、`audited` 等冻结字段 | △ 主体路由基本对，但 `reporting_meta` 没交齐 | ✓ 公司画像、Q1 财务核心语义正确 | ✓ 直接联网复核公司名称、上市日、官网、经营范围与 artifact 一致 | ✓ `report_period=2026-03-31`、`source_statement_date=2026-04-30` | **条件通过** |
| D4 | ✓ 核心估值/盈利/成长/现金流字段齐 | ✓ 与冻结路由一致（`stock_value_em` + 财务指标 + MX 股息率） | ✓ 语义正确 | ✓ 直接联网复核 `总市值/流通市值/PE(TTM)/PB/PS` 与 artifact 一致 | ✓ `数据日期=2026-05-06` | **PASS** |
| D5 | ✗ `concepts.memberships=[]`，缺概念层 | △ 行业/板块路由在跑，但概念路由没收口 | ✗ `industry.level3_name` 被写成 `流通市值(元)(2026.05.06)`，明显语义错位 | △ 行业主归属真实，但语义污染严重 | ✓ `as_of_date=2026-05-06` | **FAIL** |
| D6 | ✗ 缺 `sector_flow`；独立维度 run 超时 | △ 个股资金流跑通，行业资金流路由 runtime failed | ✗ `D6` 作为完整资金流维度未交齐 | △ `security_flow/major_order_flow` 是真实数据；但 `sector_flow` 缺失 | ✓ `as_of_date=2026-05-06` | **FAIL** |
| D7 | △ 大部分块有值，但 `northbound` 仍是 partial | ✗ `northbound` 实际落在 `mx_data + top_holder_anchor` / `eastmoney_direct`，偏离冻结 AKShare 主链 | ✗ 新的独立 run 仍写明 `sync_partial_block:northbound`；且与较早 full-run 的 `available` 冲突 | △ `margin/pledge/shareholder_changes` 真实；`northbound` 用 4/30 披露锚点，不是当前日真值 | △ `northbound disclosure_date=2026-04-30`，不是 5/6 | **FAIL** |
| D8 | ✗ `heat_rank` 整块缺失 | △ `market_breadth` 走了 Eastmoney direct + AKShare supplement，但热度主块未恢复 | ✗ 只能算 breadth，不够称为完整 market heat | △ 广度数据真实 | ✓ 同会话生成 | **FAIL** |
| D9 | △ 条目齐，但摘要质量参差 | ✓ 与冻结 `mx-search + web/media` 基本一致 | △ 第一条摘要直接塞进大段 HTML/年报原文，不像 digest；但事件索引真实 | ✓ 证据链接和来源真实可回链 | △ coverage window 截止 `2026-04-30`，距审计时点 6 天 | **条件通过** |
| D10 | ✓ 条目、评级、EPS、coverage window 基本齐 | ✓ 符合冻结 `mx-search + public-combo` / Eastmoney 个股研报语义 | ✓ 语义正确 | ✓ PDF evidence refs 可回链，机构/评级/日期真实 | ✓ 最新研报到 `2026-04-30` | **PASS** |
| D12 | ✓ 公司行动/财报日历/交易规则齐 | ✓ 与冻结路由一致 | ✓ 语义正确 | ✓ 分红、披露日历、融资融券规则都能联网对上 | ✓ 最新披露 `2026-04-30`，交易规则观测 `2026-05-06` | **PASS** |
| D14 | ✓ 宽基/风格/regime 字段齐 | ✓ 符合本地 registry + provider adapter 冻结口径 | ✓ 语义正确 | ✓ 直接复核 `沪深300` 等指数值与 artifact 一致 | ✓ `2026-05-06` | **PASS** |
| D15 | ✗ 条件维度 honesty state 冲突 | △ 映射查询跑了，但产物对条件语义处理错 | ✗ `coverage_status=not_applicable` 同时 `runtime_state=source_gap`，违反冻结纪律 | ✓ 直接联网复核 `bond_zh_cov_info_ths`、`bond_cov_stock_issue_cninfo` 都对 601857 零命中，说明“无映射”是真实事实 | N/A | **FAIL** |
| D16 | △ sidecar 可用，但 enrich 仍 pending | ✓ 符合冻结 `Jin10 public-only + multi-search` | △ 主体语义可用，但 region/tagging 较粗，且 `jin10_jiedu` 仍 pending | ✓ 条目来自 Jin10 calendar/event/xnews，证据引用可回链 | ✓ 3 日窗口直达审计时点 | **条件通过** |
| D17 | ✗ `fx` 仍 partial，`etf_flows` 仍 `source_gap` | △ 部分符合冻结路由；`yfinance` 主路失败，回退到 `fred/akshare` | ✗ 商品块数值/单位解释仍可疑，全球板仍不是完整可信板 | △ `SP500`、`US10Y` 已直接用 FRED 复核一致；但 FX/commodities 仍不足以判整体可信 | ✓ 已验证的 `SP500`/`US10Y` 新鲜；整体仍 partial | **FAIL** |

---


## 面向修复执行的字段级问题清单（只列未通过项）

> 本节是对上面逐维度矩阵的**重组织版本**，目标不是重复结论，而是给下游执行 AI 一份不容易脑补跑偏的修复清单。
>
> 规则：
> - **只写有问题的字段 / block / contract 点**
> - 不再重复已通过字段
> - 每条固定写清：**冻结设计 / 业务语义 / 冻结路由 / 当前实现 / 问题判定**
> - 本节优先级高于泛化表述；下游修复时应优先对照这里，而不是自己从 PASS/FAIL 表格里猜

### D1 实时行情 / 快照

#### D1-01 `trading_status.halt_reason`
- **冻结设计**：停牌原因字段；非停牌标的允许为空，但字段本身必须存在且语义闭环。
- **业务语义**：当标的不可交易时，下游要能区分“闭市 / 停牌 / 其他异常”。
- **冻结路由**：`stock_tfp_em(date)` 停牌原因字段，本地规则收口。
- **当前实现**：审计显示该字段缺失；当前 D1 更多由 `eastmoney_public + tencent_quote` fallback 顶出快照。
- **问题判定**：**缺字段**。导致下游无法知道“不可交易”的具体原因。

#### D1-02 `trading_status.tradable`
- **冻结设计**：不是 provider 直出字段，而是“交易日历 + 停牌名单 + 行情快照”本地规则合成结果。
- **业务语义**：`tradable=false` 必须能解释为哪种不可交易，不能把“闭市”和“停牌/异常”混成一个布尔结论。
- **冻结路由**：交易日历 + `stock_tfp_em(date)` + `stock_bid_ask_em(symbol)` 本地规则判定。
- **当前实现**：数值层面可用，但主路由未按冻结主链稳定命中，更多由 fallback 快照支撑。
- **问题判定**：**语义风险 / 路由偏移**。

#### D1-03 D1 主快照路由整体
- **冻结设计**：D1 主快照以 `akshare` 快照链为主。
- **业务语义**：这是“标准实时快照”，不是“兜底拼接快照”。
- **冻结路由**：`stock_bid_ask_em(symbol)` 或 `stock_zh_a_spot_em()`。
- **当前实现**：审计记录为 `eastmoney_public + tencent_quote` 顶上，`akshare` 主路由当场连接失败。
- **问题判定**：**路由不符**。fallback 可用 ≠ 冻结主路由通过。

### D2 价格窗口 / 分时

#### D2-01 `intraday_window`
- **冻结设计**：D2 必须同时交付“最近日线窗口 + 当日分时窗口”。
- **业务语义**：下游既要看最近几天走势，也要看当日盘中分时，不允许只有日线。
- **冻结路由**：`stock_zh_a_hist_min_em(symbol, period="1")`。
- **当前实现**：`intraday_window` 整块缺失，仅剩 `recent_bars`。
- **问题判定**：**缺 block**。

#### D2-02 `intraday_window.bars[]`
- **冻结设计**：至少包括 `timestamp/open/high/low/close/volume_shares/turnover_amount`。
- **业务语义**：这是盘中走势的基础，不允许空壳 `intraday_window={}` 或缺关键量额字段。
- **冻结路由**：同上，来自 1 分钟线。
- **当前实现**：未生成，因为 `intraday_window` 本体缺失。
- **问题判定**：**整组缺失**。

#### D2-03 D2 维度完成态
- **冻结设计**：D2 不是“有日线就算完成”，而是“日线 + 分时”共同构成价格窗口。
- **业务语义**：只有日线，只能算半成品，不能称为完整价格时间序列视图。
- **冻结路由**：日线 `stock_zh_a_hist` + 分时 `stock_zh_a_hist_min_em`。
- **当前实现**：日线真实、分时缺失。
- **问题判定**：**维度未达冻结下限**。

### D3 基本面 / 公司画像

#### D3-01 `latest_report_disclosure_date`
- **冻结设计**：应显式给出最近财报/财务信息对应的披露日期。
- **业务语义**：下游需要知道“这份基本面基于哪次正式披露”。
- **冻结路由**：对应 D3 reporting meta 收口。
- **当前实现**：审计明确缺失。
- **问题判定**：**缺字段**。

#### D3-02 `audited`
- **冻结设计**：需要标识财务口径是否审计。
- **业务语义**：下游需要区分正式审计数与未审计快报/季报语义。
- **冻结路由**：冻结矩阵已写死。
- **当前实现**：审计明确缺失。
- **问题判定**：**缺字段**。

#### D3-03 `reporting_meta` 整体
- **冻结设计**：不仅要给公司画像和核心财务，还要把 reporting meta 交齐。
- **业务语义**：让下游知道“这些数来自哪个报告期、何时披露、审计状态如何”。
- **冻结路由**：D3 reporting meta 对应冻结矩阵。
- **当前实现**：主体画像和 Q1 财务有，但 meta 没交齐。
- **问题判定**：**meta 不完整**。

### D5 行业 / 板块 / 概念

#### D5-01 `industry.level3_name`
- **冻结设计**：应为三级行业名称。
- **业务语义**：这是行业归属字段，不是任意抓到什么字符串都能塞进去。
- **冻结路由**：冻结矩阵约定的行业归属链。
- **当前实现**：被写成 `流通市值(元)(2026.05.06)`。
- **问题判定**：**明确语义错填**。属于“列名/指标名串位污染业务字段”。

#### D5-02 `concepts.memberships[]`
- **冻结设计**：概念层需要产出概念成员归属，不是空数组糊弄过去。
- **业务语义**：下游要知道这只股票挂了哪些概念主题。
- **冻结路由**：冻结矩阵约定的概念/板块 membership 路由。
- **当前实现**：`concepts.memberships=[]`。
- **问题判定**：**缺 block 内容 / 概念链未收口**。

#### D5-03 概念层整体
- **冻结设计**：D5 不是只有行业主归属，还包含概念层。
- **业务语义**：行业和概念是两个层级，不能因为行业对了就假装 D5 完成。
- **冻结路由**：行业链 + 概念链共同构成 D5。
- **当前实现**：行业主归属还在，但概念层空。
- **问题判定**：**维度未完整交付**。

### D6 资金流

#### D6-01 `sector_flow`
- **冻结设计**：D6 应同时覆盖个股资金流和板块/行业资金流。
- **业务语义**：不能只告诉下游“个股有资金”，还要告诉它“板块有没有共振”。
- **冻结路由**：冻结矩阵里的 sector flow 路由。
- **当前实现**：`security_flow/major_order_flow` 有，但 `sector_flow` 缺失；独立 run 超时。
- **问题判定**：**缺 block**。

#### D6-02 D6 完整性
- **冻结设计**：D6 是完整资金流维度，不是“个股资金流子集”。
- **业务语义**：没有 sector flow，就不能支撑板块联动判断。
- **冻结路由**：个股腿 + 板块腿都要交。
- **当前实现**：只交出个股腿。
- **问题判定**：**维度不完整**。

### D7 市场结构

#### D7-01 `northbound` block
- **冻结设计**：北向资金块应按冻结 AKShare 主链交付，至少在语义上应是当前可解释的北向持仓/变动信息。
- **业务语义**：这是结构性参与者行为信号，不允许用旧锚点伪装成“当前北向真值”。
- **冻结路由**：冻结设计主链为 AKShare 北向相关路由。
- **当前实现**：较新的独立 run 仍是 `partial`，并落到 `mx_data + top_holder_anchor` / `eastmoney_direct` 组合。
- **问题判定**：**路由不符 + 结果 partial**。

#### D7-02 `northbound disclosure_date`
- **冻结设计**：需要足够新，至少要诚实表达当前观测日与披露锚点的关系。
- **业务语义**：旧披露锚点不等于当前资金真值。
- **冻结路由**：对应北向块字段链。
- **当前实现**：`disclosure_date=2026-04-30`，审计时点为 2026-05-06。
- **问题判定**：**新鲜度不足**。

#### D7-03 D7 一致性
- **冻结设计**：同一维度不同 run 不应出现“早前 available、较新 run partial”且无清晰解释。
- **业务语义**：下游需要稳定 truth，不接受“这次好像有、下次又没了”还没人解释。
- **冻结路由**：全维度运行一致性要求。
- **当前实现**：审计明确指出新旧 run 在 D7 northbound 上冲突。
- **问题判定**：**运行真相不稳定 / honesty 不一致**。

### D8 市场热度

#### D8-01 `heat_rank` block
- **冻结设计**：D8 不是只有市场广度，还要有热度主块。
- **业务语义**：breadth ≠ heat。涨跌家数、涨停池只是广度，不等于标的/板块热度。
- **冻结路由**：冻结矩阵里的 heat rank 主块路由。
- **当前实现**：`heat_rank` 整块缺失。
- **问题判定**：**缺 block**。

#### D8-02 D8 维度定义
- **冻结设计**：D8 是 market heat，不是单纯 market breadth。
- **业务语义**：如果只剩 breadth，这维不能叫“热度维度”。
- **冻结路由**：heat 主块 + breadth 补充共同成立。
- **当前实现**：只有 breadth 还在。
- **问题判定**：**维度语义未达冻结定义**。

### D9 新闻摘要

#### D9-01 `digest` / 摘要质量
- **冻结设计**：D9 是 digest-first；不是把原文/HTML 大段塞进摘要字段。
- **业务语义**：下游要的是“可消费新闻摘要”，不是半原文 dump。
- **冻结路由**：`mx-search + web/media` 新闻摘要链。
- **当前实现**：第一条摘要直接塞进大段 HTML / 年报原文，不像 digest。
- **问题判定**：**摘要语义不合格**。

#### D9-02 `coverage_window`
- **冻结设计**：新闻覆盖窗口要对审计/运行时点足够新。
- **业务语义**：旧窗口不能假装“近期新闻已覆盖”。
- **冻结路由**：D9 覆盖窗口字段。
- **当前实现**：截止 `2026-04-30`，距离审计时点 6 天。
- **问题判定**：**新鲜度偏弱**。

### D15 可转债联动（条件维度）

#### D15-01 `coverage_status`
- **冻结设计**：如果标的没有可转债映射，应明确落成 `not_applicable`。
- **业务语义**：这是“本来就不适用”，不是“系统没拿到数据”。
- **冻结路由**：映射查询链 + 条件语义收口。
- **当前实现**：`coverage_status=not_applicable`。
- **问题判定**：单看这个字段本身没错，但**必须与 runtime honesty 一致**。

#### D15-02 `runtime_state`
- **冻结设计**：当 D15 因“无映射”不适用时，不应再给 `source_gap` 这种数据源缺失语义。
- **业务语义**：`not_applicable` 和 `source_gap` 互斥。
- **冻结路由**：本地 contract 收口，不是 provider 直出。
- **当前实现**：同时给出 `runtime_state=source_gap`。
- **问题判定**：**条件维度 contract 冲突**。

#### D15-03 D15 honesty
- **冻结设计**：下游必须能明确区分：
  1. 真无转债映射
  2. 有映射但抓取失败
- **业务语义**：这是业务判断分叉点，绝不能混。
- **冻结路由**：映射探测 + applicability contract。
- **当前实现**：联网复核证明确实“无映射”，但 artifact 又带 `source_gap`。
- **问题判定**：**honesty 失败**。

### D16 外部宏观 / 政策 / 地缘解释层

#### D16-01 `jin10_jiedu` / enrich 状态
- **冻结设计**：D16 主体要可用，增强解释层如果 pending，必须诚实暴露。
- **业务语义**：pending 可以接受，但不能伪装为 fully enriched。
- **冻结路由**：`Jin10 public-only + multi-search`。
- **当前实现**：主体可用，但 `jin10_jiedu` enrich 仍 pending。
- **问题判定**：**增强链未闭环**。

#### D16-02 tagging / region 粒度
- **冻结设计**：解释层标签应足以支撑下游分类消费。
- **业务语义**：不能只有粗标签，导致下游解释能力不足。
- **冻结路由**：D16 sidecar/runtime enrich。
- **当前实现**：审计认为 region/tagging 偏粗。
- **问题判定**：**语义粒度不足**。

### D17 全球联动 / global regime / factor board

#### D17-01 `fx`
- **冻结设计**：全球板中的外汇块应完整可用，而不是 partial。
- **业务语义**：不能拿残缺 FX 视图支撑整体全球联动判断。
- **冻结路由**：冻结矩阵中的外汇链（含 DXY / broad USD proxy 纪律）。
- **当前实现**：`fx` 仍 partial。
- **问题判定**：**block 不完整**。

#### D17-02 `etf_flows`
- **冻结设计**：全球板应覆盖 ETF flows。
- **业务语义**：这是 global risk appetite /资金迁移的重要腿，不允许长期 `source_gap` 还算完成。
- **冻结路由**：冻结矩阵中的 ETF flow 路由。
- **当前实现**：`etf_flows` 仍 `source_gap`。
- **问题判定**：**缺关键腿**。

#### D17-03 商品块整体可信度
- **冻结设计**：商品 / 利率 / 股指 / 美元等共同构成全球板。
- **业务语义**：单位、数值解释必须稳定可信。
- **冻结路由**：冻结矩阵中的 global regime 各 provider 路由。
- **当前实现**：审计认为 commodity block 的数值/单位解释仍可疑。
- **问题判定**：**语义可信度不足**。

#### D17-04 D17 整体完成态
- **冻结设计**：D17 是完整可信的全球 cross-asset 联动板。
- **业务语义**：不能只因为 `SP500/US10Y` 两条对了，就宣称 D17 完成。
- **冻结路由**：各 block 全量成立。
- **当前实现**：`SP500/US10Y` 已能复核一致，但 FX / ETF / commodity 仍不足。
- **问题判定**：**整维度仍 partial / fail**。

## 关键实跑命令

```bash
# 1) 目标解析
./scripts/fdc resolve 601857

# 2) 整包 acceptance run（用于检查完整 bundle 是否能稳定生成）
./scripts/fdc run 601857 \
  --out tmp/2026-05-06-china-petroleum-freeze-v3-audit/artifacts \
  --packet --packet-master-id acceptance.audit

# 3) 逐维度独立运行（D1-D3）
for DIM in D1 D2 D3; do
  ./scripts/fdc run 601857 \
    --out tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-runs/$DIM \
    --dimension "$DIM"
done

# 4) 逐维度独立运行（D4-D8，带超时）
for DIM in D4 D5 D6 D7 D8; do
  timeout --preserve-status 240 ./scripts/fdc run 601857 \
    --out tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-batch-1/$DIM \
    --dimension "$DIM"
done

# 5) 逐维度独立运行（D9-D17，带超时）
for DIM in D9 D10 D12 D14 D15 D16 D17; do
  timeout --preserve-status 300 ./scripts/fdc run 601857 \
    --out tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-batch-2/$DIM \
    --dimension "$DIM"
done
```

联网复核还额外直接调用了 `akshare`、`FRED CSV`、`Jin10`、`MX` 查询；关键结果已保存到：

- `tmp/2026-05-06-china-petroleum-freeze-v3-audit/direct-live-checks.json`

---

## 关键证据路径

### 1) 整包 run 未完成
- `tmp/2026-05-06-china-petroleum-freeze-v3-audit/artifacts/runs/run_cn_equity_601857_20260506T113845718085Z_8f0b79ac/`
- 该目录只有：`request.json` + `dimensions/D1..D11`，**缺 `artifact_index.json` / `shared_snapshot.json` / `rule_packet/*.json`**

### 2) 关键维度 artifact
- D2：`tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-runs/D2/runs/run_cn_equity_601857_20260506T114017075732Z_9a825a37/dimensions/D2_price_window.json`
- D5：`tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-batch-1/D5/runs/run_cn_equity_601857_20260506T114216624401Z_e7646d01/dimensions/D5_industry_board_concept.json`
- D6：`tmp/2026-05-06-china-petroleum-freeze-v3-audit/artifacts/runs/run_cn_equity_601857_20260506T113845718085Z_8f0b79ac/dimensions/D6_fund_flow.json`
- D7：`tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-batch-1/D7/runs/run_cn_equity_601857_20260506T114858672348Z_d0cb2592/dimensions/D7_market_structure.json`
- D8：`tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-batch-1/D8/runs/run_cn_equity_601857_20260506T115217198560Z_47bf6608/dimensions/D8_market_heat.json`
- D15：`tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-batch-2/D15/runs/run_cn_equity_601857_20260506T114921520358Z_d60e5d25/dimensions/D15_convertible_bond_linkage.json`
- D17：`tmp/2026-05-06-china-petroleum-freeze-v3-audit/dim-batch-2/D17/runs/run_cn_equity_601857_20260506T115003382092Z_72255d98/dimensions/D17_global_regime_factor_board.json`

### 3) 独立联网复核
- `tmp/2026-05-06-china-petroleum-freeze-v3-audit/direct-live-checks.json`
  - 直接证据包含：
    - D3 公司资料复核成功
    - D4 最新 `stock_value_em` 复核成功
    - D15 两条可转债映射主表对 `601857` 都零命中
    - D17 `SP500` / `DGS10` 与 FRED 精确匹配
    - D2 分时探针、D1 spot 探针有连接失败记录，反映上游稳定性问题

---

## 关键问题与 blocker

### 1. 整包 acceptance run 不能稳定完成
- 完整 run 没生成 `artifact_index.json`、`shared_snapshot.json`、`rule_packet`。
- 这不是“少一个附属文件”，而是**交付层本身未闭环**。
- Freeze V3 明确把 handoff 产物视为正式验收对象，所以这条单独就足以卡住验收。

### 2. D2 缺 `intraday_window`，核心时间序列维度未达冻结下限
- `D2_price_window.json` 只有 `recent_bars`，`intraday_window={}`。
- 独立分时探针也记录到上游连接失败，说明这里不是简单漏渲染，而是**分时链路本身不稳**。

### 3. D5 存在明确语义错填
- `industry.level3_name` 被写成 `流通市值(元)(2026.05.06)`。
- 这已经不是“字段少一点”，而是**字段语义污染**，会直接误导下游把量纲标签当行业三级分类。
- 同时 `concepts.memberships=[]`，概念层仍未恢复。

### 4. D6 / D7 运行稳定性和 honesty 不一致
- D6 独立维度 run 直接超时，完整 run 里才勉强得到 `partial`；且 `sector_flow` 仍缺失。
- D7 更严重：**较新的独立 run 仍是 `partial`，northbound 只靠 4/30 披露锚点；而较早 full-run 同维度却写成 `available`。**
- 这说明同一代码、同一天、同 repo 下，维度 truth 会漂移，不能拿来做冻结验收。

### 5. D15 条件维度的 contract 没守住
- 中国石油当前确实没有权威可转债映射，这个事实本身没问题。
- 问题在于 artifact 同时写了：
  - `coverage_status = not_applicable`
  - `runtime_state = source_gap`
- Freeze V3 明确要求把 `not_applicable / missing / partial / source_gap` 分开，当前实现**把“不适用”写成了“抓取失败”**。

### 6. D8 热度维度只剩 breadth，不足以叫“market heat”
- `heat_rank` 整块缺失。
- 现在只有 `market_breadth`，更接近“涨跌停/广度快照”，不等于冻结定义里的目标热度 + 板块热度 + 搜索热度。

### 7. D17 仍不是完整可信的全球板
- 直接用 FRED 复核可确认 `SP500`、`US10Y` 两个锚点是真实的。
- 但 dimension 仍是 `partial`：`fx` 只到 partial，`etf_flows` 还是 `source_gap`，`yfinance` 主路失败。
- `commodities` 里 `Gold=4722.2`、`Silver=78.14` 等数值没有统一单位解释，仍有语义风险。

---

## 是否建议验收通过

**不建议。**

建议先至少完成下面 5 个修复，再重新做一次冻结验收：

1. 修好整包 run，补齐 `artifact_index/shared_snapshot/rule_packet`。
2. 修好 D2 分时链路，确保 `intraday_window` 稳定落盘。
3. 修好 D5 语义错填，并恢复 concept 层。
4. 修好 D6/D7 的稳定性与 northbound/sector_flow honesty，一次 run 内结果要可重复。
5. 修正 D15 条件维度 state 语义，把“无映射”明确落为 `not_applicable`，不要再混成 `source_gap`。
