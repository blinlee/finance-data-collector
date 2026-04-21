# finance-data-collector 全量 runtime 真相审计（加硬证据版复审）

审计时间：2026-04-20 11:09-11:40（Asia/Shanghai）  
复审方式：代码复核 + 文档对照 + CLI 实跑复现  
复审范围：
- `src/finance_data_collector/runtime/orchestrator.py`
- `src/finance_data_collector/dimensions/`
- `src/finance_data_collector/providers/`
- `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`

---

## 一、执行结论（复审后）

### 最终判断：**仍然不具备“默认 runtime = A/H 真数据 collector”资格**

这次复审没有推翻原报告的主结论，反而把证据补得更硬：

- **默认 `run` 路径仍以 representative fixture / gated / deferred 为主，不是 live fetch 主链。**
- **shared_snapshot 在维度级 truth 很诚实，但 dataset 级 truth 仍然会“看起来 available”。**
- **D15 在港股等非适用目标上是对的，但在“CN A 股无转债映射”场景上仍然违背 PRD 语义。**
- **D16 / D17 文档设计是“真实多源聚合”，默认 runtime 交付的是 representative 输入喂出来的 artifact。**
- **rule_packet 不是不存在，而是“可生成，但仍是未集成空壳”，且与 contract 文档有明确漂移。**

### 维度真实性盘点（按默认 runtime）

| 分类 | 维度 |
|---|---|
| **Representative / scaffold 主导（13）** | D1、D2、D3、D4、D5、D8、D9、D10、D11、D12、D14、D16、D17 |
| **语义或执行状态部分成立，但仍未形成真主链（3）** | D6、D7、D15 |
| **明确 deferred（1）** | D13 |

> 注：上表按“默认 runtime 是否形成真实抓取主链”划分。像 D6/D7/D15 这类维度，**状态标签可能诚实**，但并不代表已经有真实数据主链可用。

### 本次复审后的计数口径

- **真正完成默认 runtime 真抓取闭环的维度：0 / 17**
- **默认 runtime 仍主要依赖 representative scaffold / demo fixture 的维度：13 / 17**
- **仅状态诚实但未打通真实主链的维度：3 / 17**
- **明确 deferred：1 / 17**

---

## 二、审计口径（本版收紧）

本版只按下面标准认定“真数据 runtime”成立：

1. 默认 `python -m finance_data_collector.cli run <target>` 会走到**真实 provider 主链**；
2. artifact 中的主数据不是 orchestrator 写死的 representative payload；
3. `provider_attempts` / `attempted_providers` 能证明主链真的被执行，而不是 `demo_fixture` / `gated_before_enablement` / `deferred_runtime`；
4. 与 PRD / supplement / artifact contract 的语义一致。

只要有以下任一情况，就**不算真主链落地**：
- representative fixture
- demo-only digest entry
- gated but not executed
- deferred_runtime
- 本地硬编码 mapping 掩盖真实 source gap
- packet 可生成但仍是未集成壳

---

## 三、Critical Findings（附精确位置）

### C1. orchestrator 默认直接灌 representative payload，D1-D17 绝大部分不是 runtime fetch

**结论**：原报告这一条成立，而且证据更明确。默认 runtime 的主 build 路径不是“先调 provider 再按返回构建 artifact”，而是 `orchestrator` 直接把 representative 数据塞进各维度 builder。

**关键位置**：
- `src/finance_data_collector/runtime/orchestrator.py:1543-1715`
- `src/finance_data_collector/runtime/orchestrator.py:1272-1506`

**直接证据**：
- D1 写死报价：`orchestrator.py:1543-1549`
- D2 写死 recent/history bars：`orchestrator.py:1551-1559`
- D3/D5 调 `_representative_basics()` / `_representative_context()`：`orchestrator.py:1272-1292`, `1562-1577`
- D9/D10/D16/D17 使用 `_representative_*` 输入：`orchestrator.py:1295-1506`, `1609-1714`

**影响**：
- artifact 看起来“有内容”，但默认 run 并没有完成 live fetch；
- 下游若只消费 artifact，不看 `runtime_state`，极易把 representative 内容当成真数据；
- 这不是个别维度问题，而是默认 runtime 设计哲学问题。

