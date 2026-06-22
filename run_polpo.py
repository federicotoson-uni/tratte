"""Run TRATTE on the real POLPO supply chain (per satellite).

Inbound: supplier -> integration (Padova), from ListaComponenti.xlsx.
Outbound: integrated satellite (152 kg dry) -> Vandenberg launch site, in a
conditioned clean-room container (the leg the PDR LCA appears to omit).

Compares against the PDR transport figure (34.2 kgCO2e, naive t-km) and the
manufacturing+assembly footprint (9518 kgCO2e/sat).
"""
import math, csv, os
import tratte as T

DATA = os.path.join(os.path.dirname(__file__), "data", "polpo_components.csv")
PDR_TRANSPORT = 34.2     # kgCO2e/sat, their naive inbound figure
PDR_MANUF = 9518.2       # kgCO2e/sat, materials+assembly+(their transport)

def haversine(a, b):
    R = 6371.0
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2 - la1), math.radians(lo2 - lo1)
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(h))

# ---------- INBOUND: parse the POLPO component table and run each item -------
inbound = []
with open(DATA, newline="") as f:
    for row in csv.DictReader(f):
        name = row["component"].strip()
        transport, itin = row["transport"].strip(), row["itinerary"].strip()
        if not name or not transport or not itin:
            continue
        m = T.parse_mass_kg(row["mass"])
        if m is None:
            continue
        q = int(row["quantity"].split()[0]) if row["quantity"][:1].isdigit() else 1
        vol, vflag = T.parse_volume_m3(row["dimensions"])
        modes = [T.IT_MODE[x.strip()] for x in transport.split("+") if x.strip() in T.IT_MODE]
        kms = [float(x) for x in itin.replace(" ", "").split("+") if x]
        if len(modes) != len(kms) or not modes:
            continue
        tot_m, tot_v = m * q, (vol * q if vol else None)
        agg = T.route(tot_m, tot_v, modes, kms)
        inbound.append(dict(name=name, sub=row["subsystem"], qty=q, mass_kg=tot_m,
                            vol_m3=tot_v, vflag=vflag, **agg))

in_naive = sum(c["co2_naive"] for c in inbound)
in_model = sum(c["co2_model"] for c in inbound)

# ---------- RECONCILIATION vs PDR naive inventory --------------------------
# TRATTE must reproduce the PDR's own naive t-km before we claim it missed things.
PDR_TKM = {"road": 16.54, "rail": 4.61, "sea": 169.18, "air": 39.15}
tkm = {m: 0.0 for m in PDR_TKM}
by_mode = {m: [] for m in PDR_TKM}
for c in inbound:
    for lg in c["legs"]:
        m = lg["mode"]; t = lg["co2_naive"] / T.EF[m]
        tkm[m] += t; by_mode[m].append((c["name"], t))
print("Reconciliation vs PDR naive inventory (t-km):")
print(f"  {'mode':5}{'TRATTE':>9}{'PDR':>9}{'delta':>8}")
for m in ("road", "rail", "sea", "air"):
    print(f"  {m:5}{tkm[m]:>9.2f}{PDR_TKM[m]:>9.2f}{tkm[m]-PDR_TKM[m]:>8.2f}")
for m in ("air", "rail"):
    d = tkm[m] - PDR_TKM[m]
    nm, t = min(by_mode[m], key=lambda x: abs(x[1] - d))   # component matching the delta
    print(f"  -> {m} delta {d:+.1f} = '{nm}' ({t:.1f} t-km) OMITTED from PDR transport total")
print()

# ---------- OUTBOUND: integrated satellite -> Vandenberg --------------------
# BASELINE (most defensible): ship by AIR (schedule/cleanliness/value-driven, the
# real practice for satellites to a launch site); sea reported as eco-design lever.
# Fueling happens at Vandenberg -> ship DRY (152 kg).  Container volume DERIVED from
# the stowed-satellite envelope, not guessed.
PADOVA = (45.41, 11.88); VANDENBERG = (34.74, -120.57)
SAT_DRY = 152.0                       # kg dry (propellant loaded at site)
SAT_ENVELOPE = 2.2                    # m3 stowed sat (prop module 1x1x0.7 + bus + stowed appendages)
PACK = 2.7                            # container = cradle + isolation + conditioning + clearance
CONT_VOL = SAT_ENVELOPE * PACK        # ~6 m3 conditioned shipping container
COND_KW = 5.0                         # kW active conditioning   INDICATIVE
air_km = haversine(PADOVA, VANDENBERG)            # great circle
SEA_KM = 13000.0                                  # Genoa->LA via Panama  INDICATIVE

out_air = T.route(SAT_DRY, CONT_VOL, ["road", "air", "road"], [50, air_km, 300],
                  stops=[1, 2, 1], cond_kW=COND_KW)
