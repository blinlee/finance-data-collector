# V2 Trilogy vs A/H P1 Spec Gap Review

## Verdict
- Patch Recommended
- 当前 P1 spec 的产品形态判断基本正确，但有几处 v2 已冻结、且会直接影响 implementation planning 的 runtime contract / D16-D17 建模点被抽象得过头，建议补一轮小型冻结补丁。

## Missing or Under-Specified Design Points

### Gap 1: Shared asset 的生命周期与职责边界没有冻结到足够可规划
- V2 source: `2026-04-18-multi-market-execution-artifact-contract-v2.md` / `5.1 shared_canonical_identity_registry.json` / `5.2 request.json` / `5.3 artifact_index.json` / `5.4 shared_snapshot.json`; `2026-04-18-multi-market-data-stack-prd-v2.md` / `8.2 运行时主对象的分工` / `8.3 identity 单一真源`
- What v2 already established:
  - `shared_canonical_identity_registry.json` 是 run 外共享真源，不属于单次 run 私有产物。
  - 写入责任属于 `identity builder / adapter onboarding`，artifact builder / packet builder / child 默认只读。
  - `request.json` 仍是 fail-fast 的 run 输入定义，`tickers` 只是输入柄，route / join / build 前必须先解析成 `canonical_id`。
  - `artifact_index.json` 不只是“有文件清单”，还承担 artifact inclusion、consumer routing、sources、as_of 等编排索引职责。
  - `shared_snapshot.json` 必须是共享分析视图，不能退化成只有路径的空 manifest。
- What current spec says:
  - `2026-04-19-finance-data-collector-ah-p1-design.md` / `9.1 Required shared assets` 与 `9.2 Artifact roles` 只保留了角色级描述；同时明确“names may evolve”与“shape evolution is allowed”。
  - `request` 被描述为 capture target / intent / time window / runtime options，但没有再冻结兼容输入柄、先 resolve 再 route/build、无默认补值等纪律。
- Why this is a real planning gap:
  - 仅保留“role”会让 planner 很容易把 shared registry 做成 run 内临时产物，或把 `request` / `artifact_index` / `shared_snapshot` 同时重塑成另一套更随意的对象。
  - 这会导致后续模块切分失真：resolve / registry / artifact build / snapshot build / packet build 的所有权边界不清，且容易把 `shared_snapshot` 做空。
- Recommendation:
  - Add to spec
  - 最少补一个 “Shared asset boundary” 小节，明确：registry 为 run 外共享真源；request 为 fail-fast 输入；artifact_index 至少保留 artifact inclusion/source/as_of/consumer-routing 语义；shared_snapshot 仍是 summary + refs 的共享视图，不是空 manifest。
- Severity: high

### Gap 2: Dimension artifact 的最小元信息、traceability、state-cause 保留要求被弱化成“minimum metadata”
- V2 source: `2026-04-18-multi-market-execution-artifact-contract-v2.md` / `4.4 通用 JSON envelope` / `7.2 D9 sidecar` / `7.3 D10 sidecar` / `7.4 D11 主文件与 sidecar` / `7.5 D16 主文件与 sidecar` / `7.6 字段级纪律` / `9.2 通用冻结纪律`
- What v2 already established:
  - 结构化维度至少保留 `schema_version / run_id / artifact_id / dimension_id / generated_at / target / time_range / coverage_status / sources / summary / data / missing_data_flags / uncertainty_flags` 这一层通用 envelope。
  - digest sidecar 不是随便附个索引：需要保留 `md_anchor` 回链、`coverage_status`、`derived_metrics` block、`uncertainty_flags`，以及 D11/D16 的 source coverage / topic / impact 等可解释字段。
  - v2 已经把“availability 结果”与“为什么这样”拆成 artifact 里的可保留证据，而不是只靠 CLI 口头解释。
- What current spec says:
  - `15.2 CLI -> artifact contract` 只写到 “minimum metadata / traceability / stable locating / preserve why available-gap-failed-inapplicable”。
  - `10.3 Dimension output modes` 只冻结了 structured-first 与 digest-first + sidecar index 两种模式，但没有再说 sidecar 至少要承担什么解释职责。
