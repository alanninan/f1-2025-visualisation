"""
F1 2025 Full Season Data Extraction Script
Extracts, cleans, and exports complete 2025 F1 season data for dashboard consumption.

Usage:
  uv run extract_f1_2025.py            # full run (skips already-extracted rounds)
  uv run extract_f1_2025.py --force    # re-extract everything
  uv run extract_f1_2025.py --rounds 23 24   # re-extract specific rounds only
"""

import json
import sys
import time
import warnings
from pathlib import Path
from collections import defaultdict

import fastf1
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ── Cache & output setup ──────────────────────────────────────────────────────

CACHE_DIR = Path("./f1_cache")
OUTPUT_DIR = Path("./output")
CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

fastf1.Cache.enable_cache(str(CACHE_DIR))

# ── Type conversion helpers ───────────────────────────────────────────────────

def clean_value(val):
    """Convert pandas/numpy types to JSON-serializable Python types."""
    try:
        if val is None:
            return None
        # String "nan" / "NaT" / empty — very common from str(pd.NA) or str(float('nan'))
        if isinstance(val, str):
            if val.strip().lower() in ("nan", "nat", "none", "null", ""):
                return None
            return val
        if isinstance(val, bool):
            return bool(val)
        if isinstance(val, np.bool_):
            return bool(val)
        # Check pd.isna broadly (catches NaN, NaT, pd.NA, None)
        try:
            if pd.isna(val):
                return None
        except (TypeError, ValueError):
            pass
        if isinstance(val, pd.Timedelta):
            return round(val.total_seconds(), 3)
        if isinstance(val, (np.integer,)):
            return int(val)
        if isinstance(val, (np.floating,)):
            return round(float(val), 3)
        if isinstance(val, (pd.Timestamp,)):
            return val.isoformat()
        if isinstance(val, np.datetime64):
            return str(pd.Timestamp(val).isoformat())
    except (TypeError, ValueError):
        return None
    return val


def sanitize(obj):
    """Recursively apply clean_value to every leaf in a dict/list structure."""
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize(v) for v in obj]
    return clean_value(obj)


class _SafeEncoder(json.JSONEncoder):
    """Fallback encoder that converts any remaining non-serializable value to null."""
    def default(self, obj):
        try:
            if pd.isna(obj):
                return None
        except Exception:
            pass
        return None


