"""Robustness sweep for the two team-pending assumptions: container volume (a)
and outbound mode (b), plus conditioning power. Shows the finding's envelope
without needing the team's exact figures - the magnitude moves, the sign does not.
"""
import math, csv, os
import tratte as T

PADOVA = (45.41, 11.88); VANDENBERG = (34.74, -120.57)
SAT_DRY = 152.0
MANUF = 9518.2          # kgCO2e/sat manufacturing+assembly (PDR)
PDR_TRANSPORT = 34.2    # kgCO2e/sat their reported transport
INBOUND_MODEL = 71.0    # kgCO2e/sat, outbound-independent (from run_polpo)
SEA_KM = 13000.0


def haversine(a, b):
    R = 6371.0
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2 - la1), math.radians(lo2 - lo1)
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(h))


AIR_KM = haversine(PADOVA, VANDENBERG)


def outbound(vol, mode, cond_kW):
    if mode == "air":
        r = T.route(SAT_DRY, vol, ["road", "air", "road"], [50, AIR_KM, 300], [1, 2, 1], cond_kW)
    else:
        r = T.route(SAT_DRY, vol, ["road", "sea", "road"], [250, SEA_KM, 300], [1, 3, 1], cond_kW)
    return INBOUND_MODEL + r["co2_model"]


# ---- container x mode sweep (conditioning 5 kW) ----------------------------
print(f"Container x mode sweep (cond 5 kW). Transport CO2/sat, % of manufacturing, x PDR:")
print(f"  {'vol m3':>6}{'AIR kg':>9}{'AIR%':>7}{'AIRx':>6}{'SEA kg':>9}{'SEA%':>7}{'SEAx':>6}")
rows = []
for vol in range(2, 13):
    a = outbound(vol, "air", 5.0); s = outbound(vol, "sea", 5.0)
    rows.append((vol, a, s))
    print(f"  {vol:>6}{a:>9.0f}{100*a/MANUF:>6.0f}%{a/PDR_TRANSPORT:>5.0f}x"
          f"{s:>9.0f}{100*s/MANUF:>6.0f}%{s/PDR_TRANSPORT:>5.0f}x")

# ---- conditioning sensitivity at the 6 m3 baseline -------------------------
print("\nConditioning sensitivity (6 m3):")
for kw in (0, 5, 10):
    a = outbound(6, "air", kw); s = outbound(6, "sea", kw)
    print(f"  {kw:2} kW -> air {a:6.0f} ({100*a/MANUF:3.0f}%)   sea {s:6.0f} ({100*s/MANUF:3.0f}%)")

# ---- envelope: most conservative corner vs most aggressive -----------------
floor = outbound(2, "sea", 0.0)      # sea, smallest container, no conditioning
ceil_ = outbound(12, "air", 10.0)    # air, oversize, high conditioning
print(f"\nENVELOPE across all assumptions:")
print(f"  floor  (sea, 2 m3, 0 kW)  : {floor:7.0f} kg = {100*floor/MANUF:4.1f}% manuf = {floor/PDR_TRANSPORT:3.0f}x PDR")
print(f"  ceiling(air,12 m3,10 kW)  : {ceil_:7.0f} kg = {100*ceil_/MANUF:4.0f}% manuf = {ceil_/PDR_TRANSPORT:3.0f}x PDR")
print(f"  -> transport is NEVER the 0.4% the PDR reports; floor alone is {floor/PDR_TRANSPORT:.0f}x it.")

out = os.path.join(os.path.dirname(__file__), "polpo_sensitivity.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["container_m3", "air_kg", "air_pct_manuf", "sea_kg", "sea_pct_manuf"])
    for vol, a, s in rows:
        w.writerow([vol, f"{a:.1f}", f"{100*a/MANUF:.2f}", f"{s:.1f}", f"{100*s/MANUF:.2f}"])
print(f"\nsweep CSV -> {out}")
