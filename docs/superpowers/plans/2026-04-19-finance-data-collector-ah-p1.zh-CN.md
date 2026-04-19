# Finance Data Collector A/H P1 实施计划

> **给 agentic workers：** 必须使用 `superpowers:subagent-driven-development`（若有 subagent 能力）或 `superpowers:executing-plans` 来执行本计划。所有步骤使用 checkbox（`- [ ]`）语法追踪。

**目标：** 构建 `finance-data-collector` 的首个可运行 A/H P1 基础设施，包括运行时 contract、artifact 持久化、CLI 命令族、结构化 / digest 维度 builder、D16/D17 基线，以及 agent-facing skill/reference 资产。

**架构：** 本次实现采用 substrate-first 的 Python 包结构：先用 Pydantic 建立运行时 contract，结合显式 provider governance 元数据，再通过 Typer 提供薄 CLI，按语义家族组织各维度 builder。共享运行时对象（`request`、registry、artifact index、snapshot、packet）优先于维度实现，维度能力再叠在其上，最后再把 CLI/skill 外形接出来，避免把 stdout 变成数据面。

**技术栈：** Python 3.11、Typer、Pydantic v2、httpx、pytest、pytest-cov、ruff

---

## 规范输入 / 绑定引用

以下文档对实现与 review 都是 **binding** 的，不是“顺手参考”。

### 主 spec
- `docs/superpowers/specs/2026-04-19-finance-data-collector-ah-p1-design.md`

### Freeze carry-forward 与 contracts
- `docs/superpowers/contracts/2026-04-19-v2-freeze-carry-forward-matrix.md`
- `docs/superpowers/contracts/2026-04-19-shared-runtime-objects-contract.md`
- `docs/superpowers/contracts/2026-04-19-dimension-artifact-contract.md`
- `docs/superpowers/contracts/2026-04-19-d16-d17-implementation-annex.md`
- `docs/superpowers/contracts/2026-04-19-provider-governance-and-activation-policy.md`

### 历史背景材料（不是主权威，但仍有约束背景）
- `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`

## 优先级

同一主题若出现在多份文档中，优先级如下：

1. 主 spec
2. contract / annex pack
3. 本 implementation plan
4. 临场自由解释

如果本计划对某个细节没有展开，implementer 必须遵守被引用的 contract/annex，而不是自行脑补。

## 实施排序铁律

P1 实施默认采用 **primary-first**，而不是把所有候选路线按同等优先级并行铺开。

解释如下：

- 当前实施波次应先把每个 in-scope dimension/capability 的 `primary` 路线做成可运行、可测试的主线，
- `backup` 是 fallback 资产，除非任务明确要求，否则不应被视作同波次等强度交付物，
- `enhancement` / `research_only` 可以保留为证据层或辅助输入，但不属于首轮必交表面，
- `gated` 路线可以保留 hook 或 runtime-visible honesty state，但不得在首轮被提升为 default-enabled happy path。

这条铁律就是为了防止范围扩散，尤其是 D11 / D16 / D17 这类 source-heavy 维度。

## 计划中的文件结构

### 核心包
- 创建：`src/finance_data_collector/__init__.py` — 包标记
- 创建：`src/finance_data_collector/settings.py` — 运行路径、环境默认值、与 CLI 无关的设置
- 创建：`src/finance_data_collector/enums.py` — coverage status、provider role、activation policy、target family、market、artifact family 等共享枚举
- 创建：`src/finance_data_collector/cli.py` — Typer 入口，暴露 `resolve`、`run`、`status`、`locate`、`read`、`explain`

### 运行时 contracts / models
- 创建：`src/finance_data_collector/models/common.py` — 共享 metadata、identity slice、state/uncertainty helper
- 创建：`src/finance_data_collector/models/identity.py` — shared canonical identity registry model
- 创建：`src/finance_data_collector/models/request.py` — request model 与校验
- 创建：`src/finance_data_collector/models/artifact_index.py` — artifact index model
- 创建：`src/finance_data_collector/models/shared_snapshot.py` — shared snapshot model
- 创建：`src/finance_data_collector/models/rule_packet.py` — on-demand packet model

