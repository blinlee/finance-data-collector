# 【暂时废弃】Jin10 多维度接入与吸收设计（中间过期产物）

<callout emoji="⚠️" background-color="light-yellow" border-color="orange">
**状态：暂时废弃 / 中间过期产物**

这份文档保留为**中间讨论产物**，当前**不再作为 phase 1 正式设计基线**。

请改看当前正式口径：
- `docs/2026-04-18-jin10-public-only-ingestion-design.md`
- 飞书云文档：`https://www.feishu.cn/docx/YoQGdVLadosIgAxgvQmcemsEnFc`

废弃原因：
- 本文混入了需要 key / token 的官方路线
- 本文范围大于当前 public-only / no-key / evidence-first 约束
- 当前只保留公开已验证路线，不再沿用本文作为实施依据
</callout>

- 文档状态：Temporarily Deprecated / Intermediate Expired Artifact
- 日期：2026-04-18
- 面向项目：`finance-data-collector` / `invest-analysis`
- 当前正式替代文档：
  - `docs/2026-04-18-jin10-public-only-ingestion-design.md`
  - 飞书云文档：`https://www.feishu.cn/docx/YoQGdVLadosIgAxgvQmcemsEnFc`
- 保留目的：
  - 作为中间讨论产物留档
  - 供回看设计演化，不作为当前实施依据
- 原关联文档：
  - `docs/2026-04-16-multi-market-data-stack-prd.md`
  - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`

---

## 1. 这份文档解决什么问题

这份 MD 不是重新定义全局 PRD，也不是把 Jin10 当成一个“好像很强所以全都塞进去”的 provider 介绍页。

它只解决五件事：

1. **冻结 Jin10 的能力盘点**：到底有哪些可接入能力，哪些已实测，哪些只是官方文档暴露但尚未拿到 key 验证。
2. **冻结 Jin10 的接入层设计**：公共接口、官方 Open Platform、官方 MCP、HTML / WS 抓取分别如何定位。
3. **冻结 Jin10 → D1~D17 的吸收策略**：哪些维度是主战场，哪些只是增强层，哪些明确不纳入。
4. **冻结 Jin10 的 dataset 设计与字段**：一定要有完整字段设计，不让后续接入时靠临场发挥。
5. **冻结 Jin10 的 run 内落盘与 artifact 生成路线**：Jin10 不应只变成一个临时脚本，而要成为帝国正式数据底座的一部分。

---

## 2. 总体判断（先给结论）

### 2.1 Jin10 不是“万能主骨架”，但它是高价值 provider 家族

朕对 Jin10 的最终判断：

> **Jin10 不适合接管整个多市场多维度底座，但它非常适合成为“宏观快讯 / 外部冲击 / 日历事件 / 解释层”这一整块的正式 provider 家族。**

更准确地说：

- **D16**：Jin10 是强主战场。
- **D9**：Jin10 是宏观财经新闻 / 快讯分支的重要来源。
- **D11**：Jin10 可贡献快讯情绪、话题、代表性叙事，是有效增强层。
- **D12**：Jin10 日历 / 假期 / A股日历可成为重要来源。
- **D13**：Jin10 的期货基差等能力值得正式预留。
- **D17**：Jin10 对跨市场 risk regime 有价值，但阶段一更适合做增强层，不宜直接替代 `yfinance` 主骨架。

与此同时：

- D3 / D4 / D5 / D6 / D7 / D15 不是 Jin10 的强项；
- D1 / D2 只有在拿到**官方 key**后才有讨论空间，而且也不是当前 A 股 / 港股 / 美股主骨架首选；
- D10（研报 / 评级 / 盈利预测）不能把 Jin10 的“文章 / 参考”硬伪装成 sell-side research。

### 2.2 全面纳入 ≠ 全维度主导

这份设计的原则是：

> **Jin10 必须在 D1~D17 里都有明确制度位置，但只有语义匹配的维度，才允许 Jin10 成为 primary / co-primary。**

也就是说：

- **全面纳入** = 每个维度都要明确“是否吸收、吸收什么、落什么字段、怎么和现有 provider 共存”。
- **不等于** = Jin10 一家包打天下。

---

## 3. Jin10 当前可用能力分层

为了避免后续设计混乱，这里先把 Jin10 分成 5 条能力线。

### 3.1 Lane A — 官方 Open Platform REST / WS（需要 secret-key）

从 `open.jin10.com` 前端 bundle 已能确认官方 API 家族至少包含：

#### REST
- `/news`
- `/news/modify`
- `/calendar/data`
- `/calendar/event`
- `/calendar/holiday`
- `/calendar/data/log`
- `/calendar/event/log`
- `/calendar/holiday/log`
- `/calendar/a_share`
- `/calendar/basic_data`
- `/flash`
- `/v2/flash`
- `/flash/modify/log`
- `/v2/flash/modify/log`
- `/flash/sentiments`
- `/flash/classify`
- `/symbols`
- `/quotes`

#### WS
- `wss://open-api-ws.jin10.com/flash`
- 需要 `secret-key` auth

#### 当前判断
- **这是正式商业 OpenAPI**，不是当前默认免费白拿路线。
- 存在 `trialSkuID`、`领取试用`、`已试用`、付费 SKU 等前端逻辑。
- 适合定义为：
  - `official_trial`
  - `official_paid`
  两种 access mode。

---

### 3.2 Lane B — 官方 MCP（需要 token / 审批）

官方 MCP 公开站点与前端配置可见工具至少覆盖：

- `get_latest_flash`
- `search_flash`
- `get_calendar`
- `get_latest_news`
- `search_news`
- `get_news_detail`
- `get_quote`
- `get_available_codes`

#### 当前判断
- 能力完整，语义好，适合交互式查询；
- 但明显是 `api_token` + 审批 / 账号状态控制，不是当前 phase 1 的无门槛主采集链；
- 更适合作为：
  - 运维 / 调试增强层
  - 人工查询工具
  - 后续小流量补采工具

**不建议**把官方 MCP 作为 phase 1 大规模批采主链。

---

