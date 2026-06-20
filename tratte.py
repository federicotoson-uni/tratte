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