### 运行时 / orchestration
- 创建：`src/finance_data_collector/runtime/paths.py` — run 目录布局与路径 helper
- 创建：`src/finance_data_collector/runtime/storage.py` — artifact 的 JSON/Markdown 读写 helper
- 创建：`src/finance_data_collector/runtime/explain.py` — gap/fallback/state explain helper
- 创建：`src/finance_data_collector/runtime/orchestrator.py` — 顶层运行顺序 `request -> resolve -> build -> index -> snapshot -> optional packet`
- 创建：`src/finance_data_collector/runtime/readers.py` — 供 CLI 轻量读取 slice 的 helper

### 目标解析 / resolve
- 创建：`src/finance_data_collector/resolve/normalizer.py` — target normalization 与歧义处理
- 创建：`src/finance_data_collector/resolve/catalog.py` — canonical target catalog bootstrap 与 lookup helper

### Provider governance 与 adapters
- 创建：`src/finance_data_collector/providers/base.py` — adapter interface 与结果 envelope
- 创建：`src/finance_data_collector/providers/governance.py` — provider metadata、activation policy、fallback rule
- 创建：`src/finance_data_collector/providers/registry.py` — 运行时 provider registry
- 创建：`src/finance_data_collector/providers/ah_public.py` — A/H public-first adapter helper
- 创建：`src/finance_data_collector/providers/jin10.py` — D16 与 gated ETF flows 的 Jin10 helper
- 创建：`src/finance_data_collector/providers/global_regime.py` — D17 provider 聚合 helper

### 各维度 builder
- 创建：`src/finance_data_collector/dimensions/base.py` — 公共 builder interface 与 artifact helper
- 创建：`src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- 创建：`src/finance_data_collector/dimensions/d2_price_window.py`
- 创建：`src/finance_data_collector/dimensions/d3_fundamentals.py`
- 创建：`src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- 创建：`src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- 创建：`src/finance_data_collector/dimensions/d6_fund_flow.py`
- 创建：`src/finance_data_collector/dimensions/d7_market_structure.py`
- 创建：`src/finance_data_collector/dimensions/d8_market_heat.py`
- 创建：`src/finance_data_collector/dimensions/d9_news_digest.py`
- 创建：`src/finance_data_collector/dimensions/d10_research_digest.py`
- 创建：`src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- 创建：`src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- 创建：`src/finance_data_collector/dimensions/d14_index_benchmark.py`
- 创建：`src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- 创建：`src/finance_data_collector/dimensions/d16_external_context.py`
- 创建：`src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`

### Skill 与 references
- 创建：`SKILL.md` — 项目 skill 的使用约定
- 创建：`references/quickstart.md` — 按目标类划分的高层工作流
- 创建：`references/artifact-interpretation.md` — structured/digest 输出如何解读
- 创建：`references/known-limitations.md` — gaps、gated providers、unresolved item 行为

### 测试
- 创建：`tests/test_enums_and_common_models.py`
- 创建：`tests/models/test_identity_registry.py`
- 创建：`tests/models/test_request.py`
- 创建：`tests/models/test_artifact_index.py`
- 创建：`tests/models/test_shared_snapshot.py`
- 创建：`tests/models/test_rule_packet.py`
- 创建：`tests/runtime/test_paths_and_storage.py`
- 创建：`tests/runtime/test_explain.py`
- 创建：`tests/runtime/test_orchestrator.py`
- 创建：`tests/resolve/test_normalizer.py`
- 创建：`tests/providers/test_governance.py`
- 创建：`tests/dimensions/test_d1_d4_structured_family.py`
- 创建：`tests/dimensions/test_d5_d8_context_family.py`
- 创建：`tests/dimensions/test_d9_d11_digest_family.py`
- 创建：`tests/dimensions/test_d12_d15_metadata_family.py`
- 创建：`tests/dimensions/test_d16_external_context.py`
- 创建：`tests/dimensions/test_d17_global_regime_factor_board.py`
- 创建：`tests/cli/test_cli_smoke.py`
- 创建：`tests/e2e/test_representative_targets.py`

