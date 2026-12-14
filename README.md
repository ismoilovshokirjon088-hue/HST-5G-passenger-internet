# HST-5G passenger Internet: hierarchical traffic and radio-resource model

Code and data for the manuscript

> **Hierarchical Traffic Aggregation and Radio-Resource Utilization Model for
> Passenger Internet on High-Speed Trains in 5G Networks**
> J. F. Kurbanov, Sh. A. Ismoilov, K. Ismanov Abduraxmonovich, S. Khurshid Abdishukurovich,
> Y. I. Cho, R. Nasimov.
> *MDPI Telecom*, under review (revision 1).

Everything reported in the revised manuscript (Figures 5–11, the scenario,
baseline, TDD, feasibility and sensitivity tables, and every number quoted in
the text) is produced by this repository from one parameter file. No value is
entered by hand and no figure is digitized or rescaled.

## What the model does

```
passenger ──► car (Wi-Fi) ──► train (relay/TAU) ──► serving cell ──► utilisation, delay
   Eq. 1          Eq. 2             Eq. 3                Eqs. 4–7
```

1. **Traffic (bottom-up Monte Carlo).** Each seat is occupied or empty, and
   occupancy changes only at station stops. Each occupied seat is an Internet
   session that switches on and off as a two-state Markov chain whose mean
   follows a declared activity profile. Per-user DL/UL rates are log-normal
   with AR(1) time correlation. Cars sum their users and are capped by the car
   Wi-Fi capacity. The train adds CCTV and telemetry. 200 runs give P5–P95 bands.
2. **Kinematics.** The Tashkent–Khiva service (07:00–14:31, 1022 km, stops at
   Samarkand, Bukhara and Urgench) is modelled by a 1-s speed profile that
   integrates to the route length. Finite traction and braking give
   the six operating states (stationary, departing, accelerating, cruising,
   decelerating, arriving) and the radio environment of every second.
3. **Radio.** Sites along the track (3GPP TR 38.913 high-speed-train layout,
   ISD 1732 m, 100 m from the track), path loss and LOS probability from
   TR 38.901 (RMa on the line, UMa with ISD 500 m in towns and stations),
   log-normal shadowing correlated along the track (Gudmundson), co-channel
   interference from neighbouring sites, Doppler as inter-carrier
   interference, and handover interruption. SINR is mapped to spectral
   efficiency through the TS 38.214 CQI table (256QAM) with an SNR gap and
   rank adaptation, and the TS 38.306 overhead.
4. **Cell (Eq. 3, with Eq. 4 per source).** Each source of a scenario is
   generated, not entered as a total: trains are independent draws from the
   journey Monte Carlo, a conventional train's passengers use handsets inside
   the carriages, station and background users are dropped in the cell, and
   railway IoT is a constant flow. Each source needs bandwidth R/η with its
   own spectral efficiency η. Utilisation ρ is computed for DL and UL against
   the TDD share of 2 × 100 MHz.
5. **Delay.** Mean queueing delay from Pollaczek–Khinchine (exact for Poisson
   arrivals) and Kingman (bursty arrivals) with the IMIX packet mix
   (RFC 6985), plus the wait for the next DL/UL symbol of the TDD frame. A
   discrete-event FIFO simulation checks both formulas and Little's law. A
   fluid model gives the backlog when a second train enters a loaded cell.

## Main results (reference configuration, `results/data`)

| Scenario | DL offered, mean (Mbit/s) | Cell DL SE (bit/s/Hz) | ρ_DL mean (P95) | ρ_DL with constant SE 3.15 | ρ_UL P95 |
|---|---|---|---|---|---|
| S1 one HST, line cell | 175 | 3.37 | 0.35 (0.53) | 0.37 | 0.16 |
| S2 two HSTs, line cell | 313 | 3.48 | 0.60 (0.84) | 0.67 | 0.25 |
| S3 HST + conventional train | 405 | 2.52 | 1.08 (1.37) | 0.87 | 0.67 |
| S4 HST at a station peak | 263 | 2.20 | 0.80 (1.48) | 0.56 | 0.37 |
| S5 two HSTs at a station peak | 400 | 2.34 | 1.15 (1.85) | 0.85 | 0.46 |

