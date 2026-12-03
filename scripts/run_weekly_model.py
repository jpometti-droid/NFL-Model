#!/usr/bin/env python3
"""Execute the canonical NFL notebook and publish validated dashboard exports."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "NFL_Confidence_Pool_Model_DraftKings_CurrentOdds_AutoWeek.ipynb"
DATA_ROOT = ROOT / "data"
ESPN_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"


def set_github_output(name: str, value: str) -> None:
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")


def upcoming_sunday(today: date) -> date:
    return today + timedelta(days=(6 - today.weekday()) % 7)


def detect_active_regular_season_week() -> dict | None:
    """Use ESPN to verify that the upcoming Sunday has a regular-season slate."""
    sunday = upcoming_sunday(date.today())
    guessed_season = sunday.year - 1 if sunday.month <= 2 else sunday.year
    url = f"{ESPN_SCOREBOARD}?dates={sunday:%Y%m%d}&seasontype=2"
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 NFL-Model-GitHub-Actions"},
    )
    try:
        with urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"ESPN preflight could not verify the upcoming NFL slate: {exc}") from exc

    week_value = (payload.get("week") or {}).get("number")
    season_value = (payload.get("season") or {}).get("year", guessed_season)
    events = payload.get("events") or []
    if week_value is None or not 1 <= int(week_value) <= 18 or not events:
        print(
            f"::notice::No confirmed NFL regular-season slate for {sunday}. "
            "Skipping this scheduled run and preserving the last published data."
        )
        set_github_output("published", "false")
        return None
    if len(events) > 16:
        raise RuntimeError(f"ESPN preflight returned an unexpected {len(events)} games for one NFL week.")
    return {
        "season": int(season_value),
        "week": int(week_value),
        "sunday": sunday.isoformat(),
        "event_count": len(events),
    }


def read_csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.exists():
        raise RuntimeError(f"Expected notebook export is missing: {path.name}")
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames or [], list(reader)


def validate_exports(export_dir: Path, expected: dict, expected_hfa: float) -> dict:
    required_files = [
        "power_rankings.csv",
        "weekly_picks.csv",
        "current_moneylines.csv",
        "run_manifest.json",
    ]
    for filename in required_files:
        if not (export_dir / filename).is_file():
            raise RuntimeError(f"Notebook did not create required output: {filename}")

    rank_headers, rankings = read_csv_rows(export_dir / "power_rankings.csv")
    pick_headers, picks = read_csv_rows(export_dir / "weekly_picks.csv")
    _, moneylines = read_csv_rows(export_dir / "current_moneylines.csv")

    def require_fields(headers: list[str], fields: set[str], filename: str) -> None:
        missing = fields - set(headers)
        if missing:
            raise RuntimeError(f"{filename} is missing expected columns: {sorted(missing)}")

    require_fields(rank_headers, {"team", "rank", "power_score"}, "power_rankings.csv")
    require_fields(
        pick_headers,
        {"home_team", "away_team", "predicted_winner", "confidence_score", "confidence_points"},
        "weekly_picks.csv",
    )

    team_names = [row["team"] for row in rankings]
    if len(rankings) != 32 or len(set(team_names)) != 32:
        raise RuntimeError(f"Power rankings must contain 32 unique teams; found {len(set(team_names))} in {len(rankings)} rows.")
    if not 1 <= len(picks) <= 16:
        raise RuntimeError(f"Weekly picks must contain 1–16 games; found {len(picks)}.")
    if any(not row.get("predicted_winner") for row in picks):
        raise RuntimeError("One or more weekly picks is missing its predicted winner.")
    if any(not row.get("confidence_points") for row in picks):
        raise RuntimeError("One or more weekly picks is missing its pool-points assignment.")

    try:
        assigned_points = [float(row["confidence_points"]) for row in picks]
        confidence_scores = [float(row["confidence_score"]) for row in picks]
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Weekly picks contain invalid confidence scores or pool points.") from exc

    if any(not math.isfinite(value) or not value.is_integer() for value in assigned_points):
        raise RuntimeError("Confidence-pool points must be finite whole numbers.")
    if any(not math.isfinite(value) for value in confidence_scores):
        raise RuntimeError("Weekly confidence scores must be finite numbers.")

    expected_points = list(range(16, 16 - len(picks), -1))
    actual_points = [int(value) for value in assigned_points]
    if actual_points != expected_points:
        raise RuntimeError(
            "Confidence points must descend from 16 in confidence order; "
            f"expected {expected_points}, found {actual_points}."
        )
    if confidence_scores != sorted(confidence_scores, reverse=True):
        raise RuntimeError(
            "Weekly picks must be ordered from highest to lowest confidence_score "
            "so the 16-point assignment belongs to the most confident pick."
        )

    with (export_dir / "run_manifest.json").open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if int(manifest.get("season", -1)) != expected["season"] or int(manifest.get("week", -1)) != expected["week"]:
        raise RuntimeError("Notebook season/week does not match the ESPN preflight slate.")
    actual_hfa = float(manifest.get("home_field_advantage", math.nan))
    if not math.isfinite(actual_hfa) or not math.isclose(actual_hfa, expected_hfa, abs_tol=1e-9):
        raise RuntimeError(f"Notebook exported HFA {actual_hfa}, but workflow requested {expected_hfa}.")

    file_info = {}
    for filename in required_files[:-1]:
        content = (export_dir / filename).read_bytes()
        _, rows = read_csv_rows(export_dir / filename)
        file_info[filename] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    manifest["files"] = file_info
    manifest["preflight_slate_date"] = expected["sunday"]
    manifest["preflight_game_count"] = expected["event_count"]
    manifest["publication"] = {
        "latest_path": "data/current/",
        "archive_path": f"data/archive/{expected['season']}/week-{expected['week']:02d}/",
    }
    with (export_dir / "run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")

    print(
        f"Validated {len(rankings)} rankings, {len(picks)} picks, "
        f"{len(moneylines)} current moneyline rows; HFA={actual_hfa:.1f}."
    )
    return manifest


def atomic_replace_directory(staging: Path, destination: Path) -> None:
    backup = destination.with_name(destination.name + ".previous")
    if backup.exists():
        shutil.rmtree(backup)
    if destination.exists():
        os.replace(destination, backup)
    try:
        os.replace(staging, destination)
    except Exception:
        if backup.exists() and not destination.exists():
            os.replace(backup, destination)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def publish(export_dir: Path, manifest: dict) -> None:
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    season = int(manifest["season"])
    week = int(manifest["week"])

    current_stage = Path(tempfile.mkdtemp(prefix=".current-stage-", dir=DATA_ROOT))
    try:
        shutil.copytree(export_dir, current_stage, dirs_exist_ok=True)
        archive_parent = DATA_ROOT / "archive" / str(season)
        archive_parent.mkdir(parents=True, exist_ok=True)
        archive_stage = Path(tempfile.mkdtemp(prefix=".week-stage-", dir=archive_parent))
        try:
            shutil.copytree(export_dir, archive_stage, dirs_exist_ok=True)
            atomic_replace_directory(archive_stage, archive_parent / f"week-{week:02d}")
        finally:
            if archive_stage.exists():
                shutil.rmtree(archive_stage)
        atomic_replace_directory(current_stage, DATA_ROOT / "current")
    finally:
        if current_stage.exists():
            shutil.rmtree(current_stage)




def normalize_notebook_for_ci(source_path: Path, destination_path: Path) -> Path:
    """Repair obvious Markdown/code cell metadata mistakes and preflight Python cells."""
    import ast

    with source_path.open("r", encoding="utf-8") as handle:
        notebook = json.load(handle)

    seen_ids: set[str] = set()
    for index, cell in enumerate(notebook.get("cells", [])):
        cell_id = cell.get("id")
        if not cell_id or cell_id in seen_ids:
            cell["id"] = f"ci-cell-{index:03d}"
        seen_ids.add(cell["id"])

        if cell.get("cell_type") != "code":
            continue
        source = "".join(cell.get("source", []))
        lines = source.splitlines()
        first = next((line.strip() for line in lines if line.strip()), "")
        # A prior notebook edit accidentally stored a section heading + explanatory
        # paragraph as Python. Convert only this unmistakable Markdown shape.
        prose_after_heading = False
        if first.startswith("## "):
            for line in lines[1:]:
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                prose_after_heading = not any(
                    token in line for token in ("=", "(", ":", "import ", "def ", "class ")
                ) and not line.strip().startswith(("- ", "* ", "|"))
                break
        if prose_after_heading:
            cell["cell_type"] = "markdown"
            cell.pop("execution_count", None)
            cell.pop("outputs", None)
            continue
        try:
            ast.parse(source or "pass", filename=f"notebook cell {index}")
        except SyntaxError as exc:
            raise RuntimeError(
                f"Notebook code cell {index} is not valid Python (line {exc.lineno}: {exc.msg}). "
                "Fix its cell type or code before publishing."
            ) from exc

    # Catch missing or out-of-order notebook helpers before the expensive live-data run.
    definitions: dict[str, int] = {}
    first_calls: dict[str, int] = {}
    for index, cell in enumerate(notebook.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        tree = ast.parse("".join(cell.get("source", [])) or "pass")
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                definitions.setdefault(node.name, index)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
            ):
                first_calls.setdefault(node.func.id, index)

    required_helpers = {"build_weekly_picks_display", "save_moneyline_snapshot"}
    for helper_name in required_helpers:
        if helper_name not in definitions:
            raise RuntimeError(
                f"Notebook preflight: required helper {helper_name!r} is not defined in any code cell."
            )
        call_index = first_calls.get(helper_name)
        if call_index is not None and definitions[helper_name] >= call_index:
            raise RuntimeError(
                f"Notebook preflight: {helper_name!r} is called in cell {call_index} "
                f"before its definition in cell {definitions[helper_name]}."
            )

    required_globals = {"PICKS_FILE", "ODDS_FILE"}
    assigned_globals: dict[str, int] = {}
    for index, cell in enumerate(notebook.get("cells", [])):
        if cell.get("cell_type") != "code":
            continue
        tree = ast.parse("".join(cell.get("source", [])) or "pass")
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                assigned_globals.setdefault(node.id, index)
    for global_name in required_globals:
        if global_name not in assigned_globals:
            raise RuntimeError(
                f"Notebook preflight: required path variable {global_name!r} is not assigned in any code cell."
            )

    serialized = json.dumps(notebook, indent=1)
    # Write a real newline (not the literal characters backslash + n), then
    # immediately parse it again so corrupt temporary notebooks fail preflight.
    destination_path.write_text(serialized + "\n", encoding="utf-8")
    with destination_path.open("r", encoding="utf-8") as handle:
        json.load(handle)
    return destination_path


def main() -> int:
    if not NOTEBOOK.is_file():
        raise RuntimeError(f"Canonical notebook not found: {NOTEBOOK}")
    try:
        expected_hfa = float(os.environ.get("NFL_MODEL_HOME_FIELD_ADVANTAGE", "1.5"))
    except ValueError as exc:
        raise RuntimeError("NFL_MODEL_HOME_FIELD_ADVANTAGE must be a number from 0.0 to 5.0.") from exc
    if not math.isfinite(expected_hfa) or not 0.0 <= expected_hfa <= 5.0:
        raise RuntimeError("NFL_MODEL_HOME_FIELD_ADVANTAGE must be between 0.0 and 5.0.")

    expected = detect_active_regular_season_week()
    if expected is None:
        return 0

    with tempfile.TemporaryDirectory(prefix="nfl-model-run-") as temp_dir:
        temp_root = Path(temp_dir)
        exports_dir = temp_root / "exports"
        executed_dir = temp_root / "executed"
        exports_dir.mkdir()
        executed_dir.mkdir()

        env = os.environ.copy()
        env["NFL_MODEL_EXPORT_DIR"] = str(exports_dir.resolve())
        env["NFL_MODEL_HOME_FIELD_ADVANTAGE"] = str(expected_hfa)
        env["PYTHONUNBUFFERED"] = "1"
        env["MPLBACKEND"] = "Agg"

        executable_notebook = normalize_notebook_for_ci(NOTEBOOK, temp_root / "ci_normalized_notebook.ipynb")
        command = [
            sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook",
            "--execute", str(executable_notebook), "--output", "executed.ipynb",
            "--output-dir", str(executed_dir),
            "--ExecutePreprocessor.timeout=1200",
            "--ExecutePreprocessor.kernel_name=python3",
        ]
        print(f"Executing canonical notebook for {expected['season']} Week {expected['week']} with HFA={expected_hfa:.1f}…")
        subprocess.run(command, cwd=temp_root, env=env, check=True)

        manifest = validate_exports(exports_dir, expected, expected_hfa)
        publish(exports_dir, manifest)

    set_github_output("published", "true")
    set_github_output("season", str(expected["season"]))
    set_github_output("week", str(expected["week"]))
    set_github_output("home_field_advantage", f"{expected_hfa:.1f}")
    print(
        f"Published {expected['season']} Week {expected['week']} to data/current/ "
        f"and data/archive/{expected['season']}/week-{expected['week']:02d}/."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print(f"Notebook execution failed with exit code {exc.returncode}. Previous published data is preserved.")
        raise
    except Exception as exc:
        print(f"::error::{exc}")
        print("Publication stopped. Previous published data is preserved.")
        raise
