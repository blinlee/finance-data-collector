# A/H 市场 v2 冻结技术栈参考链接清单

- 日期：2026-04-21
- 范围：仅覆盖 `docs/2026-04-18-multi-market-data-stack-prd-v2.md` 中 **A 股 / 港股** 技术栈矩阵出现过的库、SDK、官方服务依赖与 Jin10 冻结 route
- 用途：给后续实现 / 验证 / provider 治理时，提供统一参考入口

---

## 1. 使用原则

### 1.1 MX 三件套（按你的最新要求）
`mx-data` / `mx-search` / `mx-xuangu` **不再以外部展示页为主参考**，统一以本地 portfolio 工作空间中的 skill 为准：

- `~/.openclaw/workspace-portfolio/skills/mx-data/SKILL.md`
- `~/.openclaw/workspace-portfolio/skills/mx-search/SKILL.md`
- `~/.openclaw/workspace-portfolio/skills/mx-xuangu/SKILL.md`

这些 skill 的 `homepage` 字段都指向：
- https://dl.dfcfs.com/m/itc4

但当前文档治理口径里，**本地 skill 才是直接执行参考**。

### 1.2 Jin10（按你的最新要求）
Jin10 **不写官方总入口**，统一按 v2 supplement 里已经冻结、并视为验证通过的 route family 来引用。

### 1.3 非单一官方库的“组合栈”
以下对象在 PRD 中是“组合型来源”或“自建层”，**没有单一官方 API 文档**，本清单只做标注，不强行伪造统一官方链接：

- 东财 / 亿牛 / 新浪 / 天天基金公开接口组合
- 自建爬虫聚合
- web 搜索 / 媒体抓取
- 自建外部宏观事件聚合层
- 自建全球 regime / factor 聚合层
- local derived layer

---

## 2. A/H 矩阵涉及的库 / SDK / 服务依赖

## 2.1 Python / JS / SDK / Reader

| 技术栈 | 参考入口 | 说明 |
|---|---|---|
| `akshare` | https://akshare.akfamily.xyz/introduction.html | 官方文档主入口；A 股主骨架、港股/全球补位都大量用到 |
| `adata` | https://pypi.org/project/adata/ | 当前最稳妥官方说明入口；未单独采用独立 docs 站 |
| `efinance` | https://efinance.readthedocs.io/en/latest/ | ReadTheDocs 文档入口 |
| `yfinance` | https://ranaroussi.github.io/yfinance/reference/index.html | 官方 API Reference |
| `FinanceDataReader` | https://financedata.github.io/FinanceDataReader/ | 官方文档站；D17 backup / research-only |
| `fredapi` | https://github.com/mortada/fredapi | 官方项目 README / 说明入口 |
| `pandas-datareader.fred` | https://pandas-datareader.readthedocs.io/en/latest/readers/fred.html | FRED 的 Python reader 文档 |
| `thsdk` | https://pypi.org/project/thsdk/ | 当前最明确可公开访问的说明入口；未单独采用独立 docs 站 |
| `stock-sdk` | https://stock-sdk.linkdiary.cn/ | 官方文档主页 |

## 2.2 官方服务 / 技能平台

| 技术栈 | 参考入口 | 说明 |
|---|---|---|
| `mx-data` | `~/.openclaw/workspace-portfolio/skills/mx-data/SKILL.md` | 本地 canonical 参考；skill `homepage` = `https://dl.dfcfs.com/m/itc4` |
| `mx-search` | `~/.openclaw/workspace-portfolio/skills/mx-search/SKILL.md` | 本地 canonical 参考；skill `homepage` = `https://dl.dfcfs.com/m/itc4` |
| `mx-xuangu` | `~/.openclaw/workspace-portfolio/skills/mx-xuangu/SKILL.md` | 本地 canonical 参考；skill `homepage` = `https://dl.dfcfs.com/m/itc4` |
| 东方财富妙想统一入口 | https://dl.dfcfs.com/m/itc4 | 仅作平台入口补充，不取代本地 skill |
| FRED 官方 API | https://fred.stlouisfed.org/docs/api/fred/ | 官方 API 文档入口；站点偶发 504 不影响它是 canonical 官方地址 |

---

