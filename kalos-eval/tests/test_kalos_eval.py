"""Unit tests for kalos-eval using an in-process mock kalos-engine HTTP server."""
from __future__ import annotations

import json
import re
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from kalos_eval.checks import evaluate_check
from kalos_eval.client import HttpResponse
from kalos_eval.report import compare_scorecards, write_scorecard
from kalos_eval.runner import run_suite, validate_suite

SUITE_PATH = Path(__file__).resolve().parent.parent / "suites" / "bioprocess_core.yaml"


class _MockKalosState:
    def __init__(self) -> None:
        self.campaigns: dict[str, dict[str, Any]] = {}
        self.counter = 0

    def new_campaign(self, name: str) -> dict[str, Any]:
        self.counter += 1
        cid = f"cmp_{self.counter:032x}"
        camp = {"id": cid, "name": name, "seeded": False, "runs": []}
        self.campaigns[cid] = camp
        return {"id": cid, "name": name, "seeded": False, "archived": False}


def _make_handler(state: _MockKalosState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            pass

        def _json(self, status: int, body: Any) -> None:
            raw = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_body(self) -> bytes:
            length = int(self.headers.get("Content-Length", "0"))
            return self.rfile.read(length) if length > 0 else b""

        def do_POST(self) -> None:
            raw = self._read_body()
            if self.path == "/api/campaigns":
                payload = json.loads(raw.decode("utf-8"))
                return self._json(201, state.new_campaign(payload["name"]))

            m_upload = re.fullmatch(r"/api/campaigns/(cmp_[0-9a-f]{32})/upload", self.path)
            if m_upload:
                cid = m_upload.group(1)
                if cid not in state.campaigns:
                    return self._json(404, {"error": "campaign not found"})
                text = raw.decode("utf-8", errors="replace")
                if "S01," in text:
                    return self._json(400, {"error": "insufficient rows for GP fit"})
                state.campaigns[cid]["seeded"] = True
                return self._json(200, {"ok": True, "rows_used": 12})

            m_runs = re.fullmatch(r"/api/campaigns/(cmp_[0-9a-f]{32})/runs", self.path)
            if m_runs:
                cid = m_runs.group(1)
                if cid not in state.campaigns:
                    return self._json(404, {"error": "campaign not found"})
                run = {
                    "id": "run_1",
                    "predicted": {"mean": 3.4, "p90": [3.0, 3.8]},
                    "measured": None,
                }
                state.campaigns[cid]["runs"].append(run)
                return self._json(201, {"started": [run]})

            m_res = re.fullmatch(r"/api/campaigns/(cmp_[0-9a-f]{32})/runs/([^/]+)/result", self.path)
            if m_res:
                cid = m_res.group(1)
                payload = json.loads(raw.decode("utf-8"))
                if cid not in state.campaigns:
                    return self._json(404, {"error": "campaign not found"})
                run = {
                    "id": m_res.group(2),
                    "predicted": {"mean": 3.4, "p90": [3.0, 3.8]},
                    "measured": payload["value"],
                }
                return self._json(200, run)

            m_re = re.fullmatch(r"/api/campaigns/(cmp_[0-9a-f]{32})/reanalyze", self.path)
            if m_re:
                cid = m_re.group(1)
                if cid not in state.campaigns:
                    return self._json(404, {"error": "campaign not found"})
                return self._json(
                    200,
                    {"analysis": {"has_data": True}, "campaign": {"id": cid, "stage": "propose"}},
                )

            return self._json(404, {"error": "not found"})

        def do_GET(self) -> None:
            m_ana = re.fullmatch(r"/api/campaigns/(cmp_[0-9a-f]{32})/analysis", self.path)
            if m_ana:
                cid = m_ana.group(1)
                if cid not in state.campaigns:
                    return self._json(404, {"error": "campaign not found"})
                return self._json(200, {"has_data": state.campaigns[cid]["seeded"]})

            m_camp = re.fullmatch(r"/api/campaigns/(cmp_[0-9a-f]{32})", self.path)
            if m_camp:
                cid = m_camp.group(1)
                if cid not in state.campaigns:
                    return self._json(404, {"error": "campaign not found"})
                return self._json(200, {"campaign": state.campaigns[cid]})

            return self._json(404, {"error": "campaign not found"})

    return Handler


class KalosEvalTests(unittest.TestCase):
    def test_validate_starter_suite(self) -> None:
        self.assertEqual(validate_suite(SUITE_PATH), [])

    def test_dry_run_labels_output_honestly(self) -> None:
        res = run_suite(SUITE_PATH, mode="dry-run")
        self.assertEqual(res.passed_tasks, 4)
        self.assertEqual(res.failed_tasks, 0)
        with tempfile.TemporaryDirectory() as tmp:
            jpath, mpath = write_scorecard(res, Path(tmp))
            self.assertTrue(jpath.exists())
            md = mpath.read_text(encoding="utf-8")
            self.assertIn("DRY-RUN ONLY", md)

    def test_http_mode_against_mock_kalos_engine(self) -> None:
        state = _MockKalosState()
        server = HTTPServer(("127.0.0.1", 0), _make_handler(state))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            res = run_suite(SUITE_PATH, engine_url=f"http://127.0.0.1:{port}", mode="http")
            self.assertEqual(res.passed_tasks, 4)
            self.assertEqual(res.failed_tasks, 0)
        finally:
            server.shutdown()
            server.server_close()

    def test_predicted_measured_separate_rejects_collapsed_value(self) -> None:
        bad = HttpResponse(200, {"predicted": 3.1, "measured": 3.2, "value": 3.2}, "{}")
        chk = evaluate_check({"type": "predicted_measured_separate"}, bad)
        self.assertFalse(chk.passed)

        good = HttpResponse(200, {"predicted": {"mean": 3.1}, "measured": 3.2}, "{}")
        chk2 = evaluate_check({"type": "predicted_measured_separate"}, good)
        self.assertTrue(chk2.passed)

    def test_compare_detects_regression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base.json"
            cand = Path(tmp) / "cand.json"
            base.write_text(json.dumps({"run_mode": "http", "tasks": [{"id": "a", "passed": True}]}))
            cand.write_text(json.dumps({"run_mode": "http", "tasks": [{"id": "a", "passed": False}]}))
            diff = compare_scorecards(base, cand)
            self.assertFalse(diff["ok"])
            self.assertEqual(diff["regressions"], ["a"])


if __name__ == "__main__":
    unittest.main()
