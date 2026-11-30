import numpy as np
import pandas as pd


def frame(st):
    """Station data in FILE ORDER with a parsed 't' column."""
    d = st.df.copy()
    d["t"] = pd.to_datetime(d["timestamp_utc"], errors="coerce")
    return d


def interval(st) -> int:
    return int(st.meta.get("logger_interval_min", 10))


def runs(mask):
    """Yield (first_pos, last_pos) for each run of consecutive True in a boolean array."""
    m = np.asarray(mask, dtype=bool)
    if not m.any():
        return
    edges = np.diff(np.concatenate(([0], m.astype(int), [0])))
    for a, b in zip(np.where(edges == 1)[0], np.where(edges == -1)[0] - 1):
        yield int(a), int(b)


def hours(minutes) -> str:
    minutes = int(round(minutes))
    h, m = divmod(abs(minutes), 60)
    return f"{h} h {m:02d} min" if m else f"{h} h"


def bridge(mask, max_gap):
    """Fill runs of False no longer than max_gap that sit between True values,
    so one real problem becomes one episode instead of fragments."""
    m = np.array(mask, dtype=bool)
    idx = np.where(m)[0]
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= max_gap + 1:
            m[a:b] = True
    return m


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def good_fixes(station):
    """GPS RMC sentences that are valid (status A) and pass their checksum."""
    g = station.gps
    if g is None or g.empty:
        return g
    r = g[(g.type == "RMC") & (g.status == "A") & g.checksum_ok & g.lat.notna()].copy()
    r["lts"] = pd.to_datetime(r.logger_ts, errors="coerce")
    r["gts"] = pd.to_datetime(r.date + r.time.str[:6], format="%d%m%y%H%M%S", errors="coerce")
    r["off_s"] = (r.lts - r.gts).dt.total_seconds()
    return r.dropna(subset=["off_s"]).reset_index(drop=True)


def best_position(station):
    """(lat, lon): the GPS median when the install sheet disagrees by >500 m, else the sheet.
    Later checks (solar geometry, neighbour distances) should use this, not the raw sheet."""
    lat, lon = float(station.meta["lat"]), float(station.meta["lon"])
    r = good_fixes(station)
    if r is None or r.empty:
        return lat, lon
    glat, glon = float(r.lat.median()), float(r.lon.median())
    return (glat, glon) if haversine_m(lat, lon, glat, glon) > 500 else (lat, lon)
