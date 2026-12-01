"""
Hierarchical passenger-traffic aggregation model.

Implements Equations (1)-(3) of:
  "Hierarchical Traffic Aggregation and Radio-Resource Utilization Model
  for Passenger Internet on High-Speed Trains in 5G And Beyond Networks"

  Eq (1):  R_train,j^DL(t) = sum_w sum_i R_{i,j,w}^DL(t)
  Eq (2):  R_train,j^UL(t) = sum_w sum_i R_{i,j,w}^UL(t)
  Eq (3):  R_cell^q(t) = R_background^q(t) + R_station^q(t) + R_rail_IOT^q(t)
                         + sum_j R_train,j^q(t),   q in {UL, DL}

This module is deliberately generic: it performs the User -> Wagon -> Train
-> Cell aggregation on whatever per-user traffic arrays it is given. The
*inputs* (how many users are active, what each one demands) are supplied by
scenario_inputs.py, which is the file that documents every modelling
assumption. No step in this file is calibrated to a target number; it is
pure summation, exactly as Eq (1)-(3) specify.
"""
from __future__ import annotations
import numpy as np


def aggregate_wagon(user_demands: np.ndarray) -> float:
    """Eq (1)/(2) inner sum: total demand of one wagon at one time instant.

    user_demands: 1-D array of per-user demand (Mbps) for the active users
    currently in this wagon.
    """
    return float(np.sum(user_demands))


def aggregate_train(wagon_demands: np.ndarray) -> float:
    """Eq (1)/(2) outer sum: total train demand = sum over wagons."""
    return float(np.sum(wagon_demands))


def aggregate_train_timeseries(per_wagon_timeseries: np.ndarray) -> np.ndarray:
    """Vectorised Eq (1)/(2) over a whole time series.

    per_wagon_timeseries: shape (T, W) - demand of each of the W wagons at
    each of the T time steps (already summed over users within the wagon).
    Returns: shape (T,) full-train demand R_train(t).
    """
    return per_wagon_timeseries.sum(axis=1)


def aggregate_cell(train_totals_q: list[float],
                    r_background: float,
                    r_station: float,
                    r_rail_iot: float) -> float:
    """Eq (3): cell-level traffic for one direction q at one time instant.

    train_totals_q: list of R_train,j^q for every train j currently in the
    cell (N_train(t) = len(train_totals_q)).
    """
    return float(r_background + r_station + r_rail_iot + sum(train_totals_q))