### 工具与打包
- 创建：`pyproject.toml`
- 创建：`README.md`
- 创建：`.python-version`（如果本地工作流需要固定版本，可选）

---

### Task 1：建立 Python 项目与工具链基线

**文件：**
- 创建：`pyproject.toml`
- 创建：`README.md`
- 创建：`src/finance_data_collector/__init__.py`
- 创建：`src/finance_data_collector/settings.py`
- 创建：`tests/test_enums_and_common_models.py`

**受约束于：** 主 spec §4/§5/§17，本计划文件结构

- [ ] **Step 1：先写会失败的打包 / 工具链 smoke test**

```python
from finance_data_collector import __all__


def test_package_imports():
    assert isinstance(__all__, list)
```

- [ ] **Step 2：运行测试，确认先失败**

Run: `pytest tests/test_enums_and_common_models.py -q`
Expected: FAIL，报 `ModuleNotFoundError: No module named 'finance_data_collector'`

- [ ] **Step 3：补包骨架与工具配置**

```toml
[build-system]
requires = ["setuptools>=69", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "finance-data-collector"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["typer>=0.12", "pydantic>=2.7", "httpx>=0.27"]

[project.optional-dependencies]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.4"]

[project.scripts]
fdc = "finance_data_collector.cli:app"

[tool.setuptools]
package-dir = {"" = "src"}

[tool.setuptools.packages.find]
where = ["src"]
```

```python
__all__ = ["__version__"]
__version__ = "0.1.0"
```

- [ ] **Step 4：用 editable mode 安装项目，确保 `src/` 导入与 `fdc` 在本地测试中可用**

Run: `python -m pip install -e .[dev]`
Expected: editable install 成功，repo checkout 下的 `finance_data_collector` 可被导入，`fdc` 入口也可解析

- [ ] **Step 5：补最小 settings 模块**

```python
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_ROOT = PROJECT_ROOT / "artifacts"
```

- [ ] **Step 6：再跑测试，确认通过**

Run: `pytest tests/test_enums_and_common_models.py -q`
Expected: PASS

- [ ] **Step 7：提交**

```bash
git add pyproject.toml README.md src/finance_data_collector/__init__.py src/finance_data_collector/settings.py tests/test_enums_and_common_models.py
git commit -m "chore: bootstrap finance-data-collector package"
```

### Task 2：实现共享枚举与运行时 contract models

**文件：**
- 创建：`src/finance_data_collector/enums.py`
- 创建：`src/finance_data_collector/models/common.py`
- 创建：`src/finance_data_collector/models/identity.py`
- 创建：`src/finance_data_collector/models/request.py`
- 创建：`src/finance_data_collector/models/artifact_index.py`
- 创建：`src/finance_data_collector/models/shared_snapshot.py`
- 创建：`src/finance_data_collector/models/rule_packet.py`
- 创建：`tests/models/test_identity_registry.py`
- 创建：`tests/models/test_request.py`
- 创建：`tests/models/test_artifact_index.py`
- 创建：`tests/models/test_shared_snapshot.py`
- 创建：`tests/models/test_rule_packet.py`

**受约束于：** 主 spec §9/§10/§13/§15，`2026-04-19-shared-runtime-objects-contract.md`，`2026-04-19-dimension-artifact-contract.md`

- [ ] **Step 1：先写 request / registry / index / snapshot / packet 的失败测试**
- [ ] **Step 2：运行 `pytest tests/models -q`，确认失败**
- [ ] **Step 3：实现枚举与通用 identity/state models**

