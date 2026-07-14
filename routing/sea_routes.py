"""Distanze marittime porto-porto: tabella pre-impostata + fallback dichiarato.

MOTIVAZIONE (vedi roadmap, Priorita' 1)
---------------------------------------
La distanza in linea d'aria (haversine) NON e' una distanza marittima: la retta
fra due porti attraversa la terraferma. Cagliari->Trieste in retta taglia la
penisola; la rotta vera gira attorno allo stivale.

Approssimare la geometria (waypoint intermedi) e' stato provato e scartato: non e'
un problema di geometria, e' un problema di DATI. La soluzione e' dichiarare le
distanze reali per le coppie che contano, e segnalare esplicitamente quando si sta
usando una stima invece di un dato.

STATO: impalcatura pronta, TABELLA DA POPOLARE.
`sea_routes.csv` contiene le intestazioni e nessun dato. Finche' resta vuota, ogni
chiamata ripiega su haversine e viene marcata con source="estimate" - il motore
funziona, ma le tratte marittime sono sbagliate e lo dichiara.

DA FARE: popolare sea_routes.csv con le distanze marittime reali (fonte: tavole di
distanze porto-porto, es. SeaRates / distanze nautiche pubblicate). Con ~15 scali
italiani rilevanti bastano poche decine di righe. La tabella e' SIMMETRICA: si
scrive una riga sola per coppia, viene letta in entrambi i versi.
"""
import csv
import os

from geo import haversine, DETOUR

_TABLE = None


def _key(a, b):
    """Chiave simmetrica: la distanza A->B e' la stessa di B->A."""
    return (a, b) if a <= b else (b, a)


def load_sea_routes(path=None):
    """Carica sea_routes.csv in {(porto_a, porto_b): km}."""
    global _TABLE
    path = path or os.path.join(os.path.dirname(__file__), "sea_routes.csv")
    table = {}
    if os.path.exists(path):
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                a = (row.get("port_a") or "").strip()
                b = (row.get("port_b") or "").strip()
                km = (row.get("km") or "").strip()
                if not a or not b or not km:
                    continue
                table[_key(a, b)] = float(km)
    _TABLE = table
    return table


def sea_distance(a, b, coord_a, coord_b):
    """Distanza marittima (km) fra due porti.

    Ritorna (km, source) dove source e':
      "table"    -> distanza marittima reale, presa da sea_routes.csv
      "estimate" -> haversine x DETOUR, la coppia non e' in tabella. NON e' una
                    distanza marittima: puo' attraversare la terraferma.

    Il flag NON e' decorativo: e' la dichiarazione di quale dato sta entrando nel
    calcolo, coerente con il modo in cui TRATTE tratta le assunzioni (dichiarate,
    non nascoste).
    """
    if _TABLE is None:
        load_sea_routes()
    km = _TABLE.get(_key(a, b))
    if km is not None:
        return km, "table"
    return haversine(coord_a, coord_b) * DETOUR["sea"], "estimate"


def coverage(port_ids):
    """Quante coppie fra `port_ids` sono coperte dalla tabella. Utile per sapere
    quanto manca al completamento della Priorita' 1."""
    if _TABLE is None:
        load_sea_routes()
    ports = list(port_ids)
    total = covered = 0
    for i, a in enumerate(ports):
        for b in ports[i + 1:]:
            total += 1
            if _key(a, b) in _TABLE:
                covered += 1
    return covered, total
