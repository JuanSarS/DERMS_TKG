"""Manual native API requests using ignored ephemeral lab credentials, never printing tokens."""

import argparse
import asyncio
import json
from pathlib import Path
from urllib.parse import urlsplit

from backend.app.integrations.opendss_http import RemoteOpenDSS


async def main(a):
    config = json.loads((a.lab / "review_access.local.json").read_text(encoding="utf8"))
    if urlsplit(config["base_url"]).hostname not in {"127.0.0.1", "localhost"}:
        raise ValueError("Only the local review laboratory is permitted")
    if not a.path.startswith(("/simulations", "/models", "/health")):
        raise ValueError(
            "Use only typed model/simulation routes, never authentication/internal routes"
        )
    remote = RemoteOpenDSS(config=config)
    try:
        kwargs = {"json": json.loads(a.body.read_text(encoding="utf8"))} if a.body else {}
        result = await remote.checked(a.method, a.path, **kwargs)
        text = json.dumps(result, indent=2, ensure_ascii=True)
        if a.save:
            a.save.parent.mkdir(parents=True, exist_ok=True)
            a.save.write_text(text, encoding="utf8")
        print(text)
    finally:
        await remote.aclose()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lab", type=Path, required=True)
    p.add_argument("--path", required=True)
    p.add_argument("--method", choices=["GET", "POST", "DELETE"], default="GET")
    p.add_argument("--body", type=Path)
    p.add_argument("--save", type=Path)
    asyncio.run(main(p.parse_args()))
