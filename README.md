# Network_II — reproducible simulation package

> **This repository is the official code & data companion to the manuscript:**
>
> **"Hierarchical Traffic Aggregation and Radio-Resource Utilization Model
> for Passenger Internet on High-Speed Trains in 5G And Beyond Networks"**
> J. F. Kurbanov, S. A. Ismoilov, K. Ismanov Abduraxmonovich,
> Sattarov Khurshid Abdishukurovich, Y. I. Cho, R. Nasimov.
> Case study: Tashkent–Khiva high-speed railway corridor (Jaloliddin
> Manguberdi service). *Manuscript under review; see `CITATION.cff` and
> update the DOI/journal fields once accepted.*
>
> Cite this repository (not only the paper) if you reuse the simulation
> code — see [`CITATION.cff`](CITATION.cff).

## Why this repository exists

The submitted manuscript's Data Availability Statement discloses that the
**original MATLAB scripts, per-user input arrays and random seed were
lost** (hardware failure). Figure 5 in that submission was produced by
**digitizing the authors' own published plot image** — reading pixel
coordinates off a picture — which is not an independently reproducible
result and was flagged as the single largest risk to Q1 acceptance.

This repository replaces that digitizing step with an **open, documented,
re-runnable Python pipeline** built directly from the manuscript's own
equations (1)–(7) and Table 1/2 parameters. It does not claim to recover
the lost original MATLAB run. It is a new, independent, fully transparent
substitute, and every assumption it adds beyond the published equations
is declared in `src/scenario_inputs.py` and below.

## ⚠️ Scope and honesty disclaimer (read before citing)

This code — and the manuscript it supports — is an **analytical /
simulation-based research proposal**. Neither the original study nor this
reconstruction involved:
- a physical high-speed train,
- a deployed or live 5G network,
- or any field measurement on the Tashkent–Khiva corridor.

All traffic, radio-resource and mobility numbers are **modelled inputs
and closed-form calculations**, not measurements. This is stated
explicitly so that no reader mistakes the (very precise-looking) figures
for empirical data. The manuscript itself makes the same disclosure
throughout Sections 2–3; this repository is consistent with that framing,
not a departure from it.

## What is exactly reproducible vs. what is a declared new assumption

| Result | Status |
|---|---|
| Figure 6 scenario totals (262.0 / 467.0 / 352.0 / 362.0 / 663.5 Mbps DL) | **Exact** — taken directly from the manuscript's own stated decomposition (e.g. "205 Mbps per HST + 57 Mbps extra"), not re-fitted. See `src/scenario_cell.py`. |
| Figure 7 nominal/TDD ratios (41.6/74.1/105.3 %, 56.0/99.8/141.8 %) | **Exact** — pure arithmetic via Eq. (4)(5)(7) on the Figure-6 totals and Table-2 parameters (200 MHz, 3.15 bit/s/Hz, α_DL=52/70). No fitting. |
| Doppler values (486 Hz, 746 Hz @ 3.5 GHz) | **Exact** — Eq. (6), closed form. |
| Figure 5 single-train time series (shape, two dip events, wagon variability) | **New, declared Monte Carlo reconstruction.** Bottom-up: active-user count → per-user lognormal demand → wagon/train aggregation via Eq. (1)-(2) → one affine rescale so the min/max match the ranges the text states (135–275 Mbps DL; 7.4–32.3 Mbps UL). Random seed = 42, fully declared in `src/scenario_inputs.py`. This is **not** a recovery of the lost original data — it is a new substitute that is honest about being one. |

Run `python3 validate.py` to see all exact-match checks pass automatically
(13/13 at time of writing).

## Repository layout

```
src/
  traffic_model.py        Eq. (1)-(3): User -> Wagon -> Train -> Cell aggregation
  radio_resource_model.py Eq. (4)-(5),(7) + N_max^DL + sensitivity formula
  doppler.py               Eq. (6)
  scenario_inputs.py       Single-train Monte Carlo generator (documents every assumption)
  scenario_cell.py         Six serving-cell scenarios, decomposition per manuscript text
  sensitivity.py           +-20% one-at-a-time sensitivity analysis + N_max^DL
generate_figures.py        Regenerates Figures 5, 6, 7 -> figures/, data -> data/
validate.py                Automated check against every reported manuscript number
run_all.py                 Runs the full pipeline end-to-end
figures/                   Generated PNGs
data/                      Generated CSVs (full time series + scenario table)
```

## Running it

```bash
pip install -r requirements.txt
python3 run_all.py
```

This regenerates `figures/figure5_single_train_traffic.png`,
`figures/figure6_cell_scenarios.png`, `figures/figure7_resource_utilization.png`,
the underlying CSVs in `data/`, prints the sensitivity table, and finally
runs the validation suite (exit code 0 iff every check passes).

## Recommended manuscript-text change

The current Data Availability Statement and Section 3.1 say the original
data is lost and Figure 5 was digitized. Once this repository is linked
from the manuscript, that text should instead say, in substance:

> "The original MATLAB simulation records could not be recovered. Figures
> 5-7 in this revised manuscript are generated by an openly available,
> documented Python reimplementation (Eq. 1-7) rather than reconstructed
> by digitizing the original plots; the single-train time series in
> Figure 5 uses a declared Monte-Carlo traffic generator (random seed
> fixed and reported) rather than recovered per-user data. Code and data
> are available at [GitHub URL]."

This turns an admitted-but-unresolved reproducibility gap into a fully
reproducible, citable artifact — while still being honest that it is a
reimplementation, not a recovery, and that the underlying study is a
modelling/simulation proposal, not a field trial.
