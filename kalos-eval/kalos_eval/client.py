"""Minimal stdlib HTTP client for kalos-engine campaigns and analysis APIs."""
from __future__ import annotations

import json
import mimetypes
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
