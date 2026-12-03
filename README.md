# NFL Confidence Pool Model

A lightweight dashboard for the canonical NFL confidence-pool notebook. The notebook remains the source of truth for model statistics, power scores, matchup predictions, confidence-pool points, current DraftKings matchup moneylines, and tempo/drive-efficiency diagnostics.

## Start here

1. Open **[the dashboard](https://jpometti-droid.github.io/NFL-Model/)** after GitHub Pages is enabled with **Settings → Pages → Source: GitHub Actions**.
2. The site automatically reads the latest validated files from `data/current/`; visitors do not need to run Jupyter or upload CSVs.
3. The model workflow runs every Wednesday at 14:00 UTC during the NFL regular season. You can also start a run from the dashboard's **Run now** control, which opens GitHub Actions and copies the selected home-field adjustment for its manual input.
4. To run the notebook locally, open `notebooks/NFL_Confidence_Pool_Model_DraftKings_CurrentOdds_AutoWeek.ipynb` in Jupyter. Its export cell writes to `dashboard_exports/` by default. Manual CSV upload remains available as a dashboard fallback.

The scheduled workflow executes that same notebook, validates the generated CSVs, saves the latest set under `data/current/`, and keeps per-week copies under `data/archive/{season}/week-{week}/`. After a successful run it commits the outputs and deploys the refreshed static site. During the offseason, or when ESPN has no confirmed regular-season slate, the workflow skips publication and preserves the last valid data. A failed notebook run or validation also preserves the prior successful outputs.

## Dashboard controls

The dashboard lets each visitor choose a home-field adjustment from 0.0 to 5.0 points in 0.5-point steps. The adjustment is added to the home team's power score before matchup winners and confidence scores are calculated. The default remains 1.5 points.

**Save setting** stores the selection in that browser. **Run now** saves it, copies the value, and opens the GitHub Actions manual-run page. GitHub requires an authenticated user to start a workflow; paste the copied value into the `home_field_advantage` input before selecting **Run workflow**. The published site changes only after the run finishes successfully. The run manifest records the actual adjustment used, and the dashboard displays it beside the latest published data. This avoids exposing a GitHub token in the public website.

No API key is required by the current notebook odds integration. Current DraftKings matchup prices may be absent; absent odds are displayed as **N/A**. No historical odds are reconstructed.

## Repository map

| Path | Purpose |
|---|---|
| `notebooks/` | Canonical Jupyter model and dashboard export cell |
| `scripts/run_weekly_model.py` | ESPN preflight, notebook execution, export validation, and publication |
| `index.html` | Static dashboard that auto-loads published CSVs and supports manual imports |
| `data/current/` | Latest validated weekly data consumed by the dashboard |
| `data/archive/` | Historical output snapshots grouped by season and week |
| `docs/` | Data contract, architecture, and validation notes |
| `agents/` | Five scoped specialist task cards and coordination rules |
| `.github/workflows/` | GitHub Pages deployment and weekly model run/publication |

## Model flow

ESPN week/season detection → TeamRankings data (strict 32-team validation) → season-weighted stats → power rankings → optional tempo/drive-efficiency profile → live schedule and matchup predictions → current DraftKings matchup moneylines → validated CSV/manifest export → GitHub storage → website.

The market odds are display-only. Model confidence is a relative pool-ranking score, **not** a calibrated win probability. Tempo/efficiency matchup features are diagnostics until validated against historical game outcomes; they do not change the existing predicted winner.

## Development

The site is static and requires no backend, package manager, secrets, or odds API key. The weekly GitHub Actions workflow requires GitHub Pages to be enabled with **Source: GitHub Actions** and repository Actions to be enabled. See [the architecture](docs/architecture.md), [the data contract](docs/data-contract.md), and [agent task assignments](agents/README.md).

## Data and responsible use

- Team statistics remain sourced from TeamRankings as in the notebook.
- Schedules come from the notebook's documented live-source/fallback flow.
- ESPN's public odds feed is used for current DraftKings-listed prices; prices can be unavailable.
- Missing optional tempo metrics and odds remain N/A; they are not fabricated.
- Verify pool rules and manually confirm every entry before submitting.
