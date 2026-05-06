# PRD — finance-data-collector A 股剩余维度重建

- 日期：2026-05-05
- 项目根目录：`/home/ubuntu/.openclaw/.workspace/project/finance-data-collector`
- 范围类型：Brownfield 维度重建 / live-fetch truth alignment
- 状态：Draft for review

## 1. 背景 / 问题陈述

`finance-data-collector` 已经有一套冻结的 V3 设计基线，并完成了一轮围绕 A 股维度 `D1/D2/D7/D10/D12/D16/D17` 的验证性 live-rebuild。

前一轮工作确认了两件关键事实：

1. 这个项目已经不能只靠 schema 形状或 tests 全绿来判断是否完成。
2. 这个系统里最危险的失败，往往不是完全抓不到数据，而是表面像真的、实际上 truth 已经漂了。

在上一轮真实联网验数和 source audit 中，已经确认了多类系统性失败模式：

- 把工作日当成交易日，而不是使用真实交易日历
- 接受 provider wrapper 先扫全市场再本地过滤单标的
- 让多层 fallback 链各自独立重试日期和 provider，而没有共享控制
- 接受“非空但陈旧、语义错误、route 错位”的数据
- 实现压力一大就悄悄偏离 V3 冻结 route / field matrix
- 让 tests 只能证明 shape 合法，却证明不了 truth alignment

当前仍需按 V3 冻结合同重建的主要 A 股维度包括：

- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15

此时真正的问题已经不是“怎么尽快让这些剩余维度先返回点东西”。
真正的问题是：

> **如何把这些剩余 A 股维度重建成 route 正确、truth 有真实 endpoint 支撑、数据新鲜、schema 对齐、未来港股/美股扩展边界清晰、并且不会重犯第一轮 live wave 已经暴露出的那些坑。**

## 2. 用户 / 操作者 / 消费者上下文

### 主要操作者
主要操作者是 `finance-data-collector` 的维护者，他使用这个项目的定位不是“演示抓数脚本”，而是真正可用于分析链的数据底座。

### 下游消费者
下游消费者包括：

- runtime artifact 装配链路
- child analyst / downstream analysis chain
- 以 V3 为基线做验收审计的 reviewer
- 未来要把同一套维度系统扩到港股 / 美股的维护者

### Reviewer 上下文
reviewer 预期是直接对照冻结的 V3 文档验，而不是只看 tests 或 task 输出。

也就是说，任何一个重建 surface，都必须能被 reviewer 追到：

- 它由 V3 的哪一节定义
- 它受哪些冻结字段矩阵条目约束
- 它受哪些冻结 route / function-chain 规则约束

## 3. Goals / desired outcomes

### G1. 按 V3 冻结合同重建本轮 A 股剩余维度
系统必须完成以下 A 股维度的重建：

- D3 基本面 / 发行人信息
- D4 估值 / 财务比率
- D5 行业 / 板块 / 概念
- D6 资金流
- D8 市场情绪 / 热度
- D9 新闻 / 公告 / 事件
- D14 目标市场内部 benchmark / regime 观察
- D15 可转债联动 / 条件性维度

本轮 D14 只限于 V3 冻结定义下的 A 股内部 benchmark / regime-observation surface，不扩成 generalized benchmark analytics、跨市场 regime modeling 或研究增强子系统。

### G2. 让每个重建 surface 都达到 schema 级可验收
成功标准不是“维度大体做出来”。
每个重建 surface 都必须在冻结 schema 级达到可验收状态，包括：

- 必需字段存在
- 字段名与嵌套层级正确
- provider-direct 与 local-derived 归属正确
- `applicable` / `partial` / `missing` / `unresolved` / uncertainty 等语义被保留
- digest-first surface 被放进正确的 artifact / sidecar / metadata 结构，而不是被拍扁或悄悄丢掉

### G3. 保持冻结 route truth，除非被明确证伪
实现必须使用 V3 冻结的 route / function / method chain，除非团队能明确证明冻结 route 客观错误、失效或不可达。
不得因为实现方便就静默改 route。

### G4. 输出必须是真 live、真 truth-backed
重建输出必须由真实 endpoint 数据支撑。
本轮明确拒绝：

- placeholder 数据
- 编造字段值
- 用静态 fixture 假装 live output
- 结构看起来完整但信息量空心的薄 digest 壳子
- 用过期缓存或历史样例冒充当前 truth

### G5. 在不完整场景下保持 honest failure
如果数据拿不全，系统必须按冻结好的 partial / missing / unresolved / uncertainty 语义诚实表达，而不是伪装成完整。

### G6. 保持“共享维度语义”与“市场特定实现”之间的架构分层
本轮必须保持以下严格分层：

