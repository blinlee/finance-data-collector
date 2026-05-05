# 2026-04-29 v3 runtime remediation authority acceptance audit

- Auditor: Tester 🧪
- Workspace: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Branch: `feat/fdc-v3-rebuild-20260426`
- Audit mode: authority-aligned final-effect acceptance
- Overall verdict: **FAIL**

---

## 1. 审计范围与 authority anchors

本次审计只按以下 authority anchors 判定，不按“测试绿了就算过”：

1. `docs/audit/2026-04-28-v3-runtime-remediation-sequence.md`
2. `docs/audit/2026-04-28-v3-runtime-performance-route-audit.md`
3. `docs/finance-data-collector-final-freeze-V3.md`

本次只看三件终局效果：

- A. 是否符合“不改功能字段 / 不缩水”
- B. 数据是否能真实获取到且正确
- C. 速度是否相对 2026-04-28 baseline 真变快

绑定红线已逐条执行：

- 没把 schema 壳当成功能没缩水
- 没把 `source_gap/runtime_failed/placeholder/empty shell` 当通过
- 没把 fail-fast/降级快返回当“提速完成”
- 明确区分 `sync_run` 与 `staged_enrich`
- 速度比较始终回链 2026-04-28 baseline

---

## 2. worktree / environment verification

### 2.1 worktree / branch / import guard

实际执行证据：

```bash
pwd
# /home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426

git branch --show-current
# feat/fdc-v3-rebuild-20260426

./scripts/doctor
# ROOT=/.../fdc-v3-rebuild-20260426
# BRANCH=feat/fdc-v3-rebuild-20260426
# PWD=/.../fdc-v3-rebuild-20260426
# PYTHON=/.../.venv/bin/python
# PYTHONPATH=/.../src
# IMPORT_OK
# PACKAGE_FILE=/.../src/finance_data_collector/__init__.py
# FINANCE_DATA_COLLECTOR_RUNTIME_LIVE_FETCH_FILE=/.../src/finance_data_collector/runtime/live_fetch.py
```

结论：**当前 pwd / branch / import path 都正确，doctor 通过，import guard 指向当前 worktree。**

### 2.2 .venv / dependency verification

实际检查：

- `pandas 3.0.2` ✅
- `akshare 1.18.55` ✅
- `yfinance 1.2.2` ✅
- `pytest 9.0.3` ✅
- `pandas_datareader` ❌ `TypeError: deprecate_kwarg() missing 1 required positional argument: 'new_arg_name'`

影响判断：

- 本轮**没有补环境安装**；现有 `.venv` 已足够完成本轮 authority 验收所需关键路径。
- `pandas_datareader` 与当前 `pandas` 组合存在兼容性问题，**需要记录**。
- 但本轮 in-scope 真实入口中，`D17` 的 FRED 路径已通过正式 runtime 路由成功执行，仓内搜索也未发现本轮关键入口直接 import `pandas_datareader` 作为必经路径；因此该兼容性问题**不是本轮 authority 验收的主阻塞**，但属于潜在技术债。

---

## 3. 验收方法

### 3.1 真实入口验收

我亲跑了：

```bash
./scripts/fdc run 600519 --packet
./scripts/fdc status run_cn_equity_600519_20260429T092738823065Z_c5adef7b
./scripts/fdc enrich run_cn_equity_600519_20260429T092738823065Z_c5adef7b --dimension D16 --dimension D17
./scripts/fdc status run_cn_equity_600519_20260429T092738823065Z_c5adef7b
```

以及 dimension-scoped orchestration：

```bash
./scripts/fdc run 600519 --dimension D1
./scripts/fdc run 600519 --dimension D7
./scripts/fdc run 600519 --dimension D10
./scripts/fdc run 600519 --dimension D12
./scripts/fdc run 600519 --dimension D16
./scripts/fdc run 600519 --dimension D17
```

并额外验证了一个真实限制：

