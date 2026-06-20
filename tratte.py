"""TRATTE - multimodal transport-impact engine (core).

Minimal, importable. Objectives: CO2 (ISO 14083 t-km), time, cost. The novelty
vs naive space-LCA practice is CHARGEABLE WEIGHT (volume-limiting) + clean-room
CONDITIONING. Emission intensities default to the POLPO team's own values so the
naive-vs-model comparison isolates exactly our two additions.

Factors flagged INDICATIVE are to be pinned to GLEC v3.2 / ISO 14083.
"""
import math, re

# Emission intensity (kgCO2e per tonne-km) - POLPO team's values, for apples-to-apples
EF     = {"road": 0.1065, "rail": 0.02782, "sea": 0.006, "air": 0.800}
# Chargeable density (kg per m3): how billed/allocated capacity is consumed per mode
VDIV   = {"road": 333.0, "rail": 333.0, "sea": 1000.0, "air": 167.0}
SPEED  = {"road": 60.0, "rail": 40.0, "sea": 30.0, "air": 800.0}   # km/h (theirs)
DWELL  = {"road": 24.0, "rail": 18.0, "sea": 48.0, "air": 24.0}    # h per stop (theirs)
RATE   = {"road": 0.12, "rail": 0.05, "sea": 0.02, "air": 2.5}     # EUR/t-km INDICATIVE
GRID_EF = 0.40   # kgCO2e/kWh, clean-room conditioning power INDICATIVE
IT_MODE = {"camion": "road", "treno": "rail", "nave": "sea", "aereo": "air"}


def chargeable_kg(mass_kg, volume_m3, mode):
    """max(physical mass, volumetric weight) - the weight you actually pay/allocate."""
    if not volume_m3:
        return mass_kg
    return max(mass_kg, volume_m3 * VDIV[mode])


def leg(mass_kg, volume_m3, mode, km, stops=2, cond_kW=0.0):
    """One transport leg. Returns naive (mass-based) and model (chargeable+cond) CO2,
    plus time (h) and cost (EUR)."""
    w = chargeable_kg(mass_kg, volume_m3, mode)
    t_h = km / SPEED[mode] + DWELL[mode] * stops
    return {
        "mode": mode, "km": km, "charge_kg": w,
        "co2_naive": EF[mode] * (mass_kg / 1000.0) * km,
        "co2_model": EF[mode] * (w / 1000.0) * km + cond_kW * t_h * GRID_EF,
        "co2_cond": cond_kW * t_h * GRID_EF,
        "time_h": t_h,
        "cost": RATE[mode] * (w / 1000.0) * km,
    }


def route(mass_kg, volume_m3, modes, kms, stops=None, cond_kW=0.0):
    """Sum a multi-leg route. modes/kms are parallel lists."""
    stops = stops or [2] * len(modes)
    legs = [leg(mass_kg, volume_m3, m, d, s, cond_kW) for m, d, s in zip(modes, kms, stops)]
    agg = {k: sum(l[k] for l in legs) for k in
           ("co2_naive", "co2_model", "co2_cond", "time_h", "cost")}
    agg["charge_kg"] = max((l["charge_kg"] for l in legs), default=mass_kg)
    agg["legs"] = legs
    return agg


# ---- multi-objective: scalarised cost function + Pareto front --------------
def scalarize(obj, weights, ref):
    """Weighted sum of NORMALISED objectives (all minimised). obj/ref/weights are
    dicts over the same keys (e.g. cost/time/co2). ref normalises each objective
    so they are commensurable (e.g. the max across the candidate options).
    weights are the tunable knobs (alpha/beta/gamma)."""
    return sum(w * (obj[k] / ref[k] if ref.get(k) else 0.0) for k, w in weights.items())


def pareto(options, keys=("cost", "time", "co2")):
    """Return the Pareto-non-dominated subset of `options` (all objectives
    minimised), order preserved. Each option is a dict carrying `keys`."""
    nd = []
    for a in options:
        dominated = any(
            b is not a
            and all(b[k] <= a[k] for k in keys)
            and any(b[k] < a[k] for k in keys)
            for b in options
        )
        if not dominated:
            nd.append(a)
    return nd


# ---- parsers for the POLPO spreadsheets -------------------------------------
def parse_mass_kg(s):
    if s is None:
        return None
    s = str(s)
    m = re.search(r"([\d.]+)", s.replace(",", "."))
    if not m:
        return None
    v = float(m.group(1))
    return v if "kg" in s.lower() else v / 1000.0  # default grams if no 'kg'


