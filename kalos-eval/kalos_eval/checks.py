"""Structured check evaluators for kalos-engine HTTP responses."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .client import HttpResponse

_MISSING = object()


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def lookup_path(data: Any, path: str) -> Any:
    """Resolve dot-separated paths including numeric list indices (e.g. 'started.0.id')."""
    cur = data
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            if 0 <= idx < len(cur):
                cur = cur[idx]
            else:
                return _MISSING
        else:
            return _MISSING
    return cur


def _has_key_recursive(data: Any, target_key: str) -> bool:
    if isinstance(data, dict):
        if target_key in data:
            return True
        return any(_has_key_recursive(v, target_key) for v in data.values())
    if isinstance(data, list):
        return any(_has_key_recursive(item, target_key) for item in data)
    return False


def evaluate_check(check: dict[str, Any], resp: HttpResponse) -> CheckResult:
    kind = check.get("type", "")
    name = check.get("name") or kind

    if kind == "status":
        expected = check["equals"]
        ok = resp.status == expected
        return CheckResult(name, ok, f"status={resp.status} (expected {expected})")

    if kind == "status_in":
        allowed = check["values"]
        ok = resp.status in allowed
        return CheckResult(name, ok, f"status={resp.status} (allowed {allowed})")

    if kind == "path_exists":
        val = lookup_path(resp.body, check["path"])
        ok = val is not _MISSING and val is not None
        return CheckResult(name, ok, f"{check['path']} {'present' if ok else 'missing/null'}")

    if kind == "path_equals":
        val = lookup_path(resp.body, check["path"])
        expected = check["equals"]
        ok = val is not _MISSING and val == expected
        return CheckResult(name, ok, f"{check['path']}={val!r} (expected {expected!r})")

    if kind == "path_in":
        val = lookup_path(resp.body, check["path"])
        allowed = check["values"]
        ok = val is not _MISSING and val in allowed
        return CheckResult(name, ok, f"{check['path']}={val!r} (allowed {allowed!r})")

    if kind == "non_empty_list":
        val = lookup_path(resp.body, check["path"])
        ok = isinstance(val, list) and len(val) > 0
        length = len(val) if isinstance(val, list) else None
        return CheckResult(name, ok, f"{check['path']} len={length}")

    if kind == "no_key_recursive":
        key = check["key"]
        found = _has_key_recursive(resp.body, key)
        return CheckResult(name, not found, f"key '{key}' {'absent' if not found else 'unexpectedly present'}")

    if kind == "body_contains":
        needle = str(check["text"])
        ok = needle in resp.raw_text
        return CheckResult(name, ok, f"body {'contains' if ok else 'missing'} {needle!r}")

    if kind == "predicted_measured_separate":
        # Honesty invariant: predicted and measured fields on run/proposal records
        # must be distinct keys and never share a single collapsed value key.
        val = lookup_path(resp.body, check.get("path", "")) if check.get("path") else resp.body
        if not isinstance(val, dict):
            return CheckResult(name, False, "expected JSON object for predicted/measured separation check")
        pred_key = check.get("predicted_key", "predicted")
        meas_key = check.get("measured_key", "measured")
        has_both_separate = pred_key != meas_key and (pred_key in val or meas_key in val)
        has_ambiguous = "value" in val and pred_key in val and meas_key in val
        ok = has_both_separate and not has_ambiguous
        return CheckResult(
            name,
            ok,
            f"keys={sorted(val.keys())[:10]} (checked distinct '{pred_key}' vs '{meas_key}')",
        )

    return CheckResult(name, False, f"unknown check type: {kind!r}")