- Why this is a real planning gap:
  - “minimum metadata” 太抽象，planner 很容易只实现“能 locate 到文件”，但没有统一的 `coverage_status / sources / missing_data_flags / uncertainty_flags / md_anchor` 这一层。
  - 结果会是：artifact 可读，但 explainability、auditability、fallback cause retention 失真；D11/D16 特别容易退化成纯 Markdown 文本，无法给 CLI/read/explain 提供可靠裁片。
- Recommendation:
  - Add to spec
  - 不需要把 v2 全字段 schema 原样搬回，但至少应冻结一层 cross-artifact metadata reserve：run/target/dimension traceability、coverage_status、sources、state-cause flags、digest-sidecar back-link（`md_anchor`）与 `derived_metrics`/`uncertainty_flags` block 必留。
- Severity: high

### Gap 3: Master-facing / downstream handoff contract 被保留成了概念，但关键读取边界没有冻结
- V2 source: `2026-04-18-multi-market-data-stack-prd-v2.md` / `8.4 child 读取边界`; `2026-04-18-multi-market-execution-artifact-contract-v2.md` / `5.5 rule_packet.json` / `8.1 主纪律` / `8.2 设计目的`
- What v2 already established:
  - `rule_packet.json` 是 child master 的直接喂数文件。
  - child 默认先吃 packet，再参考 snapshot。
  - packet builder 可以读取 `shared_snapshot + selected dimensions` 来裁 packet。
  - child 不得自由扫描 `dimensions/` 全目录；若要读原始 evidence，只能读 `input_refs.artifacts` 白名单中的文件。
  - `artifact_index` 不是 child 的直接分析输入，`shared_snapshot` 也不是 child 的自由浏览入口。
- What current spec says:
  - `9.2 Artifact roles` 里把 `rule_packet` 定位成 reserved downstream handoff unit，可以 on-demand 生成，且不是 earliest P1 mainline acceptance 的 mandatory always-generated artifact。
  - 但 spec 没再把 child read boundary、artifact allowlist、artifact_index 非 child-input、snapshot 非 free-browse 这些纪律明确冻结下来。
- Why this is a real planning gap:
  - 现在的写法容易让 plan 退成：“先把 artifact 做出来，downstream 以后再说怎么读”。
  - 这会直接影响 packet builder、CLI locate/read、以及 future invest-analysis 对接的实现边界，最终可能变成 child 直接读 artifact tree，破坏 v2 原本已经收口的 handoff contract。
- Recommendation:
  - Add to spec
  - 增加一个精简但明确的 downstream boundary 小节：artifact_index 不是 child input；shared_snapshot 不是自由浏览入口；child 默认 packet/snapshot 主导；原始 artifact 读取必须走显式白名单 refs。
- Severity: high

### Gap 4: From-scratch runtime flow 只剩一句主线，缺少关键 build order / boundary
- V2 source: `2026-04-18-multi-market-execution-artifact-contract-v2.md` / `2.2 运行时文件树（推荐）` / `2.3 运行时主语分工` / `5.1-5.5` / `8 运行时读取边界`; `2026-04-18-multi-market-data-stack-prd-v2.md` / `8.2-8.5`
- What v2 already established:
  - 一个标准 run 至少隐含了：输入柄 resolve → canonical identity 对齐 → dimension artifact build → artifact_index / shared_snapshot 生成 → 必要时 packet build → child consumption 的顺序与边界。
  - D16 sidecar、shared snapshot、artifact index 都不是“最后可有可无的附件”，而是 runtime form 的一部分。
- What current spec says:
  - `13.1 Default path` 只有一条高层链路：`agent intent -> skill chooses command family -> CLI triggers from-scratch build/read action -> artifacts persist locally -> CLI returns lightweight result -> skill optionally performs drill-down`。
- Why this is a real planning gap:
  - 这个 flow 对产品说明足够，但对 implementation planning 不够，会让 planner 忽略 resolve / registry / indexing / snapshot assembly / packetization 这些 substrate 子阶段。
  - 结果是工作拆解容易只剩 CLI 命令和 builder 列表，而缺少真正的 runtime pipeline。
- Recommendation:
  - Clarify in plan
  - 在 spec 或后续 implementation plan 中补一版 6-8 步的标准 run sequence，明确哪些是必经阶段、哪些是按需阶段。
- Severity: medium

