# TRATTE

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20794737.svg)](https://doi.org/10.5281/zenodo.20794737)
[![tests](https://github.com/federicotoson-uni/tratte/actions/workflows/tests.yml/badge.svg)](https://github.com/federicotoson-uni/tratte/actions/workflows/tests.yml)

**Transport Routing Assessment of Time, Tariff & Emissions** — multimodal
transport-impact estimation for space-system LCA.

TRATTE turns a *supplier → integration → launch-site* logistics chain into the
three numbers an environmental assessment needs — CO₂, time and cost, i.e. the
acronym's **T**ime, **T**ariff and **E**missions — across road, rail, sea and air,
and exposes them as a single optimisable cost function. The name also reads as the
Italian *tratte*, "transport legs".

It is **not** a re-implementation of a generic freight calculator: EcoTransIT
World, the GLEC Framework / ISO 14083 and the Climatiq API already do that well.
TRATTE fills the seam those tools leave open for the **space sector**, where
current LCA practice systematically *omits* and *under-estimates* transport:

- **Chargeable weight** `w = max(mass, V / δ_mode)` — spacecraft hardware is
  low-density and ships *volume-limited*, so `mass × distance` under-counts it.
- **Clean-room conditioning** — a mass-independent energy term that penalises
  slow modes.
- **The launch-campaign leg** (integrated satellite → launch site), routinely
  left out of space LCAs altogether.

## Why it matters — the POLPO worked example

Run on the real supply chain of **POLPO** (a 24-satellite cislunar PNT
constellation, 152 kg dry, launched on Falcon 9 from Vandenberg), TRATTE first
reproduces the mission PDR's own transport inventory to the tonne-kilometre
(`sea 169.18 = 169.18`), then shows what it missed:

| accounting | transport CO₂ / sat | vs PDR figure | vs manufacturing |
|---|---|---|---|
| PDR (naive, inbound only) | 34.2 kgCO₂e | — | 0.4 % |
| **TRATTE — ship by air** | **8.2 tCO₂e** | **241×** | **86.5 %** |
| **TRATTE — ship by sea** | **1.9 tCO₂e** | **56×** | **20.2 %** |

The PDR omits the satellite→launch-site leg and two of the heaviest components
(solar array, battery) from its transport total, and accounts the rest on
physical mass. Properly accounted, transport is **comparable to the entire
manufacturing footprint**, and the **mode choice (air vs sea) is a 4.4× eco-design
lever**. Even ignoring chargeable weight and conditioning, the omitted air leg
alone is 35× the reported figure.

## Install & run

No third-party dependencies — Python 3.8+ standard library only.

```bash
python3 run_polpo.py        # the POLPO case study + reconciliation
python3 run_sensitivity.py  # robustness sweep
python3 tests/test_tratte.py
python3 -m tratte --help    # command-line interface
```

## API (single module, `tratte.py`)

```python
import tratte as T

T.chargeable_kg(10.0, 1.0, "air")          # -> 167.0  (1 m³ bills as 167 kg by air)
leg  = T.leg(152.0, 5.9, "air", 9903)      # one leg: naive vs model CO₂, time, cost
route = T.route(152.0, 5.9, ["road","air","road"], [50, 9903, 300], cond_kW=5.0)

# optimisable cost function: tune the weights, read the Pareto front
ref  = {"cost": .., "time": .., "co2": ..}
T.scalarize(option, {"cost":0.1, "time":0.1, "co2":0.8}, ref)   # "green" pick
T.pareto([air_option, sea_option])                              # non-dominated set
```

## Command line

```bash
python3 -m tratte chargeable --mass 152 --volume 5.9 --mode air
#   chargeable 985.3 kg  (6.5x mass, volume-limited)

python3 -m tratte route road:50 air:9903 road:300 --mass 152 --volume 5.9 --cond 5
#   route  CO2 naive 1209.9 | model 8203.6 kg | charge 1965 kg | 6.8 d | EUR 24476

python3 -m tratte compare --mass 152 --volume 5.9 --cond 5 \
    --route air=road:50,air:9903,road:300 \
    --route sea=road:250,sea:13000,road:300 \
    --weights co2:0.8,cost:0.1,time:0.1
#   Pareto-optimal: ['air', 'sea']   pick under co2-weighted: sea
```

## Methodology & assumptions

- Emission intensities follow ISO 14083 / GLEC (the POLPO example uses the team's
  own values for an apples-to-apples comparison; pin to GLEC v3.2 for release).
- Chargeable density `δ`: air 167, road/rail 333, sea 1000 kg/m³.
- Volume is the shipped **bounding box** parsed from datasheet dimensions.
- Conditioning and container volume are documented, flagged assumptions (see
  `run_polpo.py`); they change the magnitude, not the sign, of the finding.

## Status

Research software with a reproducible worked example. The POLPO component data in
`data/` is included with the consent of the POLPO / Space Systems Laboratory team
(supplier identities omitted — see `data/README.md`). A companion software paper
(`paper.md`) and a Zenodo archive accompany the release.

## Acknowledgements

The bundled example uses data from the **POLPO** student mission (Space Systems
Laboratory, University of Padova), reused with the team's consent. See
[`data/README.md`](data/README.md#polpo-mission-team-data-credits) for the full
mission team and data provenance.

## Contributing

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md).

## License

MIT — see [LICENSE](LICENSE).

## Citation

Archived on Zenodo — cite the concept DOI
[10.5281/zenodo.20794737](https://doi.org/10.5281/zenodo.20794737) (always
resolves to the latest version). A companion software paper is in preparation
(target: JOSS / SoftwareX). See [FINDING.md](FINDING.md) for the scientific result.