```python
class CoverageStatus(str, Enum):
    AVAILABLE = "available"
    NOT_APPLICABLE = "not_applicable"
    SOURCE_GAP = "source_gap"
    RUNTIME_FAILED = "runtime_failed"
    REQUIREMENT_GAP = "requirement_gap"
```

- [ ] **Step 4：实现 fail-fast contract models**
  - request 缺关键输入直接报错
  - registry record 必须有 `canonical_id` / `symbol` / `display_name` / `provider_symbols`
  - artifact index 的 artifact entry 必须有 `coverage_status`
  - shared snapshot 必须保留 `metadata.target_context`
  - rule packet 必须显式列 allowlisted artifact refs

- [ ] **Step 5：运行 `pytest tests/models -q`，确认通过**
- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/enums.py src/finance_data_collector/models tests/models
git commit -m "feat: add shared runtime contract models"
```

### Task 3：实现目标解析、provider governance 与 runtime path/storage helper

**文件：**
- 创建：`src/finance_data_collector/resolve/normalizer.py`
- 创建：`src/finance_data_collector/resolve/catalog.py`
- 创建：`src/finance_data_collector/providers/base.py`
- 创建：`src/finance_data_collector/providers/governance.py`
- 创建：`src/finance_data_collector/providers/registry.py`
- 创建：`src/finance_data_collector/runtime/paths.py`
- 创建：`src/finance_data_collector/runtime/storage.py`
- 创建：`src/finance_data_collector/runtime/explain.py`
- 创建：`tests/resolve/test_normalizer.py`
- 创建：`tests/providers/test_governance.py`
- 创建：`tests/runtime/test_paths_and_storage.py`
- 创建：`tests/runtime/test_explain.py`

**受约束于：** 主 spec §6/§11/§14，`2026-04-19-shared-runtime-objects-contract.md`，`2026-04-19-provider-governance-and-activation-policy.md`

- [ ] **Step 1：写 target normalization 与 provider policy 行为的失败测试**
- [ ] **Step 2：运行 `pytest tests/resolve tests/providers tests/runtime -q`，确认失败**
- [ ] **Step 3：实现 target normalizer / catalog 与 provider governance registry**
  - 归一化 A 股、H 股、Index、ETF 代表性输入
  - 有歧义就暴露，不要静默猜
  - 编码 provider role + activation policy + risk tags
  - fallback / explain 语义机器可读

- [ ] **Step 4：实现 runtime paths 与 storage helper**
  - 稳定 run 目录布局
  - shared paths 与 run-local paths 分开
  - JSON / Markdown 读写 helper
  - CLI locate/read 需要的 ref/path 返回对象

- [ ] **Step 5：实现状态 / fallback explain helper**
- [ ] **Step 6：跑测试，确认通过**
- [ ] **Step 7：提交**

```bash
git add src/finance_data_collector/resolve src/finance_data_collector/providers src/finance_data_collector/runtime tests/resolve tests/providers tests/runtime
git commit -m "feat: add target resolution and provider governance"
```

### Task 4：实现 orchestration skeleton 与 CLI 命令族外形

**文件：**
- 创建：`src/finance_data_collector/runtime/orchestrator.py`
- 创建：`src/finance_data_collector/runtime/readers.py`
- 创建：`src/finance_data_collector/cli.py`
- 创建：`tests/runtime/test_orchestrator.py`
- 创建：`tests/cli/test_cli_smoke.py`

**受约束于：** 主 spec §11/§13/§17，`2026-04-19-shared-runtime-objects-contract.md`

- [ ] **Step 1：为六个命令族写失败测试**
- [ ] **Step 2：运行 `pytest tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py -q`，确认失败**
- [ ] **Step 3：实现 orchestration skeleton**
  - 保持 `request -> resolve -> build -> index -> snapshot -> optional packet`
  - CLI 返回轻量结果，不直接吐完整 artifact
  - locate/read/explain 与 bulk artifact 分离

- [ ] **Step 4：实现 Typer CLI skeleton**
- [ ] **Step 5：跑 CLI/orchestrator 测试，确认通过**
- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/readers.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py
git commit -m "feat: add orchestration skeleton and cli surface"
```