- 冻结的 V3 维度 contract / 字段语义 / artifact 语义，是共享 authority 层
- 市场特定的 route / provider / acquisition realization，是市场自有实现层

A 股特定的采集逻辑，不得反向重定义共享维度语义。

### G7. 不把今天已知的坑重新埋进未来港股/美股扩展里
虽然本轮只做 A 股，但实现方式必须给未来港股 / 美股扩展留出清晰边界。
本 phase 必须为未来港股/美股实现预留 clean seam，但 **不要求** 本轮就做共享跨市场运行时行为、统一 provider abstraction 或跨市场 parity。

### G8. 本轮追求的是 truth 和 quality，不只是跑通
这轮不要求性能做到极致，但要求把已经确认的“弱智路径”清掉，包括全市场扫描、假交易日推断、重复 fallback、明显慢路径放任不管等。

## 4. In scope

本 PRD 覆盖：

1. 以下维度的 A 股重建：
   - D3
   - D4
   - D5
   - D6
   - D8
   - D9
   - D14
   - D15
2. 为了让这些维度符合 V3 而必须做的 field / route / schema 对齐工作
3. 这些维度的 runtime / live-fetch truth alignment
4. JSON-first 与 digest-first surface 的 artifact 级正确性
5. 为了表达 honest partial / missing / unresolved 而必须存在的维度级 runtime 行为
6. 为了诚实收口未满足冻结要求而必须产出的 review-governance artifact
7. 用于防止以下问题的质量控制：
   - route 漂移
   - placeholder output
   - 用旧 truth 假装 live
   - 重犯上一轮已确认的 failure pattern
8. 面向未来港股 / 美股的扩展安全边界，但不因此把本轮扩大成港股 / 美股 live-fetch 开发

## 5. Out of scope / non-goals

本轮 **不** 追求：

1. 在本 wave 内重建 D11
2. 在本 wave 内为 A 股实现 D13 live 支持
3. 把范围扩成港股 / 美股 live-fetch 实现
4. 重新打开 V3 产品模型或维度体系本身
5. 把“tests 全绿”当成对 V3-grounded acceptance 的替代
6. 把每个维度都优化到理论极限性能
7. 实现困难时静默缩 scope
8. 允许用薄 coverage 伪装完成度
9. 合法化 placeholder digest / fake payload / 壳子输出
10. 把框架重建成巨型补丁堆或 mega-file system

### 明确排除项
- **D11 不属于本轮重建。**
- **D13 不属于本轮重建，因为在本 phase 的 A 股范围内它不是适用目标市场。**

## 6. Decision boundaries

### 用户已明确拍板的边界
人类已经明确决定：

- 本轮 **只做 A 股**
- 本轮重建维度是 `D3/D4/D5/D6/D8/D9/D14/D15`
- `D11` 作为 **wave exclusion** 被排除
- `D13` 作为 **A 股 applicability exclusion** 被排除
- `D15` 保持条件性维度语义：
  - 只有在 approved route truth 下存在 authoritative convertible mapping 时，才能进入真实数据链
  - heuristic linkage、inferred linkage、convenience mapping 都不算合法依据
  - 没有 authoritative mapping 时，surface 必须明确 `not_applicable`
  - mapping 模糊、冲突、provider 查询失败、或 mapping 找到后下游 route 被阻断时，必须使用正确的冻结 incomplete-state 语义，不能一律拍成 `not_applicable`
- 每个 in-scope 维度的 mandatory V3 obligations，要么实现，要么通过 evidence-backed exception handling 诚实收口
- 性能不是最高层产品目标，但已知的弱智路径绝对禁止
- 明显慢的维度抓取路径不能被忽略或含糊带过
- 上一轮 live wave 已经识别出的坑，必须视为硬 anti-pattern，不能在本轮开发里重新犯一遍

### 可由设计 / 实现流程决定的边界
实现 / 设计过程可以自行决定：

- 具体模块边界
- 具体测试布局
- 具体 runtime wiring 和 helper 边界
- 具体 fallback 形态，只要冻结语义不漂

## 7. Constraints

### C1. V3 是硬验收基线
`docs/finance-data-collector-final-freeze-V3.md` 是最终验收基线，覆盖：

- 字段存在性
- route/family 正确性
- artifact 归属
- schema 语义
- 维度边界

### C2. route 正确性优先于实现便利
冻结 route 必须遵守，除非有证据明确推翻。
不能因为某条 route 更容易实现，就偷偷换成别的。

