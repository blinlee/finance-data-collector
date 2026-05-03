# 飞书多维表格 frozen stack / frozen route 审计（2026-04-24）

- 项目：`finance-data-collector`
- 对象：飞书多维表格 `02_字段明细`
- app_token：`RMdsbO8idap0zisKvt7cJNbonee`
- table_id：`tblEupEWnnL8yEe3`
- 审计范围：**只审** `最终冻结技术栈` 与 `最终冻结方法/函数/路由`
- 审计原则：优先依据 v2 设计/contract、字段能力审计文档、provider/API 文档；尽量不做本地实跑，避免 rate limit

---

## 1. 参考依据

### 项目文档
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
- `docs/local-artifact-field-reference.zh-CN.md`
- `docs/local-artifact-field-capability-audit.zh-CN.md`

### 最小化存在性核验（仅函数存在，不做网络抓取）
已确认以下函数存在：
- `stock_individual_spot_xq`
- `stock_profile_cninfo`
- `stock_gpzy_individual_pledge_ratio_detail_em`
- `stock_main_stock_holder`
- `stock_individual_fund_flow`
- `stock_hot_search_baidu`
- `futures_global_spot_em`
- `futures_global_hist_em`

---

## 2. 总判词

本轮不是实现审计，而是**表内 frozen 口径审计**。
核心结论：

1. **D16 最脏**：不是方法大面积错误，而是整维度 frozen stack 标签存在系统性漂移。
2. **D6 存在真 wrong**：若“最终冻结方法/函数/路由”列里写的是“尚未收口说明”，则不能算 frozen route。
3. **D7 存在信息陈旧型 wrong**：已有主路由，却仍写成“未命中/待补证”。
4. **D17 结构性风险最高**：`commodities[]` / `etf_flows[]` 存在重复路径建模，字段路径不能唯一决定实现。
5. **D3 / D5 有局部 drift**：stack 与 route 事实不一致，或把 backup 写成了 primary。

最脏维度排序：
1. D16
2. D6
3. D7
4. D17
5. D3

---

## 3. 错误 / 漂移清单

### 3.1 明确 wrong

| 维度 | 字段路径 | record_id | 当前最终冻结技术栈 | 当前最终冻结方法/函数/路由 | 问题 | 建议 |
|---|---|---|---|---|---|---|
| D6 | `major_order_flow.buy_large_order` | `recvhwOgHUcmeQ` | `akshare` | `当前无稳定 API 直出；若保留需由资金流净额/净占比做本地反推或补证` | 不是 frozen route，而是未收口说明 | 改成真实可执行链，或降级/删除 |
| D6 | `major_order_flow.sell_large_order` | `recvhwOgHUECu3` | `akshare` | 同上 | 同上 | 同上 |
| D6 | `major_order_flow.buy_ratio_pct` | `recvhwOgHUD95C` | `akshare` | `当前无稳定 API 直出；若保留需由净额/净占比做本地规则估算或补证` | 同上 | 同上 |
| D6 | `major_order_flow.sell_ratio_pct` | `recvhwOgHU4im0` | `akshare` | 同上 | 同上 | 同上 |
| D7 | `pledge.pledged_share_pct_of_holder` | `recvhwP3FSAFt4` | `akshare` | `当前补证未命中稳定字段；若保留需继续补证或本地解释` | 已有可承接主路由，表述陈旧错误 | 改回 `stock_gpzy_individual_pledge_ratio_detail_em(symbol)` / 同类主路由 |
| D7 | `seat_or_structure_meta.top10_shareholders[].holding_pct` | `recvhwP3FSFK7a` | `akshare` | `当前补证未命中稳定 holding_pct 字段；若保留需继续补证或本地解析` | 已有可承接主路由，表述陈旧错误 | 改回 `stock_main_stock_holder(stock)` |
| D8 | `heat_rank.board_heat_rank` | `recvhwP3FSuUhM` | `mx-data` | `当前补证可用 mx-data /api/claw/query（板块热度）；akshare 主腿未见稳定直表` | 把 backup / 补证链写成 frozen main | 回到最新冻结口径，不应把 `mx-data` 写成 final frozen stack |

