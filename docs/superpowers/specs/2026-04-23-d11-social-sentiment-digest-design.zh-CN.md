# D11 社交舆情 Digest 冻结设计

- 日期：2026-04-23
- 项目：`finance-data-collector`
- 文档类型：单维度冻结设计 / spec
- 状态：待评审草案
- 范围：D11（A 股 / 港股 / 美股 / 商品等多市场通用语义）
- 冻结设计依据：
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`

---

## 1. 文档角色

这份文档只做一件事：

> 把 D11 从 PRD 层的“topic-first + crawler source + LLM digest”原则，收束成一套可冻结、可实现、可治理、未来可独立升格为子 skill 的正式设计。

它不是 D9、D12、D16、D17 的补充说明，也不是在此重开全项目产品讨论。

本文聚焦四个问题：

1. D11 到底是什么；
2. D11 的正式边界是什么；
3. D11 的工作流如何定义；
4. D11 最终应沉淀成怎样的 artifact / schema / skill 形态。

---

## 2. D11 的正式定义

### 2.1 一句话定义

**D11 是一个面向单个 target 的、以社交帖子 / 评论 / 讨论区文本为主语料、按 topic-first 方式组织、通过 LLM 在环进行语义归并与叙事整理的舆情 digest 维度。**

### 2.2 D11 回答的问题

D11 负责回答：

- 过去 `72h rolling` 内，市场围绕这个 target 在讨论什么；
- 哪些话题最热；
- 多空叙事分别是什么；
- 讨论的主要来源是什么；
- 哪些讨论与 target 直接相关，哪些属于更广义 market-wide 话题；
- 在需要时，这些 topic 与哪些 D9 事件存在可选关联。

### 2.3 D11 的运行时定位

D11 是当前 phase 1 中**唯一明确要求 LLM in the loop** 的维度之一。

它不是纯 Python 规则脚本维度，而是一个正式 workflow 维度：

> source discovery → browser-capable crawl → evidence extraction → dedup/filter → LLM topic digest → artifact rendering

这意味着 D11 不能被实现成“抓点网页文本然后机械拼 JSON”的普通维度，也不能被错误期待为“完全不依赖模型的纯脚本维度”。

---

## 3. D11 的正式边界

## 3.1 D11 与 D9 的边界

### D9 负责

- 新闻事件；
- 公告；
- 快讯；
- 原始事件流；
- 新闻正文与新闻事件条目。

### D11 负责

- 社交帖子；
- 评论；
- 讨论区内容；
- 舆情话题；
- 多空叙事；
- 讨论热度与来源覆盖；
- target-linked / market-wide topic digest。

### 明确禁止

D11 **不得**把以下内容当主语料：

- 新浪 / 东财 / 同花顺 / Reuters / Yahoo 等新闻正文页；
- 公告正文页；
- 资讯 feed 本身；
- “按时间排序的新闻列表”。

这些都属于 D9，而不是 D11。

### 可允许的弱关联

D11 可以保留：

- `linked_d9_event_ids`

但 D11 的 topic 生成**不能**依赖“先有 D9 事件，再给事件贴情绪标签”。

换句话说：

> D11 可以链接 D9，但 D11 不应从属于 D9。

---

## 3.2 D11 与 D12 的边界

D11 不是制度元数据层。

因此下列内容不属于 D11 本体：

- 分红；
- 拆股；
- 财报日历；
- 交易规则；
- 合约规格；
- 交割规则；
- 制度常量。

如果市场围绕这些确定性对象产生舆情响应，D11 可以描述“市场在怎么讨论它们”，但不负责把这些对象本身结构化建模。

---

## 3.3 D11 与 D10 的边界

D10 是研究 / 研报 digest。

D11 不应退化成：

- 仅从 D10 研报摘要二次派生 sentiment；
- 只抓 analyst commentary；
- 把研报观点当成社交舆情代理。

D10 可以作为 D11 的辅助证据之一，但不能替代 D11 的社交语料池。

---

## 4. D11 的 source family 冻结

## 4.1 source family 原则

D11 不以“单一 provider”定义，而以 **source family** 定义。

原因：

1. D11 天然是公开讨论文本聚合问题；
2. 社交平台页面大量依赖 JS、滚动加载、列表页/详情页切换；
3. 单一 API 很难覆盖多市场；
4. phase 1 允许部分市场 `partial`，但不能为了“看起来统一”假装成一个稳定单 provider。

因此 D11 的正式表述应是：

> **crawler source family + browser-capable adapters + LLM digest**

而不是“某某 provider 直出情绪维度”。

---

## 4.2 主语料来源（P0）

### A 股

- 雪球个股讨论；
- 东方财富股吧；
- 同花顺个股讨论区（前提是页面结构与访问稳定可用）。

### 港股

- 雪球港股讨论；
- 富途讨论区 / 评论区；
- 公开港股股票社区页面。

### 美股

- Stocktwits；
- Reddit 相关讨论串；
- 公开可访问的美股社区讨论页。

### 商品 / 现货 / 行业标的

- 行业社区讨论区；
- 论坛帖子；
- 评论区型公开讨论页面。

---

## 4.3 增强语料来源（P1）

- 新闻页下的评论区；
- 帖子下的回复串；
- 讨论串 reply；
- 与 target 高相关的公开评论楼层。

注意：

> **评论区可以进 D11，新闻正文不进 D11。**

---

## 4.4 不纳入 D11 主腿的来源

以下内容只可作为弱辅助证据，不能当 D11 主腿：

- 新闻正文；
- 公告正文；
- 资讯列表页；
- 研报正文；
- 研报摘要聚合页。

---

## 5. D11 的正式工作流

D11 的工作流必须显式定义，而不能只在代码里隐式散落。

## 5.1 工作流总览

```text
Target normalization
  -> Source discovery
  -> Crawl strategy selection
  -> Raw page fetch
  -> Social evidence extraction
  -> Dedup / cleaning / filtering
  -> Coverage stats build
  -> LLM topic digest
  -> Markdown rendering
  -> JSON sidecar rendering
