"""Stuck sensors: identical value for longer than physics allows."""
from ..flags import Flag, fmt_ts
from ..util import frame, interval, runs, hours


def run(station, all_stations, cfg):
    d, iv = frame(station), interval(station)
    out = []
    for ch, min_h in cfg.FLATLINE_MIN_HOURS.items():
        x = d[ch]
        same = (x == x.shift()).to_numpy().copy()
        same[0] = False
        # a run of k identical values = k-1 "same" flags; extend one back to include the first value
        for a, b in runs(same):
            a -= 1
            val = x.iloc[a]
            if ch == "rh_pct" and val >= cfg.RH_SATURATION:
                continue                      # saturated air can sit at 100%
            dur = (d.t.iloc[b] - d.t.iloc[a]).total_seconds() / 60 + iv
            if dur >= min_h * 60:
                out.append(Flag(station.id, ch, fmt_ts(d.t.iloc[a]), fmt_ts(d.t.iloc[b]), "sensor stuck", "exclude",
                                f"Exactly {val:g} for {hours(dur)} ({b - a + 1} samples); real air varies at least a little every 10 min."))
    return out
