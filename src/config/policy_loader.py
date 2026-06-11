"""Load task and rollback policy YAML files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from src.config.settings import settings


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Policy file not found: {path}")
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_task_policy(path: Path | None = None) -> dict[str, Any]:
    p = path or settings.configs_dir / "task_policy.yaml"
    return _load_yaml(p)


def load_rollback_policy(path: Path | None = None) -> dict[str, Any]:
    p = path or settings.configs_dir / "rollback_policy.yaml"
    return _load_yaml(p)


def get_task_config(policy: dict[str, Any], task_key: str) -> dict[str, Any] | None:
    return (policy.get("tasks") or {}).get(task_key)


def get_check_bundle(policy: dict[str, Any], bundle_name: str) -> list[dict[str, Any]]:
    return (policy.get("check_bundles") or {}).get(bundle_name, [])


def get_scheduled_job(policy: dict[str, Any], job_key: str) -> dict[str, Any] | None:
    return (policy.get("scheduled_jobs") or {}).get(job_key)


def get_pipeline(policy: dict[str, Any], pipeline_key: str) -> dict[str, Any] | None:
    return (policy.get("pipelines") or {}).get(pipeline_key)


def get_pipeline_task(policy: dict[str, Any], task_key: str) -> dict[str, Any] | None:
    return (policy.get("pipeline_tasks") or {}).get(task_key)


def list_enabled_pipelines(policy: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    pipelines = policy.get("pipelines") or {}
    return [(key, cfg) for key, cfg in pipelines.items() if cfg.get("enabled", True)]
