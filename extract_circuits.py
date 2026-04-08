#!/usr/bin/env python3
"""
Extract circuit GPS telemetry (X/Y) for all 24 2025 F1 rounds.
Saves static/data/circuits/round_{N}.json as [[x, y], ...] arrays.

Usage:
    uv run python extract_circuits.py              # all rounds
    uv run python extract_circuits.py 1 5 8        # specific rounds
    uv run python extract_circuits.py --force       # re-extract all
"""
import json
import sys
from pathlib import Path

import fastf1
import numpy as np

CACHE_DIR = Path("f1_cache")
OUT_DIR   = Path("static/data/circuits")
OUT_DIR.mkdir(parents=True, exist_ok=True)
fastf1.Cache.enable_cache(str(CACHE_DIR))

# Parse args
force = "--force" in sys.argv
round_args = [int(a) for a in sys.argv[1:] if a.isdigit()]
rounds = round_args if round_args else range(1, 25)


def extract_round(rnd: int) -> bool:
    out_path = OUT_DIR / f"round_{rnd}.json"
    if out_path.exists() and not force:
        print(f"Round {rnd:2d}: already extracted → skipping")
        return True

    print(f"Round {rnd:2d}: loading session…", flush=True)
    try:
        session = fastf1.get_session(2025, rnd, "R")
        session.load(laps=True, telemetry=True, weather=False, messages=False)

        fast_lap = session.laps.pick_fastest()
        if fast_lap is None or fast_lap.empty:
            print(f"Round {rnd:2d}: no fastest lap found", file=sys.stderr)
            return False

        telem = fast_lap.get_telemetry()[["X", "Y"]].dropna()
        if telem.empty:
            print(f"Round {rnd:2d}: no telemetry X/Y", file=sys.stderr)
            return False

        # Drop outlier points (GPS glitches) beyond 3σ of distance from centroid
        cx, cy = telem["X"].mean(), telem["Y"].mean()
        dist = np.sqrt((telem["X"] - cx) ** 2 + (telem["Y"] - cy) ** 2)
        telem = telem[dist < dist.mean() + 3 * dist.std()]

        # Downsample to ~500 points
        step = max(1, len(telem) // 500)
        pts = telem.iloc[::step][["X", "Y"]].round(1).values.tolist()

        # Close the loop
        if pts[0] != pts[-1]:
            pts.append(pts[0])

        out_path.write_text(json.dumps(pts))
        print(f"Round {rnd:2d}: ✓ {len(pts)} points → {out_path}")
        return True

    except Exception as e:
        print(f"Round {rnd:2d}: ERROR — {e}", file=sys.stderr)
        return False


ok, failed = 0, 0
for rnd in rounds:
    if extract_round(rnd):
        ok += 1
    else:
        failed += 1

print(f"\nDone: {ok} ok, {failed} failed")