### Task 5：实现 D1-D6 结构化 builder

**文件：**
- 创建：`src/finance_data_collector/dimensions/base.py`
- 创建：`src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- 创建：`src/finance_data_collector/dimensions/d2_price_window.py`
- 创建：`src/finance_data_collector/dimensions/d3_fundamentals.py`
- 创建：`src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- 创建：`src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- 创建：`src/finance_data_collector/dimensions/d6_fund_flow.py`
- 创建：`tests/dimensions/test_d1_d4_structured_family.py`
- 修改：`tests/dimensions/test_d5_d8_context_family.py`

**受约束于：** 主 spec §7/§10/§14/§17，`2026-04-19-dimension-artifact-contract.md`

- [ ] **Step 1：先为 D1-D6 写结构化 envelope 与代表输出的失败测试**
- [ ] **Step 2：运行 `pytest tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py -q`，确认失败**
- [ ] **Step 3：实现 `dimensions/base.py` 中的结构化 builder helper**
  - 公共 envelope helper
  - metadata / state / source 保留 helper
  - path/ref 命名 helper

- [ ] **Step 4：实现 D1-D6 builders**
  - D1 snapshot
  - D2 recent/history window
  - D3 issuer/product basics
  - D4 valuation ratios
  - D5 industry/board/concept/peer context
  - D6 fund flow，弱路线时也要诚实 gap

- [ ] **Step 5：跑 D1-D6 测试，确认通过**
- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/dimensions/base.py src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/dimensions/d6_fund_flow.py tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py
git commit -m "feat: implement D1-D6 structured builders"
```

### Task 6：实现 D7、D8、D12、D14、D15 的结构化上下文 / 元数据 builder

**文件：**
- 创建：`src/finance_data_collector/dimensions/d7_market_structure.py`
- 创建：`src/finance_data_collector/dimensions/d8_market_heat.py`
- 创建：`src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- 创建：`src/finance_data_collector/dimensions/d14_index_benchmark.py`
- 创建：`src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- 创建：`tests/dimensions/test_d12_d15_metadata_family.py`
- 修改：`tests/dimensions/test_d5_d8_context_family.py`

**受约束于：** 主 spec §7/§10/§14/§17，`2026-04-19-dimension-artifact-contract.md`

- [ ] **Step 1：先写 D7/D8/D12/D14/D15 的 shape 与 applicability 失败测试**
- [ ] **Step 2：运行 `pytest tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py -q`，确认失败**
- [ ] **Step 3：实现 builders，重点保留条件性语义**
  - D7 只对匹配目标保留 market-structure blocks
  - D8 要保留 `derived_metrics`
  - D12 不能把 futures-only 数据硬套给 equity
  - D14 保持 market-internal benchmark/breadth，不得塌成 D17
  - D15 必须先判 applicability，再判 coverage

- [ ] **Step 4：跑测试，确认通过**
- [ ] **Step 5：提交**

```bash
git add src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/dimensions/d15_convertible_linkage.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py
git commit -m "feat: implement D7 D8 D12 D14 D15 builders"
```

### Task 7：实现 D9、D10、D11、D16 的 digest-first builder