def safe_seconds(val):
    """Convert timedelta-like to float seconds, or None."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(val, pd.Timedelta):
        if pd.isna(val):
            return None
        return round(val.total_seconds(), 3)
    if isinstance(val, (int, float)):
        return round(float(val), 3)
    return None


def row_to_dict(row, cols):
    """Extract named columns from a Series as clean Python types."""
    return {c: clean_value(row.get(c)) for c in cols}


def write_json(path: Path, data):
    """Write data to a JSON file, sanitizing all values first."""
    clean_data = sanitize(data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(clean_data, f, indent=2, ensure_ascii=False, cls=_SafeEncoder)
    # Verify no literal NaN made it through
    content = path.read_text(encoding="utf-8")
    if "NaN" in content:
        raise ValueError(f"NaN literal found in {path.name} after sanitization")
    size_kb = path.stat().st_size / 1024
    print(f"  → {path.name} ({size_kb:.1f} KB)")


# ── Sprint weekend detection ──────────────────────────────────────────────────

def is_sprint_weekend(event) -> bool:
    """Check if an event has a sprint session by inspecting session names."""
    for col in ["Session3", "Session4", "Session5"]:
        if col in event.index:
            val = str(event[col]).strip().lower()
            if "sprint" in val:
                return True
    return False


# ── Per-session extractors ────────────────────────────────────────────────────

def extract_race(session, round_num: int) -> tuple[list, list, list, list]:
    """
    Returns (race_results, lap_rows, pit_rows, weather_info).
    weather_info is a dict or None.
    """
    race_results = []
    lap_rows = []
    pit_rows = []
    weather_info = None

    # Weather
    try:
        wd = session.weather_data
        if wd is not None and not wd.empty:
            first = wd.iloc[0]
            weather_info = {
                "air_temp_c": clean_value(first.get("AirTemp")),
                "track_temp_c": clean_value(first.get("TrackTemp")),
                "humidity_pct": clean_value(first.get("Humidity")),
                "wind_speed_ms": clean_value(first.get("WindSpeed")),
            }
    except Exception:
        pass

    results = session.results
    laps_df = session.laps

    # Build per-driver lap aggregates
    driver_laps: dict[str, pd.DataFrame] = {}
    if laps_df is not None and not laps_df.empty:
        for drv, grp in laps_df.groupby("Driver"):
            driver_laps[str(drv)] = grp

    for _, row in results.iterrows():
        drv = str(row.get("Abbreviation", ""))
        team = str(row.get("TeamName", ""))
        pos_raw = row.get("Position")
        classified = row.get("ClassifiedPosition", "")
        status = str(row.get("Status", ""))

        # DSQ / DNS handling
        if str(classified).upper() in ("DSQ", "EX"):
            position = None
            points = 0
        else:
            position = clean_value(pos_raw)
            points = clean_value(row.get("Points", 0)) or 0

        grid = clean_value(row.get("GridPosition"))
        race_time = safe_seconds(row.get("Time"))
        fastest_lap = None
        avg_lap = None
        median_lap = None
        lap_std = None
        pit_stops_count = 0

        drv_laps = driver_laps.get(drv, pd.DataFrame())
        if not drv_laps.empty:
            # Exclude lap 1 and pit in/out laps for averages
            usable = drv_laps[
                (drv_laps["LapNumber"] > 1)
                & (drv_laps["PitInTime"].isna())
                & (drv_laps["PitOutTime"].isna())
            ]
            all_times = drv_laps["LapTime"].dropna()
            usable_times = usable["LapTime"].dropna()

            if not all_times.empty:
                fastest_lap = round(all_times.min().total_seconds(), 3)
            if not usable_times.empty:
                avg_lap = round(usable_times.mean().total_seconds(), 3)
                median_lap = round(usable_times.median().total_seconds(), 3)
                lap_std = round(usable_times.std().total_seconds(), 3) if len(usable_times) > 1 else 0.0

            # Pit stops: count rows where PitInTime is set
            pit_in_mask = drv_laps["PitInTime"].notna()
            pit_stops_count = int(pit_in_mask.sum())

        positions_gained = None
        if grid is not None and position is not None:
            try:
                positions_gained = int(grid) - int(position)
            except (TypeError, ValueError):
                pass

        race_results.append({
            "round": round_num,
            "driver": drv,
            "driver_name": str(row.get("FullName", "")),
            "team": team,
            "grid": grid,
            "position": position,
            "points": points,
            "status": status,
            "race_time_sec": race_time,
            "fastest_lap_sec": fastest_lap,
            "avg_lap_sec": avg_lap,
            "median_lap_sec": median_lap,
            "lap_time_std": lap_std,
            "pit_stops": pit_stops_count,
            "positions_gained": positions_gained,
        })

        # Build pit stop detail rows
        if not drv_laps.empty:
            pit_laps = drv_laps[drv_laps["PitInTime"].notna()].sort_values("LapNumber")
            stop_num = 1
            for _, plap in pit_laps.iterrows():
                lap_num = clean_value(plap.get("LapNumber"))
                compound_from = clean_value(plap.get("Compound"))

                # Try to find what they changed to on the next lap out
                next_lap_mask = drv_laps["LapNumber"] > (plap.get("LapNumber", 0))
                next_laps = drv_laps[next_lap_mask].sort_values("LapNumber")
                compound_to = None
                duration_sec = None
                if not next_laps.empty:
                    compound_to = clean_value(next_laps.iloc[0].get("Compound"))
                    # Pit duration = PitOutTime(outlap) - PitInTime(inlap)
                    pit_in = plap.get("PitInTime")
                    pit_out = next_laps.iloc[0].get("PitOutTime")
                    if pit_in is not None and pit_out is not None:
                        try:
                            if pd.notna(pit_in) and pd.notna(pit_out):
                                duration_sec = round(float((pit_out - pit_in).total_seconds()), 3)
                        except Exception:
                            pass

                pit_rows.append({
                    "round": round_num,
                    "driver": drv,
                    "team": team,
                    "stop_number": stop_num,
                    "lap": lap_num,
                    "compound_from": compound_from,
                    "compound_to": compound_to,
                    "duration_sec": duration_sec,
                })
                stop_num += 1

    # Build individual lap rows
    if laps_df is not None and not laps_df.empty:
        for _, lap in laps_df.iterrows():
            drv = str(lap.get("Driver", ""))
            team = results.loc[results["Abbreviation"] == drv, "TeamName"].values
            team_name = str(team[0]) if len(team) > 0 else "Unknown"

            lap_rows.append({
                "round": round_num,
                "driver": drv,
                "team": team_name,
                "lap_number": clean_value(lap.get("LapNumber")),
                "lap_time_sec": safe_seconds(lap.get("LapTime")),
                "sector1_sec": safe_seconds(lap.get("Sector1Time")),
                "sector2_sec": safe_seconds(lap.get("Sector2Time")),
                "sector3_sec": safe_seconds(lap.get("Sector3Time")),
                "compound": clean_value(lap.get("Compound")),
                "tyre_life": clean_value(lap.get("TyreLife")),
                "stint": clean_value(lap.get("Stint")),
                "is_pit_in_lap": bool(pd.notna(lap.get("PitInTime"))),
                "is_pit_out_lap": bool(pd.notna(lap.get("PitOutTime"))),
                "position": clean_value(lap.get("Position")),
            })

    print(f"  ✓ Race: {len(results)} drivers, {len(laps_df) if laps_df is not None else 0} laps")
    return race_results, lap_rows, pit_rows, weather_info


def extract_qualifying(session, round_num: int) -> list:
    """Extract per-driver Q1/Q2/Q3 times."""
    results = []
    laps_df = session.laps
    session_results = session.results

    if laps_df is None or laps_df.empty:
        print("  ✗ Qualifying: no lap data")
        return results

    for _, row in session_results.iterrows():
        drv = str(row.get("Abbreviation", ""))
        team = str(row.get("TeamName", ""))
        position = clean_value(row.get("Position"))

        q1 = safe_seconds(row.get("Q1"))
        q2 = safe_seconds(row.get("Q2"))
        q3 = safe_seconds(row.get("Q3"))

        # Fallback: compute from laps if results columns are missing
        if q1 is None and q2 is None and q3 is None:
            drv_laps = laps_df[laps_df["Driver"] == drv]
            for q_session_col in ["Q1", "Q2", "Q3"]:
                if q_session_col in drv_laps.columns:
                    times = drv_laps[drv_laps[q_session_col].notna()][q_session_col]
                    if not times.empty:
                        best = times.min()
                        if q_session_col == "Q1":
                            q1 = safe_seconds(best)
                        elif q_session_col == "Q2":
                            q2 = safe_seconds(best)
                        elif q_session_col == "Q3":
                            q3 = safe_seconds(best)

        results.append({
            "round": round_num,
            "driver": drv,
            "team": team,
            "position": position,
            "q1_sec": q1,
            "q2_sec": q2,
            "q3_sec": q3,
        })

    print(f"  ✓ Qualifying: {len(results)} drivers")
    return results


def extract_sprint(session, round_num: int) -> list:
    """Extract sprint race results."""
    results = []
    session_results = session.results

    for _, row in session_results.iterrows():
        drv = str(row.get("Abbreviation", ""))
        team = str(row.get("TeamName", ""))
        position = clean_value(row.get("Position"))
        points = clean_value(row.get("Points", 0)) or 0
        grid = clean_value(row.get("GridPosition"))

        results.append({
            "round": round_num,
            "driver": drv,
            "team": team,
            "sprint_grid": grid,
            "sprint_position": position,
            "sprint_points": points,
        })

    print(f"  ✓ Sprint: {len(results)} drivers")
    return results


def extract_sprint_qualifying(session, round_num: int) -> list:
    """Extract sprint qualifying / shootout times."""
    results = []
    session_results = session.results

    for _, row in session_results.iterrows():
        drv = str(row.get("Abbreviation", ""))
        team = str(row.get("TeamName", ""))
        position = clean_value(row.get("Position"))

        sq1 = safe_seconds(row.get("Q1"))
        sq2 = safe_seconds(row.get("Q2"))
        sq3 = safe_seconds(row.get("Q3"))

        results.append({
            "round": round_num,
            "driver": drv,
            "team": team,
            "position": position,
            "sq1_sec": sq1,
            "sq2_sec": sq2,
            "sq3_sec": sq3,
        })

    print(f"  ✓ Sprint Qualifying: {len(results)} drivers")
    return results


# ── Lap time summary (box plot data) ────────────────────────────────────────

def compute_lap_summary(lap_rows: list) -> list:
    """Pre-aggregate lap times per driver per race per compound."""
    # Group by round + driver + compound
    groups: dict[tuple, list] = defaultdict(list)
    for lap in lap_rows:
        lt = lap.get("lap_time_sec")
        if lt is None or lt <= 0:
            continue
        if lap.get("is_pit_in_lap") or lap.get("is_pit_out_lap"):
            continue
        key_all = (lap["round"], lap["driver"], lap["team"], "ALL")
        key_cmp = (lap["round"], lap["driver"], lap["team"], lap.get("compound") or "UNKNOWN")
        groups[key_all].append(lt)
        groups[key_cmp].append(lt)

    summary = []
    for (rnd, drv, team, compound), times in groups.items():
        arr = np.array(times)
        summary.append({
            "round": rnd,
            "driver": drv,
            "team": team,
            "compound": compound,
            "min": round(float(np.min(arr)), 3),
            "q1": round(float(np.percentile(arr, 25)), 3),
            "median": round(float(np.median(arr)), 3),
            "q3": round(float(np.percentile(arr, 75)), 3),
            "max": round(float(np.max(arr)), 3),
            "mean": round(float(np.mean(arr)), 3),
            "std": round(float(np.std(arr)), 3) if len(arr) > 1 else 0.0,
            "count": len(arr),
        })

    return sorted(summary, key=lambda x: (x["round"], x["driver"], x["compound"]))


# ── Championship progression ─────────────────────────────────────────────────

def compute_driver_championship(race_results: list, sprint_results: list) -> list:
    """Compute cumulative driver championship points per round."""
    # Gather all drivers
    all_rounds = sorted({r["round"] for r in race_results})

    # Build per-round race points {round: {driver: points}}
    race_pts: dict[int, dict[str, float]] = defaultdict(dict)
    driver_teams: dict[str, dict[int, str]] = defaultdict(dict)
    driver_names: dict[str, str] = {}

    for r in race_results:
        pts = r.get("points") or 0
        race_pts[r["round"]][r["driver"]] = pts
        driver_teams[r["driver"]][r["round"]] = r["team"]
        driver_names[r["driver"]] = r["driver_name"]

    sprint_pts: dict[int, dict[str, float]] = defaultdict(dict)
    for s in sprint_results:
        pts = s.get("sprint_points") or 0
        sprint_pts[s["round"]][s["driver"]] = pts

    all_drivers = list({r["driver"] for r in race_results})
    cumulative: dict[str, float] = defaultdict(float)
    progression = []

    for rnd in all_rounds:
        for drv in all_drivers:
            rpts = race_pts[rnd].get(drv, 0) or 0
            spts = sprint_pts[rnd].get(drv, 0) or 0
            total_this = rpts + spts
            cumulative[drv] += total_this

            team = driver_teams[drv].get(rnd, "")
            if not team:
                # Use most recent known team
                for prev_rnd in sorted(driver_teams[drv].keys(), reverse=True):
                    if prev_rnd <= rnd:
                        team = driver_teams[drv][prev_rnd]
                        break

            progression.append({
                "round": rnd,
                "driver": drv,
                "driver_name": driver_names.get(drv, drv),
                "team": team,
                "points_this_round": round(rpts + spts, 1),
                "cumulative_points": round(cumulative[drv], 1),
            })

        # Assign championship positions for this round
        this_round = [p for p in progression if p["round"] == rnd]
        this_round.sort(key=lambda x: x["cumulative_points"], reverse=True)
        for i, entry in enumerate(this_round, 1):
            entry["championship_position"] = i

    return sorted(progression, key=lambda x: (x["round"], x["championship_position"]))


def compute_constructor_championship(race_results: list, sprint_results: list) -> list:
    """Compute cumulative constructor championship points per round."""
    all_rounds = sorted({r["round"] for r in race_results})

    race_pts: dict[int, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in race_results:
        pts = r.get("points") or 0
        race_pts[r["round"]][r["team"]] += pts

    sprint_pts: dict[int, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for s in sprint_results:
        pts = s.get("sprint_points") or 0
        sprint_pts[s["round"]][s["team"]] += pts

    all_teams = list({r["team"] for r in race_results})
    cumulative: dict[str, float] = defaultdict(float)
    progression = []

    for rnd in all_rounds:
        for team in all_teams:
            rpts = race_pts[rnd].get(team, 0)
            spts = sprint_pts[rnd].get(team, 0)
            total_this = rpts + spts
            cumulative[team] += total_this

            progression.append({
                "round": rnd,
                "team": team,
                "points_this_round": round(total_this, 1),
                "cumulative_points": round(cumulative[team], 1),
            })

        # Assign positions
        this_round = [p for p in progression if p["round"] == rnd]
        this_round.sort(key=lambda x: x["cumulative_points"], reverse=True)
        for i, entry in enumerate(this_round, 1):
            entry["championship_position"] = i

    return sorted(progression, key=lambda x: (x["round"], x["championship_position"]))


# ── Head-to-head teammate comparison ────────────────────────────────────────

def compute_head_to_head(race_results: list, qualifying_results: list) -> list:
    """Compute teammate H2H stats, handling mid-season driver swaps."""
    # Build per-race {team: [drivers]}
    team_drivers_per_race: dict[int, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for r in race_results:
        team_drivers_per_race[r["round"]][r["team"]].append(r["driver"])

    # Collect all teams
    all_teams = list({r["team"] for r in race_results})

    output = []
    for team in sorted(all_teams):
        # Find pairs that raced together
        pair_stats: dict[tuple, dict] = {}

        for rnd in sorted(team_drivers_per_race.keys()):
            drivers = team_drivers_per_race[rnd].get(team, [])
            if len(drivers) < 2:
                continue
            drivers = sorted(drivers)
            pair = tuple(drivers[:2])  # canonical pair

            if pair not in pair_stats:
                pair_stats[pair] = {
                    "quali_h2h": defaultdict(int),
                    "race_h2h": defaultdict(int),
                    "quali_gaps": [],
                    "total_points": defaultdict(float),
                }

            ps = pair_stats[pair]
            drv_a, drv_b = pair

            # Race H2H
            pos_a = next((r["position"] for r in race_results if r["round"] == rnd and r["driver"] == drv_a), None)
            pos_b = next((r["position"] for r in race_results if r["round"] == rnd and r["driver"] == drv_b), None)
            if pos_a is not None and pos_b is not None:
                try:
                    if int(pos_a) < int(pos_b):
                        ps["race_h2h"][drv_a] += 1
                    else:
                        ps["race_h2h"][drv_b] += 1
                except (TypeError, ValueError):
                    pass

            # Points
            for r in race_results:
                if r["round"] == rnd and r["driver"] in pair:
                    ps["total_points"][r["driver"]] += r.get("points") or 0

            # Qualifying H2H
            q_a = next((q["position"] for q in qualifying_results if q["round"] == rnd and q["driver"] == drv_a), None)
            q_b = next((q["position"] for q in qualifying_results if q["round"] == rnd and q["driver"] == drv_b), None)
            if q_a is not None and q_b is not None:
                try:
                    if int(q_a) < int(q_b):
                        ps["quali_h2h"][drv_a] += 1
                    else:
                        ps["quali_h2h"][drv_b] += 1
                except (TypeError, ValueError):
                    pass

            # Quali time gap
            qt_a = next((q["q3_sec"] or q["q2_sec"] or q["q1_sec"] for q in qualifying_results if q["round"] == rnd and q["driver"] == drv_a), None)
            qt_b = next((q["q3_sec"] or q["q2_sec"] or q["q1_sec"] for q in qualifying_results if q["round"] == rnd and q["driver"] == drv_b), None)
            if qt_a is not None and qt_b is not None:
                ps["quali_gaps"].append(abs(qt_a - qt_b))

        for pair, ps in pair_stats.items():
            drv_a, drv_b = pair
            avg_gap = round(float(np.mean(ps["quali_gaps"])), 3) if ps["quali_gaps"] else None
            output.append({
                "team": team,
                "driver_a": drv_a,
                "driver_b": drv_b,
                "qualifying_h2h": dict(ps["quali_h2h"]),
                "race_h2h": dict(ps["race_h2h"]),
                "avg_quali_gap_sec": avg_gap,
                "total_points": {k: round(v, 1) for k, v in ps["total_points"].items()},
            })

    return output


# ── Race position timeline ───────────────────────────────────────────────────

def compute_race_positions(all_laps: list) -> list:
    """
    Extract lap-by-lap race positions for the position timeline chart.
    Filters to only laps where position is known and excludes pit laps.
    """
    return [
        {
            "round": lap["round"],
            "driver": lap["driver"],
            "lap_number": lap["lap_number"],
            "position": lap["position"],
        }
        for lap in all_laps
        if lap.get("position") is not None
        and lap.get("lap_number") is not None
        and not lap.get("is_pit_in_lap")
        and not lap.get("is_pit_out_lap")
    ]


# ── Driver metadata ──────────────────────────────────────────────────────────

def build_driver_metadata(race_results: list) -> list:
    """Build static driver info from extracted race data."""
    seen: dict[str, dict] = {}
    for r in race_results:
        drv = r["driver"]
        if drv not in seen:
            seen[drv] = {
                "code": drv,
                "full_name": r["driver_name"],
                "team": r["team"],
            }

    # Try to enrich with colors from FastF1 plotting
    try:
        import fastf1.plotting as ff1plt
        # v3.4+ API
        for drv, info in seen.items():
            try:
                color = ff1plt.get_driver_color(drv, session=None)
                info["team_color"] = color
            except Exception:
                pass
    except Exception:
        pass

    return sorted(seen.values(), key=lambda x: x["code"])


# ── Retry helper ─────────────────────────────────────────────────────────────

def load_session_with_retry(year, round_num, session_type, max_retries=4, base_delay=15, **load_kwargs):
    """Load a FastF1 session with exponential backoff on failure."""
    last_exc: Exception = RuntimeError("No attempts made")
    for attempt in range(max_retries):
        try:
            session = fastf1.get_session(year, round_num, session_type)
            session.load(**load_kwargs)
            return session
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                wait = base_delay * (2 ** attempt)
                print(f"    ↺ Retry {attempt + 1}/{max_retries - 1} in {wait}s ({exc})")
                time.sleep(wait)
    raise last_exc


# ── Existing output loader (for resume) ──────────────────────────────────────

def load_existing_output() -> tuple[list, list, list, list, list, list, list]:
    """Load previously written JSON files so we can append to them on resume."""
    def _load(name):
        p = OUTPUT_DIR / name
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                return []
        return []

    return (
        _load("races.json"),
        _load("race_results.json"),
        _load("qualifying_results.json"),
        _load("sprint_results.json"),
        _load("sprint_qualifying_results.json"),
        _load("lap_times.json"),
        _load("pit_stops.json"),
    )
    # Note: race_positions.json is always recomputed from all_laps, not loaded


# ── Main extraction loop ─────────────────────────────────────────────────────

def main():
    # CLI args
    force = "--force" in sys.argv
    only_rounds: set[int] = set()
    if "--rounds" in sys.argv:
        idx = sys.argv.index("--rounds")
        for token in sys.argv[idx + 1:]:
            if token.startswith("--"):
                break
            try:
                only_rounds.add(int(token))
            except ValueError:
                pass

    print("Loading 2025 F1 season schedule...")
    try:
        schedule = fastf1.get_event_schedule(2025, include_testing=False)
    except Exception as e:
        print(f"ERROR: Could not load schedule: {e}")
        return

    total_rounds = len(schedule)
    print(f"Found {total_rounds} race weekends.")

    # Resume: load existing data
    if not force and not only_rounds:
        (
            all_race_metadata, all_race_results, all_qualifying,
            all_sprint, all_sprint_qualifying, all_laps, all_pits,
        ) = load_existing_output()
        extracted_rounds = {r["round"] for r in all_race_results}
        if extracted_rounds:
            print(f"Resuming — {len(extracted_rounds)} rounds already extracted: {sorted(extracted_rounds)}")
    elif only_rounds:
        # Load existing data, strip the rounds we're re-fetching, then re-add
        (
            all_race_metadata, all_race_results, all_qualifying,
            all_sprint, all_sprint_qualifying, all_laps, all_pits,
        ) = load_existing_output()
        all_race_metadata = [r for r in all_race_metadata if r["round"] not in only_rounds]
        all_race_results = [r for r in all_race_results if r["round"] not in only_rounds]
        all_qualifying = [r for r in all_qualifying if r["round"] not in only_rounds]
        all_sprint = [r for r in all_sprint if r["round"] not in only_rounds]
        all_sprint_qualifying = [r for r in all_sprint_qualifying if r["round"] not in only_rounds]
        all_laps = [r for r in all_laps if r["round"] not in only_rounds]
        all_pits = [r for r in all_pits if r["round"] not in only_rounds]
        extracted_rounds: set[int] = set()
        print(f"Re-extracting rounds: {sorted(only_rounds)}")
    else:
        all_race_metadata = []
        all_race_results = []
        all_qualifying = []
        all_sprint = []
        all_sprint_qualifying = []
        all_laps = []
        all_pits = []
        extracted_rounds = set()

    print()

    rounds_attempted = 0
    for _, event in schedule.iterrows():
        round_num = int(event["RoundNumber"])

        # Skip if already extracted (resume mode)
        if round_num in extracted_rounds:
            continue
        if only_rounds and round_num not in only_rounds:
            continue

        gp_name = str(event.get("EventName", f"Round {round_num}"))
        country = str(event.get("Country", ""))
        circuit = str(event.get("Location", ""))
        event_date = str(event.get("EventDate", ""))[:10]
        sprint_weekend = is_sprint_weekend(event)

        print(f"[{round_num}/{total_rounds}] Loading {gp_name}...")

        race_meta = {
            "round": round_num,
            "name": gp_name,
            "country": country,
            "circuit": circuit,
            "date": event_date,
            "is_sprint_weekend": sprint_weekend,
            "total_laps": None,
            "weather": None,
        }

        # ── Race ──────────────────────────────────────────────────────────────
        try:
            session = load_session_with_retry(
                2025, round_num, "R",
                telemetry=False, laps=True, weather=True,
            )
            r_results, r_laps, r_pits, weather = extract_race(session, round_num)
            all_race_results.extend(r_results)
            all_laps.extend(r_laps)
            all_pits.extend(r_pits)
            race_meta["weather"] = weather
            if r_laps:
                race_meta["total_laps"] = max((l["lap_number"] or 0) for l in r_laps)
        except Exception as e:
            print(f"  ✗ Race: FAILED after retries — {e}")

        # ── Qualifying ────────────────────────────────────────────────────────
        try:
            q_session = load_session_with_retry(
                2025, round_num, "Q",
                telemetry=False, laps=True, weather=False,
            )
            q_results = extract_qualifying(q_session, round_num)
            all_qualifying.extend(q_results)
        except Exception as e:
            print(f"  ✗ Qualifying: FAILED after retries — {e}")

        # ── Sprint ────────────────────────────────────────────────────────────
        if sprint_weekend:
            try:
                s_session = load_session_with_retry(
                    2025, round_num, "S",
                    telemetry=False, laps=True, weather=False,
                )
                s_results = extract_sprint(s_session, round_num)
                all_sprint.extend(s_results)
            except Exception as e:
                print(f"  ✗ Sprint: FAILED after retries — {e}")

            try:
                sq_session = load_session_with_retry(
                    2025, round_num, "SQ",
                    telemetry=False, laps=True, weather=False,
                )
                sq_results = extract_sprint_qualifying(sq_session, round_num)
                all_sprint_qualifying.extend(sq_results)
            except Exception as e:
                print(f"  ✗ Sprint Qualifying: FAILED after retries — {e}")
        else:
            print("  ✗ Sprint: N/A (not a sprint weekend)")

        all_race_metadata.append(race_meta)
        rounds_attempted += 1
        print()

        # Polite delay to avoid hitting Jolpica/Ergast 500 req/h rate limit
        # Only sleep between rounds (not after the last one)
        time.sleep(3)

    # Sort all lists by round before recomputing derived datasets
    all_race_metadata.sort(key=lambda x: x["round"])
    all_race_results.sort(key=lambda x: (x["round"], x.get("position") or 999))
    all_qualifying.sort(key=lambda x: (x["round"], x.get("position") or 999))
    all_sprint.sort(key=lambda x: (x["round"], x.get("sprint_position") or 999))
    all_sprint_qualifying.sort(key=lambda x: (x["round"], x.get("position") or 999))
    all_laps.sort(key=lambda x: (x["round"], x["driver"], x.get("lap_number") or 0))
    all_pits.sort(key=lambda x: (x["round"], x["driver"], x.get("stop_number") or 0))

    # ── Derived datasets ──────────────────────────────────────────────────────
    print("Computing derived datasets...")

    lap_summary = compute_lap_summary(all_laps)
    driver_champ = compute_driver_championship(all_race_results, all_sprint)
    constructor_champ = compute_constructor_championship(all_race_results, all_sprint)
    h2h = compute_head_to_head(all_race_results, all_qualifying)
    driver_meta = build_driver_metadata(all_race_results)
    race_positions = compute_race_positions(all_laps)

    # ── Export ────────────────────────────────────────────────────────────────
    print("\nExporting JSON files...")
    write_json(OUTPUT_DIR / "races.json", all_race_metadata)
    write_json(OUTPUT_DIR / "race_results.json", all_race_results)
    write_json(OUTPUT_DIR / "qualifying_results.json", all_qualifying)
    write_json(OUTPUT_DIR / "sprint_results.json", all_sprint)
    write_json(OUTPUT_DIR / "sprint_qualifying_results.json", all_sprint_qualifying)
    write_json(OUTPUT_DIR / "lap_times.json", all_laps)
    write_json(OUTPUT_DIR / "lap_times_summary.json", lap_summary)
    write_json(OUTPUT_DIR / "championship_progression.json", driver_champ)
    write_json(OUTPUT_DIR / "constructor_championship.json", constructor_champ)
    write_json(OUTPUT_DIR / "pit_stops.json", all_pits)
    write_json(OUTPUT_DIR / "driver_metadata.json", driver_meta)
    write_json(OUTPUT_DIR / "head_to_head.json", h2h)
    write_json(OUTPUT_DIR / "race_positions.json", race_positions)

    # ── Validation ────────────────────────────────────────────────────────────
    print("\n── Validation ──────────────────────────────────────────────────────")

    # NaN check (write_json already hard-fails on NaN, but double-check)
    nan_found = False
    for fname in OUTPUT_DIR.glob("*.json"):
        content = fname.read_text(encoding="utf-8")
        if "NaN" in content or '"nan"' in content.lower():
            print(f"  ⚠ NaN strings found in {fname.name}")
            nan_found = True
    if not nan_found:
        print("  ✓ No NaN strings in any JSON file")

    # Negative lap times
    neg_laps = [l for l in all_laps if l.get("lap_time_sec") is not None and l["lap_time_sec"] < 0]
    if neg_laps:
        print(f"  ⚠ {len(neg_laps)} negative lap times found")
    else:
        print("  ✓ All lap times are positive or null")

    # Points check against known 2025 final standings
    rounds_with_results = {r["round"] for r in all_race_results}
    all_24_present = len(rounds_with_results) == 24
    final_round = max(rounds_with_results, default=0)
    final_standings = {
        e["driver"]: e["cumulative_points"]
        for e in driver_champ
        if e["round"] == final_round
    }
    if all_24_present:
        for drv, expected in [("NOR", 423), ("VER", 421), ("PIA", 410)]:
            actual = final_standings.get(drv)
            status = "✓" if actual == expected else f"⚠ expected {expected}"
            print(f"  {status} {drv}: {actual} pts")
    else:
        missing = sorted(set(range(1, 25)) - rounds_with_results)
        print(f"  ⚠ Points check skipped — missing rounds: {missing}")
        for drv in ["NOR", "VER", "PIA"]:
            print(f"    {drv}: {final_standings.get(drv)} pts (through rnd {final_round})")

    # Summary stats
    print(f"\n── Summary ─────────────────────────────────────────────────────────")
    rounds_with_data = sorted(rounds_with_results)
    missing_rounds = sorted(set(range(1, 25)) - rounds_with_results)
    print(f"  Rounds extracted: {len(rounds_with_data)}/24")
    if missing_rounds:
        print(f"  Missing rounds:   {missing_rounds}  ← re-run: --rounds {' '.join(map(str, missing_rounds))}")
    print(f"  Race results:     {len(all_race_results)} entries")
    print(f"  Qualifying:       {len(all_qualifying)} entries")
    print(f"  Sprint results:   {len(all_sprint)} entries")
    print(f"  Total laps:       {len(all_laps):,}")
    print(f"  Total pit stops:  {len(all_pits):,}")
    total_size = sum(f.stat().st_size for f in OUTPUT_DIR.glob("*.json"))
    print(f"  Output size:     {total_size / 1024 / 1024:.1f} MB")
    print(f"\nDone! Exported 12 JSON files to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
