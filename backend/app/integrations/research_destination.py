"""Server-only research origin policy; evaluated before any network operation."""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit


def origin(url):
    try:
        p = urlsplit(url)
        if (
            p.username is not None
            or p.password is not None
            or p.query
            or p.fragment
            or p.path not in {"", "/"}
            or not p.hostname
            or "\\" in url
            or not p.hostname.isascii()
            or p.hostname.endswith(".")
        ):
            raise ValueError
        port = p.port
    except ValueError as exc:
        raise ValueError("BLOCKED_REMOTE_DESTINATION: invalid origin") from exc
    if p.scheme not in {"https", "http"}:
        raise ValueError("BLOCKED_REMOTE_DESTINATION: HTTPS required")
    return p, port


def research_destination(remote):
    p, port = origin(remote.base_url)
    config = getattr(remote, "config", {})
    if p.hostname in {"localhost", "127.0.0.1", "::1"}:
        return {
            "mode": "LOCAL_REVIEW",
            "public_origin": remote.base_url,
            "deployment_sha": "UNVERIFIED",
        }
    allowed = config.get("research_remote_allowed_origin", "")
    if config.get("research_remote_enabled") is not True or not allowed:
        raise ValueError("BLOCKED_REMOTE_DESTINATION: research remote opt-in required")
    ap, aport = origin(allowed)
    permitted_port = int(config.get("research_remote_allowed_port", 443))
    if (
        p.scheme != "https"
        or ap.scheme != "https"
        or p.hostname != ap.hostname
        or (port or 443) != permitted_port
        or (aport or 443) != permitted_port
    ):
        raise ValueError("BLOCKED_REMOTE_DESTINATION: exact authorized HTTPS origin required")
    source = {
        "mode": "AWS_CLOUDFRONT",
        "public_origin": remote.base_url,
        "deployment_sha": "UNVERIFIED; inspect active ECS image evidence",
    }

    evidence_path = os.getenv("DERMS_DEPLOYMENT_EVIDENCE") or config.get("deployment_evidence_path")
    if evidence_path:
        try:
            evidence = json.loads(Path(evidence_path).read_text(encoding="utf-8-sig"))
            checked = datetime.fromisoformat(evidence["checked_at"])
            age = (datetime.now(UTC) - checked).total_seconds()
            if (
                evidence.get("status") == "PASS"
                and evidence.get("mode") == "AWS_READ_ONLY"
                and evidence.get("public_origin") == remote.base_url
                and -60 <= age <= min(86400, float(config.get("deployment_max_age_seconds", 3600)))
            ):
                source["deployment_checked_at"] = evidence.get("checked_at")
                source["ecs_images"] = [
                    {"service": item["name"], "images": item["images"]}
                    for item in evidence["services"]
                ]
                source["deployment_sha"] = (
                    "ECS/ECR image tag references with matching running digests; not source attestation"
                )
        except (OSError, ValueError, KeyError, TypeError):
            source["deployment_evidence"] = "INVALID_OR_UNAVAILABLE"
    return source
