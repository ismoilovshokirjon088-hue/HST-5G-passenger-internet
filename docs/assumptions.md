# Modelling assumptions and their limits

Each parameter in `config/default.yaml` is typed:

* `standard`: taken from a 3GPP, ITU or IETF document named in its `basis`;
* `declared`: a scenario assumption chosen by the authors, varied in the sensitivity analysis;
* `case`: a description of the case-study route and train, not verified against an operator timetable.

## Traffic

* Per-user DL and UL rates are log-normal (mean 1.25 / 0.14 Mbit/s, CV 0.9 / 1.0) with AR(1) correlation of 0.8 per minute. These are declared values, not measured traces.
* Internet sessions switch on and off as a two-state Markov chain whose stationary probability follows the activity profile (floor 0.30, peak 0.50, 90-min ramp after departure, x0.6 during a stop). The chain has lag-1 correlation equal to the AR(1) value.
* Occupancy (85 %) changes only at the three intermediate stops (Samarkand, Bukhara, Urgench) (35 % alight, 20 % board).
* Self-similar (long-range dependent) traffic, as measured in packet networks (Leland et al., 1994), is not represented at minute scale; the Kingman term with c_a^2 > 1 is the first-order allowance for burstiness at packet scale.

## Radio

* Linear deployment of TR 38.913 (ISD 1732 m, 100 m from the track) on the line and TR 38.901 UMa (ISD 500 m) in towns and at stations.
* Path loss and LOS probability from TR 38.901; independent LOS draws per link; log-normal shadowing (4/8 dB), correlated along the track with a 37 m decorrelation distance during a cell crossing.
* Neighbouring sites transmit at 50 % load (DL); UL inter-cell interference is a 3 dB interference-over-thermal margin.
* The train relay (TAU) has 5 dBi antennas, 2 DL layers and 26 dBm UL power; handsets have 0 dBi, 1 layer and 23 dBm, with 20 dB car-body loss inside a conventional train.
* SE is the highest TS 38.214 CQI-table entry below Shannon capacity reduced by a 3 dB SNR gap, with rank adaptation; TS 38.306 overhead (0.14 DL, 0.08 UL).
* Doppler enters as inter-carrier interference with 10 % residual frequency offset after tracking (100 % is shown for comparison); handover costs 30 ms per cell crossing.
* A moving train is served across the whole crossing (about 27 s at 230 km/h, shorter than the 60-s traffic step), so its required bandwidth uses the harmonic mean of SE over the crossing. A dwelling train is a snapshot within 125 m of the station site.

## Cell and delay

* Scheduler: resources are shared in proportion to need (each source gets R/η); no packet scheduler is simulated.
* Delay: single-server queue at the resource rate available to the traffic; Pollaczek–Khinchine for Poisson arrivals, Kingman for c_a^2 = 2 and 4; IMIX packet sizes; plus TDD alignment. Backhaul, core and air-interface HARQ delays are not included.

## Not modelled

Beam management, carrier aggregation scheduling details, multi-TAU trains, the onboard Wi-Fi contention process, and measured passenger traces from the corridor.
