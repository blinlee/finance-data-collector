# A/H PRD 冻结口径 vs Worktree 实际实现审计

**本次审计基于 worktree `fix/600519-v2-issue-fix`，不是 root tree。**

## 审计范围与方法

- 对照文档：`docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- 审计范围：只审 A 股 / H 股，覆盖 D1-D17
- 代码基准：只看当前 worktree 源码，重点核查
  - `src/finance_data_collector/runtime/live_fetch.py`
  - `src/finance_data_collector/runtime/orchestrator.py`
  - `src/finance_data_collector/dimensions/`
  - `src/finance_data_collector/providers/`
  - 相关 tests / 历史 audit 文档仅作辅助校验，不当作默认实现
- 判定规则
  - `match`：当前默认 live path 与 PRD 冻结主选基本一致
  - `partial`：命中主栈的一部分，或只实现了主栈中的核心子腿
  - `drift`：当前默认 live path 已切到其他 provider family
  - `not_implemented`：当前 worktree 没有默认 live path；只有 deferred route、gated route、空实现，或被硬编码成 `not_applicable`
- 特别约束
  - 不把候选代码、历史文档、tests stub 写成当前默认实现
  - 对于 deferred / gated 维度，优先记录“实际未实现”，并在备注里指出 route plan 指向的 provider family

## A 股总表

| 维度编号 | 维度名称 | PRD 冻结主选技术栈 | PRD 冻结备选技术栈 | worktree 实际默认接线 / 实际正在用 | 是否匹配 | 关键证据 | 简短备注 |
|---|---|---|---|---|---|---|---|
| D1 | 实时行情 / 快照 | `akshare` | `adata` | `eastmoney_public` 主腿，`tencent_quote` 回退 | `drift` | `src/finance_data_collector/providers/registry.py:192-201`; `src/finance_data_collector/runtime/live_fetch.py:1855-1869,1913-1940,2027`; `src/finance_data_collector/runtime/orchestrator.py:1421-1431` | A/H 实时行情已统一切到东财/腾讯公开路由。 |
| D2 | 历史 K 线 / 分时 | `akshare` | `adata` | `tencent_quote` K 线 | `drift` | `src/finance_data_collector/providers/registry.py:192-201`; `src/finance_data_collector/runtime/live_fetch.py:1867-1870,1763-1797,1993-1995,2028`; `src/finance_data_collector/runtime/orchestrator.py:1432-1443` | 实际历史窗完全来自腾讯 K 线。 |
| D3 | 基本面 / 发行人信息 | `akshare` | `mx-data` + `adata` | `eastmoney_public` basics | `drift` | `src/finance_data_collector/providers/registry.py:195`; `src/finance_data_collector/runtime/live_fetch.py:1942-1949,2029`; `src/finance_data_collector/runtime/orchestrator.py:1448-1462` | 现实现只保留行业 / 板块 / 上市日期等轻量字段。 |
| D4 | 估值 / 财务比率 | `akshare` | `mx-data` + 东财/亿牛/新浪/天天基金组合 | `eastmoney_public` 主腿，必要时补 `tencent_quote` 的 `pe/pb` | `drift` | `src/finance_data_collector/providers/registry.py:196`; `src/finance_data_collector/runtime/live_fetch.py:1951-1968,2030`; `src/finance_data_collector/runtime/orchestrator.py:1464-1473` | 实际是东财主腿 + 腾讯补值，不是 PRD 的 `akshare` 主栈。 |
| D5 | 行业 / 板块 / 概念 | `adata` | `akshare` + `mx-xuangu` | `eastmoney_public` | `drift` | `src/finance_data_collector/providers/registry.py:197`; `src/finance_data_collector/runtime/live_fetch.py:1970-1977,2031`; `src/finance_data_collector/runtime/orchestrator.py:1475-1484` | 仅保留行业 / board，`concepts` / `peers` 为空。 |
| D6 | 资金流 | `adata` | `akshare` + `mx-data` | 未实现；当前只剩 deferred `akshare` route/stub | `not_implemented` | `src/finance_data_collector/providers/registry.py:171-189,231-233`; `src/finance_data_collector/runtime/orchestrator.py:1486`; `src/finance_data_collector/dimensions/d6_fund_flow.py:17-22,46-118` | worktree 没把 live fetch 接到 D6；不能把 stub 当默认实现。 |
| D7 | 市场结构类 | `akshare` + `adata` | `mx-data` + `thsdk` | `akshare` | `partial` | `src/finance_data_collector/runtime/live_fetch.py:1552-1634`; `src/finance_data_collector/runtime/orchestrator.py:1488-1502` | A 股真实只跑了 `akshare` 一腿，缺 `adata` / `mx-data` / `thsdk`。 |
| D8 | 市场情绪 / 热度 | `adata` | `akshare` + `mx-data` | `eastmoney_public` 主腿，`tencent_quote` 回退 | `drift` | `src/finance_data_collector/providers/registry.py:198`; `src/finance_data_collector/runtime/live_fetch.py:1979-1991,2033`; `src/finance_data_collector/runtime/orchestrator.py:1504-1514` | 当前更像成交热度代理，不是 `adata` 情绪主骨架。 |
| D9 | 新闻 / 公告 / 事件 | `mx-search` | `mx-data` + `thsdk` | 未实现；`orchestrator` 固定喂空 `_representative_d9_entries()` | `not_implemented` | `src/finance_data_collector/runtime/orchestrator.py:1352-1353,1516-1523`; `src/finance_data_collector/providers/registry.py:171-189,231-233`; `tests/providers/test_runtime_routes.py:82-105` | 当前没有默认 live 新闻链路；route plan 退回 `akshare`，但并未执行。 |
| D10 | 研报 / 评级 / 预测 | `mx-search` + 东财/亿牛/新浪/天天基金组合 | `mx-data` | `akshare` `stock_research_report_em` / Eastmoney Data Center | `drift` | `src/finance_data_collector/runtime/live_fetch.py:713-751,1897-1903,2036-2038`; `src/finance_data_collector/runtime/orchestrator.py:1525-1540`; `tests/providers/test_runtime_routes.py:22-33` | A 股真实已接 `akshare` 东财研报，不是 `mx-search`。 |
| D11 | 社交 / 新闻情绪 | `自建爬虫聚合` | `mx-search` + `D9` 事件链接 | 由 D10 的 `akshare` 研报条目派生的 topic-first sentiment | `drift` | `src/finance_data_collector/runtime/orchestrator.py:1542-1560`; `src/finance_data_collector/dimensions/d11_sentiment_digest.py:314-387,459-470` | 现实现是 analyst-research proxy，不是 crawler/social 路线。 |
| D12 | 事件与制度元数据 | `akshare` | `mx-search` + `thsdk` | `akshare` | `match` | `src/finance_data_collector/runtime/live_fetch.py:1637-1680`; `src/finance_data_collector/runtime/orchestrator.py:1562-1583` | corporate actions + earnings calendar 已按 `akshare` 落地。 |
| D13 | 商品专项 | `无` | `无` | `not_applicable` | `match` | `src/finance_data_collector/runtime/orchestrator.py:872-893,1585` | A/H runtime 明确把 D13 排除在当前范围外。 |
| D14 | 内部指数 / 基准 / 市场宽度 | `akshare` | `mx-data` + `efinance` | `tencent_quote` benchmark / breadth proxy | `drift` | `src/finance_data_collector/providers/registry.py:199`; `src/finance_data_collector/runtime/live_fetch.py:1872-1882,1997-2014,2034`; `src/finance_data_collector/runtime/orchestrator.py:1587-1598` | A/H benchmark 主线都在腾讯，不在 `akshare`。 |
| D15 | 可转债联动 | `akshare` | `mx-data` + `efinance` | 未实现；convertible mapping 只查空的 `_REPRESENTATIVE_CONVERTIBLE_MAPPINGS` | `not_implemented` | `src/finance_data_collector/runtime/orchestrator.py:192-209,1600-1606`; `src/finance_data_collector/dimensions/d15_convertible_linkage.py:45-100` | 当前默认会落成 `not_applicable`，没有 provider-backed 主路径。 |
| D16 | 外部冲击解释层 | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）` | `mx-search` + `web 搜索 / 媒体抓取` | `jin10_public_macro` 单源 | `partial` | `src/finance_data_collector/providers/registry.py:15-26,200`; `src/finance_data_collector/runtime/live_fetch.py:2209-2349,2801-2844`; `src/finance_data_collector/dimensions/d16_external_context.py:223-287` | 命中了 Jin10 主腿，但未见多源自建聚合层。 |
| D17 | 全球因子板 | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 ETF + local derived layer）` | `FinanceDataReader` + `efinance` + `stock-sdk` | `yfinance` + `fred` + `akshare` + `jin10_etf_flows` + `local_derived` | `match` | `src/finance_data_collector/providers/registry.py:201`; `src/finance_data_collector/runtime/live_fetch.py:2801-2844`; `src/finance_data_collector/providers/global_regime.py:490-553` | 当前 D17 与 PRD 主栈基本一致。 |

## H 股总表

| 维度编号 | 维度名称 | PRD 冻结主选技术栈 | PRD 冻结备选技术栈 | worktree 实际默认接线 / 实际正在用 | 是否匹配 | 关键证据 | 简短备注 |
|---|---|---|---|---|---|---|---|
| D1 | 实时行情 / 快照 | `efinance` | `mx-data`（候选） + `thsdk` | `eastmoney_public` 主腿，`tencent_quote` 回退 | `drift` | `src/finance_data_collector/providers/registry.py:192-201`; `src/finance_data_collector/runtime/live_fetch.py:1683-1700,1855-1869,1913-1940,2027`; `src/finance_data_collector/runtime/orchestrator.py:1421-1431` | 港股实时接线与 A 股共用东财/腾讯公开链路。 |
| D2 | 历史 K 线 / 分时 | `efinance` | `stock-sdk` | `tencent_quote` K 线 | `drift` | `src/finance_data_collector/providers/registry.py:192-201`; `src/finance_data_collector/runtime/live_fetch.py:1763-1797,1867-1870,1993-1995,2028`; `src/finance_data_collector/runtime/orchestrator.py:1432-1443` | 真实历史窗只走腾讯。 |
| D3 | 基本面 / 发行人信息 | `yfinance`（候选） | `mx-data`（候选） | `eastmoney_public` basics | `drift` | `src/finance_data_collector/providers/registry.py:195`; `src/finance_data_collector/runtime/live_fetch.py:1942-1949,2029`; `src/finance_data_collector/runtime/orchestrator.py:1448-1462` | worktree 没有 `yfinance` / `mx-data` 的港股 D3 主线。 |
| D4 | 估值 / 财务比率 | `yfinance`（候选） | `mx-data`（候选） | `eastmoney_public` 主腿，必要时补 `tencent_quote` | `drift` | `src/finance_data_collector/providers/registry.py:196`; `src/finance_data_collector/runtime/live_fetch.py:1951-1968,2030`; `src/finance_data_collector/runtime/orchestrator.py:1464-1473` | 港股估值同样落在东财/腾讯，不是 Yahoo 路线。 |
| D5 | 行业 / 板块 / 概念 | `akshare` | `mx-xuangu`（候选） | `eastmoney_public` | `drift` | `src/finance_data_collector/providers/registry.py:197`; `src/finance_data_collector/runtime/live_fetch.py:1970-1977,2031`; `src/finance_data_collector/runtime/orchestrator.py:1475-1484` | 仅有轻量行业/board 信息。 |
| D6 | 资金流 | `akshare` | `无` | 未实现；HK route 被治理层改成 gated `jin10_etf_flows`，默认不执行 | `not_implemented` | `src/finance_data_collector/providers/registry.py:204-215,226-233`; `src/finance_data_collector/runtime/orchestrator.py:1486`; `src/finance_data_collector/dimensions/d6_fund_flow.py:83-118`; `tests/providers/test_runtime_routes.py:57-66` | 当前既不是 `akshare` live path，也不是正式启用的港股资金流。 |
| D7 | 市场结构类 | `akshare` | `无` | 未实现；非 A 股目标被直接判为 `not_applicable` | `not_implemented` | `src/finance_data_collector/dimensions/d7_market_structure.py:51-87`; `src/finance_data_collector/runtime/orchestrator.py:1488-1502` | PRD 里的港股通制度维度尚未落地。 |
| D8 | 市场情绪 / 热度 | `akshare` | `mx-data`（候选） | `eastmoney_public` 主腿，`tencent_quote` 回退 | `drift` | `src/finance_data_collector/providers/registry.py:198`; `src/finance_data_collector/runtime/live_fetch.py:1979-1991,2033`; `src/finance_data_collector/runtime/orchestrator.py:1504-1514` | 仍是成交/换手代理，不是 PRD 中的港股情绪栈。 |
| D9 | 新闻 / 公告 / 事件 | `mx-search` | `thsdk` | 未实现；`orchestrator` 固定喂空 `_representative_d9_entries()` | `not_implemented` | `src/finance_data_collector/runtime/orchestrator.py:1352-1353,1516-1523`; `src/finance_data_collector/providers/registry.py:171-189,231-233`; `tests/providers/test_runtime_routes.py:82-105` | 当前没有港股默认新闻抓取链路。 |
| D10 | 研报 / 评级 / 预测 | `mx-search`（候选） | `yfinance`（候选） | 未实现；只有 A 股会注入真实 `research_entries` | `not_implemented` | `src/finance_data_collector/runtime/orchestrator.py:1525-1540`; `src/finance_data_collector/dimensions/d10_research_digest.py:82-149`; `src/finance_data_collector/providers/registry.py:171-189,231-233` | 港股 D10 目前只会产出空 digest / deferred route。 |
| D11 | 社交 / 新闻情绪 | `自建爬虫聚合` | `mx-search` + `D9` 事件链接 | 未实现；只有 A 股才会从 D10 研报派生 D11 | `not_implemented` | `src/finance_data_collector/runtime/orchestrator.py:1542-1560`; `src/finance_data_collector/dimensions/d11_sentiment_digest.py:314-387`; `tests/providers/test_runtime_routes.py:82-105` | 港股没有 crawler，也没有 topic-first 上游输入。 |
| D12 | 事件与制度元数据 | `yfinance`（候选） | `mx-search`（候选） | 未实现；只有 A 股走 `fetch_a_share_d12_runtime_payload()` | `not_implemented` | `src/finance_data_collector/runtime/orchestrator.py:1562-1583`; `src/finance_data_collector/providers/registry.py:171-189,231-233` | 港股 D12 当前没有默认 provider-backed live path。 |
| D13 | 商品专项 | `无` | `无` | `not_applicable` | `match` | `src/finance_data_collector/runtime/orchestrator.py:872-893,1585` | 与 PRD 一致，不适用。 |
| D14 | 内部指数 / 基准 / 市场宽度 | `yfinance` | `akshare` + `mx-data`（候选） | `tencent_quote` benchmark / relative strength | `drift` | `src/finance_data_collector/providers/registry.py:199`; `src/finance_data_collector/runtime/live_fetch.py:1708-1713,1872-1882,1997-2014,2034`; `src/finance_data_collector/runtime/orchestrator.py:1587-1598` | 港股内部 benchmark 以腾讯恒指链路为准。 |
| D15 | 可转债联动 | `无` | `无` | 未实现；港股被硬编码为 `not_applicable` | `not_implemented` | `src/finance_data_collector/dimensions/d15_convertible_linkage.py:45-91`; `src/finance_data_collector/runtime/orchestrator.py:1600-1606` | PRD 是“阶段一不冻结”，worktree 则直接按不适用处理。 |
| D16 | 外部冲击解释层 | `自建外部宏观事件聚合层（Jin10 public-only + 多源搜索）` | `mx-search` + `web 搜索 / 媒体抓取` | `jin10_public_macro` 单源 | `partial` | `src/finance_data_collector/providers/registry.py:15-26,200`; `src/finance_data_collector/runtime/live_fetch.py:2209-2349,2801-2844`; `src/finance_data_collector/dimensions/d16_external_context.py:223-287` | 港股同样只落了 Jin10 单源解释层。 |
| D17 | 全球因子板 | `自建全球 regime / factor 聚合层（yfinance + FRED + akshare + Jin10 ETF + local derived layer）` | `FinanceDataReader` + `stock-sdk` + `thsdk`（候选） | `yfinance` + `fred` + `akshare` + `jin10_etf_flows` + `local_derived` | `match` | `src/finance_data_collector/providers/registry.py:201`; `src/finance_data_collector/runtime/live_fetch.py:2801-2844`; `src/finance_data_collector/providers/global_regime.py:490-553` | D17 是当前 A/H 里最贴近 PRD 冻结主栈的部分。 |

## 关键发现

1. A/H 的 D1-D5、D8、D14 已经整体从 PRD 冻结的 `akshare / adata / efinance / yfinance` 口径，转成了 `eastmoney_public + tencent_quote` 的 A/H 公共公开路由。
2. A 股 D10 已经有真实 live path，但并不是 PRD 的 `mx-search` 组合，而是 `akshare.stock_research_report_em` 抽到的 Eastmoney Data Center 个股研报。
3. A 股 D11 不是“自建爬虫聚合”，而是基于 D10 研报条目二次派生的 topic-first sentiment proxy。
4. A/H 的 D9 普遍未实现。`orchestrator` 直接喂空 `_representative_d9_entries()`，因此不能把 registry 中的 `akshare` deferred route 写成“当前默认实现”。
5. A 股 D6、D15 与 H 股 D6、D7、D9-D12、D15 大多处于 deferred / gated / hard-coded `not_applicable` 状态，说明这些维度离 PRD 冻结主栈还有明显缺口。
6. D16 只命中了 Jin10 public-only 主腿；PRD 要求的“自建多源外部宏观聚合层”在当前 worktree 中并未形成默认实现。
7. D17 是目前对 PRD 最忠实的维度：`yfinance + FRED + akshare + Jin10 ETF + local_derived` 已经在 runtime 真正接通，并被 `global_regime` provider family 消费。

## 结论与建议

- 结论：**worktree 当前实现整体不遵守 A/H PRD 冻结主栈。**
- 更准确地说：
  - A 股只有 `D12`、`D13`、`D17` 可判 `match`，`D7` 仅 `partial`
  - H 股只有 `D13`、`D17` 可判 `match`，`D16` 仅 `partial`
  - 其余大部分维度不是 `drift`，就是 `not_implemented`
- 建议
  - 先明确是否接受 `eastmoney_public + tencent_quote` 作为 A/H 新主栈；如果接受，应先回写 PRD 冻结口径
  - 若 PRD 仍坚持原冻结主栈，则 D1-D5、D8、D14 属于系统性 drift，需要按维度回迁或重写 provider governance
  - D9、D6、D15 和 H 股的 D7-D12 不应再以“已支持”对外表述，当前更准确的标签是 deferred / gated / not implemented