* A train relay (TAU) is much more spectrum-efficient than the same passengers
  on handsets inside the cars. A constant SE slightly overstates the load in
  line cells and understates it by 25–45 % where handsets dominate (S3–S5).
* Downlink is the binding direction with DDDSU. Uplink stays below ρ = 1 in
  every scenario; onboard CCTV could grow to about 90 Mbit/s per train before
  the UL saturates in S5 (`results/data/cctv_limit.csv`).
* Train speed acts mostly through handover frequency, not Doppler. With
  frequency-offset tracking (10 % residual) the SE loss is below 0.3 % at
  500 km/h; without tracking it is 8 % at 350 km/h (`se_vs_speed.csv`).
* Two HSTs meeting in a line cell cause no backlog. A second HST passing a
  dwelling one at a station peak creates a backlog that drains in 19–54 s at
  P95 load (`meeting.csv`).
* Static per-seat dimensioning overstates the train demand 6.0 times; summing
  per-car peaks overstates the train P95 by 13 % (multiplexing gain).

These are model results under the declared parameters, not field
measurements. Parameters marked `declared` are varied in the sensitivity
analysis (Figure 11).

## Reproduce

```bash
python -m pip install -r requirements.txt
python -m pytest -q                 # 22 checks of laws and standard formulas
python scripts/run_all.py           # full study, about 1 min  (--quick for a smoke test)
python scripts/make_figures.py      # results/figures (PNG 600 dpi + PDF)
python scripts/make_schematics.py   # schematic Figures 3 and 4
python scripts/make_tables.py       # results/tables (Markdown)
```

The master seed is fixed (`simulation.seed` in `config/default.yaml`), so the
outputs are reproducible on the same library versions.

## Repository layout

| Path | Content |
|---|---|
| `config/default.yaml` | Every parameter with value, unit, kind (`standard` / `declared` / `case`) and basis. The manuscript's parameter table is exported from this file. |
| `hst5g/corridor.py` | Speed profile, six operating states, radio environment |
| `hst5g/traffic.py` | Passenger → car → train Monte Carlo (Eqs. 1–2), multiplexing gain |
| `hst5g/channel.py` | TR 38.901 path loss and LOS, shadowing, interference, Doppler ICI |
| `hst5g/linkmodel.py` | SINR → SE (TS 38.214 CQI table), rank adaptation, TS 38.306 overhead, handover |
| `hst5g/resources.py` | TDD fractions, Eqs. 4–7 for DL and UL |
| `hst5g/scenarios.py` | Serving-cell scenarios S1–S5 built from sources (Eq. 3) |
| `hst5g/delay.py` | P-K and Kingman delay, TDD alignment, discrete-event check |
| `hst5g/analysis.py` | Baselines, speed effect, TDD trade-off, journey ρ(t), train meeting, Eq. 6, sensitivity |
| `scripts/` | `run_all.py`, `make_figures.py`, `make_schematics.py`, `make_tables.py` |
| `tests/` | Checks: CLT, P-K vs simulation, Little, Kingman, Shannon bound, Doppler, TDD, Eqs. 4–6, TS 38.306 peak rate, TR 38.901, Monte Carlo convergence |
| `results/` | Generated data, figures and tables of the reference run |
| `docs/assumptions.md` | Modelling assumptions and their limits |
| `docs/reviewer_map.md` | Where each round-1 reviewer comment is addressed in the code |

## Scope

The model is a planning (screening) tool. It does not model a packet
scheduler, beam management or a specific operator's network, and the traffic
inputs are declared assumptions rather than measured traces from the
Tashkent–Khiva service. See `docs/assumptions.md`.

## Citation

See `CITATION.cff`.
