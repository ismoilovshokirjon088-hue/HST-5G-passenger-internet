"""
Six serving-cell scenarios (manuscript Section 3.2 / Figure 6).

Every DL number here is derived from the explicit decomposition the
manuscript ITSELF states in Section 3.2 (not invented here):
  - "approximately 205 Mbps of nominal downlink demand per HST and a
     further 57 Mbps of additional cell-level demand" (single/two-HST)
  - worst case: "assumed downlink demand increases to 235 Mbps per HST
     ... An additional 193.5 Mbps of combined ... traffic"
  - station-peak and HST+conventional totals are given directly.

The UL totals are NOT decomposed in the manuscript ("the source-specific
uplink allocation could not be independently verified" / "its
source-specific decomposition is not established") - so for UL we use
the reported scenario totals directly via Eq (3) with a single lumped
"other" term, exactly as the manuscript's own epistemic position
requires. This module performs Eq (3) addition; it does not fabricate a
finer UL breakdown the manuscript itself says does not exist.
"""
from __future__ import annotations
from dataclasses import dataclass

# --- Documented DL decomposition (Section 3.2 text) -------------------
R_HST_DL_REF = 205.0        # Mbps, nominal per-HST DL contribution (reference)
R_EXTRA_REF = 57.0          # Mbps, baseline station+rail/IoT+background DL
R_CONV_DL = 352.0 - R_HST_DL_REF - R_EXTRA_REF     # = 90.0 Mbps, solved from reported total
R_EXTRA_STATION_PEAK = 362.0 - R_HST_DL_REF          # = 157.0 Mbps, solved from reported total
R_HST_DL_WORST = 235.0                               # Mbps, stated directly in text (+14.6% vs 205, verified below)
R_EXTRA_WORST = 663.5 - 2 * R_HST_DL_WORST           # = 193.5 Mbps, matches text exactly
_WORST_PCT_INCREASE = (R_HST_DL_WORST / R_HST_DL_REF - 1) * 100  # should be ~14.6%, cross-check vs text


@dataclass
class CellScenario:
    name: str
    r_cell_dl: float
    r_cell_ul: float
    n_hst: int
    note: str


def build_scenarios() -> list[CellScenario]:
    return [
        CellScenario(
            "Single HST",
            r_cell_dl=R_HST_DL_REF + R_EXTRA_REF,          # 262.0
            r_cell_ul=22.5,                                   # reported total (UL not decomposed)
            n_hst=1,
            note="1xHST nominal (205) + baseline cell extra (57)",
        ),
        CellScenario(
            "Two HST (same dir.)",
            r_cell_dl=2 * R_HST_DL_REF + R_EXTRA_REF,       # 467.0
            r_cell_ul=25.0,
            n_hst=2,
            note="2xHST nominal (205 each) + baseline cell extra (57)",
        ),
        CellScenario(
            "Two HST (opposite dir.)",
            r_cell_dl=2 * R_HST_DL_REF + R_EXTRA_REF,       # 467.0 (direction does not change traffic volume)
            r_cell_ul=25.0,
            n_hst=2,
            note="Same DL/UL totals as same-direction case; direction affects mobility/Doppler, not traffic volume",
        ),
        CellScenario(
            "HST + conventional train",
            r_cell_dl=R_HST_DL_REF + R_CONV_DL + R_EXTRA_REF,  # 352.0
            r_cell_ul=24.0,
            n_hst=1,
            note="1xHST (205) + conventional train (90, solved) + baseline extra (57)",
        ),
        CellScenario(
            "HST + station peak",
            r_cell_dl=R_HST_DL_REF + R_EXTRA_STATION_PEAK,    # 362.0
            r_cell_ul=42.5,
            n_hst=1,
            note="1xHST (205) + elevated station/IoT/background (157, solved)",
        ),
        CellScenario(
            "High-load worst case",
            r_cell_dl=2 * R_HST_DL_WORST + R_EXTRA_WORST,     # 663.5
            r_cell_ul=53.8,
            n_hst=2,
            note="2xHST at +14.6% demand (235 each) + elevated cell extra (193.5)",
        ),
    ]


if __name__ == "__main__":
    for s in build_scenarios():
        print(f"{s.name:28s} DL={s.r_cell_dl:7.1f} Mbps  UL={s.r_cell_ul:6.1f} Mbps   [{s.note}]")