```bash
./scripts/fdc enrich run_cn_equity_600519_20260429T092738823065Z_c5adef7b --dimension D7 --dimension D16 --dimension D17
# ValueError: staged enrich only supports D16/D17: D7
```

这意味着 **D7 虽标 `enrich_pending`，但官方 enrich 入口并不能补它**。

### 3.2 针对性测试 / 窄测

执行结果：

```bash
./scripts/test \
  tests/dimensions/test_d1_quote_snapshot.py \
  tests/dimensions/test_d7_market_structure.py \
  tests/dimensions/test_d10_research_digest.py \
  tests/dimensions/test_d12_event_rule_metadata.py \
  tests/dimensions/test_d16_external_context.py \
  tests/dimensions/test_d17_global_regime_factor_board.py \
  tests/models/test_rule_packet.py \
  tests/models/test_shared_snapshot.py \
  tests/runtime/test_live_fetch_d10.py \
  tests/runtime/test_live_fetch_d17.py \
  tests/runtime/test_live_fetch_d4_d12.py \
  tests/runtime/test_live_fetch_d7.py \
  tests/runtime/test_orchestrator.py \
  tests/runtime/test_runtime_remediation.py
# 166 passed in 4.13s
```

补充说明：我还启动过 `tests/runtime/test_execution_identity.py` 所在的大套窄测，进度已跑到 `97%`，但最后一组会反复触发真实 `run_collection`，对本轮审计结论增益有限，因此中止，保留前述 166 条 focused tests 作为主证据。

### 3.3 正式控制面产物检查

重点检查了：

- `runtime_profile.json`
- `shared_snapshot.json`
- `rule_packets/default.packet.json`
- D10/D16 sidecar
- D1/D7/D12/D17 主 artifact

---

## 4. 真实入口主结果

### 4.1 full run

主 run：`run_cn_equity_600519_20260429T092738823065Z_c5adef7b`

- CLI wall time：**107.98s**
- `runtime_profile.full_run.actual_ms`：**112042 ms**
- 产物：16 个主 artifact + runtime profile + shared snapshot + rule packet

### 4.2 full run 后 status（enrich 前）

in-scope 维度结论：

- `D1 = source_gap`
- `D7 = partial`
- `D10 = available`
- `D12 = partial`
- `D16 = partial`
- `D17 = partial`

### 4.3 staged enrich 后

`D16/D17` enrich 实跑成功：

- `D16` staged enrich：`jin10_jiedu` ✅，`jin10_xnews_detail` ✅
- `D17` staged enrich：`jin10_etf_flows` ✅

但 enrich 后 status 仍然是：

- `D16 = partial`
- `D17 = partial`

所以 enrich 只能证明“能力有补回一部分”，**不能证明最终通过**。

---

## 5. 各维度结论（D1 / D7 / D10 / D12 / D16 / D17）

### 5.1 D1 — FAIL

#### 实证

full run：

- `coverage_status = source_gap`
- `missing_reasons = ["missing_block:quote"]`
- `data.quote = {}`
- `data.orderbook_lite = {}`
- `data.trading_status = {}`

route-level：

- `_fetch_akshare_bid_ask_snapshot` = `runtime_failed` / `2609 ms`
- `_fetch_cn_a_halt_rows` = `available` / `1452 ms`

selected-dimension run `run_cn_equity_600519_20260429T094457262729Z_c1acbd1b`：

- 仍是 `source_gap`
- route total `7373 ms`
- quote 仍为空壳

#### 判断

- **不满足 live success**：实时 quote 主块没拿到
- **不满足 capability proof**：冻结合同里的 `quote/orderbook_lite/trading_status` 核心语义没有真实落地
- **不能谈提速成功**：因为没有 live quote success，任何更快都不能算有效提速

#### 结论

**D1 = runtime_failed/source_gap，明确不通过。**

---

### 5.2 D7 — FAIL

#### 实证（full run）

full run：