**整改方向**：
- 把 representative build 迁出默认 `run` 路径，单独作为 `scaffold/demo` 模式；
- 默认 `run` 只能消费真实 provider 执行结果，缺失就老实输出 `source_gap / runtime_failed / not_applicable`。

---

### C2. provider route registry 仍把大面积维度显式绑定到 demo fixture 路由

**结论**：默认 runtime 即使在治理层面“诚实标注 not_attempted_yet”，本质上仍在把 representative fixture 作为主默认路由。

**关键位置**：
- `src/finance_data_collector/providers/registry.py:118-131`
- `src/finance_data_collector/providers/registry.py:133-257`
- `src/finance_data_collector/providers/registry.py:268-281`

**直接证据**：
- `_DEFAULT_PUBLIC_DIMENSIONS` 只列 D1-D8、D10、D12、D14、D15，但后面又通过 `_DEMO_FIXTURE_ROUTE_DETAILS` + `_ROUTE_OVERRIDES` 覆盖多个维度；
- `registry.py:222-227` 明确把 `a_share_equity` / `hk_equity` / `index` / `etf` 的多维度加入 representative override；
- `registry.py:250-257` 最终把这些 detail 全部转成 `build_demo_fixture_route(...)`；
- `resolve_runtime_routes()` 在 `registry.py:268-281` 中优先返回 override。

**影响**：
- “默认路由=demo fixture” 是系统行为，不是偶然 fallback；
- 只靠 artifact 内的诚实标签，并不能把它包装成真 collector。

**整改方向**：
- D1-D12、D14、D16、D17 的默认路由应回到真实 provider plan；
- representative fixture 只能在显式 `--mode scaffold` 或测试夹具路径里出现。

---

### C3. providers 层大多仍是路由/治理壳，并未提供真实外部抓取执行器

**结论**：原报告“provider 几乎没有真抓取执行器”的主判断成立，但本版将表述收紧为：
- `providers/registry.py`、`providers/ah_public.py`、`providers/jin10.py` 主要是路由/attempt metadata；
- `providers/global_regime.py` 确实有**规范化和派生逻辑**，但它消费的是已注入输入，不负责外部抓取。

**关键位置**：
- `src/finance_data_collector/providers/ah_public.py:1-56`
- `src/finance_data_collector/providers/jin10.py:1-30`
- `src/finance_data_collector/providers/registry.py:14-281`
- `src/finance_data_collector/providers/global_regime.py:320-400`

**直接证据**：
- `ah_public.py` 只有 `build_*_route` / `build_*_attempt`；
- `jin10.py` 只有 gated route / gated attempt；
- `global_regime.py` 是 `_normalize_*` / `_derive_relative_value_factors()` / `build_global_regime_board()`，没有真实外部 I/O；
- 本轮全文检索 `providers/`，未发现 `requests` / `httpx` / `akshare.*` / `yfinance` 调用入口。

**影响**：
- 文档里列出的 provider stack 还停留在治理描述 / 输入规范层，没有进入默认 runtime 执行面；
- “provider registry 很完整” 不能等价于“collector 已打通”。

**整改方向**：
- 为 D1/D2/D3/D4/D5/D14 先落真实 fetch adapter；
- `providers/` 目录需要出现可执行抓取器，而不是只有 route plan / governance layer。

---

### C4. D15 对“CN A 股无转债映射”场景的语义仍然错误，且 600519 被本地 representative mapping 掩盖

**结论**：这一条需要更精确地说：
- **港股/非适用目标的 `not_applicable` 是正确的**；
- **但对“CN A 股、没有转债映射”的情形，代码仍返回 `source_gap`，与 PRD 明确要求冲突**；
- 同时，`600519` 在默认 runtime 中被 `_REPRESENTATIVE_CONVERTIBLE_MAPPINGS` 本地硬编码映射掩盖了这个问题。

**关键位置**：
- PRD：`docs/2026-04-18-multi-market-data-stack-prd-v2.md:159`
- 本地映射：`src/finance_data_collector/runtime/orchestrator.py:193-219`
- D15 接线：`src/finance_data_collector/runtime/orchestrator.py:417-423`, `1692-1698`
- D15 builder：`src/finance_data_collector/dimensions/d15_convertible_linkage.py:70-89`, `107-122`

