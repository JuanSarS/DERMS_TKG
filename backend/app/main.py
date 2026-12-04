"""FastAPI local que enlaza el laboratorio con OpenDSS Cloud sin modificarlo."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api import (
    coupled,
    experiments,
    graph,
    llm,
    objectives,
    reliability,
    research,
    sessions,
    simulations,
    snapshots,
    status,
)
from backend.app.api_ws import local_ws
from backend.app.integrations.opendss_http import RemoteOpenDSS, UpstreamError
from backend.app.logging_config import configure_logging
from backend.app.persistence.sqlite_store import Store
from backend.app.services.health_monitor import HealthMonitor
from backend.app.services.orchestrator import Orchestrator
from backend.app.services.run_manager import RunManager
from backend.app.services.snapshot_runner import SnapshotRunner
from backend.app.settings import ROOT, settings

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.host not in ("127.0.0.1", "localhost"):
        raise RuntimeError("Este prototipo solo permite servicio en 127.0.0.1")
    store = (
        Store(Path(os.environ["DERMS_REVIEW_STORE"]))
        if os.getenv("DERMS_REVIEW_STORE")
        else Store()
    )
    remote = RemoteOpenDSS()
    monitor = HealthMonitor(remote)
    manager = RunManager(store)
    orchestrator = Orchestrator(remote, monitor, manager)
    snapshot_runner = SnapshotRunner(remote, monitor, manager)
    app.state.services = SimpleNamespace(
        store=store,
        remote=remote,
        monitor=monitor,
        manager=manager,
        orchestrator=orchestrator,
        snapshot_runner=snapshot_runner,
        created_sessions=set(),
        llm_enabled=bool(settings.ollama().get("enabled", False)),
    )
    yield
    await remote.aclose()


app = FastAPI(title="DERMS TKG Power Lab", version="0.1.0", lifespan=lifespan)


@app.middleware("http")
async def prevent_exposure(request: Request, call_next):
    host = request.headers.get("host", "").split(":")[0].lower()
    if host not in ("127.0.0.1", "localhost", "testserver"):
        return JSONResponse({"detail": "Acceso solo desde loopback"}, status_code=403)
    return await call_next(request)


@app.exception_handler(UpstreamError)
async def remote_error_handler(_request: Request, exc: UpstreamError):
    code = (
        int(exc.code[5:])
        if exc.code.startswith("HTTP_") and exc.code[5:].isdigit()
        else {
            "OFFLINE": 503,
            "NETWORK_ERROR": 503,
            "AUTH_ERROR": 401,
            "BLOCKED_REMOTE_DESTINATION": 403,
            "NOT_SUPPORTED": 501,
            "CONTEXT_LOST": 409,
            "CONTRACT_INCOMPATIBLE": 502,
            "DEPLOYMENT_UNVERIFIED": 412,
        }.get(exc.code, 502)
    )
    return JSONResponse({"code": exc.code, "detail": str(exc)}, status_code=code)


for module in (
    status,
    sessions,
    simulations,
    snapshots,
    coupled,
    reliability,
    research,
    objectives,
    graph,
    experiments,
    llm,
):
    app.include_router(module.router, prefix="/api", tags=[module.__name__.rsplit(".", 1)[-1]])
app.websocket("/api/live/{run_id}")(local_ws)

STATIC = ROOT / "frontend/dist"
if STATIC.exists():
    app.mount("/assets", StaticFiles(directory=str(STATIC / "assets")), name="assets")


@app.get("/")
async def home():
    index = STATIC / "index.html"
    if index.exists():
        return FileResponse(index)
    return {
        "service": "DERMS TKG Power Lab",
        "backend": "http://127.0.0.1:8088/docs",
        "frontend": "Ejecute npm run dev desde frontend/ o npm run build",
    }
