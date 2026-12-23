# ODE — 商业机会发现与验证引擎（busiIsbusi）

按 [`opportunity-discovery-workflow.md`](opportunity-discovery-workflow.md) 规范实现的本地单机
商业机会发现引擎：**Python 3 标准库优先 + SQLite + JSON Schema（stdlib 校验器）**，零第三方依赖，
只读调研、可中断恢复、配置化主题、人工审批门控。首个验证领域：小红书运营与副业。

> 当前范围：已批准的 **5x** 范围（2x 基础 + 动态反馈调度、独立评审/挑战、断点恢复、运行审计）。
> 引擎本身已由本任务授权开发；**任何商业产品开发/立项均未批准，也不会被自动触发**。

## 1. 快速开始

需要 Python ≥ 3.10，无需安装任何依赖（也不需要 `pip install`）。

```sh
cd /Users/pengbin/Documents/1.src/5-myselfware/busiIsbusi

# 1) 初始化（导入 /tmp 六个真实快照 + 归档两份历史报告；只读，不改原文件）
python3 -m ode init --run-id first-trial-2026-12-23 --domain xhs-default --adapter data

# 2) 运行动态反馈循环（data adapter：离线只读分析已导入快照）
python3 -m ode run --run-id first-trial-2026-12-23 --adapter data

# 3) 查看状态（阶段、候选、门控、证据、预算、阻塞、下一步）
python3 -m ode status --run-id first-trial-2026-12-23

# 4) 中断后恢复（回收过期租约、重试失败任务；不会重复入库）
python3 -m ode resume --run-id first-trial-2026-12-23 --adapter data

# 5) 生成报告（写入 report_hash，可复算）
python3 -m ode report --run-id first-trial-2026-12-23

# 6) 人工审批（仅对 WAIT_APPROVAL 且哈希匹配的候选有效；不自动进入 MVP）
python3 -m ode approve --run-id <run-id> --candidate <C1> --report-hash <hash> --note 'owner decision'
```

等价的脚本入口：`bin/ode <command> ...`（与 `python3 -m ode` 相同）。

也可作为模块/可编辑包使用；`pyproject.toml` 仅声明 stdlib 与 `ode` 控制台入口，不含任何依赖。

## 2. 命令说明

| 命令 | 作用 |
|---|---|
| `ode init --run-id <id> [--domain <name|path>] [--config <json>] [--adapter mock\|data\|orca\|harness] [--thresholds <json>] [--budget <json>] [--no-import]` | 初始化 run，归档真实快照并登记 SHA-256，生成 `manifest.json`，探测 Orca/Harness 能力（只读），进入 `DISCOVER` |
| `ode run --run-id <id> [--adapter ...] [--max-steps N] [--poll-interval S] [--dry-run]` | 运行动态反馈循环：校验结果/证据、去重入库、重评门控、追加补证/挑战/重试/淘汰 |
| `ode status --run-id <id>` | 当前阶段、候选状态与推荐、G1–G6、证据真实/mock 计数、预算、BLOCKED、历史、下一步 |
| `ode resume --run-id <id> [--adapter ...]` | 回收过期租约（标记 FAILED）、重试、继续未完成任务；重复结果按 `task_id`/`dedup_key` 幂等 |
| `ode report --run-id <id> [--with-audit] [--output <path>]` | 生成 Markdown 报告到 `ode/workspace/runs/<run_id>/reports/`，持久化 `report_hash`（自引用行规范化后可复算）；`--with-audit` 追加 git status/unittest 结果/命令审计，`--output` 同时写交付副本 |
| `ode approve --run-id <id> --candidate <C> --report-hash <h> [--note ...]` | 人工审批门控：校验候选处于 `WAIT_APPROVAL`、报告哈希匹配、硬门控未失败；只把候选置为 `APPROVED`，**不会自动进入 MVP** |
| `ode submit-result --run-id <id> --task-id <t> --result-file <json>` | 提交外部产出结果（完整 schema + provenance 校验；非法结果不写证据） |
| `ode list` | 列出 workspace 中的 runs |

