# 2026-04-21 Reviewer Gap Audit

## Executive Summary

本次审计基于 **spec + v2 三件套 + 前一轮 gap audit**，并直接核查了当前 worktree 的代码、测试与两组代表性 CLI run 产物（A-share `600519` / Hong Kong equity `00700.HK`）。

结论不是 FAIL，但也**不能判 PASS**。当前实现已经明显跨过了上一轮的关键门槛：

- D16 已经真正切回 **`jin10_public_macro` 主链**，并产出真实 Markdown digest + JSON sidecar；
- D17 已经回到 **`yfinance + fred + akshare + jin10_etf_flows + local_derived`** 的冻结 provider stack，且最终产物里保留了 `block_coverage` / `unresolved_items` / `provider_governance`；
- D16 / D17 的 external-truth tests 已经存在，不再只有 D1/D2；
- CN / HK 两个最终 run 中，`shared_snapshot` / `rule_packet` / `artifact_index` 对 D16/D17 的**truth state 已不再互相打架**：D16=`available`，D17=`partial`。

但剩余 gap 仍然足以阻止 PASS，主要集中在 **runtime handoff contract 收口不彻底**，不是“主链还没接上”。最重要的 5 个问题是：

1. **D16 仍未回到 digest-primary locator intent**：控制面与 handoff 面仍把 `D16_external_macro_events_index.json` 当成主 locator，而不是 Markdown 主文。  
2. **`rule_packet` 仍是 steady-state contract drift**：最终 packet 仍输出 `time_range = null`、`run_scope_ref` / `target_handle`，且 `input_refs.artifacts` 仍是对象列表而不是冻结 contract 的 `string[]` 语义。  
3. **D17 的 gated / unresolved 语义没有在顶层 handoff 面充分 surfaced**：`jin10_etf_flows` 的 gated 语义和各 block 的 partial/source-gap 主要埋在 `provider_attempts` / `dimension_matrix` / 全局 `uncertainty_flags`，而不是 `shared_snapshot.market_data.global_regime` / `rule_packet.sub_analyses.macro.global_regime`。  
4. **D17 `equity_indices` block truth 仍偏乐观**：代表性 run 中所有 index 的 `price_like` 窗口字段几乎都为 `null`，但 block 仍被判成 `available`。  
5. **测试基线尚未完全跟上现实**：仓内仍有测试显式断言 D16=`partial`，与当前最终 run 和 external-truth test 的 D16=`available` 相冲突，说明 CI guardrail 仍未完全收口。

**Final verdict: PARTIAL**。

---

## Audit Scope / Authority

### 权威依据（先读）

