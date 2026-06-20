"""Minimal tests for the TRATTE engine. Run: python3 tests/test_tratte.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tratte as T


def approx(a, b, tol=1e-6):
    assert abs(a - b) <= tol * max(1.0, abs(b)), (a, b)


def test_chargeable_mass_wins():
    # dense cargo -> physical mass is the chargeable weight
    assert T.chargeable_kg(100.0, 0.01, "air") == 100.0


def test_chargeable_volume_wins():
    # 1 m3 by air bills as 167 kg even at 10 kg actual
    assert T.chargeable_kg(10.0, 1.0, "air") == 167.0


def test_parse_mass():
    approx(T.parse_mass_kg("2.7 kg"), 2.7)
    approx(T.parse_mass_kg("70 g"), 0.07)


def test_parse_volume_box():
    v, flag = T.parse_volume_m3("100 x 100 x 100 mm")
    approx(v, 1e-3)
    assert flag == "box"


def test_model_ge_naive_when_volume_limited():
    l = T.leg(10.0, 1.0, "air", 1000.0)   # volume-limited -> model uses chargeable
    assert l["co2_model"] >= l["co2_naive"]


def test_pareto_tradeoff_keeps_both():
    air = {"name": "air", "cost": 3, "time": 1, "co2": 8}
    sea = {"name": "sea", "cost": 1, "time": 6, "co2": 2}
    assert {o["name"] for o in T.pareto([air, sea])} == {"air", "sea"}


def test_pareto_drops_dominated():
    good = {"cost": 1, "time": 1, "co2": 1}
    bad = {"cost": 2, "time": 2, "co2": 2}
    assert T.pareto([good, bad]) == [good]


def test_scalarize_weighting():
    ref = {"co2": 10.0}
    green = T.scalarize({"co2": 2.0}, {"co2": 1.0}, ref)
    approx(green, 0.2)


def test_cli_parse_legs():
    modes, kms = T._parse_legs(["road:50", "air:9903"])
    assert modes == ["road", "air"]
    approx(kms[1], 9903.0)


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok ", fn.__name__)
    print(f"{len(fns)} tests passed")