公共选项：`--workspace <dir>`（默认 `ode/workspace/runs`，也可用环境变量 `ODE_WORKSPACE`）。
`--workspace` 同时接受 `ode/workspace` 与 `ode/workspace/runs` 两种写法（包含 `runs/` 的父目录会自动解析到 `runs/`），
因此 `python3 -m ode --workspace ode/workspace status --run-id ...` 与不带 `--workspace` 等价。

> 审批命令是**本地 CLI 操作约定，不是安全边界**：它无法鉴别人工身份；真实生产部署需独立权限控制。

## 3. 目录结构

```text
ode/
  config/
    default.json              # 阈值、预算、来源策略、adapter 开关、治理设置（带修改理由）
    domains/xhs-default.json  # 首个主题：4 个候选方向与关键词（K1-K4 / C1-C4）
    sources.json              # 导入源路径、采集时间、报告归档、r3 artifacts
    examples/                 # 主题切换、阈值覆盖、mock 通过场景示例
  adapters/
    base.py                   # Adapter 协议与 TaskResult
    data.py                   # 真实快照离线只读分析（不发起网络请求）
    mock.py                   # 确定性 mock：所有证据 mock=true / source_type=mock
    orca.py                   # 真实 Orca CLI 只读探针；执行显式 BLOCKED
    harness.py                # Harness 执行显式 BLOCKED
  schemas/                    # task / result / evidence / candidate / decision JSON Schema
  engine/
    constants.py              # 状态/角色/等级/默认阈值/权重
    util.py                   # 时间、哈希、URL 规范化、脱敏、prompt-injection 检测
    state_machine.py          # Run/Candidate 合法转移、回退要求、审批门控
    schemas.py                # stdlib JSON Schema 校验器
    db.py                     # SQLite schema、事务、幂等入库、租约、审批、事件
    config.py                 # 配置合并与 run 快照
    importer.py               # 原始文件归档（只读 0444）、归一化、跨轮去重
    evidence.py               # 证据构建、分级 A-D、去重键、provenance、恶意内容标记
    scoring.py                # 六维加权评分、覆盖率/区间、单位经济性公式
    gates.py                  # G1-G6 门控与决策聚合（硬门控不可被高分抵消）
    orchestrator.py           # 主控：动态反馈循环、补证/挑战/重试/淘汰、预算/超时/租约
    reporting.py              # Markdown 报告（规范第 12 节结构）
    logging_util.py           # 脱敏 JSONL 日志
  tests/                      # unittest 套件（56 项）
  workspace/runs/<run_id>/    # 运行时产物（已 .gitignore，含原始快照/xsec_token，仅本地）
    manifest.json
    raw/                      # 原始证据只读归档（0444）+ SHA-256
    normalized/               # records.jsonl / summary.json / dedup_report.json
    state.sqlite              # runs/tasks/results/evidence/decisions/approvals/events
    reports/                  # 阶段与最终报告
    logs/run.log              # 脱敏执行日志
bin/ode                       # 可执行包装（= python3 -m ode）
reports/                      # 首次试跑报告交付副本（见 reports/）
pyproject.toml
```

## 4. 状态机

Run：
`INIT → DISCOVER → CLUSTER → VALIDATE → REVIEW → DECIDE → WAIT_APPROVAL → MVP_VALIDATION → CLOSED`
终态 `REJECTED`、`CLOSED`；可恢复 `PAUSED`、`BLOCKED`。

Candidate：
`DISCOVERED → VALIDATING → REVIEW_PENDING → DECIDED → WAIT_APPROVAL → APPROVED → MVP_VALIDATION → CLOSED`
`VALIDATING/DECIDED/WAIT_APPROVAL` 可直接 `REJECTED`。进入 `MVP_VALIDATION` 必须满足
`status == WAIT_APPROVAL` 且存在与当前 `report_hash` 匹配的有效人工审批（`assert_enters_mvp`）。

回退（如 `REVIEW → VALIDATE`、`DECIDE → VALIDATE`、`VALIDATE → CLUSTER`）必须记录
`gap`、`expected_evidence`、`stop_condition`，否则抛 `TransitionError`。

## 5. 动态反馈规则（非一次性派发）

主控每批结果入库后重新评估证据缺口与门控，再决定 `dispatch / clarify / challenge / retry / stop`：

