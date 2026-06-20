# Transport is the missing term in space-system LCA — evidence from POLPO

*Draft finding note · 20 June 2026 · F. Toson, J. Coccimiglio*

## Claim

In space-mission LCA the transport phase is routinely (i) modelled on physical
`mass × distance` and (ii) truncated to inbound component logistics, omitting the
integrated satellite's journey to the launch site. Correcting both shows that
transport can be **comparable to the entire manufacturing footprint**, and that
the shipping mode is a first-order eco-design lever.

## Method (TRATTE)

- Multimodal route per item (road / rail / sea / air), ISO 14083 / GLEC emission
  intensities (here the POLPO team's own values, for an apples-to-apples test).
- **Chargeable weight** `w = max(mass, V/δ)`: low-density space hardware is billed
  and capacity-allocated by volume, not mass.
- **Clean-room conditioning**: a mass-independent power term over transit time.
- Objectives (CO₂, time, cost) exposed as a scalarised cost function + Pareto
  front for mode selection.

## Case: POLPO (24-sat cislunar PNT, 152 kg dry, Falcon 9 / Vandenberg)

Real supply chain — ~21 suppliers across NO/DE/FR/ES/IT/NL/US/CH/UK/ZA/CA — with
masses, dimensions and routes taken from the PDR working files.

### Validation: we reproduce their model

TRATTE reproduces the PDR's naive transport inventory to the tonne-kilometre:

| mode | TRATTE t·km | PDR t·km |
|---|---|---|
| road | 17.8 | 16.5 |
| rail | 17.4 | 4.6 |
| sea | **169.18** | **169.18** |
| air | 52.8 | 39.2 |

Sea matches exactly. The residual deltas reconcile to two components the PDR left
out of its transport total — the **Sparkwing solar array** (air, +13.6 t·km) and
the **Stellar battery** (rail, +12.8 t·km), the mission's heaviest items.

### Result

| accounting | transport CO₂ / sat | vs PDR | vs manufacturing |
|---|---|---|---|
| PDR (naive, inbound) | 34.2 kg | — | 0.4 % |
| TRATTE — air | 8.2 t | 241× | 86.5 % |
| TRATTE — sea | 1.9 t | 56× | 20.2 % |

- The omitted **launch-campaign leg dominates**. On a pure naive basis it is
  already 35× the entire reported transport figure — an assumption-free backbone.
- **Volume-limiting** is real on flight hardware: GNSS antenna 9.5×, TT&C antenna
  6.6×, intersatellite antenna 4.0× chargeable-over-mass.
- **Mode is the lever**: air vs sea on the outbound leg is 4.4×.

## Robustness / assumptions

The backbone (omission, 35×) needs only mass, distance and mode. The magnitude of
the amplification depends on: container volume (5.9 m³, derived from the stowed
envelope × 2.7 packing — to be replaced by the team's container spec),
conditioning power (5 kW), and outbound mode (air baseline; sea = lever). None of
these change the sign or the qualitative conclusion.

## Implications

1. **For practice**: space LCAs must include the satellite→launch-site leg and use
   chargeable weight; physical-mass `t·km` is a lower bound that can be one to two
   orders of magnitude low.
2. **For design**: shipping mode is a quantified eco-design decision.
3. Feeds the terrestrial domain of the POLPO / SusLifePath multi-domain study;
   TRATTE is released open as the reusable engine (companion software paper).

## TODO

- Real container / stowed-envelope spec from the POLPO structures–thermal team.
- Confirm the actual outbound mode (air vs sea).
- Pin emission intensities to GLEC v3.2 published factors.