```

---

## 5.2 Stage 0 — Target normalization

输入：

- `canonical_id`
- `symbol`
- `display_name`
- `market`
- 可选别名 / 英文名 / 常见简称

输出：

- `d11_target_context`

职责：

- 为 source discovery 提供统一 target 语义；
- 提供搜索 / URL 模板拼接所需的 symbol/alias 集；
- 为 LLM digest 提供 target grounding。

---

## 5.3 Stage 1 — Source discovery

目标：

> 找到可抓取的讨论页 / 帖子流 / 评论区入口，而不是新闻入口。

### 发现方法

#### A. 模板直达

对稳定平台优先走模板：

- 雪球 symbol 讨论页；
- 东方财富股吧 symbol 页；
- 同花顺讨论区 symbol 页；
- 富途 symbol discussion 页；
- Stocktwits symbol 页；
- Reddit 搜索 query / subreddit 路由。

#### B. 搜索补发现

当模板不稳定时，再使用：

- `mx-search`
- 搜索引擎 site query
- 平台站内搜索页

### 产物

`candidate_social_urls[]`

每条记录至少包含：

- `url`
- `source`
- `market`
- `content_type`
- `requires_browser`
- `priority`

---

## 5.4 Stage 2 — Crawl strategy selection

D11 必须内建 crawl mode 选择，而不是默认只有 requests。

### 正式执行模式

- `simple_http`
- `headless_browser`
- `scrapling_fetch`
- `scrapling_stealth`

### 选择原则

#### `simple_http`
适合：
- 静态 HTML 讨论页；
- 可直接提取正文的帖子页。

#### `headless_browser`
适合：
- JS 渲染帖子流；
- 需要点击 / 展开评论；
- 需要滚动加载；
- 列表初始 HTML 不含正文。

#### `scrapling_fetch`
适合：
- 现代前端社区页；
- headless browser 抓取需要更稳 DOM 等待控制；
- 希望用 CSS selector / wait selector 做高鲁棒抓取。

#### `scrapling_stealth`
适合：
- 存在基础反爬；
- 普通 browser fetch 失败；
- 需要 stealthy browser 行为的页面。

### 正式结论

**Scrapling 在 D11 中应被视为正式采集底座之一，而不是事后补丁。**

---

## 5.5 Stage 3 — Raw page fetch

这一阶段的职责是：

- 拉取页面；
- 保留抓取元信息；
- 不在这一层强行做 topic / 情绪判断。

建议每个抓取结果保留：

- `fetch_time`
- `url`
- `source`
- `crawl_mode`
- `http_status` / browser load status
- `raw_capture_quality`
- `html_or_extracted_text_ref`

若未来 D11 独立为子 skill，这一层可直接成为 skill 的 `crawler adapters` 子模块。

---

## 5.6 Stage 4 — Social evidence extraction

从页面中抽取的正式对象，不是“文章正文”，而是**社会化讨论证据**。

### evidence 最小结构

```json
{
  "evidence_id": "ev_xxx",
  "source": "xueqiu",
  "url": "...",
  "content_type": "post",
  "author_handle": "...",
  "published_at": "...",
  "content_text": "...",
  "thread_id": "...",
  "parent_post_id": null,
  "engagement_hint": {
    "reply_count": null,
    "like_count": null,
    "view_count": null
  },
  "target_match_signals": [],
  "quality_flags": []
}
```

### `content_type` 枚举

- `post`
- `comment`
- `thread`
- `reply`

### 说明

- `content_text` 必须尽量保留原始表达；
- 不在 extraction 阶段先做 stance 定性；
- 允许 engagement 指标缺失；
- 允许评论线程只抓高信息量回复，而不追求全量楼层镜像。

---

## 5.7 Stage 5 — Dedup / cleaning / filtering

D11 的主要风险不是“抓不到”，而是“抓到一堆脏东西”。

### 必做过滤

剔除：

- 空文本 / 短文本；
- 纯表情 / 纯水贴；
- 无关 target 内容；
- 广告 / 导流帖；
- 高重复转载；
- 采集残缺严重文本；
- 明显 bot / 灌水模式样本。

### 去重策略

- `normalized_text_hash`
- `canonical_url`
- 近重复文本比对
- 同源高重复折叠
- 跨平台转载保留代表样本

### 输出

- `effective_evidence_pool[]`
- `source_breakdown_stats`

### `effective_item_count` 定义

> 通过了正文抽取、质量门槛、相关性门槛、去重后的有效讨论样本数。

---

## 5.8 Stage 6 — LLM topic digest（核心阶段）

这是 D11 与其他维度最不同的地方。

## 正式要求

**LLM 必须在环。**

不是可选增强，而是 phase 1 正式工作流的一部分。

### LLM 输入

- `effective_evidence_pool`
- `d11_target_context`
- `coverage_window`
- `source_breakdown_stats`
- 可选 `linked_d9_candidates`

### LLM 输出

- `top_topics[]`
- `topic_scope`
- `stance`
- `mention_count`（可由脚本初算后让 LLM审定）
- `bullish narrative`
- `bearish narrative`
- `representative items`
- `uncertainty notes`

### 为什么必须 LLM 在环

因为 D11 要做的不是字段抽取，而是：

- 语义归并；
- 话题命名；
- target-linked / market-wide 判断；
- 多空叙事整理；
- 代表性证据挑选；
- 噪声环境下的 topic synthesis。

这些都不适合 phase 1 先冻结成僵硬规则系统。

---

## 5.9 Stage 7 — Markdown rendering

主文件固定为：

- `D11_sentiment_digest.md`

### 推荐固定 skeleton

1. `本轮舆情总览`
2. `target-linked topics`
3. `market-wide topics`
4. `source coverage / source breakdown`
5. `bullish narrative`
6. `bearish narrative`
7. `representative items`
8. `linked D9 events`
9. `uncertainty / caveats`

### 说明

- `target-linked topics` 与 `market-wide topics` 必须双区保留；
- 代表性项目应引用 evidence 来源；
- 不要求主文件变成 rigid template report，但 section skeleton 需要稳定，方便 child/packet 引用。

---

## 5.10 Stage 8 — JSON sidecar rendering

sidecar 固定为：

- `D11_sentiment_scores.json`

### phase 1 主冻结字段

```json
{
  "schema_version": "2026-04-17.multi-market-v1",
  "run_id": "run_xxx",
  "artifact_id": "D11.sentiment_scores",
  "dimension_id": "D11",
  "coverage_status": "partial",
  "coverage_window": {
    "start": "...",
    "end": "..."
  },
  "source_breakdown": [
    {
      "source": "xueqiu",
      "type": "social",
      "item_count": 120,
      "effective_item_count": 48
    }
  ],
  "top_topics": [
    {
      "topic": "业绩预期改善",
      "topic_scope": "target_linked",
      "stance": "bullish",
      "mention_count": 31
    }
  ],
  "linked_d9_event_ids": [],
  "derived_metrics": {
    "overall_sentiment": null,
    "social_sentiment": null,
    "news_sentiment": null,
    "buzz_level": null,
    "controversy_level": null,
    "confidence": null
  },
  "uncertainty_flags": []
}
```

### 冻结纪律

- `top_topics`、`source_breakdown`、`linked_d9_event_ids` 是主冻结对象；
- `topic_scope` 必须支持：
  - `target_linked`
  - `market_wide`
- `stance` 支持：
  - `bullish`
  - `bearish`
  - `mixed`
  - `neutral_or_mixed`
- `mention_count` 用于 heat 排序，但不伪装成绝对精确真值；
- `derived_metrics.*` 一律先视为 `derived_optional`；
- 即使分数全为空，也必须保留 `derived_metrics` block。

---

## 6. 时间窗与 coverage 语义

## 6.1 默认时间窗

D11 phase 1 默认时间窗：

- `72h rolling`

这代表：

- 以近三天讨论为主；
- 不是历史长序列 sentiment archive；
- 未来即使做交易时段细化，也属于实现优化，不反向改写当前冻结主口径。

---

## 6.2 `coverage_status`

建议正式使用：

- `full`
- `partial`
- `missing`
- `not_applicable`

### 判定建议

#### `full`
- 主源稳定；
- 有足够有效样本；
- topic 结构可可靠产出。

#### `partial`
- 只拿到部分平台；
- 语料够做 digest，但覆盖有限。

#### `missing`
- 有入口但抓取失败或语料太弱；
- 不能可靠生成 D11。

#### `not_applicable`
- 只有确实业务不适用时才允许使用；
- 不能拿“源没拿到”伪装成不适用。

---

## 7. D11 的 skill 化方向

D11 非常适合后续独立成子 skill，因为它天然是一个有边界的“采集 + 理解 + 输出”工作流。

## 7.1 建议的 skill 责任边界

若后续独立成子 skill，职责建议为：

- social source discovery
- browser-capable crawling
- evidence extraction
- evidence normalization
- topic digest orchestration
- markdown/sidecar rendering

## 7.2 建议的 skill 输入

- target context
- market
- aliases
- coverage window
- source policy
- crawl mode policy
- llm digest policy

## 7.3 建议的 skill 输出

- `D11_sentiment_digest.md`
- `D11_sentiment_scores.json`
- 可选 debug artifacts：
  - `d11_candidate_urls.json`
  - `d11_evidence_pool.json`
  - `d11_topic_sheet.json`

## 7.4 为什么适合做成子 skill

因为 D11：

1. 不是普通 provider adapter；
2. 不是简单 schema mapping；
3. 天然包含浏览器抓取、反爬适配、语义 digest、source governance；
4. 与其他维度相比，更像一个完整采集-整理工作流。

---

## 8. 不应冻结得过死的部分

以下内容当前不应过早写死：

- 单一站点白名单到“唯一可用源”；
- 精确情绪打分公式；
- 精确 heat score 公式；
- topic taxonomy 全量枚举；
- target linkage 纯规则引擎；
- “完全不用模型也可完成同等质量 D11”的错误假设。

---

## 9. 最终冻结结论

D11 phase 1 正式冻结为：

> **一个以社交帖子 / 评论 / 讨论区为主语料、以 browser-capable crawler（含 Scrapling）为采集底座、以 LLM 在环完成 topic digest 为核心步骤、输出 Markdown 主文与 JSON sidecar 的舆情维度。**
>
> **它与 D9 的关系仅为可选事件链接，而不是语料依赖。**
>
> **它与 D12 的关系仅为“可讨论制度对象引发的舆情响应”，而不是承载制度对象本身。**

这一定义应作为后续：

- 文档口径统一；
- 实现路线校正；
- 飞书结论收口；
- 子 skill 设计抽离；

的共同依据。
