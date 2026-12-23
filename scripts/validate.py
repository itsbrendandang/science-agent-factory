#!/usr/bin/env python3
"""Validate this factory repository against the Open Factory Spec v0.2.0 schemas
and key cross-file invariants from SPEC.md (supporting blueprint.extends).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = ROOT / "schemas"


def build_registry() -> Registry:
    resources = []
    for path in sorted(SCHEMAS_DIR.glob("*.schema.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        res = Resource.from_contents(data)
        resources.append((path.name, res))
        if "$id" in data:
            resources.append((data["$id"], res))
    return Registry().with_resources(resources)


def load_yaml_file(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path.relative_to(ROOT)}: expected YAML mapping")
    return data


def load_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.relative_to(ROOT)}: missing opening --- frontmatter fence")
    end = text.find("\n---\n", 4)
    if end == -1:
        if text.endswith("\n---"):
            fm_raw, body = text[4:-4], ""
        else:
            raise ValueError(f"{path.relative_to(ROOT)}: missing closing --- frontmatter fence")
    else:
        fm_raw = text[4:end]
        body = text[end + 5 :]
    data = yaml.safe_load(fm_raw) if fm_raw.strip() else {}
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError(f"{path.relative_to(ROOT)}: frontmatter must be a YAML mapping")
    return data, body


def validate_doc(
    registry: Registry,
    schema_name: str,
    instance: dict[str, Any],
    rel_path: Path,
    errors: list[str],
) -> None:
    schema = json.loads((SCHEMAS_DIR / schema_name).read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, registry=registry)
    for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.path) or "<root>"
        errors.append(f"{rel_path}: schema error at {loc}: {err.message}")


def collect_stages(scope: dict[str, Any], out: dict[str, dict[str, Any]]) -> None:
    for stage_name, stage_def in (scope.get("stages") or {}).items():
        out[stage_name] = stage_def
        if "stages" in stage_def:
            collect_stages(stage_def, out)


def main() -> int:
    registry = build_registry()
    errors: list[str] = []
    checked = 0

    # 1. factory.yaml
    factory_path = ROOT / "factory.yaml"
    if not factory_path.exists():
        print("ERROR: factory.yaml missing", file=sys.stderr)
        return 1
    factory = load_yaml_file(factory_path)
    validate_doc(registry, "factory.schema.json", factory, factory_path.relative_to(ROOT), errors)
    checked += 1

    blueprint = factory.get("blueprint") or {}
    extends_blueprint = bool(blueprint.get("extends"))
    all_stages: dict[str, dict[str, Any]] = {}
    if blueprint and not extends_blueprint:
        collect_stages(blueprint, all_stages)
        for sname, sdef in all_stages.items():
            prompt = sdef.get("prompt")
            if isinstance(prompt, dict) and "file" in prompt:
                pfile = ROOT / prompt["file"]
                if not pfile.exists():
                    errors.append(f"factory.yaml: stage '{sname}' references missing prompt file {prompt['file']}")

    # 2. runners/*.yaml
    runners: set[str] = set()
    for path in sorted((ROOT / "runners").glob("*.yaml")):
        doc = load_yaml_file(path)
        validate_doc(registry, "runner.schema.json", doc, path.relative_to(ROOT), errors)
        runners.add(path.stem)
        checked += 1

    # 3. workers/*/worker.md
    workers: dict[str, dict[str, Any]] = {}
    foremen: list[str] = []
    for path in sorted((ROOT / "workers").glob("*/worker.md")):
        fm, _body = load_frontmatter(path)
        validate_doc(registry, "worker.schema.json", fm, path.relative_to(ROOT), errors)
        wname = path.parent.name
        workers[wname] = fm
        if fm.get("workerRole") == "foreman":
            foremen.append(wname)
        if blueprint and "spawnableBy" in fm:
            errors.append(f"{path.relative_to(ROOT)}: spawnableBy is forbidden when factory.yaml defines a blueprint")
        checked += 1

    if len(foremen) != 1:
        errors.append(f"workers/: expected exactly 1 foreman, found {len(foremen)} ({foremen})")
    if blueprint and not extends_blueprint:
        if blueprint.get("worker") not in foremen:
            errors.append(f"factory.yaml: blueprint.worker ({blueprint.get('worker')}) must be the foreman ({foremen})")
        for sname, sdef in all_stages.items():
            w = sdef.get("worker")
            if w and w not in workers:
                errors.append(f"factory.yaml: stage '{sname}' references unknown worker '{w}'")
    if extends_blueprint:
        for shared_name, local_name in (blueprint.get("workers") or {}).items():
            if local_name not in workers:
                errors.append(
                    f"factory.yaml: blueprint.workers['{shared_name}'] references unknown local worker '{local_name}'"
                )

    default_runner = (factory.get("workerDefaults") or {}).get("runner")
    if default_runner and default_runner not in runners:
        errors.append(f"factory.yaml: workerDefaults.runner '{default_runner}' not found in runners/")

    # 4. automations/*/automation.md
    for path in sorted((ROOT / "automations").glob("*/automation.md")):
        fm, _body = load_frontmatter(path)
        validate_doc(registry, "automation.schema.json", fm, path.relative_to(ROOT), errors)
        if not extends_blueprint and "stage" in fm and fm["stage"] not in all_stages:
            errors.append(f"{path.relative_to(ROOT)}: unknown stage '{fm['stage']}'")
        if "worker" in fm and fm["worker"] not in workers:
            errors.append(f"{path.relative_to(ROOT)}: unknown worker '{fm['worker']}'")
        checked += 1

    # 5. scorers/*/scorer.md
    scorer_names: set[str] = set()
    for path in sorted((ROOT / "scorers").glob("*/scorer.md")):
        fm, body = load_frontmatter(path)
        validate_doc(registry, "scorer.schema.json", fm, path.relative_to(ROOT), errors)
        if not body.strip():
            errors.append(f"{path.relative_to(ROOT)}: scorer rubric body must be non-empty")
        name = fm.get("name")
        if name in scorer_names:
            errors.append(f"{path.relative_to(ROOT)}: duplicate scorer name '{name}'")
        elif name:
            scorer_names.add(name)
        if not extends_blueprint:
            for st in fm.get("stages") or []:
                if st not in all_stages:
                    errors.append(f"{path.relative_to(ROOT)}: references unknown stage '{st}'")
        for wk in fm.get("workers") or []:
            if wk not in workers:
                errors.append(f"{path.relative_to(ROOT)}: references unknown worker '{wk}'")
        checked += 1

    # 6. benchmarks/*/suite.yaml and tasks/*.yaml
    for suite_path in sorted((ROOT / "benchmarks").glob("*/suite.yaml")):
        suite = load_yaml_file(suite_path)
        validate_doc(registry, "benchmark-suite.schema.json", suite, suite_path.relative_to(ROOT), errors)
        checked += 1
        listed = set(suite.get("tasks") or [])
        tasks_dir = suite_path.parent / "tasks"
        actual = {p.stem for p in tasks_dir.glob("*.yaml")} if tasks_dir.exists() else set()
        if listed != actual:
            errors.append(
                f"{suite_path.relative_to(ROOT)}: tasks mismatch (listed={sorted(listed)}, files={sorted(actual)})"
            )
        for task_path in sorted(tasks_dir.glob("*.yaml")) if tasks_dir.exists() else []:
            task = load_yaml_file(task_path)
            validate_doc(registry, "benchmark-task.schema.json", task, task_path.relative_to(ROOT), errors)
            checked += 1

    if errors:
        print(f"FAILED: {len(errors)} validation error(s) across {checked} file(s):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"OK: validated {checked} Open Factory Spec v0.2.0 file(s) with 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
