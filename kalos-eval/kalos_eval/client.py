"""Minimal stdlib HTTP client and optional in-process ASGI client for kalos-engine."""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import shutil
import tempfile
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class HttpResponse:
    status: int
    body: Any
    raw_text: str


class KalosClient:
    """Talks to a running kalos-engine without external HTTP dependencies."""

    def __init__(self, base_url: str, token: str | None = None, timeout: float = 120.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _headers(self, content_type: str | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _send(self, method: str, path: str, data: bytes | None = None, content_type: str | None = None) -> HttpResponse:
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url, data=data, headers=self._headers(content_type), method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                status = resp.getcode()
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            status = exc.code
        try:
            body: Any = json.loads(raw) if raw.strip() else None
        except json.JSONDecodeError:
            body = None
        return HttpResponse(status=status, body=body, raw_text=raw)

    def request_json(self, method: str, path: str, payload: dict[str, Any] | None = None) -> HttpResponse:
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            return self._send(method, path, data=data, content_type="application/json")
        return self._send(method, path)

    def upload_multipart(
        self,
        path: str,
        file_path: Path,
        fields: dict[str, str] | None = None,
    ) -> HttpResponse:
        boundary = f"----kalos-eval-{uuid.uuid4().hex}"
        chunks: list[bytes] = []

        for key, value in (fields or {}).items():
            chunks.append(f"--{boundary}\r\n".encode("utf-8"))
            chunks.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode("utf-8"))
            chunks.append(f"{value}\r\n".encode("utf-8"))

        mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        file_bytes = file_path.read_bytes()
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(
            f'Content-Disposition: form-data; name="file"; filename="{file_path.name}"\r\n'.encode("utf-8")
        )
        chunks.append(f"Content-Type: {mime}\r\n\r\n".encode("utf-8"))
        chunks.append(file_bytes)
        chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))

        body = b"".join(chunks)
        return self._send("POST", path, data=body, content_type=f"multipart/form-data; boundary={boundary}")


class AsgiKalosClient:
    """Offline in-process client backed by FastAPI TestClient and kalos.api.app.

    Imports FastAPI and kalos-engine lazily so kalos-eval remains torch-free and
    FastAPI-optional for dry-run and http modes.
    """

    def __init__(
        self,
        token: str | None = None,
        state_dir: Path | None = None,
    ) -> None:
        self._saved_env: dict[str, str | None] = {}
        self._temp_dir: Path | None = None
        self._closed = False

        self._set_env("KALOS_NO_PAID_CALLS", "1")
        self._set_env("KALOS_TORCH_THREADS", "1")

        if state_dir is not None:
            resolved_state_dir = Path(state_dir).resolve()
            resolved_state_dir.mkdir(parents=True, exist_ok=True)
            self._set_env("KALOS_STATE_DIR", str(resolved_state_dir))
        elif os.environ.get("KALOS_STATE_DIR"):
            resolved_state_dir = Path(os.environ["KALOS_STATE_DIR"]).resolve()
            resolved_state_dir.mkdir(parents=True, exist_ok=True)
        else:
            self._temp_dir = Path(tempfile.mkdtemp(prefix="kalos-eval-asgi-"))
            resolved_state_dir = self._temp_dir
            self._set_env("KALOS_STATE_DIR", str(resolved_state_dir))

        self.state_dir = resolved_state_dir
        self.token = token
        if self.token is None and not os.environ.get("KALOS_AUTH_TOKENS") and not os.environ.get("KALOS_AUTH_TOKENS_FILE"):
            ephemeral = f"kalos-eval-{uuid.uuid4().hex}"
            token_hash = hashlib.sha256(ephemeral.encode("utf-8")).hexdigest()
            self._set_env(
                "KALOS_AUTH_TOKENS",
                json.dumps(
                    [
                        {
                            "token_sha256": token_hash,
                            "subject": "eval@local",
                            "tenant": "kalos-eval",
                            "scopes": ["read", "write", "admin"],
                        }
                    ]
                ),
            )
            self.token = ephemeral

        from fastapi.testclient import TestClient  # type: ignore[import-not-found]
        from kalos.api import app as portal_module  # type: ignore[import-not-found]
        from kalos.api.app import app  # type: ignore[import-not-found]
        from kalos.campaigns import campaign as campaign_module  # type: ignore[import-not-found]
        from kalos.campaigns.campaign import CampaignStore, get_campaign_store  # type: ignore[import-not-found]

        self._app = app
        self._portal_module = portal_module
        self._campaign_module = campaign_module
        self._get_campaign_store = get_campaign_store

        self._prev_state_dir = portal_module._STATE_DIR
        self._prev_latest_dir = portal_module._LATEST_DIR
        self._prev_store = campaign_module._STORE
        self._had_override = get_campaign_store in app.dependency_overrides
        self._prev_override = app.dependency_overrides.get(get_campaign_store)

        self._store = CampaignStore(resolved_state_dir)
        portal_module._STATE_DIR = resolved_state_dir
        portal_module._LATEST_DIR = resolved_state_dir / "latest"
        campaign_module._STORE = self._store
        app.dependency_overrides[get_campaign_store] = lambda: self._store

        self._client = TestClient(app)

    def _set_env(self, key: str, value: str) -> None:
        if key not in self._saved_env:
            self._saved_env[key] = os.environ.get(key)
        os.environ[key] = value

    def _headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    @staticmethod
    def _to_http_response(resp: Any) -> HttpResponse:
        raw = resp.text
        try:
            body: Any = resp.json() if raw.strip() else None
        except ValueError:
            body = None
        return HttpResponse(status=resp.status_code, body=body, raw_text=raw)

    def request_json(self, method: str, path: str, payload: dict[str, Any] | None = None) -> HttpResponse:
        kwargs: dict[str, Any] = {"headers": self._headers()}
        if payload is not None:
            kwargs["json"] = payload
        resp = self._client.request(method, path, **kwargs)
        return self._to_http_response(resp)

    def upload_multipart(
        self,
        path: str,
        file_path: Path,
        fields: dict[str, str] | None = None,
    ) -> HttpResponse:
        mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        files = {"file": (file_path.name, file_path.read_bytes(), mime)}
        resp = self._client.post(path, files=files, data=fields or {}, headers=self._headers())
        return self._to_http_response(resp)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._client.close()
        finally:
            if self._had_override:
                self._app.dependency_overrides[self._get_campaign_store] = self._prev_override
            else:
                self._app.dependency_overrides.pop(self._get_campaign_store, None)
            self._portal_module._STATE_DIR = self._prev_state_dir
            self._portal_module._LATEST_DIR = self._prev_latest_dir
            self._campaign_module._STORE = self._prev_store
            self._store.close()
            for key, prev in self._saved_env.items():
                if prev is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = prev
            if self._temp_dir is not None:
                shutil.rmtree(self._temp_dir, ignore_errors=True)

    def __enter__(self) -> AsgiKalosClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()
