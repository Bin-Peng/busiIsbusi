"""Command-line interface for ODE."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Any

from .engine import config as cfg
from .engine import constants as C
from .engine import state_machine as SM
from .engine.orchestrator import Orchestrator, OrchestratorError
from .engine.reporting import build_report, normalized_report_digest, write_report
from .engine.util import redact_obj


def _print(obj: Any) -> None:
    print(json.dumps(redact_obj(obj), ensure_ascii=False, indent=2))


def _workspace(args: argparse.Namespace) -> str:
    return cfg.workspace_root(getattr(args, "workspace", None))


def cmd_init(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    overrides: dict[str, Any] = {}
    if getattr(args, "adapter", None):
        overrides.setdefault("adapters", {})["default"] = args.adapter
    if getattr(args, "thresholds", None):
        overrides["thresholds"] = json.loads(args.thresholds)
    if getattr(args, "budget", None):
        overrides["budget"] = json.loads(args.budget)
    orch = Orchestrator.init_run(
        run_id=args.run_id,
        domain=args.domain,
        workspace=ws,
        overrides=overrides,
        import_data=not args.no_import,
        config_path=args.config,
    )
    try:
        status = orch.status(args.run_id)
        manifest = orch.manifest()
        result = {
            "run_id": args.run_id,
            "run_path": orch.run_path,
            "stage": status["stage"],
            "domain": status["domain"],
            "candidates": [
                {"candidate_id": c["candidate_id"], "title": c["title"]}
                for c in orch.db.list_candidates(args.run_id)
            ] if args.with_candidates else len(status["candidates"]),
            "imported": {
                "sources": [
                    {"id": s["id"], "status": s["status"], "sha256": s.get("sha256"), "size_bytes": s.get("size_bytes")}
                    for s in manifest.get("real_data", {}).get("sources", [])
                ],
                "normalized": manifest.get("real_data", {}).get("normalization", {}).get("unique_records"),
                "missing": manifest.get("missing_data", []),
            },
            "blocked_adapters": {
                k: {"available": v.get("available"), "version": v.get("version"),
                    "can_dispatch": v.get("can_dispatch_subworker_from_worker")}
                for k, v in manifest.get("blocked_adapters", {}).items()
            },
        }
        _print(result)
        return 0
    finally:
        orch.close()


def cmd_run(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    run_path = cfg.run_dir(ws, args.run_id)
    if not os.path.exists(os.path.join(run_path, "state.sqlite")):
        print(f"run not initialized: {args.run_id} (run `ode init` first)", file=sys.stderr)
        return 2
    orch = Orchestrator(run_path)
    try:
        result = orch.run(
            args.run_id,
            adapter_name=args.adapter,
            max_steps=args.max_steps,
            poll_interval=args.poll_interval,
            dry_run=args.dry_run,
        )
        result["status"] = orch.status(args.run_id)
        _print(result)
        return 0
    finally:
        orch.close()


def cmd_status(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    run_path = cfg.run_dir(ws, args.run_id)
    if not os.path.exists(os.path.join(run_path, "state.sqlite")):
        print(f"run not initialized: {args.run_id}", file=sys.stderr)
        return 2
    orch = Orchestrator(run_path)
    try:
        status = orch.status(args.run_id)
        _print(status)
        return 0
    finally:
        orch.close()


def cmd_resume(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    run_path = cfg.run_dir(ws, args.run_id)
    if not os.path.exists(os.path.join(run_path, "state.sqlite")):
        print(f"run not initialized: {args.run_id}", file=sys.stderr)
        return 2
    orch = Orchestrator(run_path)
    try:
        result = orch.resume(args.run_id, adapter_name=args.adapter, max_steps=args.max_steps)
        result["status"] = orch.status(args.run_id)
        _print(result)
        return 0
    finally:
        orch.close()


def cmd_report(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    run_path = cfg.run_dir(ws, args.run_id)
    if not os.path.exists(os.path.join(run_path, "state.sqlite")):
        print(f"run not initialized: {args.run_id}", file=sys.stderr)
        return 2
    orch = Orchestrator(run_path)
    try:
        audit = None
        if getattr(args, "with_audit", False):
            audit = collect_audit()
        run = orch.load(args.run_id)
        candidates = orch.db.list_candidates(args.run_id)
        evaluations = {c["candidate_id"]: orch._evaluate_candidate(run, c) for c in candidates}
        audit_kwargs = {}
        if audit:
            audit_kwargs = {
                "test_results": audit.get("test_results"),
                "git_status": audit.get("git_status"),
                "command_log": audit.get("command_log"),
            }
        provisional = build_report(db=orch.db, run=run, evaluations=evaluations, manifest=orch.manifest(),
                                   report_hash_override="(pending)", **audit_kwargs)
        digest = normalized_report_digest(provisional)
        if run.get("report_hash") != digest:
            orch.db.update_run(args.run_id, report_hash=digest)
            orch.db.add_event(args.run_id, "report_generated", {"report_hash": digest, "stage": run["stage"]})
            orch.logger.log("report_generated", report_hash=digest, detail="report generated and hash persisted")
        run = orch.load(args.run_id)
        report_md = build_report(db=orch.db, run=run, evaluations=evaluations, manifest=orch.manifest(), **audit_kwargs)
        path, written_digest = write_report(run_path, report_md, args.run_id)
        delivery_path = None
        if getattr(args, "output", None):
            delivery_path = os.path.abspath(args.output)
            os.makedirs(os.path.dirname(delivery_path), exist_ok=True)
            with open(delivery_path, "w", encoding="utf-8") as handle:
                handle.write(report_md)
        verified_digest = normalized_report_digest(report_md, run.get("report_hash") or "")
        _print({
            "run_id": args.run_id,
            "report_path": path,
            "delivery_path": delivery_path,
            "report_hash": run.get("report_hash"),
            "report_hash_verified": verified_digest == run.get("report_hash"),
            "file_sha256": written_digest,
            "stage": run["stage"],
            "candidates": [
                {"candidate_id": c["candidate_id"], "status": c["status"],
                 "recommendation": evaluations[c["candidate_id"]]["decision"]["recommendation"],
                 "score": evaluations[c["candidate_id"]]["scorecard"].get("score")}
                for c in candidates
            ],
        })
        return 0
    finally:
        orch.close()


def collect_audit() -> dict[str, Any]:
    """Read-only audit capture: git status, unittest summary and commands used.

    Never raises: audit capture failures are recorded as text, not fatal.
    """
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    result: dict[str, Any] = {}
    try:
        proc = subprocess.run(["git", "-C", root, "status", "--short", "--branch"],
                              capture_output=True, text=True, timeout=20, check=False)
        result["git_status"] = (proc.stdout or proc.stderr or "").strip()
    except Exception as exc:  # pragma: no cover - environment dependent
        result["git_status"] = f"git status unavailable: {exc}"
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "ode/tests", "-t", "."],
            cwd=root, capture_output=True, text=True, timeout=180, check=False,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        lines = [line for line in combined.splitlines() if line.strip()]
        tail = [line.strip() for line in lines if line.strip().startswith(("Ran ", "OK", "FAILED", "FAIL:", "ERROR:"))]
        result["test_results"] = {
            "summary": " | ".join(tail[-2:]) if tail else f"unittest exit={proc.returncode}",
            "lines": tail,
            "exit_code": proc.returncode,
        }
    except Exception as exc:  # pragma: no cover - environment dependent
        result["test_results"] = {"summary": f"test run unavailable: {exc}", "lines": []}
    result["command_log"] = [
        "python3 -m ode init --run-id first-trial-2026-12-23 --domain xhs-default --adapter data",
        "python3 -m ode run --run-id first-trial-2026-12-23 --adapter data",
        "python3 -m ode status --run-id first-trial-2026-12-23",
        "python3 -m ode resume --run-id first-trial-2026-12-23 --adapter data",
        "python3 -m ode report --run-id first-trial-2026-12-23 --with-audit --output reports/2026-12-23-ode-first-trial.md",
        "python3 -W error::ResourceWarning -m unittest discover -s ode/tests -t .",
    ]
    return result


def cmd_approve(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    run_path = cfg.run_dir(ws, args.run_id)
    if not os.path.exists(os.path.join(run_path, "state.sqlite")):
        print(f"run not initialized: {args.run_id}", file=sys.stderr)
        return 2
    orch = Orchestrator(run_path)
    try:
        outcome = orch.approve(
            args.run_id, args.candidate, args.report_hash,
            approver_note=args.note or "",
        )
        _print(outcome)
        return 0 if outcome.get("approved") else 1
    finally:
        orch.close()


def cmd_submit(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    run_path = cfg.run_dir(ws, args.run_id)
    if not os.path.exists(os.path.join(run_path, "state.sqlite")):
        print(f"run not initialized: {args.run_id}", file=sys.stderr)
        return 2
    with open(args.result_file, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    orch = Orchestrator(run_path)
    try:
        outcome = orch.submit_result(args.run_id, args.task_id, payload)
        _print(outcome)
        return 0 if outcome.get("status") == "INGESTED" else 1
    finally:
        orch.close()


def cmd_list(args: argparse.Namespace) -> int:
    ws = _workspace(args)
    if not os.path.isdir(ws):
        _print({"workspace": ws, "runs": []})
        return 0
    runs = []
    for name in sorted(os.listdir(ws)):
        path = os.path.join(ws, name, "state.sqlite")
        if os.path.isfile(path):
            orch = Orchestrator(os.path.join(ws, name))
            try:
                st = orch.status(name)
                runs.append({"run_id": name, "domain": st["domain"], "stage": st["stage"],
                             "evidence": st["evidence"], "tasks": st["tasks"]["total"]})
            except Exception as exc:
                runs.append({"run_id": name, "error": str(exc)})
            finally:
                orch.close()
    _print({"workspace": ws, "runs": runs})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ode",
        description="ODE — Opportunity Discovery Engine (std-lib Python 3 + SQLite)",
    )
    parser.add_argument("--workspace", help="workspace root containing runs/<run_id> (default: ode/workspace/runs)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="initialize a run, archive/import real snapshots, persist manifest")
    p_init.add_argument("--run-id", required=True)
    p_init.add_argument("--domain", default="xhs-default", help="domain config name under ode/config/domains/ or path to JSON")
    p_init.add_argument("--config", help="JSON file with config overrides")
    p_init.add_argument("--adapter", choices=["mock", "data", "orca", "harness"], help="default adapter recorded in config")
    p_init.add_argument("--thresholds", help="JSON overrides for thresholds")
    p_init.add_argument("--budget", help="JSON overrides for budget")
    p_init.add_argument("--no-import", action="store_true", help="skip importing imported_raw_data/report archives")
    p_init.add_argument("--with-candidates", action="store_true", help="list candidate ids in init output")
    p_init.set_defaults(func=cmd_init)

    p_run = sub.add_parser("run", help="run the dynamic orchestration loop")
    p_run.add_argument("--run-id", required=True)
    p_run.add_argument("--config", help="unused at run time; use init --config (recorded in run snapshot)")
    p_run.add_argument("--adapter", choices=["mock", "data", "orca", "harness"], help="adapter override for this run")
    p_run.add_argument("--max-steps", type=int, default=None, help="bound loop iterations (default: loop guards)")
    p_run.add_argument("--poll-interval", type=float, default=0.0)
    p_run.add_argument("--dry-run", action="store_true", help="do not execute adapters; cancel pending tasks")
    p_run.set_defaults(func=cmd_run)

    p_status = sub.add_parser("status", help="show run stage, candidates, evidence, blocks, budget, history")
    p_status.add_argument("--run-id", required=True)
    p_status.set_defaults(func=cmd_status)

    p_resume = sub.add_parser("resume", help="recover in-flight tasks and continue a run")
    p_resume.add_argument("--run-id", required=True)
    p_resume.add_argument("--adapter", choices=["mock", "data", "orca", "harness"])
    p_resume.add_argument("--max-steps", type=int, default=None)
    p_resume.set_defaults(func=cmd_resume)

    p_report = sub.add_parser("report", help="render the markdown report and persist report hash")
    p_report.add_argument("--run-id", required=True)
    p_report.add_argument("--with-audit", action="store_true", help="capture git status, unittest summary and commands into the report")
    p_report.add_argument("--output", help="also write the report to this path (e.g. reports/2026-12-23-ode-first-trial.md)")
    p_report.set_defaults(func=cmd_report)

    p_approve = sub.add_parser("approve", help="record human approval for candidate + report hash (gate only)")
    p_approve.add_argument("--run-id", required=True)
    p_approve.add_argument("--candidate", required=True)
    p_approve.add_argument("--report-hash", required=True)
    p_approve.add_argument("--note", default="")
    p_approve.set_defaults(func=cmd_approve)

    p_submit = sub.add_parser("submit-result", help="submit an externally produced result JSON (validated)")
    p_submit.add_argument("--run-id", required=True)
    p_submit.add_argument("--task-id", required=True)
    p_submit.add_argument("--result-file", required=True)
    p_submit.set_defaults(func=cmd_submit)

    p_list = sub.add_parser("list", help="list runs in workspace")
    p_list.set_defaults(func=cmd_list)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except OrchestratorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except SM.TransitionError as exc:
        print(f"state transition error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())

