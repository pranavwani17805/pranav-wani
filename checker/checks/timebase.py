"""Timebase: gaps, repeated timestamps, clock steps.
A backward jump is either a REPLAY (same rows sent again: harmless duplicate) or a
CLOCK STEP (new data stamped with an earlier time). Comparing values on the
overlapping timestamps tells them apart."""
import pandas as pd
from ..flags import Flag, fmt_ts
from ..util import frame, interval, hours


def run(station, all_stations, cfg):
    d, iv = frame(station), interval(station)
    t = d["t"]
    dt = t.diff().dt.total_seconds() / 60
    out = []

    # 1) gaps
    for i in dt[dt > cfg.GAP_FACTOR * iv].index:
        start, end = t[i - 1] + pd.Timedelta(minutes=iv), t[i] - pd.Timedelta(minutes=iv)
        out.append(Flag(station.id, "all", fmt_ts(start), fmt_ts(end), "data gap", "exclude",
                        f"No records for {hours(dt[i] - iv)} ({fmt_ts(t[i-1])} to {fmt_ts(t[i])}); do not interpolate."))

    # 2) same timestamp twice in a row
    for i in dt[dt == 0].index:
        out.append(Flag(station.id, "all", fmt_ts(t[i]), fmt_ts(t[i]), "duplicate record", "exclude",
                        "Consecutive rows share one timestamp; keep the first."))

    # 3) backward jumps
    jumps = list(dt[dt < 0].index)
    for n, j in enumerate(jumps):
        e = jumps[n + 1] if n + 1 < len(jumps) else len(d)
        block, prior = d.iloc[j:e], d.iloc[:j]
        common = block.merge(prior.drop_duplicates("t", keep="last"), on="t", suffixes=("", "_p"))
        cols = [c for c in cfg.CHANNELS]
        same = float((common[cols].values == common[[c + "_p" for c in cols]].values).all(axis=1).mean()) if len(common) else 0.0
        b0, b1 = fmt_ts(block.t.min()), fmt_ts(block.t.max())
        if len(common) and same >= cfg.REPLAY_IDENTICAL_FRAC:
            out.append(Flag(station.id, "all", b0, b1, "day replayed (duplicate rows)", "exclude",
                            f"{len(block)} rows (file order {j}-{e-1}) repeat earlier timestamps with identical values ({same:.0%}); drop this second copy, nothing is lost."))
        else:
            off = (t[j - 1] + pd.Timedelta(minutes=iv) - t[j]).total_seconds() / 60
            out.append(Flag(station.id, "all", b0, b1, f"clock stepped back {hours(off)}", "correct",
                            f"Time jumps back {hours(off - iv)} at {fmt_ts(t[j-1])} and {len(common)} timestamps then repeat with different values ({same:.0%} identical); add {hours(off)} to every timestamp in this block (confirm against GPS)."))
    return out
