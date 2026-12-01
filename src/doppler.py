"""Eq (6): maximum Doppler frequency shift f_D,max = (v/c) * f_c."""
from __future__ import annotations

C_LIGHT = 299_792_458.0  # m/s


def max_doppler_shift_hz(speed_kmh: float, carrier_freq_hz: float) -> float:
    v_ms = speed_kmh / 3.6
    return (v_ms / C_LIGHT) * carrier_freq_hz


if __name__ == "__main__":
    for v in (150, 230):
        fd = max_doppler_shift_hz(v, 3.5e9)
        print(f"v={v} km/h -> f_D,max = {fd:.1f} Hz")
