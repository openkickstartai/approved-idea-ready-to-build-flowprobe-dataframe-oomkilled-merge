#!/usr/bin/env python3
"""FlowProbe CLI - profile a Python script for DataFrame cardinality explosions."""
import sys
import argparse
import runpy
from flowprobe import FlowProbe


def main():
    ap = argparse.ArgumentParser(prog="flowprobe", description="DataFrame pipeline profiler")
    ap.add_argument("script", help="Python script to profile")
    ap.add_argument("--threshold", type=float, default=5.0,
                    help="Row-ratio threshold for explosion alert (default: 5)")
    ap.add_argument("--json", action="store_true", help="Output JSON instead of table")
    args = ap.parse_args()
    probe = FlowProbe(threshold=args.threshold)
    probe.activate()
    orig_argv = sys.argv[:]
    sys.argv = [args.script]
    try:
        runpy.run_path(args.script, run_name="__main__")
    finally:
        sys.argv = orig_argv
        probe.deactivate()
    print(probe.to_json() if args.json else probe.report())
    if probe.has_explosions():
        n = sum(1 for r in probe.records if r.explosion)
        print(f"\nERROR: {n} cardinality explosion(s) detected!", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
