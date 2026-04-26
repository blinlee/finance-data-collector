# 2026-04-24 V3 Phase 0 Audit Summary

- Date: 2026-04-24
- Project: `finance-data-collector`
- Doc type: Phase 0 audit control sheet / dimension-by-dimension review pack
- Status: fixed audit pack ready for evidence fill-in during Task 2 / Task 3
- Authority chain:
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
  - `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`

---

## 1. 这份文档解决什么问题

它不是执行结果汇总，而是 **Phase 0 的固定审计收口板**。

它先把 17 维和共享层按冻结口径排好：

- 当前周期是 retain-and-rebuild、delete-and-rebuild，还是 delete-only；
- 每个维度真正要检查的是哪些字段族；
- 哪些行为属于假完成；
- 哪些 runtime / test 伴随面必须一起改。

后续 Task 2 / Task 3 只是在这份板子上补证据、写结论，不再临场发明审计口径。

---

## 2. 当前周期处置总览

### 2.1 retain-and-rebuild

- D7
- D10
- D12
- D16
- D17

### 2.2 delete-and-rebuild

- D1
- D2
- D3
- D4
- D5
- D6
- D8
- D9
- D13
- D14
- D15

### 2.3 delete-only in this cycle

- D11

---

## 3. 17 维审计总表

