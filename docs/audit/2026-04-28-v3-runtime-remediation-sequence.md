# finance-data-collector v3 runtime remediation sequence

- Date: 2026-04-28
- Scope: `D1 / D7 / D10 / D12 / D16 / D17` runtime 治理
- Depends on: `docs/audit/2026-04-28-v3-runtime-performance-route-audit.md`
- Contract source of truth: `docs/finance-data-collector-final-freeze-V3.md`

## Goal

按**最小返工、不中断字段合同、不砍功能**的原则，把当前 runtime 从“慢、炸、测不准、执行边界混乱”的状态，收敛到：

1. **先拆对执行边界**
2. **再统一执行入口，并补预算/测量让结果测得准**
3. **再把同步主链止血**
4. **最后补缓存、富化、上限治理**

## Final acceptance red lines

本轮最终验收，至少同时满足两条总红线：

1. **不该字段，不动功能**
   - 不删除任何已冻结字段
   - 不删除任何已承诺功能
   - 不把“移出同步主链”偷换成“功能下线”
   - 所有能力收缩都必须被证明只是执行路径重排，而不是合同缩减

2. **稳定性、速度大幅提升**
   - 关键慢链路必须相对当前基线出现明确、可复验的耗时下降
   - 高频 `JSONDecodeError` / `RemoteDisconnected` / rate limit 链路必须通过边界拆分、治理或缓存分层得到显著缓解
   - 单维度真值测试不得再被 full-run 级联拖垮

## Current measured baseline (must be preserved as comparison anchor)

以下秒数是当前待优化脚本/链路的**验收对照基线**；后续任何“优化完成”表述，都必须至少回链这组数字：

| Target path | Current measured runtime | Notes |
|---|---:|---|
| `fetch_d1_runtime_payload` | `38.91s` | D1 总链路基线 |
| `fetch_a_share_d7_runtime_payload` | `24.20s` | D7 总链路基线 |
| `fetch_a_share_d10_runtime_payload` | `34.61s` | D10 总链路基线 |
| `fetch_a_share_d12_runtime_payload` | `10.39s` | D12 总链路基线 |
| `_fetch_jin10_macro_bundle` | `62.22s` | D16 宏观链路基线 |
| `_fetch_jin10_etf_bundle` | `6.45s` | D17 ETF enrich 链路基线 |
| `_fetch_fred_bundle` | `2.65s` | D17 稳定核心链路参考 |
| `_fetch_yfinance_bundle` | `0.16s` | 低延迟但 rate-limited，不可直接视作稳定 |
| `_fetch_akshare_bundle` | `1.38s ~ 54.63s` | D17 AKShare 全局链路波动基线 |

## Acceptance measurement rule

后续验收时，必须至少报告：

- 当前实现 vs 上述基线的耗时对比
- 哪些链路进入了同步 / 缓存 / enrich 分层
- 哪些稳定性故障被消除、缓解，或被诚实降级表达
- 证明“字段/功能没丢”的测试或 artifact 证据

---

## Non-negotiable constraints

### Constraint A — 不砍任何已冻结字段 / 功能

本轮只允许做：
- 执行路径重排
- 同步 / 缓存 / 异步富化分层
- provider 治理
- 测试执行面拆分
- 稳定性与性能优化

**不允许**：
- 删除已冻结字段
- 删除已承诺功能
- 以“先提速”为由偷偷缩减输出合同
- 把“同步主链移出”偷换成“功能下线”

凡需迁出同步主链的能力，必须改成以下之一而不是删除：
- 带 `cache_age` / provenance 的缓存交付
- 带 `enrich_pending` 标记的富化待补交付
- async enrich pass
- honest `coverage_status` + 附加治理字段表达

### Constraint B — 优化前先查 central canonical reference

后续**所有** provider / route 优化，默认先回链：

- `docs/2026-04-21-ah-v2-frozen-techstack-reference-links.md`

