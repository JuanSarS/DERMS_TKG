"""Bounded DERMS cloud portfolios, persisted in the normal SQL/RDF store."""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import uuid4

from backend.app.contracts.research import PortfolioRequest
from backend.app.integrations.opendss_http import RemoteOpenDSS
from backend.app.integrations.research_cloud import cloud_contract
from backend.app.persistence.sqlite_store import Store
from backend.app.services.research_portfolio import run_portfolio


def save(folder, name, value):
    (folder / (name + ".json")).write_text(json.dumps(value, indent=2), encoding="utf8")


async def main(args):
    if args.output.exists():
        raise ValueError(
            "Existing evidence directory; consult existing request_id instead of rerunning"
        )
    args.output.mkdir(parents=True)
    remote = RemoteOpenDSS()
    try:
        source = await cloud_contract(remote, "research_ieee13")
        if source["mode"] != "AWS_CLOUDFRONT":
            raise ValueError("AWS HTTPS mode required")
        if args.read_only:
            save(args.output, "readonly", {"source": source, "status": "READ_ONLY_PASS"})
            return
        native = json.loads((args.native_evidence / "preflight.json").read_text(encoding="utf8"))
        storage = {x["element"].casefold(): x["element"] for x in native["storage"]}
        target = next(
            x["element"]
            for x in native["transformers"]
            if x["element"].casefold() == "transformer.xfm1"
        )
        request = PortfolioRequest.model_validate(
            {
                "request_id": str(uuid4()),
                "case": "research_ieee13",
                "start": "2025-01-01T00:00:00-05:00",
                "hours": 24,
                "step_minutes": 30,
                "load_multiplier": 0.6,
                "critical_asset": target,
                "controls": ["B0"] if args.phase == "B0" else ["B0", "B1", "B2"],
                "static_unavailable": [storage["storage.central"]],
                "events": [
                    {
                        "element": storage["storage.area_b"],
                        "start": "2025-01-01T17:00:00-05:00",
                        "end": "2025-01-01T20:00:00-05:00",
                        "available": False,
                    }
                ],
                "include_rejected": True,
                "timeout_seconds": 900,
            }
        )
        store = Store()
        save(args.output, "request", request.model_dump(mode="json"))
        save(
            args.output,
            "journal",
            {
                "request_id": str(request.request_id),
                "source": source,
                "status": "PENDING",
                "store": str(store.path),
            },
        )
        try:
            result = await run_portfolio(remote, store, request)
        except Exception as exc:
            save(
                args.output,
                "journal",
                {
                    "request_id": str(request.request_id),
                    "status": "FAILED_OR_UNCERTAIN",
                    "reason": getattr(exc, "code", type(exc).__name__),
                    "persisted": store.get_reliability_search(str(request.request_id)),
                },
            )
            raise RuntimeError(
                "Portfolio did not finish; inspect persisted journal, no auto replay"
            ) from None
        save(args.output, "result", result)
        candidates = [
            {
                "candidate_id": c["candidate_id"],
                "job_id": c["job_id"],
                "assessment": c["assessment"],
                "initial_storage": (c.get("native") or {}).get("initial_storage"),
                "native_steps": len(c["steps"]),
            }
            for c in result["candidates"]
        ]
        summary = {
            "execution": "EJECUTADO_AWS",
            "request_id": result["request_id"],
            "session_id": result["session_id"],
            "source": source,
            "store": str(store.path),
            "status": result["status"],
            "model_fingerprint": result["model_fingerprint"],
            "engine_version": result["engine_version"],
            "controls": result["controls"],
            "wall_seconds": result["wall_seconds"],
            "candidates": candidates,
            "total_native_steps": sum(c["native_steps"] for c in candidates),
        }
        save(args.output, "summary", summary)
        assert all(
            c["status"] == "BEST_EVALUATED_NOT_GLOBAL" for c in result["controls"].values()
        ), "No feasible candidate in one control"
        print(
            json.dumps(
                {k: v for k, v in summary.items() if k not in ["candidates", "source"]}, indent=2
            )
        )
    finally:
        save(
            args.output,
            "hashes",
            {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in args.output.glob("*.json")
                if p.name != "hashes.json"
            },
        )
        await remote.aclose()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--phase", choices=["B0", "all"], default="B0")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--native-evidence",
        type=Path,
        default=Path("data/runtime/cloud_validation/native_20261204_02"),
    )
    p.add_argument("--read-only", action="store_true")
    asyncio.run(main(p.parse_args()))
