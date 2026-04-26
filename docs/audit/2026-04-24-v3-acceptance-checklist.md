# 2026-04-24 V3 Acceptance Checklist

- Date: 2026-04-24
- Project: `finance-data-collector`
- Doc type: Phase 0 acceptance gate / fixed review form
- Status: ready for Task 2 / Task 3 evidence fill-in
- Authority chain:
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
  - `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`

---

## 1. 文档对象

- 给谁看：Phase 0 审计执行者、后续重建执行者、reviewer、最终验收人
- 解决什么问题：把“能跑”“像 live”“字段长得像”这类假通过排除掉，让后续 Task 2/3 只能沿着 V3 冻结口径收证、判定、删改

---

## 2. 使用方式

1. `phase0-audit-summary` / `route-proof-matrix` / `deletion-matrix` 负责先沉淀证据；本清单负责在证据齐备后做统一收口。
2. 审计过程中可并行维护本清单，但只有在三份证据文档已补齐后，才可将本清单标记为完成。
3. 每一项 gate 都要落到**可核对证据**：冻结文档位置、代码入口、provider route、测试约束、运行时产物。
4. 任何一项无法证明，都按 **不通过** 处理；不得用“看起来合理”替代证据。
5. 偏离冻结路由、字段语义或 artifact 主次边界时，必须在 `route-proof-matrix` 中留下例外审批位，不得悄悄在代码里改口径。

---

## 3. 全局验收门

| Gate | 必须证明什么 | 不通过表现 |
|---|---|---|
| 冻结权威门 | 所有判断都以 `finance-data-collector-final-freeze-V3.md` 为最高实现与验收权威；spec / plan / code / tests 不能另立口径 | 代码、测试、文档三套真相并存；用当前实现反向定义冻结口径 |
| route correctness gate | 每个维度字段族都能追溯到冻结 route / function / method chain；任何替换必须显式留痕 | 静默换路由、邻近 endpoint 代打、helper 洗掉来源 |
| freshness gate | 每个维度都明确“新鲜度判定依据”与“不得拿历史样本冒充当前结果”的规则 | 旧缓存、历史 fixture、上一轮 run 结果被当当前 live 输出 |
| real-data gate | 主产物字段来自真实 provider / 已声明的本地派生；不允许 shape-only 成功 | demo fixture、占位文本、伪 live JSON 通过测试或 CLI |
| correctness gate | 字段语义、单位、市场、时间戳、provider-direct / local-derived 边界与冻结口径一致 | 字段名对了但含义错、单位错、交易日/抓取时刻混用 |
| anti-fake gate | 对 placeholder / pseudo-live / fabricated route / undeclared local-derived 四类风险逐项检查 | 只验证 shape，不验证是否真实或是否诚实申报 |
| artifact ownership gate | JSON 主 / Markdown 主 / sidecar 索引 / packet 引用边界清楚，digest-first 维度不能被 sidecar 反客为主 | D9/D10/D16 被 JSON 索引冒充主产物；D13/D15 条件语义丢失 |
| honest-failure gate | `applicable` / `not_applicable` / `missing` / `partial` / `unresolved` 语义分开，并在产物中诚实表达 | 无法获取时硬凑全量、把不适用伪装成缺失、把 partial 包装成 available |
| runtime consumer chain gate | `orchestrator` / `live_fetch` / `shared_snapshot` / `rule_packet` / `artifact_index` 不得继续制度化旧脏 contract | 顶层 handoff 洗掉 provenance、兼容分支长期化、packet 继续输出污染语义 |
| test trust gate | 绿色测试必须代表真相对齐；测试要卡 route truth、freshness、honest failure，而不是只卡字段存在 | 老测试替脏实现背书；测试基线和最终 run 互相冲突 |
| D11 scope gate | 本周期必须明确 D11 为 delete-only；只能盘点删除面，不能偷偷恢复实现 | D11 继续参与 runtime vocabulary、测试、CLI 或被顺手“先保留” |

---

## 4. 分类检查清单

### 4.1 结构化 JSON 主维度（D1-D8、D12-D15、D17）

- 必须核对字段族，而不是只看维度名。
- 必须区分 provider 直出字段与本地派生字段。
- 必须给出 freshness 判定：快照、窗口、报告期、榜单日期、观察日期分别怎么算新鲜。
- 必须证明 runtime 产物没有把治理元数据误写成 provider 原生数据。

