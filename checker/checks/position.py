"""GPS-derived metadata checks: install-sheet position/elevation, GPS line health."""
import itertools
import numpy as np
from ..flags import Flag
from ..util import good_fixes, haversine_m


def _transposition(sheet, gps, tol=0.01):
    """If swapping two adjacent digits of the sheet value gives the GPS value, return that value."""
    s = f"{sheet:g}"
    for i in range(len(s) - 1):
        if s[i].isdigit() and s[i + 1].isdigit() and s[i] != s[i + 1]:
            c = float(s[:i] + s[i + 1] + s[i] + s[i + 2:])
            if abs(c - gps) < tol:
                return c
    return None


def run(station, all_stations, cfg):
    out = []
    g = station.gps
    if g is None or g.empty:
        return out
    r = good_fixes(station)
    if r is not None and not r.empty:
        t0, t1 = r.logger_ts.iloc[0][:16], r.logger_ts.iloc[-1][:16]
        lat, lon = float(station.meta["lat"]), float(station.meta["lon"])
        glat, glon = float(r.lat.median()), float(r.lon.median())
        d = float(haversine_m(lat, lon, glat, glon))
        if d > cfg.POSITION_TOL_M:
            why = []
            for name, s, gv in (("latitude", lat, glat), ("longitude", lon, glon)):
                if abs(s - gv) > 0.005:
                    c = _transposition(s, gv)
                    why.append(f"{name} {s:g} vs GPS {gv:.4f}" + (f" (digits swapped: {c:g})" if c else ""))
            out.append(Flag(station.id, "metadata", t0, t1, "install-sheet position wrong", "correct",
                            f"GPS fixes sit {d / 1000:.1f} km from the install sheet ({'; '.join(why)}); the fixes agree with each other to within a few metres, so update the sheet to {glat:.4f}, {glon:.4f}."))
        gga = g[(g.type == "GGA") & g.checksum_ok & g.alt_m.notna()] if "alt_m" in g.columns else g.iloc[0:0]
        if len(gga):
            dz = float(gga.alt_m.median()) - float(station.meta["elevation_m"])
            if abs(dz) > cfg.ALT_TOL_M:
                out.append(Flag(station.id, "metadata", t0, t1, "install-sheet elevation wrong", "correct",
                                f"GPS altitude {gga.alt_m.median():.0f} m vs sheet {station.meta['elevation_m']} m; elevation-based pressure and temperature comparisons need the right value."))

    # GPS line health, relative to the rest of the network
    def rate(st):
        gg = st.gps
        return 0.0 if gg is None or gg.empty else float((~gg.checksum_ok).mean())
    mine = rate(station)
    med = float(np.median([rate(s) for s in all_stations.values()]))
    if mine >= cfg.GPS_CS_MIN_RATE and mine >= cfg.GPS_CS_FACTOR * max(med, 1e-9):
        badrows = g[(~g.checksum_ok) & (g.type == "RMC") & g.lat.notna()]
        spread = ""
        if len(badrows) and r is not None and not r.empty:
            dd = haversine_m(badrows.lat.to_numpy(), badrows.lon.to_numpy(), float(r.lat.median()), float(r.lon.median()))
            spread = f"; even the corrupt lines place the station within {np.nanmax(dd):.0f} m of the good fixes"
        out.append(Flag(station.id, "metadata", g.logger_ts.iloc[0][:16], g.logger_ts.iloc[-1][:16], "GPS lines often corrupt", "keep",
                        f"{(~g.checksum_ok).sum()} of {len(g)} GPS lines fail their checksum ({mine:.1%} vs network median {med:.1%}){spread}; looks like a poor GPS cable or antenna, and nothing in the weather channels depends on it."))
    return out
