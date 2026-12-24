"""Task suite loader and runner (supports live HTTP, in-process ASGI, and dry-run modes)."""
from __future__ import annotations

import os
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .checks import CheckResult, evaluate_check, lookup_path
from .client import AsgiKalosClient, KalosClient

_VAR_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


@dataclass
class StepResult:
    name: str
    method: str
    path: str
    status: int | None
    latency_ms: float
    passed: bool
    checks: list[CheckResult] = field(default_factory=list)
    error: str | None = None


@dataclass
class TaskResult:
    id: str
    title: str
    category: str
    passed: bool
    latency_ms: float
    steps: list[StepResult] = field(default_factory=list)
    data_label: str = "synthetic"


@dataclass
class SuiteResult:
    suite_name: str
    description: str
    run_mode: str
    engine_url: str | None
    started_at: float
    duration_ms: float
    total_tasks: int
    passed_tasks: int
    failed_tasks: int
    tasks: list[TaskResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_suite(suite_path: Path) -> dict[str, Any]:
    data = yaml.safe_load(suite_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{suite_path}: suite file must be a YAML mapping")
    if not data.get("name"):
        raise ValueError(f"{suite_path}: missing required 'name'")
    tasks = data.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError(f"{suite_path}: 'tasks' must be a non-empty list")
    return data


def _render(value: Any, ctx: dict[str, Any]) -> Any:
    if isinstance(value, str):
        def repl(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in ctx:
                raise KeyError(f"undefined template variable '{{{{{key}}}}}'")
            return str(ctx[key])
        return _VAR_RE.sub(repl, value)
    if isinstance(value, dict):
        return {k: _render(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [_render(item, ctx) for item in value]
    return value


def validate_suite(suite_path: Path) -> list[str]:
    errors: list[str] = []
    try:
        suite = load_suite(suite_path)
    except Exception as exc:
        return [str(exc)]

    base_dir = suite_path.parent
    seen_ids: set[str] = set()
    for task in suite["tasks"]:
        tid = task.get("id")
        if not tid:
            errors.append("task missing 'id'")
            continue
        if tid in seen_ids:
            errors.append(f"duplicate task id: {tid}")
        seen_ids.add(tid)
        steps = task.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"task '{tid}': 'steps' must be a non-empty list")
            continue
        for idx, step in enumerate(steps):
            if "method" not in step or "path" not in step:
                errors.append(f"task '{tid}' step {idx}: missing 'method' or 'path'")
            if "file" in step:
                fpath = (base_dir / step["file"]).resolve()
                if not fpath.exists():
                    errors.append(f"task '{tid}' step '{step.get('name', idx)}': missing fixture {step['file']}")
    return errors


def run_suite(
    suite_path: Path,
    engine_url: str | None = None,
    mode: str = "dry-run",
    token: str | None = None,
) -> SuiteResult:
    suite = load_suite(suite_path)
    base_dir = suite_path.parent
    t0 = time.monotonic()
    started_at = time.time()

    client: KalosClient | AsgiKalosClient | None
    resolved_engine_url: str | None
    if mode == "http":
        if not engine_url:
            raise ValueError("http mode requires --engine URL")
        resolved_token = token if token is not None else os.environ.get("KALOS_TOKEN")
        client = KalosClient(engine_url, token=resolved_token)
        resolved_engine_url = engine_url
    elif mode == "asgi":
        resolved_token = token if token is not None else os.environ.get("KALOS_TOKEN")
        client = AsgiKalosClient(token=resolved_token)
        resolved_engine_url = "asgi://in-process"
    elif mode == "dry-run":
        client = None
        resolved_engine_url = None
    else:
        raise ValueError(f"unsupported mode: {mode!r} (expected 'http', 'asgi', or 'dry-run')")

    task_results: list[TaskResult] = []
    try:
        for task in suite["tasks"]:
            task_t0 = time.monotonic()
            ctx: dict[str, Any] = {}
            step_results: list[StepResult] = []
            task_passed = True

            for idx, step in enumerate(task.get("steps", [])):
                sname = step.get("name", f"step_{idx + 1}")
                method = str(step["method"]).upper()
                raw_path = str(step["path"])
                step_t0 = time.monotonic()

                if client is None:
                    # Dry-run checks fixture existence and template syntax only; never claims live pass.
                    checks: list[CheckResult] = []
                    err: str | None = None
                    if "file" in step:
                        fpath = (base_dir / step["file"]).resolve()
                        ok = fpath.exists()
                        checks.append(CheckResult("fixture_exists", ok, f"{step['file']} {'ok' if ok else 'missing'}"))
                        if not ok:
                            err = f"missing fixture {step['file']}"
                    else:
                        checks.append(CheckResult("step_schema", True, f"{method} {raw_path} (dry-run only)"))
                    spassed = all(c.passed for c in checks)
                    step_results.append(
                        StepResult(
                            name=sname,
                            method=method,
                            path=raw_path,
                            status=None,
                            latency_ms=(time.monotonic() - step_t0) * 1000,
                            passed=spassed,
                            checks=checks,
                            error=err,
                        )
                    )
                    if not spassed:
                        task_passed = False
                    continue

                try:
                    path = _render(raw_path, ctx)
                    if "file" in step:
                        fpath = (base_dir / step["file"]).resolve()
                        fields = _render(step.get("fields", {}), ctx)
                        resp = client.upload_multipart(path, fpath, fields=fields)
                    else:
                        payload = _render(step.get("json"), ctx) if "json" in step else None
                        resp = client.request_json(method, path, payload=payload)

                    checks = [evaluate_check(chk, resp) for chk in step.get("checks", [])]
                    spassed = all(c.passed for c in checks)

                    for var_name, expr in (step.get("save") or {}).items():
                        val = lookup_path(resp.body, expr)
                        if val is not None:
                            ctx[var_name] = val

                    step_results.append(
                        StepResult(
                            name=sname,
                            method=method,
                            path=path,
                            status=resp.status,
                            latency_ms=(time.monotonic() - step_t0) * 1000,
                            passed=spassed,
                            checks=checks,
                        )
                    )
                    if not spassed:
                        task_passed = False
                        if step.get("stop_on_fail", True):
                            break
                except Exception as exc:
                    task_passed = False
                    step_results.append(
                        StepResult(
                            name=sname,
                            method=method,
                            path=raw_path,
                            status=None,
                            latency_ms=(time.monotonic() - step_t0) * 1000,
                            passed=False,
                            error=str(exc),
                        )
                    )
                    if step.get("stop_on_fail", True):
                        break

            task_results.append(
                TaskResult(
                    id=task["id"],
                    title=task.get("title", task["id"]),
                    category=task.get("category", "general"),
                    passed=task_passed,
                    latency_ms=(time.monotonic() - task_t0) * 1000,
                    steps=step_results,
                    data_label=task.get("data_label", "synthetic"),
                )
            )
    finally:
        if isinstance(client, AsgiKalosClient):
            client.close()

    passed_count = sum(1 for t in task_results if t.passed)
    return SuiteResult(
        suite_name=suite["name"],
        description=suite.get("description", ""),
        run_mode=mode,
        engine_url=resolved_engine_url,
        started_at=started_at,
        duration_ms=(time.monotonic() - t0) * 1000,
        total_tasks=len(task_results),
        passed_tasks=passed_count,
        failed_tasks=len(task_results) - passed_count,
        tasks=task_results,
    )
