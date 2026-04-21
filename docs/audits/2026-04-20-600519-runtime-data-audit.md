# finance-data-collector：600519 数据真伪与时效审计报告

- 日期：2026-04-20
- 审计对象：`finance-data-collector`
- 审计目标：验证 `600519`（贵州茅台）本地 runtime artifacts 的数据真实性、时效性、控制面一致性与 CLI 可用性
- 审计人：龙虾大帝
- 审计结论等级：**高风险不通过**

---

## 一、执行摘要

本轮对 `600519` 的 runtime 进行逐项核查后，结论非常明确：

1. **当前 run 产出的多数维度并不是真实在线抓取数据，而是代码内置的 representative / sample / fixture 字面量。**
2. **部分本地 artifact 文件体显示 `coverage_status=available`，但 `status` / `shared_snapshot` / `artifact_index` 又将同一维度呈现为 `not_attempted_yet`。** 这会直接误导使用者。
3. **至少 D1（行情）、D9（新闻）、D16（宏观）、D17（全球 regime）都能证明不是“真实当前节点数据”。**
4. **CLI 入口存在交付问题**：`python -m finance_data_collector.cli ...` 不会正常执行命令；`fdc` 也未在当前 shell PATH 中可直接使用。

一句话总结：

> **当前这套 runtime 更像“带有真实 schema 的 acceptance/scaffold 演示运行时”，而不是“真实行情/新闻采集器”。**

因此，若目标是给分析链路喂“可用于投资/研究判断的当前数据”，当前状态**不合格**。

---

## 二、审计范围与方法

### 2.1 审计范围

本次仅审计单目标：`600519`。

实际执行流程：

1. `resolve 600519`
2. `run 600519 --out /tmp/fdc-moutai`
3. `status 600519 --out /tmp/fdc-moutai`
4. 抽样读取本地 artifacts
5. 对照源码中的 runtime builder
6. 使用外部公开页面（东方财富）核对价格、时间与近期事件

### 2.2 本地产物根目录

本次 run 的实际落盘目录：

```text
/tmp/fdc-moutai/
```

具体 run 目录：

```text
/tmp/fdc-moutai/runs/run_cn_equity_600519_20260420T002919152787Z_71453f35/
```

共享目录：

```text
/tmp/fdc-moutai/shared/
```

---

## 三、关键结论

### 3.1 数据是真的吗？

**多数关键维度不是真实抓取。**

证据不是“猜测”，而是源码直接写死。

#### 证据 A：D1 行情是硬编码字面量

源码：`src/finance_data_collector/runtime/orchestrator.py:1538-1545`

```python
add_structured(
    build_d1(
        target_context,
        run_id=layout.run_id,
        as_of=generated_at,
        snapshot={"last_price": 100.0, "open": 99.5, "high": 101.2, "low": 98.9},
    )
)
```

这说明 D1 的本地行情并非调用真实 provider 后返回，而是直接把固定字面量灌进 builder。

#### 证据 B：D2 K 线窗口也是硬编码字面量

源码：`orchestrator.py:1546-1555`

```python
recent_bars=[{"date": "2026-04-18", "close": 100.0, "volume": 1200}],
history_bars=[{"date": "2026-03-31", "close": 96.4, "volume": 980}],
```

#### 证据 C：D9 新闻是 representative sample

源码：`orchestrator.py:1290-1302`

```python
"title": f"{target_context.symbol} retained in representative runtime sample",
"summary": "Representative event retained to prove digest-first runtime persistence.",
```

并在 `orchestrator.py:1604-1611` 被直接喂给 `build_d9()`。

#### 证据 D：D10 / D11 / D16 / D17 都是 representative sample

- D10：`orchestrator.py:1305-1319`
- D11：`orchestrator.py:1623-1650`
- D16：`orchestrator.py:1322-1345`, `1684-...`
- D17：`orchestrator.py:1348-1500`

示例：

```python
"title": "Representative macro release"
"summary": "Representative macro event retained for runtime acceptance."
```

以及：

```python
"display_name": "S&P 500",
"price_like": {"latest_value": 5188.0, "change_5d": -0.82, "change_20d": 1.74}
```

