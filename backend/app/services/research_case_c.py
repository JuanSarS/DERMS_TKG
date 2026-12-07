"""Finite RDF-guided experiment. All electrical observations come from OpenDSS."""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timedelta
from urllib.parse import quote

from rdflib import RDF, XSD, Graph, Literal, Namespace

TKG = Namespace("https://example.org/derms/tkg#")
BASE = "https://example.org/derms/case-c/"
AVAILABILITY_QUERY = """
PREFIX t: <https://example.org/derms/tkg#>
SELECT DISTINCT ?asset ?state WHERE {
  ?branch t:busTo ?root . ?root t:feeds* ?bus .
  ?asset a t:Storage; t:connectedTo ?bus; t:hasState ?state .
  ?state t:validFrom ?s; t:validTo ?e; t:available true;
         t:usableKwh ?energy; t:ratedKw ?rating .
  FILTER (?s <= ?at && ?at < ?e && ?until <= ?e && ?energy >= ?required && ?rating >= ?power)
  FILTER NOT EXISTS {
    ?event a t:Constraint; t:affects ?asset; t:validFrom ?es; t:validTo ?ee .
    FILTER (?es < ?until && ?at < ?ee)
  }
}
"""


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def score(saidi, saifi, ref_d, ref_f, weight=0.5):
    vals = [saidi, saifi, ref_d, ref_f, weight]
    if not all(math.isfinite(v) for v in vals) or min(ref_d, ref_f) <= 0:
        raise ValueError("Finite indices and positive references required")
    if min(saidi, saifi) < 0 or not 0 <= weight <= 1:
        raise ValueError("Invalid indices or weight")
    return weight * saidi / ref_d + (1 - weight) * saifi / ref_f


