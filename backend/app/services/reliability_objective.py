"""Dimensionless operating score; annual reliability is evaluation only."""
from math import isfinite

OPERATIONAL_UNITS = {
    "overload": "criticality-weighted pu-excess^2 h",
    "utilization": "criticality-weighted pu^2 h",
    "voltage": "pu-excess^2 h", "throughput": "kWh", "losses": "kWh", "cost": "AUD",
}


def reliability_objective(values: dict, references: dict, weights: dict) -> float:
    """Compatibility name with explicitly migrated operational terms."""
    keys = set(OPERATIONAL_UNITS)
    if set(values) != keys or set(references) != keys or set(weights) != keys:
        raise ValueError("Use overload, utilization, voltage, throughput, losses, cost; SAIDI/SAIFI son indicadores posteriores.")
    if any(not isfinite(float(references[k])) or float(references[k]) <= 0 for k in keys):
        raise ValueError("Las referencias deben ser finitas y positivas.")
    if any(not isfinite(float(values[k])) or not isfinite(float(weights[k])) or float(weights[k]) < 0 for k in keys):
        raise ValueError("Valores y pesos deben ser finitos y pesos no negativos.")
    if not any(weights.values()):
        raise ValueError("Se requiere al menos un peso positivo.")
    return sum(float(weights[k]) * float(values[k]) / float(references[k]) for k in keys)
