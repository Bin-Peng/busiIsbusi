# 商业机会发现引擎（ODE）首次试跑报告 · xhs-default

- run_id: `first-trial-2026-12-23`
- 生成时间: 2026-12-23T15:33:33+00:00
- 当前阶段: `DECIDE`（init → discover → cluster → validate → review → DECIDE）
- 报告哈希: `21961ae8c11157d2461f62bbeb4e7463190ccc6335c99f8e84c619474096cf0b`
- 报告哈希口径: 将本行报告哈希替换为 `(pending)` 后，对整份 Markdown 取 SHA-256
- 真实数据 / mock / BLOCKED 边界: 真实=412 条，mock=0 条，BLOCKED 任务=0 个

## 一、执行摘要

- 本轮共 4 个候选方向、42 个任务、42 个已入库结果、412 条证据、85 条决策记录、0 条人工审批。
- 决策汇总: INSUFFICIENT_EVIDENCE=4
- 关键结论：真实试跑基于已有两轮小红书/B站快照与两份历史报告，**这些历史结论不是本轮独立核验**；未发起新的网络补证。
- 重要限制：当前环境中真实 Orca worker 回调/会话恢复接口未确认，Harness 执行未确认，二者均标记 **BLOCKED**；mock adapter 结果仅用于工程验证，不冒充真实调研。

## 二、采样方法与限制

### 2.1 导入的真实数据源

| 来源 | 状态 | SHA-256 | 大小 | 采集时间 | 归一化统计 |
|---|---|---|---:|---|---|
| xhs_search_round1 (xiaohongshu_search) | archived | `6de5b743eb390f91` | 65748 | 2026-12-19T19:20:00+08:00 | keywords=8; cards=206; unique_note_ids=192; unique_authors=192 |
| xhs_comments_round1 (xiaohongshu_comments) | archived | `1b5360f03e691954` | 32240 | 2026-12-19T19:20:00+08:00 | note_entries=14; entries_with_comments=9; comments_total=229; unique_comments=220 |
| bili_videos (bilibili_videos) | archived | `0318b21989864eb4` | 4271 | 2026-12-19T19:20:00+08:00 | keywords=['副业 小红书 怎么变现', '小红书 引流 被限流', '小红书运营 新手问题']; unique_authors=11; videos=12; unique_bvids=12 |
| bili_comments (bilibili_comments) | archived | `3cec4b6738367e57` | 66130 | 2026-12-19T19:20:00+08:00 | comments_total=621; unique_comments=500; videos_covered=8 |
| xhs_search_round2 (xiaohongshu_search) | archived | `a5624228ed84fc67` | 132386 | 2026-12-22T11:02:00+08:00 | keywords=16; cards=407; unique_note_ids=389; unique_authors=387 |
| xhs_comments_round2 (xiaohongshu_comments) | archived | `74ed143922b9bc49` | 26166 | 2026-12-22T18:57:00+08:00 | note_entries=16; entries_with_comments=9; comments_total=95; unique_comments=95 |

### 2.2 已知偏差与限制

- imported snapshots only; no live platform request was made
- published_at often missing or only month-day in raw snapshots
- comment authors unavailable; independent author counts are lower bounds
- raw search JSON carries xsec_token in original bytes; tokens are never copied into normalized records, evidence or logs
- 两轮小红书关键词：第一轮 8 组、第二轮 16 组（原始 JSON 确认 16 组；2026-12-19 报告正文只列 15 组，差异已在数据说明中记录）。
- 报告中引用的竞品价格、官方规则与付费分级来自历史报告/观察快照，未经本轮重新访问页面核验；搜索关键词命中频次不能外推为市场份额。
- 第二轮评论 16 篇中 7 篇 `cmts` 为空、第一轮 14 篇中 5 篇为空；缺失按缺失记录，不补造。
- 评论作者字段缺失，独立作者数只能按笔记作者/平台下限统计；`,/tmp` 抓取时间与报告时间窗不完全一致。

### 2.3 原始归档与只读保证

- 归档目录: `first-trial-2026-12-23/raw/`，原始文件只读保存并记录 SHA-256；两份报告和 r3 artifacts 仅登记哈希，未修改原文件。
- 报告 `report_2026-12-19`: available，独立性: **未独立核验**（secondary_report_archive_not_independently_verified）
- 报告 `report_2026-12-23`: available，独立性: **未独立核验**（secondary_report_archive_not_independently_verified）

## 三、真实 / mock / BLOCKED 边界