这些值不是“运行时实时取到的结果”，而是内置样本。

### 3.2 是不是当前节点的行情数据？

**不是。至少 D1 明确不是。**

#### 本地 D1 文件

文件：

```text
/tmp/fdc-moutai/runs/run_cn_equity_600519_20260420T002919152787Z_71453f35/dimensions/D1_quote_snapshot.json
```

内容核心：

```json
{
  "coverage_status": "available",
  "data": {
    "quote_snapshot": {
      "high": 101.2,
      "last_price": 100.0,
      "low": 98.9,
      "open": 99.5
    }
  }
}
```

#### 外部真值锚点（东方财富页面）

通过浏览器页面实际读取到：

- 页面标题：`贵州茅台 1407.24 -55.60(-3.80%)最新价格_行情_走势图—东方财富网`
- 页面正文可见：
  - 时间：`（2026-04-17 星期五 16:11:39）交易状态: 休市`
  - 最新价：`1407.24`
  - 今开：`1400.00`
  - 最高：`1421.00`
  - 最低：`1399.87`
  - 昨收：`1462.84`

与本地 D1 的：

- `last_price=100.0`
- `open=99.5`
- `high=101.2`
- `low=98.9`

**完全不符。**

结论：

> **D1 不是当前节点真实行情数据，而是样本数据。**

### 3.3 时间对吗？会不会拿的是旧数据？

结论分两层：

#### 层 A：artifact 的 `as_of` / `generated_at` 是本轮 run 时间

这是对的。比如 D1 / D9 文件里的：

- `as_of = 2026-04-20T00:29:19.152787Z`
- `generated_at = 2026-04-20T00:29:19.xxxxxxxZ`

说明文件是当前 run 生成的。

#### 层 B：artifact 内容引用的数据时间与事件内容，不代表真实当前数据

这层有问题。

例如 D9：

```json
{
  "date": "2026-04-19",
  "title": "SH600519 retained in representative runtime sample",
  "summary": "Representative event retained to prove digest-first runtime persistence."
}
```

这条的日期写成了 2026-04-19，看起来“挺新”，但内容本身就是样本句子，不是真实公告标题。

对照外部页面可见的近期真实事件有：

- `2026-04-19`：发布《2025年报点评：稳价优先，蓄力2026》研报
- `2026-04-18`：发布《Q4积极出清，看好发展新阶段》等 2 条研报
- `2026-04-17`：多条股东户数 / 分红 / 披露日 / 公司投资信息

而本地 D9 / D10 并未返回这些真实条目，而是 representative 文本。

结论：

> **当前系统会生成“当前 run 时间戳 + 近日期样本内容”的 artifact。**
> 这会制造一种“数据很新”的错觉，但不等于数据内容真实。

---

## 四、本地产物核查结果

### 4.1 已实际落盘的文件

本轮 run 实际生成了：

- `request.json`
- `artifact_index.json`
- `shared_snapshot.json`
- `D1`~`D12`
- `D14`
- `D15`
- `D16`
- `D17`
- 以及 digest markdown sidecar 对（如 D9 / D10 / D11 / D16）

缺失的是：

- `D13`：这是设计上 `deferred_runtime`

### 4.2 D9 文件内容核查

文件：

```text
.../dimensions/D9_news_events_index.json
.../dimensions/D9_news_events.md
```

内容核心：

- 标题：`SH600519 retained in representative runtime sample`
- 摘要：`Representative event retained to prove digest-first runtime persistence.`

结论：

> **D9 结构是对的，但内容不是实际新闻抓取。**

### 4.3 D15 文件内容核查

文件：

```text
.../dimensions/D15_convertible_bond_linkage.json
```

内容核心：

- `convertible_mapping`：
  - `bond_code = 110059`
  - `bond_name = 茅台转债`
  - `bond_symbol = SH110059`
- `linkage_snapshot = {}`
- `coverage_status = source_gap`

结论：

> **D15 是当前最“诚实”的一类 artifact：mapping 有值，但实际 linkage 没拿到，于是返回 source_gap。**

