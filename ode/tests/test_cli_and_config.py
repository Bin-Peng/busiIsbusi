"""CLI flow, redacted logging and configurable-domain tests."""

import json
import os
import subprocess
import sys
import unittest

from ode.cli import main as cli_main
from ode.engine import config as cfg
from ode.engine import constants as C
from ode.engine.orchestrator import Orchestrator
from ode.tests.helpers import TempWorkspaceTestCase, passing_mock_script


class CliTests(TempWorkspaceTestCase):
    def _run_cli(self, *args: str) -> tuple[int, str]:
        import io
        from contextlib import redirect_stdout, redirect_stderr
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli_main(["--workspace", self.workspace, *args])
        return code, out.getvalue() + err.getvalue()

    def test_full_cli_lifecycle_init_run_status_resume_report_approve(self):
        code, out = self._run_cli("init", "--run-id", "cli-run", "--adapter", "mock", "--no-import")
        self.assertEqual(code, 0, out)
        init_data = json.loads(out)
        self.assertEqual(init_data["stage"], C.DISCOVER)
        self.assertEqual(init_data["domain"], "xhs-default")

        code, out = self._run_cli("run", "--run-id", "cli-run", "--adapter", "mock")
        self.assertEqual(code, 0, out)
        run_data = json.loads(out)
        self.assertGreater(run_data["tasks"], 0)
        self.assertTrue(run_data["mock"])

        code, out = self._run_cli("status", "--run-id", "cli-run")
        self.assertEqual(code, 0, out)
        status = json.loads(out)
        self.assertEqual(len(status["candidates"]), 4)
        self.assertIn("budget_used", status)
        self.assertIn("next_steps", status)

        code, out = self._run_cli("resume", "--run-id", "cli-run", "--adapter", "mock")
        self.assertEqual(code, 0, out)

        code, out = self._run_cli("report", "--run-id", "cli-run")
        self.assertEqual(code, 0, out)
        report_data = json.loads(out)
        self.assertTrue(report_data["report_hash_verified"])
        self.assertTrue(os.path.isfile(report_data["report_path"]))

        # Approval must refuse a candidate not waiting for approval.
        code, out = self._run_cli(
            "approve", "--run-id", "cli-run", "--candidate", "C1",
            "--report-hash", report_data["report_hash"], "--note", "should fail",
        )
        self.assertEqual(code, 1, out)
        self.assertFalse(json.loads(out)["approved"])

    def test_cli_dry_run_and_missing_run(self):
        code, _ = self._run_cli("run", "--run-id", "nope")
        self.assertEqual(code, 2)
        code, _ = self._run_cli("init", "--run-id", "dry-run", "--adapter", "mock", "--no-import")
        self.assertEqual(code, 0)
        code, out = self._run_cli("run", "--run-id", "dry-run", "--adapter", "mock", "--dry-run", "--max-steps", "1")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        self.assertEqual(data["status"]["results"], 0)

    def test_bin_wrapper_help(self):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        wrapper = os.path.join(root, "bin", "ode")
        proc = subprocess.run([sys.executable, wrapper, "--help"], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for cmd in ("init", "run", "status", "resume", "report", "approve"):
            self.assertIn(cmd, proc.stdout)


class LoggingRedactionTests(TempWorkspaceTestCase):
    def test_run_log_redacts_secrets_and_hostile_text_not_executed(self):
        orch = Orchestrator.init_run(run_id="log-run", domain="xhs-default", workspace=self.workspace, import_data=False)
        try:
            orch.logger.info(
                "sensitive",
                detail="cookie=session_abc123 token: topsecret user@example.com 13800138000 xsec_token=XYZ",
                authorization="Bearer abcdefghi",
            )
            log_path = os.path.join(self.workspace, "log-run", "logs", "run.log")
            with open(log_path, "r", encoding="utf-8") as handle:
                content = handle.read()
            for secret in ("session_abc123", "topsecret", "user@example.com", "13800138000", "XYZ", "abcdefghi"):
                self.assertNotIn(secret, content)
            # Every line is valid JSON.
            for line in content.splitlines():
                json.loads(line)
        finally:
            orch.close()


class ConfigurableDomainTests(TempWorkspaceTestCase):
    def test_custom_domain_switch(self):
        custom_domain = {
            "domain": "custom-test",
            "title": "自定义主题：宠物烘焙",
            "keywords": [
                {
                    "id": "P1",
                    "candidate_id": "P1",
                    "title": "宠物生日蛋糕预约",
                    "problem_summary": "宠物主找不到可预约的宠物蛋糕。",
                    "keywords": ["宠物蛋糕"],
                    "query_templates": ["宠物蛋糕 哪里买"],
                }
            ],
            "negative_keywords": [],
        }
        domain_path = os.path.join(self.workspace, "custom-domain.json")
        with open(domain_path, "w", encoding="utf-8") as handle:
            json.dump(custom_domain, handle, ensure_ascii=False)
        orch = Orchestrator.init_run(
            run_id="custom-run", domain=domain_path, workspace=self.workspace,
            overrides={"mock_script": passing_mock_script("P1")}, import_data=False,
        )
        try:
            orch.create_candidates("custom-run")
            result = orch.run("custom-run", adapter_name="mock")
            candidates = orch.db.list_candidates("custom-run")
            self.assertEqual(len(candidates), 1)
            self.assertEqual(candidates[0]["candidate_id"], "P1")
            self.assertEqual(candidates[0]["title"], "宠物生日蛋糕预约")
            self.assertEqual(candidates[0]["status"], C.WAIT_APPROVAL)
            self.assertEqual(result["stage"], C.WAIT_APPROVAL)
        finally:
            orch.close()

    def test_missing_domain_config_raises(self):
        with self.assertRaises(cfg.ConfigError):
            cfg.resolve_config("this-domain-does-not-exist")


if __name__ == "__main__":
    unittest.main()

