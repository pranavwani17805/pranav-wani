"""Physically impossible values, isolated spikes, sentinel codes."""
import numpy as np
from ..flags import Flag, fmt_ts
from ..util import frame, runs, interval, bridge


def _std_pressure(elev_m):
    return 1013.25 * (1 - 2.25577e-5 * elev_m) ** 5.25588


def run(station, all_stations, cfg):
    d, iv = frame(station), interval(station)
    out = []

    # hard limits
    for ch, (lo, hi) in cfg.PHYS_LIMITS.items():
        x = d[ch]
        bad = ((x < lo) | (x > hi)).to_numpy().copy()
        if ch == "temp_c":
            bad &= ~x.isin(cfg.SENTINEL_TEMPS).to_numpy()      # handled as spikes below
        if ch == "rh_pct":
            # an RH-over-100 episode: grow it over adjacent saturated readings, join episodes <6 h apart
            sat = (x >= cfg.RH_SATURATION).to_numpy().copy()
            for a, b in list(runs(sat)):
                if bad[a:b + 1].any():
                    bad[a:b + 1] = True
        bad = bridge(bad, cfg.EPISODE_BRIDGE_SAMPLES)
        for a, b in runs(bad):
            seg = x.iloc[a:b + 1]
            out.append(Flag(station.id, ch, fmt_ts(d.t.iloc[a]), fmt_ts(d.t.iloc[b]),
                            "impossible values", "exclude",
                            f"Reads {seg.min():g} to {seg.max():g} (limit {lo} to {hi}) for {b - a + 1} samples; sensor is saturated or drifting."))

    # pressure vs what the elevation allows
    p0 = _std_pressure(float(station.meta["elevation_m"]))
    bad = ((d.pressure_hpa - p0).abs() > cfg.PRESSURE_BAND_HPA).to_numpy()
    for a, b in runs(bad):
        out.append(Flag(station.id, "pressure_hpa", fmt_ts(d.t.iloc[a]), fmt_ts(d.t.iloc[b]), "pressure impossible for elevation", "exclude",
                        f"{d.pressure_hpa.iloc[a:b+1].mean():.0f} hPa vs about {p0:.0f} hPa expected at {station.meta['elevation_m']} m."))

    # sentinel / spike values: single samples far from their neighbours
    for ch, jump in cfg.SPIKE_JUMP.items():
        x = d[ch]
        med = x.rolling(7, center=True, min_periods=3).median()
        spike = ((x - med).abs() > jump).to_numpy() | x.isin(cfg.SENTINEL_TEMPS).to_numpy()
        for a, b in runs(spike):
            if b - a > 2:
                continue                       # a long excursion is not a spike; other checks look at it
            out.append(Flag(station.id, ch, fmt_ts(d.t.iloc[a]), fmt_ts(d.t.iloc[b]), "spike / error code", "exclude",
                            f"Single reading {x.iloc[a]:g} while neighbours are near {med.iloc[a]:.1f}; matches a sensor error code."))
    return out
