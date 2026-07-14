"""Demo: route a shipment across the curated Italian graph, sampling the Pareto
front by running scalarized A* under three weightings (green / fast / cheap).
"""
import italy_graph as G

SHIPMENT = {"mass_kg": 3000.0, "volume_m3": 12.0, "cond_kW": 0.0}

WEIGHTINGS = {
    "green": {"co2": 0.8, "cost": 0.1, "time": 0.1},
    "fast": {"time": 0.8, "cost": 0.1, "co2": 0.1},
    "cheap": {"cost": 0.8, "time": 0.1, "co2": 0.1},
}

PAIRS = [
    ("gioia_tauro_port", "padova_interporto"),
    ("cagliari_port", "malpensa_air"),
    ("genova_port", "bari_port"),
]


def fmt_leg(l, nodes):
    if l["kind"] == "transfer":
        return "\u21c4 %s" % l["mode"].split("->")[1]
    return "\u2192 %s (%s %.0f km)" % (nodes[l["to"]]["name"], l["mode"], l["km"])


def show(origin, dest, nodes):
    print("\n=== %s  ->  %s ===" % (nodes[origin]["name"], nodes[dest]["name"]))
    for label, w in WEIGHTINGS.items():
        r = G.route(origin, dest, SHIPMENT, w, nodes)
        if not r:
            print("  [%-5s] nessun percorso" % label)
            continue
        seq = nodes[origin]["name"] + " " + " ".join(fmt_leg(l, nodes) for l in r["legs"])
        print("  [%-5s] %7.0f EUR | %5.1f g | %7.0f kgCO2e" %
              (label, r["cost"], r["time_h"] / 24.0, r["co2"]))
        print("          " + seq)


if __name__ == "__main__":
    nodes = G.load_nodes()
    print("Nodi caricati: %d  (shipment: %.0f kg, %.0f m3)" %
          (len(nodes), SHIPMENT["mass_kg"], SHIPMENT["volume_m3"]))
    for o, d in PAIRS:
        show(o, d, nodes)
