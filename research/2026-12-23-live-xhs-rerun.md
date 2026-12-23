# 商业机会发现引擎（ODE）首次试跑报告 · xhs-default

- run_id: `live-xhs-20261223`
- 生成时间: 2026-12-23T16:00:20+00:00
- 当前阶段: `DECIDE`（init → discover → cluster → validate → review → DECIDE）
- 报告哈希: `a5122b467ba48c7844200cab36d419fa9d5a82a184bcc429a49f3733b3fa0159`
- 报告哈希口径: 将本行报告哈希替换为 `(pending)` 后，对整份 Markdown 取 SHA-256
- 真实数据 / mock / BLOCKED 边界: 真实=62 条，mock=0 条，BLOCKED 任务=0 个

## 一、执行摘要

- 本轮共 4 个候选方向、48 个任务、48 个已入库结果、62 条证据、84 条决策记录、0 条人工审批。
- 决策汇总: INSUFFICIENT_EVIDENCE=4
- 关键结论：本轮仅使用 2026-12-23 通过 ego-browser 登录态实时采集的小红书搜索结果；未混入历史快照、历史报告或 mock 数据。
- 重要限制：本轮只采集搜索结果，未采集评论、商家后台、订单、佣金账单或竞品价格页；Orca/Harness 执行接口仍标记 **BLOCKED**。

## 二、采样方法与限制

### 2.1 导入的真实数据源

| 来源 | 状态 | SHA-256 | 大小 | 采集时间 | 归一化统计 |
|---|---|---|---:|---|---|
| xhs_live_search_20261223 (xiaohongshu_search) | archived | `1bbe8cbc1991c2b4` | 46271 | 2026-12-23T22:59:50+07:00 | keywords=9; cards=179; unique_note_ids=162; unique_authors=0 |

### 2.2 已知偏差与限制

- live data was collected through the logged-in ego-browser before this offline engine run; the engine itself performed no additional network request
- published_at often missing or only month-day in raw snapshots
- comment authors unavailable; independent author counts are lower bounds
- 本轮保存的搜索 JSON 已剥离 URL 查询参数；未写入 xsec_token、Cookie 或凭据
- 本轮仅包含实时小红书搜索结果：9 组关键词、179 张搜索卡片、162 个去重笔记 ID；未采集评论，作者字段未从搜索 DOM 可靠提取。
- 页面查询参数已在保存前剥离；没有将 Cookie、登录凭据或 xsec_token 写入报告。

### 2.3 原始归档与只读保证

- 归档目录: `live-xhs-20261223/raw/`，本轮实时搜索 JSON 只读归档并记录 SHA-256；未导入历史报告或 r3 artifacts。

## 三、真实 / mock / BLOCKED 边界

| 组件 | 真实状态 | 说明 |
|---|---|---|
| 本地数据导入 | 真实（登录态实时采集快照） | 读取本轮 ego-browser 采集的 9 组小红书搜索结果，计算 SHA-256、记录采集时间、归一化去重 |
| 数据适配器 `data` | 真实（离线分析已采集快照） | 对本轮实时搜索快照做关键词分析和证据登记；试跑本身不再次发起网络请求、不调用生产 API |
| Orca adapter | 真实探针 / 执行 BLOCKED | 只读探测 `orca --version` 与 `orca orchestration --help`；不虚构 worker 调度回调 |
| Harness adapter | BLOCKED | 未确认执行协议/回调/会话恢复接口，未启动子进程 |
| mock adapter | MOCK | 确定性离线模拟，所有 mock 证据 `mock=true`、`source_type=mock`，不计入真实证据结论 |
| 外部写入（发帖/评论/私信/交易/立项） | 未实现（禁止） | 仅读、离线、审批门控 |

- **orca** probe: available=True, version=1.4.320, commands=['send'], dispatch=False, callback_verified=False, session_resume_verified=False
- **harness** probe: available=False, version=None, commands=None, dispatch=None, callback_verified=None, session_resume_verified=None

## 四、主控动态反馈与可追溯闭环

主控在每批结果入库后重新评估证据缺口与门控，而不是一次性派发全部任务。以下为持久化事件轨迹：

