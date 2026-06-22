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

`TRATTE` (Transport Routing Assessment of Time, Tariff and Emissions) computes the
CO2, transit time and cost of the transport phase of a space mission's life-cycle
assessment (LCA). It takes a supplier-to-integration-to-launch-site chain across
road, rail, sea and air and returns the three quantities both as separate figures
and through one tunable cost function, with a Pareto front over the modal
alternatives. Two of its rules differ from a generic freight calculator. Because
spacecraft hardware is low-density, the engine bills it by a *chargeable weight*
`max(mass, V/δ_mode)` that can exceed the physical mass; and because integrated
satellites travel in *conditioned clean-room containers*, it adds a conditioning
energy term that does not scale with payload mass. The code is a single Python
module with no third-party dependencies and a command-line interface.

# Statement of need

General multimodal freight-emissions accounting is already covered by established
tools and standards: EcoTransIT World [@ecotransit], the GLEC Framework and
ISO 14083 [@glec; @iso14083], and commercial APIs such as Climatiq [@climatiq].
Space-system LCA treats the same transport crudely. Practice and tooling such as
the ESA LCA database and handbook [@esa_lca] model it as generic tonne-kilometres
on physical mass, and often omit the shipment of the integrated spacecraft to the
launch site [@space_lca_sota].

Two properties of space logistics make that assumption inaccurate. Spacecraft
hardware is low-density and ships volume-limited, so `mass × distance` under-counts
the load that is actually billed and allocated; and the integrated satellite
travels in a conditioned clean-room container whose energy cost does not depend on
payload mass. `TRATTE` models both, adds the launch-campaign leg, and applies
ISO 14083 transport-chain accounting to space-system LCA. It is aimed at LCA
practitioners and mission designers who need a reproducible transport term, and it
can feed broader space-sustainability assessments.

# Functionality

The engine exposes `chargeable_kg`, `leg` and `route` (returning the naive
mass-based and the model chargeable-plus-conditioning CO2, transit time and cost),
and a multi-objective layer (`scalarize`, `pareto`) for mode selection under
tunable weights. Emission intensities follow ISO 14083 / GLEC; datasheet
dimensions are parsed to a shipped bounding-box volume. A command-line interface
(`python -m tratte`) provides `chargeable`, `route` and `compare` subcommands.

# Example: the POLPO mission

`TRATTE` ships with the supply chain of POLPO, a 24-satellite cislunar positioning
constellation (152 kg dry, launched on a Falcon 9 from Vandenberg). The engine
reproduces the mission's preliminary-design transport inventory to the
tonne-kilometre, then identifies what that inventory leaves out: two of the
heaviest components and the whole satellite-to-launch-site leg. Once these are
included, the transport footprint is 20–86 % of the manufacturing footprint (sea
versus air), against the 0.4 % originally reported, and the shipping mode becomes a
factor-of-four eco-design lever. A sweep over the under-constrained assumptions
(container volume, mode, conditioning) leaves the sign and the ranking unchanged.
The full result is in `FINDING.md`.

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
