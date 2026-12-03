"""Typed calls for the experimentally verified OpenDSS interactive contract."""

from urllib.parse import quote, urlsplit
from uuid import uuid4

from backend.app.integrations.opendss_http import UpstreamError


def motor_kw(derms_battery_kw: float) -> float:
    """DERMS: charge positive; OpenDSS: discharge positive."""
    return -float(derms_battery_kw)


class ReliabilityMotor:
    def __init__(self, remote, checkpoint=None):
        self.checkpoint = checkpoint
        self.remote = remote
        host = urlsplit(remote.base_url).hostname
        if host not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Este flujo experimental solo admite un motor local.")

    async def call(self, method, path, **kwargs):
        try:
            if self.checkpoint:
                self.checkpoint("COMMAND_PENDING", {"method": method, "path": path, "body": kwargs.get("json")})
            result = await self.remote.checked(method, path, **kwargs)
            if self.checkpoint:
                self.checkpoint("COMMAND_CONFIRMED", {"path": path, "result": result})
            return result
        except UpstreamError as exc:
            if exc.code == "HTTP_404":
                raise UpstreamError("NOT_SUPPORTED", "El motor no ofrece este contrato o recurso.") from exc
            raise

    async def start(self, session, config):
        return await self.call("POST", f"/simulations/{session}/qsts/interactive/start", json=config)

    async def step(self, session, run, expected):
        return await self.call("POST", f"/simulations/{session}/qsts/interactive/step", json={
            "run_id": run, "expected_step": expected, "command_id": str(uuid4())})

    async def restart(self, session, run):
        return await self.call("POST", f"/simulations/{session}/qsts/interactive/restart", json={"run_id": run})

    async def stop(self, session, run):
        return await self.call("POST", f"/simulations/{session}/qsts/interactive/stop", json={"run_id": run})

    async def set_storage(self, session, run, expected, element, bus, battery_kw):
        return await self.call("POST", f"/simulations/{session}/controls/storage/{quote(element, safe='')}", json={
            "run_id": run, "expected_step": expected, "command_id": str(uuid4()),
            "bus": bus, "kw": motor_kw(battery_kw)})

    async def history(self, session, request):
        return await self.call("POST", f"/simulations/{session}/thermal-history", json=request)

    async def evaluate(self, session, run, inputs):
        return await self.call("POST", f"/simulations/{session}/reliability/evaluate", json={
            "run_id": run, "inputs": inputs})
