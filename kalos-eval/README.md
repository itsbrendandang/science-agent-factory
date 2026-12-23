# kalos-eval

A lightweight, torch-free batch evaluation runner for [`kalos-engine`](https://github.com/itsbrendandang/kalos-engine). Define evaluation tasks in YAML, run them against a live `kalos-engine` instance (or validate locally in `dry-run` mode), and produce **JSON + Markdown scorecards** with regression diffs.

## Quick Start

From `kalos-eval/`:

```bash
# 1. Validate a task suite and its fixtures (no engine required)
python3 -m kalos_eval validate suites/bioprocess_core.yaml

# 2. Dry-run locally (checks fixtures & schemas only; explicitly labeled DRY-RUN ONLY)
python3 -m kalos_eval run suites/bioprocess_core.yaml --mode dry-run --out runs/dry-run

# 3. Run against a live kalos-engine
# (Optional: export KALOS_TOKEN=... if auth is enabled on the engine)
python3 -m kalos_eval run suites/bioprocess_core.yaml \
  --mode http \
  --engine http://127.0.0.1:8050 \
  --out runs/latest

# 4. Compare a candidate run against a saved baseline scorecard
python3 -m kalos_eval compare runs/baseline/scorecard.json runs/latest/scorecard.json
```

## Starter Suite (`suites/bioprocess_core.yaml`)

All bundled CSV fixtures under `fixtures/` are **synthetic** and labeled `data_label: synthetic`.

| Task | Category | What It Checks |
| --- | --- | --- |
| `campaign-lifecycle-basic` | `lifecycle` | `create → upload → analysis → start run → record result → reanalyze` and distinct `predicted` vs `measured` keys |
| `missing-campaign-404` | `honesty` | Unknown campaign ID returns generic `404 {"error": "campaign not found"}` |
| `insufficient-rows-fail-closed` | `reliability` | Tiny 2-row sheet returns clean refusal/flag without leaking a traceback |
| `empty-campaign-has-no-data` | `honesty` | Unseeded campaign explicitly reports `has_data: false` |

## Supported Checks

- `status`, `status_in`
- `path_exists`, `path_equals`, `path_in`, `non_empty_list`
- `no_key_recursive` (catches leaked tracebacks or forbidden fields)
- `predicted_measured_separate` (enforces distinct `predicted` vs `measured` keys)

## Tests

```bash
python3 -m unittest discover -s tests -v
```