这部分不像瞎编，更像“映射成功，后续数据没抓到”。

### 4.4 D16 / D17 文件内容核查

#### D16

文件中直接出现：

- `title = Representative macro release`
- `summary = Representative macro event retained for runtime acceptance.`

结论：**样本数据。**

#### D17

D17 的 shape 很完整，但内容是由 `_representative_global_inputs()` 统一喂入的固定样本，包括：

- `S&P 500 = 5188.0`
- `CSI 300 = 3642.2`
- `HSI = 17140.3`
- `Gold = 2388.2`
- `WTI = 81.3`
- `GLD = 874.3`

结论：

> **D17 不是本轮运行时向各 provider 拉取的新鲜真值，而是内置 representative board。**

---

## 五、控制面一致性问题

### 5.1 现象

`status` / `shared_snapshot` / `artifact_index` 对很多维度显示：

- `not_attempted_yet`

但实际 dimension 文件本体里却写着：

- `coverage_status = available`

已确认存在这一冲突的维度至少包括：

- D1
- D9
- D16
- D17

### 5.2 证据

#### 本地文件体

- `D1_quote_snapshot.json` → `coverage_status=available`
- `D9_news_events_index.json` → `coverage_status=available`
- `D16_external_macro_events_index.json` → `coverage_status=available`
- `D17_global_regime_factor_board.json` → `coverage_status=available`

#### `status` 返回

对应维度在 `coverage_summary` / `dimension_matrix` 中却显示：

- `D1 = not_attempted_yet`
- `D9 = not_attempted_yet`
- `D16 = not_attempted_yet`
- `D17 = not_attempted_yet`

### 5.3 根因分析

源码：`orchestrator.py:737-839`

- `DimensionRecord.coverage_status` 先保留 artifact 原始状态（例如 `AVAILABLE`）
- 但 `runtime_state = derive_runtime_state(...)` 可能因为 provider attempt 被解释为 `not_attempted_yet`

然后：

源码：`orchestrator.py:605-610`

```python
def _surfaced_coverage_status(coverage_status, runtime_state):
    if runtime_state in {"not_attempted_yet", "gated_before_enablement"}:
        return runtime_state
    return coverage_status.value
```

再结合：`orchestrator.py:659-670`

```python
def _persist_dimension_payload(record, payload):
    persisted_payload = deepcopy(payload)
    persist_json(..., persisted_payload)
    return _surfaced_dimension_payload(payload, record)
```

这里的关键问题是：

- **落盘的文件**保存的是 `persisted_payload`（原始 artifact body）
- **shared_snapshot / status 用的**却是 `_surfaced_dimension_payload(...)` 的视图结果

因此出现：

> **同一维度，本地文件体 = available；控制面视图 = not_attempted_yet。**

### 5.4 风险

这是高风险认知错乱：

- 人看文件，会以为数据拿到了
- 人看 status，会以为没跑
- agent 做自动判断时，也容易两边踩空

结论：

> **当前控制面与数据面未统一，属于必须修复的问题。**

---

## 六、CLI 交付问题

### 6.1 现象

当前直接运行：

```bash
python -m finance_data_collector.cli resolve 600519
```

不会正常执行命令。

`fdc` 也未在当前 shell PATH 中可直接调用。

### 6.2 根因

`src/finance_data_collector/cli.py` 中只定义了 Typer `app` 和各 command，但文件末尾没有显式入口：

```python
if __name__ == "__main__":
    app()
```

文件结尾停在：

```python
_echo_json(explain_artifact(out, identifier, artifact_id))
```

结论：

> **CLI 逻辑存在，但标准模块入口未收口。**

本次实际上是通过以下临时方式运行的：

```bash
PYTHONPATH=src python -c 'from finance_data_collector.cli import app; app()' run 600519 --out /tmp/fdc-moutai
```

---

## 七、逐项问题清单

