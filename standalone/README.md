# Standalone Reproducibility Scripts

Self-contained Python scripts for independently reproducing Figures 5–7 of the manuscript.

Each script requires **only** `numpy` and `matplotlib` — no project-specific imports.
Every constant, equation, and simulation function is embedded directly in the file.

## Usage

```bash
# Any single figure:
python figure5_standalone.py
python figure6_standalone.py
python figure7_standalone.py
```

Or in Google Colab:
```python
!pip install numpy matplotlib
!python figure5_standalone.py
```

## Outputs

| Script | PNG | CSV |
|--------|-----|-----|
| `figure5_standalone.py` | `figure5_single_train_traffic.png` | `figure5_timeseries.csv` |
| `figure6_standalone.py` | `figure6_cell_scenarios.png` | `figure6_scenarios.csv` |
| `figure7_standalone.py` | `figure7_resource_utilization.png` | `figure7_utilization.csv` |

## Equations Reference

- **Figure 5** implements Eq. (1–2): Monte-Carlo bottom-up aggregation User → Wagon → Train
- **Figure 6** implements Eq. (3): Cell-level traffic aggregation across 5 operating scenarios
- **Figure 7** implements Eq. (4–5): Demand-to-capacity utilization ratio ρ
