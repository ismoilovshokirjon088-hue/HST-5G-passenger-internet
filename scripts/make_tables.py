"""Write the manuscript tables (Markdown) from results/data.

    python scripts/make_tables.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hst5g import config, delay  # noqa: E402

DATA = ROOT / "results" / "data"
TAB = ROOT / "results" / "tables"


def md(df: pd.DataFrame, floatfmt: str = ".2f") -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(format(v, floatfmt) if isinstance(v, float) else str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    TAB.mkdir(parents=True, exist_ok=True)

    p = pd.read_csv(DATA / "parameters.csv")
    p = p[p.section != "simulation"]
    p["value"] = p["value"].astype(str)
    (TAB / "table_parameters.md").write_text(md(p[["section", "parameter", "value", "unit", "kind", "basis"]]))

    s = pd.read_csv(DATA / "scenarios.csv")
    t = s[["scenario", "label", "dl_mean", "dl_p95", "ul_mean", "ul_p95", "se_cell_dl",
           "rho_dl_ref_tdd", "rho_dl_mean", "rho_dl_p95", "p_overload_dl", "rho_ul_mean", "rho_ul_p95"]]
    (TAB / "table_scenarios.md").write_text(md(t))

    b = pd.read_csv(DATA / "baselines.csv")
    (TAB / "table_baselines.md").write_text(md(b))

    td = pd.read_csv(DATA / "tdd_tradeoff.csv")
    piv = td.pivot_table(index="pattern", columns="scenario", values="max_rho_p95").reset_index()
    fr = td.groupby("pattern")[["alpha_dl", "alpha_ul"]].first().reset_index()
    scs = config.load().radio.scs_khz
    fr["tdd_wait_dl_ms"] = [delay.tdd_alignment_ms(p, scs, "dl") for p in fr.pattern]
    fr["tdd_wait_ul_ms"] = [delay.tdd_alignment_ms(p, scs, "ul") for p in fr.pattern]
    tab = fr.merge(piv, on="pattern").sort_values("alpha_dl", ascending=False)
    (TAB / "table_tdd.md").write_text(md(tab, ".3f"))

    for name in ("n_max", "meeting", "cctv_limit", "sensitivity", "station_sensitivity", "delay_validation", "scenario_sources", "wifi_cap"):
        (TAB / f"table_{name}.md").write_text(md(pd.read_csv(DATA / f"{name}.csv"), ".3f"))
    print("tables written to", TAB)


if __name__ == "__main__":
    main()