- `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
- `docs/superpowers/specs/2026-04-20-ah-runtime-truth-remediation-design.md`
- `docs/audit/2026-04-20-post-partial-truth-gap-audit.md`

### 重点核查代码 / 测试 / 产物

- `src/finance_data_collector/dimensions/d16_external_context.py`
- `src/finance_data_collector/providers/registry.py`
- `src/finance_data_collector/runtime/live_fetch.py`
- `src/finance_data_collector/providers/global_regime.py`
- `src/finance_data_collector/runtime/orchestrator.py`
- `src/finance_data_collector/runtime/rule_packet.py`
- `src/finance_data_collector/models/shared_snapshot.py`
- `src/finance_data_collector/models/rule_packet.py`
- `tests/dimensions/test_d16_external_context.py`
- `tests/dimensions/test_d17_global_regime_factor_board.py`
- `tests/e2e/test_external_truth_validation.py`
- `tests/runtime/test_orchestrator.py`
- `tmp/final5-cli-cn/runs/run_cn_equity_600519_20260421T023543062926Z_afcae293/...`
- `tmp/final5-cli-hk/runs/run_hk_equity_00700_20260421T023543150686Z_489ccc62/...`

### 审计边界

- 只看 **A-share + Hong Kong equity** scope；
- 只做审计，不做代码修改；
- 以**文档、代码、测试、最终产物**为准，不采信前一位实现者自述；
- 特别审 D16、D17、`rule_packet`、`shared_snapshot`、`artifact_index`、external-truth tests、代表性 CLI run。

---

## What is actually closed

### 1. D16 主链已经从“伪宏观快照”回到 Jin10 public-only digest-first 主链

v2 supplement 已冻结 D16 主链为 Jin10 public-only family，且主 artifact 必须是 Markdown digest，sidecar 是事件索引（`docs/2026-04-18-d16-d17-supplement-design-v2.md:126-156`，`docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:523-556`）。

当前代码已经基本回到该设计：

- `providers/registry.py:15-27, 192-202` 将 D16 默认 provider 固定为 `jin10_public_macro`；
- `runtime/live_fetch.py:631-772` 明确用 `fetch_jin10_calendar / events / flash / holidays / xnews` 组装 D16 runtime bundle；
- `dimensions/d16_external_context.py:35-87` 已经用 D16 专属 sidecar entry（`event_id / event_time / md_anchor / impact_channels / affected_markets / uncertainty_flags`）；
- `dimensions/d16_external_context.py:321-338` 也确实同时落盘了 Markdown 主文 + JSON sidecar；
- 代表性 run 的 `dimensions/D16_external_macro_geopolitical_context.md` 与 `dimensions/D16_external_macro_events_index.json` 都真实存在，且 `shared_snapshot.coverage.dimensions.D16 = available`。

这部分相较 2026-04-20 audit 中的“D16 provider stack 和 artifact 语义还没回正”，已经**实质闭合**。

### 2. D17 provider stack 已回到冻结骨架，且 honest partial 是真实执行结果，不再是假状态

v2 supplement 明确冻结 D17 phase-1 provider stack 为 `yfinance + FRED + akshare + Jin10 ETF + local derived`（`docs/2026-04-18-d16-d17-supplement-design-v2.md:220-233`）。

当前实现与该骨架一致：

- `providers/registry.py:138-157, 200-201` 中 D17 默认 route 已是 `("yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived")`；
- `runtime/live_fetch.py:1004-1008` 确实对 `yfinance / fred / akshare` 做实际 runtime attempt；
- `providers/global_regime.py:21-30, 468-560` 明确保留 8-block floor、`provider_governance`、`unresolved_items`、`block_coverage`；
- 最终 CN/HK run 的 D17 产物都保留了 `block_coverage`、`unresolved_items`、`provider_governance.jin10_etf_flows.activation_policy = gated_before_enablement`。

因此，D17 当前的 `partial` 已经是**honest partial**，不再是上一轮那种“available / source_gap 讲两套故事”的假闭合。

### 3. external-truth tests 已经延伸到 D16 / D17，而不再只覆盖 D1 / D2

`tests/e2e/test_external_truth_validation.py:106-163` 已经加入：

- D16 对 Jin10 calendar / events 的 event_id 与事件时间窗口校验；
- D17 对 FRED rates、AKShare 的 S&P500 / DXY spot、以及 recency 的外部校验。

这说明 remediation spec 9.7 的“external-reality validation is mandatory”方向已经不是口头承诺，而是仓内真的有 guardrail。

### 4. 最终 CN / HK run 中，D16 / D17 在 handoff trio 的 truth state 已基本一致

代表性产物中：

- CN run：
  - `shared_snapshot.coverage.dimensions.D16 = available`
  - `shared_snapshot.coverage.dimensions.D17 = partial`
  - `rule_packet.dimension_coverages.D16 = available`
  - `rule_packet.dimension_coverages.D17 = partial`
  - `artifact_index` 中 D17=`partial`
- HK run：同样是 D16=`available`，D17=`partial`

这意味着 **truth-state alignment** 已比上一轮成熟得多，不再存在 D16/D17 在 snapshot / packet / index 中互相打架的问题。

---

## Remaining Gaps

### Critical

当前未发现“主链完全没接上”或“产物继续用 demo/fixture 伪装 live truth”这类 **Critical** 级别问题。

### High

#### H1. D16 仍未回到 digest-primary locator intent；控制面/交接面仍把 sidecar JSON 当主定位文件

**为什么是 gap**  
D16 在 v2 中明确是 **Markdown 主文 + JSON sidecar**。sidecar 只做索引，不替代主文（`docs/2026-04-18-d16-d17-supplement-design-v2.md:132-156`; `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:523-556`）。

**现实证据**

- `runtime/orchestrator.py:806-837` 的 `_digest_dimension_record()` 直接把 digest 维度的 `format` 固定为 `json`，`run_relative_path` 固定取 `sidecar.metadata.path`；
- `runtime/orchestrator.py:978-984` 的 `_snapshot_ref()` 继续复用该 path/format；
- `runtime/orchestrator.py:1268-1273` 的 `_rule_packet_input_refs()` 也继续把该 record 直接塞给 packet；
- 代表性 CN/HK run 中，`artifact_index` 的 D16 条目都是：
  - `path = dimensions/D16_external_macro_events_index.json`
  - `format = json`
- `shared_snapshot.metadata.dimension_artifacts` 与 `rule_packet.input_refs.artifacts` 的 D16 ref 也都指向 sidecar JSON，而不是 `dimensions/D16_external_macro_geopolitical_context.md`。

**影响**  
这会让 child / reviewer / orchestration 首先拿到的是 sidecar 索引而不是 digest 主文，和 v2 冻结的“LLM-ready main artifact 应先看 Markdown 主文”的 intent 仍然相反。换句话说：**D16 的内容主腿已经回正，但 locator 主腿还没回正。**

#### H2. `rule_packet` 仍未收敛回冻结 execution contract；当前还是 steady-state drift

**为什么是 gap**  
remediation spec 6.3A / 6.5 / 9.4 已明确要求 `shared_snapshot` / `rule_packet` 要向冻结 contract 收敛，而不是把兼容字段长期化（`docs/superpowers/specs/2026-04-20-ah-runtime-truth-remediation-design.md:218-249, 473-477`）。冻结 contract 对 `rule_packet` 的要求是：`ticker` + `time_range.start_date/end_date` + `input_refs.artifacts: string[]`（`docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:362-388`）。

**现实证据**

- `models/rule_packet.py:24-31, 51-64` 仍把 `target_handle` / `run_scope_ref` 当正式字段，并允许 “没有 `time_range` 也可通过 `run_scope_ref` 验证”；
- `tests/models/test_rule_packet.py:60-76` 还专门固化了 “`run_scope_ref` 可替代 `time_range`” 的行为；
- `runtime/orchestrator.py:1285-1295` 构 packet 时直接写入：
  - `target_handle=request.target.value`
  - `run_scope_ref=f"run:{layout.run_id}"`
  - 没有写 `time_range`
- 最终 CN run `rule_packets/technical_analyst.json` 中：
  - `time_range = null`
  - `run_scope_ref = "run:run_cn_equity_600519_..."`
  - `input_refs.artifacts` 是对象列表，不是冻结 contract 的 `string[]` 语义
- 该列表还把 17 个 dimension artifact 全量塞入 packet，包括 `not_attempted_yet` / `not_applicable` 项；虽不是“目录扫描”，但仍明显更像 integration shell，而不是 master-oriented minimal handoff。

**影响**  
当前 `rule_packet` 已经不是空 shell，但仍未成为 **contract-faithful steady-state handoff object**。这正是 spec 明说不能长期维持的 drift。

### Medium

#### M1. D17 的 `jin10_etf_flows` gated 语义与 block-level partial 语义，仍没有在顶层 handoff 面充分 surfaced

**为什么是 gap**  
用户特别点名要审这一点，而且这也符合 remediation spec 对 handoff 语义可审计性的要求（`docs/superpowers/specs/2026-04-20-ah-runtime-truth-remediation-design.md:473-477, 510-550`）。

**现实证据**

- 代表性 D17 产物里，`provider_attempts` 明确有：
  - `jin10_etf_flows.outcome = gated_before_enablement`
  - `attempted = false`
- `providers/governance.py:202-209` 的 `attempted_providers()` 会过滤掉 `attempted = false` 的 gated provider；
- `runtime/explain.py:211-220` 的 partial message 只拼接 attempted providers，因此 D17 `dimension_message` 最终只写成：
  - `partial: attempted providers yfinance, fred, akshare produced usable but incomplete coverage...`
  - 没有把 `jin10_etf_flows` gating 写进 dimension-level message；
- `runtime/orchestrator.py:1086-1090` 构 `shared_snapshot.market_data.global_regime` 时，只保留了 `relative_value_factors`；
- `runtime/rule_packet.py:139-156` 构 `rule_packet.sub_analyses.macro.global_regime` 时，只保留 `global_risk_mode / asia_open_pressure / us10y / us2y / dxy`；
- 代表性 `shared_snapshot.json` / `rule_packet.json` 顶层都没有显式带出：
  - `block_coverage`
  - `unresolved_items`
  - `etf_flows = gated_before_enablement`

**影响**  
D17 的 honest partial 虽然真实存在，但**主要埋在 dimension_matrix / provider_attempts / 全局 uncertainty_flags**，不是在顶层 macro/global-regime handoff 面上直接可见。对下游 master 或 reviewer 来说，顶层看到的是“有一组宏观值”，但不容易第一眼知道：`etf_flows` 实际仍是 governance-gated、`volatility` 还是 `source_gap`。

#### M2. D17 `equity_indices` block truth 仍偏乐观：冻结 `price_like` 窗口基本全空，但 block 被判成 `available`

**为什么是 gap**  
v2 supplement / contract 已冻结 `equity_indices.price_like` 应保留 `latest_value / change_5d / change_20d / change_60d / vs_ma20_pct / vs_ma60_pct` 这组窗口语义（`docs/2026-04-18-d16-d17-supplement-design-v2.md:237-245`; `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:425-436`）。

**现实证据**

- `providers/global_regime.py:113-136` 允许 equity index 只要 `latest_value` 有值就进入 normalized payload；
- `providers/global_regime.py:376-381` 对 `equity_indices` block 的覆盖判断只看“条目数量 >= 4”，不看冻结窗口字段是否真实有值；
- 代表性 CN run 的 `D17_global_regime_factor_board.json` 中，7 个 `equity_indices` 的 `price_like` 基本都是：
  - `latest_value` 有值
  - `change_5d / change_20d / change_60d / vs_ma20_pct / vs_ma60_pct = null`
- 但最终 `data.block_coverage.equity_indices = available`。

**影响**  
这会把“spot-only backup”说得比实际更完整。若按 frozen `price_like` window intent，这里更接近 `partial`，而不是 `available`。也因此，当前 D17 仍存在一处 **block-level truth optimistic bias**。

#### M3. 测试基线尚未完全收口，仓内仍有 stale expectation 把 D16 写成 `partial`

**为什么是 gap**  
remediation spec 9.6 明确要求 CI 在 fake truth / shell packet / stale truth 回归时应 fail（`docs/superpowers/specs/2026-04-20-ah-runtime-truth-remediation-design.md:485-493`）。如果测试本身仍固化旧状态，guardrail 就不干净。

**现实证据**

- `tests/e2e/test_external_truth_validation.py:112-115` 已明确断言 D16 `coverage_status == available`；
- 代表性最终 CN/HK run 也都显示 D16=`available`；
- 但 `tests/e2e/test_representative_targets.py:50-55, 80-85, 118-119` 仍把 D16/D17 一起断言为 `partial`；
- `tests/runtime/test_orchestrator.py:19-20, 77-90` 一方面把 D16 放进 `REAL_FETCH_AVAILABLE_DIMENSIONS`，另一方面在 `242-255` 又断言 `packet["dimension_states"]["D16"] == "partial"`、`packet["dimension_coverages"]["D16"] == "partial"`。

**影响**  
这不是单纯文案问题，而是**测试层的 truth baseline 自己互相冲突**。即便主实现已经往前走，CI guardrail 仍未完全可信。

### Low

#### L1. D16 Markdown skeleton 仍有一个 frozen heading 没完全收死

**为什么是 gap**  
v2 supplement / contract 固定 D16 五段 skeleton，第 5 段应为 `长文解释与背景补证`（`docs/2026-04-18-d16-d17-supplement-design-v2.md:147-156`; `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:531-556`）。

**现实证据**

- `dimensions/d16_external_context.py:331-336` 仍把第 5 段写成 `背景解释 / 长文锚点`；
- 代表性 run 的 `D16_external_macro_geopolitical_context.md` 也对应输出了 `## 背景解释 / 长文锚点`。

