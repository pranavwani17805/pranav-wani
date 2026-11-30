"""Minimal NMEA 0183 parsing for $GPRMC / $GPGGA."""
from __future__ import annotations


def checksum_ok(sentence: str) -> bool:
    """XOR of chars between '$' and '*' must equal the two hex digits after '*'."""
    try:
        body, cs = sentence.strip().lstrip("$").split("*")
        x = 0
        for ch in body:
            x ^= ord(ch)
        return f"{x:02X}" == cs.strip().upper()[:2]
    except ValueError:
        return False


def ddmm_to_deg(value: str, hemi: str) -> float | None:
    """'3953.6752','N' -> 39.89459 ; handles latitude (ddmm) and longitude (dddmm)."""
    if not value:
        return None
    dot = value.index(".")
    deg = int(value[: dot - 2])
    minutes = float(value[dot - 2:])
    d = deg + minutes / 60.0
    return -d if hemi in ("S", "W") else d


def parse_sentence(sentence: str) -> dict | None:
    """Return a dict for GPRMC/GPGGA, else None. Never raises on malformed input."""
    s = sentence.strip()
    ok = checksum_ok(s)
    parts = s.split("*")[0].split(",")
    kind = parts[0][3:]
    try:
        if kind == "RMC":
            return {"type": "RMC", "checksum_ok": ok, "time": parts[1], "status": parts[2],
                    "lat": ddmm_to_deg(parts[3], parts[4]), "lon": ddmm_to_deg(parts[5], parts[6]),
                    "date": parts[9]}   # ddmmyy
        if kind == "GGA":
            return {"type": "GGA", "checksum_ok": ok, "time": parts[1],
                    "lat": ddmm_to_deg(parts[2], parts[3]), "lon": ddmm_to_deg(parts[4], parts[5]),
                    "fix": int(parts[6] or 0), "sats": int(parts[7] or 0),
                    "alt_m": float(parts[9]) if parts[9] else None}
    except (IndexError, ValueError):
        return None
    return None
