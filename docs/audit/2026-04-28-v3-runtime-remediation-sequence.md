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
4. **最后补富化、治理与执行上限控制**

## Final acceptance red lines

本轮最终验收，至少同时满足两条总红线：

1. **不该字段，不动功能**
   - 不删除任何已冻结字段
   - 不删除任何已承诺功能
   - 不把“移出同步主链”偷换成“功能下线”
   - 所有能力收缩都必须被证明只是执行路径重排，而不是合同缩减

2. **稳定性、速度大幅提升**
   - 关键慢链路必须相对当前基线出现明确、可复验的耗时下降
   - 高频 `JSONDecodeError` / `RemoteDisconnected` / rate limit 链路必须通过边界拆分、治理或执行链重排得到显著缓解
   - 单维度真值测试不得再被 full-run 级联拖垮

### Red-line interpretation (anti-cheating, binding)

上面两条不是抽象口号，以下解释具有**同等约束力**：

1. **只有“成功拿到该路径应拿的数据”时，耗时下降才算有效提速。**
   以下情况**不得**作为“性能优化完成”的正向证据：
   - provider `runtime_failed` 后的 fail-fast 返回；
   - `gated_before_enablement` / `not_attempted_yet` / `source_gap` 被包装成“更快”；
   - 仅靠 `local_derived` / placeholder / empty shell 维持结构外形。

2. **字段/功能不变按“能力等价”判定，不按 schema 外壳判定。**
   字段名还在、artifact 还生成、测试断言放宽，都**不能**单独证明功能没砍。
   必须证明：
   - live success path 仍能拿到原 contract 要求的核心数据；
   - degraded / enrich_pending 只是执行层重排，而不是能力消失；
   - enriched 结果的 provenance 与 pending 状态对下游透明。

3. **诚实降级是允许的，但诚实降级绝不等于通过性能验收。**
   `coverage_status` 的诚实表达是合同要求，不是优化完成证明。

4. **任何通过放宽 e2e / smoke 断言换来的“通过”，默认视为验收失败信号，除非对应 runtime 能力变化已被正式设计文档明确批准。**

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
- 哪些链路进入了同步 / enrich 分层
- 哪些稳定性故障被消除、缓解，或被诚实降级表达
- 证明“字段/功能没丢”的测试或 artifact 证据

### Mandatory measurement discipline

为防止“假快”与“假保功能”，验收测量必须同时满足以下要求：

1. **基线对比必须同层。**
   不允许把 provider 子路由、dimension assembly、full orchestration 三种不同粒度的时间混报成同一结论。
   后续测量必须至少拆成：
   - `route-level live fetch latency`
   - `dimension assembly latency`
   - `selected-dimension orchestration latency`
   - （如需要）`full run latency`

2. **性能样本必须区分四种执行态：**
   - `live_success`
   - `degraded_success`
   - `runtime_failed`

   只有 `live_success` 可以与本节 baseline 直接比较并声明“提速成功”。

3. **每个 in-scope 维度至少给出一条 live-success 证据。**
   不能用“今天 provider 挂了，所以先看 source_gap”来完成最终验收。
   本轮 A-share phase-1 in-scope 维度是：`D1 / D7 / D10 / D12 / D16 / D17`。

5. **任何被宣称“功能不变”的维度，都必须给 capability proof，而不只是 shape proof。**
   capability proof 至少包括：
   - 核心字段/区块在 live success path 下可得；
   - degraded path 如何诚实表达；
   - 下游消费所依赖的主 artifact / sidecar / governance 字段仍然存在且语义未偷换。

---

## Non-negotiable constraints

### Constraint A — 不砍任何已冻结字段 / 功能

本轮只允许做：
- 执行路径重排
- 同步 / 异步富化分层
- provider 治理
- 测试执行面拆分
- 稳定性与性能优化

**不允许**：
- 删除已冻结字段
- 删除已承诺功能
- 以“先提速”为由偷偷缩减输出合同
- 把“同步主链移出”偷换成“功能下线”