**影响**  
这不影响主链真实性，但说明 frozen digest skeleton 还差最后一刀的文字收死。

---

## Evidence table

| Area | Authority / Expected | Actual evidence | Why this is still a gap |
|---|---|---|---|
| D16 primary artifact locator | D16 main artifact must be Markdown; sidecar only indexes (`supplement:132-156`, `contract:523-556`) | `runtime/orchestrator.py:806-837` writes digest dimension record with `format=json` and `path=sidecar.metadata.path`; final CN/HK `artifact_index` D16 path = `dimensions/D16_external_macro_events_index.json` | D16 内容主链已回正，但 control-plane / handoff locator 仍把 sidecar 当主文件 |
| `shared_snapshot` D16 ref | Snapshot should expose summary + refs, not replace digest with sidecar (`contract:355-360`) | `runtime/orchestrator.py:978-984, 1238-1242` mirrors D16 record into `metadata.dimension_artifacts`; final snapshot D16 ref also points to sidecar JSON | Snapshot 仍未体现 digest-first ref intent |
| `rule_packet` contract | Frozen packet expects `ticker + time_range + input_refs.artifacts:string[]` (`contract:362-388`) | `models/rule_packet.py:24-31, 51-64`, `tests/models/test_rule_packet.py:60-76`, `runtime/orchestrator.py:1285-1295`, final packet `time_range=null`, `run_scope_ref` present | Compatibility drift 已进入 steady-state，而 remediation spec 明说不应这样停住 |
| D17 gated semantics surfacing | Handoff trio should be execution-faithful and reviewable (`spec:473-477, 510-550`) | D17 `provider_attempts` carries `jin10_etf_flows=gated_before_enablement`; but `providers/governance.py:202-209` + `runtime/explain.py:211-220` drop gated provider from partial message; top-level snapshot/packet macro block omit `block_coverage` / `unresolved_items` | gated / partial 语义主要埋在底层 execution facts，没有在顶层 handoff 里清楚表达 |
| D17 block coverage honesty | D17 block-level truth must be honest; `equity_indices.price_like` windows are frozen (`supplement:237-245`; `spec:479-483`) | `providers/global_regime.py:113-136, 376-381`; final D17 equity indices mostly have only `latest_value`, windows all `null`, yet `block_coverage.equity_indices = available` | block truth 仍可能偏乐观 |
| Test/CI truth baseline | CI should fail on fake truth / stale truth (`spec:485-493`) | `tests/e2e/test_representative_targets.py:50-55, 80-85, 118-119` still expects D16 partial; `tests/runtime/test_orchestrator.py:242-255` still expects packet D16 partial, while final runs + external-truth test say available | Guardrail 自身尚未完全收敛，容易把旧 truth baseline 留在仓里 |
| D16 frozen heading | D16 section 5 fixed as `长文解释与背景补证` (`supplement:151-156`, `contract:531-536`) | `dimensions/d16_external_context.py:331-336` writes `背景解释 / 长文锚点` | 低风险，但说明 frozen wording 仍未完全对齐 |

