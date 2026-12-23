"""Configuration loading and merging for ODE."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

from .util import deep_merge


ODE_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ODE_ROOT / "config"


class ConfigError(ValueError):
    pass


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"config file not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid JSON in {path}: {exc}") from exc


def load_defaults() -> dict[str, Any]:
    return _read_json(CONFIG_DIR / "default.json")


def load_domain(domain: str) -> dict[str, Any]:
    path = Path(domain)
    if not path.exists():
        path = CONFIG_DIR / "domains" / f"{domain}.json"
    data = _read_json(path)
    if not data.get("keywords"):
        raise ConfigError(f"domain config {domain} has no keyword/candidate definitions")
    return data


def load_sources() -> dict[str, Any]:
    return _read_json(CONFIG_DIR / "sources.json")


def resolve_config(domain: str, *, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    defaults = load_defaults()
    domain_cfg = load_domain(domain)
    merged = deep_merge(defaults, domain_cfg)
    if overrides:
        # Allow flat mock_script overrides to map into adapters.mock.script.
        flat_script = overrides.get("mock_script") or overrides.get("script")
        if flat_script is not None:
            explicit_adapters = overrides.get("adapters") or {}
            mock_cfg = {**(explicit_adapters.get("mock") or {}), "script": flat_script}
            overrides = {**overrides, "adapters": {**explicit_adapters, "mock": mock_cfg}}
        merged = deep_merge(merged, overrides)
    # Backward compatibility: accept top-level keys that duplicate nested sections.
    return merged


def workspace_root(override: str | None = None) -> str:
    if override:
        return normalize_workspace(override)
    env = os.environ.get("ODE_WORKSPACE")
    if env:
        return normalize_workspace(env)
    return str(ODE_ROOT / "workspace" / "runs")


def normalize_workspace(path: str) -> str:
    """Accept either a runs directory or its parent (which contains ``runs/``).

    Example: both ``ode/workspace`` and ``ode/workspace/runs`` resolve to the
    same directory, so documented commands work whether or not the caller
    appends ``/runs``.
    """
    resolved = os.path.abspath(path)
    if os.path.basename(resolved.rstrip(os.sep)) == "runs":
        return resolved
    if os.path.isdir(os.path.join(resolved, "runs")):
        return os.path.join(resolved, "runs")
    return resolved


def run_dir(workspace: str, run_id: str) -> str:
    return os.path.join(workspace, run_id)


def ensure_run_dirs(run_path: str) -> None:
    for sub in ["raw", "normalized", "reports", "logs"]:
        os.makedirs(os.path.join(run_path, sub), exist_ok=True)


def copy_config_snapshot(config: dict[str, Any], run_path: str) -> None:
    snapshot = {
        "config": config,
    }
    with open(os.path.join(run_path, "config.snapshot.json"), "w", encoding="utf-8") as handle:
        json.dump(snapshot, handle, ensure_ascii=False, indent=2)