### Gap 5: D16 / D17 的关键建模与治理约束在当前 spec 里退成了模糊口号
- V2 source: `2026-04-18-d16-d17-supplement-design-v2.md` / `3.6 D16 main artifact 的 section skeleton` / `4.2 D17 必备子块` / `4.4 D17 phase 1 主骨架` / `4.5 D17 与 artifact contract 的对齐要求` / `7 D16-D17 phase 1 收口表` / `9 治理标签与默认处理语义` / `10 推荐补充资产`; `2026-04-18-multi-market-execution-artifact-contract-v2.md` / `6.2 D17 特别纪律` / `7.5 D16 主文件与 sidecar`
- What v2 already established:
  - D16 标准形态不是泛泛“macro digest”，而是 Markdown 主文 + phase-1 标准运行默认产出的 sidecar；sidecar 还要保留 `md_anchor`、`impact_channels`、`affected_markets`、`global_risk_bias`、`urgency_score` 等关键解释裁片。
  - D17 不是一句 “global regime board” 就算冻结了；它至少有 8 个 block、明确的多 provider 主骨架、`equity_indices.target_market`、bridge index 纪律、本地派生的 relative-value factors、exact `DXY` vs proxy 区分。
  - v2 还把 unresolved item 的默认处理与 provider governance 收口到了可规划层：`exact DXY history` / `VIX backup` / `Jin10 ETF flows` / `WTI/Nat Gas history` 各自有 activation policy；并建议 `D17_provider_priority_matrix.json` / `D17_provider_health.json` 这类治理资产。
- What current spec says:
  - `7.1-7.4` 只把 D16/D17 保留成 must-implement vocabulary；`10.3` 只区分 structured-first vs digest-first；`14` 给了通用 honesty/fallback discipline。
  - 但 spec 没再冻结 D16 standard-run sidecar、D17 八块骨架、bridge-index target_market、relative-value 本地派生责任、以及 unresolved item 的默认 activation policy。
- Why this is a real planning gap:
  - 这会让 implementation plan 产生一种“只要做出一个 D16 文本摘要、一个 D17 综合 JSON 就算完成”的误判。
  - 尤其 D17 最容易被做成模糊的大杂烩 context，而不是 v2 已经收口好的 cross-market factor board；D16 也容易丢掉 structured drill-down 与 impact traceability。
- Recommendation:
  - Add to spec
  - 最少补一个 D16/D17 planning annex：D16 main+sidecar baseline；D17 eight-block baseline + bridge-index semantics + local derived factors；并把 unresolved item activation policy 与 provider governance assets 写成明确 planning inputs。
- Severity: high

## Already Covered Well

- **D1~D17 全量设计词汇 + P1 delivery matrix**：当前 spec 没把项目偷降级成只做几个维度，这一点吸收得很好，且 `must_implement / conditional_must_implement / deferred_runtime` 的规划语言比 v2 更利于排期。
- **A/H scope 的显式收口**：当前 spec 把 primary market scope 明确收成 A-share / Hong Kong，同时保留 D16/D17 的全局上下文角色，边界比 v2 主文件更适合这轮 P1。
- **Thin CLI / local artifact truth / skill-backed product form**：这是对 v2 runtime 分层的一次有效产品化吸收，没有把 CLI 做成 stdout 数据湖。
- **D15 的 conditional semantics**：`not_applicable` 纪律被很好继承了，且在 target-family matrix 里写得比 v2 更清楚。
- **Representative target acceptance matrix**：这是当前 spec 的新增强项，把抽象维度矩阵落成了可验收的主线 proof obligation。

## Recommended Next Actions

1. **先补 shared assets + downstream boundary 两个小节**：把 registry/request/index/snapshot/packet 的生命周期、写读边界、child read discipline 冻住。
2. **补一个 minimal artifact metadata reserve**：不要回到重 schema，但要把 traceability / coverage / sources / missing-cause / uncertainty / digest back-link 明确下来。
3. **给 D16/D17 单独加 planning annex**：把 D16 standard main+sidecar、D17 eight-block baseline、bridge semantics、local-derived factors、activation policy 写成 implementation input。
4. **把 from-scratch runtime flow 扩成标准 build order**：至少让 resolve / build / index / snapshot / packetization 的阶段能直接变成任务树。
5. **保持当前 product-shape 决策不回退**：补 runtime 细节时，不要把 spec 又写回 v2 那种“所有字段都堆在主 spec 里”的形态，继续保持 substrate-first + CLI-thin 的主框架。