若该总表已覆盖目标 provider / route，则以该表登记的 canonical reference 为准；若该表尚未覆盖，则必须：
1. 先补充对应 canonical reference
2. 将新增锚点随 PR / 文档一起登记
3. 再开始实现优化

这条规则适用于全部 in-scope provider / route，不只限于少数几个名字。

当前常见 canonical reference 仍包括但不限于：
- `akshare` → `https://akshare.akfamily.xyz/introduction.html`
- `yfinance` → `https://ranaroussi.github.io/yfinance/reference/index.html`
- `FRED API` → `https://fred.stlouisfed.org/docs/api/fred/`
- `mx-data / mx-search / mx-xuangu` → 本地 canonical skill（已登记在 central reference doc）
- `Jin10` → 已冻结 route family（已登记在 central reference doc）

要求：
- 先确认接口语义、返回粒度、适用场景、是否列表接口 / 单标的接口
- 再决定是否放同步、缓存还是异步层
- 文档 / PR / commit message 中应能回链到 central reference doc 或其补充登记项

### Constraint C — 以冻结合同为准，不得借优化改口径

性能优化后的产物仍需服从：
- `docs/finance-data-collector-final-freeze-V3.md`
- 对应 spec / plan
- 已冻结字段矩阵与维度边界

如果某条 route 无法在同步路径稳定满足字段合同，应通过：
- provider provenance
- `cache_age` / `fallback_used` / `enrich_pending` 等附加治理字段
- contract 允许的 `coverage_status`

来诚实表达，而不是删字段或改变字段定义。

---

## Phase 0 — 先修执行边界与执行入口

### Task 0.1 — 拆 D16 / D17 的共享故障域

**目标**
先把最核心的执行模型错位拆开，避免继续在共享故障域上做局部修补。

**动作**
- 将 `fetch_external_runtime_bundle()` 拆成至少两个正式边界：
  - `fetch_d16_fast_context(...)`
  - `fetch_d17_global_core(...)`
- 后续 enrich 单独挂载
- 禁止继续让 D16 / D17 共用一个同步故障域

**验收**
- D16 与 D17 可独立测量、独立退化、独立优化

### Task 0.2 — 统一执行入口与 worktree / import guard 用法

**目标**
把已有 guard 基础设施收口成统一执行纪律，而不是重复造系统。

**动作**
- 统一要求使用：`scripts/test` / `scripts/doctor` / `scripts/fdc`
- CI / perf / audit / smoke 入口全部打印 module path
- 禁止绕过 wrapper 直接裸跑 `python / pytest / fdc`

**验收**
- 不再出现“以为在 worktree，实际跑 root tree”
- perf / audit 证据都带路径证明

### Task 0.3 — 补 dimension-scoped 执行入口

**目标**
停止让单维度真值测试依赖 full `fdc run`。

**动作**
- 为 orchestrator 增加正式执行面，例如：
  - `run_collection(..., selected_dimensions=[...])`
  - 或等价 dimension-run harness
- 让 D1 / D16 / D17 可以按维度执行并保留正式 orchestration 语义

**验收**
- route truth / dimension truth 不再默认跑整轮 full collection
- e2e 可区分“单维度真值校验”与“full-run smoke”

---

## Phase 1 — 再定预算与测量，然后止血同步主链

### Task 1.1 — 明确 latency / stale / provider budget 目标

**目标**
在执行边界和入口理顺后，再把“优化完成”的判定标准定清楚。

**动作**
- 为 full `run_collection()` 定目标 latency budget
- 为 `D1 / D7 / D10 / D12 / D16 / D17` 分别定 budget
- 定义各类数据最大可接受 stale age
- 定义 provider 单轮预算与并发上限

**验收**
- 后续每次改造都能回答：快了没有、稳了没有、是否仍符合合同

### Task 1.2 — 补 route timing / outcome profiler

**目标**
把“感觉卡”变成结构化证据。

**动作**
- 记录：route / provider / elapsed_ms / outcome / error type
- 输出到 debug log 或 sidecar