### C2.1 冻结 route 争议的例外决策规则
冻结 route 例外不能由 implementer 自己拍板。
如果声称某条冻结 route 客观失效、错误或不可达，该结论必须有 reviewer 可审计的证据支撑，并通过后续 review 流程处理，而不是被本地静默替换。

### C3. truth 必须来自真实 endpoint 数据
输出必须有真实 live/provider 数据支撑，不能靠 placeholder、编造值、旧快照或假 fixture 撑出 runtime truth。

### C4. freshness 和 non-empty 是两个独立维度
字段有值不代表可用，如果底层 truth 是陈旧的、日期错位的、或者语义上不属于当前宣称的 live surface，也是不合格的。

### C4.1 freshness 必须按维度类型声明
freshness 不能只靠一条全局规则判断。
每个重建维度都必须明确它自己的 freshness basis，例如：

- `real-time`
- `trading-day`
- `filing-period`
- `event-time`
- 其他经过明确论证且与冻结 surface 相容的类型

reviewer 可见的验收资产里，必须把所选 freshness basis 和 staleness rule 写清楚。

### C5. honest failure 是强制要求
任何不完整或被 blocker 卡住的链路，都必须通过冻结好的 partial / missing / unresolved / uncertainty 语义如实表达，不能伪装完整。

### C6. runtime provenance 必须可见
顶层 runtime 装配必须保留 provenance 和 route-family truth，不能把来源洗平。

### C7. tests 必须证明 truth alignment，而不只是 shape legality
tests 全绿只有在它们能帮助证明和 V3 冻结 truth contract 对齐时才有意义。

### C8. 验收必须落到 schema 级，而不是维度粗粒度
review 和实现都必须落到 schema 级，不允许停在“这个维度差不多有了”的口径。

### C9. 冻结要求落不了地就必须产出 review-governance 证据资产
如果某个冻结字段或 route 实现不了，仓库必须产出 concrete evidence packet，而不是悄悄缩 scope。
该 packet 是 reviewer 用来支持 acceptance / partial acceptance / blocking 决策的治理资产。

### C10. 已知 anti-pattern 全部禁止再犯
本轮必须显式规避已经确认的坏模式，包括：

- weekday 当 trading day
- 明明有 source-level filtering 却全市场扫完再本地筛
- fallback 各层各算各的、不共享控制
- 用 fake completeness 盖住 honest partiality
- 跳过 source doc / source code / route 验证就脑补实现

### C11. coverage 必须是有内容的，不是名义上的
本轮任何 in-scope 维度都不能靠“结构有了”但内容极薄的方式过关。
这点对 D9 这类 digest-first 维度尤其重要。

## 8. Success metrics / acceptance signals

本轮成功的信号包括：

1. 每个 in-scope 维度（`D3/D4/D5/D6/D8/D9/D14/D15`）都按 V3 冻结合同完成 A 股重建
2. 每个重建 surface 都能明确映射回它对应的 V3 章节、字段矩阵条目和冻结 route/family 约束
3. 必需冻结字段存在，且字段名、嵌套、归属语义、applicability 语义都正确
4. runtime output 有留存的 live verification evidence 支撑，而不是靠 narrative claim 过关
5. 不会把陈旧 truth 当成当前 live truth 提供给下游；每个重建维度都有显式 freshness basis
6. tests 确实支撑冻结 truth alignment，而不只是 schema permissiveness
7. 任何未满足的冻结要求，都有 concrete review-governance evidence packet，而不是静默 downgrade
8. 实现没有把今天已经确认的 anti-pattern 再埋进去
9. 未来港股 / 美股扩展依赖的是“共享语义 / 市场实现”这条 clean seam，而不是本轮就提前堆跨市场抽象
10. reviewer 可以通过显式的 acceptance artifact 判 pass/fail，而不是被 narrative completion claim 带着跑

## 9. Current implementation status

本 PRD 启动时的 Brownfield 状态：

- 前一轮重建已覆盖 `D1/D2/D7/D10/D12/D16/D17`
- V3 仍是 canonical frozen design baseline
- 当前 live-fetch rebuild 已明确以 A 股为实际验收主战场
- 多类 runtime/provider 坑已经被识别，并抽象成了显式 anti-pattern 认知
- 剩余维度需要按同样的 truth discipline 补齐，而不是用更弱的“能返回点东西就行”标准收口

## 10. Remaining in-scope work

本轮剩余 in-scope 工作包括：

1. 按 V3 field/route truth 重建 D3（A 股）
2. 按 V3 field/route truth 重建 D4（A 股）
3. 按 V3 field/route truth 重建 D5（A 股）
4. 按 V3 field/route truth 重建 D6（A 股）
5. 按 V3 field/route truth 重建 D8（A 股）
6. 按 V3 digest-first truth 重建 D9（A 股）
7. 按 V3 内部 benchmark/regime truth 重建 D14（A 股）
8. 按显式 mapping/applicability 规则重建 D15（A 股条件性维度）
9. 在冻结要求落不了地时，补上 evidence packet 机制
10. 确保实现路径规避已知坏模式，并给未来市场扩展留边界

