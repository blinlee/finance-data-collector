# Finance Data Collector V3 维度重建设计

- 日期：2026-04-24
- 项目：`finance-data-collector`
- 文档类型：面向当前仓库的重建设计 / spec
- 状态：待评审草案
- 范围：只覆盖当前仓库状态下的维度实现及其直接消费链
- 设计依据：
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - 当前仓库 `src/finance_data_collector/` 与 `tests/` 真实代码状态

---

## 1. 文档角色

这份文档定义的是一份**针对当前 `finance-data-collector` 仓库的干净重构式改造设计**，其唯一实现准绳是 V3 冻结字段。

它**不是**整体平台重设计，不是总体框架替换，也不是重新开启顶层产品架构讨论。

本文只回答六件事：

1. 哪些维度保留改造，哪些维度删除重建；
2. 在真正重建前，哪些仓库层必须先经过深度审计；
3. 什么东西必须删，不能继续打补丁；
4. 顶层 runtime 脚本与 tests 应如何陪绑重写；
5. 正式改造应按怎样的阶段顺序推进；
6. 成功的硬验收标准是什么。

---

## 2. 唯一权威基线

### 2.1 V3 是唯一实现准绳

本轮改造的唯一权威基线是：

- V3 冻结字段；
- V3 字段层级；
- V3 主文件与 sidecar 归属；
- V3 冻结技术栈；
- V3 冻结 route / function / 方法链。

这轮之后，仓库里不能继续并存三套真相：

- 文档一套；
- 代码一套；
- tests 再护着另一套。

实现真相必须收敛到 V3。

### 2.2 冻结 route 默认具有约束力

冻结 route 必须被视为强约束。

只有在开发过程中拿到明确证据，证明以下任一情况时，才允许回到设计层重新裁决：

1. 冻结 route 本身写错；
2. 目标接口已不可用；
3. 现实中无法从该冻结 route 拿到目标数据。

在没有这种证据的前提下，开发者**不得**：

- 静默改 route；
- 偷换相邻 endpoint；
- 用本地拼值替代 provider 真值；
- 把 local derived 伪装成 provider 直出。

---

## 3. 范围与非目标

## 3.1 本轮纳入范围

本轮只覆盖：

- 维度实现本体；
- 与这些维度直接相关的 provider route；
- 消费这些维度输出的 runtime 装配与 handoff 代码；
- 验证这些输出的 tests。

主审代码范围：

- `src/finance_data_collector/dimensions/`
- `src/finance_data_collector/providers/`
- `src/finance_data_collector/runtime/`
- `src/finance_data_collector/cli.py`
- `tests/dimensions/`
- `tests/providers/`
- `tests/runtime/`
- `tests/e2e/`
- `tests/cli/`

次级范围，仅在审计证明其会实质阻碍 V3 重建时，才升级纳入：

- `src/finance_data_collector/models/`
- `src/finance_data_collector/resolve/`

## 3.2 本轮明确不做

本轮**不做**以下事情：

- 重新设计整体平台架构；
- 重新讨论顶层框架范式；
- 借机做全仓无边界 code style 优化；
- 为历史兼容背锅，只因为它“以前存在”；
- 在本轮里顺手恢复 D11；
- 用 placeholder、假 payload、伪 live 输出把 artifact 伪装完整。

---

## 4. 维度处置策略

## 4.1 保留改造组

以下维度进入**保留改造组**：

- D7
- D10
- D12
- D16
- D17

这里的“保留改造”含义非常明确：

**保留的不是旧代码，而是维度职责。**

被保留的是：

- 维度身份；
- V3 冻结职责；
- V3 冻结字段目标；
- 已验证的真实来源 route 家族。

不会自动保留的包括：

- 当前文件骨架；
- helper 函数；
- route wrapper；
- tests；
- runtime adapter；
- 旧 contract 假设。

只要这些内容违反 V3、伪造 source truth、或者会污染后续实现，都可以删。

## 4.2 删除重建组

以下维度进入重建模式：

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

这批维度不应被当成“修补候选”。默认应视为不可信，除非直接按 V3 重建。

对 D13 需要补一个明确说明：

- 当前仓库里看起来并没有值得保留的 D13 现成实现，也没有明确的 D13 专属 tests 资产；
- 因此 D13 在本轮实际动作上，更接近“在排毒阶段继续保持缺失，等轮到第三批时再正式重建”；
- 而不是为了形式完整，硬做一个字面意义上的“先删再建”动作。

