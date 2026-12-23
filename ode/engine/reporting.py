"""Markdown report generation for ODE runs (workflow section 12)."""

from __future__ import annotations

import json
import os
from typing import Any

from . import constants as C
from .evidence import evidence_coverage_stats, separate_real_and_mock
from .util import iso, markdown_escape_data, redact_text, sha256_text


def _status_badge(status: str) -> str:
    return status


def _fmt_score(value: Any) -> str:
    if value is None:
        return "UNKNOWN"
    if isinstance(value, float):
        return f"{value:.1f}"
    return str(value)


def _stage_line(stage: str) -> str:
    order = [C.INIT, C.DISCOVER, C.CLUSTER, C.VALIDATE, C.REVIEW, C.DECIDE, C.WAIT_APPROVAL, C.MVP_VALIDATION, C.CLOSED]
    if stage in {C.REJECTED, C.PAUSED, C.BLOCKED}:
        return f"{stage} (recoverable/side state)"
    return " → ".join(stage if s == stage else s.lower() for s in order if order.index(s) <= order.index(stage))


def _group_by(evidence: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups = {"problem": [], "paid": [], "market": [], "technical": [], "economics": [], "counter": [], "review": []}
    for ev in evidence:
        claims = set(ev.get("claim_ids") or [])
        if "counter" in claims or "counterexample" in claims:
            groups["counter"].append(ev)
        if "review" in claims:
            groups["review"].append(ev)
        if "market" in claims or "competitor" in claims:
            groups["market"].append(ev)
        if "technical" in claims:
            groups["technical"].append(ev)
        if "economics" in claims or "pricing" in claims:
            groups["economics"].append(ev)
        if "paid" in claims or ev.get("signal_grade") in C.AB_GRADES:
            groups["paid"].append(ev)
        if ("problem" in claims or "pain" in claims) and ev.get("signal_grade") not in C.AB_GRADES:
            groups["problem"].append(ev)
    return groups


def build_report(
    *,
    db: Any,
    run: dict[str, Any],
    evaluations: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
    test_results: dict[str, Any] | None = None,
    git_status: str | None = None,
    command_log: list[str] | None = None,
    report_hash_override: str | None = None,
) -> str:
    run_id = run["run_id"]
    candidates = db.list_candidates(run_id)
    tasks = db.list_tasks(run_id)
    results = db.list_results(run_id)
    evidence = db.list_evidence(run_id)
    decisions = db.list_decisions(run_id)
    events = db.list_events(run_id)
    approvals = db.list_approvals(run_id)
    split = separate_real_and_mock(evidence)
    coverage = evidence_coverage_stats(evidence)
    real_cov = evidence_coverage_stats(split["real"])
    mock_cov = evidence_coverage_stats(split["mock"])
    blocked_tasks = [t for t in tasks if t["status"] == C.TASK_BLOCKED]
    budget_used = run.get("budget_used") or {}
    blocked_adapters = manifest.get("blocked_adapters", {})
    missing_data = manifest.get("missing_data", [])
    normalization = manifest.get("real_data", {}).get("normalization", {})

    lines: list[str] = []
    add = lines.append
    add(f"# 商业机会发现引擎（ODE）首次试跑报告 · {run['domain']}")
    add("")
    add(f"- run_id: `{run_id}`")
    generated_at = manifest.get("created_at") or run.get("updated_at") or iso()
    add(f"- 生成时间: {generated_at}")
    add(f"- 当前阶段: `{run['stage']}`（{_stage_line(run['stage'])}）")
    report_hash_display = report_hash_override if report_hash_override is not None else (run.get("report_hash") or "(pending)")
    add(f"- 报告哈希: `{report_hash_display}`")
    add("- 报告哈希口径: 将本行报告哈希替换为 `(pending)` 后，对整份 Markdown 取 SHA-256")
    add(f"- 真实数据 / mock / BLOCKED 边界: 真实={coverage['real']} 条，mock={coverage['mock']} 条，BLOCKED 任务={len(blocked_tasks)} 个")
    add("")

    # ---------------- 1. Executive summary ----------------
    add("## 一、执行摘要")
    add("")
    add(f"- 本轮共 {len(candidates)} 个候选方向、{len(tasks)} 个任务、{len(results)} 个已入库结果、{len(evidence)} 条证据、{len(decisions)} 条决策记录、{len(approvals)} 条人工审批。")
    rec_counts: dict[str, int] = {}
    for ev in evaluations.values():
        rec = ev["decision"]["recommendation"]
        rec_counts[rec] = rec_counts.get(rec, 0) + 1
    add("- 决策汇总: " + "，".join(f"{k}={v}" for k, v in sorted(rec_counts.items())))
    add("- 关键结论：真实试跑基于已有两轮小红书/B站快照与两份历史报告，**这些历史结论不是本轮独立核验**；未发起新的网络补证。")
    add("- 重要限制：当前环境中真实 Orca worker 回调/会话恢复接口未确认，Harness 执行未确认，二者均标记 **BLOCKED**；mock adapter 结果仅用于工程验证，不冒充真实调研。")
    add("")

    # ---------------- 2. Sampling and limitations ----------------
    add("## 二、采样方法与限制")
    add("")
    add("### 2.1 导入的真实数据源")
    add("")
    add("| 来源 | 状态 | SHA-256 | 大小 | 采集时间 | 归一化统计 |")
    add("|---|---|---|---:|---|---|")
    raw_sources = manifest.get("real_data", {}).get("sources", [])
    stats = normalization.get("sources", {})
    for src in raw_sources:
        st = stats.get(src["id"], {})
        detail_bits = []
        for key in ("keywords", "cards", "unique_note_ids", "unique_authors", "note_entries", "entries_with_comments", "comments_total", "unique_comments", "videos", "unique_bvids", "videos_covered"):
            if key in st:
                detail_bits.append(f"{key}={st[key]}")
        detail = "; ".join(detail_bits) if detail_bits else st.get("status", "n/a")
        add(f"| {src['id']} ({src.get('kind','')}) | {src.get('status')} | `{str(src.get('sha256') or '-')[:16]}` | {src.get('size_bytes') or '-'} | {src.get('captured_at') or '-'} | {detail} |")
    add("")
    if missing_data:
        add("**缺失数据源**：")
        for item in missing_data:
            add(f"- `{item.get('id')}`: {item.get('path')} — {item.get('reason')}")
        add("")
    add("### 2.2 已知偏差与限制")
    add("")
    for item in normalization.get("limitations", []):
        add(f"- {item}")
    add("- 两轮小红书关键词：第一轮 8 组、第二轮 16 组（原始 JSON 确认 16 组；2026-12-19 报告正文只列 15 组，差异已在数据说明中记录）。")
    add("- 报告中引用的竞品价格、官方规则与付费分级来自历史报告/观察快照，未经本轮重新访问页面核验；搜索关键词命中频次不能外推为市场份额。")
    add("- 第二轮评论 16 篇中 7 篇 `cmts` 为空、第一轮 14 篇中 5 篇为空；缺失按缺失记录，不补造。")
    add("- 评论作者字段缺失，独立作者数只能按笔记作者/平台下限统计；`,/tmp` 抓取时间与报告时间窗不完全一致。")
    add("")
    add("### 2.3 原始归档与只读保证")
    add("")
    add(f"- 归档目录: `{manifest.get('run_id')}/raw/`，原始文件只读保存并记录 SHA-256；两份报告和 r3 artifacts 仅登记哈希，未修改原文件。")
    for rep in manifest.get("real_data", {}).get("reports", []):
        add(f"- 报告 `{rep['id']}`: {rep.get('status')}，独立性: **未独立核验**（secondary_report_archive_not_independently_verified）")
    add("")

    # ---------------- 3. Architecture / adapter boundary ----------------
    add("## 三、真实 / mock / BLOCKED 边界")
    add("")
    add("| 组件 | 真实状态 | 说明 |")
    add("|---|---|---|")
    add("| 本地数据导入 | 真实（只读快照） | 读取 /tmp 六个原始文件，计算 SHA-256、记录采集时间、归一化去重 |")
    add("| 数据适配器 `data` | 真实（离线、只读） | 对快照做关键词分析和证据登记，不做任何网络请求、不调用生产 API |")
    add("| Orca adapter | 真实探针 / 执行 BLOCKED | 只读探测 `orca --version` 与 `orca orchestration --help`；不虚构 worker 调度回调 |")
    add("| Harness adapter | BLOCKED | 未确认执行协议/回调/会话恢复接口，未启动子进程 |")
    add("| mock adapter | MOCK | 确定性离线模拟，所有 mock 证据 `mock=true`、`source_type=mock`，不计入真实证据结论 |")
    add("| 外部写入（发帖/评论/私信/交易/立项） | 未实现（禁止） | 仅读、离线、审批门控 |")
    add("")
    for name, probe in blocked_adapters.items():
        add(f"- **{name}** probe: available={probe.get('available')}, version={probe.get('version')}, "
            f"commands={probe.get('detected_commands')}, dispatch={probe.get('can_dispatch_subworker_from_worker')}, "
            f"callback_verified={probe.get('callback_contract_verified')}, session_resume_verified={probe.get('session_resume_contract_verified')}")
    if blocked_tasks:
        add("")
        add("**BLOCKED 任务（真实执行未完成）**：")
        for t in blocked_tasks[:20]:
            add(f"- `{t['task_id']}` [{t['role']}] candidate={t['candidate_id']}: {t['objective']}")
    add("")

    # ---------------- 4. Dynamic feedback trace ----------------
    add("## 四、主控动态反馈与可追溯闭环")
    add("")
    add("主控在每批结果入库后重新评估证据缺口与门控，而不是一次性派发全部任务。以下为持久化事件轨迹：")
    add("")
    feedback_kinds = ("task_enqueued", "task_dispatched", "result_ingested", "feedback_task", "feedback_retry", "no_feedback_tasks", "no_progress_pause", "result_invalid", "result_duplicate")
    feedback_events = [e for e in events if e["kind"] in feedback_kinds]
    add("| 时间 | 事件 | 候选 | 触发任务 | 新任务/说明 |")
    add("|---|---|---|---|---|")
    for ev in feedback_events[:80]:
        p = ev["payload"]
        cand = p.get("candidate_id", "-")
        trigger = p.get("trigger_task_id") or p.get("parent_task_id") or "-"
        desc = p.get("new_task_id") or p.get("task_id") or ""
        if ev["kind"] == "feedback_task":
            desc = f"{p.get('new_task_id')} [{p.get('role')}] {p.get('action')} — {p.get('reason','')[:70]}"
        elif ev["kind"] == "feedback_retry":
            desc = f"{p.get('new_task_id')} (retry)"
        elif ev["kind"] == "task_enqueued":
            desc = f"{p.get('task_id')} [{p.get('role')}] {p.get('reason')}"
        elif ev["kind"] == "task_dispatched":
            desc = f"{p.get('task_id')} via {p.get('adapter')}"
        elif ev["kind"] == "result_ingested":
            desc = f"{p.get('task_id')} status={p.get('status')} new_evidence={p.get('new_evidence')} duplicates={p.get('duplicate_evidence')}"
        add(f"| {ev['created_at'][:19]} | {ev['kind']} | {cand} | {trigger} | {markdown_escape_data(desc)} |")
    add("")
    feedback_tasks = [t for t in tasks if t.get("proposed_by_task_id")]
    add(f"- 由前序结果/评审触发的追加任务数: **{len(feedback_tasks)}**")
    for t in feedback_tasks[:20]:
        add(f"  - `{t['task_id']}` [{t['role']}] candidate={t['candidate_id']} parent={t.get('parent_task_id')} attempt={t['attempt']}")
    add("")

    # ---------------- 5. Candidate ranking ----------------
    add("## 五、候选排名")
    add("")
    add("| 排名 | 候选 | 标题 | 状态 | 推荐 | 总分 | 覆盖率 | 可能分数区间 | 硬门控 |")
    add("|---:|---|---|---|---|---:|---:|---|---|")
    def _rank_key(cand: dict[str, Any]) -> tuple[Any, ...]:
        ev = evaluations[cand["candidate_id"]]
        gates = ev["gates_result"]["gates"]
        passed = sum(1 for g in gates.values() if g["status"] in {C.GATE_PASS, C.GATE_PASS_WITH_LIMITS})
        rec_order = {"GO": 0, "WAIT_APPROVAL": 0, "VALIDATE": 1, "INSUFFICIENT_EVIDENCE": 1, "NEEDS_REVIEW": 2, "NO_GO": 3, "REJECTED": 4}
        return (rec_order.get(ev["decision"]["recommendation"], 5), -passed, -(ev["scorecard"].get("score") or -1), cand["candidate_id"])

    ranked = sorted(candidates, key=_rank_key)
    for idx, cand in enumerate(ranked, start=1):
        ev = evaluations[cand["candidate_id"]]
        sc = ev["scorecard"]
        hard = ", ".join(ev["gates_result"].get("hard_failures") or []) or "none"
        add(f"| {idx} | {cand['candidate_id']} | {markdown_escape_data(cand['title'])} | {cand['status']} | {ev['decision']['recommendation']} | "
            f"{_fmt_score(sc.get('score'))} | {sc.get('coverage', 0):.0%} | {sc.get('min_possible_score')}–{sc.get('max_possible_score')} | {hard} |")
    add("")

    # ---------------- 6. Per-candidate details ----------------
    add("## 六、逐候选分析")
    add("")
    for cand in ranked:
        cid = cand["candidate_id"]
        ev = evaluations[cid]
        sc = ev["scorecard"]
        dec = ev["decision"]
        gates = ev["gates_result"]["gates"]
        cand_ev = db.list_candidate_evidence(cid)
        groups = _group_by(cand_ev)
        add(f"### {cid} · {cand['title']}")
        add("")
        add(f"- 问题定义：{cand['problem_summary']}")
        add(f"- 关键词：{', '.join(cand['keywords'])}")
        add(f"- 候选状态：`{cand['status']}`；结论：**{dec['recommendation']}**；下一步：`{dec['next_action']}`")
        add(f"- 评分：{_fmt_score(sc.get('score'))} / 100（覆盖率 {sc.get('coverage', 0):.0%}，可能区间 {sc.get('min_possible_score')}–{sc.get('max_possible_score')}，已知维度折算 {_fmt_score(sc.get('known_only_score'))}）")
        add("")
        add("**门控状态**")
        add("")
        add("| 门控 | 状态 | 关键依据 |")
        add("|---|---|---|")
        for gname, gate in gates.items():
            det = gate["details"]
            if gname == "G1_demand":
                detail = f"去重问题 {det['distinct_problems']}/{det['required_problems']}，来源组 {det['independent_source_groups']}/{det['required_source_groups']}（{','.join(det['source_groups']) or '无'}）"
            elif gname == "G2_commercial":
                detail = f"A/B 信号 {det['ab_signals']}/{det['required_ab_signals']}，市场证据 {det['market_evidence']}，反证 {det['counterexamples']}，缺口 {det.get('unsolved_gaps')}"
            elif gname == "G3_technical":
                detail = f"技术证据 {det['technical_evidence']}，硬阻断={det['hard_block']} {det.get('hard_block_reason','')}"
            elif gname == "G4_economics":
                detail = f"经济性证据 {det['economics_evidence']}，缺口 {det.get('unsolved_gaps', [])}"
            elif gname == "G5_review":
                detail = f"verdict={det['review_verdict']}，notes={'; '.join(det['review_notes'])[:120]}"
            else:
                detail = f"approval={det['approval']}"
            add(f"| {gname} | {gate['status']} | {markdown_escape_data(detail)} |")
        add("")
        add("**评分维度（0–5 分，未知不填零）**")
        add("")
        add("| 维度 | 权重 | 分数 | 依据 |")
        add("|---|---:|---:|---|")
        for dim, entry in sc["dimensions"].items():
            add(f"| {entry.get('label', dim)} | {entry.get('weight')} | {_fmt_score(entry.get('score'))} | {markdown_escape_data(entry.get('rationale',''))} |")
        add("")
        add("**用户问题（真实快照证据）**")
        problem_ev = groups["problem"]
        if problem_ev:
            for item in problem_ev[:8]:
                add(f"- [{item.get('signal_grade')}] {markdown_escape_data(item.get('excerpt','')[:160])} — `{item.get('evidence_id')}` ({item.get('source_type')})")
            if len(problem_ev) > 8:
                add(f"- … 另有 {len(problem_ev) - 8} 条，见证据索引")
        else:
            add("- 未匹配到真实问题证据（不等于零需求，标 UNKNOWN）。")
        add("")
        add("**付费证据与商业替代**")
        paid_ev = groups["paid"]
        market_ev = groups["market"]
        if paid_ev:
            for item in paid_ev[:6]:
                add(f"- A/B 候选信号 [{item.get('signal_grade')}] {markdown_escape_data(item.get('excerpt','')[:160])} — `{item.get('evidence_id')}`")
        else:
            add("- 无直接 A/B 级付费证据；不得声称付费已验证（UNKNOWN，不是零需求）。")
        if market_ev:
            for item in market_ev[:6]:
                add(f"- 市场/竞品记录: {markdown_escape_data(item.get('excerpt','')[:180])} — `{item.get('evidence_id')}`（来源：{item.get('collection_method')}，限制：{'; '.join(item.get('limitations', []))[:100]}）")
        else:
            add("- 无市场/竞品证据记录。")
        add("")
        add("**技术可行性与数据边界**")
        tech_ev = groups["technical"]
        if tech_ev:
            for item in tech_ev[:6]:
                add(f"- {markdown_escape_data(item.get('excerpt','')[:200])} — `{item.get('evidence_id')}`")
        else:
            add("- 无技术边界证据记录（UNKNOWN）。")
        add("")
        add("**经济性**")
        econ = dec.get("economics") or {}
        add(f"- price={econ.get('price')}, variable_cost={econ.get('variable_cost')}, fixed_cost={econ.get('fixed_cost')}, "
            f"unit_contribution={econ.get('unit_contribution')}, breakeven_customers={econ.get('breakeven_customers')}")
        add(f"- 说明：{econ.get('claim_scope','model estimate only; not verified profitability')}；假设={econ.get('assumptions', [])}。没有实际数据不得宣称盈利。")
        add("")
        add("**反证 / 风险 / 未解决问题**")
        counter_ev = groups["counter"]
        if counter_ev:
            for item in counter_ev[:6]:
                add(f"- {markdown_escape_data(item.get('excerpt','')[:200])} — `{item.get('evidence_id')}`")
        if dec.get("reasons"):
            for reason in dec["reasons"]:
                add(f"- 决策理由：{markdown_escape_data(reason)}")
        for gap in dec.get("gate_failures", []):
            add(f"- 未闭合门控：{gap}")
        add("")
        add("**主控处理记录（含回退 gap / 预期证据 / 停止条件）**")
        cand_decisions = [d for d in decisions if d.get("candidate_id") == cid]
        for d in cand_decisions[-6:]:
            extra = ""
            if d.get("gap"):
                extra = f" | gap: {d['gap']} | expected: {d.get('expected_evidence','')} | stop: {d.get('stop_condition','')}"
            add(f"- `{d['created_at'][:19]}` {d['action']} {d['stage_from']}→{d['stage_to']}: {markdown_escape_data(d['reason'][:140])}{markdown_escape_data(extra)}")
        add("")

    # ---------------- 7. Evidence index ----------------
    add("## 七、证据索引（按候选、按来源类型）")
    add("")
    add("### 7.1 真实证据按来源类型统计")
    add("")
    add("| 平台/来源类型 | 条数 |")
    add("|---|---:|")
    for key, value in sorted(real_cov["by_source_type"].items()):
        add(f"| {key} | {value} |")
    add("")
    add(f"真实证据付费信号分级: " + ", ".join(f"{k}={v}" for k, v in sorted(real_cov["by_grade"].items())))
    add("")
    add("### 7.2 证据明细（最多 200 条；完整数据见 state.sqlite）")
    add("")
    add("| evidence_id | 候选 | 类型 | 平台 | 等级 | 独立性组 | 摘录 | 来源引用 |")
    add("|---|---|---|---|---|---|---|---|")
    for item in evidence[:200]:
        add(f"| `{item['evidence_id']}` | {item.get('candidate_id') or '-'} | {item.get('source_type')} | {item.get('independence_group')} | "
            f"{item.get('signal_grade')} | {item.get('independence_group')} | {markdown_escape_data(item.get('excerpt','')[:100])} | "
            f"{markdown_escape_data(str(item.get('source_url_or_local_ref',''))[:140])} |")
    if len(evidence) > 200:
        add(f"| … | | | | | | 其余 {len(evidence) - 200} 条省略 | |")
    add("")

    # ---------------- 8. Elimination reasons ----------------
    add("## 八、淘汰原因")
    add("")
    rejected = [c for c in candidates if c["status"] == C.REJECTED]
    if rejected:
        for cand in rejected:
            ev = evaluations[cand["candidate_id"]]
            add(f"- **{cand['candidate_id']} {cand['title']}**: " + "；".join(ev["decision"]["reasons"]))
    else:
        add("- 本轮没有候选触发最终淘汰。所有候选均保留为待验证/暂缓；这表示证据不足，不等于确认存在机会。")
    add("")

    # ---------------- 9. Open questions & next steps ----------------
    add("## 九、未解决问题与推荐下一步")
    add("")
    add("### 9.1 未解决问题")
    add("")
    add("- 已有历史报告结论（付费证据 0/20 direct、竞品价格、数据权限）尚未被本轮独立复核，均标记为 secondary/unverified。")
    add("- 没有任何一个候选获得≥2条直接映射到该产品的 A/B 级付费证据；真实付费意愿仍为 UNKNOWN。")
    add("- 真实 Orca worker 调度回调/会话恢复接口未确认；若需要真正多 Agent 实时调研，需 owner 批准后接入并重跑。")
    add("- 小红书登录态抓取未在新一轮执行；本轮只导入既有快照，不能代表当前实时搜索结果。")
    add("- 若人工批准继续：需为候选补充真实买家/订单/发票/续费证据、竞品公开价核验、官方权限包与成本核算。")
    add("")
    add("### 9.2 推荐下一步")
    add("")
    for cand in ranked:
        ev = evaluations[cand["candidate_id"]]
        dec = ev["decision"]
        add(f"- {cand['candidate_id']} {cand['title']}: `{dec['recommendation']}` → `{dec['next_action']}`"
            + ("（需 owner 决策是否继续验证）" if dec["recommendation"] not in (C.REJECTED, "NO_GO") else "（不立项）"))
    add("- 工程侧：将真实 Orca adapter 的 worker-start/结果回传接口按 Orca 官方版本核实后再启用；当前保持 BLOCKED。")
    add("")

    # ---------------- 10. Pending approvals ----------------
    add("## 十、待人工审批项")
    add("")
    waiting = [c for c in candidates if c["status"] == C.WAIT_APPROVAL]
    if waiting:
        for cand in waiting:
            ev = evaluations[cand["candidate_id"]]
            add(f"- `{cand['candidate_id']}` {cand['title']}：需审批 candidate + report_hash `{report_hash_display}`，"
                f"evidence_version `{ev['gates_result']['evidence_version']}`；批准仅授权 MVP validation 门控，不自动立项。")
    else:
        add("- 当前没有候选进入 WAIT_APPROVAL，因此没有可批准项。")
    if approvals:
        for a in approvals:
            add(f"- 已批准: {a['candidate_id']} report_hash={a['report_hash']} note={a.get('approver_note','')}")
    add("")
    add("> 审批命令是本地 CLI 操作约定，无法鉴别人工身份，不是安全边界；生产部署需独立权限控制。")
    add("")

    # ---------------- 11. Run audit ----------------
    add("## 十一、运行审计、命令与测试")
    add("")
    add(f"- 预算: {json.dumps(run['budget'], ensure_ascii=False)}")
    add(f"- 预算使用: {json.dumps(budget_used, ensure_ascii=False)}")
    add(f"- 日志: `logs/run.log`（所有字段经脱敏: cookie/token/email/phone/长随机串）")
    add(f"- 状态库: `state.sqlite`；原始归档: `raw/`；标准化记录: `normalized/records.jsonl`")
    if command_log:
        add("- 实际运行命令:")
        for cmd in command_log:
            add(f"  - `{cmd}`")
    if test_results:
        add(f"- 测试结果: {test_results.get('summary', 'n/a')}")
        for line in test_results.get("lines", [])[:60]:
            add(f"  - `{line}`")
    if git_status:
        add("- git status:")
        add("```text")
        add(git_status.strip())
        add("```")
    add("")
    return "\n".join(lines) + "\n"


def write_report(run_path: str, report_markdown: str, run_id: str) -> tuple[str, str]:
    reports_dir = os.path.join(run_path, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    filename = f"report-{run_id}.md"
    path = os.path.join(reports_dir, filename)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(report_markdown)
    digest = sha256_text(report_markdown)
    return path, digest


def normalized_report_digest(report_markdown: str, actual_hash: str = "(pending)") -> str:
    """Content hash with the self-referential hash line normalized, so it is reproducible."""
    if actual_hash and actual_hash != "(pending)":
        normalized = report_markdown.replace(f"`{actual_hash}`", "`(pending)`")
    else:
        normalized = report_markdown
    return sha256_text(normalized)

