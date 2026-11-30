import argparse
import sys
from . import config
from .io import load_pack
from .flags import write_flags, merge_clock_flags
from .checks import CHECKS


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Weather network data checker")
    ap.add_argument("pack_dir", help="folder containing stations.csv, data/, gps/")
    ap.add_argument("--out", default="flags.csv", help="output path (default: ./flags.csv)")
    args = ap.parse_args(argv)

    try:
        stations = load_pack(args.pack_dir)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    flags = []
    for st in stations.values():
        for check in CHECKS:
            try:
                flags += check(st, stations, config)
            except Exception as e:      # one broken check must not kill the run
                print(f"warning: {check.__module__} failed on {st.id}: {e}", file=sys.stderr)

    flags = merge_clock_flags(flags)
    write_flags(flags, args.out, config.CHANNELS)

    print(f"{len(stations)} stations, {len(flags)} flags -> {args.out}")
    return 0