**验收**
- 单次执行可直接看到每条 route 的耗时与失败形态

### Task 1.3 — D1 去掉同步重 fallback，但保留字段合同

**现状问题**
轻量 quote 失败后，同步路径掉到全市场 fallback。

**动作**
- 从同步主链移除全市场 fallback
- 保留 D1 原有字段合同：
  - 单标的快照优先
  - 失败时通过 contract-compatible `coverage_status` + 附加治理字段诚实表达
  - 必要富化转为异步或缓存补齐
- quote 做短缓存（30~60s）

**验收**
- D1 不再被全市场 fallback 拖到几十秒
- 字段不丢，只是来源状态更诚实

### Task 1.4 — D16 拆 fast path / enrich path，保留完整能力与交付形态

**现状问题**
Jin10 宏观链路现在是多日 + 多接口 + detail enrich 串行 fan-out。

**动作**
- 同步层保留轻量索引：calendar / event / 少量 flash / holiday
- `jiedu`、`xnews detail`、长摘要拼装移到 enrich path
- enrich 缺失不等于字段删除，只能表现为：
  - contract-compatible `coverage_status`
  - `enrich_pending`
  - 相关 provenance / cache 字段
- **执行边界可以拆，但 D16 对外交付合同不变：标准运行仍默认产出 Markdown 主 artifact + sidecar，只是其内容允许来自 cache / enrich / staged assembly**

**验收**
- D16 同步链显著降时
- 原有能力保留在缓存 / 异步富化层
- D16 标准运行仍保留 Markdown 主文 + sidecar 默认产出

### Task 1.5 — D17 改成稳定核心 + 分层富化，但保留 mandatory block structure

**现状问题**
D17 当前同步要求多 provider 聚合。

**动作**
- 同步主腿以稳定核心为先，但不得把 D17 长期退化成“只剩 rates 的简化壳”
- 按冻结 contract 保留 mandatory block structure，包括：
  - `equity_indices`
  - `index_futures`
  - `volatility`
  - `fx`
  - `rates`
  - `commodities`
  - `etf_flows`
  - `relative_value_factors`
  - `derived_metrics`
- 按 provider governance 显式标注：
  - 哪些 provider 是 `primary/default_enabled`
  - 哪些 provider 当前处于 `gated` / fallback / cached-enrich 等治理状态
- `optional enrich` 仅指执行层，不代表 mandatory block 可以消失
- `yfinance / akshare / jin10_etf` 可按 cache/enrich 分层实现，但 D17 block 和治理可见性必须保留

**验收**
- D17 主链稳定可跑
- 原有 block 通过 cache / enrich 继续存在
- D17 不因优化而丢失 mandatory block structure 或 provider governance 可见性

### Task 1.6 — provider 最小治理前置

**目标**
在做并行化之前，先补最小 provider governance 骨架。

**动作**
- per-provider concurrency cap
- single-flight / request coalescing
- short failure memory / breaker

**验收**
- 后续并行化不会直接把 public provider 压炸

---

## Phase 2 — 收 D7，并前移 artifact honesty

### Task 2.1 — D7 block 并行化 + 重块迁出同步主链

**前提**
Task 1.6 已完成最小 provider 治理。

**动作**
- D7 block fetch 并行化
- 将重块迁出同步主链：
  - `shareholder_changes`
  - `seat_or_structure_meta`
- 保留轻块同步优先：
  - `northbound`
  - `margin`
  - `dragon_tiger`
  - `pledge`（视稳定度）

**验收**
- D7 主链显著降时
- 原有 D7 字段 / block 不丢，只是变成同步 / 缓存 / enrich 分层

### Task 2.2 — 前移 artifact honesty / failure semantics

**目标**
不要等到最后才补状态语义。

**动作**
- `coverage_status` 只使用 contract 核心状态（回链 `docs/superpowers/contracts/2026-04-19-dimension-artifact-contract.md`），例如：
  - `available`
  - `not_applicable`
  - `source_gap`
  - `runtime_failed`
  - `requirement_gap`
