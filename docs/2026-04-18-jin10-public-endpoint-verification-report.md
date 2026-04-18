# Jin10 Public Endpoint 实测验收报告

- 日期：2026-04-18
- 目的：把 `Jin10 Public-Only 接入设计（No-Key / Evidence-First）` 里所有“不确定 / 未实测 / 可能无 key 可用”的点逐项打实。
- 验证原则：
  - 只认**无 key / 无 token** 条件下的真实请求结果
  - 允许使用公开前端 JS 作为线索，但**必须再实际请求验证**
  - 对返回 `200 + 空数据`、`200 + 会员提示`、`502`、`真实非空数据` 分开判定，不混说

---

## 1. 验证环境

### 1.1 参考公开资料

- `voltwake/openclaw-skill-jin10`
- `https://www.jin10.com/` 主站公开 JS
- `https://rili.jin10.com/` 日历站公开 JS
- `https://xnews.jin10.com/` 文章页

### 1.2 主要请求头

#### flash / 主站
```http
User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)
x-app-id: bVBF4FyRTn5NJF5n
x-version: 1.0.0
```

#### calendar / rili
```http
User-Agent: Mozilla/5.0
Referer: https://rili.jin10.com/
x-app-id: sKKYe29sFuJaeOCJ
x-version: 2.0
Accept: application/json
Accept-Encoding: identity
```

#### calendar internal 尝试
```http
x-version: 0.28
```

---

## 2. 总结结论（先看收口）

### 2.1 已确认可用（无 key）

1. `GET https://flash-api.jin10.com/get_flash_list?channel=-8200&vip=1`
2. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/get/data?date=YYYY-MM-DD&category=cj`
3. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/get/event?date=YYYY-MM-DD&category=cj`
4. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/page/holiday?category=cj`
5. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/web/indicator_list`
6. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/web/data/jiedu?id=<data_id>`
7. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/web/interest_rates`
8. `GET https://xnews.jin10.com/53/page/1`
9. `GET https://xnews.jin10.com/details/<id>`
10. `xnews` 详情页中 `published_at` 可从 `window.__NUXT__.state.detailsPage.news.display_datetime` 取到

### 2.2 已确认不可直接作为 phase 1 公网主链

1. `GET https://flash-api.jin10.com/get_flash_list_by_date?...`
   - 返回：`200 + 会员专享功能`
   - 结论：**无 key / 无会员不可用**

2. `GET https://flash-api.jin10.com/get_flash_detail?id=...`
   - 返回：`502`
   - 结论：**当前不可用**

3. `GET https://4a735ea38f8146198dc205d2e2d1bd28.z3c.jin10.com/classify`
   - 返回：`502`
   - 结论：**当前不可用**

4. `GET https://4a735ea38f8146198dc205d2e2d1bd28.z3c.jin10.com/flash`
   - 返回：`502`
   - 结论：**当前不可用**

5. `POST https://3318fc142ea545eab931e22a61ec6e5c.z3c.jin10.com/flash/hot`
   - 返回：`502`
   - 结论：**当前不可用**

6. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/internal/a_share/page`
   - 返回：`502`
   - 结论：**当前不可用**

7. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/internal/event`
   - 返回：`502`
   - 结论：**当前不可用**

8. `GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/internal/holiday`
   - 返回：`502`
   - 结论：**当前不可用**

### 2.3 已确认“有痕迹，但暂不能算正式可用数据源”

1. `GET /a_share/region`
   - 返回：`200 + 28 条地区列表`
   - 但它只是**地区元数据**，不是 A 股日历正文
   - 结论：**只能算辅助元数据，不足以支持 A-share calendar 接入**

2. `GET /get/holiday?date=...&category=...`
   - 路由存在
   - 但测试窗口内均为空
   - 结论：**不能作为当前主 holiday 数据接口，需改用 `/page/holiday`**

---

## 3. 逐项实测表