### 3.2 明确 drift

| 维度 | 字段路径 | record_id | 当前最终冻结技术栈 | 当前最终冻结方法/函数/路由 | 问题 | 建议 |
|---|---|---|---|---|---|---|
| D3 | `issuer_profile.employee_count` | `recvhwMb03aV5w` | `akshare` | `当前补证可用 mx-data /api/claw/query（S1 命中 员工总数）；akshare 主腿未见稳定直出` | stack 写 akshare，但 route 实际承认 mx-data | 统一 stack-route 口径，二选一收口 |
| D3 | `reporting_meta.audited` | `recvhwMb037knu` | `akshare` | `mx-data /api/claw/query（S1 命中 审计意见类别）→ 本地映射为 audited` | stack-route mismatch | 改成真实 stack，或补 akshare 主链 |
| D5 | `industry.industry_code` | `recvhwOgHUfopn` | `akshare` | `当前补证可用 get_industry_sw(stock_code).sw_code；akshare 主腿未见稳定 industry_code 单列` | 当前写法把 backup 写得像 primary，并否定了 akshare semantic_yes 主腿 | 改写为 akshare 语义承接链，backup 单独标注 |
| D16 | 全维度 23 行 | 见飞书表 | `Jin10 public-only + web/media` | 各行不同 | frozen stack 标签整体过期；最新冻结口径应统一为 `Jin10 public-only + multi-search` | 整维度统一改标签 |

---

## 4. 需人工再核的 unverifiable 清单

| 维度 | 字段路径 | record_id | 当前最终冻结技术栈 | 当前最终冻结方法/函数/路由 | 原因 | 建议 |
|---|---|---|---|---|---|---|
| D7 | `margin.short_sell_amount` | `recvhwP3FSa2xe` | `akshare` | `当前主/次选都未见稳定金额直出；常见仅有融券卖出量，若保留需本地换算或补证` | 目前看到的是“量”，没看到稳定“金额”主路由 | 要么写死换算链，要么降级/移除 |
| D3 | `issuer_profile.province` | `recvhwMb03qT85` | `akshare` | `stock_profile_cninfo(symbol) 的注册地址/办公地址整串 + 本地地址解析（当前补证可用 mx-data /api/claw/query）` | 依赖本地地址解析，规则不够硬 | 若保留 frozen，应补清楚解析规则 |
| D3 | `issuer_profile.city` | `recvhwMb03tPn6` | `akshare` | 同上 | 同上 | 同上 |

---

## 5. D17 的结构性风险（高优先）

### 5.1 `commodities[]` 重复路径建模
当前存在同一 `字段路径` 重复多条，但方法分别对应：
- WTI
- Brent
- Gold
- Silver

典型重复路径：
- `commodities[].symbol`
- `commodities[].last`
- `commodities[].change_pct`
- `commodities[].change_20d_pct`

问题：字段路径本身不再唯一决定实现；必须依赖隐含实体语义。

### 5.2 `etf_flows[]` 重复路径建模
同一路径分别对应：
- GLD (`attr_id=1`)
- SLV (`attr_id=2`)

典型重复路径：
- `etf_flows[].symbol`
- `etf_flows[].change_1d`
- `etf_flows[].change_5d`
- `etf_flows[].latest_value`

问题：同一路径被两套 route 硬编码分流，后续审计、自动校验、实现映射都容易串口径。

### 5.3 建议
后续二选一：
1. 增加 `entity_key`（如 `WTI/Brent/Gold/Silver/GLD/SLV`）
2. 或把路径拆成显式子路径

---

## 6. 当前最值得优先修的顺序

1. **D16**：整维度统一 frozen stack 标签
2. **D6**：四行改成真实可执行 route 或删除
3. **D7**：两行纠正回已存在主路由
4. **D17**：处理重复路径建模
5. **D3**：弱字段做去留裁决

---

## 7. 备注

本报告记录的是 2026-04-24 这轮“飞书 frozen stack / frozen route 审计”的阶段结论，目的是：
- 防止后续继续把 drift / wrong 当成已收口
- 给后续改飞书表时提供明确的 patch 起点
- 保留一份不依赖聊天上下文的本地审计资产