| ID | 严重级别 | 位置 | 问题 | 结论 |
|---|---|---|---|---|
| A1 | Critical | `runtime/orchestrator.py` | D1/D2/D5-D12/D14/D16/D17 由 representative/sample literals 构造 | 不是真实数据采集 |
| A2 | Critical | 本地 D1 artifact vs 外部页面 | 茅台本地 D1 数值与真实页面完全不符 | D1 为样本，非真实行情 |
| A3 | High | D9/D10/D11/D16 文本内容 | digest 内容使用 representative 标题/摘要 | 非真实新闻/研报/宏观内容 |
| A4 | High | `status` / `shared_snapshot` / 本地 artifact body | 同一维度状态不一致（available vs not_attempted_yet） | 控制面与数据面分裂 |
| A5 | Medium | `cli.py` | 缺标准模块入口，`python -m` 体验异常 | CLI 交付未收口 |
| A6 | Medium | 时效表达 | 文件 `as_of` 是当前 run 时间，但内容不保证真实当前数据 | 易造成“新鲜但不真实”的误判 |
| A7 | Medium | SKILL / README 叙述风险 | 容易让使用者误把 scaffold runtime 当成真实收集器 | 文档需进一步降噪与加警示 |

---

## 八、能不能用于真实分析？

**当前不能。**

至少不能直接用于以下用途：

- 投资研究判断
- 行情追踪
- 新闻时效分析
- 事件驱动分析
- 因子状态判断

因为这些场景最底层要求是：

1. 数据真实
2. 时间明确
3. provider 路由真执行
4. 控制面与数据面一致

而当前 1 / 3 / 4 都不满足。

---

## 九、整改建议

### 9.1 P0：先把“样本模式”和“真实抓取模式”彻底分开

必须避免 representative payload 冒充真实 runtime artifact。

建议：

- 新增显式模式字段：
  - `runtime_mode = representative_fixture | real_fetch`
- 或直接把当前 scaffold 路径改名为：
  - `run_demo`
  - `run_fixture`
  - `run_acceptance_sample`
- 严禁在 `real fetch` 路径里继续写 representative literals

### 9.2 P0：统一 status / shared_snapshot / dimension body 的 truth

必须保证以下三者一致：

- 本地 dimension artifact body
- `artifact_index`
- `shared_snapshot` / `status`

至少要做到：

- 如果文件体是 `available`，状态面不能再说 `not_attempted_yet`
- 如果状态面是 `not_attempted_yet`，文件体就不该长成“像真实数据已到位”的样子

### 9.3 P0：把真实 provider 抓取单独打通一条最小主链

先别求全维度。

建议优先只做这条真链：

- D1：实时/收盘行情
- D2：最近 N 日 K 线
- D9：近期公告/新闻
- D15：可转债映射 + linkage（若能）

只要这 4 个维度能真正在线拉到、时间可验证、状态诚实，其余维度再逐步补。

### 9.4 P1：补 CLI 模块入口与安装验证

- 补 `if __name__ == "__main__": app()`
- 确保 `fdc` console entry 真能在预期环境中调用
- 把这一点加到 smoke test

### 9.5 P1：在文档与 skill 中显式声明当前 runtime 性质

必须明确写：

- 哪些维度仍为 representative scaffold
- 哪些是 provider attempted but source-gap
- 哪些才是真正 real fetch

否则 skill 侧会误导 agent。

---

## 十、最终判词

> **当前 `finance-data-collector` 对 `600519` 的这轮 run，已经证明“artifact runtime 框架能落盘”，但没有证明“真实数据采集能力可用”。**

更直白点：

- **框架层：能跑**
- **样本层：很多**
- **真数据层：没有收实**
- **研究可用性：当前不合格**

在完成真实 provider 主链、控制面 truth 统一、CLI 收口之前，不应把这套东西宣称为“已能收集茅台当前多维数据”。

---

## 附录 A：关键证据摘要

### A.1 真实外部锚点（东方财富页面）

页面标题读取结果：

```text
贵州茅台 1407.24 -55.60(-3.80%)最新价格_行情_走势图—东方财富网
```

页面正文读取到：

```text
（2026-04-17 星期五 16:11:39）交易状态: 休市
1407.24
今开：1400.00
最高：1421.00
最低：1399.87
昨收：1462.84
```

### A.2 本地 D1 文件值

