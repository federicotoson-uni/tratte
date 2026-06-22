---
title: 'TRATTE: a multimodal transport-impact engine for space-system life-cycle assessment'
tags:
  - Python
  - life cycle assessment
  - space systems
  - freight transport emissions
  - ISO 14083
authors:
  - name: Jacopo Coccimiglio
    affiliation: 1
  - name: Federico Toson
    orcid: 0000-0002-6978-3619
    affiliation: 1
    corresponding: true
affiliations:
  - name: University of Padova, Italy
    index: 1
date: 22 June 2026
bibliography: paper.bib
---

# Summary

`TRATTE` (Transport Routing Assessment of Time, Tariff and Emissions) estimates
the environmental, temporal and economic impact of the transport phase of a space
mission's life-cycle assessment (LCA). Given a
supplier-to-integration-to-launch-site logistics chain across road, rail, sea and
air, it returns CO2, transit time and cost, and exposes them as a single
optimisable cost function — a weighted scalarisation and a Pareto front over modal
alternatives. Its distinguishing features are two corrections that generic freight
calculators do not make for spacecraft hardware: a *chargeable weight*
`max(mass, V/δ_mode)` that captures the low density of space cargo, and a
mass-independent *clean-room conditioning* term. The engine is a single,
dependency-free Python module with a command-line interface.

# Statement of need

Multimodal freight-emissions accounting is well served by established tools and
standards — EcoTransIT World [@ecotransit], the GLEC Framework and ISO 14083
[@glec; @iso14083], and commercial APIs such as Climatiq [@climatiq]. Space-system
LCA, however, treats transport crudely: practice and tooling such as the ESA LCA
database and handbook [@esa_lca] typically model it as generic tonne-kilometres on
physical mass, and frequently omit the transport of the integrated spacecraft to
the launch site altogether [@space_lca_sota].

Two features of space logistics break the physical-mass assumption. Spacecraft
hardware is low-density and ships *volume-limited*, so `mass × distance`
systematically under-counts the billed and capacity-allocated load; and integrated
satellites travel to the launch site in conditioned clean-room containers whose
energy cost is independent of payload mass. `TRATTE` makes both explicit and adds
the launch-campaign leg, bridging ISO 14083 transport-chain accounting with
space-system LCA. It targets LCA practitioners and mission designers who need a
transparent, reproducible transport term, and serves as a component of broader
space-sustainability assessments.

# Functionality

The engine exposes `chargeable_kg`, `leg` and `route` (returning the naive
mass-based and the model chargeable-plus-conditioning CO2, transit time and cost),
and a multi-objective layer (`scalarize`, `pareto`) for mode selection under
tunable weights. Emission intensities follow ISO 14083 / GLEC; datasheet
dimensions are parsed to a shipped bounding-box volume. A command-line interface
(`python -m tratte`) provides `chargeable`, `route` and `compare` subcommands.

# Example: the POLPO mission

`TRATTE` ships with the supply chain of POLPO, a 24-satellite cislunar positioning
constellation (152 kg dry, launched on Falcon 9 from Vandenberg). The engine
reproduces the mission's preliminary-design transport inventory to the
tonne-kilometre, then surfaces what that inventory omits: two of the heaviest
components and the entire satellite-to-launch-site leg. Properly accounted, the
transport footprint is 20–86 % of the manufacturing footprint (sea versus air),
against the 0.4 % originally reported, and the shipping mode emerges as a
factor-of-four eco-design lever. A robustness sweep over the unconstrained
assumptions (container volume, mode, conditioning) shows the sign and ranking are
assumption-independent. The full result is documented in `FINDING.md`.

# Author contributions

J. Coccimiglio conceived TRATTE and contributed to its software; F. Toson designed
and implemented the engine, carried out the POLPO analysis and led the writing.
Both authors reviewed and approved the manuscript.

# Acknowledgements

The authors thank Alice Maddalon and Lorenzo Paolo Franchini for their
contribution to the conception of the tool, and the POLPO / Space Systems
Laboratory team for providing and consenting to the use of the supply-chain data.
Funding acknowledgements pending.

# Declaration of generative AI use

During the preparation of this work the authors used a generative AI assistant to
support code development and drafting. The authors reviewed and edited all content
and take full responsibility for it.

# References
