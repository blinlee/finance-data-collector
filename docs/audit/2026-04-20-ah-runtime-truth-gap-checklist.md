# A/H Runtime Truth 缺口清单（对齐 remediation spec + v2 三件套 + final closure audit）

- Date: 2026-04-20
- Project: `finance-data-collector`
- Purpose: 把当前整改 spec、v2 三件套、以及 final spec closure 暴露出的现实问题压成一份可执行清单；同时明确哪些 placeholder/classifier 方向不应继续扩张。
- Inputs:
  - `docs/superpowers/specs/2026-04-20-ah-runtime-truth-remediation-design.md`
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
  - `docs/audit/2026-04-20-ah-runtime-truth-remediation-final-spec-closure.md`

---

## 1. 先把方向钉死：当前真正的问题是什么

当前问题 **不是**：
- D13 没收口
- truth 字段还不够漂亮
- docs 还没完全同步
- placeholder/demo/sample 识别逻辑不够多

当前问题 **是**：

> 默认 A/H runtime 还没有恢复成“真实 provider fetch → 真实维度构建 → 可外部校验 → 带 freshness 语义 → 可喂下游 packet”的主链。

当前已经做到的，主要是：
- 拆掉 fake representative/demo 成功路径
- 让 `source_gap` / `not_applicable` / D13 truth 更诚实
- 修复 handoff/docs/smoke 的表面一致性

这属于：

> 把系统从“假完成”纠偏成“诚实未完成”

但还 **不等于**：

> 已恢复真实数据运行时

---

## 2. 大哥当前真实需求（作为后续改造总原则）

### 2.1 不要把 placeholder / representative classifier 做成长期主方案

不应继续沿着下面这条路扩张：
- 针对 placeholder/sample/demo 文本不断加 classifier
- 针对结构 shape 不断加本地硬校验
- 通过“看起来像不像假数据”的规则来决定 runtime truth

原因：
1. 方向跑偏：真正该恢复的是 provider 主链，不是文本刑侦
2. 易脆弱：provider / payload 稍有变化就可能误伤真数据
3. 易屎山：classifier/sanitizer/guard 越堆越多，后续难维护
4. 错位：真假判断的第一依据应该是 **是否真实执行了正经 provider fetch**，不是本地文案判别器

### 2.2 长期正确方案

长期正确方案应当是：
- 把真实 provider fetch 主路径接通
- builder 消费真实 fetch 输出
- 真失败就诚实失败
- 真不适用就诚实 not_applicable
- truth 主要由 **source/execution provenance** 决定，而不是由“内容看起来像不像样本”决定

### 2.3 placeholder/classifier 的定位

当前已有 classifier/sanitizer 最多只能视为：
- 过渡性止血
- 纠偏假实现的临时护栏

不能继续升级成长期架构核心。

---

## 3. 按 spec / v2 / audit 对齐后的总缺口

下面不是按“最近改了什么”排，而是按真正工程主线排。

### G1. 默认 runtime 仍未恢复真实 provider execution 主链（最高优先级）

#### Spec / v2 对应
- remediation spec §5.2 / §6.2 / §7 Phase 1-3 / §9.1 / §10
- PRD v2：冻结的是多市场数据底座与各维度主选技术栈，不是 source_gap-first demo runtime
- contract v2：`dimensions/*` / `shared_snapshot` / `rule_packet` 是 execution handoff，不是空壳展示
- D16/D17 supplement：明确要求 real source family / provider composition

#### 当前 reality
- 代表性运行 `600519` / `00700.HK` 仍几乎全是 `source_gap`
- D1/D2/D3/D4/D5/D8/D14 未恢复 real fetch-backed 主链
- D6/D7/D12 也未恢复 execution-backed 主链
- D9/D10/D11/D16/D17 保住了结构与 honest partial/source_gap，但没有恢复真实上游取数

#### 这说明什么
当前系统更像：
- honest empty runtime
- route/governance skeleton
- builder shell

而不是：
- real collector runtime

