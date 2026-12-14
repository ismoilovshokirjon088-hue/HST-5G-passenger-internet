| section | parameter | value | unit | kind | basis |
|---|---|---|---|---|---|
| train | n_wagons | 7 | - | case | Case-study HST configuration |
| train | n_seats | 389 | - | case | Case-study HST configuration |
| train | seats_per_wagon | [36, 58, 58, 58, 58, 58, 63] | - | declared | Split of 389 seats over 7 cars (first car business class) |
| train | load_factor | 0.85 | - | declared | Mean seat occupancy between stops |
| train | wifi_cap_mbps | 300 | Mbit/s | declared | Effective MAC throughput of one Wi-Fi 6 AP per car (illustrative); swept 25-300 in results/data/wifi_cap.csv |
| train | cctv_ul_mbps | 8.0 | Mbit/s | declared | Onboard CCTV uplink: 4 streams x 2 Mbit/s per train (operational railway traffic) |
| train | telemetry_mbps | [0.5, 0.5] | Mbit/s | declared | Train telemetry/operational data [DL, UL] |
| journey | duration_min | 451 | min | case | Tashkent 07:00 to Khiva 14:31, Jaloliddin Manguberdi service (launch report, Spot.uz, 5 May 2026) |
| journey | start_clock_min | 420 | min | case | 07:00 departure |
| journey | route_km | 1022 | km | case | Tashkent-Khiva route length reported for the service (Spot.uz, 5 May 2026); the speed profile below integrates to 1023.5 km |
| journey | accel_ms2 | 0.4 | m/s^2 | declared | Traction/braking rate used to build acceleration/deceleration states |
| journey | segments | [[0, 10, 120, 'urban'], [10, 50, 216, 'open'], [50, 92, 140, 'mountain'], [92, 120, 160, 'open'], [120, 128, 100, 'urban'], [128, 133, 0, 'station'], [133, 143, 120, 'urban'], [143, 215, 180, 'desert'], [215, 225, 150, 'urban'], [225, 230, 0, 'station'], [230, 240, 120, 'urban'], [240, 408, 125, 'desert'], [408, 420, 120, 'urban'], [420, 425, 0, 'station'], [425, 451, 70, 'urban']] | - | case | Stops at Samarkand, Bukhara and Urgench as announced for the service; departure and arrival times from the timetable; intermediate times, leg lengths and segment speeds are modelling assumptions chosen so the profile integrates to the 1022 km route length |
| journey | stop_alight | 0.35 | - | declared | Share of passengers alighting at an intermediate stop |
| journey | stop_board | 0.2 | - | declared | Share of seats newly occupied at an intermediate stop |
| passenger | activity_peak | 0.5 | - | declared | Peak share of seated passengers with an active Internet session |
| passenger | activity_floor | 0.3 | - | declared | Minimum share (early morning) |
| passenger | activity_ramp_min | 90 | min | declared | Time to reach peak activity after departure |
| passenger | stop_activity | 0.6 | - | declared | Relative activity during station dwell (boarding/alighting) |
| passenger | dl_mean_mbps | 1.25 | Mbit/s | declared | Mean offered DL rate of one active user over a 1-min interval (session mix incl. idle time) |
| passenger | dl_cv | 0.9 | - | declared | Coefficient of variation of per-user DL rate (lognormal) |
| passenger | ul_mean_mbps | 0.14 | Mbit/s | declared | Mean offered UL rate of one active user |
| passenger | ul_cv | 1.0 | - | declared | Coefficient of variation of per-user UL rate (lognormal) |
| passenger | ar1_rho | 0.8 | - | declared | Minute-to-minute correlation of a user's log-rate (session persistence) |
| radio | fc_ghz | 3.5 | GHz | standard | 3GPP TR 38.913 HST scenario: carrier around 4 GHz (n78 used) |
| radio | n_carriers | 2 | - | standard | TR 38.913 HST: up to 200 MHz aggregated around 4 GHz -> 2 x 100 MHz |
| radio | bw_carrier_mhz | 100 | MHz | standard | TS 38.104 n78 maximum channel bandwidth |
| radio | scs_khz | 30 | kHz | standard | TS 38.104: 273 PRB at 30 kHz SCS in 100 MHz |
| radio | n_prb | 273 | - | standard | TS 38.101-1 / 38.104 transmission bandwidth configuration |
| radio | tdd_pattern | DDDSU | - | declared | Common n78 pattern; S = 10 DL : 2 GP : 2 UL symbols |
| radio | isd_m | 1732 | m | standard | TR 38.913 HST: ISD 1732 m, dedicated linear deployment |
| radio | track_offset_m | 100 | m | standard | TR 38.913 HST: RRH-to-track distance 100 m (4 GHz) |
| radio | h_bs_m | 35 | m | standard | TR 38.901 RMa default BS height |
| radio | isd_urban_m | 500 | m | standard | TR 38.901 Table 7.2-1 UMa ISD 500 m (urban/station cells) |
| radio | h_bs_urban_m | 25 | m | standard | TR 38.901 UMa BS height |
| radio | h_tau_m | 4.5 | m | declared | Roof-mounted train access unit (TAU) antenna height |
| radio | bs_tx_dbm | 49 | dBm | declared | gNB transmit power per 100 MHz carrier |
| radio | bs_gain_dbi | 17 | dBi | declared | gNB antenna gain (sector panel) |
| radio | tau_gain_dbi | 5 | dBi | declared | TAU antenna gain |
| radio | tau_nf_db | 7 | dB | declared | TAU receiver noise figure |
| radio | ue_nf_db | 9 | dB | declared | Handset noise figure |
| radio | bs_nf_db | 5 | dB | declared | gNB receiver noise figure |
| radio | tau_tx_dbm | 26 | dBm | standard | TS 38.101-1 power class 2 (n78) |
| radio | ue_tx_dbm | 23 | dBm | standard | TS 38.101-1 power class 3 |
| radio | car_penetration_db | 20 | dB | declared | Carriage body loss for handsets without onboard relay (illustrative) |
| radio | handset_indoor_share | 0.5 | - | declared | Share of station/background handsets indoors |
| radio | handset_o2i_db | 10 | dB | declared | Outdoor-to-indoor loss for indoor handsets (low-loss building, order of TR 38.901 O2I) |
| radio | user_spread_m | 400 | m | declared | Lateral spread of station/background users from the track |
| radio | mountain_los_factor | 0.5 | - | declared | Scales RMa LOS probability in mountain segments (cuttings, curves) |
| radio | neighbour_load | 0.5 | - | declared | Activity factor of co-channel neighbour cells (initial value of load coupling) |
| radio | n_interferers | 3 | - | declared | Co-channel sites on each side included in interference |
| radio | ul_alloc_prb | 25 | PRB | declared | UL SNR evaluated over the allocated PRBs (power-limited terminals) |
| radio | ul_iot_db | 3 | dB | declared | UL interference-over-thermal margin |
| radio | layers_dl_tau | 2 | - | declared | DL MIMO layers to TAU (TR 38.913 allows up to 8 UE elements) |
| radio | layers_dl_ue | 1 | - | declared | DL layers to handsets at cell level (conservative) |
| radio | layers_ul | 1 | - | declared | UL layers |
| radio | snr_gap_db | 3.0 | dB | declared | Shannon gap of practical MCS at 10% BLER (SNR-gap approximation) |
| radio | overhead_dl | 0.14 | - | standard | TS 38.306 OH, FR1 DL |
| radio | overhead_ul | 0.08 | - | standard | TS 38.306 OH, FR1 UL |
| radio | doppler_residual | 0.1 | - | declared | Residual Doppler after receiver frequency tracking (fraction of f_D); 1 = uncompensated |
| radio | ho_interrupt_ms | 30 | ms | declared | Handover interruption (TR 38.913 target 0 ms; swept 0-60 ms) |
| radio | shadow_sigma_los_db | 4 | dB | standard | TR 38.901 RMa/UMa LOS shadowing |
| radio | shadow_sigma_nlos_db | 8 | dB | standard | TR 38.901 RMa NLOS shadowing |
| radio | shadow_dcorr_m | 37 | m | standard | TR 38.901 RMa LOS correlation distance |
| cell | station_users_normal | 20 | - | declared | Active station users, normal hour |
| cell | station_users_peak | 60 | - | declared | Active station users, boarding peak |
| cell | background_users_rural | 30 | - | declared | Active non-railway users in a rural railway cell |
| cell | background_users_urban | 40 | - | declared | Active non-railway users in an urban/station cell |
| cell | wayside_iot_mbps | [0.2, 1.0] | Mbit/s | declared | Wayside railway IoT per cell [DL, UL] |
| cell | conv_train_seats | 450 | - | declared | Conventional passenger train without onboard relay |
| cell | conv_train_kmh | 120 | km/h | declared | Conventional train speed |
| cell | hst_line_kmh | 230 | km/h | case | HST speed in open-line scenarios (below the 250 km/h maximum reported for the service) |
| cell | hst_station_kmh | [0, 150] | km/h | declared | HST speeds in the station cell: dwelling train, passing/approaching train |
| cell | platform_offset_m | 125 | m | declared | Dwelling train within this distance of the station site |
| cell | crossing_points | 40 | - | declared | Positions per cell crossing for the time-averaged HST link |
| cell | n_samples | 20000 | - | declared | Monte Carlo snapshots per cell scenario |
| cell | se_reference | 3.15 | bit/s/Hz | case | Constant DL spectral efficiency of a fixed-SE baseline (kept only for comparison) |
| queue | imix_bytes | [40, 576, 1500] | byte | standard | Simple IMIX packet sizes (RFC 6985) |
| queue | imix_weights | [7, 4, 1] | - | standard | Simple IMIX 7:4:1 (RFC 6985) |
| queue | ca2 | [1, 2, 4] | - | declared | Squared CV of packet inter-arrivals (1 = Poisson); Kingman G/G/1 |
| queue | target_rho | 0.8 | - | declared | Planning threshold used to read N_max and delay margins |