## 3. Jin10：v2 冻结并验证通过的 route（替代“官方总链接”）

来源：
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`

## 3.1 D16：Jin10 public-only 主腿

### frozen routes

| route_id | 数据 | 关键路径 | 角色 |
|---|---|---|---|
| A | 宏观快讯 | `flash-api.jin10.com/get_flash_list?channel=-8200&vip=1` | primary |
| B | 宏观发布列表 | `z3c.../get/data?date=YYYY-MM-DD&category=cj` | primary |
| C | 宏观发布 detail | `z3c.../web/data/jiedu?id=<data_id>` | primary |
| D | 宏观事件 | `z3c.../get/event?date=YYYY-MM-DD&category=cj` | primary |
| E | holiday / 休市 | `z3c.../page/holiday?category=cj` | primary |
| F | 深度解释文章 | `xnews.jin10.com/details/<id>` | primary |
| G | 外部背景与补证 | 多源网页与媒体站点 | enhancement |

### 说明
- D16 当前口径：**以冻结 route 为准**
- 不再把 `open.jin10.com` 之类总入口当主参考

## 3.2 D17：Jin10 DataCenter ETF flows 主腿

### frozen routes

| 数据 | 关键路径 | 角色 |
|---|---|---|
| ETF dates / GLD 线 | `https://datacenter-api.jin10.com/reports/dates?category=etf&attr_id=1` | primary |
| ETF list / GLD 线 | `https://datacenter-api.jin10.com/reports/list_v2?category=etf&attr_id=1&max_date=YYYY-MM-DD` | primary |
| ETF dates / SLV 线 | `https://datacenter-api.jin10.com/reports/dates?category=etf&attr_id=2` | primary |
| ETF list / SLV 线 | `https://datacenter-api.jin10.com/reports/list_v2?category=etf&attr_id=2&max_date=YYYY-MM-DD` | primary |

### validation references
- `SPDR GLD` 官方页（用于交叉校验）
- `iShares SLV` 官方页（用于交叉校验）

### 说明
- 当前治理口径：技术上可用，但仍保留 `terms-review-required` 的治理属性
- 文档参考以 supplement 中冻结的 route 为准

---

## 4. A 股矩阵 → 技术栈参考映射

来源：
- `docs/2026-04-18-multi-market-data-stack-prd-v2.md` 第 7.1 节

| 维度 | 主选 / 备选技术栈 | 参考链接 |
|---|---|---|
| D1 | `akshare` / `adata` | AKShare、adata |
| D2 | `akshare` / `adata` | AKShare、adata |
| D3 | `akshare` / `mx-data` + `adata` | AKShare、`mx-data` 本地 skill、adata |
| D4 | `akshare` / `mx-data` + 东财 / 亿牛 / 新浪 / 天天基金公开接口组合 | AKShare、`mx-data` 本地 skill；组合型公开接口无统一官方文档 |
| D5 | `adata` / `akshare` + `mx-xuangu` | adata、AKShare、`mx-xuangu` 本地 skill |
| D6 | `adata` / `akshare` + `mx-data` | adata、AKShare、`mx-data` 本地 skill |
| D7 | `akshare` + `adata` / `mx-data` + `thsdk` | AKShare、adata、`mx-data` 本地 skill、thsdk |
| D8 | `adata` / `akshare` + `mx-data` | adata、AKShare、`mx-data` 本地 skill |
| D9 | `mx-search` / `mx-data` + `thsdk` | `mx-search` 本地 skill、`mx-data` 本地 skill、thsdk |
| D10 | `mx-search` + 东财 / 亿牛 / 新浪 / 天天基金公开接口组合 / `mx-data` | `mx-search` 本地 skill、`mx-data` 本地 skill；组合型公开接口无统一官方文档 |
| D11 | `自建爬虫聚合` / `mx-search` + `D9` 事件链接 | 无单一官方文档；`mx-search` 本地 skill可作补参考 |
| D12 | `akshare` / `mx-search` + `thsdk` | AKShare、`mx-search` 本地 skill、thsdk |
| D14 | `akshare` / `mx-data` + `efinance` | AKShare、`mx-data` 本地 skill、efinance |
| D15 | `akshare` / `mx-data` + `efinance` | AKShare、`mx-data` 本地 skill、efinance |
| D16 | `Jin10 public-only + 多源搜索` / `mx-search` + web/media | 以本文件第 3.1 节冻结 routes 为准；`mx-search` 本地 skill作补参考 |
| D17 | `yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer` / `FinanceDataReader` + `efinance` + `stock-sdk` | yfinance、FRED、AKShare、第 3.2 节 Jin10 ETF routes、FinanceDataReader、efinance、stock-sdk |

