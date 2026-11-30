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