- `coverage_status = partial`
- `missing_block:northbound`
- `missing_block:pledge`
- `sync_deferred_block:shareholder_changes`
- `sync_partial_block:seat_or_structure_meta`
- `enrich_pending = ["shareholder_changes", "seat_or_structure_meta"]`

更关键的是：**full run 的实际 data 不是 contract 等价物**。

- `northbound = {}`
- `pledge = {}`
- `shareholder_changes = []`
- `seat_or_structure_meta` 只有轻量 seat 统计，并非冻结定义中的流通股本 / 前十大股东 / 解禁日历能力
- `margin` 只看到：`financing_balance / balance_change / securities_lending_balance / trade_date...`，缺冻结矩阵中的多项字段

#### 实证（selected-dimension run）

selected D7 run：`run_cn_equity_600519_20260429T094507000951Z_0c1ff2a3`

- wall time：`4.91s`
- route profiled total：`8665 ms`
- `northbound` 此次变成有值，但只有：
  - `holding_ratio`
  - `trade_date`
  - `provider_variant`
  - `data_basis`

仍然**没有**冻结合同要求的：

- `holding_shares`
- `holding_value`
- `holding_change_shares_1d`
- `holding_change_value_1d`
- `disclosure_date`

#### 关键结构性问题

1. **full run 与 selected run 结果不稳定**：同一轮相邻运行里，`northbound` 一次空，一次有简化值。
2. **就算 selected run 有值，也只是缩水版 northbound**，不是冻结能力等价。
3. **D7 标了 enrich_pending，但正式 enrich CLI 不支持 D7**，说明 pending block 没有正式补交路径。

#### 结论

- 速度看起来快了，但**不算有效通过**。
- 原因不是“只差一点”，而是 **能力等价没成立**。

**D7 = partial，且存在能力缩水/补交路径缺失，明确不通过。**

---

### 5.3 D10 — 接近通过，但按 authority 仍未完全通过

#### 实证

full run：

- `coverage_status = available`
- `_fetch_a_share_research_digest_entries = 28978 ms`
- sidecar `entries = 12`
- 有真实 `institution/rating/eps_fy1/eps_fy2/evidence_refs`

first entry 示例：

- 标题：`点评报告：业绩稳健增长，直销收入首次超越代理渠道`
- 机构：`万联证券`
- 评级：`增持`
- `eps_fy1 = 68.83`
- `eps_fy2 = 74.75`
- evidence pdf ref 存在

#### 但 authority 视角下仍有 contract drift

当前 entry 字段是：

- `target_price_cny`
- `rating_action`
- `forecast_revision_direction`

问题：

1. 冻结文档写的是 `entries[].target_price`，当前 runtime 仍是 `target_price_cny`
2. `rating_action` 仍大量为空
3. `forecast_revision_direction` 仍大量为空
4. 仓内已有历史审计文档把这三项列为 D10 blocker

#### 结论

- **live success：成立**
- **核心研究 digest 能力：成立**
- **严格 no-functional-shrink / frozen-field-discipline：仍未完全成立**

所以：

**D10 = live success 成立、能力恢复明显，但按 authority 严格口径仍不建议判最终 PASS。**

---

### 5.4 D12 — FAIL

#### 实证

full run：

- `coverage_status = partial`
- route：
  - `_fetch_a_share_actions = 1456 ms`
  - `_fetch_a_share_earnings_calendar = 7869 ms`
- `missing_block:buybacks`
- `missing_block:share_unlocks`
- `missing_block:other_corporate_actions`
- `local_governance_only:trading_rules`

实际 data 结构：

- `actions` 有 6 条
- `earnings_calendar.schedule` 有真实披露日历
- `trading_rules` 只有：`currency / governance_basis / lot_size / market / price_limit_pct`

#### contract drift / 能力不足

冻结文档要求的关键对象里，当前仍缺：

- `buybacks[]`
- `share_unlocks[]`
- `other_corporate_actions[]`
- `trading_rules.marginable`
- `trading_rules.short_selling_allowed`
- `trading_rules.risk_warning_board`