## 4.3 本轮只删除、不重建

- D11

D11 在本轮中的正式处理是：

- 删除当前实现；
- 删除与 D11 绑定的 tests 与兼容逻辑；
- 本轮不重建；
- 不允许“顺手一起做”；
- 后续单独开一条设计线重新定义。

---

## 5. Phase 0 深度审计

在任何重建开始之前，仓库必须先经历一轮独立的 Phase 0 深度审计。

这轮审计不是泛化 code review，它只服务 V3 重建裁决。

### 5.1 审计目标

Phase 0 必须审四件事：

1. **冻结一致性审计**  
   当前实现是否真的匹配 V3 字段、层级、artifact 形态与 route 归属？

2. **真实性审计**  
   当前值是否真的来自目标真实接口与 route，还是 placeholder、mock、编造值、只对 shape 的伪输出？

3. **污染源审计**  
   哪些文件、helper、tests、顶层 adapter 会把错误 contract 继续教给后续实现？

4. **可保留资产审计**  
   哪些资产确实值得保，因为它们同时满足 V3 一致、来源可追、且不会污染后续开发？

### 5.2 审计输出

Phase 0 必须至少输出四份显式结果：

1. 可保留资产清单；
2. 保留改造资产清单；
3. 直接删除清单；
4. 必须陪绑重写的 runtime 脚本与 tests 清单。

没有这四份输出，不应进入后续重建阶段。

---

## 6. 判死刑标准：什么必须删而不是修

这轮改造必须有硬删除标准。只要命中这些条件，就默认删，而不是补。

## 6.1 维度级判死刑标准

只要满足以下任一情况，就应直接删并重建：

### A. 字段骨架偏离 V3

例如：

- 字段层级错误；
- 主文件与 sidecar 归属错误；
- JSON 与 digest-first 边界错误；
- 把不该是主输出的字段当主字段保留。

### B. route / function 使用失真

例如：

- 实现使用的不是冻结 route；
- 用本地拼值冒充 provider 输出；
- provider 直出与 local derived 混成一团；
- 为了让输出看起来完整而偷换 route。

### C. 真值不可证

例如：

- 来源 route 无法追溯；
- helper 把 fetch provenance 洗平；
- 值看起来像真的，但本质是 mock 或编造；
- 运行时无法证明字段到底来自哪里。

### D. 会污染后续实现心智

例如：

- 文件名很正规，但语义是错的；
- helper 结构会诱导后续继续沿错误 contract 开发；
- 当前代码比起资产，更像误导模板。

## 6.2 test 级判死刑标准

出现以下情况的 tests 默认直接删：

- 只验 shape，不验 source truth；
- 编码的是旧 contract，而不是 V3；
- 接受 placeholder 或 fake payload；
- 充当低真实性实现的合法性背书。

## 6.3 runtime / 顶层脚本判死刑标准

当顶层 runtime 或 CLI 文件出现以下情况时，应进入重写，而不是继续补：

- 它们在制度化污染维度 contract；
- 它们把 route / source provenance 洗平；
- 它们严重依赖没有冻结依据的历史兼容补丁；
- 它们帮助假输出看起来像正式 artifact。

---

## 7. 保留改造组原则

对 D7、D10、D12、D16、D17，统一遵循一条总原则：

> 保留维度职责，不保留旧代码骨架。

### 7.1 五个保留维度的共同规则

1. **先重建真实 route 链，再做字段装配。**  
   不允许先把 schema 拼好，再去发明数据。

2. **local derived 必须显式标识。**  
   绝不允许伪装成 provider 直出。

3. **允许维度内部大面积删除。**  
   即使维度属于保留组，其内部 helper、tests、adapter 也完全可以大删。

4. **不允许 placeholder 补齐。**  
   partial 可以接受，编造不行。

### 7.2 分维度改造意图

#### D7
保留“市场结构类线索”这个正式职责，围绕北向/南向、两融、龙虎榜、席位、股东增减持、质押等冻结子类重建严格边界。

#### D10
保留研报 / 机构 / 评级 / 盈利预测这个维度职责，但前提是 source chain、digest-sidecar 关系与证据边界全部重建干净。

#### D12
保留 D12 作为正式元数据与规则层，而不是杂物间维度。必须围绕行动 / 日历 / 制度元数据收紧。

