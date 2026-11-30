from checker import nmea
from checker.flags import Flag


def test_nmea_checksum_and_parse():
    s = "$GPRMC,000000.00,A,3953.6752,N,10533.8904,W,0.0,0.0,010325,,,A*42"
    assert nmea.checksum_ok(s)
    p = nmea.parse_sentence(s)
    assert abs(p["lat"] - 39.89459) < 1e-4 and abs(p["lon"] + 105.56484) < 1e-4


def test_flag_validation():
    f = Flag("S01", "temp_c", "2025-03-01 00:00", "2025-03-01 01:00", "x", "keep", "n")
    f.validate(["temp_c"])


# ---- step 3 ----
import pandas as pd
from checker import config
from checker.io import Station
from checker.checks import timebase, flatline, range_physics


def _station(rows, elev=1500):
    cols = ["timestamp_utc"] + config.CHANNELS
    df = pd.DataFrame(rows, columns=cols)
    return Station("T1", {"elevation_m": elev, "logger_interval_min": 10}, df)


def _row(ts, **kw):
    base = dict(temp_c=5.0, rh_pct=50.0, pressure_hpa=840.0, wind_kmh=3.0, wind_dir_deg=90, rain_mm=0.0, ghi_wm2=0)
    base.update(kw)
    return [ts] + [base[c] for c in config.CHANNELS]


def test_gap_detected():
    st = _station([_row("2025-03-01 00:00"), _row("2025-03-01 00:10"), _row("2025-03-01 03:00")])
    f = timebase.run(st, {}, config)
    assert len(f) == 1 and f[0].issue == "data gap" and f[0].start_utc == "2025-03-01 00:20"


def test_flatline_and_spike():
    rows = [_row(f"2025-03-01 {h:02d}:{m:02d}", temp_c=6.5) for h in range(0, 5) for m in range(0, 60, 10)]
    assert flatline.run(_station(rows), {}, config)
    rows = [_row(f"2025-03-01 {h:02d}:00", temp_c=5.0 + (h % 3) * 0.1) for h in range(10)]
    rows[5][1] = -40.0
    f = range_physics.run(_station(rows), {}, config)
    assert any(x.issue == "spike / error code" for x in f)


# ---- step 4 ----
from checker.checks import clock, position
from checker.flags import merge_clock_flags


def _gps_station(meta_lat, off_hours=0, n=30):
    ts = pd.date_range("2025-03-01", periods=n, freq="h")
    rows = []
    for t in ts:
        g = t + pd.Timedelta(hours=off_hours)
        rows.append({"type": "RMC", "checksum_ok": True, "time": g.strftime("%H%M%S.00"), "status": "A",
                     "lat": 39.7540, "lon": -104.8957, "date": g.strftime("%d%m%y"),
                     "logger_ts": t.strftime("%Y-%m-%d %H:%M:00")})
    st = Station("T1", {"lat": meta_lat, "lon": -104.8957, "elevation_m": 1644, "logger_interval_min": 10}, pd.DataFrame())
    st.gps = pd.DataFrame(rows)
    return st


def test_clock_offset_from_gps():
    f = clock.run(_gps_station(39.754, off_hours=6), {}, config)
    assert len(f) == 1 and "6 h" in f[0].issue


def test_position_typo_detected():
    st = _gps_station(39.57)
    f = position.run(st, {"T1": st}, config)
    assert f and "digits swapped: 39.75" in f[0].note


def test_merge_keeps_one_clock_row():
    a = timebase_flag = __import__("checker.flags", fromlist=["Flag"]).Flag("S1", "all", "2025-03-24 10:10", "2025-04-11 17:50", "clock stepped back 6 h", "correct", "A.")
    b = __import__("checker.flags", fromlist=["Flag"]).Flag("S1", "all", "2025-03-24 11:00", "2025-04-11 17:00", "clock offset 6 h", "correct", "B.")
    m = merge_clock_flags([a, b])
    assert len(m) == 1 and m[0].start_utc == "2025-03-24 10:10"