- **补证**：G1 不足（去重问题 <5 或独立来源组 <2）→ 追加 collector；G2 A/B 信号 <2 → 追加 market；
  G3/G4 缺失 → 追加 technical。每次追加都写 `events.feedback_task`（含 `trigger_task_id`、新任务、
  `gap`、`expected_evidence`、`stop_condition`）与 `decisions`。
- **挑战**：独立评审 `VETO/CONDITIONAL` → 追加隔离 reviewer 任务（仅引用 `evidence_refs`，不继承
  研究者结论）；主控必须记录处理理由才能进入 `DECIDE`。
- **重试**：任务 `FAILED/BLOCKED`、`attempt ≤ max_retries(2)` → 同角色生成下一次 attempt；
  过期 lease 先回收为 `FAILED` 再重试。
- **淘汰**：硬门控（G3 数据不可得且无合规替代等）→ `REJECTED`，记录原因与反证，不允许高分抵消。
- **停止**：每候选最多 3 轮补证、每任务最多 2 次重试、并发 3、单任务 20 分钟、单次运行 120 分钟、
  `max_tasks_per_run` 与预算上限；预算不足/超时 → `PAUSED`。无新证据重复不计进展，达到上限记录
  `no_progress_pause`。

## 6. 评分与门控（规范第 8–9 节）

- 维度与权重：需求强度 20、付费证据 25、技术可行性 20、竞争差异化 15、持续使用 10、单位经济性 10。
- 各项 0–5 分；**未知项不填零**：报告 `coverage`、`score`（已知维度折算）、`min_possible_score`–`max_possible_score`。
- 默认阈值：全部维度有证据且 ≥75 才建议 GO；55–74 补证；<55 NO-GO（均可在 config 覆盖并记录理由）。
- G1 需求（≥5 去重问题 + ≥2 独立来源组）、G2 商业（≥2 独立 A/B 信号 + 竞品/替代/差评调查）、
  G3 技术（字段/授权/稳定性/规则/准确性/许可，硬阻断）、G4 经济性（价格/成本区间、单位贡献、
  盈亏平衡客户数；无实际数据不得宣称盈利）、G5 独立评审、G6 人工审批。
- 硬门控失败不能用高需求/高分抵消；没有真实付款证据不得声称付费已验证。

## 7. 真实 / mock / BLOCKED 边界

| 组件 | 状态 | 说明 |
|---|---|---|
| 数据导入 `data` adapter | **真实、只读、离线** | 读取本机已有 `/tmp` 快照与两份历史报告；不发起网络请求、不调用生产 API |
| Orca adapter | 真实探针；执行 **BLOCKED** | 只读探测 `orca --version` / `orca orchestration --help`；不虚构 worker 调度、回调或会话恢复接口，不自动派生子 worker |
| Harness adapter | **BLOCKED** | 未确认任务协议/回调/会话恢复接口，不启动子进程 |
| mock adapter | **MOCK** | 确定性离线模拟；所有证据 `mock=true` + `source_type=mock` + `MOCK_DATA_NOT_REAL_RESEARCH`；不计入真实结论 |
| 外部写操作 | **未实现/禁止** | 不发帖、评论、私信、交易、不自动立项、不改全局配置 |

历史报告中的结论（如 20 条 A/B 对收窄产品映射 0 direct）在引擎中标记为
`secondary_report_content_not_independently_verified`，**不是本轮独立核验**。

## 8. 首次试跑（已有两轮小红书数据）

运行（已写入 `ode/workspace/runs/first-trial-2026-12-23/`）：

```sh
python3 -m ode init  --run-id first-trial-2026-12-23 --domain xhs-default --adapter data
python3 -m ode run   --run-id first-trial-2026-12-23 --adapter data
python3 -m ode status --run-id first-trial-2026-12-23
python3 -m ode report --run-id first-trial-2026-12-23 --with-audit --output reports/2026-12-23-ode-first-trial.md
```

导入事实（由原始 JSON 统计，非报告转述）：

- `xhs_search.json`：8 组关键词、206 卡片、192 唯一笔记 ID；
  `xhs_search_round2.json`：16 组关键词、407 卡片、389 唯一笔记 ID
  （2026-12-19 报告正文只列 15 组，已记录差异；原始 JSON 为 16 组）。
