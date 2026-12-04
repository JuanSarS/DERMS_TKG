"""Contract and identity gates for an explicitly authorized cloud destination."""

from backend.app.integrations.opendss_http import UpstreamError
from backend.app.integrations.research_destination import research_destination

REQUIRED = (
    "capabilities",
    "model/preflight",
    "storage/state",
    "reliability/scenarios",
    "scenario-status/{job_id}",
    "asset-series/{job_id}",
)


async def cloud_contract(remote, case):
    source = research_destination(remote)
    if source["mode"] == "LOCAL_REVIEW":
        return source
    if not source.get("ecs_images"):
        raise UpstreamError(
            "DEPLOYMENT_UNVERIFIED",
            "Run the read-only AWS checker and configure a fresh matching deployment evidence file (default maximum age: 1h)",
        )
    schema = await remote.checked("GET", "/openapi.json")
    absent = [
        tail
        for tail in REQUIRED
        if not any(path.endswith("/research/v1/" + tail) for path in schema.get("paths", {}))
    ]
    if absent:
        raise UpstreamError("CONTRACT_INCOMPATIBLE", "Missing research routes: " + ",".join(absent))
    models = await remote.models()
    if case not in {m["id"] for m in models}:
        raise UpstreamError("NOT_SUPPORTED", "Selected case not present in authenticated catalog")
    return {
        **source,
        "contract": "research/v1 routes verified through HTTPS; native preflight still required",
    }