凡需迁出同步主链的能力，必须改成以下之一而不是删除：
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
- 再决定是否放同步还是异步层
- 文档 / PR / commit message 中应能回链到 central reference doc 或其补充登记项

### Constraint C — 以冻结合同为准，不得借优化改口径

性能优化后的产物仍需服从：
- `docs/finance-data-collector-final-freeze-V3.md`
- 对应 spec / plan
- 已冻结字段矩阵与维度边界

如果某条 route 无法在同步路径稳定满足字段合同，应通过：
- provider provenance
- `fallback_used` / `enrich_pending` 等附加治理字段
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

### Task 1.1 — 明确 latency / provider budget 目标

**目标**
在执行边界和入口理顺后，再把“优化完成”的判定标准定清楚。

**校准补充**
预算定义必须围绕 live success 样本、degraded success 样本与失败/门控情形展开，不得通过任何非 live 返回来制造“优化完成”的假象。

**动作**
- 为 full `run_collection()` 定目标 latency budget
- 为 `D1 / D7 / D10 / D12 / D16 / D17` 分别定 budget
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

**校准判断：方向正确，但验收口径必须补硬。**
D1 去掉全市场重 fallback 是对的；错的是如果后续把“快速返回空 quote / source_gap”也算成提速成功。D1 的优化完成必须同时证明：
- live quote path 仍可成功拿到 `quote/orderbook_lite/trading_status` 的核心真值；
- 失败时是诚实降级，而不是默认空壳；
- 提速结论来自 live success path，而不是 fail-fast。

**现状问题**
轻量 quote 失败后，同步路径掉到全市场 fallback。

**动作**
- 从同步主链移除全市场 fallback
- 保留 D1 原有字段合同：
  - 单标的快照优先
  - 失败时通过 contract-compatible `coverage_status` + 附加治理字段诚实表达
  - 必要富化转为异步补齐

**验收**
- D1 不再被全市场 fallback 拖到几十秒
- 字段不丢，只是来源状态更诚实

### Task 1.4 — D16 拆 fast path / enrich path，保留完整能力与交付形态

**校准判断：方向正确，但不能被误解为“把 enrich 长期留空也算完成”。**
D16 把 detail enrich 移出 sync 主链是对的；但最终仍必须证明：
- fast path 真能拿到应有的轻量宏观上下文；
- enrich path 不是永远 pending 的空承诺；
- Markdown 主 artifact + sidecar 在下游视角下仍具备原 contract 的解释能力，而不是只剩骨架。

**现状问题**
Jin10 宏观链路现在是多日 + 多接口 + detail enrich 串行 fan-out。

**动作**
- 同步层保留轻量索引：calendar / event / 少量 flash / holiday
- `jiedu`、`xnews detail`、长摘要拼装移到 enrich path
- enrich 缺失不等于字段删除，只能表现为：
  - contract-compatible `coverage_status`
  - `enrich_pending`
  - 相关 provenance 字段
- **执行边界可以拆，但 D16 对外交付合同不变：标准运行仍默认产出 Markdown 主 artifact + sidecar，只是其内容允许来自同步主链 + enrich / staged assembly**

**验收**
- D16 同步链显著降时
- 原有能力保留在异步富化层
- D16 标准运行仍保留 Markdown 主文 + sidecar 默认产出

### Task 1.5 — D17 改成稳定核心 + 分层富化，但保留 mandatory block structure

**校准判断：原方向基本正确，但“stable core”容易被滥用，必须加防缩水约束。**
“稳定核心”不等于“provider 全挂后只靠 local_derived 快速返回一个还能过 schema 的壳”。D17 的整改只有在以下条件成立时才算正确：
- stable core 仍能在 live success path 下拿到足以支撑 `equity_indices / volatility / fx / rates / commodities` 等 mandatory block 的真实输入；
- gated / enrich 路径只是在 provider 治理层分层，不代表 mandatory block 可以长期空转；
- provider 全挂后的快速返回只能算诚实降级，不能算提速完成。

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
  - 哪些 provider 当前处于 `gated` / fallback / enrich-gated 等治理状态