#### 下一步应该做什么
1. 对 A/H scope 的核心维度，逐个接入真实 adapter execution
2. orchestrator 默认主路径必须真正调用 adapter，而不是只构 route / cleaner / truth shell
3. 先恢复 Phase 1 核心 spine，再做 Phase 2 / Phase 3

---

### G2. truth 仍未真正绑定到“已执行 provider fetch”

#### Spec / v2 对应
- remediation spec §5.3 / §6.3 / §9.2

#### 当前 reality
- `provider_attempts`
- `attempted_providers`
- `runtime_mode=real_fetch`

仍带有“计划即执行”的合成痕迹。

也就是：
- route 有了
- cleaner 有了
- provider id 出现了

但不等于：
- 真请求发出去了
- 真响应回来了
- 真失败/真不足/真 fallback 被记录了

#### 这和大哥需求的关系
这是当前最该收的方向：

> source-of-truth 应该是 provider execution provenance，
> 不是 classifier 逻辑，更不是 route metadata。

#### 下一步应该做什么
1. `provider_attempts` 只能从真实 adapter execution 事件生成
2. `runtime_mode=real_fetch` 只能在真实 fetch 发生后出现
3. route metadata / cleaner 不得再冒充 execution fact

---

### G3. `rule_packet` 仍是壳，不是可用 handoff

#### Spec / v2 对应
- remediation spec §5.4 / §6.5 / §9.4
- PRD v2 §3.3 / §3.4：packet 是给多大师分析链路吃的 execution handoff
- contract v2：`masters/<master_id>/rule_packet.json` 是 canonical artifact，不是装饰

#### 当前 reality
- `sub_analyses = []`
- `key_metrics = []`

packet 仍基本只是 dimension state wrapper。

#### 这说明什么
handoff 壳子是有了，truth 对齐也做了一部分，
但“给下游真正可消费的信息”没有恢复。

#### 下一步应该做什么
1. 从真实维度输出中回填 `key_metrics`
2. 从 contract-authoritative fields 生成 `sub_analyses`
3. 让 packet 真正服务下游，不再只是 state plumbing

---

### G4. external truth / freshness guardrail 仍未落地（release-blocking）

#### Spec / v2 对应
- remediation spec §8 / §9.7 / §10

#### 当前 reality
- 缺 `tests/e2e/test_external_truth_validation.py`
- 没有形成可审计的外部现实核验证据
- README / quickstart / 部分 e2e 还把“大量 source_gap”当代表性成功基线

#### 这说明什么
当前系统还没有能力证明：
- 这是对的 symbol/topic
- 这是对的 current/recent window
- 这和外部现实一致
- freshness 可被审阅

#### 下一步应该做什么
1. 建立 external-truth validation harness
2. 至少 1 个 A 股 + 1 个港股 representative run 做外部核验
3. 把 freshness 语义明确落在 artifact / evidence 上
4. 把“大量 source_gap 也算代表性成功”的旧 baseline 彻底废掉

---

### G5. final verification / operator baseline 仍和集成后的 reality 不完全对齐

#### Spec / plan 对应
- final closure audit 提到 plan Task 7 / Task 8 指令与实际 CLI 不完全一致

#### 当前 reality
- plan 里还出现 `--root-dir`
- 实际 CLI 是 `--out`
- 某些 pytest 调用路径与当前环境不一致

#### 这说明什么
最终 verification 还不够可复演、可审计。

#### 下一步应该做什么
1. 更新 final verification 命令为当前 repo 真实入口
2. 固化可复演的一组命令
3. 让 reviewer/操作者不需要猜入口

---

## 4. 哪些现有逻辑值得重点排查 / 收缩

这部分不是说立刻全删，而是明确：

> 后续如果继续演化，应该优先审计这些“placeholder/classifier/sanitizer 型逻辑”是否越界、是否本末倒置。

### C1. `providers/ah_public.py` 中的 placeholder scrubbing / clean_public_mapping* 家族

