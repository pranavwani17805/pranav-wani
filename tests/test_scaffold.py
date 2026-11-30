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