- `cached / enrich_pending / cache_age / fallback_used / provider provenance` 作为附加治理字段，不与 `coverage_status` 混成同一层
- 如确需内部使用额外标签，必须先定义其到 contract core states 的映射，再落实现

**验收**
- 性能优化不会造成“结果更快但更不诚实”
- 状态语义与 contract 一致，附加治理字段不冒充 coverage state

---

## Phase 3 — D10 / D12 与统一缓存层

### Task 3.1 — D10 research digest 缓存化

**动作**
- D10 默认返回最近 digest snapshot
- 深研究路径按需深拉
- TTL 按语义定，不机械套表

**验收**
- D10 不再每轮同步现抓重研报链
- 原有 digest 能力保留

### Task 3.2 — D12 earnings calendar 日级缓存化

**动作**
- earnings calendar 做日级缓存
- actions / earnings 分开 freshness policy
- 减少 disclosure scan 成本

**验收**
- D12 成为第二梯队治理项，不再抢主链首波修复优先级

### Task 3.3 — 统一 TTL + stale-while-revalidate

**建议 TTL（初版）**
- quote: `30~60s`
- northbound / margin: `60~180s`
- research / shareholder / pledge / structure / earnings: `1d`
- Jin10 macro / ETF: `5~15min`

**验收**
- 各维度按语义缓存，不是按技术方便乱设 TTL

---

## Phase 4 — 更完整的 enrich / adapter 治理

### Task 4.1 — 评估是否需要独立 fast-path artifact / enrich artifact

**原则**
第一阶段先保证主链变快、状态变诚实；双产物模型属于后续增强，而不是首波止血前置项。

### Task 4.2 — provider adapter 隔离深化

**原则**
adapter isolation 值得做，但应放在第一波 runtime 止血之后。

---

## Suggested commit / task order

1. `refactor(runtime): split D16 and D17 external execution boundaries`
2. `chore(runtime): unify guarded execution entrypoints`
3. `feat(orchestrator): add dimension-scoped execution entry`
4. `chore(runtime): define runtime latency / stale / provider budgets`
5. `chore(runtime): add route timing profiler`
6. `refactor(d1): remove heavy sync fallback while preserving D1 contract via degrade/cache`
7. `feat(runtime): add minimal provider governance (cap/coalescing/failure memory)`
8. `refactor(d16): move detail enrich off sync path while preserving markdown+sidecar contract`
9. `refactor(d17): reduce sync provider set while preserving mandatory blocks and governance visibility`
10. `refactor(d7): parallelize blocks and move heavy structure paths off sync path`
11. `feat(runtime): surface cached / enrich_pending / provenance governance fields`
12. `refactor(d10): cache research digest snapshot`
13. `refactor(d12): cache earnings calendar and lighten disclosure scan`
14. `feat(runtime): evaluate richer async enrich artifact model`
15. `refactor(provider): deepen adapter isolation after runtime stabilizes`

---

## Decision rule

若某条 route 同时满足以下任意两项，默认**不得继续留在同步主链**，但也**不得直接删功能**：

- 依赖 unofficial public API / HTML 抓取
- 需要多日串行 / 多接口 fan-out
- 单次耗时 > 5s
- 经常出现 `JSONDecodeError` / `RemoteDisconnected` / rate limit
- 对“主结果成立”不是刚性必要条件

正确动作是迁到：
- cache layer
- enrich path
- optional provider path
- honest contract-compatible status + governance fields

而不是删除字段或收缩功能边界。

---

## Final note

这轮治理的关键词不是“砍功能”，而是：

> **在冻结合同不变的前提下，重排执行路径、补强稳定性、让同步主链只承担真正该同步的内容。**

先让 runtime 变诚实、变可测、变可控，再逐步把原有完整能力通过缓存 / 富化层稳定接回。