| 项目 | 端点 | 结果 | 结论 |
|---|---|---|---|
| flash 主 feed | `/get_flash_list` | 200，`data` 非空 | ✅ 可用 |
| flash detail | `/get_flash_detail` | 502 | ❌ 不可用 |
| flash 按日期 | `/get_flash_list_by_date` | 200，提示会员专享 | ❌ 不可用 |
| flash classify | `4a735.../classify` | 502 | ❌ 不可用 |
| flash public list | `4a735.../flash` | 502 | ❌ 不可用 |
| flash hot | `3318.../flash/hot` | 502 | ❌ 不可用 |
| calendar data | `/get/data?date=...&category=cj` | 200，`data` 非空 | ✅ 可用 |
| calendar event | `/get/event?date=...&category=cj` | 200，`data` 非空 | ✅ 可用 |
| holiday page | `/page/holiday?category=cj` | 200，`data/history/total` 非空 | ✅ 可用 |
| holiday get | `/get/holiday?...` | 200，但 `data=[]` | ⚠️ 存在但不适合作当前主链 |
| a-share region | `/a_share/region` | 200，28 条地区 | ⚠️ 仅辅助元数据 |
| a-share page | `/internal/a_share/page` | 502 | ❌ 不可用 |
| internal event | `/internal/event` | 502 | ❌ 不可用 |
| internal holiday | `/internal/holiday` | 502 | ❌ 不可用 |
| indicator list | `/web/indicator_list` | 200，1089 条 | ✅ 可用 |
| data jiedu | `/web/data/jiedu?id=1165344` | 200，解释字段完整 | ✅ 可用 |
| interest rates | `/web/interest_rates` | 200，30 条 | ✅ 可用 |
| xnews list | `/53/page/1` | 200，可抽详情链接 | ✅ 可用 |
| xnews detail | `/details/<id>` | 200，可抽标题正文 | ✅ 可用 |
| xnews published_at | `window.__NUXT__.state.detailsPage.news.display_datetime` | 可取到 `2026-04-17 22:30:09` | ✅ 可用 |
| xnews source_name | 直接 DOM 不稳定；部分文章对象有 `source`，原创文只有 `author/user_nick` | ⚠️ 可选字段，不宜设必填 |

---

## 4. 关键发现

## 4.1 `page/holiday` 才是当前可用的 public holiday 主路线

### 已验证端点
```txt
GET https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com/page/holiday?category=cj
```

### 真实返回结构
`data` 是 dict，内含：
- `data`（近期节假日）
- `history`（历史节假日）
- `total`

实测：
- `data.len = 20`
- `history.len = 170`
- `total = 192`

### 单条样本字段
- `id`
- `date`
- `country`
- `exchange_name`
- `name`
- `category`
- `rest_note`
- `remark`
- `date_unix`
- `flag_url`
- `flag_url_2x`

### 结论
> 之前文档里写“holiday 当前没有无 key 公开证据”已经过时。现在可以改成：**holiday 有公开可用路线，但应使用 `/page/holiday?category=cj`，而不是 `/get/holiday`。**

---

## 4.2 `/get/data` 的 `end_date` 参数当前看起来被忽略

实测对比：

```txt
/get/data?date=2026-04-18&category=cj
/get/data?date=2026-04-18&end_date=2026-04-25&category=cj
```

结果：
- 响应内容完全一致
- MD5 一致

同样现象也出现在 `/get/event`

### 结论
> `end_date` 当前**不能算已验证可用参数**；从公网行为看，**被接受但被忽略**。

---

## 4.3 `category` 枚举要改，不是文里原来猜的那套

后端直接返回了合法值范围：

### `/get/event` / `/get/holiday` 接受的 category
- `cj`
- `corp`
- `qh`
- `us`
- `hk`

### `/get/data` 接受的 category
- `cj`
- `corp`

之前文档里写的：
- `futures`
- `a_share`
- `hk_stock`
- `us_stock`

这套是**前端语义层枚举，不是后端 query 参数值**。

### 进一步月度扫描结果（2026-04-01 ~ 2026-04-30）

对 `/get/event` 和 `/get/holiday` 分别扫描：
- `corp`
- `qh`
- `us`
- `hk`

结果：
- **没有扫到非空数据样本**

### 结论
> 当前 phase 1 只能把 `category=cj` 视为**已验证主路线**。其他 category 虽被后端接受，但尚未找到非空样本，不能直接纳入正式 schema 设计。

---

## 4.4 `/get/data?category=corp` 暂不能当成独立 corp 源

实测：

```txt
/get/data?date=2026-04-18&category=cj
/get/data?date=2026-04-18&category=corp
```

结果：
- 返回内容一致
- 样本里的 `detail_url` 仍然是 `category=cj`

### 结论
> `corp` 至少在当前测试样本中**表现为 cj 的别名 / 被忽略的参数**，不能算独立 corp 数据流。

---

## 4.5 `xnews` 的 `published_at` 其实能拿到

之前只是从 DOM selector 看，没稳定抽到时间。

但进一步用浏览器页面态验证后，已确认：

```js
window.__NUXT__.state.detailsPage.news.display_datetime
```

可以直接取到：

```txt
2026-04-17 22:30:09
```

### 结论
> `xnews` 的 `published_at` 现在可以升格为**已验证 source field**，只是抓取方式不是“普通 DOM 选择器”，而是“读取页面内嵌状态”。