### 3.3 Lane C — 当前已实测可用的前端公共接口（最重要）

这是朕当前最认可的 phase 1 可落地主链。

#### C1. 公共快讯 feed
实测可用：

```txt
https://flash-api.jin10.com/get_flash_list
```

实测样本字段（已返回 200）：

```json
{
  "id": "20260418092106677800",
  "time": "2026-04-18 09:21:06",
  "type": 0,
  "data": {
    "pic": "",
    "title": "",
    "source": "半岛电视台",
    "content": "...",
    "source_link": ""
  },
  "important": 0,
  "tags": [],
  "channel": [1, 2, 3],
  "remark": [],
  "extras": {
    "ad": false
  }
}
```

#### C2. 公共财经日历 / 事件
实测可用：

```txt
https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/get/data
https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/get/event
```

`/get/data` 实测字段：
- `data_id`
- `indicator_id`
- `time_period`
- `full_time_period`
- `previous`
- `consensus`
- `actual`
- `revised`
- `pub_time`
- `actual_time`
- `determine`
- `measure`
- `max_label`
- `ai_interpretation`
- `indicator_name`
- `country`
- `star`
- `unit`
- `affect`
- `show_affect`
- `show`
- `type`
- `vip_resource`
- `mini_app`
- `video_url`
- `flag_url`
- `flag_url_2x`
- `time_status`
- `pub_time_unix`
- `detail_url`
- `lock`

`/get/event` 实测字段：
- `id`
- `event_time`
- `country`
- `region`
- `star`
- `people`
- `category`
- `event_content`
- `determine`
- `note`
- `relate`
- `emergencies`
- `vip_resource`
- `mini_app`
- `event_time_unix`
- `flag_url`
- `flag_url_2x`
- `time_status`

#### 当前判断
- 这条线是 phase 1 **最值得直接接入** 的 Jin10 主路线；
- 但本质上仍属于 `front-end internal endpoint`，不是正式商业 SLA 线路；
- 因此必须设计成：
  - **可替换**
  - **可降级**
  - **raw_payload 保留**
  - **adapter 与 dimension 解耦**

---

### 3.4 Lane D — HTML / SSR 页面采集

#### D1. `xnews.jin10.com`
实测：
- 列表页可直接 requests 获取 SSR HTML
- 详情页可直接解析标题与正文

示例：
- 列表：`https://xnews.jin10.com/53/page/1`
- 详情：`https://xnews.jin10.com/details/216950`

详情页已成功抽取：
- 标题
- 正文段落

#### 当前判断
- 适合：
  - 深度文章
  - 专题文章
  - 外部宏观事件的长文解释层
- 不适合：
  - 当作唯一稳定结构化主源

---

### 3.5 Lane E — 社区参考实现

当前最重要的参考实现：

1. `voltwake/openclaw-skill-jin10`
   - 走公共快讯接口
   - 已有轮询 / 清洗 / 落库 / 搜索 / 告警能力
   - 适合直接借做 PoC 和参考实现

2. `openclaw/skills` 里的 `robinspt/jin10`
   - 走官方 MCP
   - 适合后续 token 路线

3. 其他抓取项目
   - Playwright / WebSocket 抓快讯
   - Scrapy 抓日历
   - HTML crawler 抓 xnews

#### 当前判断
- **可借其接口和清洗逻辑，不建议整车直接并入正式 runtime contract。**

---

## 4. Jin10 能力总表（能力盘点冻结）

| 能力家族 | 入口 | access mode | 当前状态 | 适用维度 | 定位 |
|---|---|---|---|---|---|
| 快讯列表（公共） | `flash-api.jin10.com/get_flash_list` | `public_verified` | 已实测 200 | D9 / D11 / D16 | phase 1 主路线 |
| 财经日历数据（公共） | `z3c.../get/data` | `public_verified` | 已实测 200 | D12 / D16 | phase 1 主路线 |
| 重大事件（公共） | `z3c.../get/event` | `public_verified` | 已实测 200 | D12 / D16 | phase 1 主路线 |
| 深度文章 HTML | `xnews.jin10.com` | `html_verified` | 已实测可抓 | D9 / D16 | phase 1 增强 |
| 官方 `/news` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D9 / D16 | phase 2 候选 |
| 官方 `/flash` / `/v2/flash` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D9 / D11 / D16 | phase 2 候选 |
| 官方 `/flash/sentiments` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D11 | phase 2 强候选 |
| 官方 `/flash/classify` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D9 / D11 / D16 | phase 2 强候选 |
| 官方 `/calendar/holiday` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D12 | phase 2 强候选 |
| 官方 `/calendar/a_share` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D12 | phase 2 强候选 |
| 官方 `/calendar/basic_data` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D13 | phase 2 强候选 |
| 官方 `/calendar/*/log` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D9 / D12 / D13 / D16 的变更追踪 | phase 2 强候选 |
| 官方 `/symbols` / `/quotes` | Open Platform | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D1 / D17（部分） | phase 2 条件候选 |
| 官方 flash WS | `wss://open-api-ws.jin10.com/flash` | `official_trial|official_paid` | 文档可见，未拿 key 实测 | D9 / D16 实时流 | phase 2 条件候选 |
| 官方 MCP flash/news/calendar/quote | MCP | `official_mcp` | 工具清单已见，需 token | D9 / D12 / D16 / D17 | 调试 / 查询增强层 |

---

## 5. D1~D17 吸收矩阵（最重要）

### 5.1 统一定位等级

| 等级 | 含义 |
|---|---|
| `P0` | 可成为该维度 primary / co-primary |
| `P1` | 可成为该维度稳定 enrichment |
| `P2` | 仅作 fallback / debug / 补语义 |
| `N` | 当前不纳入 |

### 5.2 Jin10 → D1~D17 全维度总表