#### D16
保留 D16 作为外部宏观 / 政策 / 地缘 digest-first 上下文层，围绕真实 Jin10 与批准的 search-backed 证据链重建，并保留 honest 的 section coverage / uncertainty 表达。

#### D17
保留 D17 作为全球 regime / factor-board 维度，逐条重建冻结 legs：股指、股指期货、波动率、外汇、利率、商品、ETF flows、relative value factors。

---

## 8. 删除重建组原则

对 D1、D2、D3、D4、D5、D6、D8、D9、D13、D14、D15，仓库必须按“当前没有可信实现”来处理。

### 8.1 删除范围

对每个删除重建维度，至少清三层：

1. 维度本体实现；
2. 为该实现背书的直接 tests；
3. 顶层 runtime 中仅为兼容旧脏 shape 存在的分支。

### 8.2 重建顺序

建议顺序如下：

#### 第一批：硬骨架结构化维度
- D1
- D2
- D3
- D4
- D5
- D6

#### 第二批：上下文与 narrative 支撑
- D8
- D9

#### 第三批：条件性与特殊维度
- D13（当前在实际意义上可视为缺失项；排毒阶段继续保持缺失，到这一批再正式重建）
- D14
- D15

D11 明确排除在外。

---

## 9. 顶层 runtime 与 tests 的陪绑重写策略

如果维度重建了，但污染 runtime 和污染 tests 还在，仓库就会被拉回老路。

## 9.1 runtime 重写目标

重点候选包括：

- `runtime/orchestrator.py`
- `runtime/live_fetch.py`
- `runtime/explain.py`
- `runtime/handoff.py`
- `runtime/shared_snapshot.py`
- `runtime/rule_packet.py`
- `cli.py`

凡是这些文件存在以下问题，就应重写：

- 承接污染 contract；
- 抹掉 route/source provenance；
- 维持本该随着旧维度一起死掉的兼容分支；
- 帮助低真实性 artifact 看起来像正式输出。

## 9.2 tests 的新角色

重建之后，tests 不能再只是证明“仓库能吐出一个 shape”。

tests 必须真正证明：

1. 冻结字段一致；
2. route/source truth 成立；
3. 数据真实、新鲜、正确；
4. partial / missing / unresolved 能被诚实表达。

## 9.3 tests 的重写结构

建议按三层重建：

1. 先删污染性背书 tests；
2. 再重建维度 contract + route/source truth tests；
3. 最后补少量可信 e2e 校验。

---

## 10. 阶段化执行计划

## Phase 0 — 深度审计

输出：

- 可保留资产；
- 保留改造资产；
- 直接删除对象；
- 必须陪绑重写的 runtime/tests。

这一步没做完，不进入正式重建。

## Phase 1 — 排毒删除

动作包括：

- 删除删除重建组旧实现；
- 删除 D11，且不重建；
- 删假 tests；
- 删 placeholder / fake payload 逻辑；
- 删顶层兼容旧脏 contract 的补丁链。

## Phase 2 — 保留改造组重建

建议顺序：

1. D16
2. D17
3. D12
4. D10
5. D7

## Phase 3 — 删除重建组重建

建议顺序：

1. D1 / D2 / D3 / D4 / D5 / D6
2. D8 / D9
3. D13 / D14 / D15

D11 全程排除。

## Phase 4 — 验收与冻结

验收要覆盖：

- V3 一致性；
- route 正确；
- 真数据；
- 新鲜数据；
- 正确数据；
- honest failure；
- 顶层消费链干净；
- tests 可信；
- D11 干净排除。

---

## 11. 硬验收标准

本轮成功**不是**看“仓库能不能输出 artifact”。

成功必须同时满足以下要求。

### 11.1 route 正确

实现必须使用 V3 冻结 route / function / 方法链，除非开发明确证明冻结 route 客观失效或写错。

禁止静默改 route。

### 11.2 数据真实

输出必须由真实 endpoint 数据支撑。

明确禁止：

- placeholder；
- 假 payload；
- 编造字段值；
- 用静态 fixture 假装 live 输出；
- 只在 shape 上看似完整、实则不真的结果。

### 11.3 数据新鲜

系统不得拿过期缓存或历史样例冒充当前 live 数据。

### 11.4 数据正确

字段值必须在以下方面语义正确：

