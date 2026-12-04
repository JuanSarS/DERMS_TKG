"""Adaptador de contratos REST QSTS; solo opera tras /health y autenticación."""

from __future__ import annotations

import asyncio
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx

from backend.app.contracts.upstream import CreateSimulation, SolveQSTS
from backend.app.integrations.opendss_auth import AuthError, RemoteAuth
from backend.app.settings import settings


class UpstreamError(RuntimeError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


class RemoteOpenDSS:
    def __init__(self, config: dict | None = None, client: httpx.AsyncClient | None = None):
        self.config = config or settings.remote()
        self.base_url = self.config["base_url"].rstrip("/")
        self.client = client or httpx.AsyncClient(
            base_url=self.base_url,
            timeout=float(
                self.config.get("request_timeout_seconds", self.config.get("timeout_seconds", 20))
            ),
            follow_redirects=False,
        )
        self.auth = RemoteAuth(self.config)

    async def health(self) -> dict:
        try:
            response = await self.client.get("/health", timeout=6, follow_redirects=False)
            if response.status_code != 200 or response.json().get("status") != "ok":
                return {
                    "state": "OFFLINE",
                    "message": f"Respuesta /health inválida: HTTP {response.status_code}",
                }
            return {"state": "HEALTHY", "message": "OpenDSS disponible"}
        except (httpx.HTTPError, ValueError) as exc:
            return {"state": "OFFLINE", "message": type(exc).__name__}

    async def _get_token(self) -> str:
        try:
            return await self.auth.token_for(self.client)
        except AuthError as exc:
            raise UpstreamError("AUTH_ERROR", str(exc)) from exc
        except httpx.HTTPError as exc:
            raise UpstreamError("AUTH_ERROR", type(exc).__name__) from exc

    async def request(self, method: str, path: str, **kwargs) -> dict | list:
        if not path.startswith("/") or path.startswith("//") or "://" in path or "\\" in path:
            raise UpstreamError(
                "BLOCKED_REMOTE_DESTINATION", "Only relative typed paths are permitted"
            )
        method = method.upper()
        attempts = (
            min(5, max(0, int(self.config.get("get_retry_attempts", 3)))) if method == "GET" else 0
        )
        budget = min(120, max(0.1, float(self.config.get("get_retry_budget_seconds", 60))))
        begin = time.monotonic()
        refreshed = False
        for attempt in range(attempts + 1):
            token = await self._get_token()
            try:
                remaining = budget - (time.monotonic() - begin)
                if remaining <= 0:
                    raise UpstreamError("NETWORK_ERROR", "Safe GET retry budget exhausted")
                request_timeout = min(
                    remaining,
                    float(
                        kwargs.get(
                            "timeout",
                            self.config.get(
                                "request_timeout_seconds", self.config.get("timeout_seconds", 20)
                            ),
                        )
                    ),
                )
                options = {**kwargs, "timeout": request_timeout, "follow_redirects": False}
                async with asyncio.timeout(request_timeout):
                    response = await self.client.request(
                        method, path, headers={"Authorization": f"Bearer {token}"}, **options
                    )
                if 300 <= response.status_code < 400:
                    raise UpstreamError("BLOCKED_REMOTE_DESTINATION", "Remote redirect rejected")
                if response.status_code == 401:
                    self.auth.expire()
                    if method == "GET" and not refreshed and attempt < attempts:
                        refreshed = True
                        continue
                    raise UpstreamError(
                        "AUTH_ERROR", "Token caducado o usuario no autorizado; command not replayed"
                    )
                if response.status_code in {429, 502, 503, 504} and attempt < attempts:
                    raw = response.headers.get("Retry-After")
                    delay = min(8.0, 0.5 * 2**attempt)
                    if raw:
                        try:
                            delay = max(0, float(raw))
                        except ValueError:
                            try:
                                delay = max(
                                    0,
                                    (
                                        parsedate_to_datetime(raw) - datetime.now(timezone.utc)
                                    ).total_seconds(),
                                )
                            except (ValueError, TypeError):
                                delay = 1
                    if delay <= min(30, budget - (time.monotonic() - begin)):
                        await asyncio.sleep(delay)
                        continue
                if response.status_code >= 400:
                    raise UpstreamError(
                        f"HTTP_{response.status_code}",
                        f"OpenDSS returned HTTP {response.status_code}; no command replay",
                    )
                return response.json() if response.content else {}
            except (httpx.HTTPError, TimeoutError) as exc:
                if attempt < attempts:
                    delay = min(8, 0.5 * 2**attempt) + random.uniform(0, 0.1)
                    if time.monotonic() - begin + delay < budget:
                        await asyncio.sleep(delay)
                        continue
                raise UpstreamError("NETWORK_ERROR", type(exc).__name__) from exc
        raise UpstreamError("NETWORK_ERROR", "Safe read attempts exhausted")

    async def checked(self, method: str, path: str, **kwargs) -> dict | list:
        status = await self.health()
        if status["state"] != "HEALTHY":
            raise UpstreamError("OFFLINE", "No se envían órdenes: /health no responde")
        return await self.request(method, path, **kwargs)

    async def models(self) -> dict | list:
        return await self.checked("GET", "/models")

    async def sessions(self) -> dict | list:
        return await self.checked("GET", "/simulations")

    async def create(self, topology: str = "ieee13") -> dict:
        return await self.checked(
            "POST", "/simulations", json=CreateSimulation(topology=topology).model_dump()
        )

    async def solve(self, session_id: str, payload: SolveQSTS) -> dict:
        return await self.checked(
            "POST", f"/simulations/{session_id}/solve", json=payload.model_dump()
        )

    async def results(self, session_id: str) -> dict:
        return await self.checked("GET", f"/simulations/{session_id}/results")

    async def detail(self, session_id: str) -> dict:
        return await self.checked("GET", f"/simulations/{session_id}")

    async def aclose(self):
        await self.client.aclose()