**直接证据**：
- PRD 明确写：**“仅对存在可转债映射的股票适用；无映射时必须标记 `not_applicable`，不得按 missing / 抓取失败处理”**；
- 但 `_build_unresolved_mapping_d15()` 在 `d15_convertible_linkage.py:70-89` 返回 `CoverageStatus.SOURCE_GAP`；
- `resolve_convertible_mapping()` 通过 `_RUNTIME_PROVIDER_REGISTRY.lookup_convertible_mapping()` 查本地表，`600519 -> 110059/茅台转债` 写死在 `orchestrator.py:193-199`；
- 默认 build D15 时直接把这个本地映射塞进去：`orchestrator.py:1692-1698`。

**影响**：
- D15 的 applicability 语义被“本地 representative 映射”污染；
- 对其他无映射 A 股目标，状态会被错误地报成 `source_gap`，这会误导整改优先级。

**整改方向**：
- 删掉默认 runtime 的 `_REPRESENTATIVE_CONVERTIBLE_MAPPINGS`；
- 把“无 mapping 的 CN A 股”改成 `not_applicable`；
- 只有“存在 mapping，但主链抓不到 linkage_snapshot/arbitrage_context”才是 `source_gap`。

---

### C5. shared_snapshot 的 dataset 级 coverage 仍然失真：维度是 `not_attempted_yet`，dataset 却仍可显示 `available`

**结论**：这一条不但成立，而且本轮已用实跑复现。shared_snapshot 的维度 truth 是诚实的，但 dataset truth 聚合仍然过宽。

**关键位置**：
- `src/finance_data_collector/runtime/orchestrator.py:1028-1147`
- `src/finance_data_collector/runtime/orchestrator.py:1183-1236`
- `tests/runtime/test_orchestrator.py:319-360`

**直接证据**：
- `_shared_snapshot_sections()` 会把 D1/D2/D8/D17、D3/D4/D5/D6/D7/D12/D14/D15、D9/D10/D11/D16 各自投影成 section，只要 section dict 存在，后续就可能被视为 dataset 有内容；
- `_build_shared_snapshot()` 在 `orchestrator.py:1203-1206` 直接用 `if market_data / financial_data / news_or_sentiment` 判 dataset 是否 `available`；
- 该逻辑**没有按维度 truth 聚合**；
- 测试 `tests/runtime/test_orchestrator.py:319-360` 只验证 section 内部的 `not_attempted_yet` 一致性，并没有拦 dataset 级 false available。

**实跑复现**：
- `600519` 的 `shared_snapshot.json` 同时出现：
  - `coverage.datasets.market_data = available`
  - `coverage.dimensions.D1 = not_attempted_yet`
  - `coverage.dimensions.D17 = not_attempted_yet`
- `00700.HK` 也出现：
  - `coverage.datasets.news_or_sentiment = available`
  - `coverage.dimensions.D10 = not_attempted_yet`

**影响**：
- dataset 级 truth 会误导上层 orchestration / consumer；
- “内层诚实、外层乐观” 比纯 demo 更危险，因为更像真数据。

**整改方向**：
- dataset coverage 必须按维度 truth 聚合，例如：只有满足阈值维度真实 available，dataset 才能标 `available`；
- 至少不能在全部依赖 representative / gated / not_attempted_yet 的情况下报 `available`。

---

### C6. rule_packet 不是缺失，而是“可生成但未集成空壳”，且已与 contract 文档漂移

**结论**：旧表述需要收紧。正确说法不是“没有 packet”，而是：**packet 能生成，但目前只是未集成空壳，并且字段语义与 contract 文档存在明显偏差。**