并且 action 字段当前是 `cash_dividend_per_10_shares`，与冻结矩阵的 `cash_dividend_per_share` 仍存在口径差异。

#### 结论

- live data 不是空壳
- 但**功能仍明显不全，字段口径也未完全收齐**

**D12 = partial，明确不通过。**

---

### 5.5 D16 — FAIL（同步主链变快，但最终能力仍未通过）

#### 实证

full run sync：

- `_fetch_jin10_macro_bundle = 50508 ms`
- `coverage_status = partial`
- `missing_reason = background_explainers remains source_gap`
- enrich pending（run 后）：`jin10_jiedu`, `jin10_xnews_detail`

staged enrich 后：

- `_fetch_d16_jiedu_enrich = 21678 ms`
- `_fetch_d16_xnews_detail_enrich = available`
- sidecar `entries = 35`
- `section_coverage`：
  - `macro_releases = available`
  - `policy_or_geopolitical = available`
  - `holiday_time_context = available`
  - `background_explainers = source_gap`

selected D16 run：

- wall time：`12.93s`
- route profiled total：`11975 ms`

#### authority 解释

这条维度最容易“看起来快了就误判通过”，但不能这么判：

1. **sync 主链确实比 baseline 62.22s 快**（本次 full run 50.51s）
2. 但 enrich 补完后，D16 端到端额外又花了 `21.678s`
3. 所以如果按“拿到更完整能力”的 end-to-end 看，**50.51 + 21.68 ≈ 72.19s**，并不能证明“完整能力也更快”
4. 而且 `background_explainers` 仍然是 `source_gap`

#### 结论

- **sync 路径减重：成立**
- **完整能力最终通过：不成立**
- **真提速：只能算 sync path 提速，不能算最终能力提速验收通过**

**D16 = partial，不能通过最终 authority 验收。**

---

### 5.6 D17 — FAIL

#### 实证

full run sync：

- `yfinance = runtime_failed`（rate limited）
- `fred = available` / `3520 ms`
- `akshare = runtime_failed`
- sync block coverage：
  - `equity_indices = available`
  - `rates = available`
  - `fx = partial`
  - `volatility = partial`
  - `index_futures = source_gap`
  - `commodities = source_gap`
  - `etf_flows = sync_deferred`
  - `relative_value_factors = partial`

staged enrich 后：

- `_fetch_jin10_etf_bundle = 4968 ms`（baseline 6.45s）
- `etf_flows = available`
- 但整体仍是 `coverage_status = partial`

实际 data：

- `equity_indices` 有 4 条
- `rates` 有 `us10y/us2y`
- `etf_flows` 有 2 条（GLD/SLV）
- `index_futures = []`
- `commodities = []`
- `fx.dxy = {}`，只保留 broad USD proxy
- `volatility.vix` 走 FRED fallback，`vix_backup = {}`

#### authority 解释

- mandatory block structure **壳还在**，但不是 capability pass
- `index_futures` 与 `commodities` 直接空
- `fx/volatility` 只靠 fallback/proxy，且保留 partial 标记
- staged ETF enrich 虽然更快，但 **只能证明 ETF enrich 这条子路更快**，不能推出整个 D17 通过

#### 结论

**D17 = partial。结构保留了，但能力不完整，且主 provider 仍不稳，不通过。**

---

## 6. “不改功能字段 / 不缩水”结论

### 6.1 结论

**不成立。**

### 6.2 证据

不是“文件没生成”，而是以下几类问题仍然存在：

1. **空壳/空块**
   - D1 `quote/orderbook_lite/trading_status` 为空
   - D7 full run `northbound/pledge` 为空
   - D17 `index_futures/commodities` 为空

2. **pending 但没有正式补交路径**
   - D7 标了 `shareholder_changes / seat_or_structure_meta` enrich pending
   - 但正式 CLI `enrich` 只支持 `D16/D17`