| 维度 | Jin10 吸收等级 | 主要接入线 | 说明 |
|---|---|---|---|
| D1 实时行情 / 快照 | `P2`（无 key 时）/ `P1`（有官方 key 时） | 官方 `/quotes` | Jin10 quote 主要偏 FOREX / GOODS / FUTURE / CRYPTO；不适合作为 A 股 / 港股 / 美股主快照骨架 |
| D2 历史 K线 / 分时 | `N`（当前） | 无稳定证据 | 当前未验证 Jin10 提供正式 K线主 API；不应强塞 |
| D3 基本面 / 发行人信息 | `N` | 无 | Jin10 不是发行人画像 / 财报基础资料主源 |
| D4 估值 / 财务比率 | `N` | 无 | Jin10 不是估值主源 |
| D5 行业 / 板块 / 概念 | `N` | 无 | Jin10 不是板块概念主骨架 |
| D6 资金流 | `N` | 无 | Jin10 不是资金流主源 |
| D7 市场结构 | `N` | 无 | Jin10 不是席位 / 两融 / 北向主源 |
| D8 市场情绪 / 热度 | `P2`（公共）/ `P1`（官方 key） | `flash/sentiments`、flash count、classify | 可贡献快讯热度 / 话题热度，但不是市场宽度主骨架 |
| D9 新闻 / 公告 / 事件 | `P0`（宏观 / 快讯分支） | 公共 flash、`/news`、xnews | Jin10 可成为宏观财经事件的重要分支，但不能替代公司公告主链 |
| D10 研报 / 评级 / 盈利预测 | `N` | 无 | Jin10 的文章 / 参考 ≠ sell-side research |
| D11 社交 / 新闻情绪 | `P1` | `flash/sentiments`、flash/classify、文本聚合 | 适合做快讯情绪和宏观话题温度层 |
| D12 事件与制度元数据 | `P1`（公共）/ `P0`（官方 key） | `/calendar/data`、`/event`、`/holiday`、`/a_share` | 非常适合进入财报 / 宏观日历 / 假期 / A股日历分支 |
| D13 商品专项 | `P2`（当前）/ `P1`（官方 key） | `/calendar/basic_data` | 期货基差等能力值得正式纳入 |
| D14 目标市场内部 benchmark | `N` | 无 | Jin10 不适合作为内部 benchmark 主源 |
| D15 可转债联动 | `N` | 无 | 当前无明显能力匹配 |
| D16 外部宏观 / 地缘 / 政策冲击 | `P0` | 公共 flash、公共日历、xnews、官方 `/news` | Jin10 是 D16 绝对主战场 |
| D17 全球市场联动 / 海外风险偏好 | `P1`（有官方 key）/ `P2`（当前） | 官方 `/quotes`、宏观快讯、D16 联动解释 | 可增强 global regime，但阶段一不替代 `yfinance` 主骨架 |

### 5.3 关键原则

1. **D9 与 D16 必须由路由器区分，不允许因为都来自 Jin10 就混写。**
2. **D12 与 D16 也必须分开。** 日历 / 假期 / A股日历归 D12；外部冲击解释归 D16。
3. **D17 不能因为 Jin10 有 quote 候选就去挤掉现有 `yfinance` 主路线。**
4. **D10 明确不吸收 Jin10 文章。** 这是纪律，不准偷懒。

---

## 6. 吸收策略：不是“单个 skill”，而是 `jin10 provider family`

Jin10 必须被设计成一个 provider 家族，而不是一个脚本或一个 skill。

### 6.1 家族成员

建议正式建立 6 个 adapter 槽位：

1. `jin10_public_flash_adapter`
2. `jin10_public_calendar_adapter`
3. `jin10_xnews_adapter`
4. `jin10_official_open_adapter`
5. `jin10_official_ws_adapter`
6. `jin10_official_mcp_adapter`

### 6.2 access tier 冻结

| access_tier | 含义 | 默认用途 |
|---|---|---|
| `public_verified` | 已实测可用的前端公共接口 | phase 1 主接入 |
| `html_verified` | 已实测可抓的 HTML / SSR 页面 | phase 1 增强接入 |
| `official_trial` | 官方试用 key / token | phase 2 候选 |
| `official_paid` | 官方正式付费 key / token | production 候选 |
| `official_mcp` | 官方 MCP token | 查询 / 调试增强层 |

### 6.3 source_lane 冻结

| source_lane | 含义 |
|---|---|
| `public_frontend_flash` | 公共快讯接口 |
| `public_frontend_calendar` | 公共日历 / 事件接口 |
| `html_xnews` | xnews 文章页面 |
| `official_open_rest` | 官方 Open Platform REST |
| `official_open_ws` | 官方 Open Platform WS |
| `official_mcp` | 官方 MCP |

---

## 7. dataset-first 设计（Jin10 必须先落 dataset，再生成维度 artifact）

Jin10 的接入不应直接生成 D9 / D16 Markdown，而应遵循：

```txt
Jin10 source -> raw dataset -> normalized dataset -> router -> dimension builder -> D artifact
```

也就是说：

1. **先采 Jin10 dataset**
2. **再统一规范字段**
3. **再路由到 D9 / D11 / D12 / D13 / D16 / D17**
4. **最后生成 Markdown / JSON artifact**

这样做的好处：

- 公共接口和官方接口可并行存在；
- HTML / API / MCP / WS 输出可以并到统一 dataset 模型；
- 以后 Jin10 某条源失效时，只换 adapter，不用重写维度 builder。

---

## 8. Jin10 统一 dataset envelope（冻结）

所有 Jin10 dataset 统一先落在 `datasets/jin10/` 下，并共享统一 envelope：

```json
{
  "schema_version": "2026-04-18.jin10-dataset-v1",
  "dataset_id": "jin10.flash.feed",
  "provider": "jin10",
  "source_lane": "public_frontend_flash",
  "access_tier": "public_verified",
  "run_id": "run_xxx",
  "target_context": {
    "market": "cn_a",
    "canonical_symbol": "SH600519"
  },
  "query_context": {},
  "fetched_at": "2026-04-18T09:30:00+08:00",
  "coverage_status": "full",
  "item_count": 20,
  "items": [],
  "raw_retention": {
    "enabled": true,
    "raw_path": "raw/jin10/flash/feed.json"
  },
  "warnings": []
}
```