| 组件 | 真实状态 | 说明 |
|---|---|---|
| 本地数据导入 | 真实（只读快照） | 读取 /tmp 六个原始文件，计算 SHA-256、记录采集时间、归一化去重 |
| 数据适配器 `data` | 真实（离线、只读） | 对快照做关键词分析和证据登记，不做任何网络请求、不调用生产 API |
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
| 2026-12-23T15:33:33 | task_enqueued | C1 | - | task_b2416fe50bcf [collector] initial_validation |
| 2026-12-23T15:33:33 | task_enqueued | C1 | - | task_80a22fecbc8f [market_researcher] initial_validation |
| 2026-12-23T15:33:33 | task_enqueued | C1 | - | task_bdb36c353f1c [technical_researcher] initial_validation |
| 2026-12-23T15:33:33 | task_enqueued | C2 | - | task_f742c8ab056b [collector] initial_validation |
| 2026-12-23T15:33:33 | task_enqueued | C2 | - | task_f417e2ddbc85 [market_researcher] initial_validation |
| 2026-12-23T15:33:33 | task_enqueued | C2 | - | task_7936a2d664e5 [technical_researcher] initial_validation |
| 2026-12-23T15:33:33 | task_enqueued | C3 | - | task_d2f8c7c363ed [collector] initial_validation |
| 2026-12-23T15:33:33 | task_enqueued | C3 | - | task_c92360e2c3eb [market_researcher] initial_validation |
| 2026-12-23T15:33:34 | task_enqueued | C3 | - | task_516b0f2b0cf6 [technical_researcher] initial_validation |
| 2026-12-23T15:33:34 | task_enqueued | C4 | - | task_65379a21e12f [collector] initial_validation |
| 2026-12-23T15:33:34 | task_enqueued | C4 | - | task_3b9e5ac8ae49 [market_researcher] initial_validation |
| 2026-12-23T15:33:34 | task_enqueued | C4 | - | task_7b5c74d09c3c [technical_researcher] initial_validation |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_b2416fe50bcf via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_b2416fe50bcf status=SUCCESS new_evidence=22 duplicates=0 |
| 2026-12-23T15:33:34 | feedback_task | C1 | task_b2416fe50bcf | task_0c0b92214ed2 [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 22 |
| 2026-12-23T15:33:34 | feedback_task | C1 | task_80a22fecbc8f | task_06811d8ee3ff [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C1 | task_bdb36c353f1c | task_c6b38c2b1aee [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_80a22fecbc8f via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_80a22fecbc8f status=PARTIAL new_evidence=23 duplicates=0 |
| 2026-12-23T15:33:34 | feedback_task | C1 | task_0c0b92214ed2 | task_b904ec25d779 [collector] ROLLBACK — G1 demand gap: FAIL; distinct problems 22 |
| 2026-12-23T15:33:34 | feedback_task | C1 | task_06811d8ee3ff | task_232413506fdc [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C1 | task_c6b38c2b1aee | task_afebd3bece8f [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=CONDITIONAL |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_bdb36c353f1c via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_bdb36c353f1c status=PARTIAL new_evidence=23 duplicates=0 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C1 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C2 | - | task_f742c8ab056b via data |
| 2026-12-23T15:33:34 | result_ingested | C2 | - | task_f742c8ab056b status=SUCCESS new_evidence=90 duplicates=0 |
| 2026-12-23T15:33:34 | feedback_task | C2 | task_f417e2ddbc85 | task_fc40797a9de7 [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C2 | task_7936a2d664e5 | task_e326eb436371 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T15:33:34 | task_dispatched | C2 | - | task_f417e2ddbc85 via data |
| 2026-12-23T15:33:34 | result_ingested | C2 | - | task_f417e2ddbc85 status=PARTIAL new_evidence=13 duplicates=2 |
| 2026-12-23T15:33:34 | feedback_task | C2 | task_fc40797a9de7 | task_2b246353694b [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C2 | task_e326eb436371 | task_13b50c80ac37 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=CONDITIONAL |
| 2026-12-23T15:33:34 | task_dispatched | C2 | - | task_7936a2d664e5 via data |
| 2026-12-23T15:33:34 | result_ingested | C2 | - | task_7936a2d664e5 status=PARTIAL new_evidence=13 duplicates=2 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C2 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C2 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C3 | - | task_d2f8c7c363ed via data |
| 2026-12-23T15:33:34 | result_ingested | C3 | - | task_d2f8c7c363ed status=SUCCESS new_evidence=30 duplicates=2 |
| 2026-12-23T15:33:34 | feedback_task | C3 | task_c92360e2c3eb | task_d27cee599693 [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C3 | task_516b0f2b0cf6 | task_a3c2a1304482 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T15:33:34 | task_dispatched | C3 | - | task_c92360e2c3eb via data |
| 2026-12-23T15:33:34 | result_ingested | C3 | - | task_c92360e2c3eb status=PARTIAL new_evidence=16 duplicates=5 |
| 2026-12-23T15:33:34 | feedback_task | C3 | task_d27cee599693 | task_6cb039f68d3f [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C3 | task_a3c2a1304482 | task_672d01c760d7 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=CONDITIONAL |
| 2026-12-23T15:33:34 | task_dispatched | C3 | - | task_516b0f2b0cf6 via data |
| 2026-12-23T15:33:34 | result_ingested | C3 | - | task_516b0f2b0cf6 status=PARTIAL new_evidence=16 duplicates=5 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C3 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C3 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C4 | - | task_65379a21e12f via data |
| 2026-12-23T15:33:34 | result_ingested | C4 | - | task_65379a21e12f status=SUCCESS new_evidence=152 duplicates=4 |
| 2026-12-23T15:33:34 | feedback_task | C4 | task_3b9e5ac8ae49 | task_96a8b82cf067 [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C4 | task_7b5c74d09c3c | task_043b775c3f6b [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=UNKNOWN |
| 2026-12-23T15:33:34 | task_dispatched | C4 | - | task_3b9e5ac8ae49 via data |
| 2026-12-23T15:33:34 | result_ingested | C4 | - | task_3b9e5ac8ae49 status=PARTIAL new_evidence=5 duplicates=6 |
| 2026-12-23T15:33:34 | feedback_task | C4 | task_96a8b82cf067 | task_9094e9c84819 [market_researcher] ROLLBACK — G2 commercial gap: FAIL; A/B direct signals 0 |
| 2026-12-23T15:33:34 | feedback_task | C4 | task_043b775c3f6b | task_e26bc56b3b69 [technical_researcher] ROLLBACK — G3/G4 gap: technical=UNKNOWN, economics=CONDITIONAL |
| 2026-12-23T15:33:34 | task_dispatched | C4 | - | task_7b5c74d09c3c via data |
| 2026-12-23T15:33:34 | result_ingested | C4 | - | task_7b5c74d09c3c status=PARTIAL new_evidence=5 duplicates=6 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C4 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C4 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_0c0b92214ed2 via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_0c0b92214ed2 status=SUCCESS new_evidence=0 duplicates=22 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C1 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_06811d8ee3ff via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_06811d8ee3ff status=PARTIAL new_evidence=0 duplicates=23 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C1 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_c6b38c2b1aee via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_c6b38c2b1aee status=PARTIAL new_evidence=0 duplicates=23 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C1 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_b904ec25d779 via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_b904ec25d779 status=SUCCESS new_evidence=0 duplicates=22 |
| 2026-12-23T15:33:34 | no_feedback_tasks | C1 | - |  |
| 2026-12-23T15:33:34 | no_progress_pause | C1 | - |  |
| 2026-12-23T15:33:34 | task_dispatched | C1 | - | task_232413506fdc via data |
| 2026-12-23T15:33:34 | result_ingested | C1 | - | task_232413506fdc status=PARTIAL new_evidence=0 duplicates=23 |

- 由前序结果/评审触发的追加任务数: **26**
  - `task_0c0b92214ed2` [collector] candidate=C1 parent=task_b2416fe50bcf attempt=1
  - `task_06811d8ee3ff` [market_researcher] candidate=C1 parent=task_80a22fecbc8f attempt=1
  - `task_c6b38c2b1aee` [technical_researcher] candidate=C1 parent=task_bdb36c353f1c attempt=1
  - `task_b904ec25d779` [collector] candidate=C1 parent=task_0c0b92214ed2 attempt=1
  - `task_232413506fdc` [market_researcher] candidate=C1 parent=task_06811d8ee3ff attempt=1
  - `task_afebd3bece8f` [technical_researcher] candidate=C1 parent=task_c6b38c2b1aee attempt=1
  - `task_fc40797a9de7` [market_researcher] candidate=C2 parent=task_f417e2ddbc85 attempt=1
  - `task_e326eb436371` [technical_researcher] candidate=C2 parent=task_7936a2d664e5 attempt=1
  - `task_2b246353694b` [market_researcher] candidate=C2 parent=task_fc40797a9de7 attempt=1
  - `task_13b50c80ac37` [technical_researcher] candidate=C2 parent=task_e326eb436371 attempt=1
  - `task_d27cee599693` [market_researcher] candidate=C3 parent=task_c92360e2c3eb attempt=1
  - `task_a3c2a1304482` [technical_researcher] candidate=C3 parent=task_516b0f2b0cf6 attempt=1
  - `task_6cb039f68d3f` [market_researcher] candidate=C3 parent=task_d27cee599693 attempt=1
  - `task_672d01c760d7` [technical_researcher] candidate=C3 parent=task_a3c2a1304482 attempt=1
  - `task_96a8b82cf067` [market_researcher] candidate=C4 parent=task_3b9e5ac8ae49 attempt=1
  - `task_043b775c3f6b` [technical_researcher] candidate=C4 parent=task_7b5c74d09c3c attempt=1
  - `task_9094e9c84819` [market_researcher] candidate=C4 parent=task_96a8b82cf067 attempt=1
  - `task_e26bc56b3b69` [technical_researcher] candidate=C4 parent=task_043b775c3f6b attempt=1
  - `task_a7c79bbac619` [independent_reviewer] candidate=C1 parent=task_08d23f7de12d attempt=1
  - `task_d86ef19f8f11` [independent_reviewer] candidate=C2 parent=task_73cf919e2663 attempt=1

## 五、候选排名

| 排名 | 候选 | 标题 | 状态 | 推荐 | 总分 | 覆盖率 | 可能分数区间 | 硬门控 |
|---:|---|---|---|---|---:|---:|---|---|
| 1 | C2 | 带货佣金与收益诊断 | DECIDED | INSUFFICIENT_EVIDENCE | 61.5 | 100% | 61.5–61.5 | none |
| 2 | C3 | 店铺履约与售后助手 | DECIDED | INSUFFICIENT_EVIDENCE | 61.5 | 100% | 61.5–61.5 | none |
| 3 | C4 | 账号综合诊断（备选） | DECIDED | INSUFFICIENT_EVIDENCE | 61.5 | 100% | 61.5–61.5 | none |
| 4 | C1 | 关键词与搜索流量诊断 | DECIDED | INSUFFICIENT_EVIDENCE | 61.5 | 100% | 61.5–61.5 | none |

## 六、逐候选分析

### C2 · 带货佣金与收益诊断

- 问题定义：有播放/订单但看不懂佣金、双佣金、定向链接、合作码、提现延迟和跨系统归因口径。
- 关键词：佣金, 带货, 收益, 结算, 提现, 买手
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：61.5 / 100（覆盖率 100%，可能区间 61.5–61.5，已知维度折算 61.5）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | PASS | 去重问题 90/5，来源组 2/2（bilibili,xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 15，反证 16，缺口 ['direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | PASS | 技术证据 15，硬阻断=False  |
| G4_economics | CONDITIONAL | 经济性证据 6，缺口 ['price_and_cost_estimate_has_gaps'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); secondary report content is not independently verified; paid-demand claim n |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_approval_for_candidate'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 5.0 | 90 distinct problems across 2 independent source groups |
| 付费证据 | 25 | 1.0 | market/pricing evidence exists but no direct A/B paid signal |
| 技术可行性 | 20 | 5.0 | 15 technical/data-availability evidence records |
| 竞争差异化 | 15 | 2.5 | 15 competitor/alternative records, 16 counterexamples |
| 持续使用 | 10 | 2.0 | retention/repeat-use assumption derived from market evidence; not verified by cohort data |
| 单位经济性 | 10 | 2.5 | 6 pricing/cost evidence records; profitability unverified |

**用户问题（真实快照证据）**
- [NONE] 小红书带货\|这6个品类,全年无淡季❗️ 小红书带货\|这6个品类,全年无淡季❗️ — `ev_cc3631f6ad973c` (xiaohongshu_note)
- [NONE] 好纠结,到底要不要做小红薯店铺? 要不要开先算一笔:平台佣金加支付费率大约吃 3% 到 5%,退货按 15% 留,投流另算。自有渠道的好处是数据在自己手里,代价是自己做内容和客服。先小批量跑 30 单,把履约跑通再谈扩。我主页有渠道对比表。 — `ev_68c6fb4e737531` (xiaohongshu_comment)
- [NONE] B站创作者变现方式有哪些,bilibili收入盘点,哔哩哔哩一万播放有多少收益。自媒体人必会必知。 B站创作者变现方式有哪些,bilibili收入盘点,哔哩哔哩一万播放有多少收益。自媒体人必会必知。 — `ev_b00e295f00cc73` (bilibili_video)
- [NONE] B站视频 BV14B2QB3EEj 评论 带货也ok — `ev_ef3e52562f74e9` (bilibili_comment)
- [NONE] B站视频 BV1DbSPBXE4F 评论 我做跨境电商三年了,本身趋势不错,利润高,无货源模式很方便,投资小风险更小,从小白熬过来的,收益比打工强,新手开始最好有人带比自己摸索要更容易上岸,听别人说再多不如自己去尝试!目前想带两个小伙伴合同共赢,七分选品三分运营。多个人多个选品方向 — `ev_619dd89ea6d7a0` (bilibili_comment)
- [NONE] B站视频 BV1Y3L36bECW 评论 应该是提现的时候,必须要缴纳保证金 — `ev_ffd3dfb631e769` (bilibili_comment)
- [NONE] B站视频 BV1Y3L36bECW 评论 回复 @爱豆8985 : 就是说买家可以付款是吧,但是自己不能提现 — `ev_bb06d2bb1db708` (bilibili_comment)
- [NONE] B站视频 BV1Xmxt6NEVE 评论 还是要做适合自己的,有很多收益高的我就做不来很难上手,现在手机上做了一个简单的,但是每月只有两千多,下班时间玩玩,也还算可以了 — `ev_01d28665dd855d` (bilibili_comment)
- … 另有 82 条，见证据索引

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 市场/竞品记录: 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 — `ev_d53c92a8fc407f`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 带货有播放/有佣金疑问,但搞不懂自然流、双佣金、定向链接、合作码 \| "连着四天每天都有一百多,但就是没佣金";95 条评论中 20 条集中在佣金、专属链接、自然流/投流 \| **新增高价值痛点**,评论问题比泛泛的“怎么变现”更明确 \| — `ev_b24475b181cab8`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 带货佣金与收益诊断 \| 规则复杂且有真实困惑,但直接付费为 0;逐单佣金拆分和个人收益数据也未确认可稳定取得 \| 暂缓 \| 不做 SaaS;只有拿到真实买家/服务订单后再考虑人工对账服务验证 \| — `ev_be071a088cdf7a`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: ### 2. 带货佣金与收益诊断 —— 暂缓,不做独立 SaaS — `ev_45a855f79bf019`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: - 蒲公英、买手中心和千帆提供交易、结算和佣金相关能力。 — `ev_2337b60bdbbd30`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）

**技术可行性与数据边界**
- 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2_f3b1d0`
- 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 — `ev_d53c92a8fc407f_9d6b22`
- \| 带货有播放/有佣金疑问,但搞不懂自然流、双佣金、定向链接、合作码 \| "连着四天每天都有一百多,但就是没佣金";95 条评论中 20 条集中在佣金、专属链接、自然流/投流 \| **新增高价值痛点**,评论问题比泛泛的“怎么变现”更明确 \| — `ev_b24475b181cab8_bca36c`
- \| 带货佣金与收益诊断 \| 规则复杂且有真实困惑,但直接付费为 0;逐单佣金拆分和个人收益数据也未确认可稳定取得 \| 暂缓 \| 不做 SaaS;只有拿到真实买家/服务订单后再考虑人工对账服务验证 \| — `ev_be071a088cdf7a_635423`
- ### 2. 带货佣金与收益诊断 —— 暂缓,不做独立 SaaS — `ev_45a855f79bf019_ea7cf0`
- - 蒲公英、买手中心和千帆提供交易、结算和佣金相关能力。 — `ev_2337b60bdbbd30_ebafe9`

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 — `ev_d53c92a8fc407f`
- \| 带货有播放/有佣金疑问,但搞不懂自然流、双佣金、定向链接、合作码 \| "连着四天每天都有一百多,但就是没佣金";95 条评论中 20 条集中在佣金、专属链接、自然流/投流 \| **新增高价值痛点**,评论问题比泛泛的“怎么变现”更明确 \| — `ev_b24475b181cab8`
- \| 带货佣金与收益诊断 \| 规则复杂且有真实困惑,但直接付费为 0;逐单佣金拆分和个人收益数据也未确认可稳定取得 \| 暂缓 \| 不做 SaaS;只有拿到真实买家/服务订单后再考虑人工对账服务验证 \| — `ev_be071a088cdf7a`
- ### 2. 带货佣金与收益诊断 —— 暂缓,不做独立 SaaS — `ev_45a855f79bf019`
- - 蒲公英、买手中心和千帆提供交易、结算和佣金相关能力。 — `ev_2337b60bdbbd30`
- - 千瓜、灰豚、蝉妈妈等提供宽口径数据与选品/投放分析,但不是个人佣金到账诊断。 — `ev_854b64dc07b430`
- 决策理由：G2 commercial: no A/B paid signal
- 未闭合门控：G2_commercial
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T15:33:36` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:36` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` EVIDENCE VALIDATING→DECIDED: G2 commercial: no A/B paid signal \| gap: G2_commercial; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source

### C3 · 店铺履约与售后助手

- 问题定义：商家面对恶意退款、发货责任、退货举证和客服外包质量，缺少可负担的售后防损工具/服务。
- 关键词：发货, 售后, 退款, 履约, 退货
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：61.5 / 100（覆盖率 100%，可能区间 61.5–61.5，已知维度折算 61.5）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | PASS | 去重问题 32/5，来源组 2/2（bilibili,xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 21，反证 25，缺口 ['direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | PASS | 技术证据 21，硬阻断=False  |
| G4_economics | CONDITIONAL | 经济性证据 8，缺口 ['price_and_cost_estimate_has_gaps'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); secondary report content is not independently verified; paid-demand claim n |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_approval_for_candidate'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 5.0 | 32 distinct problems across 2 independent source groups |
| 付费证据 | 25 | 1.0 | market/pricing evidence exists but no direct A/B paid signal |
| 技术可行性 | 20 | 5.0 | 21 technical/data-availability evidence records |
| 竞争差异化 | 15 | 2.5 | 21 competitor/alternative records, 25 counterexamples |
| 持续使用 | 10 | 2.0 | retention/repeat-use assumption derived from market evidence; not verified by cohort data |
| 单位经济性 | 10 | 2.5 | 8 pricing/cost evidence records; profitability unverified |

**用户问题（真实快照证据）**
- [NONE] 好纠结,到底要不要做小红薯店铺? 要不要开先算一笔:平台佣金加支付费率大约吃 3% 到 5%,退货按 15% 留,投流另算。自有渠道的好处是数据在自己手里,代价是自己做内容和客服。先小批量跑 30 单,把履约跑通再谈扩。我主页有渠道对比表。 — `ev_68c6fb4e737531` (xiaohongshu_comment)
- [NONE] 还有人不知道小红书带货链接怎么挂? 出单需要自己搞发货吗?还是只要挂链接卖就行? — `ev_05a4f51d81f4f9` (xiaohongshu_comment)
- [NONE] 干小红书无货源不赚钱?你就是被p了! 说到太对了,待发货这个东西隐患超级多 — `ev_cf638d48816561` (xiaohongshu_comment)
- [NONE] 新手小白如何请教如何选品 自己的工厂,基本上没啥退货! — `ev_03ccf8be8f6dea` (xiaohongshu_comment)
- [NONE] B站视频 BV1DbSPBXE4F 评论 看了标题里这个从0到1,想说新手真别急着花钱买课,先开个店把上架发货走一遍比啥教程都管用。我自己做跨境也是这么摸过来的,有想了解怎么起步的可以来问我,踩过的坑还记得。 — `ev_e82be3351b81cf` (bilibili_comment)
- [D] B站视频 BV1Y3L36bECW 评论 小红书上面填写多多的单号是没问题的嘛 不是还 需要填写退货地址的嘛 要是客户 需要退货怎么办 就退到我们自己这边来了 — `ev_9b89fc277154e1` (bilibili_comment)
- [NONE] B站视频 BV1Y3L36bECW 评论 回复 @bili_21083831855 :没什么问题,需要退货的话让顾客联系客服退 — `ev_f24486113d62c9` (bilibili_comment)
- [NONE] B站视频 BV1Y3L36bECW 评论 填供应商的退货地址呗 — `ev_56b8fc74a3de82` (bilibili_comment)
- … 另有 24 条，见证据索引

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 市场/竞品记录: 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 — `ev_d53c92a8fc407f`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: - 订单和售后可通过电商开放平台授权 API 获取,但逐单佣金率、平台优惠拆分、综合服务费、个人买手收益字段未在公开文档确认。 — `ev_9c53154b621dbc`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 佣金 \| 结算公式、费率、归因规则 \| 订单/售后/财务 API、店铺 OAuth \| 买手钱包、个人收益、后台账单 \| 逐单佣金拆分、综合服务费字段、跨系统统一归因 \| — `ev_8eee77778d357b`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: 2. D2 必须确认逐单佣金、退款、平台费用拆分字段能否合法取得;D3 必须确认服务商资质、OAuth 接入和规则维护成本。 — `ev_593b86cde16756`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 店铺恶意退款、发货责任、虚拟商品自动发货 \| "客户恶意退款,举报用户是不是永远不会成功";"出单需要自己搞发货吗?" \| **新增售后/履约痛点** \| — `ev_ea7bf2cdc1ff0a`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）

**技术可行性与数据边界**
- 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2_f3b1d0`
- 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 — `ev_d53c92a8fc407f_9d6b22`
- - 订单和售后可通过电商开放平台授权 API 获取,但逐单佣金率、平台优惠拆分、综合服务费、个人买手收益字段未在公开文档确认。 — `ev_9c53154b621dbc_15f3f0`
- \| 佣金 \| 结算公式、费率、归因规则 \| 订单/售后/财务 API、店铺 OAuth \| 买手钱包、个人收益、后台账单 \| 逐单佣金拆分、综合服务费字段、跨系统统一归因 \| — `ev_8eee77778d357b_29f781`
- 2. D2 必须确认逐单佣金、退款、平台费用拆分字段能否合法取得;D3 必须确认服务商资质、OAuth 接入和规则维护成本。 — `ev_593b86cde16756_8faa5d`
- \| 店铺恶意退款、发货责任、虚拟商品自动发货 \| "客户恶意退款,举报用户是不是永远不会成功";"出单需要自己搞发货吗?" \| **新增售后/履约痛点** \| — `ev_ea7bf2cdc1ff0a_185c5a`

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 — `ev_d53c92a8fc407f`
- - 订单和售后可通过电商开放平台授权 API 获取,但逐单佣金率、平台优惠拆分、综合服务费、个人买手收益字段未在公开文档确认。 — `ev_9c53154b621dbc`
- \| 佣金 \| 结算公式、费率、归因规则 \| 订单/售后/财务 API、店铺 OAuth \| 买手钱包、个人收益、后台账单 \| 逐单佣金拆分、综合服务费字段、跨系统统一归因 \| — `ev_8eee77778d357b`
- \| 店铺恶意退款、发货责任、虚拟商品自动发货 \| "客户恶意退款,举报用户是不是永远不会成功";"出单需要自己搞发货吗?" \| **新增售后/履约痛点** \| — `ev_ea7bf2cdc1ff0a`
- \| 店铺履约与售后助手 \| API 在服务商资质+商家 OAuth 模式下较完整,但官方工具、ERP、打单和客服外包已充分;窄产品直接付费为 0 \| 暂缓/改题 \| 不做通用助手;如继续,只验证“售后举证/防损服务”而非软件 \| — `ev_322c50cbe66c46`
- ### 3. 店铺履约与售后助手 —— 暂缓/改题,不做通用 SaaS — `ev_73569975180391`
- 决策理由：G2 commercial: no A/B paid signal
- 未闭合门控：G2_commercial
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T15:33:36` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` EVIDENCE VALIDATING→DECIDED: G2 commercial: no A/B paid signal \| gap: G2_commercial; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source

### C4 · 账号综合诊断（备选）

- 问题定义：新号起号难、曝光低、怀疑限流，不清楚该改内容还是弃号，需要账号级诊断与调整方案。
- 关键词：限流, 没流量, 没人看, 起号, 小眼睛, 不涨粉, 曝光
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：61.5 / 100（覆盖率 100%，可能区间 61.5–61.5，已知维度折算 61.5）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | PASS | 去重问题 156/5，来源组 2/2（bilibili,xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 11，反证 14，缺口 ['direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | PASS | 技术证据 11，硬阻断=False  |
| G4_economics | CONDITIONAL | 经济性证据 2，缺口 ['price_and_cost_estimate_has_gaps'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); secondary report content is not independently verified; paid-demand claim n |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_approval_for_candidate'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 5.0 | 156 distinct problems across 2 independent source groups |
| 付费证据 | 25 | 1.0 | market/pricing evidence exists but no direct A/B paid signal |
| 技术可行性 | 20 | 5.0 | 11 technical/data-availability evidence records |
| 竞争差异化 | 15 | 2.5 | 11 competitor/alternative records, 14 counterexamples |
| 持续使用 | 10 | 2.0 | retention/repeat-use assumption derived from market evidence; not verified by cohort data |
| 单位经济性 | 10 | 2.5 | 2 pricing/cost evidence records; profitability unverified |

**用户问题（真实快照证据）**
- [NONE] 100万成年人偷偷搜索的关键词曝光 100万成年人偷偷搜索的关键词曝光 — `ev_3ac769b9a70230` (xiaohongshu_note)
- [NONE] 新人博主Day10 \| 起号不靠日更,靠埋关键词 新人博主Day10 \| 起号不靠日更,靠埋关键词 — `ev_e6215bcb972634` (xiaohongshu_note)
- [NONE] 2026下半年想快速起号,就是布局搜索关键词 2026下半年想快速起号,就是布局搜索关键词 — `ev_ece93642a54a42` (xiaohongshu_note)
- [D] 标题没流量?收好这份爆款关键词清单 标题没流量?收好这份爆款关键词清单 — `ev_51ab86c221a44c` (xiaohongshu_note)
- [NONE] 码住!小红书1个月起号规划! 码住!小红书1个月起号规划! — `ev_3e7e2300e42c39` (xiaohongshu_note)
- [NONE] 账号重启,d一篇小眼睛就破2w🔥 账号重启,d一篇小眼睛就破2w🔥 — `ev_84ce89354ec136` (xiaohongshu_note)
- [NONE] 2026小红书7天起号全流程 \| 纯干货拆解 2026小红书7天起号全流程 \| 纯干货拆解 — `ev_710b73b170a4dd` (xiaohongshu_note)
- [NONE] 小红书🔥7天暴力起号法! 小红书🔥7天暴力起号法! — `ev_054246825230dc` (xiaohongshu_note)
- … 另有 148 条，见证据索引

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 市场/竞品记录: \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做 / 封面怎么做 \| 206 篇笔记(每组 24–28 篇) \| — `ev_cdceac7ce89256`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| — `ev_575fa4497061a7`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: - 搜索指数、搜索词报表、自然搜索词和真实曝光主要在聚光/创作者/千帆私密后台。 — `ev_72230f022e67ee`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: - 爬虫/截图无法可靠获得曝光、搜索词、粉丝画像和真实成交,且有平台合规风险。 — `ev_9d9d4e77292061`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 关键词 \| 官方规则和工具说明 \| 聚光 Marketing API、大客户/白名单 \| 创作者/千帆/聚光后台数据 \| 普通用户自然搜索词、真实曝光、搜索词级明细 \| — `ev_6aa77cacf2f3a6`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）

**技术可行性与数据边界**
- \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做 / 封面怎么做 \| 206 篇笔记(每组 24–28 篇) \| — `ev_cdceac7ce89256_bd2f91`
- 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2_f3b1d0`
- \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| — `ev_575fa4497061a7_bf1a5b`
- - 搜索指数、搜索词报表、自然搜索词和真实曝光主要在聚光/创作者/千帆私密后台。 — `ev_72230f022e67ee_49b1e4`
- - 爬虫/截图无法可靠获得曝光、搜索词、粉丝画像和真实成交,且有平台合规风险。 — `ev_9d9d4e77292061_107989`
- \| 关键词 \| 官方规则和工具说明 \| 聚光 Marketing API、大客户/白名单 \| 创作者/千帆/聚光后台数据 \| 普通用户自然搜索词、真实曝光、搜索词级明细 \| — `ev_6aa77cacf2f3a6_f75292`

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做 / 封面怎么做 \| 206 篇笔记(每组 24–28 篇) \| — `ev_cdceac7ce89256`
- \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| — `ev_575fa4497061a7`
- - 搜索指数、搜索词报表、自然搜索词和真实曝光主要在聚光/创作者/千帆私密后台。 — `ev_72230f022e67ee`
- - 爬虫/截图无法可靠获得曝光、搜索词、粉丝画像和真实成交,且有平台合规风险。 — `ev_9d9d4e77292061`
- \| 关键词 \| 官方规则和工具说明 \| 聚光 Marketing API、大客户/白名单 \| 创作者/千帆/聚光后台数据 \| 普通用户自然搜索词、真实曝光、搜索词级明细 \| — `ev_6aa77cacf2f3a6`
- - 爬虫/截图无法可靠获得曝光、搜索词、粉丝画像和真实成交,且有平台合规风险。 — `ev_9d9d4e77292061_107989`
- 决策理由：G2 commercial: no A/B paid signal
- 未闭合门控：G2_commercial
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T15:33:36` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` EVIDENCE VALIDATING→DECIDED: G2 commercial: no A/B paid signal \| gap: G2_commercial; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G2 commercial: no A/B paid signal \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source

### C1 · 关键词与搜索流量诊断

- 问题定义：用户选了很多关键词但只有少数词有搜索消耗/曝光，不知道如何诊断关键词布局与搜索流量来源。
- 关键词：关键词, 搜索流量, 搜索词, 聚光
- 候选状态：`DECIDED`；结论：**INSUFFICIENT_EVIDENCE**；下一步：`ADD_EVIDENCE`
- 评分：61.5 / 100（覆盖率 100%，可能区间 61.5–61.5，已知维度折算 61.5）

**门控状态**

| 门控 | 状态 | 关键依据 |
|---|---|---|
| G1_demand | FAIL | 去重问题 22/5，来源组 1/2（xiaohongshu） |
| G2_commercial | FAIL | A/B 信号 0/2，市场证据 23，反证 33，缺口 ['direct_ab_paid_signals_below_threshold (0/2)'] |
| G3_technical | PASS | 技术证据 23，硬阻断=False  |
| G4_economics | CONDITIONAL | 经济性证据 6，缺口 ['price_and_cost_estimate_has_gaps'] |
| G5_review | CONDITIONAL | verdict=CONDITIONAL，notes=only 0 A/B paid signals (<2 required by G2); secondary report content is not independently verified; paid-demand claim n |
| G6_human | PENDING | approval={'present': False, 'valid': False, 'reason': 'no_approval_for_candidate'} |

**评分维度（0–5 分，未知不填零）**

| 维度 | 权重 | 分数 | 依据 |
|---|---:|---:|---|
| 需求强度 | 20 | 5.0 | 22 distinct problems across 1 independent source groups |
| 付费证据 | 25 | 1.0 | market/pricing evidence exists but no direct A/B paid signal |
| 技术可行性 | 20 | 5.0 | 23 technical/data-availability evidence records |
| 竞争差异化 | 15 | 2.5 | 23 competitor/alternative records, 33 counterexamples |
| 持续使用 | 10 | 2.0 | retention/repeat-use assumption derived from market evidence; not verified by cohort data |
| 单位经济性 | 10 | 2.5 | 6 pricing/cost evidence records; profitability unverified |

**用户问题（真实快照证据）**
- [NONE] 100万成年人偷偷搜索的关键词曝光 100万成年人偷偷搜索的关键词曝光 — `ev_3ac769b9a70230` (xiaohongshu_note)
- [NONE] 刚刚,小红书发布2026年度关键词! 刚刚,小红书发布2026年度关键词! — `ev_aa89c9575ad7db` (xiaohongshu_note)
- [C] 每天分享一个自媒体运营热词——关键词 每天分享一个自媒体运营热词——关键词 — `ev_f7aaa52d3380b3` (xiaohongshu_note)
- [D] 为什么聚光投放很多关键词却只有一个词消耗 为什么聚光投放很多关键词却只有一个词消耗 — `ev_6018f482eb5897` (xiaohongshu_note)
- [NONE] 100个小红书成交关键词,直接套!速存 100个小红书成交关键词,直接套!速存 — `ev_fb15d9cd061ec5` (xiaohongshu_note)
- [NONE] 怎么用搜索词去做长尾词流量 怎么用搜索词去做长尾词流量 — `ev_d848271ab37862` (xiaohongshu_note)
- [NONE] 150个爆款标题关键词 写爆文必备!🔥 150个爆款标题关键词 写爆文必备!🔥 — `ev_9ce023735a3f75` (xiaohongshu_note)
- [NONE] 宝子们:200个爆款标题关键词🔥 宝子们:200个爆款标题关键词🔥 — `ev_12271bad8eda74` (xiaohongshu_note)
- … 另有 14 条，见证据索引

**付费证据与商业替代**
- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。
- 市场/竞品记录: \| B站 搜索(匿名) \| wbi 搜索接口,4 组关键词 \| 12 支高播放视频,最高 154 万播放 \| — `ev_5225b458cb65c5`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做 / 封面怎么做 \| 206 篇笔记(每组 24–28 篇) \| — `ev_cdceac7ce89256`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 缺口 \| 搜索词 \| GitHub 结果 \| — `ev_8811d64fc95718`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| — `ev_575fa4497061a7`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）
- 市场/竞品记录: \| 直播有流量但没起色,不会诊断 \| "直播没起色?先查这10个细节" \| 中,需扩大直播关键词再验证 \| — `ev_02c5c7af9734ed`（来源：archived_prior_research_report_scan，限制：secondary_report_content_not_independently_verified; same_prior_investigation_may_share_sampling_bia）

**技术可行性与数据边界**
- \| B站 搜索(匿名) \| wbi 搜索接口,4 组关键词 \| 12 支高播放视频,最高 154 万播放 \| — `ev_5225b458cb65c5_59a7eb`
- \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做 / 封面怎么做 \| 206 篇笔记(每组 24–28 篇) \| — `ev_cdceac7ce89256_bd2f91`
- \| 缺口 \| 搜索词 \| GitHub 结果 \| — `ev_8811d64fc95718_14850f`
- 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收入。 — `ev_12a5d373f397c2_f3b1d0`
- \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| — `ev_575fa4497061a7_bf1a5b`
- \| 直播有流量但没起色,不会诊断 \| "直播没起色?先查这10个细节" \| 中,需扩大直播关键词再验证 \| — `ev_02c5c7af9734ed_b49418`

**经济性**
- price=None, variable_cost=None, fixed_cost=None, unit_contribution=None, breakeven_customers=None
- 说明：model estimate only; not verified profitability；假设=[]。没有实际数据不得宣称盈利。

**反证 / 风险 / 未解决问题**
- \| B站 搜索(匿名) \| wbi 搜索接口,4 组关键词 \| 12 支高播放视频,最高 154 万播放 \| — `ev_5225b458cb65c5`
- \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做 / 封面怎么做 \| 206 篇笔记(每组 24–28 篇) \| — `ev_cdceac7ce89256`
- \| 缺口 \| 搜索词 \| GitHub 结果 \| — `ev_8811d64fc95718`
- \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| — `ev_575fa4497061a7`
- \| 直播有流量但没起色,不会诊断 \| "直播没起色?先查这10个细节" \| 中,需扩大直播关键词再验证 \| — `ev_02c5c7af9734ed`
- 此前判断“账号诊断基本没有项目”需要修正:扩大搜索词后找到了几个早期项目,但成熟度普遍很低。 — `ev_90a23cc889fc6c`
- 决策理由：G1 demand not met ({'distinct_problems': 22, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']})
- 未闭合门控：G1_demand
- 未闭合门控：G2_commercial
- 未闭合门控：G4_economics
- 未闭合门控：G5_review
- 未闭合门控：G6_human

**主控处理记录（含回退 gap / 预期证据 / 停止条件）**
- `2026-12-23T15:33:36` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 22, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:36` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 22, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` PAUSE VALIDATING→VALIDATING: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 22, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:33:37` EVIDENCE VALIDATING→DECIDED: G1 demand not met ({'distinct_problems': 22, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_gr \| gap: G1_demand; G2_commercial; G4_economics; G5_review; G6_human \| expected: new primary evidence \| stop: human decision
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 22, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source
- `2026-12-23T15:36:22` PAUSE DECIDED→DECIDED: no-progress limit: feedback rounds exhausted without closing gates \| gap: G1 demand not met ({'distinct_problems': 22, 'required_problems': 5, 'independent_source_groups': 1, 'required_source_groups': 2, 'source_groups': ['xiaohongshu']}) \| expected: new primary evidence outside imported snapshots \| stop: human decision or new authorized data source

## 七、证据索引（按候选、按来源类型）

### 7.1 真实证据按来源类型统计

| 平台/来源类型 | 条数 |
|---|---:|
| bilibili_comment | 23 |
| bilibili_video | 3 |
| other | 4 |
| report_archive | 114 |
| xiaohongshu_comment | 152 |
| xiaohongshu_note | 116 |

真实证据付费信号分级: C=7, D=88, NONE=317

### 7.2 证据明细（最多 200 条；完整数据见 state.sqlite）

| evidence_id | 候选 | 类型 | 平台 | 等级 | 独立性组 | 摘录 | 来源引用 |
|---|---|---|---|---|---|---|---|
| `ev_3ac769b9a70230` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 100万成年人偷偷搜索的关键词曝光 100万成年人偷偷搜索的关键词曝光 | https://www.xiaohongshu.com/explore/6a1d3de900000000070113eb |
| `ev_aa89c9575ad7db` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 刚刚,小红书发布2026年度关键词! 刚刚,小红书发布2026年度关键词! | https://www.xiaohongshu.com/explore/6b1a1536000000001203d29d |
| `ev_f7aaa52d3380b3` | C1 | xiaohongshu_note | xiaohongshu | C | xiaohongshu | 每天分享一个自媒体运营热词——关键词 每天分享一个自媒体运营热词——关键词 | https://www.xiaohongshu.com/explore/6b100f28000000002803c579 |
| `ev_6018f482eb5897` | C1 | xiaohongshu_note | xiaohongshu | D | xiaohongshu | 为什么聚光投放很多关键词却只有一个词消耗 为什么聚光投放很多关键词却只有一个词消耗 | https://www.xiaohongshu.com/explore/6b1552c9000000002503b14d |
| `ev_fb15d9cd061ec5` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 100个小红书成交关键词,直接套!速存 100个小红书成交关键词,直接套!速存 | https://www.xiaohongshu.com/explore/6a0f00ac00000000070241f9 |
| `ev_d848271ab37862` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 怎么用搜索词去做长尾词流量 怎么用搜索词去做长尾词流量 | https://www.xiaohongshu.com/explore/6a3d024b000000001700be0b |
| `ev_9ce023735a3f75` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 150个爆款标题关键词 写爆文必备!🔥 150个爆款标题关键词 写爆文必备!🔥 | https://www.xiaohongshu.com/explore/6ad316b0000000001203774f |
| `ev_12271bad8eda74` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 宝子们:200个爆款标题关键词🔥 宝子们:200个爆款标题关键词🔥 | https://www.xiaohongshu.com/explore/6a4fb7c1000000000803ff0b |
| `ev_686950fb88ece2` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 大数据100个流量密码关键词,你一定要知道 大数据100个流量密码关键词,你一定要知道 | https://www.xiaohongshu.com/explore/691fd414000000001f009b4e |
| `ev_1c714d4f8f8ea5` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 如何做好小红书关键词布局?一套方法搞定 如何做好小红书关键词布局?一套方法搞定 | https://www.xiaohongshu.com/explore/6adaf3cf000000002a03aa81 |
| `ev_e6215bcb972634` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 新人博主Day10 \| 起号不靠日更,靠埋关键词 新人博主Day10 \| 起号不靠日更,靠埋关键词 | https://www.xiaohongshu.com/explore/6b2a34a7000000001b02a47b |
| `ev_ece93642a54a42` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 2026下半年想快速起号,就是布局搜索关键词 2026下半年想快速起号,就是布局搜索关键词 | https://www.xiaohongshu.com/explore/6ab0ca720000000035024b35 |
| `ev_3241b45dcfba1f` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书搜索流量怎么做?关键词3步布局法 小红书搜索流量怎么做?关键词3步布局法 | https://www.xiaohongshu.com/explore/6b25140c000000000c00ced8 |
| `ev_a0e12107b4c608` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 盘活【搜索流量】,比日更重要100倍❗️ 盘活【搜索流量】,比日更重要100倍❗️ | https://www.xiaohongshu.com/explore/6b215438000000000901a389 |
| `ev_202887f7574519` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 120个小红书爆款关键词🔥 建议收藏 120个小红书爆款关键词🔥 建议收藏 | https://www.xiaohongshu.com/explore/6aa50fbc000000002600a111 |
| `ev_f48939a57b4be2` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 500个爆款标题关键词🔥让内容瞬间吸睛! 500个爆款标题关键词🔥让内容瞬间吸睛! | https://www.xiaohongshu.com/explore/68cd48990000000013005078 |
| `ev_51ab86c221a44c` | C1 | xiaohongshu_note | xiaohongshu | D | xiaohongshu | 标题没流量?收好这份爆款关键词清单 标题没流量?收好这份爆款关键词清单 | https://www.xiaohongshu.com/explore/6a7e8a5c000000002500e974 |
| `ev_87157d362215df` | C1 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 100个小红书爆款关键词🔥 建议收藏 100个小红书爆款关键词🔥 建议收藏 | https://www.xiaohongshu.com/explore/6a1f9bb6000000003601a432 |
| `ev_e93177eb6c84ce` | C1 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 为什么聚光投放很多关键词却只有一个词消耗 老师有两个问题想请教一下,第一个问题就是计划出现潜力标签的时候要不要去管它,每次不管它感觉计划都会出问题?第二个就是人群包设置很窄,可能就只有100万人不到, | https://www.xiaohongshu.com/explore/6b1552c9000000002503b14d#comment-0 |
| `ev_4050215627a4e5` | C1 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 为什么聚光投放很多关键词却只有一个词消耗 100万是有点偏少。 | https://www.xiaohongshu.com/explore/6b1552c9000000002503b14d#comment-1 |
| `ev_60f29f917cd5fa` | C1 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 为什么聚光投放很多关键词却只有一个词消耗 @点点 总结一下 | https://www.xiaohongshu.com/explore/6b1552c9000000002503b14d#comment-2 |
| `ev_adb4dfe34baea7` | C1 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 为什么聚光投放很多关键词却只有一个词消耗 聚光搜索计划选了上百个关键词却只有一个在消耗,核心原因有四点: 搜索千人千面:系统会根据用户画像差异化展示结果,不是所有词都能同时触达流量...完整回答 | https://www.xiaohongshu.com/explore/6b1552c9000000002503b14d#comment-3 |
| `ev_5225b458cb65c5` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| B站 搜索(匿名) \| wbi 搜索接口,4 组关键词 \| 12 支高播放视频,最高 154 万播放 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L9 |
| `ev_cdceac7ce89256` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做  | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L11 |
| `ev_8811d64fc95718` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 缺口 \| 搜索词 \| GitHub 结果 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L41 |
| `ev_12a5d373f397c2` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L58 |
| `ev_575fa4497061a7` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L68 |
| `ev_02c5c7af9734ed` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 直播有流量但没起色,不会诊断 \| "直播没起色?先查这10个细节" \| 中,需扩大直播关键词再验证 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L70 |
| `ev_90a23cc889fc6c` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | 此前判断“账号诊断基本没有项目”需要修正:扩大搜索词后找到了几个早期项目,但成熟度普遍很低。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L77 |
| `ev_d53c92a8fc407f` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L89 |
| `ev_5a6f8a8aaa4920` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 关键词与搜索流量诊断 \| 数据条件对普通 SMB 不成立,且聚光/千帆/第三方 SaaS 已覆盖核心功能 \| 淘汰 \| 不开发、不继续扩大采集 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L24 |
| `ev_d3fbb7d3403e17` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | ### 1. 关键词与搜索流量诊断 —— 淘汰 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L32 |
| `ev_e0124cd6e94eae` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 聚光搜索工具已提供关键词规划、上下游词、用户路径拓词、相关性预检和批量分析;千帆商机中心也覆盖热搜词、成交增速和关键词分析。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L37 |
| `ev_53fac6691fd30c` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 人工替代包括聚光代投、SEO 服务和获客陪跑,公开报价约 ¥2,000/月、¥3,980/60天及更高。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L38 |
| `ev_e308f8c9c1c0c9` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 千瓜 2021 年公开评论中的 ¥1,500/月是宽数据平台购买,不是关键词诊断;获客陪跑买的是人工结果交付,不是自动诊断订阅。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L43 |
| `ev_72230f022e67ee` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 搜索指数、搜索词报表、自然搜索词和真实曝光主要在聚光/创作者/千帆私密后台。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L47 |
| `ev_37d6d9063ea0aa` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 搜索词报表属于白名单;Marketing API 需要重点客户、销售审批,是否提供搜索词级明细未确认。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L48 |
| `ev_9d9d4e77292061` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 爬虫/截图无法可靠获得曝光、搜索词、粉丝画像和真实成交,且有平台合规风险。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L49 |
| `ev_d72049b066e903` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 官方工具已经覆盖泛关键词规划,通用大模型也能生成布局建议;剩余价值依赖授权数据、人工解释和账户级对账。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L50 |
| `ev_dd68216fa23977` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | **淘汰理由**:没有合法稳定的普通用户数据入口;核心功能已有官方/成熟第三方替代;直接付费证据为 0/5。除非先获得官方数据授权或成为聚光服务商,否则不具备可落地产品前提。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L52 |
| `ev_0af644d03452d1` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 千帆、蒲公英、直播和聚光之间存在官方承认的归因时间与口径差异;自动诊断若不做口径治理,容易输出错误结论。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L72 |
| `ev_6aa77cacf2f3a6` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 关键词 \| 官方规则和工具说明 \| 聚光 Marketing API、大客户/白名单 \| 创作者/千帆/聚光后台数据 \| 普通用户自然搜索词、真实曝光、搜索词级明细 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L120 |
| `ev_0b45584e704d9a` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | S03 只保存了官方链接和归纳表,没有保存逐页原始快照;因此其官方 API 结论保留“公开文档归纳、未做界面/生产调用核验”的限制。另有一处时态问题:聚光搜索模块是“预计 12 月 26 日下线”,不 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L124 |
| `ev_49866cd149327e` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 关键词 \| 理论上高 \| 理论上有,但数据入口不稳 \| 可扩展但需各平台授权 \| 高 \| 高 \| 只有授权数据/行业基准才有 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L130 |
| `ev_b1c8bb3471dd52` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - **D1 淘汰**:不再扩大关键词采集,不开发关键词诊断产品。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L138 |
| `ev_5225b458cb65c5_59a7eb` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| B站 搜索(匿名) \| wbi 搜索接口,4 组关键词 \| 12 支高播放视频,最高 154 万播放 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L9 |
| `ev_cdceac7ce89256_bd2f91` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 小红书 搜索(ego-browser,已登录态只读) \| 搜索页 DOM,8 组关键词:起号求助 / 限流怎么办 / 没流量求助 / 新手怎么变现 / 无货源求助 / 违规怎么办 / 选品怎么做  | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L11 |
| `ev_8811d64fc95718_14850f` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 缺口 \| 搜索词 \| GitHub 结果 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L41 |
| `ev_12a5d373f397c2_f3b1d0` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | 新增 16 组关键词:笔记没人看、账号被封/限流、关键词搜索流量、爆款选题、博主接单商单、带货佣金、直播、店铺发货售后、1688 铺货、矩阵、AI 写文案、视频搬运违规、账号定位、粉丝不涨、兼职真实收 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L58 |
| `ev_575fa4497061a7_bf1a5b` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 搜索流量不会做:关键词很多但只有一个词消耗/有曝光 \| "聚光搜索计划选了上百个关键词却只有一个在消耗";相关关键词笔记 45 篇 \| **比想象中更具体**,可做关键词布局/搜索词诊断 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L68 |
| `ev_02c5c7af9734ed_b49418` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 直播有流量但没起色,不会诊断 \| "直播没起色?先查这10个细节" \| 中,需扩大直播关键词再验证 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L70 |
| `ev_90a23cc889fc6c_c8a34c` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | 此前判断“账号诊断基本没有项目”需要修正:扩大搜索词后找到了几个早期项目,但成熟度普遍很低。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L77 |
| `ev_d53c92a8fc407f_9d6b22` | C1 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | 1. **最值得继续验证的产品机会**从泛“账号诊断”收窄为:关键词/搜索流量诊断、带货佣金链路解释、店铺履约/售后助手。它们都有明确的用户问题,不只是“想涨粉”。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L89 |
| `ev_5a6f8a8aaa4920_791eb2` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 关键词与搜索流量诊断 \| 数据条件对普通 SMB 不成立,且聚光/千帆/第三方 SaaS 已覆盖核心功能 \| 淘汰 \| 不开发、不继续扩大采集 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L24 |
| `ev_d3fbb7d3403e17_cc8110` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | ### 1. 关键词与搜索流量诊断 —— 淘汰 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L32 |
| `ev_e0124cd6e94eae_ff9ec3` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 聚光搜索工具已提供关键词规划、上下游词、用户路径拓词、相关性预检和批量分析;千帆商机中心也覆盖热搜词、成交增速和关键词分析。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L37 |
| `ev_53fac6691fd30c_bee5fc` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 人工替代包括聚光代投、SEO 服务和获客陪跑,公开报价约 ¥2,000/月、¥3,980/60天及更高。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L38 |
| `ev_e308f8c9c1c0c9_931b84` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 千瓜 2021 年公开评论中的 ¥1,500/月是宽数据平台购买,不是关键词诊断;获客陪跑买的是人工结果交付,不是自动诊断订阅。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L43 |
| `ev_72230f022e67ee_49b1e4` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 搜索指数、搜索词报表、自然搜索词和真实曝光主要在聚光/创作者/千帆私密后台。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L47 |
| `ev_37d6d9063ea0aa_bdc44a` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 搜索词报表属于白名单;Marketing API 需要重点客户、销售审批,是否提供搜索词级明细未确认。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L48 |
| `ev_9d9d4e77292061_107989` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 爬虫/截图无法可靠获得曝光、搜索词、粉丝画像和真实成交,且有平台合规风险。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L49 |
| `ev_d72049b066e903_67c2ea` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 官方工具已经覆盖泛关键词规划,通用大模型也能生成布局建议;剩余价值依赖授权数据、人工解释和账户级对账。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L50 |
| `ev_dd68216fa23977_4ce56e` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | **淘汰理由**:没有合法稳定的普通用户数据入口;核心功能已有官方/成熟第三方替代;直接付费证据为 0/5。除非先获得官方数据授权或成为聚光服务商,否则不具备可落地产品前提。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L52 |
| `ev_0af644d03452d1_10e901` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 千帆、蒲公英、直播和聚光之间存在官方承认的归因时间与口径差异;自动诊断若不做口径治理,容易输出错误结论。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L72 |
| `ev_6aa77cacf2f3a6_f75292` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 关键词 \| 官方规则和工具说明 \| 聚光 Marketing API、大客户/白名单 \| 创作者/千帆/聚光后台数据 \| 普通用户自然搜索词、真实曝光、搜索词级明细 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L120 |
| `ev_0b45584e704d9a_f41554` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | S03 只保存了官方链接和归纳表,没有保存逐页原始快照;因此其官方 API 结论保留“公开文档归纳、未做界面/生产调用核验”的限制。另有一处时态问题:聚光搜索模块是“预计 12 月 26 日下线”,不 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L124 |
| `ev_49866cd149327e_c3bc48` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 关键词 \| 理论上高 \| 理论上有,但数据入口不稳 \| 可扩展但需各平台授权 \| 高 \| 高 \| 只有授权数据/行业基准才有 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L130 |
| `ev_b1c8bb3471dd52_641546` | C1 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - **D1 淘汰**:不再扩大关键词采集,不开发关键词诊断产品。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L138 |
| `ev_cc3631f6ad973c` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书带货\|这6个品类,全年无淡季❗️ 小红书带货\|这6个品类,全年无淡季❗️ | https://www.xiaohongshu.com/explore/69c346340000000023025403 |
| `ev_68c6fb4e737531` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 好纠结,到底要不要做小红薯店铺? 要不要开先算一笔:平台佣金加支付费率大约吃 3% 到 5%,退货按 15% 留,投流另算。自有渠道的好处是数据在自己手里,代价是自己做内容和客服。先小批量跑 30 单 | https://www.xiaohongshu.com/explore/6b1fb0b1000000000f031eeb#comment-13 |
| `ev_b00e295f00cc73` | C2 | bilibili_video | bilibili | NONE | bilibili | B站创作者变现方式有哪些,bilibili收入盘点,哔哩哔哩一万播放有多少收益。自媒体人必会必知。 B站创作者变现方式有哪些,bilibili收入盘点,哔哩哔哩一万播放有多少收益。自媒体人必会必知。 | https://www.bilibili.com/video/BV1LX4y1Y7Q1 |
| `ev_ef3e52562f74e9` | C2 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV14B2QB3EEj 评论 带货也ok | https://www.bilibili.com/video/BV14B2QB3EEj#comment-076e1d869a |
| `ev_619dd89ea6d7a0` | C2 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1DbSPBXE4F 评论 我做跨境电商三年了,本身趋势不错,利润高,无货源模式很方便,投资小风险更小,从小白熬过来的,收益比打工强,新手开始最好有人带比自己摸索要更容易上岸,听别人说再 | https://www.bilibili.com/video/BV1DbSPBXE4F#comment-65688220fc |
| `ev_ffd3dfb631e769` | C2 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1Y3L36bECW 评论 应该是提现的时候,必须要缴纳保证金 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-6a0e392857 |
| `ev_bb06d2bb1db708` | C2 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1Y3L36bECW 评论 回复 @爱豆8985 : 就是说买家可以付款是吧,但是自己不能提现 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-43644824db |
| `ev_01d28665dd855d` | C2 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1Xmxt6NEVE 评论 还是要做适合自己的,有很多收益高的我就做不来很难上手,现在手机上做了一个简单的,但是每月只有两千多,下班时间玩玩,也还算可以了 | https://www.bilibili.com/video/BV1Xmxt6NEVE#comment-9cd1033c78 |
| `ev_1b1cc5aa6091e3` | C2 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1VKyVzQETU 评论 我这段时间一直坚持在做“淘薪玉”,上个月一看,实际收益有2100元。 | https://www.bilibili.com/video/BV1VKyVzQETU#comment-6e39822549 |
| `ev_1d27082beb962d` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 百粉也开爆富带货啦\|其实我不信\|但可以尝试 百粉也开爆富带货啦\|其实我不信\|但可以尝试 | https://www.xiaohongshu.com/explore/6a774d020000000005028ff0 |
| `ev_e09a56a58f90f0` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 手把手小红书达人佣金设置分享 手把手小红书达人佣金设置分享 | https://www.xiaohongshu.com/explore/66df20e1000000002603ffd5 |
| `ev_78ca6888e79d6f` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 短视频带货怎么选取佣金? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2 |
| `ev_6faf422b4218a9` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书真正赚钱的方式,不是带货佣金 小红书真正赚钱的方式,不是带货佣金 | https://www.xiaohongshu.com/explore/69dfb15000000000210064c9 |
| `ev_cf70c3f94ef85e` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 做小红书买手带货,这几个坑千万别踩💢 做小红书买手带货,这几个坑千万别踩💢 | https://www.xiaohongshu.com/explore/6b1d702f0000000029013e77 |
| `ev_64f1bcff3769ea` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书笔记带货,橱窗挂链接的保姆级教程! 小红书笔记带货,橱窗挂链接的保姆级教程! | https://www.xiaohongshu.com/explore/6ad9db550000000024039002 |
| `ev_957deda8a3365a` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 26年带货达人税务实操指南🔥 26年带货达人税务实操指南🔥 | https://www.xiaohongshu.com/explore/6a76c9d3000000002500a57c |
| `ev_e580777b5ddcaa` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书博主提现扣税新规详解来啦❗ 小红书博主提现扣税新规详解来啦❗ | https://www.xiaohongshu.com/explore/690f14de0000000004023caa |
| `ev_e5459b647ca14a` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 直播带货\|新手小白开播前8大准备流程🔥 直播带货\|新手小白开播前8大准备流程🔥 | https://www.xiaohongshu.com/explore/6ad5ba88000000002701c736 |
| `ev_75515a22403ff9` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书怎么样开通橱窗带货,新手教程 小红书怎么样开通橱窗带货,新手教程 | https://www.xiaohongshu.com/explore/6a01d318000000003503369d |
| `ev_dba56d216d9c0d` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 一个人怎样做直播带货呢? 一个人怎样做直播带货呢? | https://www.xiaohongshu.com/explore/6aa9654a000000000d02645f |
| `ev_469663af8e1078` | C2 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 还有人不知道小红书带货链接怎么挂? | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e |
| `ev_caa0098a8817c4` | C2 | xiaohongshu_comment | xiaohongshu | C | xiaohongshu | 短视频带货怎么选取佣金? 宝宝,我想问下已经连着四天每天都有一百多,但就是没佣金咋回事啊 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-0 |
| `ev_b540c242ddfec4` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 你这是自然流还是投流出单? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-1 |
| `ev_511e8ba446d67a` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 如何判断自己的账号适合自然流还是投流 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-2 |
| `ev_f60ccf8c7f1b54` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 不用判断,自然流很难做的,老达人都很少有自然流 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-3 |
| `ev_98c63ec0001a26` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 双佣金不联系商家去投流那自然流出单是按正常佣金算嘛 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-4 |
| `ev_03401b1b605c97` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 想做自然流建议选日常佣金就行,别选双佣金 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-5 |
| `ev_0805d5ac71bf2c` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 宝宝定向佣金的是不是要换专属新链接呀 不能用公开链接 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-6 |
| `ev_4390668b48b2a2` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? fufu我找了商家要专属链接,但是他们给投流佣金都是5%,这个不能涨吗?只能5%吗? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-7 |
| `ev_13e57294b04bc5` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 基本都是5%,有实力的话可以谈高 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-8 |
| `ev_6b202b62890e5f` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 短视频带货怎么选取佣金? 请问双佣金的形式 需要找厂家要定向链接吗 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-9 |
| `ev_6cc99ad3cb2b24` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 同问。就是双佣金里那个自然流佣还要不要问商家要定向啊? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-10 |
| `ev_9fabf81438c308` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 短视频带货怎么选取佣金? fufu我想问一下 我的商务说我这边设置了双佣金生效时间 所以无法给我投流 请问你知道是怎么回事吗[呃R] | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-11 |
| `ev_1d33de106a7172` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 他这意思就是还没到时间,到时间才能投 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-12 |
| `ev_51b4fb4449535e` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 团长那个抽成抽多少在哪里看呢 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-13 |
| `ev_0c7328badd8863` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 都是团长和商家才知道 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-14 |
| `ev_c01390d6ec31cc` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? fufu,你知道怎么不显示这个经营信息吗?我的主页莫名其妙就出现了这个。 我以为是达人都有,但是我发现我关注的一些对标账没有 上面会露出自己的手机号码(虽然中间几位数不显示) | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-15 |
| `ev_9612b8543484bd` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 没办法,除非不做带货了才能关,以后所有带货账号会逐步都显示的 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-16 |
| `ev_3c35d1dd352c90` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 短视频带货怎么选取佣金? 宝宝 不知道自己适合什么样的品怎么办 不知道带那种类型 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-17 |
| `ev_6db863a3c34f4f` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 这个都要去测的,不是一上来就能找到的,我一开始还有点抗拒拍人物出镜的品,结果拍了之后发现我爆单的品大部分都是人物出镜的 你现在不知道适合什么就先从你拍起来不吃力的品开始 ,或 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-18 |
| `ev_a0edde33fc8013` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 短视频带货怎么选取佣金? 你好,请问选品的时候不小心加了团长高佣链接,然后建联商家后,商家说我加了团长链接,商家链接被拦截了,这咋整?怎么样能够退掉团长? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-19 |
| `ev_7403853330c1e9` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 这种商家也没招,要么看看店里有没有同款产品的链接,没有就换品吧 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-20 |
| `ev_3b44e4d9dd4941` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? FUFU老师,我可能自己拍摄不行,我i想知道勤练混剪可以吗 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-21 |
| `ev_6415e720ebf5b3` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 混剪不建议,现在不好做了 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-22 |
| `ev_80bd17f825b383` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? fufu老师,我想知道这个活动佣金,后续商家是不是也可以随意更改呀,还是加到橱窗后,这个佣金就固定了 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-23 |
| `ev_0a552822cf64ca` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 没绑定UID的都可以改 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-24 |
| `ev_83f20232e27c86` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 短视频带货怎么选取佣金? 定向专属链接专属佣金的话是只能给一个达人是吗,其他达人能享受专属佣吗,我有一个款自己对接商家的,给我做的专属链接和佣金,但是我看有别的主播带的比我好,我在想会不会她也是给了高 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-25 |
| `ev_bd6e956a49fdac` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 所有达人都能,不是只给一个达人 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-26 |
| `ev_e32d0ea48cbb48` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 短视频带货怎么选取佣金? fufu 我想问问一个商品第一个视频商家投流了出单了,我再跟了几条视频,商家也说投流了,但后台显示未投流,而且后面跟的视频流量差,不怎么出单,这种情况该怎么办 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-27 |
| `ev_2053e32c1eb7bd` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 这种情况很常见,即使是大爆过的品也有这种情况,你这情况属于有出单但单量不多,不要按照原视频模板出新素材,修改视频形式、背景、文案继续出视频测 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-28 |
| `ev_18b84a229af502` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? uid和合作吗是啥@点点 我才970个粉丝 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-29 |
| `ev_349065244fb99b` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? UID 就是你的用户唯一标识号,在抖音/小红书等平台后台都能找到,相当于你的"账号身份证号",商家需要这个来绑定你的专属佣金。合作码 是平台生成的一个合作邀请码,用来...完 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-30 |
| `ev_296efef91537dd` | C2 | xiaohongshu_comment | xiaohongshu | C | xiaohongshu | 短视频带货怎么选取佣金? 宝宝 我每天都能出10个品左右,但是每个品只有1.2单,这种情况是跟还是测别的品 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-31 |
| `ev_db4bf1f1435167` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 一半车留给老品,剩下的测新品,已经过季的老品就不要继续拍了 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-32 |
| `ev_e45ccd59dc246e` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 普通人是不是选普通佣金和双佣金比较好? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-33 |
| `ev_67d75c3a41ce3a` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 短视频带货怎么选取佣金? fufu宝宝,你有没有遇到过这种情况啊,双佣金的品,同一单,刚出单的时候显示是自然流佣金,第二天再去看这一单就变成投流佣金了,这是为啥呢 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-34 |
| `ev_ab9d21cf30e547` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 没遇到过诶,可能是平台识别有延迟 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-35 |
| `ev_e8d0a492034058` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 视频挂车的品都要去谈佣金吗 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-36 |
| `ev_3d536be7cd7650` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 是的 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-37 |
| `ev_aed60092b4fc0c` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 昨天那个商家私自把我的定向佣金调了,有什么途径可以举报他吗,气死我了问他消息还不回 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-38 |
| `ev_d50f2bc4a6c74a` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 您好,没粉丝初期挂橱窗是不是先赚普通佣金,后面有实力了再去谈,还是一开始就能谈呀 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-39 |
| `ev_011199f44d7579` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 给达人绑定定向佣金或者普通佣金,是不是一样操作,都是在指定达人那里设置 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-40 |
| `ev_a12bc91c15ec96` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 专属佣金后面去哪里看,去那么上挂橱窗呢老师 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-41 |
| `ev_a6e455d6b21cf5` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 团长内邀开通,名额有限 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-42 |
| `ev_153893fbef802a` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 不挂车的素材,可以投流吗 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-43 |
| `ev_b0c8f1b01ac269` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 我的美甲美睫店想要挂靠链接卖,怎么弄呀 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-44 |
| `ev_2a4e8d19bf993a` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 学习了 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-45 |
| `ev_ec0601a1729aae` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? fufu你好,我是新手才拍了半个多月,有一个商家说让我直接拍视频,会给最高专属,这个意思是给定向佣吗?那我拍出来视频之后还是找他要定向佣链接吗? | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-46 |
| `ev_1d1e095d610b27` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? 对,账号信息发给他让他给你绑定UID就可以了,之后的视频就不用再一次次找定向了 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-47 |
| `ev_2a1b3e159df542` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 短视频带货怎么选取佣金? fufu,什么情况下会是商家给发千川授权,我选了双佣金商家那边说我这个已经自动授权了 | https://www.xiaohongshu.com/explore/6a9a4ad5000000002901aaf2#comment-48 |
| `ev_5f8f11d260941a` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 挂上了,没人买 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-0 |
| `ev_7b384690039ce8` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 肯定需要宣传的啦 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-1 |
| `ev_1cf6fea9a6f4fd` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 为什么我没有商品和门店的选项呢 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-2 |
| `ev_25f66470bed675` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 我的也是这样,只有商品这个选项,然后也没有我的选品和探店合作的选项 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-3 |
| `ev_016a1db5edd4b3` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 这个是挂上就好了不用管其他的吗 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-4 |
| `ev_a4c3fa2f12ac49` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 要发笔记哦 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-5 |
| `ev_5df5eefbe0b347` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 求粉丝群 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-6 |
| `ev_05a4f51d81f4f9` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 出单需要自己搞发货吗?还是只要挂链接卖就行? | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-7 |
| `ev_703966b232fe8e` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 前期需要 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-8 |
| `ev_aa413f42cafdb1` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 怎么来弄啊我也想挂。 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-9 |
| `ev_1e433ac91c7264` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 这个声音是原声吗,好好听是而且非常通透,可以说下是怎么录制的吗宝宝 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-10 |
| `ev_d7195cd17a6e13` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 就是手机原相机录制的 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-11 |
| `ev_a0153e3c0dc030` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 我挂上去说是发的作品和商品不符合,违规 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-12 |
| `ev_4d0e060b1a5e10` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 你的指甲和点的位置不一样 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-13 |
| `ev_ad94d743548b86` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 涨知识了 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-14 |
| `ev_34d167e04135f2` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 为什么 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-15 |
| `ev_9434100839a889` | C2 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 已经发表的笔记还能挂商品吗? | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-16 |
| `ev_19d4d611f9081d` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 请问有买手下单的话,我怎么可以看到详情 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-17 |
| `ev_5d50b065985837` | C2 | xiaohongshu_comment | xiaohongshu | D | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 来来来 来来来,不会漏掉一个好朋友 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-18 |
| `ev_677b21d536f0af` | C2 | xiaohongshu_comment | xiaohongshu | C | xiaohongshu | 还有人不知道小红书带货链接怎么挂? 自家种的脐橙,自然成熟🍊原汁原味不打吊瓶,全年人工除草。无重金属超标,无农药残留。 | https://www.xiaohongshu.com/explore/6af2f46c000000002b03251e#comment-19 |
| `ev_b24475b181cab8` | C2 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 带货有播放/有佣金疑问,但搞不懂自然流、双佣金、定向链接、合作码 \| "连着四天每天都有一百多,但就是没佣金";95 条评论中 20 条集中在佣金、专属链接、自然流/投流 \| **新增高价值痛点* | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L69 |
| `ev_be071a088cdf7a` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 带货佣金与收益诊断 \| 规则复杂且有真实困惑,但直接付费为 0;逐单佣金拆分和个人收益数据也未确认可稳定取得 \| 暂缓 \| 不做 SaaS;只有拿到真实买家/服务订单后再考虑人工对账服务验证 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L25 |
| `ev_45a855f79bf019` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | ### 2. 带货佣金与收益诊断 —— 暂缓,不做独立 SaaS | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L54 |
| `ev_2337b60bdbbd30` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 蒲公英、买手中心和千帆提供交易、结算和佣金相关能力。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L58 |
| `ev_854b64dc07b430` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 千瓜、灰豚、蝉妈妈等提供宽口径数据与选品/投放分析,但不是个人佣金到账诊断。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L59 |
| `ev_77c23e658433a3` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - “有播放没佣金”“双佣金/定向链接/团长抽成/提现延迟”等真实问题很多,但现有材料主要是 C/D 级人工投入和抱怨,不是窄产品购买。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L66 |
| `ev_bfeff624040933` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 结算公式、费率和周期有官方规则级证据。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L70 |
| `ev_9c53154b621dbc` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 订单和售后可通过电商开放平台授权 API 获取,但逐单佣金率、平台优惠拆分、综合服务费、个人买手收益字段未在公开文档确认。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L71 |
| `ev_62642deb5009a7` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| D2 \| 10 \| 0 \| 课程/陪跑、蝉妈妈、泛数据代做 \| 不支持佣金诊断付费 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L105 |
| `ev_8eee77778d357b` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 佣金 \| 结算公式、费率、归因规则 \| 订单/售后/财务 API、店铺 OAuth \| 买手钱包、个人收益、后台账单 \| 逐单佣金拆分、综合服务费字段、跨系统统一归因 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L121 |
| `ev_766a5049405e46` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 佣金 \| 结算周期性强 \| 理论上有,但口径治理难 \| 有价值但接入成本高 \| 中高 \| 高 \| 对账规则与授权连接器 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L131 |
| `ev_9c5b99599f1a07` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - **D2 暂缓**:不开发独立佣金诊断 SaaS。若要继续,先做人工对账/规则解释的付费实验,必须先拿到真实买家证据。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L139 |
| `ev_593b86cde16756` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | 2. D2 必须确认逐单佣金、退款、平台费用拆分字段能否合法取得;D3 必须确认服务商资质、OAuth 接入和规则维护成本。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L146 |
| `ev_b24475b181cab8_bca36c` | C2 | report_archive | report_archive:report_2026-12-19 | NONE | report_archive:report_2026-12-19 | \| 带货有播放/有佣金疑问,但搞不懂自然流、双佣金、定向链接、合作码 \| "连着四天每天都有一百多,但就是没佣金";95 条评论中 20 条集中在佣金、专属链接、自然流/投流 \| **新增高价值痛点* | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-19-xhs-painpoints-solutions.md#L69 |
| `ev_be071a088cdf7a_635423` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 带货佣金与收益诊断 \| 规则复杂且有真实困惑,但直接付费为 0;逐单佣金拆分和个人收益数据也未确认可稳定取得 \| 暂缓 \| 不做 SaaS;只有拿到真实买家/服务订单后再考虑人工对账服务验证 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L25 |
| `ev_45a855f79bf019_ea7cf0` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | ### 2. 带货佣金与收益诊断 —— 暂缓,不做独立 SaaS | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L54 |
| `ev_2337b60bdbbd30_ebafe9` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 蒲公英、买手中心和千帆提供交易、结算和佣金相关能力。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L58 |
| `ev_854b64dc07b430_b63cbe` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 千瓜、灰豚、蝉妈妈等提供宽口径数据与选品/投放分析,但不是个人佣金到账诊断。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L59 |
| `ev_77c23e658433a3_d7db06` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - “有播放没佣金”“双佣金/定向链接/团长抽成/提现延迟”等真实问题很多,但现有材料主要是 C/D 级人工投入和抱怨,不是窄产品购买。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L66 |
| `ev_bfeff624040933_bf314c` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 结算公式、费率和周期有官方规则级证据。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L70 |
| `ev_9c53154b621dbc_15f3f0` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - 订单和售后可通过电商开放平台授权 API 获取,但逐单佣金率、平台优惠拆分、综合服务费、个人买手收益字段未在公开文档确认。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L71 |
| `ev_62642deb5009a7_eb1f9a` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| D2 \| 10 \| 0 \| 课程/陪跑、蝉妈妈、泛数据代做 \| 不支持佣金诊断付费 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L105 |
| `ev_8eee77778d357b_29f781` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 佣金 \| 结算公式、费率、归因规则 \| 订单/售后/财务 API、店铺 OAuth \| 买手钱包、个人收益、后台账单 \| 逐单佣金拆分、综合服务费字段、跨系统统一归因 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L121 |
| `ev_766a5049405e46_20a636` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | \| 佣金 \| 结算周期性强 \| 理论上有,但口径治理难 \| 有价值但接入成本高 \| 中高 \| 高 \| 对账规则与授权连接器 \| | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L131 |
| `ev_9c5b99599f1a07_d7ee74` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | - **D2 暂缓**:不开发独立佣金诊断 SaaS。若要继续,先做人工对账/规则解释的付费实验,必须先拿到真实买家证据。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L139 |
| `ev_593b86cde16756_8faa5d` | C2 | report_archive | report_archive:report_2026-12-23 | NONE | report_archive:report_2026-12-23 | 2. D2 必须确认逐单佣金、退款、平台费用拆分字段能否合法取得;D3 必须确认服务商资质、OAuth 接入和规则维护成本。 | /Users/pengbin/.orca/bots/bot-3/reports/2026-12-23-xhs-commercial-opportunity-r3.md#L146 |
| `ev_cf638d48816561` | C3 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 干小红书无货源不赚钱?你就是被p了! 说到太对了,待发货这个东西隐患超级多 | https://www.xiaohongshu.com/explore/689ef188000000001c032d26#comment-12 |
| `ev_03ccf8be8f6dea` | C3 | xiaohongshu_comment | xiaohongshu | NONE | xiaohongshu | 新手小白如何请教如何选品 自己的工厂,基本上没啥退货! | https://www.xiaohongshu.com/explore/6afd0e53000000002a019484#comment-9 |
| `ev_e82be3351b81cf` | C3 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1DbSPBXE4F 评论 看了标题里这个从0到1,想说新手真别急着花钱买课,先开个店把上架发货走一遍比啥教程都管用。我自己做跨境也是这么摸过来的,有想了解怎么起步的可以来问我,踩过的坑 | https://www.bilibili.com/video/BV1DbSPBXE4F#comment-ea4582c80a |
| `ev_9b89fc277154e1` | C3 | bilibili_comment | bilibili | D | bilibili | B站视频 BV1Y3L36bECW 评论 小红书上面填写多多的单号是没问题的嘛 不是还 需要填写退货地址的嘛 要是客户 需要退货怎么办 就退到我们自己这边来了 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-087a305077 |
| `ev_f24486113d62c9` | C3 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1Y3L36bECW 评论 回复 @bili_21083831855 :没什么问题,需要退货的话让顾客联系客服退 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-7102cea37d |
| `ev_56b8fc74a3de82` | C3 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1Y3L36bECW 评论 填供应商的退货地址呗 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-462bdcd311 |
| `ev_426e5c0924e639` | C3 | bilibili_comment | bilibili | C | bilibili | B站视频 BV1Y3L36bECW 评论 回复 @bili_90991572135 :两个方法,一是找支持小红书面单/密文代发的货源下单;二是用分销工具。你要是继续手动复制的话大概率还是会出现隐私号面 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-28d2f7ce1a |
| `ev_14886318b12725` | C3 | bilibili_comment | bilibili | D | bilibili | B站视频 BV1Y3L36bECW 评论 那如果别人退货怎么办?还有平台给客户发信息怎么办?那不是穿帮了?[呲牙] | https://www.bilibili.com/video/BV1Y3L36bECW#comment-38af9560da |
| `ev_35b10f782f26d9` | C3 | bilibili_comment | bilibili | D | bilibili | B站视频 BV1Y3L36bECW 评论 回复 @快乐68988 :退货就正常退呗,平台一般不会给客户发信息的 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-d1bfa2eb82 |
| `ev_f26a11960255a4` | C3 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1Y3L36bECW 评论 退货呢? | https://www.bilibili.com/video/BV1Y3L36bECW#comment-ad89101d77 |
| `ev_c101c78195e69f` | C3 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1Y3L36bECW 评论 发货从别的平台购买直接填客户地址,快递单上不是印有平台名称吗 | https://www.bilibili.com/video/BV1Y3L36bECW#comment-71bbba391b |
| `ev_509716b16d4a6d` | C3 | bilibili_comment | bilibili | NONE | bilibili | B站视频 BV1VKyVzQETU 评论 现在单身经济,情侣用品[鼓掌]市场需求挺大的,我就是刚开始当副业做的,后面订单太多了忙不过来就转做全职了。主要是在家就行还没有那么多售后麻烦事不反感这类东西的 | https://www.bilibili.com/video/BV1VKyVzQETU#comment-6a1bc681aa |
| `ev_0c0902b025f3d8` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 挖偶时尚售后联系方式 挖偶时尚售后联系方式 | https://www.xiaohongshu.com/explore/6b2a5e6600000000280232a2 |
| `ev_36b61796fe2f27` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书发货考核红线,别等扣分了才看 小红书发货考核红线,别等扣分了才看 | https://www.xiaohongshu.com/explore/6ab0f25c0000000034015f15 |
| `ev_250e33d5bce84f` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 商家关店退款难\|我冷静维权,1000+全款秒 商家关店退款难\|我冷静维权,1000+全款秒 | https://www.xiaohongshu.com/explore/69b64427000000002200f480 |
| `ev_4697d94e7fe1d9` | C3 | xiaohongshu_note | xiaohongshu | NONE | xiaohongshu | 小红书虚拟电商,自动发货实操! 小红书虚拟电商,自动发货实操! | https://www.xiaohongshu.com/explore/6968dbe7000000000b01086b |
| … | | | | | | 其余 212 条省略 | |

## 八、淘汰原因

- 本轮没有候选触发最终淘汰。所有候选均保留为待验证/暂缓；这表示证据不足，不等于确认存在机会。

## 九、未解决问题与推荐下一步

### 9.1 未解决问题

- 已有历史报告结论（付费证据 0/20 direct、竞品价格、数据权限）尚未被本轮独立复核，均标记为 secondary/unverified。
- 没有任何一个候选获得≥2条直接映射到该产品的 A/B 级付费证据；真实付费意愿仍为 UNKNOWN。
- 真实 Orca worker 调度回调/会话恢复接口未确认；若需要真正多 Agent 实时调研，需 owner 批准后接入并重跑。
- 小红书登录态抓取未在新一轮执行；本轮只导入既有快照，不能代表当前实时搜索结果。
- 若人工批准继续：需为候选补充真实买家/订单/发票/续费证据、竞品公开价核验、官方权限包与成本核算。

### 9.2 推荐下一步

- C2 带货佣金与收益诊断: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- C3 店铺履约与售后助手: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- C4 账号综合诊断（备选）: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- C1 关键词与搜索流量诊断: `INSUFFICIENT_EVIDENCE` → `ADD_EVIDENCE`（需 owner 决策是否继续验证）
- 工程侧：将真实 Orca adapter 的 worker-start/结果回传接口按 Orca 官方版本核实后再启用；当前保持 BLOCKED。

## 十、待人工审批项

- 当前没有候选进入 WAIT_APPROVAL，因此没有可批准项。

> 审批命令是本地 CLI 操作约定，无法鉴别人工身份，不是安全边界；生产部署需独立权限控制。

## 十一、运行审计、命令与测试

- 预算: {"max_tasks": 80, "max_tool_calls": 500, "max_tokens": 500000, "max_cost_usd": 5.0, "reserve_for_review": 2}
- 预算使用: {"tasks": 42, "tool_calls": 42, "tokens": 0, "cost_usd": 0.0}
- 日志: `logs/run.log`（所有字段经脱敏: cookie/token/email/phone/长随机串）
- 状态库: `state.sqlite`；原始归档: `raw/`；标准化记录: `normalized/records.jsonl`
- 实际运行命令:
  - `python3 -m ode init --run-id first-trial-2026-12-23 --domain xhs-default --adapter data`
  - `python3 -m ode run --run-id first-trial-2026-12-23 --adapter data`
  - `python3 -m ode status --run-id first-trial-2026-12-23`
  - `python3 -m ode resume --run-id first-trial-2026-12-23 --adapter data`
  - `python3 -m ode report --run-id first-trial-2026-12-23 --with-audit --output reports/2026-12-23-ode-first-trial.md`
  - `python3 -W error::ResourceWarning -m unittest discover -s ode/tests -t .`
- 测试结果: Ran 56 tests in 5.841s | OK
  - `Ran 56 tests in 5.841s`
  - `OK`
- git status:
```text
## main...origin/main
?? .gitignore
?? README.md
?? bin/
?? ode/
?? pyproject.toml
?? reports/
```