def parse_volume_m3(s):
    """Bounding-box volume (what you ship). Returns (vol_m3, flag)."""
    if s is None:
        return None, "missing"
    raw = str(s)
    cyl = "Ø" in raw or "ø" in raw or "diam" in raw.lower()
    nums = [float(x) for x in re.findall(r"[\d]+(?:\.[\d]+)?", raw.replace(",", "."))]
    nums = [n for n in nums if n > 1.0]  # drop stray small tokens, keep mm dims
    if len(nums) >= 3:
        a, b, c = nums[0], nums[1], nums[2]
        return a * b * c * 1e-9, "box"
    if len(nums) == 2:
        a, b = nums
        if cyl:
            return a * a * b * 1e-9, "cyl-bbox"   # D x D x H bounding box
        return a * b * 20.0 * 1e-9, "2D+thk20mm"  # plate, assumed 20 mm thick
    return None, "unparsed"


# ---- command-line interface -------------------------------------------------
def _parse_legs(tokens):
    """['road:50','air:9903'] -> (['road','air'], [50.0, 9903.0])."""
    modes, kms = [], []
    for t in tokens:
        mode, _, km = t.partition(":")
        if mode not in EF:
            raise SystemExit(f"tratte: unknown mode '{mode}' (use {', '.join(EF)})")
        modes.append(mode)
        kms.append(float(km))
    return modes, kms


def _print_route(name, agg):
    print(f"  {name:6} CO2 naive {agg['co2_naive']:8.1f} | model {agg['co2_model']:9.1f} kg"
          f" | charge {agg['charge_kg']:7.0f} kg | {agg['time_h']/24:5.1f} d | EUR {agg['cost']:8.0f}")


def _main(argv=None):
    import argparse
    p = argparse.ArgumentParser(
        prog="tratte",
        description="Multimodal transport-impact for space-system LCA "
                    "(chargeable weight + clean-room conditioning).")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("chargeable", help="chargeable weight = max(mass, V/delta)")
    c.add_argument("--mass", type=float, required=True, help="kg")
    c.add_argument("--volume", type=float, required=True, help="m3 (bounding box)")
    c.add_argument("--mode", required=True, choices=list(EF))

    r = sub.add_parser("route", help="impact of one multimodal route")
    r.add_argument("legs", nargs="+", metavar="mode:km", help="e.g. road:50 air:9903 road:300")
    r.add_argument("--mass", type=float, required=True)
    r.add_argument("--volume", type=float, default=0.0, help="m3 (default 0 = mass only)")
    r.add_argument("--cond", type=float, default=0.0, help="clean-room conditioning kW")

    k = sub.add_parser("compare", help="Pareto front + scalarised pick over route options")
    k.add_argument("--route", action="append", required=True, metavar="name=mode:km,...",
                   help="repeatable, e.g. --route air=road:50,air:9903,road:300")
    k.add_argument("--mass", type=float, required=True)
    k.add_argument("--volume", type=float, default=0.0)
    k.add_argument("--cond", type=float, default=0.0)
    k.add_argument("--weights", default="cost:0.34,time:0.33,co2:0.33",
                   help="e.g. co2:0.8,cost:0.1,time:0.1")

    a = p.parse_args(argv)

    if a.cmd == "chargeable":
        w = chargeable_kg(a.mass, a.volume, a.mode)
        kind = "volume-limited" if w > a.mass else "mass-limited"
        print(f"chargeable {w:.1f} kg  ({w/a.mass:.1f}x mass, {kind})")

    elif a.cmd == "route":
        modes, kms = _parse_legs(a.legs)
        _print_route("route", route(a.mass, a.volume or None, modes, kms, cond_kW=a.cond))

    elif a.cmd == "compare":
        opts = []
        for spec in a.route:
            name, _, legspec = spec.partition("=")
            modes, kms = _parse_legs(legspec.split(","))
            agg = route(a.mass, a.volume or None, modes, kms, cond_kW=a.cond)
            opts.append({"name": name, "cost": agg["cost"], "time": agg["time_h"],
                         "co2": agg["co2_model"], "_agg": agg})
        for o in opts:
            _print_route(o["name"], o["_agg"])
        weights = {p.split(":")[0]: float(p.split(":")[1]) for p in a.weights.split(",")}
        ref = {x: max(o[x] for o in opts) for x in ("cost", "time", "co2")}
        best = min(opts, key=lambda o: scalarize(o, weights, ref))
        print(f"  Pareto-optimal: {[o['name'] for o in pareto(opts)]}")
        print(f"  pick under {weights}: {best['name']}")


if __name__ == "__main__":
    _main()
