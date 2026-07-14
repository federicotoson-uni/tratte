"""Italian multimodal logistics graph + scalarized A* routing.

The graph is *layered by mode*: a search state is (node_id, mode). Two kinds of
edge exist:
  - transport: (A, m) -> (B, m), for nodes A, B that both support mode m. Weight
    is TRATTE's per-leg CO2/time/cost over the (detoured) great-circle distance.
  - transfer:  (A, m1) -> (A, m2), switching mode at the same node, with a
    transshipment penalty (handling time + flat cost).

Each edge is scalarised to ONE number via TRATTE's scalarize(), so a standard
shortest-path search applies. A* uses an admissible heuristic: straight-line
distance to the goal times the cheapest possible per-km rate of each objective.

MVP scope: curated seed nodes (italy_logistics_nodes.csv) and TRATTE's global
per-mode factors. Next steps: per-edge parameters, real sea distances, OSM last
mile.
"""
import csv
import os
import sys
import heapq
import itertools

# routing/ e' un sottopacchetto: rendi importabili i moduli fratelli (geo, sea_routes)
# e tratte.py dalla root del repo senza dipendere dalla cwd. Stesso schema di tests/.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))

import tratte as T
from geo import haversine, DETOUR
from sea_routes import sea_distance

MODES = ("road", "rail", "sea", "air")

# Massa continentale: gli archi STRADA e FERRO esistono solo fra nodi collegati via
# terra. La Sardegna non lo e' con nessuno (si esce solo via mare o aria); la Sicilia
# lo e' col continente (traghetto di Messina). Senza questa regola il motore manda
# un camion da Cagliari a Milano attraversando il Tirreno.
LAND_LINKS = {("mainland", "sicily"), ("sicily", "mainland")}

# Fixed normalisation scales so the three objectives are commensurable. Only the
# ratios matter; these are the rough magnitude of a full Italian route.
REF = {"cost": 5000.0, "time": 200.0, "co2": 3000.0}  # EUR, hours, kgCO2e

# A mode is only plausible above this straight-line distance (km): no 30 km flights.
MIN_KM = {"road": 0.0, "rail": 40.0, "sea": 60.0, "air": 250.0}

# Transshipment penalty when switching mode at a node: handling hours + flat EUR.
TRANSFER_H = {"road": 3.0, "rail": 6.0, "sea": 24.0, "air": 12.0}
TRANSFER_COST = 150.0


def load_nodes(path=None):
    """Load the node table into {id: {id, unlocode, name, lat, lon, modes}}."""
    path = path or os.path.join(os.path.dirname(__file__), "italy_logistics_nodes.csv")
    nodes = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            nid = row["id"].strip()
            nodes[nid] = {
                "id": nid,
                "unlocode": (row.get("unlocode") or "").strip(),
                "name": row["name"].strip(),
                "lat": float(row["lat"]),
                "lon": float(row["lon"]),
                "landmass": (row.get("landmass") or "mainland").strip(),
                "modes": {m for m in MODES if (row.get(m) or "0").strip() == "1"},
            }
    return nodes


def land_connected(a, b):
    """True se due nodi sono raggiungibili via terra (strada/ferro)."""
    return a == b or (a, b) in LAND_LINKS


def _coord(n):
    return (n["lat"], n["lon"])


def _transport_leg(shipment, mode, straight_km):
    """One transport edge -> TRATTE leg dict (naive/model CO2, time, cost)."""
    km = straight_km * DETOUR[mode]
    return T.leg(shipment["mass_kg"], shipment.get("volume_m3"), mode, km,
                 stops=2, cond_kW=shipment.get("cond_kW", 0.0))


def _min_rates(shipment):
    """Per-km lower bounds on each objective, for the admissible heuristic.

    chargeable >= physical mass, detour >= 1 and dwell/conditioning >= 0, so using
    physical mass, the cheapest mode per objective, and zero fixed terms can never
    overestimate the true remaining cost.
    """
    t = shipment["mass_kg"] / 1000.0  # tonnes
    min_cost_km = min(T.RATE[m] * t for m in MODES)   # EUR / km
    min_co2_km = min(T.EF[m] * t for m in MODES)      # kgCO2e / km
    min_time_km = 1.0 / max(T.SPEED[m] for m in MODES)  # h / km
    return min_cost_km, min_co2_km, min_time_km


