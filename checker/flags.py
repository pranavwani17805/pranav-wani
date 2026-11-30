"""Flag schema, validation and CSV writer."""
from __future__ import annotations
import csv
from dataclasses import dataclass, asdict, fields

ACTIONS = {"exclude", "correct", "keep"}
SPECIAL_CHANNELS = {"all", "metadata"}
COLUMNS = ["station_id", "channel", "start_utc", "end_utc", "issue", "action", "note"]


@dataclass
class Flag:
    station_id: str
    channel: str      # a data column name, or "all", or "metadata"
    start_utc: str    # YYYY-MM-DD HH:MM
    end_utc: str      # YYYY-MM-DD HH:MM
    issue: str        # a few words
    action: str       # exclude | correct | keep
    note: str         # one sentence of evidence; if correct, say how

    def validate(self, valid_channels):
        if self.action not in ACTIONS:
            raise ValueError(f"bad action {self.action!r}")
        if self.channel not in set(valid_channels) | SPECIAL_CHANNELS:
            raise ValueError(f"bad channel {self.channel!r}")
        for t in (self.start_utc, self.end_utc):
            if len(t) != 16:
                raise ValueError(f"time must be YYYY-MM-DD HH:MM, got {t!r}")
        if self.end_utc < self.start_utc:
            raise ValueError("end before start")


def fmt_ts(ts) -> str:
    """pandas Timestamp -> 'YYYY-MM-DD HH:MM'"""
    return ts.strftime("%Y-%m-%d %H:%M")


def write_flags(flags, path, valid_channels):
    for f in flags:
        f.validate(valid_channels)
    flags = sorted(flags, key=lambda f: (f.station_id, f.start_utc, f.channel))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for f in flags:
            w.writerow(asdict(f))


def merge_clock_flags(flags):
    """A clock fault can be seen twice: as repeated timestamps (timebase) and as an offset
    against GPS (clock). Merge overlapping 'clock' flags of one station into one row."""
    clock = sorted([f for f in flags if f.issue.lower().startswith("clock")], key=lambda f: (f.station_id, f.start_utc))
    rest = [f for f in flags if not f.issue.lower().startswith("clock")]
    merged = []
    for f in clock:
        if merged and merged[-1].station_id == f.station_id and f.start_utc <= merged[-1].end_utc:
            m = merged[-1]
            base = m if "stepped" in m.issue else (f if "stepped" in f.issue else m)
            merged[-1] = Flag(m.station_id, "all", min(m.start_utc, f.start_utc), max(m.end_utc, f.end_utc),
                              base.issue, "correct", f"{base.note} {(f if base is m else m).note}")
        else:
            merged.append(f)
    return rest + merged