**文件：**
- 创建：`src/finance_data_collector/dimensions/d9_news_digest.py`
- 创建：`src/finance_data_collector/dimensions/d10_research_digest.py`
- 创建：`src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- 创建：`src/finance_data_collector/dimensions/d16_external_context.py`
- 创建：`tests/dimensions/test_d9_d11_digest_family.py`
- 创建：`tests/dimensions/test_d16_external_context.py`

**受约束于：** 主 spec §7/§10/§14/§17，`2026-04-19-dimension-artifact-contract.md`，`2026-04-19-d16-d17-implementation-annex.md`

- [ ] **Step 1：先写 digest + sidecar 成对输出的失败测试**
- [ ] **Step 2：运行 `pytest tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py -q`，确认失败**
- [ ] **Step 3：实现公共 digest/sidecar helper 模式**
  - Markdown digest writer
  - sidecar entry + anchor helper
  - source/coverage/uncertainty 保留
  - `derived_metrics` reserve 即使字段稀疏也保留

- [ ] **Step 4：实现 D9-D11 与 D16 builders**
  - D9 / D10 保留 evidence refs，不把原始大 payload 直接塞 CLI
  - D11 维持 topic/source + LLM digest 形态
  - D16 必须保留 `impact_channels`、`affected_markets` 这类 explainability 切片

- [ ] **Step 5：跑 digest-family 测试，确认通过**
- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/dimensions/d11_sentiment_digest.py src/finance_data_collector/dimensions/d16_external_context.py tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py
git commit -m "feat: implement digest-first dimensions including D16"
```

### Task 8：实现 D17 global regime / factor board

**文件：**
- 创建：`src/finance_data_collector/providers/global_regime.py`
- 创建：`src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- 创建：`tests/dimensions/test_d17_global_regime_factor_board.py`
- 修改：`src/finance_data_collector/providers/governance.py`

**受约束于：** 主 spec §7/§10/§14/§17，`2026-04-19-d16-d17-implementation-annex.md`，`2026-04-19-provider-governance-and-activation-policy.md`

- [ ] **Step 1：先写 D17 block 完整性与 unresolved-item 处理的失败测试**
- [ ] **Step 2：运行 `pytest tests/dimensions/test_d17_global_regime_factor_board.py -q`，确认失败**
- [ ] **Step 3：实现 provider aggregation 与 local-derived factor 逻辑**
  - 显式保留 multi-source 组合
  - 实现 `gold_silver_ratio`、`10Y-2Y`、`Brent-WTI`
  - 在 `equity_indices` 里保留 `target_market` bridge semantics
  - 对 `DXY`、`VIX` backup、gated ETF enablement 继续显式表达 unresolved 状态

- [ ] **Step 4：跑 D17 测试，确认通过**
- [ ] **Step 5：提交**

```bash
git add src/finance_data_collector/providers/global_regime.py src/finance_data_collector/providers/governance.py src/finance_data_collector/dimensions/d17_global_regime_factor_board.py tests/dimensions/test_d17_global_regime_factor_board.py
git commit -m "feat: implement D17 global regime factor board"
```

### Task 9：把 orchestrator 接到各维度家族上，并做代表性目标验收

**文件：**
- 修改：`src/finance_data_collector/runtime/orchestrator.py`
- 修改：`src/finance_data_collector/cli.py`
- 创建：`tests/e2e/test_representative_targets.py`
- 修改：`tests/runtime/test_orchestrator.py`
- 修改：`tests/cli/test_cli_smoke.py`

**受约束于：** 主 spec §7.5/§13/§14/§17，全部 freeze-pack contracts

- [ ] **Step 1：先为 4 类代表目标 + 真 CLI 链路写失败测试**

必须覆盖的代表性目标集合：
- 1 个 A 股 equity
- 1 个 H 股 equity
- 1 个 Index
- 1 个 ETF

对每个代表目标，测试必须真正跑到命令族链路：

- `resolve`
- `run`
- `status`
- `locate`
- `read`

并且至少有 1 条测试要覆盖非 `available` 维度下的 `explain`。

```python
def test_a_share_equity_cli_mainline(tmp_path, runner):
    assert runner.invoke(app, ["resolve", "600519"]).exit_code == 0
    assert runner.invoke(app, ["run", "600519", "--out", str(tmp_path)]).exit_code == 0
    status = runner.invoke(app, ["status", "600519", "--out", str(tmp_path)])
    assert "D1" in status.stdout
    assert "D13" in status.stdout