- `optional enrich` 仅指执行层，不代表 mandatory block 可以消失
- `yfinance / akshare / jin10_etf` 可按 enrich / provider governance 分层实现，但 D17 block 和治理可见性必须保留

**验收**
- D17 主链稳定可跑
- 原有 block 通过 enrich / provider governance 继续存在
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
- 原有 D7 字段 / block 不丢，只是变成同步 / enrich 分层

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
- `enrich_pending` / `fallback_used` / `provider provenance` 作为附加治理字段，不与 `coverage_status` 混成同一层
- 如确需内部使用额外标签，必须先定义其到 contract core states 的映射，再落实现

**验收**
- 性能优化不会造成“结果更快但更不诚实”
- 状态语义与 contract 一致，附加治理字段不冒充 coverage state

---

## Phase 3 — D10 / D12 与统一同步链减重

### Task 3.1 — D10 research digest 同步链减重

**校准判断：不得引入任何缓存式解法，必须直接缩短 live research 路径。**
D10 最终必须证明：
- live fetch 仍能拉到研究摘要主能力；
- 通过减少不必要的深抓、重复解析、串行步骤来缩短同步链；
- digest-first contract、entries/source_breakdown/top_topics/coverage_window 等能力没有缩水。

**动作**
- D10 同步层只保留本轮真正必要的研究摘要采集与结构化整理
- 深研究路径按需深拉，但不得阻塞默认同步主链
- 减少重复解析、重复拼装与非必要派生

**验收**
- D10 live path 明显降时
- 原有 digest 能力保留

### Task 3.2 — D12 earnings calendar / actions 同步链减重

**校准判断：不得引入任何缓存式解法，必须直接优化 live acquisition 的扫描与组装成本。**
D12 最终必须同时证明：
- live actions / live earnings calendar 至少各有一条成功证据；
- actions 与 earnings 的采集语义分离后，下游仍能看清来源与时点；
- 速度提升不是靠跳过 live acquisition 得来的。

**动作**
- actions / earnings 分开采集与组装路径
- 减少 disclosure scan 成本
- 移除不必要的同步扫描与重复格式转换

**验收**
- D12 成为第二梯队治理项，不再抢主链首波修复优先级

### Task 3.3 — 统一 live-path 成本治理与重复步骤削减

**动作**
- 统一识别各维度 live path 中的重复解析、重复扫描、重复格式转换
- 统一限制非必要串行 fan-out
- 统一收敛 provider 调用预算与默认同步采集范围

**验收**
- 各维度按真实应用场景减重，而不是通过任何非 live 解法逃避 live acquisition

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
4. `chore(runtime): define runtime latency / provider budgets`
5. `chore(runtime): add route timing profiler`
6. `refactor(d1): remove heavy sync fallback while preserving D1 contract via honest degrade`
7. `feat(runtime): add minimal provider governance (cap/coalescing/failure memory)`
8. `refactor(d16): move detail enrich off sync path while preserving markdown+sidecar contract`
9. `refactor(d17): reduce sync provider set while preserving mandatory blocks and governance visibility`
10. `refactor(d7): parallelize blocks and move heavy structure paths off sync path`
11. `feat(runtime): surface enrich_pending / fallback_used / provenance governance fields`
12. `refactor(d10): lighten live research digest path`
13. `refactor(d12): lighten live earnings/actions scan`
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
- enrich path
- optional provider path
- honest contract-compatible status + governance fields

而不是删除字段或收缩功能边界。

---

## Final note

这轮治理的关键词不是“砍功能”，而是：

> **在冻结合同不变的前提下，重排执行路径、补强稳定性、让同步主链只承担真正该同步的内容。**

但这里再补一条最终解释，防止后续再次走偏：

> **“更快”必须建立在“该拿到的数据真的拿到了”之上；“功能不变”必须建立在“能力仍然成立”之上。**
> 任何 fail-fast、gated、placeholder、local-derived 壳返回，如果没有 live success 对照证据，都不能被当作本轮最终性能/功能验收通过的依据。

先让 runtime 变诚实、变可测、变可控，再逐步把原有完整能力通过执行链重排与富化层稳定接回。
