"""
Cell-level traffic scenarios for Figure 6.

Implements Equation (3) cell-level aggregation under six representative
railway operating scenarios.  Each scenario specifies the aggregate
DL and UL offered traffic at the serving-cell level.

Manuscript-reported values (Section 3.2 / Figure 6):
  Scenario 1 — Single-HST:                  DL 262.0  UL 22.5  Mbps
  Scenario 2 — Two-HST same-direction:      DL 467.0  UL 25.0  Mbps
  Scenario 3 — Two-HST opposite-direction:  DL 467.0  UL 25.0  Mbps
  Scenario 4 — HST + conventional train:    DL 352.0  UL 24.0  Mbps
  Scenario 5 — HST + station-peak:          DL 362.0  UL 42.5  Mbps
  Scenario 6 — Analytical high-load:        DL 663.5  UL 53.8  Mbps

The bars in Figure 6 represent total scenario-level traffic demand
without decomposition into individual traffic-source contributions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class CellScenario:
    """One serving-cell operating scenario."""
    label: str            # Short bar-chart label
    description: str      # Full scenario description
    dl_mbps: float        # Aggregate DL offered traffic [Mbps]
    ul_mbps: float        # Aggregate UL offered traffic [Mbps]
    n_hst: int            # Number of HSTs in the cell
    n_conventional: int   # Number of conventional trains


# ── Six manuscript-reported scenarios ─────────────────────────────────
# Values taken verbatim from Section 3.2 and cross-checked against
# Abstract, Discussion, and Section 3.3 (sensitivity analysis).

SCENARIOS: List[CellScenario] = [
    CellScenario(
        label="Single-HST",
        description="One HST in the serving cell",
        dl_mbps=262.0,
        ul_mbps=22.5,
        n_hst=1,
        n_conventional=0,
    ),
    CellScenario(
        label="Two-HST\n(same dir.)",
        description="Two HSTs travelling in the same direction",
        dl_mbps=467.0,
        ul_mbps=25.0,
        n_hst=2,
        n_conventional=0,
    ),
    CellScenario(
        label="Two-HST\n(opp. dir.)",
        description="Two HSTs travelling in opposite directions",
        dl_mbps=467.0,
        ul_mbps=25.0,
        n_hst=2,
        n_conventional=0,
    ),
    CellScenario(
        label="HST +\nconv. train",
        description="One HST plus one conventional passenger train",
        dl_mbps=352.0,
        ul_mbps=24.0,
        n_hst=1,
        n_conventional=1,
    ),
    CellScenario(
        label="HST +\nstation peak",
        description="One HST with elevated station-associated traffic",
        dl_mbps=362.0,
        ul_mbps=42.5,
        n_hst=1,
        n_conventional=0,
    ),
    CellScenario(
        label="Analytical\nhigh-load",
        description="Analytical high-load: two HSTs with elevated demand "
                     "plus additional station/IoT/background traffic",
        dl_mbps=663.5,
        ul_mbps=53.8,
        n_hst=2,
        n_conventional=0,
    ),
]


# ── Radio-resource reference parameters (Table 2) ────────────────────
B_NOM_MHZ = 200.0            # Aggregate nominal bandwidth [MHz]
ETA_DL = 3.15                # Reference DL spectral efficiency [bit/s/Hz]
ALPHA_DL = 52.0 / 70.0       # DDDSU TDD DL symbol fraction


def nominal_capacity_mbps() -> float:
    """C_ref = B_nom × η_DL  [Mbps]."""
    return B_NOM_MHZ * ETA_DL      # 630.0 Mbps


def tdd_capacity_mbps() -> float:
    """C_TDD = B_nom × η_DL × α_DL  [Mbps]."""
    return B_NOM_MHZ * ETA_DL * ALPHA_DL   # ≈ 468.0 Mbps


def nominal_ratio(dl_mbps: float) -> float:
    """ρ_nom = R_DL / C_ref."""
    return dl_mbps / nominal_capacity_mbps()


def tdd_ratio(dl_mbps: float) -> float:
    """ρ_TDD = R_DL / C_TDD."""
    return dl_mbps / tdd_capacity_mbps()


def get_scenario_data() -> dict:
    """Return a dict ready for plotting and validation.

    Keys:
        labels   — list[str], bar labels
        dl       — list[float], DL Mbps
        ul       — list[float], UL Mbps
        rho_nom  — list[float], nominal ρ (%)
        rho_tdd  — list[float], TDD-adjusted ρ (%)
    """
    return {
        "labels":  [s.label for s in SCENARIOS],
        "dl":      [s.dl_mbps for s in SCENARIOS],
        "ul":      [s.ul_mbps for s in SCENARIOS],
        "rho_nom": [100.0 * nominal_ratio(s.dl_mbps) for s in SCENARIOS],
        "rho_tdd": [100.0 * tdd_ratio(s.dl_mbps) for s in SCENARIOS],
    }


if __name__ == "__main__":
    data = get_scenario_data()
    c_ref = nominal_capacity_mbps()
    c_tdd = tdd_capacity_mbps()
    print(f"Reference capacity  : {c_ref:.1f} Mbps (nominal)")
    print(f"TDD-adjusted capacity: {c_tdd:.1f} Mbps")
    print()
    for i, s in enumerate(SCENARIOS):
        print(f"  S{i+1}  {s.label:20s}  DL={s.dl_mbps:6.1f}  UL={s.ul_mbps:5.1f}  "
              f"ρ_nom={data['rho_nom'][i]:5.1f}%  ρ_TDD={data['rho_tdd'][i]:5.1f}%")