```

```python
def test_hk_equity_index_etf_acceptance_matrix(...):
    ...
```

- [ ] **Step 2：运行 end-to-end + CLI 验收测试，确认失败**

Run: `pytest tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -q`
Expected: FAIL

- [ ] **Step 3：把 orchestrator 与 CLI 接到全部已实现 builder，并显式实现 delivery-matrix 语义**

要求：
- 对 A 股 equity、H 股 equity、Index、ETF 的代表目标，服从 applicability matrix 与 delivery matrix
- 每次主链 run 默认产出 request/index/snapshot
- packet 只在显式请求时生成
- CLI 继续保持 lightweight、artifact-centered
- D13 必须在 P1 中显式表现为“intentionally deferred”，不能静默消失
- `status` / `locate` / `read` / `explain` 必须能一致反映 `available`、`not_applicable`、`source_gap` 与 deferred-runtime 语义

- [ ] **Step 4：显式断言代表性目标矩阵结果**

必须检查：
- A 股 equity 路径证明预期的 `A` / `C` / `D` 行为
- H 股 equity 路径证明预期的 `A` / `G` / `N` / `D` 行为
- Index 路径证明预期的 `A` / `G` / `N` / `D` 行为
- ETF 路径证明预期的 `A` / `G` / `N` / `D` 行为
- D13 对所有代表目标都必须在 runtime 可见的 coverage/status/explain 输出中出现为 intentionally deferred

- [ ] **Step 5：运行 orchestrator + CLI + representative-target 测试，确认通过**

Run: `pytest tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -q`
Expected: PASS

- [ ] **Step 6：提交**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py
git commit -m "feat: wire orchestration and representative target coverage"
```

### Task 10：补 agent-facing skill 资产、文档与最终 verification 外壳

**文件：**
- 创建：`SKILL.md`
- 创建：`references/quickstart.md`
- 创建：`references/artifact-interpretation.md`
- 创建：`references/known-limitations.md`
- 修改：`README.md`
- 修改：`tests/cli/test_cli_smoke.py`

**受约束于：** 主 spec §4/§12/§17，本计划的 normative-input 部分

- [ ] **Step 1：先写 skill/docs presence 的失败测试或 smoke assertion**
- [ ] **Step 2：运行 `pytest tests/cli/test_cli_smoke.py -q`，确认失败**
- [ ] **Step 3：补 skill 与 references**
  - `SKILL.md` 说明什么时候用本项目、支持哪些 target family、命令族是什么、honesty-state 怎么看
  - `artifact-interpretation.md` 解释 structured-first 与 digest-first 输出
  - `known-limitations.md` 明确 gated / partial / default-degraded 路线
  - README 说明如何安装、如何本地运行 CLI

- [ ] **Step 4：跑完整验证**

Run: `pytest -q`
Expected: PASS

Run: `fdc --help`
Expected: 展示 6 个命令族

- [ ] **Step 5：提交**

```bash
git add SKILL.md references README.md tests/cli/test_cli_smoke.py
git commit -m "docs: add agent-facing skill assets and verification envelope"
```

## Review Anchors

plan review 与后续实现 review 必须显式检查：

- shared runtime object 边界没有被削弱
- canonical identity 仍是内部 join anchor
- digest-first 维度保留 sidecar back-link 与 `derived_metrics` reserve
- D15 applicability 没被混成 missing/gap
- D16 仍是 digest+sidecar
- D17 保留八块基线与 provider-governance 语义
- CLI 保持 thin、artifact-centered

## Execution Handoff

计划已保存到 `docs/superpowers/plans/2026-04-19-finance-data-collector-ah-p1.md`。
在 plan review 通过之前，不进入 implementation。