---

## 4.6 `xnews` 的 `source_name` 不能设为必填

实测：
- 当前文章（原创文）没有稳定 `source` 字段
- 但部分其他文章对象里有 `source: "技术刘"` / `source_url`
- 原创文更稳定的是：
  - `author.nick`
  - `user_nick`

### 结论
> `source_name` 只能作为**可选字段**，不能设成 xnews source schema 的必填项。

---

## 4.7 可以新增三条 public helper 路线

### A. 指标目录
```txt
GET /web/indicator_list
```

用途：
- indicator catalog
- 指标元数据补全
- D12 宏观日历字段解释补强

### B. 单条数据解读
```txt
GET /web/data/jiedu?id=<data_id>
```

用途：
- 给 `get/data` 的单条记录补：
  - `method`
  - `concern`
  - `impact`
  - `paraphrase`
  - `institutions`
  - `first_public_time`
  - `next_public_time`

### C. 利率表
```txt
GET /web/interest_rates
```

用途：
- 各央行利率表
- D12 / D16 补充元数据

### 结论
> 它们不一定是主采集链，但都已经是**无 key 可用的正式 helper endpoints**。

---

## 5. phase 1 收口建议

### 5.1 正式纳入

#### 主链
1. `/get_flash_list`
2. `/get/data?category=cj`
3. `/get/event?category=cj`
4. `/page/holiday?category=cj`
5. `xnews list + detail`

#### helper
6. `/web/indicator_list`
7. `/web/data/jiedu?id=...`
8. `/web/interest_rates`

### 5.2 继续排除

1. `/get_flash_detail`
2. `/get_flash_list_by_date`
3. `/classify`
4. `/flash`
5. `/flash/hot`
6. `/internal/a_share/page`
7. `/internal/event`
8. `/internal/holiday`
9. `basic_data`
10. `quotes`
11. `symbols`

### 5.3 schema 立即修正点

1. 把 holiday 从“无证据”改成“已验证，主接口为 `/page/holiday?category=cj`”
2. 把 `xnews.published_at` 从“不可用”改成“可从 `window.__NUXT__.state.detailsPage.news.display_datetime` 抽取”
3. 把 category 枚举修正成后端真实值：
   - `/get/data`: `cj`, `corp`
   - `/get/event` `/get/holiday`: `cj`, `corp`, `qh`, `us`, `hk`
4. 把 `end_date` 标为“已测试但当前被忽略”
5. 把 `source_name` 标成 xnews 可选字段，不设必填

---

## 6. 502 根因追查（第二轮）

### 6.1 先说结论

这些 `502` **不是我们本地网络问题，也不是少带了普通浏览器头 / cookie / credentials 导致的。**

更像是：

1. **请求已经成功到达 Jin10 的网关层**
2. **网关对外正常响应 CORS 与 request id**
3. **但网关后面的具体服务 / 路由没有给出可用上游结果**
4. 因此返回了**服务端侧 502**

也就是说：

> **问题更像“Jin10 这几条端点当前对公网不可用 / 已下线 / 仅内部链路可用 / 上游未挂好”，而不是“我们没用对 requests”。**

---

### 6.2 证据 1：同站其它端点正常，说明不是整体网络故障

同一批测试中：

- `flash-api.jin10.com/get_flash_list` → `200`
- `z3c.../get/data` → `200`
- `z3c.../get/event` → `200`
- `z3c.../page/holiday` → `200`

说明：

- DNS 正常
- TLS 正常
- 到 Jin10 边缘网关的链路正常
- `x-app-id` / `x-version` 的基本使用方式正常

所以不能把这些 502 归因为“本地网络不通”或“整站炸了”。

---

### 6.3 证据 2：浏览器真实页面态 + cookie + credentials 也还是 502

朕在 `https://www.jin10.com/` 的真实浏览器页面上下文中测试了：

- 默认 fetch
- `credentials: 'include'`
- 页面已有 cookie（包含 `did=...`）

结果：

- `/classify` → `502`
- `/flash` → `502`
- `/get_flash_detail` → `502`
- 只有 `/get_flash_list_by_date` 不是 502，而是明确返回“会员专享功能”

这说明：

> **不是因为我们缺 cookie、缺 did、缺浏览器态。**

---

### 6.4 证据 3：502 响应头里有网关错误码，不是单纯超时断网

这些 502 响应里，朕拿到了：

#### `/classify` / `/flash` / `/flash/hot`
- `Gm-Error-Code: 81002`

#### `/get_flash_detail`
- `Gm-Error-Code: 83011`

同时还有：
- `Gm-Request-Id`
- `Access-Control-Allow-Origin: https://www.jin10.com`
- `Access-Control-Allow-Credentials: true`