3. **字段/语义 drift**
   - D10 `target_price_cny` vs frozen `target_price`
   - D12 `cash_dividend_per_10_shares` vs frozen `cash_dividend_per_share`
   - D12 `trading_rules` 仍是 local governance shell，不是冻结矩阵能力等价

4. **结构在，能力不在**
   - D17 block structure 保留，但关键 mandatory blocks 仍 `source_gap`
   - D7 selected run 的 northbound 虽有值，但仅 `holding_ratio`，不是冻结 northbound 能力等价

---

## 7. “数据真实可得且正确”结论

### 7.1 结论

**不成立。**

### 7.2 分维度判断

- **D10**：真实可得，证据最强
- **D16**：真实可得一大部分，但 explainers 仍缺口
- **D12**：真实可得一部分，但缺块明显
- **D17**：真实可得一部分，但依赖 fallback/proxy，且 mandatory blocks 缺失
- **D7**：真实可得但不稳定，且关键 block 缺口/缩水并存
- **D1**：当前最关键主块拿不到

### 7.3 correctness 风险点

1. D7 northbound 在 full run 与 selected run 之间表现不一致，说明稳定性不足。
2. D17 的 `fx` 明确退化成 broad USD proxy，不能装作完整 DXY。
3. D17 的 `volatility` 明确 fallback 到 FRED，`vix_backup` 为空。
4. D12 `trading_rules` 仍是规则壳，不是 provider-backed 交易规则事实层。

---

## 8. 速度对比结论

### 8.1 baseline 对照

| 目标路径 | 04-28 baseline | 本轮实测 | 判断 |
|---|---:|---:|---|
| D1 `fetch_d1_runtime_payload` | 38.91s | 4.06s（full run route），7.37s（D1-only route） | **不能算提速成功**；因 live quote failed |
| D7 `fetch_a_share_d7_runtime_payload` | 24.20s | 11.93s（full run route），8.67s（D7-only route） | **只能算“变快但不合格”**；关键能力缩水/缺块 |
| D10 `fetch_a_share_d10_runtime_payload` | 34.61s | 28.98s（full run route） | **有真实 speed improvement** |
| D12 `fetch_a_share_d12_runtime_payload` | 10.39s | 9.33s（full run route） | **略快，但仍 partial，不足以验收通过** |
| D16 `_fetch_jin10_macro_bundle` | 62.22s | 50.51s（full run route），11.98s（D16-only rerun） | **sync path 变快，但完整能力未证明更快** |
| D17 staged ETF `_fetch_jin10_etf_bundle` | 6.45s | 4.97s（staged enrich） | **子路提速成立** |
| D17 `_fetch_fred_bundle` | 2.65s | 3.52s | **变慢** |

### 8.2 速度总判断

- **明确真 improved**
  - D10
  - D17 staged ETF enrich
- **有下降，但不能当有效验收通过**
  - D7
  - D12
  - D16 sync path
- **不能声称优化完成**
  - D1（主能力未 live success）
  - D17 overall（整体仍 partial，且 FRED 子路比 baseline 更慢）

### 8.3 重要补充

本轮最需要防作弊的点就是 D16/D17：

- D16 不能因为把重块挪去 enrich 就说“最终更快了”
- D17 不能因为 sync core 更轻就说“全球板已经优化完成”

按 authority 红线，这两条都**还不能过**。

---

## 9. 六个 in-scope 维度最终判定

| 维度 | live success | capability proof | no functional shrink | speed verdict | 最终判定 |
|---|---|---|---|---|---|
| D1 | 否 | 否 | 否 | 不可判真提速 | FAIL |
| D7 | 部分 | 否 | 否 | 变快但无效 | FAIL |
| D10 | 是 | 基本成立 | **未完全成立** | improved | FAIL（严格口径） |
| D12 | 部分 | 否 | 否 | 略快但无效 | FAIL |
| D16 | 是（部分） | 否 | 否 | sync path improved only | FAIL |
| D17 | 部分 | 否 | 否 | ETF enrich improved only | FAIL |