#### 风险
- 这类逻辑在 Task 3/4/5 阶段用于止血是有价值的
- 但如果后续继续承担“真假判断主核心”，就会变成脆弱硬编码层

#### 建议
- 保留为过渡性护栏
- 不再继续把更多业务语义塞进去
- 长期应降级为“异常数据兜底层”，而不是主 truth 引擎

### C2. 各 dimension builder 内对 representative/sample/demo/meta-only shell 的本地判定

涉及但不限于：
- D1 / D2 / D5 / D8 / D14
- D9 / D10 / D11 / D16 / D17
- D6 / D7 / D12

#### 风险
- 如果 builder 里散落越来越多 “字段像不像 measurement” / “内容像不像 placeholder” 的特殊逻辑，后面会越来越难维护

#### 建议
- builder 的长期职责应回到：消费真实 provider 输出并做结构化
- 不要继续扩大本地“真假文本识别”范围

### C3. route metadata → attempted truth 的推导逻辑

涉及但不限于：
- `runtime/orchestrator.py::_dimension_execution_truth`
- `providers/governance.py`
- `providers/registry.py`

#### 风险
- 这是“计划即执行”幻觉的核心来源

#### 建议
- 后续优先替换成真实 execution event 驱动

### C4. e2e / quickstart / README 中把 degraded source_gap baseline 写成 success baseline 的逻辑

#### 风险
- 会把“诚实未完成”重新包装成“代表性成功”

#### 建议
- 后续明确改成：
  - 去假实现完成 ≠ 主目标完成
  - 真正代表性成功 = 外部可校验的 real fetch output

### C5. 任何继续新增的 placeholder classifier / representative detector

#### 总体建议
除非是为了临时封堵旧假实现回流，否则：
- 默认不再新增
- 新需求优先问：能否通过真实 provider execution provenance 解决
- 若不能，再说明为什么必须短期加护栏

---

## 5. 当前可接受的“保留”与不可接受的“扩张”

### 可以保留
1. 作为过渡性护栏的少量 sanitizer / cleaner
2. 作为 anti-regression 的少量 smoke/assertion
3. 作为 honest fallback 的 empty/source_gap/not_applicable 语义
4. D13 这类 contract-level 显式收口

### 不应继续扩张
1. 继续大量新增 placeholder classifier
2. 继续以“内容像不像样本”作为 runtime truth 主判断依据
3. 继续把 source_gap baseline 文档化为代表性成功
4. 继续把 route plan / metadata 当 execution fact

---

## 6. 下一轮工程主线（按优先级）

### P0 — 恢复真实 provider fetch 主链
- 为 Phase 1 核心 A/H 维度接入真实 fetch adapter
- orchestrator 默认路径真正调用它们
- provider_attempts 从 execution event 生成

### P1 — 恢复 Phase 2 / 3 真数据输入
- D6/D7/D12/D15
- D9/D10/D11/D16/D17
- 明确哪些是 real fetch，哪些是 real partial，哪些是 gated

### P2 — 让 `rule_packet` 真可用
- 回填 `key_metrics`
- 回填 `sub_analyses`
- 对齐 contract-authoritative downstream semantics

### P3 — external truth / freshness guard
- 新建 `tests/e2e/test_external_truth_validation.py`
- 形成 reviewer 可复核的 A 股 / 港股样本 evidence
- 让 freshness 可被审阅

### P4 — 收缩 placeholder/classifier 依赖
- 盘点现有 sanitizer/classifier 分布
- 明确哪些只是临时护栏
- 防止它们演化成主架构

---

## 7. 一句话总判断

当前系统已经完成了：

> **把“假完成 runtime”纠偏成“诚实未完成 runtime”**

但还没有完成：

> **把“诚实未完成 runtime”推进成“真实 provider-backed、可外部校验、带 freshness 语义、可喂下游 packet 的 A/H 默认运行时”**

后续工程主线应当围绕：
- 恢复真实 fetch
- 恢复 provenance
- 恢复 packet 内容
- 落 external truth / freshness

而不是继续扩张 placeholder/classifier 逻辑。