| 维度 | 冻结语义 / 主形态 | 当前周期处置 | 字段族验收门 | 反造假检查 | 伴随改写范围 |
|---|---|---|---|---|---|
| D1 实时行情 / 快照 | 即时交易状态；JSON 主 | delete-and-rebuild | `quote` 单值快照、`order_book` 轻量盘口、`trading_status/meta` 时间与停复牌语义都要分别验；不得只验一个 `last_price` | 禁止把旧快照缓存冒充当前值；禁止本地拼五档盘口；禁止用推断状态代替 provider 明示状态 | `dimensions/d1_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D1 维度测试、e2e truth 测试 |
| D2 历史 K 线 / 分时 | 时间序列价格窗口；JSON 主 | delete-and-rebuild | `recent_bars` 窗口元数据、`recent_bars.bars[]` 日线字段、`intraday_window` 分时字段必须分开验；窗口频率/复权配置要诚实标注 | 禁止拿单日快照补历史窗口；禁止把本地重采样伪装成 provider 原生分钟线；禁止把旧日线样本当当前窗口 | `dimensions/d2_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D2 维度测试、e2e truth 测试 |
| D3 基本面 / 发行人信息 | 主体画像与核心财务轮廓；JSON 主 | delete-and-rebuild | `issuer_profile`、`core_financials`、`reporting_meta` 三族分别验；公司资料、财务数据、披露元数据不能混成一个“基础信息块” | 禁止用网页文案拼公司画像而不留来源；禁止把过期财报当最新期；禁止把本地映射字段伪装成 provider 原始字段 | `dimensions/d3_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D3 维度测试 |
| D4 估值 / 财务比率 | 估值、盈利、成长、现金流质量；JSON 主 | delete-and-rebuild | `valuation`、`profitability`、`growth`、`cashflow_quality` 四族分别验；估值口径与财务口径要分开写清报告期 | 禁止用单一路由假装覆盖全部比率；禁止把本地计算比率伪装成 provider 直出；禁止混淆 TTM / 静态 / 报告期口径 | `dimensions/d4_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D4 维度测试 |
| D5 行业 / 板块 / 概念 | 行业、板块、概念归属；JSON 主 | delete-and-rebuild | `industry`、`boards.memberships`、`comparative context` 需要分族验；分类体系、层级、主板块选择逻辑要单独证明 | 禁止把行业/概念/题材混成一个列表；禁止用本地优先级规则冒充 provider 原始归属；禁止丢掉 classification family | `dimensions/d5_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、D5 维度测试 |
| D6 资金流 | 个股与板块资金流；JSON 主 | delete-and-rebuild | `security_flow`、`sector_flow`、`large-order split` / `window meta` 分开验；窗口名是治理元数据，不等于 provider 字段 | 禁止只保留总净流入却宣称覆盖主力/超大/大/中/小单；禁止把本地合并 total 伪装成直出列；禁止拿单日值冒充多窗口 | `dimensions/d6_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、D6 维度测试 |
| D7 市场结构类 | 结构性参与者 / 制度信号；JSON 主 | retain-and-rebuild | `northbound`、`southbound`、`margin`、`dragon_tiger`、`shareholder_changes`、`pledge`、`seat_or_structure_meta` 七族分别验；保留责任，不保留旧骨架 | 禁止用资格推断替代成份股/持仓证明；禁止拿普通资金流伪装成结构信号；禁止把公告整理字段伪装成 provider 原始列 | `dimensions/d7_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、`tests/dimensions/test_d7_*`、`tests/providers/test_runtime_routes.py` |
| D8 市场情绪 / 热度 | 热度与市场广度；JSON 主 | delete-and-rebuild | `heat_rank`、`market_breadth`、`breadth governance meta` 分开验；个股热度、板块热度、广度统计不能互相代打 | 禁止把新闻情绪当市场广度；禁止把单个榜单截图结果写成全市场 breadth；禁止伪造 limit-up / new-high 统计 | `dimensions/d8_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、D8 维度测试 |
| D9 新闻 / 公告 / 事件 | 目标相关正式信息流；Markdown 主 / digest-first | delete-and-rebuild | `entries[]`、`source_breakdown`、`coverage / digest meta` 三族分别验；Markdown 主文必须保留主腿 | 禁止用 sidecar JSON 代替 digest 主文；禁止把模型概述冒充原始事件摘要；禁止失去 `event_time` / `evidence` 回链 | `dimensions/d9_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、digest 维度测试、e2e truth 测试 |
| D10 研报 / 评级 / 盈利预测 | 机构研究与预测；Markdown 主 / digest-first | retain-and-rebuild | `entries[]`、`forecast fields`、`revision / digest summary` 分开验；研究条目、目标价、EPS 预测和修正信号不能混写 | 禁止把新闻稿当研报；禁止把本地评分伪装成机构评级；禁止只保留标题列表却宣称已覆盖预测字段 | `dimensions/d10_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D10 维度测试、route truth 测试 |
| D11 社交 / 新闻情绪 | 社交讨论与情绪 digest；Markdown 主 / digest-first | delete-only | 本周期只验删除边界：runtime、CLI、tests、provider vocabulary 中是否仍暴露 D11；未来字段族保留为 `entries[]`、`source_breakdown`、`top_topics` | 禁止借“先保留壳子”继续留 runtime 分支；禁止把 D11 混进 D9/D16；禁止继续产生看似 live 的舆情 digest | `dimensions/d11_*` 删除面、`runtime/orchestrator.py`、`runtime/explain.py`、`cli.py`、相关 tests |
| D12 事件与制度元数据 | 公司行动、披露日历、交易制度；JSON 主 | retain-and-rebuild | `actions / buybacks / share_unlocks`、`earnings_calendar`、`trading_rules` 三族分别验；制度元数据不能变成杂项桶 | 禁止把普通新闻塞进 D12；禁止把适用性判断伪装成 provider 原始字段；禁止把历史行动漏掉状态/日期语义 | `dimensions/d12_*`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、`runtime/explain.py`、D12 维度测试 |
| D13 商品专项 | 当前 A 股 phase-1 仅保留适用性上下文；JSON 主 | delete-and-rebuild | 仅验 `applicability_context`：`applicable`、`reason`、`expected_asset_types[]`、`current_target_asset_type`；不允许假装已有商品实体 payload | 禁止输出空壳商品数据集；禁止把“不适用”写成“缺失待补”；禁止让 D13 从 contract 中消失 | `dimensions/d13_*`、`dimensions/__init__.py`、`runtime/orchestrator.py`、D13 维度测试 |
| D14 市场内部指数 / 基准 / regime | 市场内部 benchmark 与风格观察；JSON 主 | delete-and-rebuild | `broad_market_benchmarks`、`style_benchmarks`、`internal_regime_observation` 三族分别验；breadth 原始 schema 不得重新并回 D14 | 禁止用 D17 全球板代替 D14；禁止把本地 regime 标签伪装成 provider 字段；禁止把 registry 常量写成 live 行情 | `dimensions/d14_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D14 维度测试 |
| D15 可转债联动 | 映射存在时的条件维度；JSON 主 | delete-and-rebuild | `mapping`、`convertible_snapshot`、`premium_metrics`、`linkage_summary` 四族分别验；先验适用性，再验 payload | 禁止在无映射时输出空对象冒充 partial；禁止把正股数据回填成转债快照；禁止伪造 premium 指标 | `dimensions/d15_*`、`providers/ah_public.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D15 维度测试 |
| D16 外部宏观 / 地缘 / 政策冲击 | 外部解释层；Markdown 主 / digest-first | retain-and-rebuild | `entries[]`、`source_breakdown`、`derived_metrics / section_coverage` 三族分别验；Markdown 主文与 sidecar 索引边界必须明确 | 禁止用 sidecar 抢主 artifact；禁止把 search hit 标题拼成宏观 digest；禁止把 holiday / policy / explainer coverage 伪装成 full | `dimensions/d16_*`、`providers/jin10.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、D16 truth 测试 |
| D17 全球联动 / factor board | 全球 cross-asset 板；JSON 主 | retain-and-rebuild | `equity_indices`、`index_futures`、`volatility`、`fx`、`rates`、`commodities`、`etf_flows / relative_value_factors / derived_metrics`、`honesty layer` 八族分别验 | 禁止只拿 spot 值却宣称完成窗口字段；禁止把 gated provider 洗成 available；禁止丢失 `block_coverage` / `unresolved_items` / `provider_governance` | `dimensions/d17_*`、`providers/global_regime.py`、`runtime/live_fetch.py`、`runtime/orchestrator.py`、`runtime/rule_packet.py`、D17 truth 测试 |

---

## 4. 共享层 Phase 0 审计面

| 共享面 | Phase 0 要回答的问题 | 默认动作 |
|---|---|---|
| `src/finance_data_collector/providers/` | 默认 provider 栈、治理策略、gated provider 是否和冻结口径一致 | 不一致即列入 companion rewrite |
| `runtime/live_fetch.py` | 是否仍存在 fixture / pseudo-live / fallback 冒充真数据 | 一经发现，优先删而不是补丁修修补补 |
| `runtime/orchestrator.py` | 是否把污染 contract 制度化；artifact locator 是否指向正确主产物 | 有漂移就进入重写名单 |
| `runtime/explain.py` / `runtime/handoff.py` | partial / missing / gated 是否能被看见 | 洗平真相即进入重写名单 |
| `runtime/shared_snapshot.py` / `runtime/rule_packet.py` / `models/*` | 合约字段、最小 identity、provenance 是否被保留 | 旧兼容壳常驻则进入重写名单 |
| `cli.py` | 用户看到的维度范围、状态文案、D11 排除是否正确 | 错误范围提示视为共享层污染 |
| `tests/dimensions` / `tests/runtime` / `tests/providers` / `tests/e2e` / `tests/cli` | 测试是否仍在给旧 contract 背书 | 不可信测试先删再重建 |

---

## 5. Phase 0 预期产出

审计完成时，这份文档应能支持四类正式结论：

1. retainable assets list
2. retain-and-rebuild assets list
3. direct deletion list
4. mandatory companion rewrite list

同时必须补齐：

- 每个维度的冻结字段族证据入口；
- 每个维度的反造假检查结果；
- 每个维度对 runtime / tests 的伴随改写要求；
- D11 删除边界的完整 inventory。
