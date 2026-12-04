"""Isolated local HTTP laboratory; does not read local credential files."""

import os
from pathlib import Path
from types import SimpleNamespace


def create_app():
    role = os.environ["RESEARCH_SMOKE_ROLE"]
    if role == "worker":
        from services.simulation_worker.main import app

        return app
    if role == "manager":
        from services.api_manager.main import app

        return app
    from fastapi import FastAPI
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    from backend.app.api.llm import router as llm_router
    from backend.app.api.research import router
    from backend.app.integrations.ollama_http import Ollama
    from backend.app.integrations.opendss_http import RemoteOpenDSS
    from backend.app.persistence.sqlite_store import Store

    app = FastAPI(title="Isolated DERMS research HTTP lab")
    remote = RemoteOpenDSS(
        config={
            "base_url": os.environ["RESEARCH_MOTOR_URL"],
            "username": os.environ.get("RESEARCH_REVIEW_USERNAME", "fixture"),
            "password": os.environ.get("RESEARCH_REVIEW_PASSWORD", "unused"),
        }
    )

    async def local_token():
        return "isolated-auth-disabled-loopback-fixture"

    if os.environ.get("RESEARCH_AUTHENTICATED") != "true":
        remote._get_token = local_token
    app.state.services = SimpleNamespace(
        remote=remote, store=Store(Path(os.environ["RESEARCH_STORE"]))
    )
    app.include_router(router, prefix="/api")
    app.include_router(llm_router, prefix="/api")

    @app.get("/health")
    def health():
        return {"status": "ok", "scope": "ISOLATED_LOCAL_TEST_ONLY"}

    @app.get("/api/status")
    async def status():
        return {"remote": {"state": "LOCAL_TEST_HTTP"}, "llm": await Ollama().status()}

    root = Path(__file__).resolve().parents[2] / "frontend/dist"
    if root.exists():
        app.mount("/assets", StaticFiles(directory=root / "assets"), name="assets")

        @app.get("/")
        def frontend():
            return FileResponse(root / "index.html")

    return app