- target；
- market；
- timestamp；
- 单位；
- route family；
- provider 直出与 local derived 的归属。

### 11.5 honest failure

如果数据无法完整拿到，系统必须用冻结好的 partial / missing / unresolved / uncertainty 结构如实表达。

不能编造完整性。

### 11.6 顶层消费链干净

runtime 输出必须保留 provenance，而不是把来源洗平。顶层装配链不能继续制度化历史污染 contract。

### 11.7 test 体系可信

测试全绿必须代表 truth alignment，而不只是 shape 合法。

### 11.8 冻结设计是最终验收准绳

最终验收必须以 `finance-data-collector-final-freeze-V3.md` 为硬基线，覆盖字段、route、artifact 归属与语义边界。

验收时必须把每个已重建 surface，明确映射回对应的 V3 设计段落与字段矩阵，而不能只看本地 task 输出或 tests 是否通过。

也就是说，reviewer 在逐项验收时，至少要问清：

- 这个 surface 由 V3 的哪一节定义；
- 它受哪些冻结字段矩阵条目约束；
- 它受哪些冻结 library / provider / function-chain 规则约束；
- 代码、tests、runtime 输出是否真的逐项符合这些冻结要求。

如果代码和 tests 绿了，但已经偏离冻结设计，仍应判定为未验收通过。

### 11.9 验收必须落到 schema 级，而不只是维度级

验收必须落到 schema 级，而不是停留在“这个维度大体做出来了”的粗粒度口径。

对每个重建维度，代码与 tests 都必须证明：

- 必需的冻结字段确实存在；
- 字段名与嵌套层级符合冻结 schema；
- 字段归属正确（`provider-direct` / `local-derived` / runtime contract field）；
- applicable / partial / missing / unresolved 语义被保留；
- 对 digest-first 维度，schema 细节被放进正确的 sidecar / index / metadata surface，而不是从设计里悄悄丢失。

如果冻结字段矩阵没有被真正落实，就不能用“维度基本实现了”来糊弄过关。

### 11.10 对无法实现的冻结要求，必须产出 evidence packet

如果某条冻结要求现实中无法实现，仓库不允许静默缩 scope。

相反，必须产出明确的 evidence packet，至少覆盖：

- 哪个冻结字段或 route 无法落地；
- 实际尝试过的实现路径；
- 证明 blocker 的 provider/runtime 证据；
- 当前采取的准确 fallback 行为；
- 如果 V3 本身有误，建议怎样修正文档。

没有这份 packet，“做不出来”不能作为合法收口理由。

---

## 12. 成功条件与明确不算成功的情况

本轮只有在仓库进入以下状态时才算成功：

- V3 成为唯一实现真相；
- route/source truth 可追溯；
- 每个保留或重建的维度，落下来的数据都必须对其声明的目标 / 时间窗口保持真实、正确、新鲜；
- 任何保留或重建维度，都不允许靠复用历史样本、陈旧快照、缓存的伪实时 payload，或任何伪装成当前 runtime truth 的陈旧数据来通过验收；
- 旧污染链被清掉；
- 顶层 runtime 已干净到不会继续教错语义；
- tests 在保护真实性，而不是给假实现发绿灯；
- D11 已被干净移出本轮。

以下情况都**不算成功**：

- 代码更复杂了，但没有更真实；
- artifact 仍依赖假数据或旧缓存；
- route truth 仍然说不清；
- runtime 还是以旧 contract 兼容为主；
- D11 偷偷回流进本轮；
- 仓库只是“能跑”，却不满足 source-truth 验收。

---

## 13. 推荐交付物

这份设计应进一步产出以下正式资产：

1. 1 份主设计 / spec 文档；
2. 1 组 Phase 0 审计裁决包；
3. 1 组按维度拆分的重建裁决包；
4. 1 份最终验收 checklist；
5. 1 份明确的 out-of-scope 清单（包括 D11）。

这些交付物的作用，是让 implementation planning 基于可治理资产，而不是模糊意图启动。

---

## 14. 最终设计声明

这次改造不是一次“代码美容”。

它是一次围绕 V3 冻结维度展开的**仓库排毒 + 真值恢复工程**。

其治理原则是：

> 凡是假的、脏的、误导性的、伪完整的，都删；凡是重建，都必须建立在 route 正确、数据真实、数据新鲜、数据正确的基础上。