- `xhs_comments.json`：14 篇、9 篇有评论、229 条；`xhs_comments_round2.json`：16 篇、9 篇有评论、95 条。
- `videos.json`：12 支视频（3 组关键词）；`comments.json`：621 条评论（8 支视频）。
- 归一化唯一记录 1381 条；原始归档 6 个文件均记录 SHA-256，缺失源 0。

试跑结果：`stage=DECIDE`、42 tasks（12 初始 + 30 由结果/评审触发的 feedback）、42 results、
412 条真实 evidence、mock=0、72 decisions、188 events。四个候选均为
`DECIDED / INSUFFICIENT_EVIDENCE`（score 61.5，coverage 100%）：

- C1 关键词与搜索流量诊断：G1 FAIL（22 问题但独立来源组仅 1/2）、G2 FAIL（A/B 0/2）、G3 PASS、G4/G5 CONDITIONAL
- C2 带货佣金与收益诊断：G1 PASS（90 问题/2 源）、G2 FAIL（A/B 0/2）、G3 PASS、G4/G5 CONDITIONAL
- C3 店铺履约与售后助手：G1 PASS（32 问题/2 源）、G2 FAIL（A/B 0/2）、G3 PASS、G4/G5 CONDITIONAL
- C4 账号综合诊断（备选）：G1 PASS（156 问题/2 源）、G2 FAIL（A/B 0/2）、G3 PASS、G4/G5 CONDITIONAL

结论：无候选满足 G2 直接付费门槛，因此**无 GO、无 WAIT_APPROVAL、无自动立项**；未伪造付费证据。
完整报告：`ode/workspace/runs/first-trial-2026-12-23/reports/report-first-trial-2026-12-23.md`
与交付副本 `reports/2026-12-23-ode-first-trial.md`。

## 9. 切换主题

1. 新建 `ode/config/domains/<topic>.json`（可复制 `ode/config/examples/custom-domain.example.json`），
   定义 `keywords`（每项含 `id/candidate_id/title/problem_summary/keywords/query_templates`）。
2. `python3 -m ode init --run-id <id> --domain <topic> ...`；`--domain` 也可直接传 JSON 绝对路径。
3. 数据源在 `ode/config/sources.json` 中配置；缺失文件会被记录为 `missing`，不生成伪造数据。
4. 阈值/预算可通过 `--thresholds/--budget/--config` 覆盖并写入 run 快照。

## 10. 测试

```sh
python3 -m unittest discover -s ode/tests -t . -v
```

覆盖：状态转换（合法/非法/回退/审批）、schema 无效协议、证据去重与 provenance、评分未知不填零、
G1–G6 门控与硬阻断、动态反馈追加任务（含 `parent_task_id`）、独立评审 VETO、审批阻断（未生成报告/
错误 hash/非 WAIT_APPROVAL → 拒绝；正确 hash 只到 APPROVED 不进 MVP）、恢复幂等（重复 run/resume/
重复 submit 不增行）、租约超时重试、预算耗尽 PAUSED、缺失数据、恶意网页指令仅作数据、脱敏日志、
CLI 全流程、自定义主题切换。

## 11. 已知限制与未完成项

- 真实 Orca worker 调度/回调/会话恢复接口未确认 → `orca` 执行 **BLOCKED**；`harness` **BLOCKED**。
  真实多 Agent 动态调研闭环尚未完成；当前反馈循环由 `data`/`mock` 离线驱动。
- 本轮未发起任何新的网络检索/登录态抓取；真实数据来自 2026-12-19/22 快照与历史报告，存在时间窗偏差。
- 真实数据 run 的独立评审是自动化检查清单（非独立 LLM/人工评审），已在证据 `limitations` 中标明；
  历史报告结论未独立核验。
- 真实数据 run 未形成任何 A/B 直接付费证据；G4 经济性缺价格/成本参数，未计算盈利。
- 原始快照中的 `xsec_token` 保留在只读 `raw/` 归档中（`ode/workspace/` 已 `.gitignore`，不推送）；
  规范化记录、证据、日志和报告均不包含 token。
- `approve` 是 CLI 操作约定，不鉴别人工身份，不是安全边界；生产部署需独立权限控制。

