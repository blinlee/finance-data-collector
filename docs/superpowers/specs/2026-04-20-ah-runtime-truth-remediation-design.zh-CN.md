# A/H Runtime 真相整改设计

- 日期：2026-04-20
- 项目：`finance-data-collector`
- 文档类型：v2 对齐整改 spec
- 状态：待评审草案
- 范围：仅 A 股 + 港股
- 主要审计输入：`docs/audits/2026-04-20-full-runtime-truth-audit.md`
- 冻结设计依据：
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`

---

## 1. 文档角色

这份文档**不是**重新设计产品，不是重新定义维度语义，也不是重写 v2 execution contract。

这份文档存在的唯一目的，是定义：**如何把当前实现纠偏，使默认 runtime 最终真正符合已经冻结的 v2 设计。**

说白了：

> v2 早就把 A/H 数据采集器应该长什么样写清楚了。
> 当前实现却歪成了 representative / scaffold / demo 驱动的默认 runtime。
> 本文档定义的是：如何清除这种偏差，把默认 runtime 拉回真实、可验证、可交付的 A/H 真数据 collector。

因此，本文件只聚焦四件事：

1. 当前实现相对 v2 的偏差；
2. 整改原则；
3. 分阶段整改工作；
4. 反作弊验收标准。

除非为了锚定纠偏动作，否则本文档**不会**重复展开 v2 已冻结的大段产品语义。

---

## 2. 问题定义

当前默认 runtime 不能被接受为 A/H 真数据 collector runtime。

根据审计报告（`docs/audits/2026-04-20-full-runtime-truth-audit.md`），核心矛盾是：

> 仓库里其实已经有不少有价值的结构骨架和 contract 设计，
> 但默认 runtime 主链仍然在大量产出 representative / scaffold / demo 驱动的内容，
> 而不是实时、真实、可联网核验的市场数据。

当前最关键的失效模式包括：

1. orchestrator 默认仍会灌 representative payload；
2. provider registry 默认仍把大量维度导向 demo fixture；
3. provider 层很多时候只是“描述/治理”了执行，并没有真的执行抓取；
4. `shared_snapshot` 在 dataset 级 truth 上比底层维度事实更乐观；
5. `rule_packet` 虽然存在，但仍是未集成空壳，并且与冻结 contract 漂移；
6. 测试基线仍然允许假 runtime 行为被当成 expected behavior；
7. 当前输出缺少足够严格的真实性 + 时效性外部核验要求。

本轮整改必须在**不重新打开 v2 产品设计**的前提下，解决上述问题。

---

## 3. 范围与非目标

### 3.1 本轮范围

本轮整改覆盖：

- 仅 A 股 + 港股；
- D1-D17 在 A/H 语义下的默认 runtime 行为；
- 默认 provider 执行主链；
- 维度级 truth 推导；
- `artifact_index`、`shared_snapshot`、`rule_packet` 的一致性；
- 反作弊与时效性感知验收；
- 测试基线替换，使 representative/demo 默认路径不能再被视为正确行为。

### 3.2 明确不做的事

本轮整改**不**：

- 重设计 v2 已冻结的维度语义；
- 扩展到非 A/H 市场；
- 另起一套脱离 v2 的新架构；
- 保留 representative/demo/scaffold runtime 作为官方默认或半默认能力。

### 3.3 明确边界

这是一场**真相纠偏工程**，不是功能扩张工程。

如果某项改动不能直接服务于“清除假 runtime 行为、恢复真实当下数据行为”，那就不应纳入本轮工作。

---

## 4. 真源层级

实现必须遵循以下权威顺序：

1. `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
2. `docs/2026-04-18-d16-d17-supplement-design-v2.md`
3. `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
4. 本整改 spec
5. 代码

含义很直接：

- 代码如果和 v2 文档冲突，那就是代码错；
- 本文档只允许补充整改机制、实施顺序、反作弊规则；
- 本文档不允许静默修改 v2 语义。

---

## 5. 整改原则

### 5.1 保留正确骨架，清除虚假执行路径

这次工作不是彻底推倒重来。

当前仓库里已经有一些值得复用的结构资产，例如：

- artifact / dimension schema；
- dimension builder 骨架；
- normalize / local-derived 逻辑；
- shared registry / identity 脚手架；
- artifact 角色分层（`dimensions/*`、`artifact_index`、`shared_snapshot`、`rule_packet`）。

这些应尽量保留。

真正必须清除/修正的是执行路径偏差：

- 默认 runtime 里的 representative payload 注入；
- demo fixture 作为默认主链路由；
- 掩盖 applicability 真相的本地 representative mapping；
- 从 section 非空而不是执行事实推出来的乐观 truth；
- 看起来已集成、实际上仍为空壳的 packet。

### 5.2 默认 `run` 必须等于真实 runtime

必须恢复默认 CLI / runtime 的语义。

默认 `run` 只允许产出以下三类内容：

1. 真 provider 抓取结果；
2. 建立在真输入之上的真实本地 derived 结果；
3. 诚实的空结果 / 失败 / 不适用 / gated 状态。

默认 `run` 绝不允许再产出：

- representative payload；
- demo fixture 主 body；
- scaffold digest entry；
- 为了让结构“看起来正常”而注入的假值。

### 5.3 truth 必须由执行事实推导

`coverage_status`、`runtime_state`、`provider_attempts`、`attempted_providers`、`missing_reasons`、`uncertainty_flags` 必须由执行事实推导。

不得从以下东西反推：

- section 非空；
- representative body 存在；
- route metadata 本身；
- 历史样本值。

### 5.4 handoff 资产必须可信且一致

`artifact_index`、`shared_snapshot`、`rule_packet` 必须建立在同一套执行 truth 模型之上。

不能再出现这种情况：

- 维度显示未尝试，dataset 却看起来 available；
- packet 文件存在，但其实还是未集成空壳；
- artifact index 在形状上暗示的 truth 比执行事实更乐观。

### 5.5 反作弊验收属于产品契约的一部分

如果系统未来还能再次回到“假成功”路径，这轮整改就不算完成。

所以必须做到：

- 测试不再保护 representative/demo 默认行为；
- runtime 验收显式失败于假 body / 假 truth / 假 packet / 旧真数据冒充当前真数据。

---

## 6. 必须完成的实现纠偏

### 6.1 从默认 runtime 主链移除 representative/demo 默认输入

以下行为必须从默认 runtime 执行中移除：

- orchestrator 对 D1-D17 的 representative payload 注入；
- provider registry 里把 demo fixture 作为默认主链的 override；
- 掩盖真实 applicability 的本地 representative mapping。

这并不要求立刻删除所有 fixture/helper，只要它们还有隔离的开发/测试用途。

但这**必须**意味着：它们不能继续通过默认用户 runtime 路径被触达。

### 6.2 把 provider 从“治理壳”升级为“真实执行链”

凡是 v2 期待默认 runtime 走真 provider 的地方，代码里必须出现真实可执行 adapter。

治理层 / route planning 层可以继续保留，但仅有这些远远不够。

route plan 不等于 collector 已经打通。

对于 A/H 整改，本轮必须优先把后续 phased plan 中指定的维度接上真实 fetch 执行层。

### 6.3 修正 truth 聚合

维度 truth 与 dataset truth 必须对齐。

特别是：

- dataset-level `available` 不能只看 section object 是否存在；
- representative/default placeholder 不能抬高 dataset truth；
- 维度 truth 和 dataset truth 不能各说各话。

### 6.3A 修正 `shared_snapshot` / `rule_packet` contract 漂移

审计指出的问题不只是 truth aggregation 被抬高，还包括 runtime artifact 与冻结 execution contract 之间存在漂移风险。

因此，这轮整改不能只把 runtime truth 写得更诚实。

还必须明确把 runtime-facing 的 `shared_snapshot` 与 `rule_packet` 语义重新收回到冻结 contract 权威之下。

含义如下：

- 目标态是 contract-faithful 的字段/状态语义；
- 兼容 shim 或过渡字段只允许作为迁移手段短暂存在；
- 过渡兼容不得被默认为新的长期 runtime contract；
- implementation plan 必须假定“要消除漂移”，而不是只把漂移记录下来。

### 6.4 修正 applicability 语义

凡是 v2 已明确写死 applicability 的地方，代码必须严格服从。

审计已指出 D15 是最高优先级样例：

- A 股无转债映射时，必须是 `not_applicable`；
- 港股等非适用目标保持 `not_applicable`；
- 只有“存在合法 mapping，但下游真链路拿不到 linkage_snapshot”时，才可能是 `source_gap` 或 runtime failure。

### 6.5 让 `rule_packet` 真正接入 contract 语义

`rule_packet` 不能再是 integration shell。

代码必须把它拉回冻结 execution artifact contract 所期待的 handoff 角色，让下游能真正消费，而不是只看到一个外壳。

### 6.6 把“假成功测试”替换为“真 runtime 测试”

任何把 representative/demo runtime 视为 expected default behavior 的测试，都必须删除或重写。

新的测试必须能证明：

- 真 provider 被执行；
- 真值被落盘；
- truth 状态与执行事实一致；
- dataset truth 没有被抬高；
- packet/snapshot/index 一致；
- 时效性敏感维度在回到旧值、样本值、过期值时会失败。

---

## 7. 分阶段整改计划

### Phase 0 — 先拆假默认链路

目标：先阻止默认 runtime 继续输出假成功 artifact。

必须达成：

- 从 orchestrator 默认路径移除 representative/scaffold/demo payload 生成；
- 从 provider registry 的 A/H 默认 runtime 主链移除 demo fixture override；
- 移除掩盖 applicability 真相的 representative 本地映射；
- 对于尚未接通真链的维度，默认 runtime 必须诚实失败，不得再输出假 body。

退出标准：

- 默认 `run 600519` / `run 00700.HK` 不再出现 representative/sample body；
- 默认 runtime 不再允许“假 body + not_attempted_yet”共存。

### Phase 1 — 修复 A/H 核心真数据骨架

优先维度：

- D1 Quote Snapshot
- D2 Price Window
- D3 Fundamentals
- D4 Valuation
- D5 Industry / Board / Concept
- D8 Market Heat
- D14 Index Benchmark / Breadth

目标：

- 先恢复 A/H 分析最基础、最关键的真数据骨架；
- 保证行情、窗口、发行人信息、估值、行业上下文、基准宽度来自真实 provider 执行。

退出标准：

- A 股、港股代表样本在这些维度上都走到真实 provider 路径；
- provider attempts 明确记录真实执行；
- dimension body 由真数据组成且可联网核验；
- `shared_snapshot` 不再为这些 dataset 乱抬 available。

### Phase 2 — 修复 A/H 市场结构语义

优先维度：

- D6 Fund Flow
- D7 Market Structure
- D12 Event / Rule Metadata
- D15 Convertible Linkage

目标：

- 恢复市场结构和标的适用性强相关的维度。

退出标准：

- D15 在“有 mapping A 股 / 无 mapping A 股 / 非适用港股”三类场景语义完全正确；
- D6/D7/D12 不再只是治理标签或空壳，而是具备真实执行输入。

### Phase 3 — 修复内容与上下文层

优先维度：

- D9 News / Events
- D10 Research Digest
- D11 Sentiment Digest
- D16 External Context
- D17 Global Regime

D17 冻结下限补充要求：

- block-level truth 可以 partial，但必须诚实；
- 但默认 runtime 的整改目标仍继承 v2 supplement 冻结的 phase-1 D17 下限；
- 因此 implementation / planning 必须把预期的 8 个核心 block 作为整改基线，而不能只做一个缩小版子集。

目标：

- 把解释层、信息层、跨市场上下文层从 representative 内容拉回真实输入链。

退出标准：

- D9/D10/D11 条目来自真实 source items；
- D16 / D17 按 supplement 语义接回真实上游输入；
- D17 的 block-level truth 真实、可 partial，但绝不被 representative 抬高。

### Phase 4 — 修复下游 handoff 可信性

必须达成：

- `shared_snapshot` 的 dataset truth 从维度 truth 聚合；
- `artifact_index` 回归 locator/discovery 角色；
- `rule_packet` 真正 integrated，且与 contract 对齐。

退出标准：

- 下游只读 packet/snapshot 时，也不会被误导成“有数据其实没有”。

### Phase 5 — 安装反作弊回归保护

必须达成：

- 删除把 representative runtime 当默认正确行为的测试；
- 新增能拦截 fake body / fake truth / fake available / fake packet / stale-real-data 的测试。

退出标准：

- CI 能拦住任何把 sample/scaffold 再带回默认 runtime 的回归。

---

## 8. 时效性与外部真实性核验要求

本轮整改如果只是“技术上有来源”，但值已经过期、滞后、无法对应到当前外部事实，那也不算完成。

因此，本轮新增的最高优先级验收红线是：

> 程序生成的数据，拿出去联网核验时，必须能对应到当下、真实、处于合理 freshness window 内的外部事实。

### 8.1 时效性要求

凡是天然带时间语义的维度，产物必须让审阅者能回答：

- 这个值对应的是哪个时间点；
- 它是实时、当日、最近收盘，还是滚动窗口；
- 对于该维度而言，它是否仍处在可接受的新鲜度窗口内。

### 8.2 联网交叉核验要求

对代表样本执行默认 `run` 后，审阅者必须能拿关键字段到外部来源交叉核验。

重点包括：

- 行情价格与涨跌幅；
- 时间戳或市场时段引用；
- benchmark / index 当前值；
- 基本面 / 估值字段（在适用的 freshness 语义内）；
- D16 事件时间；
- D17 board 中各 block 的当前或最近窗口值。

不要求外部来源格式和产物一模一样。

要求的是：

- 标的正确；
- 时间窗口语义一致；
- 数值在合理误差范围内；
- 不能出现明显的旧样本、错日、串 symbol、占位值冒充当前值。

### 8.3 时效性失败规则

即便值最初来自真实 provider，只要满足以下任一情况，也不得通过验收：

- 相对该维度预期语义来说已经过期；
- 无法解释 freshness；
- 明显不对应当前运行时刻附近的外部事实窗口。

---

## 8A. 维度到阶段映射表

为了避免本轮范围内的维度再次漏项，planning 与 implementation 必须遵循以下明确映射：

| 维度 | 阶段 |
|---|---|
| D1 | Phase 1 |
| D2 | Phase 1 |
| D3 | Phase 1 |
| D4 | Phase 1 |
| D5 | Phase 1 |
| D6 | Phase 2 |
| D7 | Phase 2 |
| D8 | Phase 1 |
| D9 | Phase 3 |
| D10 | Phase 3 |
| D11 | Phase 3 |
| D12 | Phase 2 |
| D13 | Phase 4 的 handoff/truth clarification only；对 A/H 范围必须明确收口为 not-applicable 或其他符合冻结 contract 的处理，不能继续保持模糊 deferred scaffold |
| D14 | Phase 1 |
| D15 | Phase 2 |
| D16 | Phase 3 |
| D17 | Phase 3 |

## 9. 验收标准

### 9.1 默认 runtime 真相验收

对 A 股、港股代表样本：

- 默认 runtime body 必须来自真 provider 抓取或真实 derived 逻辑；
- provider execution 事实必须可见；
- 失败必须诚实暴露；
- 默认 artifact 中不得再出现 representative/sample/demo 内容。

### 9.2 维度级 truth 验收

对所有本轮范围内维度：

- truth 字段必须与执行事实一致；
- applicability 语义必须符合 v2；
- D15 必须通过有 mapping / 无 mapping / 非适用 三类样本校验。

### 9.3 dataset / shared snapshot 验收

- dataset `available` 必须由底层维度 truth 支撑；
- dataset truth 不得比维度 truth 更乐观。

### 9.4 packet / index / snapshot 一致性验收

- `artifact_index`、`shared_snapshot`、`rule_packet` 三者必须互相一致、且忠于执行事实；
- `rule_packet` 不得再是未集成空壳；
- runtime-facing 的 `shared_snapshot` 与 `rule_packet` 语义必须重新收回到冻结 execution contract，任何兼容 shim 只能算过渡态，不能成为长期状态。

### 9.5 D16 / D17 专项验收

- D16 / D17 默认 runtime 输入必须是真实的，不得再是 representative；
- D17 的 block-level truth 必须诚实，包括 partial 场景；
- D17 整改不得降低冻结下限：默认 runtime 仍必须以 v2 supplement 里定义的 phase-1 8 个核心 block 为目标，即使其中个别 block 只能诚实地呈现 partial 状态。

### 9.6 测试 / CI 验收

CI 必须在默认 runtime 出现以下任一回潮时失败：

- representative/sample body；
- 假 truth 状态；
- 被抬高的 dataset availability；
- 空壳 packet；
- 旧真数据冒充当前 runtime truth。

### 9.7 真实性 + 时效性联网核验验收

这是整份整改里**最高优先级**的验收区域。

当前代码库最危险的地方，不只是结构写歪了，而是：

> 假值、旧值、样本值、或仅在系统内部自洽但在外部世界不成立的值，仍然有机会伪装成“runtime 成功”。

因此，任何阶段都**不能只靠**下面这些东西宣称完成：

- 代码路径看起来对了；
- provider-attempt metadata 看起来像执行过；
- artifact 成功生成了；
- 测试是绿的，但并没有核验当前外部事实。

这套 runtime 必须经得住外部世界反查。

#### 9.7.1 联网外部核验是强制项，不是建议项

对代表性验收样本，审阅者必须拿程序生成的结果，到外部实时/当前信息源去做交叉核验。

这是 release-blocking 级别要求，不是 nice-to-have。

如果某个维度、某个 dataset、某个 packet、或者某个阶段所声称的 runtime truth，无法被当前外部事实反查成立，那它就**不得通过验收**。

#### 9.7.2 至少要核什么

验收时，至少要对最影响判断、且最有时间敏感性的关键字段进行外部核验。在适用场景下包括：

- 最新价 / 类最新成交值；
- 涨跌额 / 涨跌幅；
- 时间戳、交易时段标记、交易日期、freshness 标记；
- benchmark / index 参考值；
- 依赖当前公开状态的估值与基本面字段；
- D16 的事件时间、事件新鲜度，以及它是否仍属于声称的上下文窗口；
- D17 各 block 的数值，以及这些 block 是否对应当前或正确声明的最近窗口。

#### 9.7.3 什么叫通过

验收不要求和第三方页面逐字逐位完全一致。

但必须同时满足：

- 标的 / 主题是对的；
- 时间窗口语义是对的；
- 数值在合理误差范围内与外部事实实质一致；
- freshness 声明清楚，审阅者能判断；
- 产物不能明显来自旧缓存、历史样本、错日数据、错 symbol 数据或 fixture literal。

#### 9.7.4 哪些情况必须判失败

以下情况属于**明确验收失败**：

- 值在系统内部看起来合理，但和当前外部市场事实对不上；
- 值曾经是真的，但相对 runtime 声称语义已经过期；
- artifact 没有暴露足够的时间/新鲜度语义，导致审阅者无法判断它是否足够“当前”；
- 同一次 run 内，不同 artifact 对同一个事实暗示出不同 freshness 状态；
- 系统只能证明“provider 被调用过”，但不能证明最终产出的值对应当前外部真实世界。

#### 9.7.5 时效性是 truth 的一等维度

对本次整改来说，truth 是二维的：

1. 事实正确性；
2. 时间正确性。

一个值即便来源真实，但如果时间上已经陈旧，就不满足 runtime truth。

反过来，一个值即便看起来“像当前值”，但无法被外部核验，也不满足 runtime truth。

#### 9.7.6 每个阶段的最低审阅要求

每个声称“有实质完成”的整改阶段，都至少要给出：

- 1 个 A 股代表样本；
- 1 个港股代表样本；

并在 runtime 生成后，对其关键字段做联网外部核验。

只靠绿色单元测试，**绝对不够**。

planner / implementer 的交付，必须给审阅者留下足够证据去回答：

- 这是对的 symbol / topic 吗？
- 这是对的“当前”或声明的新鲜度窗口吗？
- 外部世界现在真的是这样吗？
- 如果不完全一致，这个偏差能解释、且可接受吗？

如果这些问题回答不了，这个阶段就不能算完成。

---

## 10. 完成定义（Definition of Done）

只有同时满足下面 7 条，才能宣称本轮整改完成：

1. 默认 runtime 不再输出 representative/demo/scaffold 假数据；
2. A/H 的 D1-D17 默认 runtime 行为按本轮分期与 truth 语义完成纠偏；
3. `shared_snapshot`、`artifact_index`、`rule_packet` 与维度级执行 truth 一致；
4. 测试基线完成反作弊重建；
5. A 股、港股代表样本实跑能证明假默认链已消失、真执行链已建立；
6. 关键输出字段能联网核验为既真实、又具备应有时效性；
7. 所有“完成”主张都附着于明确的外部现实核验证据，而不只是内部 runtime/state/test 证据。

最后两条不是次要补充，而是**防止旧失败模式重演的最强护栏**：

> 代码和测试都说成功，但产出的数据并不对应当前真实世界。

因此，最终完成标准必须明确为：

> 任何阶段、任何维度组、乃至整轮整改，只要产出的结果经不起“正确性 + 时效性”的外部现实反查，就不得宣称 done。

缺任何一条，这项工作最多只能叫：
- 部分整改；
- 阶段性完成；
- 未完成收口。

**不得称为最终完成。**

---

## 11. 实施附注

审计已经证明：这个仓库里存在不少可复用的骨架。

因此实现阶段应优先：

- 保留正确 schema 与结构角色；
- 修正执行主链；
- 清除假默认逻辑；
- 重建 runtime truth 与反作弊测试。

这是一场纠偏工程，不是投机式重设计。
