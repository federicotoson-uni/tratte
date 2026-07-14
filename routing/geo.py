"""Geo helpers for the Italian logistics graph.

haversine gives great-circle km; DETOUR inflates it to a plausible real path per
mode. parse_unlocode_coord converts the UN/LOCODE 'Coordinates' field into decimal
degrees, so the curated seed can later be regenerated from the official dump.
"""
import math
import re

R_EARTH = 6371.0  # km


def haversine(a, b):
    """Great-circle distance (km) between (lat, lon) points a and b."""
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2 - la1), math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH * math.asin(math.sqrt(h))


# Winding factor: straight-line -> plausible real path. Air is ~direct; sea inside
# Italy is coastal cabotage so also modest. Pin to routed distances later.
DETOUR = {"road": 1.25, "rail": 1.30, "sea": 1.20, "air": 1.00}


_COORD_RE = re.compile(r"^\s*(\d{2})(\d{2})([NS])\s+(\d{3})(\d{2})([EW])\s*$")


def parse_unlocode_coord(s):
    """UN/LOCODE 'Coordinates' field -> (lat, lon) decimal degrees, or None.

    Format is 'DDMM[N/S] DDDMM[E/W]', e.g. '4424N 00856E' -> (44.4, 8.9333).
    """
    if not s:
        return None
    m = _COORD_RE.match(str(s))
    if not m:
        return None
    dlat, mlat, ns, dlon, mlon, ew = m.groups()
    lat = int(dlat) + int(mlat) / 60.0
    lon = int(dlon) + int(mlon) / 60.0
    if ns == "S":
        lat = -lat
    if ew == "W":
        lon = -lon
    return round(lat, 4), round(lon, 4)