### 8.1 envelope 顶层字段冻结

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schema_version` | string | 是 | 固定为 Jin10 dataset schema version |
| `dataset_id` | string | 是 | 例如 `jin10.flash.feed` |
| `provider` | string | 是 | 固定 `jin10` |
| `source_lane` | string | 是 | 见上表 |
| `access_tier` | string | 是 | 见上表 |
| `run_id` | string | 是 | 归属 run |
| `target_context` | object | 是 | 当前目标市场 / 标的上下文 |
| `query_context` | object | 是 | 请求参数、分类、日期窗口等 |
| `fetched_at` | string | 是 | 当前抓取时间 |
| `coverage_status` | string | 是 | `full/partial/missing/not_applicable` |
| `item_count` | number | 是 | 条目数 |
| `items` | array | 是 | 真实条目 |
| `raw_retention` | object | 是 | raw 保存策略 |
| `warnings` | array | 是 | 风险、锁字段、字段缺失等 |

---

## 9. Jin10 dataset 详细设计与字段冻结

> 这节是重点。后续真正写 adapter 时，字段不能临场乱起名。

### 9.1 `jin10.flash.feed`

建议路径：

```txt
datasets/jin10/flash/jin10_flash_feed.json
```

#### 9.1.1 适用源
- `flash-api.jin10.com/get_flash_list`
- 官方 `/flash`
- 官方 `/v2/flash`
- 官方 flash WS（归档后也转成本 dataset）

#### 9.1.2 item 字段冻结

```json
{
  "entry_id": "20260418092106677800",
  "published_at": "2026-04-18T09:21:06+08:00",
  "entry_type": 0,
  "importance": 0,
  "channel_ids": [1, 2, 3],
  "channel_labels": ["market", "futures", "us_hk"],
  "source_name": "半岛电视台",
  "title": "",
  "content": "...",
  "picture_url": "",
  "source_link": "",
  "tag_names": [],
  "remark_items": [],
  "classify_ids": [],
  "qh_tags": [],
  "action_code": null,
  "is_ad": false,
  "language": "zh_cn",
  "scope_router": {
    "scope_label": "external_macro",
    "primary_dimension": "D16",
    "candidate_dimensions": ["D16", "D17"],
    "confidence": 0.86
  },
  "raw_payload": {}
}
```

#### 9.1.3 字段说明

| 字段 | 类型 | 必填 | 来源 / 说明 |
|---|---|---|---|
| `entry_id` | string | 是 | 对应 `id` |
| `published_at` | string | 是 | 对应 `time`；统一转 ISO |
| `entry_type` | number | 是 | 对应 `type` |
| `importance` | number | 是 | 对应 `important` |
| `channel_ids` | array[number] | 是 | 对应 `channel` |
| `channel_labels` | array[string] | 否 | 本地映射字段 |
| `source_name` | string | 否 | `data.source` |
| `title` | string | 是 | `data.title`，允许空串 |
| `content` | string | 是 | `data.content` |
| `picture_url` | string | 否 | `data.pic` |
| `source_link` | string | 否 | `data.source_link` |
| `tag_names` | array | 是 | `tags` |
| `remark_items` | array | 是 | `remark` |
| `classify_ids` | array[number] | 否 | 官方 API / WS 可能提供；公共源没有则 `[]` |
| `qh_tags` | array | 否 | 官方 WS 例子中有 `qh_tags` |
| `action_code` | number/null | 否 | 官方 WS 例子中有 `action` |
| `is_ad` | boolean | 否 | `extras.ad` |
| `language` | string | 否 | 本地推断或请求参数映射 |
| `scope_router` | object | 是 | 本地路由结果，决定去 D9 / D16 / D11 |
| `raw_payload` | object | 是 | 原始条目全保留 |

#### 9.1.4 设计纪律

1. `content` 永远不删原意，只允许去 HTML 标签 / 空白清洗。
2. 不得因为一条快讯来源于 Jin10 就默认归 D16，必须走 `scope_router`。
3. `classify_ids`、`qh_tags`、`action_code` 即使当前公共源拿不到，也必须为官方接入预留位置。

---

### 9.2 `jin10.flash.modify_log`

建议路径：

```txt
datasets/jin10/flash/jin10_flash_modify_log.json
```

#### item 字段冻结

```json
{
  "flash_id": "20260418092106677800",
  "modified_at": "2026-04-18T09:25:00+08:00",
  "category_ids": [1, 3],
  "classify_ids": [12, 27],
  "change_scope": "content_update",
  "language": "zh_cn",
  "raw_payload": {}
}
```

#### 说明
- 这个 dataset 主要服务：
  - 增量同步
  - 不重复抓取
  - 修订快讯重新写 D9 / D16 / D11
- 当前未拿到真实返回样本，**以上字段冻结的是我们的 normalized target schema**。

---

### 9.3 `jin10.flash.classify_catalog`

建议路径：

```txt
datasets/jin10/flash/jin10_flash_classify_catalog.json
```

#### item 字段冻结

```json
{
  "classify_id": 12,
  "name": "地缘政治",
  "group": "macro",
  "parent_id": null,
  "aliases": ["geo", "geopolitical"],
  "raw_payload": {}
}
```

#### 用途
- 供 D9 / D11 / D16 事件路由使用
- 供 topic / source breakdown 归类使用
- 不直接作为最终 artifact 暴露给 LLM

---

### 9.4 `jin10.flash.sentiments`

建议路径：

```txt
datasets/jin10/flash/jin10_flash_sentiments.json
```

#### item 字段冻结

```json
{
  "flash_id": "20260418092106677800",
  "sentiment_label": "neutral",
  "sentiment_score": 0.04,
  "positive_score": 0.31,
  "negative_score": 0.27,
  "neutral_score": 0.42,
  "confidence": 0.58,
  "raw_payload": {}
}
```

#### 用途
- 主要进入 D11
- 可作为 D8 极轻量增强层
- 不得把 Jin10 sentiment 直接升级成全市场热度主分数

---

### 9.5 `jin10.news.index`

建议路径：

```txt
datasets/jin10/news/jin10_news_index.json
```

#### item 字段冻结

```json
{
  "article_id": "jin10_news_216950",
  "published_at": "2026-04-18T08:20:00+08:00",
  "title": "中东危机暂告一段落？美联储降息预期重燃，黄金逼近4900美元",
  "source_name": "Jin10",
  "article_url": "https://xnews.jin10.com/details/216950",
  "category_ids": [],
  "language": "zh_cn",
  "scope_router": {
    "scope_label": "external_macro",
    "primary_dimension": "D16",
    "candidate_dimensions": ["D16", "D17"],
    "confidence": 0.91
  },
  "raw_payload": {}
}
```

#### 说明
- `article_id` 必须可稳定去重；
- 官方 `/news` 与 `xnews` HTML 可以共用此 normalized dataset；
- 不强制要求官方原始字段一致，统一通过 normalizer 归一。

---

### 9.6 `jin10.news.article`

建议路径：

```txt
datasets/jin10/news/jin10_news_article.json
```

#### item 字段冻结

```json
{
  "article_id": "jin10_news_216950",
  "title": "中东危机暂告一段落？美联储降息预期重燃，黄金逼近4900美元",
  "published_at": null,
  "source_name": "Jin10",
  "source_url": "https://xnews.jin10.com/details/216950",
  "body_text": "周五美盘，现货黄金涨近2%...",
  "body_markdown": "# ...",
  "paragraphs": ["周五美盘...", "伊朗外交部长..."],
  "image_urls": [],
  "mentioned_entities": ["伊朗", "霍尔木兹海峡", "美联储", "黄金"],
  "affected_markets": ["commodity_futures", "us", "hk", "cn_a"],
  "raw_payload": {}
}
```

#### 说明
- `body_text` 与 `paragraphs` 至少保留其一；
- `body_markdown` 推荐保留，便于后续直接引用进 D16 digest；
- `mentioned_entities`、`affected_markets` 为本地抽取字段，不强依赖上游直出。

---

### 9.7 `jin10.calendar.indicator`

建议路径：

```txt
datasets/jin10/calendar/jin10_calendar_indicator.json
```

#### item 字段冻结

> 这一项因为已经拿到真实样本，直接把字段冻全。

```json
{
  "data_id": 1165344,
  "indicator_id": 951,
  "time_period": "至4月17日",
  "full_time_period": null,
  "previous": null,
  "consensus": null,
  "actual": null,
  "revised": null,
  "pub_time": "2026-04-18 01:00",
  "actual_time": "2026-04-18 01:02",
  "determine": 0,
  "measure": null,
  "max_label": null,
  "ai_interpretation": null,
  "indicator_name": "当周石油钻井总数",
  "country": "美国",
  "star": 3,
  "unit": "口",
  "affect": 1,
  "show_affect": 1,
  "show": 1,
  "type": 0,
  "vip_resource": null,
  "mini_app": [],
  "video_url": null,
  "flag_url": "https://...",
  "flag_url_2x": "https://...",
  "time_status": null,
  "pub_time_unix": 1776445200,
  "detail_url": "https://...",
  "lock": true,
  "country_en": "United States",
  "importance_level": 3,
  "is_locked": true,
  "raw_payload": {}
}
```

#### 字段说明

| 字段 | 类型 | 说明 |
|---|---|---|
| `data_id` | number | 主数据记录 ID |
| `indicator_id` | number | 指标 ID |
| `time_period` | string | 时间周期 |
| `previous` / `consensus` / `actual` / `revised` | scalar | 当前免费态可能常见 `null` |
| `pub_time` / `actual_time` | string | 原始北京时间字符串 |
| `determine` | number | 方向性 / 判断值，上游语义保留 |
| `measure` | string/null | 计量方式 |
| `max_label` | object/null | 是否历史高低等标签 |
| `ai_interpretation` | string/null | 官方 AI 解读 |
| `indicator_name` | string | 指标名称 |
| `country` | string | 中文国家名 |
| `star` | number | 重要性星级 |
| `unit` | string/null | 单位 |
| `affect` | number | 影响方向 / 影响程度语义保留 |
| `show_affect` | number | 是否显示影响 |
| `show` | number | 是否展示 |
| `type` | number | 上游类型 |
| `vip_resource` | object/null | VIP 资源 |
| `mini_app` | array | 小程序跳转 |
| `video_url` | string/null | 视频链接 |
| `flag_url` / `flag_url_2x` | string | 国旗图 |
| `time_status` | string/null | 时间状态 |
| `pub_time_unix` | number | 时间戳 |
| `detail_url` | string | 详情链接 |
| `lock` | boolean | 免费态字段是否上锁 |
| `country_en` | string | 本地归一 |
| `importance_level` | number | 本地归一 |
| `is_locked` | boolean | `lock` 的语义镜像 |
| `raw_payload` | object | 原始响应保留 |

---

### 9.8 `jin10.calendar.event`

建议路径：

```txt
datasets/jin10/calendar/jin10_calendar_event.json
```

#### item 字段冻结

```json
{
  "id": 1165221,
  "event_time": "2026-04-18 00:15",
  "country": "美国",
  "region": null,
  "star": 3,
  "people": null,
  "category": "cj",
  "event_content": "2027年FOMC票委、里奇蒙联储主席巴尔金发表讲话。",
  "determine": 0,
  "note": null,
  "relate": null,
  "emergencies": 0,
  "vip_resource": [],
  "mini_app": [],
  "event_time_unix": 1776442500,
  "flag_url": "https://...",
  "flag_url_2x": "https://...",
  "time_status": null,
  "country_en": "United States",
  "importance_level": 3,
  "raw_payload": {}
}
```

#### 用途
- 宏观会议 / 官员讲话 / 大事件排程 → D16
- 与目标市场制度日历相关的条目可进入 D12

---

### 9.9 `jin10.calendar.holiday`

建议路径：

```txt
datasets/jin10/calendar/jin10_calendar_holiday.json
```

#### item 字段冻结（normalized target schema）

```json
{
  "holiday_id": "hk_2026-04-01_easter",
  "country": "中国香港",
  "region": "HK",
  "holiday_name": "复活节假期",
  "start_date": "2026-04-01",
  "end_date": "2026-04-01",
  "market_scope": ["hk"],
  "is_trading_halt": true,
  "note": null,
  "raw_payload": {}
}
```

#### 说明
- 当前尚未拿到真实 holiday 样本，因此冻结的是 normalized target schema；
- 这项主要服务 D12。

---

### 9.10 `jin10.calendar.a_share`

建议路径：

```txt
datasets/jin10/calendar/jin10_calendar_a_share.json
```

#### item 字段冻结（normalized target schema）

```json
{
  "event_id": "a_share_evt_001",
  "date": "2026-04-18",
  "security_code": "600519.SH",
  "security_name": "贵州茅台",
  "event_type": "earnings_calendar",
  "title": "一季报披露",
  "effective_date": "2026-04-25",
  "subtype": null,
  "raw_payload": {}
}
```

#### 用途
- A 股事件日历
- 财报 / 分红 / 解禁 / 其他日程型 D12 子块

---

### 9.11 `jin10.calendar.basic_data`

建议路径：

```txt
datasets/jin10/calendar/jin10_calendar_basic_data.json
```

#### item 字段冻结（normalized target schema）

```json
{
  "record_id": "basic_data_rb_2026-04-18",
  "date": "2026-04-18",
  "symbol": "RB",
  "commodity_name": "螺纹钢",
  "exchange": "SHFE",
  "spot_price": 3480.0,
  "futures_price": 3395.0,
  "basis_value": 85.0,
  "basis_rate": 0.025,
  "unit": "元/吨",
  "raw_payload": {}
}
```

#### 用途
- D13 商品专项
- 尤其是期货基差 / 现货期货联动

---

### 9.12 `jin10.symbols`

建议路径：

```txt
datasets/jin10/market/jin10_symbols.json
```

#### item 字段冻结（normalized target schema）

```json
{
  "symbol": "XAUUSD",
  "display_name": "现货黄金",
  "type": "GOODS",
  "exchange": null,
  "market_region": "global",
  "currency": "USD",
  "contract_month": null,
  "tick_size": null,
  "raw_payload": {}
}
```

#### 说明
- 主要供 D17 选择 basket；
- 目前依赖官方 Open Platform key。

---

### 9.13 `jin10.quotes`

建议路径：

```txt
datasets/jin10/market/jin10_quotes.json
```

#### item 字段冻结（normalized target schema）

```json
{
  "symbol": "XAUUSD",
  "type": "GOODS",
  "quote_time": "2026-04-18T09:30:00+08:00",
  "last": 2388.2,
  "change": 18.4,
  "change_pct": 0.78,
  "open": 2370.1,
  "high": 2392.0,
  "low": 2364.6,
  "prev_close": 2369.8,
  "bid": null,
  "ask": null,
  "volume": null,
  "turnover": null,
  "quote_status": "trading",
  "raw_payload": {}
}
```

#### 用途
- D17 宏观 marker 增强层
- D1 仅在特定外部上下文场景下使用，不作为 A 股 / 港股 / 美股主快照骨架

---

## 10. `scope_router` 设计（决定 Jin10 数据进哪个维度）

这是 Jin10 能否“全面纳入但不搅浑”的关键。

### 10.1 router 输出冻结

所有 narrative 型 Jin10 数据（flash / news / calendar event）统一增加：

```json
{
  "scope_label": "external_macro",
  "primary_dimension": "D16",
  "candidate_dimensions": ["D16", "D17"],
  "confidence": 0.86
}
```

### 10.2 `scope_label` 枚举

| scope_label | 含义 | 默认去向 |
|---|---|---|
| `target_specific` | 直接指向目标标的 / 公司 / 合约 | D9 |
| `market_direct` | 直接指向目标市场自身（如 A股监管动态） | D9 或 D12 |
| `calendar_rule` | 日历 / 假期 / 制度 / 排程 | D12 |
| `commodity_special` | 基差 / 仓单 / 交割等商品专项 | D13 |
| `external_macro` | 地缘 / 海外政策 / 宏观数据 / 全球风险事件 | D16 |
| `cross_market_regime` | 全球联动指标 / 风险偏好快照 | D17 |
| `discard` | 广告、无关噪音 | 不入维度 |

### 10.3 router 规则优先级

1. **制度 / 日历 / 假期先判 D12 / D13，不先进 D9 / D16。**
2. **外部宏观 / 地缘 / 全球风险事件优先 D16。**
3. **目标标的 / 目标市场自身新闻优先 D9。**
4. **全球联动数值快照优先 D17。**
5. **广告 / 促销 / 无市场语义内容直接丢弃。**

### 10.4 典型例子

| 样例 | router 结果 |
|---|---|
| “伊朗国防部：霍尔木兹海峡重新开放有条件” | `external_macro -> D16` |
| “美联储主席今晚讲话” | `external_macro -> D16` |
| “港交所缩短结算周期至 T+1 征求意见” | `market_direct -> D9` 或 `calendar_rule -> D12`，视表达对象而定 |
| “A股上市公司发布分红预案” | `market_direct -> D9` + 结构化进入 D12 actions |
| “螺纹钢基差走扩” | `commodity_special -> D13` |
| “VIX 上升至 22” | `cross_market_regime -> D17` |

---

## 11. Jin10 → 各维度 artifact 的详细吸收设计

### 11.1 D9 新闻 / 公告 / 事件

#### 进入 D9 的 Jin10 source
- `jin10.flash.feed`（仅 `scope_label=target_specific|market_direct`）
- `jin10.news.index`
- `jin10.news.article`

#### 生成物
- `dimensions/D9_news_events.md`
- `dimensions/D9_news_events_index.json`

#### D9 sidecar 主要映射

| Jin10 dataset 字段 | D9 sidecar 字段 |
|---|---|
| `entry_id/article_id` | `event_id` |
| `published_at` | `date` |
| `title` | `title` |
| `source_name` | `source` |
| `scope_router.primary_dimension=D9` | 保留条目 |
| `md_anchor`（builder 生成） | `md_anchor` |

#### D9 Markdown 叙事块建议
- 事件标题
- 时间
- 来源
- 一句话摘要
- 若有长文则附要点 3~5 条
- 若与 D12 / D16 有交叉，给 `cross_links`

---

### 11.2 D11 社交 / 新闻情绪

#### 进入 D11 的 Jin10 source
- `jin10.flash.feed`
- `jin10.flash.sentiments`
- `jin10.flash.classify_catalog`
- `jin10.news.index` / `jin10.news.article`（只做 topic clustering，不直接当情绪分数）

#### 生成物
- `dimensions/D11_sentiment_digest.md`
- `dimensions/D11_sentiment_scores.json`

#### D11 sidecar 建议映射

| Jin10 source | D11 字段 |
|---|---|
| `flash.sentiments.sentiment_score` | `derived_metrics.news_sentiment` 候选 |
| `flash.classify_catalog` + flash 聚合 | `top_topics` |
| flash / news 数量 | `source_breakdown.item_count` |
| D9 关联文章 / 快讯 | `linked_d9_event_ids` |

#### 设计纪律
- Jin10 只能给 D11 提供**新闻 / 快讯情绪**，不是“社交全网舆情”；
- 若源只覆盖新闻侧，则 `source_breakdown.type` 应标 `news`，不能伪称 `social`。

---

### 11.3 D12 事件与制度元数据

#### 进入 D12 的 Jin10 source
- `jin10.calendar.indicator`
- `jin10.calendar.event`
- `jin10.calendar.holiday`
- `jin10.calendar.a_share`

#### 生成物
- `dimensions/D12_event_rule_metadata.json`

#### D12 block 映射建议

| D12 block | Jin10 source | 映射说明 |
|---|---|---|
| `actions` | `calendar.a_share` | 分红、解禁、财报计划等 A 股日历事件 |
| `earnings_calendar` | `calendar.a_share` / `calendar.indicator` | 财报披露计划 |
| `trading_rules` | `calendar.holiday` | 假期、停市等交易安排 |
| `derived_metrics.next_report_date` | `calendar.a_share` | 本地推导 |
| 宏观日历块（新增内部 sub-block） | `calendar.indicator` / `calendar.event` | 建议在 D12 内部允许存在 `macro_calendar` 子块 |

#### 补充纪律
- Jin10 的宏观日历与 A 股日历**都不应直接写进 D16 narrative**；
- D16 只解释高影响事件，不替代 D12 的结构化日历层。

---

### 11.4 D13 商品专项

#### 进入 D13 的 Jin10 source
- `jin10.calendar.basic_data`
- `jin10.calendar.indicator`（仅商品相关宏观指标作为解释补链，不当主值）

#### 生成物
- `dimensions/D13_commodity_special.json`

#### D13 block 映射建议

| D13 block | Jin10 source |
|---|---|
| `basis` | `calendar.basic_data` |
| `inventory` | 若后续 Jin10 有专门商品日历 / 数据则可补；当前不强承诺 |
| `warehouse_receipts` | 当前无明确 Jin10 主证据，不强承诺 |
| `delivery` / `contract_rule` | 仅在官方数据足够时引入 |

#### 当前判断
- Jin10 对 D13 不是全覆盖，但**基差**这块非常值得正式留位。

---

### 11.5 D16 外部宏观 / 地缘 / 政策冲击

#### 进入 D16 的 Jin10 source
- `jin10.flash.feed`（`scope_label=external_macro`）
- `jin10.calendar.event`
- `jin10.calendar.indicator`
- `jin10.news.index`
- `jin10.news.article`

#### 生成物
- `dimensions/D16_external_macro_geopolitical_context.md`
- `dimensions/D16_external_macro_events_index.json`

#### D16 sidecar 映射建议

| Jin10 source 字段 | D16 sidecar 字段 |
|---|---|
| `entry_id/article_id/event_id` | `event_id` |
| `published_at/event_time/pub_time` | `event_time` |
| `country/region/mentioned_entities` | `region` |
| 本地分类器 | `category` |
| `title/content/event_content` | `title` |
| `source_name` | `source` |
| 本地事件分析器 | `impact_channels` |
| 本地市场影响器 | `affected_markets` |
| `md_anchor` | `md_anchor` |

#### D16 Markdown 主文件建议结构

每个事件段落至少包含：

1. 事件标题
2. 发生时间
3. 事件归类（地缘 / 政策 / 数据 / 风险事件）
4. 核心事实
5. 影响链路
   - 对油 / 金 / 美元 / 美债 / 风险偏好的影响
6. 影响市场
   - `cn_a` / `hk` / `us` / `commodity_futures` / `commodity_spot`
7. 风险方向
   - `risk_on` / `risk_off` / `inflationary` / `disinflationary` / `supply_shock`
8. 对 D17 的联动解释（如有）

#### 朕的判断
- **D16 就是 Jin10 最应该狠狠干的战场。**

---

### 11.6 D17 全球市场联动 / 海外风险偏好

#### 进入 D17 的 Jin10 source
- `jin10.quotes`（有官方 key 时）
- `jin10.flash.feed`（仅作 narrative enrichment）
- `jin10.calendar.indicator/event`（仅作解释增强）

#### 生成物
- `dimensions/D17_global_cross_market_regime.json`
- 可选 `D17_global_cross_market_regime_brief.md`

#### D17 建议映射

| D17 block | Jin10 角色 |
|---|---|
| `equity_indices` | 当前不承诺 Jin10 主供给，仍由 `yfinance` 为主 |
| `index_futures` | 若官方 key 拿到并有对应 codes，可作增强 |
| `macro_markers.vix/dxy/us2y/us10y/wti/brent/gold/usd_cnh` | Jin10 quote 是有价值候选，但需 key 实测 |
| `derived_metrics.global_risk_mode` | Jin10 只参与解释，不直接垄断判定 |

#### 冻结判断
- **phase 1 无 key 时，Jin10 对 D17 主要是解释增强层；**
- **拿到官方 key 后，可升级为 `macro_markers` 的 secondary source。**

---

## 12. 运行目录与文件落盘建议

### 12.1 dataset 路径建议

```txt
run/<run_id>/
  datasets/
    jin10/
      flash/
        jin10_flash_feed.json
        jin10_flash_modify_log.json
        jin10_flash_classify_catalog.json
        jin10_flash_sentiments.json
      news/
        jin10_news_index.json
        jin10_news_article.json
      calendar/
        jin10_calendar_indicator.json
        jin10_calendar_event.json
        jin10_calendar_holiday.json
        jin10_calendar_a_share.json
        jin10_calendar_basic_data.json
      market/
        jin10_symbols.json
        jin10_quotes.json
  raw/
    jin10/
      ...
  dimensions/
    D9_news_events.md
    D9_news_events_index.json
    D11_sentiment_digest.md
    D11_sentiment_scores.json
    D12_event_rule_metadata.json
    D13_commodity_special.json
    D16_external_macro_geopolitical_context.md
    D16_external_macro_events_index.json
    D17_global_cross_market_regime.json