class CaseGraph:
    def __init__(self, preflight, run_id, start, hours):
        self.g = Graph()
        self.g.bind("t", TKG)
        self.ns = Namespace(BASE + preflight["model_fingerprint"] + "/")
        self.run = self.ns["experiment/" + run_id]
        self.start = datetime.fromisoformat(start)
        self.end = self.start + timedelta(hours=hours)
        self.recorded = datetime.now().astimezone().isoformat()
        self._availability_cache = {}
        self.storage = {x["element"]: x for x in preflight["storage"]}
        self.add(self.run, RDF.type, TKG.SimulationRun)
        self.add(self.run, TKG.modelFingerprint, Literal(preflight["model_fingerprint"]))
        self.add(self.run, TKG.engineVersion, Literal(preflight["engine_version"]))
        for row in preflight["branches"]:
            a, b = self.bus(row["bus_from"]), self.bus(row["bus_to"])
            branch = self.asset(row["element"])
            self.add(branch, RDF.type, TKG.Branch)
            self.add(branch, RDF.type, TKG.ElectricalAsset)
            if row["element"].casefold().startswith("transformer."):
                self.add(branch, RDF.type, TKG.Transformer)
            self.add(branch, TKG.busFrom, a)
            self.add(branch, TKG.busTo, b)
            self.add(a, RDF.type, TKG.Bus)
            self.add(b, RDF.type, TKG.Bus)
            self.add(a, TKG.feeds, b)
        for name, row in self.storage.items():
            if row["capacity_kwh"] <= 0 or not (
                0 <= row["reserve_kwh"] <= row["soc_kwh"] <= row["capacity_kwh"]
            ):
                raise ValueError("Invalid native Storage energy")
            asset = self.asset(name)
            state = self.ns["state/" + run_id + "/" + quote(name)]
            self.add(asset, RDF.type, TKG.Storage)
            self.add(asset, RDF.type, TKG.ElectricalAsset)
            self.add(asset, TKG.connectedTo, self.bus(row["bus"]))
            self.add(asset, TKG.hasState, state)
            self.add(state, RDF.type, TKG.OperationalState)
            self.interval(state, self.start, self.end, "MODELED_ASSUMPTION")
            self.add(state, TKG.initialEnergySource, Literal("OBSERVED_FROM_OPENDSS"))
            for pred, val in [
                (TKG.available, True),
                (TKG.usableKwh, row["soc_kwh"] - row["reserve_kwh"]),
                (TKG.ratedKw, row["rated_kw"]),
            ]:
                self.add(state, pred, Literal(val))
            self.add(state, TKG.energyUnit, Literal("kWh"))
            self.add(state, TKG.powerUnit, Literal("kW"))
        self.event = self.ns["event/" + run_id + "/area_b_unavailable"]
        self.event_start = self.start + timedelta(hours=17)
        self.event_end = self.start + timedelta(hours=20)
        self.add(self.event, RDF.type, TKG.Constraint)
        self.add(self.event, TKG.affects, self.asset("Storage.area_b"))
        self.add(self.event, TKG.reason, Literal("MODELED maintenance [start,end)"))
        self.interval(self.event, self.event_start, self.event_end, "MODELED_ASSUMPTION")

    def add(self, s, p, o):
        self.g.add((s, p, o))

    def asset(self, name):
        return self.ns["asset/" + quote(name.casefold())]

    def bus(self, name):
        return self.ns["bus/" + quote(name.split(".")[0].casefold())]

    def interval(self, uri, start, end, kind):
        if start.utcoffset() is None or end <= start:
            raise ValueError("Invalid temporal interval")
        for pred, val in [(TKG.validFrom, start), (TKG.validTo, end)]:
            self.add(uri, pred, Literal(val, datatype=XSD.dateTime))
        self.add(uri, TKG.recordedAt, Literal(self.recorded, datatype=XSD.dateTime))
        self.add(uri, TKG.timezone, Literal("America/Bogota"))
        self.add(uri, TKG.evidenceKind, Literal(kind))
        self.add(uri, TKG.forRun, self.run)

    def available(self, at, until=None, power=0, required=0, branch="Line.650632"):
        until = until or at + timedelta(microseconds=1)
        if until <= at:
            raise ValueError("Requested interval must have positive duration")
        for asset in self.g.subjects(RDF.type, TKG.Storage):
            if len(set(self.g.objects(asset, TKG.connectedTo))) != 1:
                raise ValueError("Storage must have one verified native bus")
            states = list(self.g.objects(asset, TKG.hasState))
            if not states:
                raise ValueError("Storage state missing")
            ranges = []
            for state in states:
                for predicate in (
                    TKG.validFrom,
                    TKG.validTo,
                    TKG.available,
                    TKG.usableKwh,
                    TKG.ratedKw,
                ):
                    if len(set(self.g.objects(state, predicate))) != 1:
                        raise ValueError("Missing or contradictory critical assertion")
                start = self.g.value(state, TKG.validFrom).toPython()
                end = self.g.value(state, TKG.validTo).toPython()
                if start.utcoffset() is None or end.utcoffset() is None or start >= end:
                    raise ValueError("Invalid state interval")
                if any(start < e and s < end for s, e in ranges):
                    raise ValueError("Overlapping operational states need explicit resolution")
                ranges.append((start, end))
                if self.g.value(state, TKG.energyUnit) != Literal("kWh") or self.g.value(
                    state, TKG.powerUnit
                ) != Literal("kW"):
                    raise ValueError("Missing or inconsistent units")
        boundaries = sorted({self.start, self.event_start, self.event_end, self.end})
        segment = next(
            (i for i, (s, e) in enumerate(zip(boundaries, boundaries[1:])) if s <= at < until <= e),
            None,
        )
        key = (segment, power, required, branch) if segment is not None else None
        if key is not None and key in self._availability_cache:
            return self._availability_cache[key]
        result = {
            str(row.asset): str(row.state)
            for row in self.g.query(
                AVAILABILITY_QUERY,
                initBindings={
                    "at": Literal(at, datatype=XSD.dateTime),
                    "until": Literal(until, datatype=XSD.dateTime),
                    "required": Literal(float(required)),
                    "power": Literal(float(power)),
                    "branch": self.asset(branch),
                },
            )
        }
        if key is not None:
            self._availability_cache[key] = result
        return result

    def candidates(self, hours):
        """Schedules are planning assumptions; readback is checked separately."""
        names = list(self.storage)
        groups = [[], *[[n] for n in names], names, ["Storage.area_b"]]
        candidates = []
        for i, group in enumerate(groups):
            cid = ["idle", *[n.split(".")[1] for n in names], "combined", "blocked"][i]
            uri = self.ns["candidate/" + str(self.run).split("/")[-1] + "/" + cid]
            self.add(uri, RDF.type, TKG.CandidateAction)
            self.add(uri, TKG.forRun, self.run)
            plans, reason = [], None
            for name in group:
                row = self.storage[name]
                capacity, reserve = row["capacity_kwh"], row["reserve_kwh"]
                energy, values = row["soc_kwh"], []
                for h in range(hours):
                    at = self.start + timedelta(hours=h)
                    power = 0.6 * row["rated_kw"] if 17 <= at.hour < 20 else 0.0
                    if at.hour < 6:
                        power = -min(
                            row["rated_kw"] * 0.4,
                            max(0, 0.85 * capacity - energy)
                            / ((6 - at.hour) * row["charge_efficiency_percent"] / 100),
                        )
                    # All TKG calls precede any OpenDSS job. Planned intervals carry provenance.
                    if power and str(self.asset(name)) not in self.available(
                        at,
                        at + timedelta(hours=1),
                        abs(power),
                        max(power, 0) / (row["discharge_efficiency_percent"] / 100),
                    ):
                        if cid == "blocked":
                            reason = "TEMPORAL_UNAVAILABLE"
                        else:
                            power = 0.0
                    idle = 0.005 * row["rated_kw"]  # explicit feeder parameter, verified in inputs
                    energy += (
                        -power * row["charge_efficiency_percent"] / 100
                        if power < 0
                        else -power / (row["discharge_efficiency_percent"] / 100)
                    ) - idle
                    if energy < reserve - 1e-6 or energy > capacity + 1e-6:
                        reason = "PROJECTED_SOC_LIMIT"
                    values.append(power)
                plans.append({"element": name, "bus": row["bus"], "kw": values})
                self.add(uri, TKG.usesStorage, self.asset(name))
                for state in self.g.objects(self.asset(name), TKG.hasState):
                    self.add(uri, TKG.justifiedBy, state)
            if cid == "blocked":
                self.add(uri, TKG.rejectedBy, self.event)
            result = {
                "candidate_id": cid,
                "uri": str(uri),
                "plans": plans,
                "admissible": reason is None,
                "rejection_reason": reason,
                "event_uri": str(self.event) if reason else None,
            }
            self.add(uri, TKG.status, Literal("ADMISSIBLE" if not reason else "REJECTED"))
            candidates.append(result)
        return candidates


def complete_year(rows):
    if len(rows) != 8760:
        return False
    start = datetime.fromisoformat(rows[0]["timestamp"])
    if start.utcoffset() is None or (
        start.month,
        start.day,
        start.hour,
        start.minute,
        start.second,
        start.microsecond,
    ) != (1, 1, 0, 0, 0, 0):
        return False
    end = start.replace(year=start.year + 1)
    return (end - start).total_seconds() == 8760 * 3600 and all(
        datetime.fromisoformat(row["timestamp"]) == start + timedelta(hours=i)
        and math.isfinite(float(row["load_multiplier"]))
        and float(row["load_multiplier"]) > 0
        for i, row in enumerate(rows)
    )
