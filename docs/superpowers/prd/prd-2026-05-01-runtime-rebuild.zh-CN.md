# PRD —— finance-data-collector runtime 重构

- 日期：2026-05-01
- 项目根路径：`/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- 范围类型：Brownfield runtime 架构重构
- 状态：Draft for review

## 1. 背景 / 问题定义

`finance-data-collector` 已经具备一层有价值的冻结产品/设计资产：

- 多市场总体架构意图
- canonical identity 与 artifact handoff contract
- 17 维分析体系
- 在 V3 与相关 audit 中已经冻结的字段/route 语义

但是，runtime 实现层把过多横切职责塌缩进了少数几个超大文件里，尤其是：

- `src/finance_data_collector/runtime/live_fetch.py`
- `src/finance_data_collector/runtime/orchestrator.py`

当前观察到的快照现状：

- `live_fetch.py` 约 5968 行
- `orchestrator.py` 约 3105 行
- 真正完成 live 实现的维度主要是 `D1/D2/D7/D10/D12/D16/D17`
- 其余很多维度仍主要停留在 non-live shell / placeholder / applicability scaffold
- `dimensions/` 下其实已经有按 17 维命名得比较合理的单维度文件，但当前 runtime ownership 依然是模糊的；大量字段抓取、provider 获取、route 拼接与 execution wiring 仍然集中躺在巨型 runtime 文件里

问题不只是文件太长，更深层的问题是 runtime 职责已经结构性纠缠：

- provider 调用
- fallback / governance
- payload normalization
- 各维度 live fetch 装配
- artifact orchestration
- runtime profiling
- persistence / index / snapshot wiring

这会直接伤害：

1. 人类维护性
2. 修改隔离性
3. review 可控性
4. 增量修复的可靠性
5. AI coding 质量

本次重构的一个核心动机，是当前 runtime monolith 对 AI 实现质量伤害非常明显。即使 task/spec 写得很细，AI 仍然会因为 runtime 表面太大、职责太混、局部推理困难，而在多轮修补后依旧残留 bug。

## 2. 目标 / 期望结果

### G1. 为完整 17 维体系重建 runtime substrate
本次重构的首要目标，不是只把 7 个维度整理干净，而是移除当前 monolithic、ownership 模糊的 runtime 模式，并替换为一个能够承载完整 17 维体系的单一 canonical runtime substrate。

也就是说，全部维度——包括当前尚未完成 live 实现的维度——都必须能通过清晰、统一的 runtime ownership model 被承载，而不是继续等待未来被临时塞回巨型文件。

### G2. 保住已完成 live 维度的外部行为
本次重构必须保住当前已完成 live 维度的对外语义：

- D1
- D2
- D7
- D10
- D12
- D16
- D17

包括但不限于：

- artifact 语义
- route 语义
- provider-attempt 语义
- snapshot/index/packet handoff 语义
- 已冻结字段真相 contract

### G3. 把 runtime 架构重组为清晰模块边界
runtime 实现必须被重组为更小、更清楚、单一职责的模块，不再依赖少数几个巨型文件。

### G4. 让 runtime 对 AI coding 更友好
重构后的 runtime 必须显著更适合 AI：

- inspect
- 局部修改
- 局部验证
- 有边界 review
- 按维度逐步迁移而不牵全身

### G5. 最终收口为单一 canonical runtime 路径
迁移过程中允许并行/临时结构，但最终状态不能留下长期双真相；系统必须回到干净的 canonical 结构，不能永久保留 `v2` / `next` 之类命名污染。

### G6. 保住产品/设计层真相
本次重构必须保留冻结设计/文档层的价值，而不是把整个项目概念重新推翻。

## 3. 范围内事项（In scope）

本 PRD 覆盖：

1. 针对已确认项目根路径的 runtime 架构重构规划
2. 重建 runtime substrate，使其能够清晰承载完整 17 维体系，包括：
   - 每个维度明确的 execution ownership
   - 对尚未 live 完成维度也保留清晰扩展位
   - 去掉“巨型 runtime 文件才是真正隐式真相路径”的现状
3. 把已完成 live 的维度作为第一批迁移与验证波次：
   - D1
   - D2
   - D7
   - D10
   - D12
   - D16
   - D17
4. 澄清 runtime 责任边界，使 provider interaction、dimension execution、orchestration 与 governance 不再依赖 monolithic hidden ownership
5. 迁移策略与 cleanup 策略
6. 最终 canonical runtime ownership 的明确要求
7. 防止未来再次长成 monolith 的架构约束

## 4. 范围外事项 / 非目标（Out of scope / non-goals）

本次重构**不**追求：

1. 在现有 17 维模型之外新增新的维度范围
2. 顺手完成 D3/D4/D5/D6/D8/D14/D15 或其他未完成维度的新增 live 数据抓取开发
3. 重新打开或重定义 17 维产品模型
4. 重写或丢弃现有冻结 PRD/docs/audits 层
5. 顺手修掉所有历史 provider 问题
6. 把这次重构扩成一场大范围性能优化工程
7. 以“重构”为名静默改变已冻结 route 语义
8. 留下永久性的双 runtime 并存状态，让维护者长期判断“该改哪边”
9. 要求保留当前 file/folder layout（包括现有 `dimensions/` 布局），除非后续 design 明确认为应保留它
10. 除非 runtime ownership clarity 必需，否则不重设计 provider API contracts
11. 除非为保持现有语义所必需，否则不重写 persistence semantics
12. 不做泛化 test platform 重写，除非只是支持本轮迁移验证所需的最小增量

重要澄清：**“本轮不补其余维度的 live 抓取实现”** 不等于 **“其余维度不纳入新 runtime 设计”**。相反，未完成维度必须在新 substrate 下拥有清晰、统一、非 monolith 的承载位，只是本阶段不扩展成新的 live 功能开发。

## 5. 决策边界（Decision boundaries）

### 用户已明确拍板的边界
用户已经明确决定：

- 保留 PRD/docs/frozen semantics 资产
- 不扩展到新维度开发
- 验收优先级是：行为稳定优先，结构清晰其次但必须达成
- 只有在最终能干净回收为单一 canonical runtime 结构的前提下，才允许并行迁移
- 接受迁移期间存在临时重复实现，只要它有助于建立清晰边界
- 明确拒绝任何新旧 runtime 长期混在一起、边界不清的终态

### 可交由规划/设计层决定的边界
可以由后续设计/计划阶段决定：

- 精确的 runtime 模块布局
- 精确的迁移阶段划分
- 精确的临时迁移命名
- 精确的 cleanup 顺序
- 精确的 validation/audit 策略

PRD 不规定 module topology、registry split、migration topology 或最终 file layout。这些属于后续 design、ADR 与 SPEC 的职责。

前提是这些决定必须服从上述已冻结边界。

## 6. 约束（Constraints）

### C1. 冻结 docs 是正式权威资产
重构必须保留并尊重：

- V3 final freeze 文档
- audit 文档
- 文档中已冻结的 field/route 真相

### C2. 已完成 live 语义不能随意漂移
重构不是改变输出含义的借口。从 monolithic runtime 文件中抽取逻辑时，必须把当前 live 行为视作已发现的 brownfield truth，除非某个偏离被明确记录为有意变更。

### C3. 迁移可以并行，但最终状态不能双真相并存
临时迁移结构可以接受；永久性 dual runtime ownership 不可接受。本次重构也不能假设现有实现已经被干净拆分或被充分文档化；迁移必须考虑当前 runtime 文件中嵌着的行为。

### C4. 文档/runtime 分歧必须被显式暴露，而不是靠猜
如果 frozen documentation 与当前 live runtime behavior 出现分歧，重构过程必须显式暴露并解决，而不能静默选边。

### C5. AI-friendly modularity 是一等架构质量目标
这不是审美问题，而是本次验收的核心驱动之一。

### C6. Scope control 必须严格
不能让这次重构悄悄吸收未完成维度开发。

## 7. 成功指标 / 验收信号

当以下条件成立时，本次重构可视为成功：

1. 新的 runtime substrate 对全部 17 个维度都提供了清晰且统一的承载机制，而不是只照顾当前已 live 的子集
2. 对 non-live 维度而言，“支持” 的最低标准是：显式 runtime registration/ownership、明确 execution boundary、且不再隐藏依赖 monolithic runtime 文件；本阶段不要求 live provider/data implementation
3. 当前已完成 live 的 `D1/D2/D7/D10/D12/D16/D17` 已迁移到新 substrate 上，并通过文档化的 before/after 对比完成验证；对比至少覆盖 artifact semantics、route semantics、provider-attempt semantics、packet/snapshot/index handoff semantics，任何 intentional diff 都必须被显式枚举
4. 最终 canonical runtime 结构中不保留永久性的 `v2` / `next` 真相
5. 维护者能够清楚回答“这个维度 / provider / orchestrator 责任应该去哪里改”
6. AI task 可以被分配到有边界的模块/文件，而不是继续落到 3k–6k 行 monster 文件
7. 旧 monolith 路径被删除，或只剩下极小且显式的临时 shim，并且带有明确删除计划

## 8. 当前实现状态（Current implementation status）

与本 PRD 直接相关的 brownfield 现状如下：

- `dimensions/` 已经暴露出一套 17 维文件布局，命名与概念分层总体上并不差
- 但这些 dimension 文件目前并没有真正掌握 main runtime execution truth path
- 大量 provider 获取、字段抓取逻辑、route 拼接与 execution wiring 仍然集中压在 `runtime/live_fetch.py` 与 `runtime/orchestrator.py` 中
- 当前真正完成 live 实现的维度主要是 `D1/D2/D7/D10/D12/D16/D17`
- 其余很多维度仍主要停留在 placeholder、partial scaffold 或 non-live shell 状态

这意味着：项目表面上已经有一套维度层外形，但其底下的 runtime substrate 还没有被组织成一个清晰、可扩、能够承载完整 17 维体系的执行底座。

## 9. 剩余范围内工作（Remaining in-scope work）

本 PRD 范围内剩余要完成的工作是：

1. 定义并搭建一个能清晰承载全部 17 个维度的 runtime substrate
2. 把当前已完成 live 的维度（`D1/D2/D7/D10/D12/D16/D17`）迁移到这个 substrate 上，作为第一批验证波次
3. 让尚未 live 完成的维度在新结构下也拥有显式、非 monolith 的 runtime ownership slot，而不是继续等待未来被随手塞回巨型文件
4. 去除或严格压缩“巨型 runtime monolith 文件才是真正执行真相路径”的现状
5. 收敛到一个最终单一 canonical runtime 结构，避免长期新旧双轨维护负担

## 10. 验收标准（Acceptance criteria）

只有当以下条件全部成立时，本 PRD 才算被满足：

1. 新的 runtime substrate 对完整 17 维体系提供了清晰且统一的承载能力
2. 尚未 live 完成的维度，在新结构中也有显式 runtime ownership slot，而不是留给未来临时插回 monolith
3. 当前已完成 live 的 `D1/D2/D7/D10/D12/D16/D17` 已迁移到重构后的 substrate 上，并且其对外有意义的运行时行为得到保留或被显式协调说明
4. 每个 live 维度都有清晰、无歧义的 runtime execution entrypoint 与 responsibility owner
5. 不再存在某个单一 runtime ownership 文件，继续充当多个无关职责的隐式执行真相
6. 最终 runtime 状态只有一个 canonical ownership path，不给维护者留下长期“新旧到底改哪边”的歧义
7. 与当前 giant-file runtime 组织相比，新的结构实质性提升了人类与 AI 的局部推理能力

### 架构评审收口标准（Architect-review closure criteria）

只有当以下 outcome-level 条件全部成立时，才视为 architect 关切已经真正收口：

- runtime execution ownership 不再模糊地分裂在 giant central runtime files 与 per-dimension surfaces 之间
- provider calling、governance、dimension assembly、orchestration 各自都有显式 responsibility boundary
- 新增或维护一个 non-live dimension slot，不再需要去 monolithic central runtime file 里补隐藏执行逻辑
- live-dimension migration 能基于 documented behavior baseline 做验证
- 最终状态不保留永久 duplicate runtime truth paths

## 11. 用户 / 操作者故事（User / operator stories）

### 操作者故事 1
作为 `finance-data-collector` 的维护者，我希望 runtime substrate 能清晰承载整个 17 维体系，这样未来扩展维度时，不需要再把逻辑继续塞回巨型 runtime 文件。

### 操作者故事 2
作为维护者，我希望当前已经 live 的维度在 runtime substrate 重构过程中保持外部行为稳定，这样架构可以升级，但不会静默破坏已有可信输出。

### 操作者故事 3
作为 AI-assisted implementer / reviewer，我希望 runtime 职责被拆成边界清楚、可局部理解的模块，这样局部修改与局部验证才真正可做，而不是继续对 3k–6k 行文件进行脆弱的整体推理。

### 操作者故事 4
作为维护者或 AI implementer，我希望常规的 dimension/provider 改动都能停留在 bounded files/modules 内完成，而不是跨 giant central runtime files 反复修改，或者继续依赖某个单文件同时长期拥有 provider calling、dimension assembly、orchestration 与 persistence wiring 等无关职责。

## 12. Pressure-pass 结论

这次重构并不是因为“看着不爽”才做，而是已经有明确的操作性证据表明：当前 runtime monolith 结构正在主动伤害后续开发质量，尤其是在 AI-assisted execution 场景下。因此，runtime modularity 不是锦上添花的整理动作，而是后续可靠开发的前置条件。
