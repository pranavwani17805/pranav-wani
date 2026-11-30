"""Logger clock vs GPS clock. The GPS time in $GPRMC is the reference; the logger
stamps each sentence with its own clock, so (logger - GPS) is the clock error."""
from ..flags import Flag
from ..util import good_fixes, hours


def run(station, all_stations, cfg):
    r = good_fixes(station)
    if r is None or r.empty:
        return []
    bad = r.off_s.abs() > cfg.CLOCK_OFFSET_TOL_S
    key = (r.off_s / 60).round() * 60
    seg = ((key != key.shift()) | ~bad).cumsum()
    out = []
    for _, g in r[bad].groupby(seg[bad]):
        off = g.off_s.median()
        side = "behind" if off < 0 else "ahead of"
        out.append(Flag(station.id, "all", g.lts.iloc[0].strftime("%Y-%m-%d %H:%M"), g.lts.iloc[-1].strftime("%Y-%m-%d %H:%M"),
                        f"clock offset {hours(abs(off) / 60)}", "correct",
                        f"GPS shows the logger clock {hours(abs(off) / 60)} {side} UTC on {len(g)} hourly fixes; "
                        f"{'add' if off < 0 else 'subtract'} {hours(abs(off) / 60)} to correct."))
    return out
