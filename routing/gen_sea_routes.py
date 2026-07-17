"""Regenerate sea_routes.csv from the real marine network (searoute).

WHY (see ROADMAP, Priority 1): a straight line between two ports is not a sea
distance -- it crosses land. Ferry-aggregator numbers are inconsistent (+-20%
between sources) and were sometimes *shorter* than the great circle, which is
physically impossible. This computes the actual shortest sea route around land
for every port pair on a reproducible marine network (via the `searoute`
package), so distances are consistent and citable -- the same kind of routed
distance used in freight-transport emission accounting.

DEV TOOL ONLY: `searoute` is NOT a runtime dependency of TRATTE. Exactly like
openpyxl for the POLPO workbook (see requirements.txt), it is needed only to
regenerate this one CSV; the engine reads the static table with the standard
library alone.

PROVENANCE: searoute v1.6.0 (Gent Halili, Apache-2.0) -- a Python port of
Eurostat's SeaRoute (J. Gaffuri). It routes on MARNET, an open marine network
(Oak Ridge National Labs Global Shipping Lane Network, 2000, with AIS-enriched
European coasts) bundled with the package and shortest-path'd offline: no API,
no key. This is NOT the commercial "Searoutes" API (searoutes.com, AIS-based,
paid) -- same name, unrelated project and data.

CAVEAT: the bundled MARNET is a COARSE grid, so these are visualization-grade
distances, not navigation-precise. Ports snap to the nearest grid node, so short
open-water hops can be off by a few percent and a few ports snap to an offshore
node (Savona, excluded below). The long, land-crossing detours -- the only ones
haversine got badly wrong -- it gets right, which is the point. Good enough for
order-of-magnitude LCA tonne-km (the alternative is a straight line through
land); for real precision use published port-to-port tables (NGA Pub 151) or an
AIS routing API.

Run (in an env with searoute installed):
    pip install searoute
    python3 routing/gen_sea_routes.py
"""
import csv
import os

import searoute as sr

_HERE = os.path.dirname(os.path.abspath(__file__))

# searoute mis-snaps these ports to an offshore marine node, inflating ALL their
# sea legs (e.g. Genova-Savona came out ~280 km for two ports 40 km apart). Rather
# than ship wrong distances, they are left out of the table and fall back at runtime
# to the declared haversine estimate (sea_distance -> source="estimate"). searoute
# gets the genuine land-crossing detours right (Taranto-Bari rounds the heel = 423
# km, not the 80 km straight line), so nothing else needs a hand.
SKIP = {"savona_port"}
NODES = os.path.join(_HERE, "italy_logistics_nodes.csv")
OUT = os.path.join(_HERE, "sea_routes.csv")


def sea_ports():
    """[(id, lat, lon)] for every node that supports the sea mode."""
    ports = []
    with open(NODES, newline="") as f:
        for row in csv.DictReader(f):
            if (row.get("sea") or "0").strip() == "1":
                ports.append((row["id"].strip(), float(row["lat"]), float(row["lon"])))
    return ports


def main():
    ports = sea_ports()
    rows = []
    for i, (ida, la, loa) in enumerate(ports):
        for idb, lb, lob in ports[i + 1:]:
            if ida in SKIP or idb in SKIP:
                continue
            km = sr.searoute([loa, la], [lob, lb], units="km").properties["length"]  # [lon, lat]
            rows.append((ida, idb, round(km)))
    rows.sort()
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["port_a", "port_b", "km", "source"])
        for a, b, km in rows:
            w.writerow([a, b, km, "searoute"])
    print("wrote %d sea routes for %d ports (%d left to haversine fallback: %s) -> %s"
          % (len(rows), len(ports), len(SKIP), ", ".join(sorted(SKIP)) or "none", OUT))


if __name__ == "__main__":
    main()
