"""Load a pack: stations.csv, data/Sxx.csv, gps/Sxx.nmea, maintenance_log.md.
Raw data is loaded as-is. No cleaning here, so checks see the real faults."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path
import pandas as pd

from . import nmea


@dataclass
class Note:
    date: str
    station_id: str
    text: str


@dataclass
class Station:
    id: str
    meta: dict
    df: pd.DataFrame                      # raw rows, in FILE ORDER (duplicates/gaps preserved)
    gps: pd.DataFrame = field(default_factory=pd.DataFrame)
    notes: list = field(default_factory=list)


def load_notes(pack: Path) -> list:
    p = pack / "maintenance_log.md"
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*(\d{4}-\d{2}-\d{2})\s+(S\d+)\s+(.*)", line)
        if m:
            out.append(Note(m.group(1), m.group(2), m.group(3)))
    return out


def load_gps(path: Path) -> pd.DataFrame:
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "," not in line:
            continue
        logger_ts, sentence = line.split(",", 1)
        parsed = nmea.parse_sentence(sentence)
        if parsed:
            parsed["logger_ts"] = logger_ts
            rows.append(parsed)
    return pd.DataFrame(rows)


def load_pack(pack_dir) -> dict:
    pack = Path(pack_dir)
    st_path = pack / "stations.csv"
    if not st_path.exists() or not (pack / "data").is_dir():
        raise FileNotFoundError(f"{pack} is not a pack: need stations.csv and data/")
    meta = pd.read_csv(st_path).set_index("station_id")
    notes = load_notes(pack)
    stations = {}
    for sid in meta.index:
        dpath = pack / "data" / f"{sid}.csv"
        if not dpath.exists():
            print(f"warning: no data file for {sid}, skipping")
            continue
        df = pd.read_csv(dpath)          # timestamps kept as raw strings for now
        gpath = pack / "gps" / f"{sid}.nmea"
        gps = load_gps(gpath) if gpath.exists() else pd.DataFrame()
        stations[sid] = Station(
            id=sid,
            meta=meta.loc[sid].to_dict(),
            df=df,
            gps=gps,
            notes=[n for n in notes if n.station_id == sid],
        )
    return stations