```

### 12.2 `artifact_index.json` 建议补充

建议给 Jin10 dataset 增加 `debug_only` / `shared_view_source` 级索引项，便于审计与回放。

---

## 13. 接入优先级与阶段规划

### Phase 1A（立刻可做，不等官方）

#### 接入
- `jin10_public_flash_adapter`
- `jin10_public_calendar_adapter`
- `jin10_xnews_adapter`

#### 直接覆盖
- D9（宏观财经事件分支）
- D12（宏观日历 / 事件）
- D16（外部冲击）
- D11（新闻情绪增强）

#### 产出
- 完整 Jin10 datasets
- D16 主 digest
- D9 宏观快讯 / 文章子流

### Phase 1B（官方试用 key 拿到后）

#### 接入
- `jin10_official_open_adapter`

#### 新增覆盖
- `/news`
- `/flash` / `/v2/flash`
- `/flash/sentiments`
- `/flash/classify`
- `/calendar/holiday`
- `/calendar/a_share`
- `/calendar/basic_data`

#### 升级维度
- D11
- D12
- D13
- D16
- D17（部分 macro markers）

### Phase 2（若正式采购）

#### 接入
- `jin10_official_ws_adapter`
- `jin10_official_mcp_adapter`

#### 升级点
- 实时流
- 变更日志增量同步
- 更强的 symbol / quote 路由
- 更稳的生产接入

---

## 14. 风险与治理

### 14.1 风险表

| 风险 | 描述 | 缓解 |
|---|---|---|
| 公共接口漂移 | `flash-api` / `z3c` 可能变 header / URL / 参数 | adapter 解耦 + raw payload 保留 + fallback 到 HTML / 官方 key |
| 免费字段被锁 | `lock=true` 时数值为空 | 保留 `is_locked`，不得伪造 |
| 内容重复 | flash / news / xnews 可能重复叙事 | 去重层按 `title+time+content hash` 合并 |
| 时间语义混乱 | Jin10 多为北京时间字符串 | 统一转 RFC3339，并保留原始字段 |
| 分类漂移 | `classify` / `channel` 语义变化 | 独立 `classify_catalog` dataset，不写死在 builder |
| 合规不确定 | 官方 key 试用 / 配额不透明 | 先公共接口 PoC，再并行试用申请 |
| 维度污染 | 把 D16 事件流混成 D9 / D12 / D17 | 强制 `scope_router` |

### 14.2 治理纪律

1. **Jin10 原始 payload 一律保留。**
2. **Jin10 不得跳过 dataset 层直接写 dimensions。**
3. **D9 / D12 / D16 / D17 的边界由 router 统一裁决。**
4. **官方 / 公共 / HTML 三条线不得在字段层硬揉，必须先 normalize。**
5. **未验证的官方字段，写 normalized target schema，不准假装已经拿到真实 response。**

---

## 15. 明确不纳入 / 不该硬做的内容

以下内容当前明确不建议为了“全面”而硬接：

1. **把 Jin10 当 D3 / D4 / D6 / D7 主源。**
2. **把 Jin10 文章伪装成 D10 研报。**
3. **把 D16 外部事件重新揉回 D9。**
4. **把 Jin10 quote 在无 key 状态下强吹成 D17 主骨架。**
5. **为了看起来全，把 holiday / a_share / basic_data 的未验证 raw 字段瞎编进 schema。**

---

## 16. 验收标准（这份设计稿什么时候算过）

### 16.1 文档级验收

- [x] Jin10 能力盘点完整覆盖公共 / 官方 / HTML / MCP / 社区参考实现
- [x] D1~D17 每个维度都有明确定位
- [x] dataset-first 路线明确
- [x] 核心 dataset 字段已冻结
- [x] D9 / D11 / D12 / D13 / D16 / D17 的吸收方式已写清

### 16.2 后续实现验收（供下一阶段使用）

- [ ] phase 1A 三个 adapter 能产出对应 dataset
- [ ] D16 builder 能稳定消费 Jin10 dataset
- [ ] D9 / D12 / D11 builder 不与 D16 搅混
- [ ] raw payload 与 normalized dataset 能一一追溯
- [ ] `artifact_index.json` 能索引 Jin10 产物

---

## 17. 最终冻结结论

朕把话收死：

> **Jin10 应当被正式吸收进帝国多维度体系，但它的正确姿势不是“接一个 skill 就完”，而是建立 `jin10 provider family`，先 dataset-first，再按语义路由进入 D9 / D11 / D12 / D13 / D16 / D17。**

再强调一次最终站位：

- **最强吸收：D16**
- **重要吸收：D9 / D12 / D11**
- **条件吸收：D13 / D17 / D1**
- **明确不强纳：D3 / D4 / D5 / D6 / D7 / D10 / D14 / D15 / D2**

也就是说：

> **Jin10 很强，但它强在“宏观快讯 + 外部冲击 + 日历事件 + 解释层”，不是强在“所有金融底层字段都该由它接管”。**

这才是“全面纳入”，而不是“全面污染”。
