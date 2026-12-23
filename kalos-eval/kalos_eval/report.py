"""Scorecard writers (JSON + Markdown) and baseline regression comparison."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .runner import SuiteResult


def write_scorecard(result: SuiteResult, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "scorecard.json"
    md_path = out_dir / "scorecard.md"

    json_path.write_text(json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8")

    lines: list[str] = [
        f"# Kalos Eval Scorecard: {result.suite_name}",
        "",
    ]
    if result.run_mode == "dry-run":
        lines.append(
            "> **DRY-RUN ONLY:** Fixtures and step schemas were checked locally. "
            "No live `kalos-engine` was called; do not report this as an engine evaluation result."
        )
        lines.append("")
    else:
        lines.append(f"- **Engine:** `{result.engine_url}`")

    lines.extend(
        [
            f"- **Run mode:** `{result.run_mode}`",
            f"- **Tasks:** {result.passed_tasks}/{result.total_tasks} passed ({result.failed_tasks} failed)",
            f"- **Duration:** {result.duration_ms:.1f} ms",
            "",
            "| Task | Category | Data Label | Status | Latency |",
            "| --- | --- | --- | --- | --- |",
        ]
    )

    for task in result.tasks:
        status = "PASS" if task.passed else "FAIL"
        lines.append(
            f"| `{task.id}` — {task.title} | {task.category} | `{task.data_label}` | **{status}** | {task.latency_ms:.1f} ms |"
        )

    failures = [t for t in result.tasks if not t.passed]
    if failures:
        lines.extend(["", "## Failures", ""])
        for task in failures:
            lines.append(f"### `{task.id}` ({task.title})")
            for step in task.steps:
                if not step.passed:
                    lines.append(f"- Step `{step.name}` (`{step.method} {step.path}`, status={step.status})")
                    if step.error:
                        lines.append(f"  - Error: `{step.error}`")
                    for chk in step.checks:
                        if not chk.passed:
                            lines.append(f"  - Check `{chk.name}` failed: {chk.detail}")
            lines.append("")

    md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return json_path, md_path


def compare_scorecards(baseline_path: Path, candidate_path: Path) -> dict[str, Any]:
    base = json.loads(baseline_path.read_text(encoding="utf-8"))
    cand = json.loads(candidate_path.read_text(encoding="utf-8"))

    base_map = {t["id"]: bool(t["passed"]) for t in base.get("tasks", [])}
    cand_map = {t["id"]: bool(t["passed"]) for t in cand.get("tasks", [])}

    regressions = sorted(tid for tid, bp in base_map.items() if bp and cand_map.get(tid) is False)
    improvements = sorted(tid for tid, bp in base_map.items() if (not bp) and cand_map.get(tid) is True)
    missing = sorted(tid for tid in base_map if tid not in cand_map)
    added = sorted(tid for tid in cand_map if tid not in base_map)

    return {
        "baseline_mode": base.get("run_mode"),
        "candidate_mode": cand.get("run_mode"),
        "regressions": regressions,
        "improvements": improvements,
        "missing": missing,
        "added": added,
        "ok": not regressions and not missing,
    }
