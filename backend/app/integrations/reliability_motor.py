"""Typed calls for the experimentally verified OpenDSS interactive contract."""

from urllib.parse import quote
from uuid import uuid4

from backend.app.integrations.opendss_http import UpstreamError
from backend.app.integrations.research_destination import research_destination


def motor_kw(derms_battery_kw: float) -> float:
    """DERMS: charge positive; OpenDSS: discharge positive."""
    return -float(derms_battery_kw)


class ReliabilityMotor:
    def __init__(self, remote, checkpoint=None):
        self.checkpoint = checkpoint
        self.remote = remote
        self.source = research_destination(remote)

    async def call(self, method, path, **kwargs):
        try:
            if self.checkpoint:
                self.checkpoint(
                    "COMMAND_PENDING", {"method": method, "path": path, "body": kwargs.get("json")}
                )
            result = await self.remote.checked(method, path, **kwargs)
            if self.checkpoint:
                self.checkpoint("COMMAND_CONFIRMED", {"path": path, "result": result})
            return result
        except UpstreamError as exc:
            if exc.code == "HTTP_404":
                code = (
                    "CONTEXT_LOST"
                    if any(x in path for x in ("scenario-status/", "asset-series/"))
                    else "NOT_SUPPORTED"
                )
                raise UpstreamError(
                    code,
                    "El contrato o contexto del worker no está disponible; no se reenvía a otro worker.",
                ) from exc
            raise

    async def start(self, session, config):
        return await self.call(
            "POST", f"/simulations/{session}/qsts/interactive/start", json=config
        )

    async def step(self, session, run, expected):
        return await self.call(
            "POST",
            f"/simulations/{session}/qsts/interactive/step",
            json={"run_id": run, "expected_step": expected, "command_id": str(uuid4())},
        )

    async def restart(self, session, run):
        return await self.call(
            "POST", f"/simulations/{session}/qsts/interactive/restart", json={"run_id": run}
        )

    async def stop(self, session, run):
        return await self.call(
            "POST", f"/simulations/{session}/qsts/interactive/stop", json={"run_id": run}
        )

    async def set_storage(self, session, run, expected, element, bus, battery_kw):
        return await self.call(
            "POST",
            f"/simulations/{session}/controls/storage/{quote(element, safe='')}",
            json={
                "run_id": run,
                "expected_step": expected,
                "command_id": str(uuid4()),
                "bus": bus,
                "kw": motor_kw(battery_kw),
            },
        )

    async def history(self, session, request):
        return await self.call("POST", f"/simulations/{session}/thermal-history", json=request)

    async def evaluate(self, session, run, inputs):
        return await self.call(
            "POST",
            f"/simulations/{session}/reliability/evaluate",
            json={"run_id": run, "inputs": inputs},
        )