**关键位置**：
- `src/finance_data_collector/runtime/orchestrator.py:1248-1269`
- `src/finance_data_collector/models/rule_packet.py:24-49`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:362-390`

**直接证据**：
- `_build_rule_packet()` 只填：`input_refs`、空的 `sub_analyses` / `key_metrics`，并写入 `uncertainty_flags=["packet_builder_not_yet_integrated"]`；
- model 用的是 `target_handle` + `run_scope_ref`，而 contract 文档要求的是 `ticker`、`time_range.start_date/end_date`、`score`、`max_score`、`preliminary_signal`；
- 本轮实跑 `python -m finance_data_collector.cli run 600519 --packet --out /tmp/fdc-hard-audit-packet` 成功生成 packet，但 payload 中确实只有空壳字段与 `packet_builder_not_yet_integrated`。

**影响**：
- packet 在“文件存在性”层面成立，但在“可直接喂 child master 的业务有效性”层面不成立；
- 若按 contract 消费，现有 packet 会出现字段缺失 / 语义漂移。

**整改方向**：
- 先统一代码 model 与 contract 文档；
- 再决定 packet 是保持 run-scope 语义，还是补齐 contract 里要求的 score/signal/time_range。

---

## 四、High Findings（附精确位置）

### H1. D16 与 design doc 的“真实外部上下文主腿”仍不一致，默认 runtime 交付的是 representative macro bundle

**关键位置**：
- 文档：`docs/2026-04-18-multi-market-data-stack-prd-v2.md:160`
- 文档：`docs/2026-04-18-d16-d17-supplement-design-v2.md:127-145`
- 代码：`src/finance_data_collector/runtime/orchestrator.py:1327-1350`, `1701-1706`
- 路由：`src/finance_data_collector/providers/registry.py:174-189`, `250-257`

**证据**：
- supplement 明确要求 D16 是“digest-first + 结构化主腿”的混合层，且主 artifact 必须承载真实 macro/policy/event context；
- 默认 runtime 却直接调用 `_representative_macro_bundle()`，内容包括 `Representative macro release` / `Representative policy risk note retained.`；
- registry 还把 D16 route 绑定到 demo fixture override。

**判断**：
- D16 的 artifact 形态（md + sidecar）做对了；
- 但默认 runtime 的内容来源仍是 representative，不是文档定义的真实 external context 主腿。

---

### H2. D17 与 design doc 的“多源 global regime board”目标仍不一致，当前只是 representative inputs + 本地 normalize/derived

**关键位置**：
- 文档：`docs/2026-04-18-multi-market-data-stack-prd-v2.md:161`, `221-227`
- 文档：`docs/2026-04-18-d16-d17-supplement-design-v2.md:253-286`
- 代码：`src/finance_data_collector/runtime/orchestrator.py:1353-1506`, `1709-1714`
- 代码：`src/finance_data_collector/providers/global_regime.py:320-400`

**证据**：
- 文档要求 D17 phase 1 至少覆盖 8 个 block，且来源要落在 yfinance/FRED/akshare/Jin10/local-derived 等真实栈；
- 代码的 `_representative_global_inputs()` 把这些 provider 名字和样例数值直接写死；
- `build_global_regime_board()` 的确会规范化数据并派生 relative value，但它处理的是注入输入，不是 fetch 结果。

**判断**：
- D17 schema 和 normalization layer 已有雏形；
- 但默认 runtime 仍不是文档所说的“真实多源 global regime board”。

---

### H3. D17 coverage 判定过宽：任一 block 有 payload 就可 `available`，与“至少覆盖 8 个 block”的文档口径不匹配

**关键位置**：
- 文档：`docs/2026-04-18-multi-market-data-stack-prd-v2.md:161`
- 代码：`src/finance_data_collector/providers/global_regime.py:20-28`, `370-380`

**证据**：
- `REQUIRED_BLOCKS` 明确有 8 个 block；
- 但 `build_global_regime_board()` 在 `global_regime.py:371-380` 的判定逻辑是：**只要任一 required block 有 payload，就把整板子标为 `available`**；
- 这与文档的“phase 1 至少覆盖 8 个 block”不一致。

**影响**：
- 即使未来接上部分真实源，也会过早把 D17 说成可用；
- 容易制造“板子可用了，但实际上只亮了 1-2 个 block”的假阳性。

**整改方向**：
- D17 应至少引入 block-level coverage summary；
- 顶层 `coverage_status` 需要按 block 完成度分层，而不是 `any(...)`。

---

### H4. shared_snapshot / contract 已出现 schema 漂移，不只是 truth 聚合问题

**关键位置**：
- contract：`docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:113-117`, `333-353`
- model：`src/finance_data_collector/models/shared_snapshot.py:26-59`

**证据**：
- contract 中 `coverage_status` 约定为 `full/partial/not_applicable/missing`；
- 代码实际使用的是 `available/source_gap/runtime_failed`，并额外混入 `not_attempted_yet/gated_before_enablement`；
- contract 的 `metadata` 要求里有 `ticker/selected_analysts/snapshot_immutable/shared_inputs_precomputed/...`，现 model 并未实现这些字段。

**影响**：
- 现在不是单纯“实现未完成”，而是代码/文档 contract 已经分叉；
- 后续 consumer 若按文档接入，极易踩字段与枚举不一致。

**整改方向**：
- 二选一：
  1. 更新 contract 文档，明确 runtime 已改用 `available/source_gap/...` 体系；
  2. 回调代码，恢复与 contract 文档一致。

---

### H5. 测试基线正在固化“representative runtime 是预期行为”

**关键位置**：
- `tests/e2e/test_representative_targets.py:46-95`, `212-230`
- `tests/providers/test_runtime_routes.py:19-72`
- `tests/runtime/test_orchestrator.py:106-156`, `277-360`

**证据**：
- e2e 测试直接断言 `600519` 的 D1-D14/D16/D17 大面积为 `not_attempted_yet`；
- provider tests 直接断言 `resolve_runtime_routes("D1", "a_share_equity") == ["representative_fixture"]`；
- runtime tests 直接断言 D9/D10/D11/D16/D17 的 `runtime_mode == representative_fixture`。

**影响**：
- 这意味着当前 CI 守护的是“representative runtime 的一致性”，不是“real provider truth acceptance”；
- 一旦开始接真源，这些测试还会成为升级阻力。

**整改方向**：
- 把测试拆为两层：
  - scaffold/runtime honesty tests
  - real provider truth acceptance tests
- 后者应成为默认 collector 的准入门槛。

---

## 五、代码证据摘录（短摘录）

> 只摘关键句，不整段抄。

### 1) orchestrator 直接灌 representative payload

**`src/finance_data_collector/runtime/orchestrator.py:1543-1549`**
```python
build_d1(..., snapshot={"last_price": 100.0, "open": 99.5, "high": 101.2, "low": 98.9})
```

**`src/finance_data_collector/runtime/orchestrator.py:1609-1618`**
```python
entries=_representative_d9_entries(target_context),
overview=("Representative fixture mode: ... sample/demo placeholders ...")
```

**`src/finance_data_collector/runtime/orchestrator.py:1701-1714`**
```python
build_d16(_representative_macro_bundle(target_context), ...)
build_d17(_representative_global_inputs(target_context), ...)
```

### 2) registry 把多维度覆盖到 demo fixture route

**`src/finance_data_collector/providers/registry.py:250-257`**
```python
_ROUTE_OVERRIDES[(dimension_id, target_class)] = [
    build_demo_fixture_route(...)
]
```

### 3) D15 的本地 representative mapping

**`src/finance_data_collector/runtime/orchestrator.py:193-199`**
```python
_REPRESENTATIVE_CONVERTIBLE_MAPPINGS = {
    "600519": {"bond_code": "110059", "bond_symbol": "SH110059", "bond_name": "茅台转债"}
}
```

### 4) D15 无映射时仍走 `source_gap`

**`src/finance_data_collector/dimensions/d15_convertible_linkage.py:77-89`**
```python
coverage_status=CoverageStatus.SOURCE_GAP,
missing_reasons=["convertible bond mapping could not be resolved ..."],
uncertainty_flags=["convertible_mapping_unresolved"],
```

### 5) shared_snapshot dataset 级 coverage 判定过宽

**`src/finance_data_collector/runtime/orchestrator.py:1203-1206`**
```python
datasets = {
    "market_data": CoverageStatus.AVAILABLE if market_data else CoverageStatus.SOURCE_GAP,
    "financial_data": CoverageStatus.AVAILABLE if financial_data else CoverageStatus.SOURCE_GAP,
    "news_or_sentiment": CoverageStatus.AVAILABLE if news_or_sentiment else CoverageStatus.SOURCE_GAP,
}
```

### 6) packet 明示“未集成”

**`src/finance_data_collector/runtime/orchestrator.py:1265-1268`**
```python
sub_analyses={},
key_metrics={},
uncertainty_flags=["packet_builder_not_yet_integrated"],
```

---

## 六、实跑证据（600519 / 00700.HK）

### 复现命令

```bash
cd /home/ubuntu/.openclaw/.workspace/project/finance-data-collector
export PYTHONPATH=src
python -m finance_data_collector.cli resolve 600519
python -m finance_data_collector.cli run 600519 --out /tmp/fdc-hard-audit
python -m finance_data_collector.cli status 600519 --out /tmp/fdc-hard-audit

