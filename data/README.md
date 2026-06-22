# POLPO supply-chain dataset

`polpo_components.csv` is the per-satellite component and transport table for
POLPO, a cislunar positioning constellation, used by `run_polpo.py`. It is derived
from the POLPO Preliminary Design Review working files and is included here with
the consent of the POLPO / Space Systems Laboratory team.

## Columns

| column | meaning |
|---|---|
| `subsystem` | owning subsystem (ADCS, GNSS, PROP, EPS) |
| `component` | component name |
| `quantity` | units per satellite |
| `mass` | unit mass, free text (`2.7 kg`, `70 g`); parsed by `tratte.parse_mass_kg` |
| `dimensions` | bounding-box or `Ø`-cylinder dimensions in mm; parsed by `tratte.parse_volume_m3` |
| `transport` | ordered modes (Italian: camion=road, treno=rail, nave=sea, aereo=air), joined with `+` |
| `itinerary` | per-leg distances in km, joined with `+`, aligned with `transport` |

## Provenance and scope

Supplier identities and datasheet links are intentionally omitted; routes are
given as per-leg distances and modes only. The file is regenerated from the team
workbook with `openpyxl` — the single place that optional dependency is used; the
engine and the example themselves require only the Python standard library.
