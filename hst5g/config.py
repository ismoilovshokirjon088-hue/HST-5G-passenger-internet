"""Load the reference configuration.

`load()` returns a nested namespace of parameter *values*; `parameter_table()`
returns every parameter with its unit, kind and basis so the manuscript's
parameter table is generated from the same file the code runs on.
"""
from __future__ import annotations

import copy
from pathlib import Path
from types import SimpleNamespace

import yaml

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "config" / "default.yaml"


def _raw(path: Path | str | None = None) -> dict:
    with open(path or DEFAULT_PATH, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _to_ns(d: dict) -> SimpleNamespace:
    return SimpleNamespace(**{k: (_to_ns(v) if isinstance(v, dict) else v) for k, v in d.items()})


def load(path: Path | str | None = None, overrides: dict | None = None) -> SimpleNamespace:
    """Return parameter values. `overrides` = {"radio.isd_m": 1000, ...}."""
    raw = _raw(path)
    values = {sec: {k: spec["value"] for k, spec in params.items()} for sec, params in raw.items()}
    for dotted, val in (overrides or {}).items():
        sec, key = dotted.split(".")
        if key not in values.get(sec, {}):
            raise KeyError(f"unknown parameter {dotted}")
        values[sec][key] = val
    return _to_ns(copy.deepcopy(values))


def parameter_table(path: Path | str | None = None) -> list[dict]:
    rows = []
    for sec, params in _raw(path).items():
        for key, spec in params.items():
            rows.append({"section": sec, "parameter": key, "value": spec["value"],
                         "unit": spec.get("unit", ""), "kind": spec.get("kind", ""),
                         "basis": spec.get("basis", "")})
    return rows


def with_overrides(cfg: SimpleNamespace, **dotted) -> SimpleNamespace:
    """Copy of `cfg` with `section__key=value` overrides (used by sweeps)."""
    new = copy.deepcopy(cfg)
    for k, v in dotted.items():
        sec, key = k.split("__")
        if not hasattr(getattr(new, sec), key):
            raise KeyError(f"unknown parameter {sec}.{key}")
        setattr(getattr(new, sec), key, v)
    return new