```json
{"last_price": 100.0, "open": 99.5, "high": 101.2, "low": 98.9}
```

### A.3 本地 D9 文件标题

```text
SH600519 retained in representative runtime sample
```

### A.4 源码关键行

- D9 representative entry：`orchestrator.py:1290-1302`
- D16 representative macro：`orchestrator.py:1322-1345`
- D17 representative global board：`orchestrator.py:1348-1500`
- D1/D2 直接写死字面量：`orchestrator.py:1538-1555`
- 状态面覆盖逻辑：`orchestrator.py:605-610`
- 落盘与 surfaced 分离：`orchestrator.py:659-670`
- CLI 缺模块入口：`src/finance_data_collector/cli.py`

---

## 附录 B：修复清单

> 目标：把当前“representative scaffold runtime”收束成“真实可验证的数据采集 runtime”。

### P0（必须先修）

- [ ] **移除或隔离 representative/sample 注入路径**
  - [ ] 不再让 `run_collection()` 默认写入 `_representative_*` 字面量
  - [ ] 若仍保留 demo 模式，必须显式改名为 `demo/fixture/sample` 模式，不能伪装成真实运行
  - [ ] 在 artifact 中新增显式字段标记：`runtime_mode=real_fetch|representative_fixture`

- [ ] **打通最小真实抓取主链**
  - [ ] D1：真实行情快照（至少 last/open/high/low + 明确时间）
  - [ ] D2：真实最近 N 日 K 线
  - [ ] D9：真实新闻/公告/事件流
  - [ ] D15：真实可转债映射 + linkage（如果 linkage 抓不到，诚实返回 source_gap）

- [ ] **统一控制面与数据面 truth**
  - [ ] `status`
  - [ ] `shared_snapshot`
  - [ ] `artifact_index`
  - [ ] dimension artifact body
  - [ ] 四者对同一维度的 `coverage_status/runtime_state` 必须一致
  - [ ] 若维度仍是 `not_attempted_yet`，文件体不得伪装成 `available`

- [ ] **补“真实性守门”校验**
  - [ ] 对 D1 增加 sanity check（例如价格区间不得明显离谱）
  - [ ] 对 D9/D10 增加“不得出现 representative/sample 文案”检查
  - [ ] 对 D16/D17 增加“真实 provider 执行证据”校验

### P1（高优先级）

- [ ] **修 CLI 入口**
  - [ ] 在 `src/finance_data_collector/cli.py` 补 `if __name__ == "__main__": app()`
  - [ ] 验证 `python -m finance_data_collector.cli ...` 可直接运行
  - [ ] 验证 `fdc` console entry 在预期环境中可用

- [ ] **补回归测试：真实/样本模式不得混淆**
  - [ ] 测试 real-fetch 模式下禁止 representative literals 落盘
  - [ ] 测试 demo/fixture 模式下必须显式标记 demo 身份
  - [ ] 测试 `status` 与 artifact body 的状态一致性

- [ ] **补时效校验**
  - [ ] D1/D2 要暴露明确数据时间或交易日
  - [ ] D9/D10/D16 需要保留事件日期/发布时间
  - [ ] 对过旧数据给出 `stale` / `delayed` / `market_closed_last_update` 等明确标签

### P2（收口与治理）

- [ ] **修文档和 skill 口径**
  - [ ] README 明确区分 scaffold runtime 与 real-fetch runtime
  - [ ] SKILL.md 明确哪些维度已真实抓取、哪些仍是 scaffold
  - [ ] quickstart 不得再让用户误以为当前已能收集真实全维数据

- [ ] **补审计脚本或审计命令**
  - [ ] 提供一条自动审计命令，检查 representative 文本、时间戳、状态一致性、关键字段真值
  - [ ] 支持抽样比对至少一个外部行情真值源

### 建议验收顺序

1. 先修 `run_collection()` 的 representative 注入问题
2. 再打通 D1 / D2 / D9 / D15 的真实主链
3. 再统一 `status/shared_snapshot/artifact body` 的 truth
4. 再修 CLI 入口与 smoke tests
5. 最后更新 README / SKILL / quickstart 与审计文档