def _heuristic(node, goal_node, weights, rates):
    d = haversine(_coord(node), _coord(goal_node))
    mc, mco2, mt = rates
    objs = {"cost": mc * d, "time": mt * d, "co2": mco2 * d}
    return T.scalarize(objs, weights, REF)


def _neighbors(state, nodes, shipment, weights):
    nid, mode = state
    n = nodes[nid]
    out = []
    # transport within the current mode
    if mode in n["modes"]:
        for nid2, n2 in nodes.items():
            if nid2 == nid or mode not in n2["modes"]:
                continue
            # REGOLA LANDMASS: strada e ferro solo fra nodi collegati via terra.
            if mode in ("road", "rail") and not land_connected(n["landmass"], n2["landmass"]):
                continue
            straight = haversine(_coord(n), _coord(n2))
            if straight < MIN_KM[mode]:
                continue
            if mode == "sea":
                # distanza marittima reale se in tabella, altrimenti stima marcata
                km, src = sea_distance(nid, nid2, _coord(n), _coord(n2))
                lg = T.leg(shipment["mass_kg"], shipment.get("volume_m3"), "sea", km,
                           stops=2, cond_kW=shipment.get("cond_kW", 0.0))
            else:
                src = "estimate"
                lg = _transport_leg(shipment, mode, straight)
            objs = {"cost": lg["cost"], "time": lg["time_h"], "co2": lg["co2_model"]}
            rec = {"kind": "transport", "mode": mode, "frm": nid, "to": nid2,
                   "km": lg["km"], "dist_source": src, **objs}
            out.append(((nid2, mode), T.scalarize(objs, weights, REF), rec))
    # transfer to another mode available at this node
    for m2 in n["modes"]:
        if m2 == mode:
            continue
        objs = {"cost": TRANSFER_COST, "time": TRANSFER_H[m2], "co2": 0.0}
        rec = {"kind": "transfer", "mode": "%s->%s" % (mode, m2), "frm": nid,
               "to": nid, "km": 0.0, **objs}
        out.append(((nid, m2), T.scalarize(objs, weights, REF), rec))
    return out


def route(origin, dest, shipment, weights, nodes=None):
    """Best (origin -> dest) multimodal route under `weights`.

    weights: dict over cost/time/co2 (e.g. {"co2":0.8,"cost":0.1,"time":0.1}).
    Returns dict with real totals (cost, time_h, co2), the scalar objective, and
    the ordered legs; or None if unreachable.
    """
    nodes = nodes or load_nodes()
    for x in (origin, dest):
        if x not in nodes:
            raise KeyError("unknown node: %s" % x)
    goal_node = nodes[dest]
    rates = _min_rates(shipment)

    start_states = [(origin, m) for m in nodes[origin]["modes"]] or [(origin, "road")]
    g = {s: 0.0 for s in start_states}
    came = {s: None for s in start_states}
    cnt = itertools.count()
    pq = []
    for s in start_states:
        heapq.heappush(pq, (_heuristic(nodes[s[0]], goal_node, weights, rates),
                            next(cnt), 0.0, s))

    while pq:
        _, _, gc, s = heapq.heappop(pq)
        if gc > g.get(s, float("inf")):
            continue
        for ns, w, rec in _neighbors(s, nodes, shipment, weights):
            ng = gc + w
            if ng < g.get(ns, float("inf")):
                g[ns] = ng
                came[ns] = (s, rec)
                heapq.heappush(pq, (ng + _heuristic(nodes[ns[0]], goal_node, weights, rates),
                                    next(cnt), ng, ns))

    goal_states = [(dest, m) for m in MODES if (dest, m) in g]
    if not goal_states:
        return None
    best = min(goal_states, key=lambda s: g[s])

    legs = []
    s = best
    while came.get(s):
        prev, rec = came[s]
        legs.append(rec)
        s = prev
    legs.reverse()

    return {
        "scalar": g[best],
        "cost": sum(l["cost"] for l in legs),
        "time_h": sum(l["time"] for l in legs),
        "co2": sum(l["co2"] for l in legs),
        "legs": legs,
        "path": [origin] + [l["to"] for l in legs if l["kind"] == "transport"],
    }