out_sea = T.route(SAT_DRY, CONT_VOL, ["road", "sea", "road"], [250, SEA_KM, 300],
                  stops=[1, 3, 1], cond_kW=COND_KW)
# naive outbound = mass only, no conditioning (what current practice would book)
out_air_naive = T.route(SAT_DRY, None, ["road", "air", "road"], [50, air_km, 300])["co2_naive"]
out_sea_naive = T.route(SAT_DRY, None, ["road", "sea", "road"], [250, SEA_KM, 300])["co2_naive"]

# ---------- REPORT ----------------------------------------------------------
print(f"POLPO transport per satellite   BASELINE: AIR, dry {SAT_DRY:.0f} kg, "
      f"container {CONT_VOL:.1f} m3 (derived)")
print(f"air leg Padova->Vandenberg = {air_km:.0f} km; sea alternative = eco-design lever\n")
print("INBOUND  supplier -> Padova   (their scope)")
print(f"  naive (mass x t-km, their model) : {in_naive:8.1f} kgCO2e   [PDR reports {PDR_TRANSPORT}]")
print(f"  TRATTE (chargeable weight)       : {in_model:8.1f} kgCO2e   (x{in_model/in_naive:.2f})")

print("\nOUTBOUND integrated sat -> Vandenberg   (omitted in PDR)")
print(f"  AIR  naive {out_air_naive:8.1f} | TRATTE {out_air['co2_model']:9.1f} kgCO2e"
      f"  (charge {out_air['charge_kg']:.0f} kg, cond {out_air['co2_cond']:.0f}, {out_air['time_h']/24:.1f} d)")
print(f"  SEA  naive {out_sea_naive:8.1f} | TRATTE {out_sea['co2_model']:9.1f} kgCO2e"
      f"  (charge {out_sea['charge_kg']:.0f} kg, cond {out_sea['co2_cond']:.0f}, {out_sea['time_h']/24:.1f} d)")

tot_air = in_model + out_air["co2_model"]
tot_sea = in_model + out_sea["co2_model"]
print("\nTOTAL transport (inbound TRATTE + outbound)")
print(f"  via AIR : {tot_air:8.1f} kgCO2e   = {tot_air/PDR_TRANSPORT:5.0f}x the PDR figure,"
      f"  {100*tot_air/PDR_MANUF:5.1f}% of manufacturing")
print(f"  via SEA : {tot_sea:8.1f} kgCO2e   = {tot_sea/PDR_TRANSPORT:5.0f}x the PDR figure,"
      f"  {100*tot_sea/PDR_MANUF:5.1f}% of manufacturing")
print(f"\n  air/sea eco-design lever on outbound: {out_air['co2_model']/out_sea['co2_model']:.1f}x")

# top volume-limited inbound components
print("\nMost volume-limited inbound components (chargeable / mass):")
vl = sorted((c for c in inbound if c["vol_m3"]),
            key=lambda c: c["charge_kg"]/c["mass_kg"], reverse=True)[:5]
for c in vl:
    print(f"  {c['name'][:34]:34} {c['charge_kg']/c['mass_kg']:4.1f}x   "
          f"(mass {c['mass_kg']:.2f} kg, vol {c['vol_m3']*1e3:.1f} L, {c['vflag']})")

# ---------- OPTIMISABLE COST FUNCTION: Pareto + scalarised pick -------------
opts = [
    {"name": "air", "cost": out_air["cost"], "time": out_air["time_h"], "co2": out_air["co2_model"]},
    {"name": "sea", "cost": out_sea["cost"], "time": out_sea["time_h"], "co2": out_sea["co2_model"]},
]
ref = {k: max(o[k] for o in opts) for k in ("cost", "time", "co2")}
print("\nOptimisable cost function (outbound leg):")
print(f"  Pareto-optimal modes: {[o['name'] for o in T.pareto(opts)]}")
for label, w in [("green", {"cost": .1, "time": .1, "co2": .8}),
                 ("fast",  {"cost": .1, "time": .8, "co2": .1}),
                 ("cheap", {"cost": .8, "time": .1, "co2": .1})]:
    best = min(opts, key=lambda o: T.scalarize(o, w, ref))
    print(f"  weights {label:5} -> {best['name']}")

# CSV dump
out = os.path.join(os.path.dirname(__file__), "polpo_transport.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["component", "subsystem", "qty", "mass_kg", "vol_m3", "vol_flag",
                "charge_kg", "co2_naive_kg", "co2_model_kg", "time_h", "cost_eur"])
    for c in inbound:
        w.writerow([c["name"], c["sub"], c["qty"], f"{c['mass_kg']:.3f}",
                    f"{c['vol_m3'] or 0:.5f}", c["vflag"], f"{c['charge_kg']:.2f}",
                    f"{c['co2_naive']:.3f}", f"{c['co2_model']:.3f}",
                    f"{c['time_h']:.1f}", f"{c['cost']:.1f}"])
print(f"\nper-component CSV -> {out}")
