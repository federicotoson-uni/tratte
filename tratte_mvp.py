#!/usr/bin/env python3
"""TRATTE - MVP transport-impact engine.

Chargeable weight + 3-objective cost function (cost / time / CO2), run on the
three SusLifePath case studies to test two things:
  (i)  are space payloads VOLUME-limited (chargeable >> physical mass)?
  (ii) does (chargeable weight + clean-room conditioning) make transport cross
       the "negligible" threshold vs manufacturing GWP, where the naive
       mass x distance model says it doesn't?

Pure stdlib. Coordinates hardcoded for the 3 cases (in production: UN/LOCODE
lookup from Jacopo's table). ALL emission/rate factors are INDICATIVE, of the
order of GLEC v3.2 / ISO 14083 - flagged TODO to pin to published values.
"""
import math
from dataclasses import dataclass

# ---- factors (INDICATIVE - pin to GLEC v3.2 / ISO 14083) --------------------
EF   = {"air": 0.60, "road": 0.10, "rail": 0.025, "sea": 0.015}  # kgCO2e / tonne-km, WTT+TTW
VDIV = {"air": 167.0, "road": 333.0, "rail": 333.0, "sea": 1000.0}  # kg / m3 (chargeable density)
SPEED= {"air": 800.0, "road": 70.0, "rail": 60.0, "sea": 35.0}   # km/h
DWELL= {"air": 48.0, "road": 6.0,  "rail": 12.0, "sea": 72.0}    # h handling per leg
RATE = {"air": 2.5,  "road": 0.12, "rail": 0.05, "sea": 0.02}    # EUR / tonne-km (rough)
DETOUR={"air": 1.00, "road": 1.25, "rail": 1.20, "sea": 1.20}    # great-circle -> real path
FIXED_COST = 250.0   # EUR / shipment
GRID_EF    = 0.40    # kgCO2e / kWh (clean-room conditioning power)

COORD = {  # (lat, lon)
    "PADOVA": (45.41, 11.88), "MXP": (45.63, 8.72),
    "LAX": (33.94, -118.41), "VANDENBERG": (34.74, -120.57),
    "FRIEDRICHSHAFEN": (47.67, 9.51), "BREMERHAVEN": (53.54, 8.58),
    "TOULOUSE": (43.63, 1.37), "KOUROU": (5.16, -52.65),
}

def haversine(a, b):
    R = 6371.0
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2 - la1), math.radians(lo2 - lo1)
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))

@dataclass
class Leg:
    frm: str; to: str; mode: str

@dataclass
class Case:
    name: str; mass_kg: float; volume_m3: float; cond_kW: float
    legs: list; manuf_gwp_kg: float

def chargeable_kg(mass_kg, volume_m3, mode):
    return max(mass_kg, volume_m3 * VDIV[mode])

def evaluate(c):
    cost = FIXED_COST; time_h = 0.0
    co2_naive = 0.0      # current practice: physical mass x distance x EF
    co2_charge = 0.0     # our model: chargeable mass x distance x EF
    co2_cond = 0.0       # clean-room conditioning, mass-independent
    wmax = 0.0
    for lg in c.legs:
        d = haversine(COORD[lg.frm], COORD[lg.to]) * DETOUR[lg.mode]
        w = chargeable_kg(c.mass_kg, c.volume_m3, lg.mode)
        wmax = max(wmax, w)
        t_h = d / SPEED[lg.mode] + DWELL[lg.mode]
        time_h += t_h
        co2_naive  += EF[lg.mode] * (c.mass_kg/1000.0) * d
        co2_charge += EF[lg.mode] * (w/1000.0) * d
        co2_cond   += c.cond_kW * t_h * GRID_EF
        cost += RATE[lg.mode] * (w/1000.0) * d
    co2_model = co2_charge + co2_cond
    return dict(charge=wmax, vol_lim=wmax/c.mass_kg,
                co2_naive=co2_naive, co2_model=co2_model, co2_cond=co2_cond,
                under=co2_model/co2_naive if co2_naive else float('nan'),
                pct_manuf=100*co2_model/c.manuf_gwp_kg,
                cost=cost, days=time_h/24.0)

CASES = [
    Case("RedPill 2P", 0.435, 0.027, 0.0,
         [Leg("PADOVA","MXP","road"), Leg("MXP","LAX","air"), Leg("LAX","VANDENBERG","road")],
         33.2),                       # manuf GWP: his OpenLCA (solid)
    Case("Sentinel-6", 1192.0, 18.75, 8.0,
         [Leg("FRIEDRICHSHAFEN","LAX","air"), Leg("LAX","VANDENBERG","road")],
         1192*55.0),                  # manuf GWP: scaled 55 kg/kg (TODO: sentinel6_v1)
    Case("ENVISAT", 8211.0, 80.0, 12.0,
         [Leg("TOULOUSE","BREMERHAVEN","road"), Leg("BREMERHAVEN","KOUROU","sea")],
         8211*50.0),                  # manuf GWP: scaled 50 kg/kg (TODO: envisat_v1)
]

hdr = f"{'case':<12}{'mass kg':>9}{'charge kg':>11}{'vol-lim':>8}" \
      f"{'CO2 naive':>11}{'CO2 model':>11}{'under x':>9}{'% manuf':>9}{'cost EUR':>10}{'days':>7}"
print(hdr); print("-"*len(hdr))
for c in CASES:
    r = evaluate(c)
    print(f"{c.name:<12}{c.mass_kg:>9.3f}{r['charge']:>11.1f}{r['vol_lim']:>7.1f}x"
          f"{r['co2_naive']:>11.1f}{r['co2_model']:>11.1f}{r['under']:>8.1f}x"
          f"{r['pct_manuf']:>8.1f}%{r['cost']:>10.0f}{r['days']:>7.1f}")

# ---- Pareto seed: Sentinel-6 air (baseline) vs all-sea alternative ----------
print("\nPareto trade-off (Sentinel-6) - air vs sea, same cargo:")
print(f"{'option':<8}{'cost EUR':>10}{'days':>7}{'CO2 kg':>10}")
SEA_KM = 12500.0   # FDH->Bremerhaven->Panama->LA port, sea (illustrative)
for opt, mode, d_air in [("air","air",None),("sea","sea",SEA_KM)]:
    c = CASES[1]
    if opt == "air":
        r = evaluate(c); cost, days, co2 = r['cost'], r['days'], r['co2_model']
    else:
        w = chargeable_kg(c.mass_kg, c.volume_m3, "sea")
        t_h = SEA_KM/SPEED["sea"] + DWELL["sea"]
        cost = FIXED_COST + RATE["sea"]*(w/1000)*SEA_KM
        co2  = EF["sea"]*(w/1000)*SEA_KM + c.cond_kW*t_h*GRID_EF
        days = t_h/24.0
    print(f"{opt:<8}{cost:>10.0f}{days:>7.1f}{co2:>10.1f}")
