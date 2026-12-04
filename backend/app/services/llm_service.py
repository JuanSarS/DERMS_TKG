"""Construcción de contexto RDF/SQL y explicación Ollama con alternativa determinista."""

from backend.app.integrations.ollama_http import Ollama
from backend.app.services.evidence_context import build_context
from backend.app.services.explanation import deterministic_explanation


async def explain(run: dict, question: str, step: int | None = None, store=None) -> dict:
    packet = build_context(run, step, store=store)
    from backend.app.services.research_rag import render_claims

    deterministic = (
        render_claims(packet["claims"]) if "claims" in packet else deterministic_explanation(packet)
    )
    generated = await Ollama().explain(packet, question)
    return {
        "status": generated["status"],
        "answer": generated["answer"]
        if generated["status"] in {"GENERATED_NOT_VALIDATED", "CITED_CLAIMS_ONLY"}
        else deterministic,
        "fallback": deterministic,
        "diagnostic": generated.get(
            "hint",
            generated.get("answer") if generated["status"] != "GENERATED_NOT_VALIDATED" else None,
        ),
        "model": generated.get("model"),
        "evidence": packet,
    }
