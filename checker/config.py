"""All thresholds live here, each with the physical reason for it.
Prefer relative / physics-derived values so they generalise to an unseen pack."""

EXPECTED_INTERVAL_MIN = 10          # overridden per station by stations.csv logger_interval_min

CHANNELS = ["temp_c", "rh_pct", "pressure_hpa", "wind_kmh",
            "wind_dir_deg", "rain_mm", "ghi_wm2"]

# Filled in during later steps:
FLATLINE_MIN_HOURS = {}             # per channel: how long constant counts as stuck
STEP_MIN_MAGNITUDE = {}             # per channel: smallest level shift worth flagging
CLOCK_OFFSET_TOL_S = 120            # logger-vs-GPS time tolerance
POSITION_TOL_M = 500                # GPS-vs-install-sheet tolerance

# ---- step 3 thresholds -------------------------------------------------------
GAP_FACTOR = 1.5                    # a gap is a step > 1.5x the logging interval
REPLAY_IDENTICAL_FRAC = 0.95        # block repeating earlier timestamps with >=95% identical rows = replay, else clock fault

# Longest a real sensor may report the exact same value (hours). Readings are
# quantised to 0.1-1 units, so long identical runs mean a stuck sensor.
FLATLINE_MIN_HOURS = {"temp_c": 3, "rh_pct": 6, "pressure_hpa": 3,
                      "wind_kmh": 12, "wind_dir_deg": 12}
RH_SATURATION = 99.5                # flat RH at saturation is real (fog/cloud): not a flatline

# Hard physical limits. Anything outside is impossible, not just unusual.
PHYS_LIMITS = {"rh_pct": (0, 100), "wind_kmh": (0, 200), "wind_dir_deg": (0, 360),
               "rain_mm": (0, 50), "temp_c": (-60, 55), "ghi_wm2": (-5, 1500)}
PRESSURE_BAND_HPA = 60              # allowed deviation from standard-atmosphere pressure at station elevation
SPIKE_JUMP = {"temp_c": 15.0}       # isolated sample this far from its neighbours' median = spike
SENTINEL_TEMPS = (-40.0, 85.0)      # classic sensor error / power-on values (e.g. DS18B20 reads 85 on reset)

EPISODE_BRIDGE_SAMPLES = 18         # join bad stretches separated by <= 3 h into one episode

# ---- step 4 (GPS) -------------------------------------------------------------
ALT_TOL_M = 50                      # GGA altitude vs install-sheet elevation
GPS_CS_MIN_RATE = 0.02              # checksum-failure rate worth a mention...
GPS_CS_FACTOR = 3.0                 # ...and at least this many times the network median