如果只问“谁最接近通过”：**D10**。

如果按 authority 的三条终局效果同时成立来问：**六个维度里没有一个达到完全通过。**

---

## 10. 最小 blocker 列表（按优先级）

### Blocker 1 — D1 实时 quote 主能力仍然没活过来

- 标准 run 产出 `source_gap`
- quote/orderbook/trading_status 实际为空
- 这是最硬的市场数据阻塞

### Blocker 2 — D7 仍不是能力等价物，且 pending block 没正式 enrich 路径

- full run 缺 `northbound / pledge / shareholder_changes`
- selected run 的 northbound 也只是缩水版
- 官方 enrich CLI 不支持 D7

### Blocker 3 — D12 仍是 partial，关键 block 与 trading_rules 事实层未补齐

- 缺 `buybacks / share_unlocks / other_corporate_actions`
- trading_rules 仍主要是 local governance shell

### Blocker 4 — D16 只是把同步主链减重，不等于完整能力通过

- enrich 后仍 `background_explainers = source_gap`
- end-to-end capability latency 并未证明优于 baseline

### Blocker 5 — D17 mandatory blocks 仍未达冻结底线

- `index_futures = source_gap`
- `commodities = source_gap`
- `fx/volatility` 仍 partial/fallback
- 主 provider 稳定性仍不足

### Blocker 6 — D10 仍存在 frozen field drift

- `target_price` 仍未按冻结口径落地
- `rating_action / forecast_revision_direction` 仍未稳定恢复

---

## 11. 关键命令与关键输出摘要

### 环境 / guard

```bash
./scripts/doctor
# IMPORT_OK
# PACKAGE_FILE=/.../worktree/src/finance_data_collector/__init__.py
```

### full run

```bash
time ./scripts/fdc run 600519 --packet
# run_id = run_cn_equity_600519_20260429T092738823065Z_c5adef7b
# real 1m47.984s
```

### full run status

```bash
./scripts/fdc status run_cn_equity_600519_20260429T092738823065Z_c5adef7b
# D1=source_gap D7=partial D10=available D12=partial D16=partial D17=partial
```

### enrich

```bash
time ./scripts/fdc enrich run_cn_equity_600519_20260429T092738823065Z_c5adef7b --dimension D16 --dimension D17
# D16 jiedu staged enrich available
# D16 xnews-detail staged enrich available
# D17 jin10_etf_flows staged enrich available
# real 27.631s
```

### D7 enrich limitation

```bash
./scripts/fdc enrich run_cn_equity_600519_20260429T092738823065Z_c5adef7b --dimension D7 --dimension D16 --dimension D17
# ValueError: staged enrich only supports D16/D17: D7
```

### dimension-scoped orchestration wall times

```text
D1  = 9.61s
D7  = 4.91s
D10 = 28.44s
D12 = 10.31s
D16 = 12.93s
D17 = 3.93s
```

### focused tests

```bash
./scripts/test <14 focused files>
# 166 passed in 4.13s
```

---

## 12. 总体 verdict

### 12.1 PASS / FAIL

**FAIL**

### 12.2 原因

本轮实现已经证明：

- 有些链路确实变快了
- D10、D16、D17 的部分真实能力确实回来了
- D16/D17 staged enrich 机制是活的

但 authority 要求不是“有进展就算过”，而是三件事同时成立：

1. **不缩水**
2. **数据真实可得且正确**
3. **相对 baseline 真变快**

当前三个条件**没有同时成立**：

- D1 直接失守
- D7/D12/D17 仍明显 partial
- D16 只是 sync path 减重，不等于最终能力过线
- D10 仍有冻结字段 drift

所以这轮不能给 PASS，更不能给“authority-aligned 最终效果验收通过”。

---

## 13. 最后一句审计判断

当前版本更接近“runtime remediation 中期成果”，**不是最终 authority acceptance 完成态**。
