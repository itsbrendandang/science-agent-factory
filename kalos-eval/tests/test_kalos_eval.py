"""Unit tests for kalos-eval using an in-process mock kalos-engine HTTP server."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import tempfile
import threading
import types
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from unittest import mock

from kalos_eval.checks import evaluate_check
from kalos_eval.client import AsgiKalosClient, HttpResponse
from kalos_eval.report import compare_scorecards, write_scorecard
from kalos_eval.runner import run_suite, validate_suite

SUITE_PATH = Path(__file__).resolve().parent.parent / "suites" / "bioprocess_core.yaml"
ENTERPRISE_SUITE_PATH = Path(__file__).resolve().parent.parent / "suites" / "platform_enterprise.yaml"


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
                payload = json.loads(raw.decode("utf-8"))
                if not isinstance(payload.get("recipes"), list) or not payload["recipes"]:
                    return self._json(400, {"error": "recipes required"})
                run = {
                    "id": "run_1",
                    "pred": 3.4,
                    "prediction_at_start": {"pred": 3.4, "available": True},
                    "result": None,
                    "measured_at": None,
                }
                state.campaigns[cid]["runs"].append(run)
                return self._json(200, {"started": [run]})

            m_res = re.fullmatch(r"/api/campaigns/(cmp_[0-9a-f]{32})/runs/([^/]+)/result", self.path)
            if m_res:
                cid = m_res.group(1)
                payload = json.loads(raw.decode("utf-8"))
                if cid not in state.campaigns:
                    return self._json(404, {"error": "campaign not found"})
                run = {
                    "id": m_res.group(2),
                    "pred": 3.4,
                    "prediction_at_start": {"pred": 3.4, "available": True},
                    "result": payload["value"],
                    "measured_at": 1.0,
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


def _has_asgi_engine() -> bool:
    try:
        return (
            importlib.util.find_spec("fastapi") is not None
            and importlib.util.find_spec("kalos.api.app") is not None
        )
    except ModuleNotFoundError:
        return False


class KalosEvalTests(unittest.TestCase):
    def test_validate_starter_suite(self) -> None:
        self.assertEqual(validate_suite(SUITE_PATH), [])

    def test_validate_enterprise_suite(self) -> None:
        self.assertEqual(validate_suite(ENTERPRISE_SUITE_PATH), [])
        res = run_suite(ENTERPRISE_SUITE_PATH, mode="dry-run")
        self.assertEqual(res.passed_tasks, 4)
        self.assertEqual(res.failed_tasks, 0)

    def test_body_contains_check(self) -> None:
        text_resp = HttpResponse(
            200,
            None,
            "# HELP kalos_http_requests_total Total\n# TYPE kalos_http_requests_total counter\n",
        )
        ok = evaluate_check(
            {"type": "body_contains", "text": "# HELP kalos_http_requests_total"},
            text_resp,
        )
        self.assertTrue(ok.passed)
        bad = evaluate_check({"type": "body_contains", "text": "missing_metric"}, text_resp)
        self.assertFalse(bad.passed)

    def test_asgi_client_lazy_setup_requests_and_cleanup(self) -> None:
        captured: dict[str, Any] = {"closed_store": False, "closed_client": False}

        class _FakeResp:
            def __init__(self, status_code: int, text: str, json_body: Any = None, json_err: bool = False) -> None:
                self.status_code = status_code
                self.text = text
                self._json_body = json_body
                self._json_err = json_err

            def json(self) -> Any:
                if self._json_err:
                    raise ValueError("not json")
                return self._json_body

        class _FakeTestClient:
            def __init__(self, app: Any) -> None:
                captured["app"] = app

            def request(self, method: str, path: str, **kwargs: Any) -> _FakeResp:
                captured["last_request"] = (method, path, kwargs)
                if path == "/metrics":
                    return _FakeResp(200, "# HELP kalos_http_requests_total Total\n", json_err=True)
                return _FakeResp(200, '{"status": "ok"}', {"status": "ok"})

            def post(self, path: str, **kwargs: Any) -> _FakeResp:
                captured["last_upload"] = (path, kwargs)
                return _FakeResp(200, '{"ok": true}', {"ok": True})

            def close(self) -> None:
                captured["closed_client"] = True

        class _FakeStore:
            def __init__(self, state_dir: Path) -> None:
                self.state_dir = state_dir
                captured["store_dir"] = state_dir

            def close(self) -> None:
                captured["closed_store"] = True

        def _get_campaign_store() -> Any:
            return None

        fake_app = types.SimpleNamespace(dependency_overrides={})
        fake_portal_mod = types.SimpleNamespace(_STATE_DIR=Path("/orig"), _LATEST_DIR=Path("/orig/latest"), app=fake_app)
        fake_campaign_mod = types.SimpleNamespace(_STORE="orig_store", CampaignStore=_FakeStore, get_campaign_store=_get_campaign_store)
        fake_testclient_mod = types.SimpleNamespace(TestClient=_FakeTestClient)
        fake_fastapi = types.ModuleType("fastapi")
        fake_kalos = types.ModuleType("kalos")
        fake_kalos_api = types.ModuleType("kalos.api")
        fake_kalos_campaigns = types.ModuleType("kalos.campaigns")

        fake_modules = {
            "fastapi": fake_fastapi,
            "fastapi.testclient": fake_testclient_mod,
            "kalos": fake_kalos,
            "kalos.api": fake_kalos_api,
            "kalos.api.app": fake_portal_mod,
            "kalos.campaigns": fake_kalos_campaigns,
            "kalos.campaigns.campaign": fake_campaign_mod,
        }

        prev_state = os.environ.pop("KALOS_STATE_DIR", None)
        prev_tokens = os.environ.pop("KALOS_AUTH_TOKENS", None)
        prev_tokens_file = os.environ.pop("KALOS_AUTH_TOKENS_FILE", None)
        try:
            with mock.patch.dict(sys.modules, fake_modules):
                with AsgiKalosClient() as client:
                    self.assertEqual(os.environ.get("KALOS_NO_PAID_CALLS"), "1")
                    self.assertEqual(os.environ.get("KALOS_TORCH_THREADS"), "1")
                    self.assertTrue(os.environ.get("KALOS_AUTH_TOKENS"))
                    self.assertEqual(captured["store_dir"], client.state_dir)
                    self.assertIn(_get_campaign_store, fake_app.dependency_overrides)

                    r_json = client.request_json("GET", "/healthz")
                    self.assertEqual(r_json.status, 200)
                    self.assertEqual(r_json.body, {"status": "ok"})
                    self.assertIn("Authorization", captured["last_request"][2]["headers"])

                    r_text = client.request_json("GET", "/metrics")
                    self.assertEqual(r_text.status, 200)
                    self.assertIsNone(r_text.body)
                    self.assertIn("# HELP kalos_http_requests_total", r_text.raw_text)

                    fixture = Path(__file__).resolve().parent.parent / "fixtures" / "synthetic_bioprocess_small.csv"
                    r_up = client.upload_multipart("/api/campaigns/cmp_1/upload", fixture, {"target": "titer_g_L"})
                    self.assertEqual(r_up.status, 200)
                    self.assertEqual(r_up.body, {"ok": True})
                    self.assertEqual(captured["last_upload"][1]["data"], {"target": "titer_g_L"})

                    temp_dir = client.state_dir

                self.assertTrue(captured["closed_client"])
                self.assertTrue(captured["closed_store"])
                self.assertNotIn(_get_campaign_store, fake_app.dependency_overrides)
                self.assertEqual(fake_portal_mod._STATE_DIR, Path("/orig"))
                self.assertEqual(fake_portal_mod._LATEST_DIR, Path("/orig/latest"))
                self.assertEqual(fake_campaign_mod._STORE, "orig_store")
                self.assertFalse(temp_dir.exists())
        finally:
            for k, v in (
                ("KALOS_STATE_DIR", prev_state),
                ("KALOS_AUTH_TOKENS", prev_tokens),
                ("KALOS_AUTH_TOKENS_FILE", prev_tokens_file),
            ):
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    @unittest.skipUnless(
        _has_asgi_engine(),
        "requires fastapi and kalos-engine on PYTHONPATH",
    )
    def test_asgi_mode_enterprise_suite_live(self) -> None:
        res = run_suite(ENTERPRISE_SUITE_PATH, mode="asgi")
        self.assertEqual(res.run_mode, "asgi")
        self.assertEqual(res.engine_url, "asgi://in-process")
        self.assertEqual(res.passed_tasks, 4)
        self.assertEqual(res.failed_tasks, 0)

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