## 11. Acceptance criteria

### AC-001 — 本轮 in-scope 维度覆盖
本轮重建精确覆盖：
- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15
且仅限 A 股。

### AC-002 — 排除项纪律
`D11` 作为本 wave 的排除维度，不在本轮交付范围内。
`D13` 作为本 phase 的 A 股 applicability exclusion，不在本轮交付范围内。
共享 refactor 如有必要可以触碰相邻代码路径，但不能声称本轮交付了任何 D11 或 D13 surface。

### AC-003 — 冻结 route 纪律
每个重建 surface 都使用其在 V3 中冻结的 route / function / method chain；若出现例外，必须通过要求的 exception artifact 路径显式记录。

### AC-004 — live verification 纪律
每个重建 surface 都必须有 reviewer 可审计的 live verification evidence，用来证明该输出确实由真实 endpoint/provider 数据支撑，而不是 placeholder 或 narrative-only completion claim。

### AC-005 — freshness 纪律
每个重建维度都必须声明自己的 freshness basis 与 staleness rule（如 `real-time`、`trading-day`、`filing-period`、`event-time` 等），并且输出不能违反这套规则。

### AC-006 — schema 级合规
必需字段的存在性、字段名、嵌套、归属、applicability 语义都在 schema 级对齐，而不是只在维度摘要级“差不多”。

### AC-007 — honest failure 纪律
不完整/被 blocker 卡住的路径，必须保留显式 partial / missing / unresolved / uncertainty 语义。

### AC-008 — provenance 纪律
顶层 runtime output 保留 provenance 和 route-family truth，而不是洗平。

### AC-009 — test 可信度纪律
针对重建维度的 tests 必须链接到具体冻结义务，并实质性支撑 V3 truth alignment，而不是只起 generic shape legality gate 作用。

### AC-010 — evidence-packet 纪律
任何冻结要求如果按原样落不了地，都必须产出 concrete evidence packet，用于支撑 reviewer 对 blocker 原因、fallback 行为和 release consequence 的判断。

### AC-011 — reviewer 可追踪性纪律
每个 in-scope 维度都必须具备 reviewer 可审计的 traceability，能够追回其 governing V3 section、相关冻结义务、live verification evidence、freshness basis，以及任何验收所需的 exception artifact。

### AC-012 — D15 条件状态纪律
D15 的验收必须显式覆盖本轮相关的完整条件状态空间，包括：

- authoritative mapping 存在 → 可进入真实 conditional path
- 没有 authoritative mapping → `not_applicable`
- mapping 模糊/冲突，或 mapping 发现后 provider/route 失败 → 使用正确的冻结 incomplete-state 语义，而不是 `not_applicable`

### AC-013 — anti-pattern 防复发
最终实现不应重新引入上一轮 live wave 已经识别出的那些坏模式。

## 12. User / operator stories

### Operator story 1
作为维护者，朕希望每个剩余 A 股维度都是按真正的 V3 truth contract 重建的，这样“验收通过”代表的是实际正确性，而不是表面完成。

### Operator story 2
作为 reviewer，朕希望每个重建 surface 都能追溯回具体的 V3 section、field matrix、route family，这样 review 有冻结设计锚点，而不是被本地实现带着跑。

### Operator story 3
作为下游消费者，朕希望 runtime outputs 保持 provenance、correctness、freshness 和 honest failure 语义，这样分析链能真正信它。

### Operator story 4
作为未来要扩港股 / 美股的维护者，朕希望 A 股这一轮的实现方式能保留清晰边界，不要未来扩市场时又把今天这批坑重新踩一遍。

### Operator story 5
作为 truth-sensitive data system 的 owner，朕希望任何落不了地的冻结要求都必须产出 evidence packet，而不是静默缩 scope，这样项目在压力下也保持智识诚实。

## 13. Pressure-pass conclusion

这轮不能再用“shape completion”“基本能返回”“digest 薄一点先顶着”这种说法伪装完成度。
项目已经积累了足够多证据，说明真正危险的失败模式不是显眼的空，而是“看起来像真的，实际上已经漂了”。

所以，本轮只有在以下条件同时满足时，才算真正成功：

- truth discipline 到位
- schema 级 V3 alignment 到位
- coverage 是有内容的
- reviewer traceability 是显式的
- exception 是 evidence-backed 的

否则就不算收口。