python -m finance_data_collector.cli resolve 00700.HK
python -m finance_data_collector.cli run 00700.HK --out /tmp/fdc-hard-audit
python -m finance_data_collector.cli status 00700.HK --out /tmp/fdc-hard-audit

python -m finance_data_collector.cli run 600519 --packet --out /tmp/fdc-hard-audit-packet
```

### A. 600519 关键现象

1. **CLI 可正常运行，说明“无 CLI / 无入口”不成立。**
   - `src/finance_data_collector/cli.py:19-124` 提供 `resolve/run/status/locate/read/explain`；
   - 本轮所有复现均通过 CLI 完成。

2. **D1 有价格，但 `runtime_state=not_attempted_yet`。**
   - 实际 artifact：`/tmp/fdc-hard-audit/runs/run_cn_equity_600519_20260420T031204788862Z_45cbb33f/dimensions/D1_quote_snapshot.json`
   - 关键现象：
     - `data.quote_snapshot = {high: 101.2, last_price: 100.0, ...}`
     - `coverage_status = not_attempted_yet`
     - `runtime_mode = representative_fixture`
     - `provider_attempts[0].outcome = demo_fixture`

3. **D17 有完整 global board 形状，但仍是 `not_attempted_yet`。**
   - artifact 中出现 `equity_indices / volatility / fx / rates / commodities / etf_flows / relative_value_factors`；
   - 但 `coverage_status = not_attempted_yet`，`runtime_mode = representative_fixture`。

4. **D15 被本地 mapping 掩盖。**
   - artifact 中 `convertible_mapping = {bond_code: 110059, bond_name: 茅台转债, ...}`；
   - 但 `linkage_snapshot` 仍为空，最终 `coverage_status = source_gap`；
   - 这证明默认 runtime 不是从真 provider 抓到了 mapping，而是吃了本地 representative mapping。

5. **shared_snapshot 数据集级仍报 `available`。**
   - 同一个 `shared_snapshot.json` 里同时出现：
     - `coverage.datasets.market_data = available`
     - `coverage.datasets.news_or_sentiment = available`
     - `coverage.dimensions.D1 = not_attempted_yet`
     - `coverage.dimensions.D17 = not_attempted_yet`
     - `news_or_sentiment.external_context.coverage_status = not_attempted_yet`

### B. 00700.HK 关键现象

1. **D6 不是 source gap，而是被明确记成 `gated_before_enablement`。**
   - artifact：`D6_fund_flow.json`
   - 关键字段：
     - `coverage_status = gated_before_enablement`
     - `provider_attempts[0].provider = jin10_etf_flows`
     - `provider_attempts[0].outcome = gated_before_enablement`
   - 这说明港股 D6 的问题是“治理未放开”，不是“已尝试但抓不到”。

2. **D15 在港股目标上是正确的 `not_applicable`。**
   - artifact：`D15_convertible_bond_linkage.json`
   - 关键字段：
     - `coverage_status = not_applicable`
     - `missing_reasons = ["convertible linkage semantics are not established for this target in P1"]`
   - 这也是为什么本次复审把 D15 结论收紧为：**问题在“CN A 无映射”路径，不在所有 target。**

3. **D10 仍是空 digest，但被包在 representative runtime 框架里。**
   - artifact：`D10_research_index.json`
   - 关键字段：
     - `entries = []`
     - `coverage_status = not_attempted_yet`
     - `runtime_mode = representative_fixture`
   - 也就是说：**港股 D10 默认 runtime 既没真抓，也没 representative 条目，只有壳。**

4. **shared_snapshot 仍把 dataset 报成 `available`。**
   - 同一个 snapshot 中：
     - `coverage.datasets.news_or_sentiment = available`
     - `coverage.dimensions.D10 = not_attempted_yet`
     - `news_or_sentiment.research_digest.entry_count = 0`

### C. packet 实跑现象（600519）

- 命令：`python -m finance_data_collector.cli run 600519 --packet --out /tmp/fdc-hard-audit-packet`
- 生成文件：
  - `runs/run_cn_equity_600519_20260420T031428626442Z_90115141/rule_packets/default.packet.json`
- 关键现象：
  - `sub_analyses = {}`
  - `key_metrics = {}`
  - `uncertainty_flags = ["packet_builder_not_yet_integrated"]`
  - 顶层字段是 `target_handle`，不是 contract 中写的 `ticker`

---

## 七、报告中已修正的错误 / 收紧的表述

1. **收紧了“CLI 缺失/不可跑”的表述。**
   - 事实：`src/finance_data_collector/cli.py:19-124` 存在且可跑；
   - 问题不在 CLI 缺失，而在 CLI 默认跑出来的 runtime 仍是 representative/gated/deferred 产物。

2. **收紧了“providers 完全没有实现”的表述。**
   - 更准确说法：`registry.py` / `ah_public.py` / `jin10.py` 主要是 route/governance 壳；
   - `global_regime.py` 有实质规范化与派生逻辑，但它不是外部抓取执行器。

3. **收紧了 D15 的批评范围。**
   - 不是“D15 全面错误”；
   - 更准确是：**非适用目标（如 00700.HK）返回 `not_applicable` 是正确的；错误发生在“CN A 股无 mapping”分支仍返回 `source_gap`。**

4. **收紧了对 packet 的说法。**
   - 不是“packet 不存在”；
   - 更准确是：**packet 可生成，但当前仍是未集成空壳，且与 contract 文档漂移。**

5. **补充了一条值得肯定但不能误判为“已完成”的事实。**
   - 当前 runtime 在 artifact 内部对 `runtime_state` / `runtime_mode` / `provider_attempts` 的诚实暴露是做得不错的；
   - 但这只能说明“诚实地承认自己还没打通”，不能说明“collector 已经打通”。

---

## 八、按 D1-D17 的证据表

| 维度 | 当前结论 | 代码证据 | 实跑/现象 |
|---|---|---|---|
| D1 | representative fixture | `orchestrator.py:1543-1549`; `d1_quote_snapshot.py:34-60`; `registry.py:222-257` | 600519 的 D1 有价格，但 `coverage_status=not_attempted_yet` |
| D2 | representative fixture | `orchestrator.py:1551-1559`; `d2_price_window.py:43-63`; `registry.py:222-257` | recent/history bars 为写死样例 |
| D3 | representative fixture | `orchestrator.py:1272-1283`, `1562-1563`; `d3_fundamentals.py:34-82` | 基本面来自 `_representative_basics()` |
| D4 | representative fixture | `orchestrator.py:1565-1568`; `d4_valuation_ratios.py:47-77`; `registry.py:222-257` | `pe_ttm/pb` 直接写死 |
| D5 | representative fixture | `orchestrator.py:1286-1292`, `1570-1577`; `d5_industry_board_concept.py:52-78` | 行业/概念/peer 均来自 representative context |
| D6 | A 股/ETF 为 representative；港股为 gated | `orchestrator.py:1580-1586`; `registry.py:237-247`; `d6_fund_flow.py:46-93` | 600519 为 representative；00700.HK 为 `gated_before_enablement` |
| D7 | A 股为 representative；部分 target 不适用 | `orchestrator.py:1588-1595`; `d7_market_structure.py:49-97`; `orchestrator.py:852-878`（matrix 机制） | 600519 有样例 order_book；00700.HK 在 snapshot 中为 `not_applicable` |
| D8 | representative fixture | `orchestrator.py:1597-1606`; `d8_market_heat.py:45-75`; `registry.py:222-257` | heat/breadth/sentiment_proxies 为写死样例 |
| D9 | representative digest | `orchestrator.py:1295-1307`, `1609-1619`; `d9_news_digest.py:40-90`; `registry.py:133-149,250-257` | 标题明确含 `retained in representative runtime sample` |
| D10 | representative digest / 港股为空壳 | `orchestrator.py:1310-1323`, `1622-1634`; `d10_research_digest.py:79-140`; `registry.py:150-156,250-257` | 600519 有 representative report；00700.HK `entries=[]` 且 `not_attempted_yet` |
| D11 | representative digest | `orchestrator.py:1636-1667`; `d11_sentiment_digest.py:124-170`; `registry.py:158-173,250-257` | topic 和 representative_items 都是样例 |
| D12 | representative structured payload | `orchestrator.py:1669-1676`; `d12_event_rule_metadata.py:45-78`; `registry.py:222-257` | `earnings_window/lot_size` 为写死样例 |
| D13 | deferred runtime | `orchestrator.py:852-878`, `1679`; contract slot `orchestrator.py:180-183` | `runtime_state=deferred_runtime`，只有 planned_ref |
| D14 | representative fixture | `orchestrator.py:1681-1689`; `d14_index_benchmark.py:45-80`; `registry.py:222-257` | benchmark/breadth/relative strength 为写死样例 |
| D15 | 语义部分正确，但 CN A 无 mapping 路径错误且被本地 mapping 掩盖 | `orchestrator.py:193-219`, `417-423`, `1692-1698`; `d15_convertible_linkage.py:70-89`, `107-147`; PRD `...prd-v2.md:159` | 600519 吃到本地映射后仍 `source_gap`；00700.HK 为正确 `not_applicable` |
| D16 | representative macro bundle | `orchestrator.py:1327-1350`, `1701-1706`; `d16_external_context.py:83-133`; `registry.py:174-189,250-257` | snapshot 中 `external_context.entry_count=1` 但 `coverage_status=not_attempted_yet` |
| D17 | representative global inputs + normalize/derived layer | `orchestrator.py:1353-1506`, `1709-1714`; `global_regime.py:320-400`; docs `...supplement-design-v2.md:253-286` | 600519 D17 board 内容丰富，但仍 `runtime_mode=representative_fixture` |

---

## 九、整改优先级（按证据重排）

### P0：先把默认 runtime 从 representative 模式里解耦
1. 停止 D1-D12、D14、D16、D17 的默认 demo fixture override；
2. representative payload 改为显式 scaffold/test mode；
3. shared_snapshot dataset coverage 改按维度 truth 聚合；
4. D15 去掉默认本地 mapping，并修正“CN A 无 mapping => not_applicable”。

### P1：先打通最小可用真主链
优先顺序不变，但建议更聚焦：
- D1 / D2 / D3 / D4 / D5 / D14
- 先完成 A 股最小闭环，再扩港股

### P2：处理语义最容易误导上层的维度
- D6（港股 gating -> 真 route）
- D10（港股 research 不能长期保持空壳）
- D16 / D17（从 representative 输入切换到真实 source aggregation）

### P3：统一 contract
- shared_snapshot：枚举、metadata 字段、coverage 语义
- rule_packet：字段命名与必填项

### P4：重写测试基线
从当前的：
- `representative runtime honesty acceptance`

升级为两层：
- `scaffold honesty acceptance`
- `real provider truth acceptance`

---

## 十、最终裁决

本次复审后，原报告的核心判断**没有被推翻**，但几处表述已收紧：

- 不是“完全没有 CLI”，而是 **CLI 能跑，但默认 runtime 不是 live collector**；
- 不是“providers 完全没逻辑”，而是 **已有治理/规范化层，但缺真实抓取执行层**；
- 不是“D15 全部错误”，而是 **港股 not_applicable 是对的，CN A 无 mapping 路径仍然错**；
- 不是“packet 不存在”，而是 **packet 可生成但未集成、且 contract 已漂移**。

因此最终结论维持：

> **当前 finance-data-collector 的默认 runtime，仍是“带诚实标签的 representative scaffold runtime”，不是“默认可用的 A/H 真数据 collector runtime”。**

这份结论现在已经有：
- 精确代码位置
- 短摘录
- 600519 / 00700.HK 实跑证据
- 对原表述的修正记录
- D1-D17 逐维证据表

可以直接作为整改依据继续推进。