---

## 5. 港股矩阵 → 技术栈参考映射

来源：
- `docs/2026-04-18-multi-market-data-stack-prd-v2.md` 第 7.2 节

| 维度 | 主选 / 备选技术栈 | 参考链接 |
|---|---|---|
| D1 | `efinance` / `mx-data`（候选） + `thsdk` | efinance、`mx-data` 本地 skill、thsdk |
| D2 | `efinance` / `stock-sdk` | efinance、stock-sdk |
| D3 | `yfinance`（候选） / `mx-data`（候选） | yfinance、`mx-data` 本地 skill |
| D4 | `yfinance`（候选） / `mx-data`（候选） | yfinance、`mx-data` 本地 skill |
| D5 | `akshare` / `mx-xuangu`（候选） | AKShare、`mx-xuangu` 本地 skill |
| D6 | `akshare` / `无` | AKShare |
| D7 | `akshare` / `无` | AKShare |
| D8 | `akshare` / `mx-data`（候选） | AKShare、`mx-data` 本地 skill |
| D9 | `mx-search` / `thsdk` | `mx-search` 本地 skill、thsdk |
| D10 | `mx-search`（候选） / `yfinance`（候选） | `mx-search` 本地 skill、yfinance |
| D11 | `自建爬虫聚合` / `mx-search` + `D9` 事件链接 | 无单一官方文档；`mx-search` 本地 skill作补参考 |
| D12 | `yfinance`（候选） / `mx-search`（候选） | yfinance、`mx-search` 本地 skill |
| D14 | `yfinance` / `akshare` + `mx-data`（候选） | yfinance、AKShare、`mx-data` 本地 skill |
| D16 | `Jin10 public-only + 多源搜索` / `mx-search` + web/media | 以本文件第 3.1 节冻结 routes 为准；`mx-search` 本地 skill作补参考 |
| D17 | `yfinance + FRED + akshare + Jin10 DataCenter ETF + local derived layer` / `FinanceDataReader` + `stock-sdk` + `thsdk`（候选） | yfinance、FRED、AKShare、第 3.2 节 Jin10 ETF routes、FinanceDataReader、stock-sdk、thsdk |

---

## 6. 最小 canonical 链接索引

### 外部库 / 文档
- AKShare: https://akshare.akfamily.xyz/introduction.html
- adata: https://pypi.org/project/adata/
- efinance: https://efinance.readthedocs.io/en/latest/
- yfinance: https://ranaroussi.github.io/yfinance/reference/index.html
- FRED 官方 API: https://fred.stlouisfed.org/docs/api/fred/
- pandas-datareader FRED reader: https://pandas-datareader.readthedocs.io/en/latest/readers/fred.html
- fredapi: https://github.com/mortada/fredapi
- FinanceDataReader: https://financedata.github.io/FinanceDataReader/
- thsdk: https://pypi.org/project/thsdk/
- stock-sdk: https://stock-sdk.linkdiary.cn/

### 本地 canonical skills（MX）
- `~/.openclaw/workspace-portfolio/skills/mx-data/SKILL.md`
- `~/.openclaw/workspace-portfolio/skills/mx-search/SKILL.md`
- `~/.openclaw/workspace-portfolio/skills/mx-xuangu/SKILL.md`

### Jin10 frozen references
- D16 routes：见本文 `3.1`
- D17 ETF routes：见本文 `3.2`

---

## 7. 结论

这份清单的治理口径是：

1. **MX 三件套：本地 skill 为准，不再以外部展示页为主锚点**
2. **Jin10：以 v2 supplement 已冻结 route 为准，不写官方总入口**
3. **组合型来源 / 自建层：明确标注“无统一官方 API 文档”，避免伪装成单一产品文档**
4. **A/H 两张矩阵都已映射到具体参考入口，方便后续逐维度补链与审计**