### 4.2 digest-first 维度（D9、D10、D16）

- Markdown 主文必须是主消费腿，sidecar 只能做索引、引用、裁片。
- `entries[]`、`source_breakdown`、`coverage`、`uncertainty_flags` 要同步检查。
- 必须证明摘要来自可追溯原始条目或已声明的本地聚合，而不是模型自由发挥。
- packet / snapshot / artifact index 不得把 sidecar JSON 当作唯一主 locator。

### 4.3 条件性维度（D13、D15）

- 先判 `applicable` / `not_applicable`，再谈 payload 是否 `full / partial / missing`。
- D13 在 A 股 phase-1 只允许保留 `applicability_context`，不得伪装成已有商品专项实体数据。
- D15 在无映射时必须显式 `not_applicable`，不得用空列表或空对象混过去。

### 4.4 保留但重建维度（D7、D10、D12、D16、D17）

- 保留的是维度责任、字段目标和真实路线，不是旧代码骨架。
- 允许大删 helper / adapter / tests；不允许为了“省事”保留污染 contract。
- 必须在 `deletion-matrix` 中列出哪些旧资产值得保留、哪些只会误导后续实现。

### 4.5 删除后重建维度（D1-D6、D8、D9、D13-D15）

- 默认按“不可信”处理，先做删除面审计，再进入重建。
- 必须列出维度实现、测试、runtime 兼容分支三层污染面。
- 任何“先 patch 一点再说”的建议，都必须被视为未通过本清单。

---

## 5. 共享层验收点

| 共享层 | 必查项 | 通过标准 |
|---|---|---|
| `providers/registry.py` / `providers/governance.py` | 默认 route、provider 激活规则、gated provider 语义 | 默认 provider 栈与冻结设计一致；gated / disabled / attempted 状态不被洗平 |
| `runtime/live_fetch.py` | 真实抓取主链、窗口配置、freshness 输入 | 真实 fetch 路径与 route proof 一致；无 fixture 兜底冒充 live |
| `runtime/orchestrator.py` | artifact locator、dimension state、packet 引用 | 顶层 locator 指向正确主 artifact；dimension state 诚实、无旧兼容脏口径 |
| `runtime/explain.py` / `runtime/handoff.py` | 摘要、解释、handoff 文案 | partial / gated / unresolved 能被看见，而不是被乐观文案抹平 |
| `runtime/shared_snapshot.py` / `runtime/rule_packet.py` / `models/*` | 合约字段、provenance、最小 identity | 共享对象不偷改冻结 contract；必要的 provenance 和最小 identity 仍在 |
| `tests/*` | route truth、freshness、honest failure、scope lock | 测试断言与最新冻结口径一致，且能阻止假通过回归 |
| `cli.py` | 暴露维度范围、状态文案、D11 排除 | CLI 不再暗示 D11 在本周期内可用；输出状态与真实覆盖一致 |

---

## 6. Phase 0 交付物收口要求

四份文档都必须可直接进入后续 Task 2 / Task 3：

1. `2026-04-24-v3-phase0-audit-summary.md`
   - 全 17 维都有行级收口
   - 每行都写清字段族验收门与反造假检查
2. `2026-04-24-v3-route-proof-matrix.md`
   - 每个维度字段族都给出冻结 route family、proof 方式、freshness 判据、local-derived 边界
3. `2026-04-24-v3-deletion-matrix.md`
   - 每个维度与共享层都写清默认处置、直接删除触发条件、可保留条件、伴随改写范围
4. `2026-04-24-v3-acceptance-checklist.md`
   - 作为后续每次审计 / 重建 / review 的固定入口，不随执行人主观变化

---

## 7. 通过 / 不通过定义

### 7.1 可判通过

- 17 维与共享层都有明确 gate；
- 没有把“待后续确认”伪装成当前通过；
- D11 删除范围锁定清楚；
- 任何例外都知道要去哪里留痕。

### 7.2 必判不通过

- 只有维度名，没有字段族 gate；
- 没有 freshness 判据；
- 没有反造假检查；
- 没有共享 runtime / test companion rewrite 范围；
- 继续允许 sidecar 夺走 digest 主文主腿；
- 继续允许旧 contract 以“兼容性”名义常驻。