| 时间 | 事件 | 候选 | 触发任务 | 新任务/说明 |
|---|---|---|---|---|
| 2026-12-23T16:00:20 | task_enqueued | C1 | - | task_5b4d6a977c47 [collector] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C1 | - | task_22dd4165e9d9 [market_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C1 | - | task_7d0541276a4a [technical_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C2 | - | task_e02344dd5f41 [collector] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C2 | - | task_41acca82efce [market_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C2 | - | task_49b5c7cadbe3 [technical_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C3 | - | task_90602def462e [collector] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C3 | - | task_ef2778f845ea [market_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C3 | - | task_b1542eff6df6 [technical_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C4 | - | task_dc8062217507 [collector] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C4 | - | task_eaf221f09e2e [market_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_enqueued | C4 | - | task_47ea4f745e2f [technical_researcher] initial_validation |
| 2026-12-23T16:00:20 | task_dispatched | C1 | - | task_5b4d6a977c47 via data |
| 2026-12-23T16:00:21 | result_ingested | C1 | - | task_5b4d6a977c47 status=SUCCESS new_evidence=23 duplicates=0 |
| 2026-12-23T16:00:21 | feedback_task | C1 | task_5b4d6a977c47 | task_3791db114754 [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 23 |
| 2026-12-23T16:00:21 | feedback_task | C1 | task_22dd4165e9d9 | task_2d58020c9a21 [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C1 | task_7d0541276a4a | task_dd174b7e4191 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C1 | - | task_22dd4165e9d9 via data |
| 2026-12-23T16:00:21 | result_ingested | C1 | - | task_22dd4165e9d9 status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | feedback_task | C1 | task_3791db114754 | task_df4d6068664e [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 23 |
| 2026-12-23T16:00:21 | feedback_task | C1 | task_2d58020c9a21 | task_919df0cc89ac [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C1 | task_dd174b7e4191 | task_9b6fa9c19b50 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C1 | - | task_7d0541276a4a via data |
| 2026-12-23T16:00:21 | result_ingested | C1 | - | task_7d0541276a4a status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T16:00:21 | no_progress_pause | C1 | - |  |
| 2026-12-23T16:00:21 | task_dispatched | C2 | - | task_e02344dd5f41 via data |
| 2026-12-23T16:00:21 | result_ingested | C2 | - | task_e02344dd5f41 status=SUCCESS new_evidence=16 duplicates=0 |
| 2026-12-23T16:00:21 | feedback_task | C2 | task_e02344dd5f41 | task_8b924983c188 [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 16 |
| 2026-12-23T16:00:21 | feedback_task | C2 | task_41acca82efce | task_771a8ee16cac [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C2 | task_49b5c7cadbe3 | task_fdddb60c885e [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C2 | - | task_41acca82efce via data |
| 2026-12-23T16:00:21 | result_ingested | C2 | - | task_41acca82efce status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | feedback_task | C2 | task_8b924983c188 | task_e67fcd5f1ccc [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 16 |
| 2026-12-23T16:00:21 | feedback_task | C2 | task_771a8ee16cac | task_1f8b3511301e [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C2 | task_fdddb60c885e | task_cdfb730af521 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C2 | - | task_49b5c7cadbe3 via data |
| 2026-12-23T16:00:21 | result_ingested | C2 | - | task_49b5c7cadbe3 status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | no_feedback_tasks | C2 | - |  |
| 2026-12-23T16:00:21 | no_progress_pause | C2 | - |  |
| 2026-12-23T16:00:21 | task_dispatched | C3 | - | task_90602def462e via data |
| 2026-12-23T16:00:21 | result_ingested | C3 | - | task_90602def462e status=SUCCESS new_evidence=16 duplicates=0 |
| 2026-12-23T16:00:21 | feedback_task | C3 | task_90602def462e | task_4bb4ea018c5a [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 16 |
| 2026-12-23T16:00:21 | feedback_task | C3 | task_ef2778f845ea | task_9911c67fefc9 [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C3 | task_b1542eff6df6 | task_f796a2a8ea67 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C3 | - | task_ef2778f845ea via data |
| 2026-12-23T16:00:21 | result_ingested | C3 | - | task_ef2778f845ea status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | feedback_task | C3 | task_4bb4ea018c5a | task_74638c3f7e44 [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 16 |
| 2026-12-23T16:00:21 | feedback_task | C3 | task_9911c67fefc9 | task_bae5aa8c89bf [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C3 | task_f796a2a8ea67 | task_e96d6aff5112 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C3 | - | task_b1542eff6df6 via data |
| 2026-12-23T16:00:21 | result_ingested | C3 | - | task_b1542eff6df6 status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | no_feedback_tasks | C3 | - |  |
| 2026-12-23T16:00:21 | no_progress_pause | C3 | - |  |
| 2026-12-23T16:00:21 | task_dispatched | C4 | - | task_dc8062217507 via data |
| 2026-12-23T16:00:21 | result_ingested | C4 | - | task_dc8062217507 status=SUCCESS new_evidence=3 duplicates=4 |
| 2026-12-23T16:00:21 | feedback_task | C4 | task_dc8062217507 | task_20f1b8ebcb01 [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 7 |
| 2026-12-23T16:00:21 | feedback_task | C4 | task_eaf221f09e2e | task_b0b96b80a01f [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C4 | task_47ea4f745e2f | task_8ec526fe31b4 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C4 | - | task_eaf221f09e2e via data |
| 2026-12-23T16:00:21 | result_ingested | C4 | - | task_eaf221f09e2e status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | feedback_task | C4 | task_20f1b8ebcb01 | task_b85a59b6d9e5 [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 7 |
| 2026-12-23T16:00:21 | feedback_task | C4 | task_b0b96b80a01f | task_3ef2cd837ba6 [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T16:00:21 | feedback_task | C4 | task_8ec526fe31b4 | task_73c0bb911654 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T16:00:21 | task_dispatched | C4 | - | task_47ea4f745e2f via data |
| 2026-12-23T16:00:21 | result_ingested | C4 | - | task_47ea4f745e2f status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | no_feedback_tasks | C4 | - |  |
| 2026-12-23T16:00:21 | no_progress_pause | C4 | - |  |
| 2026-12-23T16:00:21 | task_dispatched | C1 | - | task_3791db114754 via data |
| 2026-12-23T16:00:21 | result_ingested | C1 | - | task_3791db114754 status=SUCCESS new_evidence=0 duplicates=23 |
| 2026-12-23T16:00:21 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T16:00:21 | no_progress_pause | C1 | - |  |
| 2026-12-23T16:00:21 | task_dispatched | C1 | - | task_2d58020c9a21 via data |
| 2026-12-23T16:00:21 | result_ingested | C1 | - | task_2d58020c9a21 status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T16:00:21 | no_progress_pause | C1 | - |  |
| 2026-12-23T16:00:21 | task_dispatched | C1 | - | task_dd174b7e4191 via data |
| 2026-12-23T16:00:21 | result_ingested | C1 | - | task_dd174b7e4191 status=PARTIAL new_evidence=0 duplicates=0 |
| 2026-12-23T16:00:21 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T16:00:21 | no_progress_pause | C1 | - |  |

- 由前序结果/评审触发的追加任务数: **32**
  - `task_3791db114754` [collector] candidate=C1 parent=task_5b4d6a977c47 attempt=1
  - `task_2d58020c9a21` [market_researcher] candidate=C1 parent=task_22dd4165e9d9 attempt=1
  - `task_dd174b7e4191` [technical_researcher] candidate=C1 parent=task_7d0541276a4a attempt=1
  - `task_df4d6068664e` [collector] candidate=C1 parent=task_3791db114754 attempt=1
  - `task_919df0cc89ac` [market_researcher] candidate=C1 parent=task_2d58020c9a21 attempt=1
  - `task_9b6fa9c19b50` [technical_researcher] candidate=C1 parent=task_dd174b7e4191 attempt=1
  - `task_8b924983c188` [collector] candidate=C2 parent=task_e02344dd5f41 attempt=1
  - `task_771a8ee16cac` [market_researcher] candidate=C2 parent=task_41acca82efce attempt=1
  - `task_fdddb60c885e` [technical_researcher] candidate=C2 parent=task_49b5c7cadbe3 attempt=1
  - `task_e67fcd5f1ccc` [collector] candidate=C2 parent=task_8b924983c188 attempt=1
  - `task_1f8b3511301e` [market_researcher] candidate=C2 parent=task_771a8ee16cac attempt=1
  - `task_cdfb730af521` [technical_researcher] candidate=C2 parent=task_fdddb60c885e attempt=1
  - `task_4bb4ea018c5a` [collector] candidate=C3 parent=task_90602def462e attempt=1
  - `task_9911c67fefc9` [market_researcher] candidate=C3 parent=task_ef2778f845ea attempt=1
  - `task_f796a2a8ea67` [technical_researcher] candidate=C3 parent=task_b1542eff6df6 attempt=1
  - `task_74638c3f7e44` [collector] candidate=C3 parent=task_4bb4ea018c5a attempt=1
  - `task_bae5aa8c89bf` [market_researcher] candidate=C3 parent=task_9911c67fefc9 attempt=1
  - `task_e96d6aff5112` [technical_researcher] candidate=C3 parent=task_f796a2a8ea67 attempt=1
  - `task_20f1b8ebcb01` [collector] candidate=C4 parent=task_dc8062217507 attempt=1
  - `task_b0b96b80a01f` [market_researcher] candidate=C4 parent=task_eaf221f09e2e attempt=1

## 五、候选排名

| 排名 | 候选 | 标题 | 状态 | 推荐 | 总分 | 覆盖率 | 可能分数区间 | 硬门控 |
|---:|---|---|---|---|---:|---:|---|---|
| 1 | C1 | 关键词与搜索流量诊断 | DECIDED | INSUFFICIENT_EVIDENCE | 20.0 | 20% | 20.0–100.0 | none |
| 2 | C2 | 带货佣金与收益诊断 | DECIDED | INSUFFICIENT_EVIDENCE | 20.0 | 20% | 20.0–100.0 | none |
| 3 | C3 | 店铺履约与售后助手 | DECIDED | INSUFFICIENT_EVIDENCE | 20.0 | 20% | 20.0–100.0 | none |
| 4 | C4 | 账号综合诊断（备选） | DECIDED | INSUFFICIENT_EVIDENCE | 15.2 | 20% | 15.2–95.2 | none |

## 六、逐候选分析

### C1 · 关键词与搜索流量诊断

- 问题定义：用户选了很多关键词但只有少数词有搜索消耗/曝光，不知道如何诊断关键词布局与搜索流量来源。
- 关键词：关键词, 搜索流量, 搜索词, 聚光
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：20.0 / 100（覆盖率 20%，可能区间 20.0–100.0，已知维度折算 100.0）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | FAIL | 去重问题 23/5，来源组 1/2（xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 0，反证 1，缺口 ['existing_paid_products_and_alternatives_not_investigated', 'direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | UNKNOWN | 技术证据 0，硬阻断=False  |
| G4_economics | UNKNOWN | 经济性证据 0，缺口 ['no_pricing_or_cost_evidence'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidenc |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_report_generated_yet'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 5.0 | 23 distinct problems across 1 independent source groups |
| 付费证据 | 25 | UNKNOWN | no paid or pricing evidence |
| 技术可行性 | 20 | UNKNOWN | no technical/data-availability evidence |
| 竞争差异化 | 15 | UNKNOWN | no competitor evidence |
| 持续使用 | 10 | UNKNOWN | no retention evidence |
| 单位经济性 | 10 | UNKNOWN | no documented unit economics |

**用户问题（真实快照证据）**
- [NONE] 用好长尾关键词\|解锁小红书持续搜索流量 用好长尾关键词\|解锁小红书持续搜索流量 — `ev_9cb8ab0a345420` (xiaohongshu_note)
- [NONE] 做小红书必存!120个爆款关键词 做小红书必存!120个爆款关键词 — `ev_13b92a15969ee0` (xiaohongshu_note)
- [D] 小红书关键词写进去了,为什么还是搜不到? 小红书关键词写进去了,为什么还是搜不到? — `ev_9bdb2a04d0bb88` (xiaohongshu_note)
- [NONE] 小红书笔记埋关键词打法要失效了?? 小红书笔记埋关键词打法要失效了?? — `ev_c3d190c62a35d2` (xiaohongshu_note)
- [NONE] 盘活搜索流量 比日更重要100倍!! 盘活搜索流量 比日更重要100倍!! — `ev_bd95c841e3cad3` (xiaohongshu_note)
- [NONE] 起号不靠日更,而是做搜索流量❗️ 起号不靠日更,而是做搜索流量❗️ — `ev_0549e7a98e638b` (xiaohongshu_note)
- [NONE] 2026下半年想快速起号,就是布局搜索关键词 2026下半年想快速起号,就是布局搜索关键词 — `ev_ece93642a54a42` (xiaohongshu_note)
- [NONE] 怎么用搜索词去做长尾词流量 怎么用搜索词去做长尾词流量 — `ev_d848271ab37862` (xiaohongshu_note)
- … 另有 15 条，见证据索引

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 无市场/竞品证据记录。

**技术可行性与数据边界**
- 无技术边界证据记录（UNKNOWN）。

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- [AUTOMATED REVIEW CHECKLIST] C1: only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidence archived; secondary report content is not ind — `ev_dac97f8207aaee`
- 决策理由：G1 demand not met ({'distinct_problems': 23, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']})
- 未闭合门控：G1_demand
- 未闭合门控：G2_commercial
- 未闭合门控：G3_technical
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T16:00:21` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 2 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 3 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 23, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 23, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 23, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` EVIDENCE VALIDATING→DECIDED: G1 demand not met ({'distinct_problems': 23, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_gr \| gap: G1_demand; G2_commercial; G3_technical; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision

### C2 · 带货佣金与收益诊断

- 问题定义：有播放/订单但看不懂佣金、双佣金、定向链接、合作码、提现延迟和跨系统归因口径。
- 关键词：佣金, 带货, 收益, 结算, 提现, 买手
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：20.0 / 100（覆盖率 20%，可能区间 20.0–100.0，已知维度折算 100.0）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | FAIL | 去重问题 16/5，来源组 1/2（xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 0，反证 1，缺口 ['existing_paid_products_and_alternatives_not_investigated', 'direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | UNKNOWN | 技术证据 0，硬阻断=False  |
| G4_economics | UNKNOWN | 经济性证据 0，缺口 ['no_pricing_or_cost_evidence'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidenc |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_report_generated_yet'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 5.0 | 16 distinct problems across 1 independent source groups |
| 付费证据 | 25 | UNKNOWN | no paid or pricing evidence |
| 技术可行性 | 20 | UNKNOWN | no technical/data-availability evidence |
| 竞争差异化 | 15 | UNKNOWN | no competitor evidence |
| 持续使用 | 10 | UNKNOWN | no retention evidence |
| 单位经济性 | 10 | UNKNOWN | no documented unit economics |

**用户问题（真实快照证据）**
- [NONE] 小红书怎么带货赚佣金 小红书怎么带货赚佣金 — `ev_759838c0a4ce35` (xiaohongshu_note)
- [NONE] 小红书最简单的笔记带货变现方式,建议收藏 小红书最简单的笔记带货变现方式,建议收藏 — `ev_e1514eb10bdb25` (xiaohongshu_note)
- [D] 不会还有人不知道小红书带货链接怎么挂吧? 不会还有人不知道小红书带货链接怎么挂吧? — `ev_0206e5cac16acd` (xiaohongshu_note)
- [NONE] 小红书橱窗带货赚佣金方法 小红书橱窗带货赚佣金方法 — `ev_412252470db7fe` (xiaohongshu_note)
- [NONE] 小红书带货赚佣金介绍 小红书带货赚佣金介绍 — `ev_d17bbc76ab8cfe` (xiaohongshu_note)
- [NONE] 恭喜我!起号成功✌20粉接买手合作 恭喜我!起号成功✌20粉接买手合作 — `ev_cbf5c13bff08b3` (xiaohongshu_note)
- [NONE] 新人做带货 新人做带货 — `ev_5cef8bc6690b2f` (xiaohongshu_note)
- [NONE] 小红书带货变现其实很简单,建议收藏 小红书带货变现其实很简单,建议收藏 — `ev_d500b7545e0d75` (xiaohongshu_note)
- … 另有 8 条，见证据索引

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 无市场/竞品证据记录。

**技术可行性与数据边界**
- 无技术边界证据记录（UNKNOWN）。

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- [AUTOMATED REVIEW CHECKLIST] C2: only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidence archived; secondary report content is not ind — `ev_f4fec34de602fc`
- 决策理由：G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']})
- 未闭合门控：G1_demand
- 未闭合门控：G2_commercial
- 未闭合门控：G3_technical
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T16:00:21` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 2 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 3 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` EVIDENCE VALIDATING→DECIDED: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_gr \| gap: G1_demand; G2_commercial; G3_technical; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision

### C3 · 店铺履约与售后助手

- 问题定义：商家面对恶意退款、发货责任、退货举证和客服外包质量，缺少可负担的售后防损工具/服务。
- 关键词：发货, 售后, 退款, 履约, 退货
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：20.0 / 100（覆盖率 20%，可能区间 20.0–100.0，已知维度折算 100.0）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | FAIL | 去重问题 16/5，来源组 1/2（xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 0，反证 1，缺口 ['existing_paid_products_and_alternatives_not_investigated', 'direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | UNKNOWN | 技术证据 0，硬阻断=False  |
| G4_economics | UNKNOWN | 经济性证据 0，缺口 ['no_pricing_or_cost_evidence'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidenc |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_report_generated_yet'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 5.0 | 16 distinct problems across 1 independent source groups |
| 付费证据 | 25 | UNKNOWN | no paid or pricing evidence |
| 技术可行性 | 20 | UNKNOWN | no technical/data-availability evidence |
| 竞争差异化 | 15 | UNKNOWN | no competitor evidence |
| 持续使用 | 10 | UNKNOWN | no retention evidence |
| 单位经济性 | 10 | UNKNOWN | no documented unit economics |

**用户问题（真实快照证据）**
- [NONE] 小红书店铺必开,四个售后策略 小红书店铺必开,四个售后策略 — `ev_c717523832aefb` (xiaohongshu_note)
- [NONE] D发店铺的售后问题怎么处理?上实操! D发店铺的售后问题怎么处理?上实操! — `ev_46eab849e79540` (xiaohongshu_note)
- [NONE] 教你红薯店铺发货售后全流程,轻松解决退单 教你红薯店铺发货售后全流程,轻松解决退单 — `ev_bceecb4d12914b` (xiaohongshu_note)
- [NONE] 一条视频教会你如何解决售后! 一条视频教会你如何解决售后! — `ev_76a7a448adebef` (xiaohongshu_note)
- [NONE] 救命!已发货仅退款我终于不慌了! 救命!已发货仅退款我终于不慌了! — `ev_ab451d1db7f21b` (xiaohongshu_note)
- [NONE] 很多宝子都在问的售后流程来了!?️超级详细 很多宝子都在问的售后流程来了!?️超级详细 — `ev_500b6aeebef234` (xiaohongshu_note)
- [NONE] 小红书店铺出单后的手把手发货教程! 小红书店铺出单后的手把手发货教程! — `ev_5c28cfae5a780d` (xiaohongshu_note)
- [NONE] 小红书店铺 4 个必开售后设置 小红书店铺 4 个必开售后设置 — `ev_9265cc03c79522` (xiaohongshu_note)
- … 另有 8 条，见证据索引

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 无市场/竞品证据记录。

**技术可行性与数据边界**
- 无技术边界证据记录（UNKNOWN）。

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- [AUTOMATED REVIEW CHECKLIST] C3: only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidence archived; secondary report content is not ind — `ev_fcec7c84d78fd4`
- 决策理由：G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']})
- 未闭合门控：G1_demand
- 未闭合门控：G2_commercial
- 未闭合门控：G3_technical
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T16:00:21` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 2 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 3 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` EVIDENCE VALIDATING→DECIDED: G1 demand not met ({'distinct_problems': 16, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_gr \| gap: G1_demand; G2_commercial; G3_technical; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision

### C4 · 账号综合诊断（备选）

- 问题定义：新号起号难、曝光低、怀疑限流，不清楚该改内容还是弃号，需要账号级诊断与调整方案。
- 关键词：限流, 没流量, 没人看, 起号, 小眼睛, 不涨粉, 曝光
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：15.2 / 100（覆盖率 20%，可能区间 15.2–95.2，已知维度折算 76.0）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | FAIL | 去重问题 7/5，来源组 1/2（xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 0，反证 1，缺口 ['existing_paid_products_and_alternatives_not_investigated', 'direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | UNKNOWN | 技术证据 0，硬阻断=False  |
| G4_economics | UNKNOWN | 经济性证据 0，缺口 ['no_pricing_or_cost_evidence'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidenc |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_report_generated_yet'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 3.8 | 7 distinct problems across 1 independent source groups |
| 付费证据 | 25 | UNKNOWN | no paid or pricing evidence |
| 技术可行性 | 20 | UNKNOWN | no technical/data-availability evidence |
| 竞争差异化 | 15 | UNKNOWN | no competitor evidence |
| 持续使用 | 10 | UNKNOWN | no retention evidence |
| 单位经济性 | 10 | UNKNOWN | no documented unit economics |

**用户问题（真实快照证据）**
- [NONE] 起号不靠日更,而是做搜索流量❗️ 起号不靠日更,而是做搜索流量❗️ — `ev_0549e7a98e638b` (xiaohongshu_note)
- [NONE] 2026下半年想快速起号,就是布局搜索关键词 2026下半年想快速起号,就是布局搜索关键词 — `ev_ece93642a54a42` (xiaohongshu_note)
- [NONE] 100万成年人偷偷搜索的关键词曝光 100万成年人偷偷搜索的关键词曝光 — `ev_3ac769b9a70230` (xiaohongshu_note)
- [NONE] 恭喜我!起号成功✌20粉接买手合作 恭喜我!起号成功✌20粉接买手合作 — `ev_cbf5c13bff08b3` (xiaohongshu_note)
- [NONE] 你的笔记少了"热搜词",难怪小眼睛差😭 你的笔记少了"热搜词",难怪小眼睛差😭 — `ev_69ae6a1876f3f1` (xiaohongshu_note)
- [NONE] 小眼睛低于100,是因为你发完笔记直接走了 小眼睛低于100,是因为你发完笔记直接走了 — `ev_700d633a8dd550` (xiaohongshu_note)
- [NONE] 小红书持续整治恶意起号行为的治理公告 小红书持续整治恶意起号行为的治理公告 — `ev_0a609c6ef8dc06` (xiaohongshu_note)

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 无市场/竞品证据记录。

**技术可行性与数据边界**
- 无技术边界证据记录（UNKNOWN）。

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- [AUTOMATED REVIEW CHECKLIST] C4: only 0 A/B paid signals (<2 required by G2); no market/pricing evidence archived; no technical/data-availability evidence archived; secondary report content is not ind — `ev_73ca44f6175704`
- 决策理由：G1 demand not met ({'distinct_problems': 7, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']})
- 未闭合门控：G1_demand
- 未闭合门控：G2_commercial
- 未闭合门控：G3_technical
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T16:00:22` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 2 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` CHALLENGE VALIDATING→VALIDATING: independent reviewer verdict CONDITIONAL; challenge round 3 \| gap: paid-demand evidence mapping / counterexamples \| expected: direct A/B mapping, counterexample sampling, platform risk assessment \| stop: challenge rounds <= 3 or veto upheld
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 7, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 7, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 7, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T16:00:22` EVIDENCE VALIDATING→DECIDED: G1 demand not met ({'distinct_problems': 7, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_gro \| gap: G1_demand; G2_commercial; G3_technical; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision

## 七、证据索引（按候选、按来源类型）

### 7.1 真实证据按来源类型统计

| 平台/来源类型 | 条数 |
|---|---:|
| other | 4 |
| xiaohongshu_note | 58 |

真实证据付费信号分级: D=5, NONE=57

### 7.2 证据明细（最多 200 条；完整数据见 state.sqlite）

| evidence_id | 候选 | 类型 | 平台 | 等级 | 独立性组 | 摘录 | 来源引用 |
|---|---|---|---|---|---|---|---|
| `ev_9cb8ab0a345420` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 用好长尾关键词\|解锁小红书持续搜索流量 用好长尾关键词\|解锁小红书持续搜索流量 | https://www.xiaohongshu.com/explore/6ab3a861000000001801ab91 |
| `ev_13b92a15969ee0` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 做小红书必存!120个爆款关键词 做小红书必存!120个爆款关键词 | https://www.xiaohongshu.com/explore/6ac99f160000000001008b54 |
| `ev_9bdb2a04d0bb88` | C1 | xiaohongshu_note | xiaohongshu | D | xiaohongshu | 小红书关键词写进去了,为什么还是搜不到? 小红书关键词写进去了,为什么还是搜不到? | https://www.xiaohongshu.com/explore/6acf7f80000000001b021b1c |
| `ev_c3d190c62a35d2` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书笔记埋关键词打法要失效了?? 小红书笔记埋关键词打法要失效了?? | https://www.xiaohongshu.com/explore/6a9d44430000000011033424 |
| `ev_bd95c841e3cad3` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 盘活搜索流量 比日更重要100倍!! 盘活搜索流量 比日更重要100倍!! | https://www.xiaohongshu.com/explore/6a26725800000000060301fa |
| `ev_0549e7a98e638b` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 起号不靠日更,而是做搜索流量❗️ 起号不靠日更,而是做搜索流量❗️ | https://www.xiaohongshu.com/explore/6b1fa44b000000000d031224 |
| `ev_ece93642a54a42` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 2026下半年想快速起号,就是布局搜索关键词 2026下半年想快速起号,就是布局搜索关键词 | https://www.xiaohongshu.com/explore/6ab0ca720000000035024b35 |
| `ev_d848271ab37862` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 怎么用搜索词去做长尾词流量 怎么用搜索词去做长尾词流量 | https://www.xiaohongshu.com/explore/6a3d024b000000001700be0b |
| `ev_3222018c427d74` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 笔记发半年还在涨粉?小红书搜索流量,90% 笔记发半年还在涨粉?小红书搜索流量,90% | https://www.xiaohongshu.com/explore/6b2b185a000000001100df64 |
| `ev_3ac769b9a70230` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 100万成年人偷偷搜索的关键词曝光 100万成年人偷偷搜索的关键词曝光 | https://www.xiaohongshu.com/explore/6a1d3de900000000070113eb |
| `ev_685d5bca019e01` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书关键词大赏 小红书关键词大赏 | https://www.xiaohongshu.com/explore/6ae5fc6c0000000010011e67 |
| `ev_0fb3fb73eb400b` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 650个爆款标题关键词 650个爆款标题关键词 | https://www.xiaohongshu.com/explore/697b1d96000000000a02978b |
| `ev_dbe31b3261ed50` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 500 个爆款关键词🔥内容直接抓住眼球! 500 个爆款关键词🔥内容直接抓住眼球! | https://www.xiaohongshu.com/explore/69c7878d000000001a02c023 |
| `ev_4741de8e6ffb6c` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 100个小红书爆款关键词,你都用对了吗? 100个小红书爆款关键词,你都用对了吗? | https://www.xiaohongshu.com/explore/6a5f47a0000000000f01c121 |
| `ev_bbccbb8b431d00` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书搜索排名上不去?关键词布局技巧 小红书搜索排名上不去?关键词布局技巧 | https://www.xiaohongshu.com/explore/6a9a8954000000002802ae27 |
| `ev_3a8c0459ae3e0a` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 如何让一篇笔记持续吃半年的搜索流量? 如何让一篇笔记持续吃半年的搜索流量? | https://www.xiaohongshu.com/explore/6b1d1c660000000006024a40 |
| `ev_bb0ca86c381b7c` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 「手搓」,小红书2026年度关键词 「手搓」,小红书2026年度关键词 | https://www.xiaohongshu.com/explore/6b22613f000000002501c4b7 |
| `ev_8c31035d0ad4e9` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | ✨小红书2026年度关键词!手搓! ✨小红书2026年度关键词!手搓! | https://www.xiaohongshu.com/explore/6b1a69c4000000000e0003f1 |
| `ev_95d0399702a49d` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书聚光投流的关键词怎么添加?选多少个 小红书聚光投流的关键词怎么添加?选多少个 | https://www.xiaohongshu.com/explore/6a0b3898000000003701df27 |
| `ev_9da40afc7e2646` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 新人博主\|关键词埋入后解锁长尾流量📈 新人博主\|关键词埋入后解锁长尾流量📈 | https://www.xiaohongshu.com/explore/6b1bf5410000000029012b1b |
| `ev_a96c9895babbef` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 🍠热点关键词怎么着? 🍠热点关键词怎么着? | https://www.xiaohongshu.com/explore/69e1f55400000000230149c0 |
| `ev_5b24e2aecd5ccc` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 可以告诉我中文的搜索关键词吗?🥺 可以告诉我中文的搜索关键词吗?🥺 | https://www.xiaohongshu.com/explore/6995d618000000000d009795 |
| `ev_b8dd5362a87ed7` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 保姆级!如何查找小红书热点关键词? 保姆级!如何查找小红书热点关键词? | https://www.xiaohongshu.com/explore/6a2144b50000000008000ce7 |
| `ev_759838c0a4ce35` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书怎么带货赚佣金 小红书怎么带货赚佣金 | https://www.xiaohongshu.com/explore/6a84402e00000000060059b8 |
| `ev_e1514eb10bdb25` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书最简单的笔记带货变现方式,建议收藏 小红书最简单的笔记带货变现方式,建议收藏 | https://www.xiaohongshu.com/explore/693934c6000000001f00e24d |
| `ev_0206e5cac16acd` | C2 | xiaohongshu_note | xiaohongshu | D | xiaohongshu | 不会还有人不知道小红书带货链接怎么挂吧? 不会还有人不知道小红书带货链接怎么挂吧? | https://www.xiaohongshu.com/explore/6b1a3523000000001300496e |
| `ev_412252470db7fe` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书橱窗带货赚佣金方法 小红书橱窗带货赚佣金方法 | https://www.xiaohongshu.com/explore/6b15b1ec00000000060243b4 |
| `ev_d17bbc76ab8cfe` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书带货赚佣金介绍 小红书带货赚佣金介绍 | https://www.xiaohongshu.com/explore/6b298435000000001201d08b |
| `ev_cbf5c13bff08b3` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 恭喜我!起号成功✌20粉接买手合作 恭喜我!起号成功✌20粉接买手合作 | https://www.xiaohongshu.com/explore/6accfaea000000001a029b64 |
| `ev_5cef8bc6690b2f` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 新人做带货 新人做带货 | https://www.xiaohongshu.com/explore/6ad8a772000000002403cbf9 |
| `ev_d500b7545e0d75` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书带货变现其实很简单,建议收藏 小红书带货变现其实很简单,建议收藏 | https://www.xiaohongshu.com/explore/686e3927000000002400e409 |
| `ev_f1d1f51d37a00f` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书最简单的笔记带货变现方式,建议收藏 小红书最简单的笔记带货变现方式,建议收藏 | https://www.xiaohongshu.com/explore/685a11880000000020019814 |
| `ev_b6389c4857cf6d` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 2025年新人做买手带货必看系列❗️ 2025年新人做买手带货必看系列❗️ | https://www.xiaohongshu.com/explore/68e895810000000007021ca8 |
| `ev_c93185238cc584` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 副业计划:0粉先开个买手橱窗 副业计划:0粉先开个买手橱窗 | https://www.xiaohongshu.com/explore/6b28b3e50000000029013ba7 |
| `ev_43319e8671eeda` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | pr干货\|新版🍠给达人设置定向佣金教程 pr干货\|新版🍠给达人设置定向佣金教程 | https://www.xiaohongshu.com/explore/68940d09000000000303302a |
| `ev_78ca6888e79d6f` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 短视频带货怎么选取佣金? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2 |
| `ev_e09a56a58f90f0` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 手把手小红书达人佣金设置分享 手把手小红书达人佣金设置分享 | https://www.xiaohongshu.com/explore/66df20e1000000002603ffd5 |
| `ev_469663af8e1078` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 还有人不知道小红书带货链接怎么挂? | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e |
| `ev_dbfb05bf47808c` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 买手避坑指南 / 新手电商实操 / 0粉开店经 买手避坑指南 / 新手电商实操 / 0粉开店经 | https://www.xiaohongshu.com/explore/6b182706000000001201dc1b |
| `ev_c717523832aefb` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书店铺必开,四个售后策略 小红书店铺必开,四个售后策略 | https://www.xiaohongshu.com/explore/6a6b1f2b000000003301f896 |
| `ev_46eab849e79540` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | D发店铺的售后问题怎么处理?上实操! D发店铺的售后问题怎么处理?上实操! | https://www.xiaohongshu.com/explore/6b192b10000000000401e1e4 |
| `ev_bceecb4d12914b` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 教你红薯店铺发货售后全流程,轻松解决退单 教你红薯店铺发货售后全流程,轻松解决退单 | https://www.xiaohongshu.com/explore/6ae852a10000000025012fa2 |
| `ev_76a7a448adebef` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 一条视频教会你如何解决售后! 一条视频教会你如何解决售后! | https://www.xiaohongshu.com/explore/6a533acb000000000f006345 |
| `ev_ab451d1db7f21b` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 救命!已发货仅退款我终于不慌了! 救命!已发货仅退款我终于不慌了! | https://www.xiaohongshu.com/explore/6a2468b6000000002202a747 |
| `ev_500b6aeebef234` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 很多宝子都在问的售后流程来了!?️超级详细 很多宝子都在问的售后流程来了!?️超级详细 | https://www.xiaohongshu.com/explore/69ba857c000000001a0232b0 |
| `ev_5c28cfae5a780d` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书店铺出单后的手把手发货教程! 小红书店铺出单后的手把手发货教程! | https://www.xiaohongshu.com/explore/6af6dda1000000002a01380a |
| `ev_9265cc03c79522` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书店铺 4 个必开售后设置 小红书店铺 4 个必开售后设置 | https://www.xiaohongshu.com/explore/69de0cf9000000001e00cbb9 |
| `ev_99015b75612cf1` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 一件D发怎么处理售后❓小白必看 一件D发怎么处理售后❓小白必看 | https://www.xiaohongshu.com/explore/69e4b8a000000000230168c4 |
| `ev_76b3bbcece8f54` | C3 | xiaohongshu_note | xiaohongshu | D | xiaohongshu | 小红书店铺遇到恶意退款怎么办? 小红书店铺遇到恶意退款怎么办? | https://www.xiaohongshu.com/explore/68f8e752000000000303a8a5 |
| `ev_564efe04bfa819` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书极速退款关闭攻略(适用于虚拟资料) 小红书极速退款关闭攻略(适用于虚拟资料) | https://www.xiaohongshu.com/explore/691bed5f000000000d00e5c5 |
| `ev_3966d39098b54f` | C3 | xiaohongshu_note | xiaohongshu | D | xiaohongshu | 小红书一件代发,遇到退货退款怎么办? 小红书一件代发,遇到退货退款怎么办? | https://www.xiaohongshu.com/explore/6925222a000000001e02141d |
| `ev_fadfbc4302a318` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 虚拟资料怎么对付仅退款? 虚拟资料怎么对付仅退款? | https://www.xiaohongshu.com/explore/6aec5c0a000000000e02df36 |
| `ev_bfe0fc10f27219` | C3 | xiaohongshu_note | xiaohongshu | D | xiaohongshu | 平台直接通过仅退款怎么办 平台直接通过仅退款怎么办 | https://www.xiaohongshu.com/explore/687b7a870000000010012210 |
| `ev_7815c9983309e9` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 仅退款申诉话术 仅退款申诉话术 | https://www.xiaohongshu.com/explore/6b136f8d000000001300432f |
| `ev_c163751246fe54` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 商品没问题却被判罚?这4种售后可以去申诉 商品没问题却被判罚?这4种售后可以去申诉 | https://www.xiaohongshu.com/explore/6ae70a3900000000260008fb |
| `ev_69ae6a1876f3f1` | C4 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 你的笔记少了"热搜词",难怪小眼睛差😭 你的笔记少了"热搜词",难怪小眼睛差😭 | https://www.xiaohongshu.com/explore/68ed140b0000000007037f8b |
| `ev_700d633a8dd550` | C4 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小眼睛低于100,是因为你发完笔记直接走了 小眼睛低于100,是因为你发完笔记直接走了 | https://www.xiaohongshu.com/explore/6b15689e000000000f0299b4 |
| `ev_0a609c6ef8dc06` | C4 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书持续整治恶意起号行为的治理公告 小红书持续整治恶意起号行为的治理公告 | https://www.xiaohongshu.com/explore/6b1fc2160000000013005739 |
| `ev_dac97f8207aaee` | C1 | other | review:live-xhs-20261223 | NONE | review:live-xhs-20261223 | [AUTOMATED REVIEW CHECKLIST] C1: only 0 A/B paid signals (<2 required by G2); no market/pricing evid | ode://run/live-xhs-20261223/review/C1 |
| `ev_f4fec34de602fc` | C2 | other | review:live-xhs-20261223 | NONE | review:live-xhs-20261223 | [AUTOMATED REVIEW CHECKLIST] C2: only 0 A/B paid signals (<2 required by G2); no market/pricing evid | ode://run/live-xhs-20261223/review/C2 |
| `ev_fcec7c84d78fd4` | C3 | other | review:live-xhs-20261223 | NONE | review:live-xhs-20261223 | [AUTOMATED REVIEW CHECKLIST] C3: only 0 A/B paid signals (<2 required by G2); no market/pricing evid | ode://run/live-xhs-20261223/review/C3 |
| `ev_73ca44f6175704` | C4 | other | review:live-xhs-20261223 | NONE | review:live-xhs-20261223 | [AUTOMATED REVIEW CHECKLIST] C4: only 0 A/B paid signals (<2 required by G2); no market/pricing evid | ode://run/live-xhs-20261223/review/C4 |

## 八、淘汰原因

- 本轮没有候选触发最终淘汰。所有候选均保留为待验证/暂缓；这表示证据不足，不等于确认存在机会。

## 九、未解决问题与推荐下一步

### 9.1 未解决问题

- 本轮未导入历史报告，因此历史报告中的付费证据、竞品价格和数据权限结论不参与本次候选判定。
- 没有任何一个候选获得≥2条直接映射到该产品的 A/B 级付费证据；真实付费意愿仍为 UNKNOWN。
- 真实 Orca worker 调度回调/会话恢复接口未确认；若需要真正多 Agent 实时调研，需 owner 批准后接入并重跑。
- 小红书登录态抓取未在新一轮执行；本轮只导入既有快照，不能代表当前实时搜索结果。
- 若人工批准继续：需为候选补充真实买家/订单/发票/续费证据、竞品公开价核验、官方权限包与成本核算。

### 9.2 推荐下一步

- C1 关键词与搜索流量诊断: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- C2 带货佣金与收益诊断: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- C3 店铺履约与售后助手: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- C4 账号综合诊断（备选）: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- 工程侧：将真实 Orca adapter 的 worker-start/结果回传接口按 Orca 官方版本核实后再启用；当前保持 BLOCKED。

## 十、待人工审批项

- 当前没有候选进入 WAIT_APPROVAL，因此没有可批准项。

> 审批命令是本地 CLI 操作约定，无法鉴别人工身份，不是安全边界；生产部署需独立权限控制。

## 十一、运行审计、命令与测试

- 预算: {"max_tasks": 80, "max_tool_calls": 500, "max_tokens": 500000, "max_cost_usd": 5.0, "reserve_for_review": 2}
- 预算使用: {"tasks": 48, "tool_calls": 48, "tokens": 0, "cost_usd": 0.0}
- 日志: `logs/run.log`（所有字段经脱敏: cookie/token/email/phone/长随机串）
- 状态库: `state.sqlite`；原始归档: `raw/`；标准化记录: `normalized/records.jsonl`
- 实际运行命令:
  - `python3 -m ode init --run-id first-trial-2026-12-23 --domain xhs-default --adapter data`
  - `python3 -m ode run --run-id first-trial-2026-12-23 --adapter data`
  - `python3 -m ode status --run-id first-trial-2026-12-23`
  - `python3 -m ode resume --run-id first-trial-2026-12-23 --adapter data`
  - `python3 -m ode report --run-id first-trial-2026-12-23 --with-audit --output reports/2026-12-23-ode-first-trial.md`
  - `python3 -W error::ResourceWarning -m unittest discover -s ode/tests -t .`
- 测试结果: Ran 56 tests in 7.308s | FAILED (errors=1)
  - `ERROR: test_import_real_snapshots_and_cross_round_dedup (ode.tests.test_importer.ImporterTests.test_import_real_snapshots_and_cross_round_dedup)`
  - `Ran 56 tests in 7.308s`
  - `FAILED (errors=1)`
- git status:
```text
## main...origin/main
 M ode/config/sources.json
```

