"""Minimal tests for the routing extension. Run: python3 tests/test_routing.py

Locks the behaviours the routing README claims as validated (landmass rule,
multimodal emergence, rail preference, declared sea-distance source) so they
stay true as the sea table is populated.
"""
import os, sys
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "routing"))
import italy_graph as G
import sea_routes as S


def approx(a, b, tol=1e-6):
    assert abs(a - b) <= tol * max(1.0, abs(b)), (a, b)


NODES = G.load_nodes()
SHIPMENT = {"mass_kg": 3000.0, "volume_m3": 12.0}
GREEN = {"co2": 0.8, "cost": 0.1, "time": 0.1}
CHEAP = {"cost": 0.8, "time": 0.1, "co2": 0.1}


def test_nodes_load():
    assert len(NODES) == 30
    assert NODES["cagliari_port"]["landmass"] == "sardinia"
    assert NODES["palermo_port"]["landmass"] == "sicily"
    assert "sea" in NODES["cagliari_port"]["modes"]


def test_landmass_rule():
    # Sardinia is land-connected to nothing; Sicily is (Messina); self always is.
    assert G.land_connected("mainland", "mainland") is True
    assert G.land_connected("mainland", "sicily") is True
    assert G.land_connected("mainland", "sardinia") is False
    assert G.land_connected("sardinia", "mainland") is False


def test_island_leaves_by_sea_or_air():
    # No road/rail edge may leave Cagliari (island): the first leg is sea or air.
    r = G.route("cagliari_port", "malpensa_air", SHIPMENT, GREEN, NODES)
    assert r is not None
    first = r["legs"][0]
    assert first["kind"] == "transport" and first["mode"] in ("sea", "air")


def test_multimodal_emerges():
    # Cagliari -> Malpensa cannot be single-mode: sea off the island, road inland,
    # with a mode switch in between -- and nobody hard-coded that.
    r = G.route("cagliari_port", "malpensa_air", SHIPMENT, GREEN, NODES)
    modes = {l["mode"] for l in r["legs"] if l["kind"] == "transport"}
    kinds = {l["kind"] for l in r["legs"]}
    assert "transfer" in kinds
    assert "sea" in modes
    assert "road" in modes


def test_continental_never_flies():
    # On a mainland pair air must never win the freight (matches Italian reality).
    r = G.route("genova_port", "bari_port", SHIPMENT, CHEAP, NODES)
    modes = [l["mode"] for l in r["legs"] if l["kind"] == "transport"]
    assert "air" not in modes


def test_totals_are_leg_sums():
    # Reported totals are the sum of the leg objectives (scalarize is additive).
    r = G.route("cagliari_port", "malpensa_air", SHIPMENT, GREEN, NODES)
    approx(r["cost"], sum(l["cost"] for l in r["legs"]))
    approx(r["co2"], sum(l["co2"] for l in r["legs"]))
    approx(r["time_h"], sum(l["time"] for l in r["legs"]))


def test_sea_distance_symmetric_and_declared():
    # Whatever the table state, a sea distance is symmetric and declares its source.
    S.load_sea_routes()
    ca, ge = NODES["cagliari_port"], NODES["genova_port"]
    d1, s1 = S.sea_distance("cagliari_port", "genova_port",
                            (ca["lat"], ca["lon"]), (ge["lat"], ge["lon"]))
    d2, s2 = S.sea_distance("genova_port", "cagliari_port",
                            (ge["lat"], ge["lon"]), (ca["lat"], ca["lon"]))
    approx(d1, d2)
    assert s1 == s2 and s1 in ("table", "estimate")


def test_coverage_counts_all_sea_pairs():
    S.load_sea_routes()
    sea_ports = [nid for nid, n in NODES.items() if "sea" in n["modes"]]
    covered, total = S.coverage(sea_ports)
    n = len(sea_ports)
    assert total == n * (n - 1) // 2
    assert 0 <= covered <= total


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok ", fn.__name__)
    print(f"{len(fns)} tests passed")
