"""Normalized formal score, evaluated only from actual annual zone results."""

from math import isfinite


def reliability_objective(values: dict, references: dict, weights: dict) -> float:
    keys = ("saidi", "saifi", "cost", "throughput")
    if set(values) != set(keys) or set(references) != set(keys) or set(weights) != set(keys):
        raise ValueError("Se requieren exactamente SAIDI, SAIFI, costo y throughput.")
    if any(not isfinite(float(references[k])) or float(references[k]) <= 0 for k in keys):
        raise ValueError("Las referencias deben ser finitas y positivas.")
    if any(not isfinite(float(values[k])) or not isfinite(float(weights[k])) or float(weights[k]) < 0 for k in keys):
        raise ValueError("Valores y pesos deben ser finitos y pesos no negativos.")
    return sum(float(weights[k]) * float(values[k]) / float(references[k]) for k in keys)