---

## Verdict

**PARTIAL**

### 为什么不是 FAIL

因为当前 worktree 已经完成了几件上一轮还没做到的关键事：

- D16 主链已回到真实 Jin10 bundle；
- D17 provider stack 已回到冻结骨架；
- D16/D17 external-truth tests 已存在；
- 最终 CN/HK representative run 已能输出真实的 D16=`available`、D17=`partial`，且不再是 representative/demo body masquerade。

### 为什么也不是 PASS

因为 remediation spec 明确要求的不只是“truth state 诚实”，还包括：

- `artifact_index` / `shared_snapshot` / `rule_packet` 向冻结 contract 收敛；
- handoff 面语义应可审计、可 review；
- tests / CI baseline 要与真实 runtime state 同步。

这三点当前都**还没完全收口**。

---

## Next Action

### 最小收口路径（建议立刻再开一轮，但应是小而准的一轮）

1. **修 D16 digest-primary locator**  
   - `artifact_index` / `shared_snapshot.metadata.dimension_artifacts` / `rule_packet.input_refs.artifacts` 的 D16 主 ref 改回 Markdown digest；
   - sidecar 作为 secondary/index ref 暴露，而不是 primary locator。

2. **收 `rule_packet` 回冻结 contract intent**  
   - 从 request / run scope 真实填入 `time_range`；
   - 把 `run_scope_ref` / `target_handle` 降成 compatibility shim（而不是 steady-state required fields）；
   - 至少补一层 contract-faithful projection，使下游拿到的 packet 不再是 drifted shell。

3. **把 D17 partial/gated 语义抬到顶层 handoff 面**  
   - 在 `shared_snapshot.market_data.global_regime` 与 `rule_packet.sub_analyses.macro.global_regime` 中显式放入：
     - `block_coverage`
     - `unresolved_items` 摘要
     - `etf_flows_status = gated_before_enablement`

4. **修 D17 equity_indices 的 optimistic block truth**  
   - 若窗口字段大面积缺失，应降成 `partial`，或补足可验证的窗口值；
   - 同步补测试，防止再次把“latest only”说成“available”。

5. **清仓 stale test baseline**  
   - 清掉仍把 D16 写成 `partial` 的测试断言；
   - 让 representative / orchestrator / external-truth 三类测试说同一套 runtime truth。

6. **顺手收掉 D16 heading drift**  
   - 把 `背景解释 / 长文锚点` 改回 frozen wording：`长文解释与背景补证`。

### 是否建议立刻再开一轮实现收尾

**建议：是。**  
但不是大改，而是一次 **handoff / contract / test-baseline focused closure pass**。主链已经接上，剩下主要是“把最后一公里的对外表达与 guardrail 做对”。