这说明：

1. 请求到了 Jin10 网关
2. 网关识别了来源站点
3. 网关生成了内部 request id
4. 然后网关按某个内部错误码返回 502

所以这不是“没连上服务器”，而是：

> **服务器侧明确接住了请求，只是后端处理失败 / 没路由到有效上游。**

---

### 6.5 证据 4：`get_flash_list_by_date` 不是 502，而是明确会员拦截

```txt
GET https://flash-api.jin10.com/get_flash_list_by_date?date=2026-04-18
```

返回：

```json
{"status":403,"message":"该功能为会员专享功能，是否开通会员?"}
```

这很关键，因为它说明：

- `flash-api` 这个 host 本身工作正常
- 这个具体 route 也存在
- 后端能明确执行业务判断并回消息

因此和 `get_flash_detail` 对比后，可以推断：

> **`get_flash_detail` 的 502 不是 host 挂了，而是这个 route / upstream 本身当前异常或不可公开使用。**

---

### 6.6 对各 502 项的最合理判断

#### A. `/classify`、`/flash`、`/flash/hot`
共同特征：
- 不同 host，但都属于主站公开 JS 中出现的“旧公共 flash 服务族”
- 都稳定返回 `502`
- 都是 `Gm-Error-Code: 81002`

最合理判断：
- **同一类服务簇 / 同一套旧上游链路当前不可用**
- 更像遗留前端代码里留下的调用痕迹，而不是当前公网可正常使用的 active API

#### B. `/get_flash_detail`
特征：
- 与 `/get_flash_list` 在同一 host：`flash-api.jin10.com`
- list 可用，detail 不可用
- 错误码不同：`83011`

最合理判断：
- **detail route 单独异常 / 单独被下线 / 单独被迁走 / 单独需要另一层权限**
- 不是整个 `flash-api` 挂了

#### C. `/internal/a_share/page`、`/internal/event`、`/internal/holiday`
特征：
- 都是 `internal/*`
- 公网直测稳定 `502`
- 与公开可用的 `/get/data`、`/get/event`、`/page/holiday` 形成强对比

最合理判断：
- **名字就已经很像内部接口**
- 前端 bundle 里能看见，不代表公网链路对外开放
- 当前应直接视为**内部路由，不纳入 public-only**

---

### 6.7 这是不是“参数没用对”？

朕的判断：**大概率不是主因。**

原因：

1. `/classify` 连空参数都 502，说明不是某个业务参数校验失败后返回结构化报错
2. `/flash` 在带常规 headers、Origin、Referer、浏览器 cookie、credentials 后依旧 502
3. `/get_flash_detail` 即便用真实存在的 flash id，依然 502
4. 真正参数不对的场景，Jin10 另一批接口更常见的是：
   - `200 + message 提示`
   - 或 `200 + data=null/[]`
   而不是空 body 502

所以：

> **这些 502 更像服务侧 route/upstream 级失败，而不是参数级失败。**

---

### 6.8 这是不是区域网络 / 境外网络问题？

目前**不能 100% 排除**，但朕判断这不是首要嫌疑。

原因：

- 同域体系下别的端点从当前环境可正常返回 200
- 浏览器真实页面态也一样 502
- 返回里带业务网关错误码而不是连接失败

如果后面要把这个疑点彻底清零，可以补做两类实验：

1. **中国大陆网络出口**再跑一遍同样脚本
2. **已登录 Jin10 会员账号**的浏览器上下文再跑一遍

但在当前证据下，它们更像“额外排除实验”，不是主结论所必须。

---

### 6.9 phase 1 的制度化结论

对 `public-only` 设计来说，这批 502 的含义已经足够明确：

- 不把它们当“也许再调调参数就能用”的灰区能力
- 直接定性为：
  - **当前公网不可用**
  - 或 **当前仅内部链路可用**
  - 或 **当前需要额外权限链但公开证据不足**

所以 phase 1 应继续排除：

- `/classify`
- `/flash`
- `/flash/hot`
- `/get_flash_detail`
- `/internal/a_share/page`
- `/internal/event`
- `/internal/holiday`

其中：
- `/get_flash_list_by_date` 不属于 502 类，而属于**明确会员门槛**

---

## 7. 最终一句话

> **今天这轮实测之后，Jin10 的 public-only 方案已经可以收口到：`flash feed + data/event + holiday page + xnews + 三个 helper endpoints`；其余带不确定性的路线，要么 502 且带网关错误码、明显是服务端侧不可用，要么会员专享，要么只有空壳元数据，不再进 phase 1 正式基线。**
