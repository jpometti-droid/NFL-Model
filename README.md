# NFL Confidence Pool Model

A lightweight dashboard for the existing NFL confidence-pool notebook. The notebook remains the source of truth for model statistics, power scores, matchup predictions, confidence-pool points, and current DraftKings matchup moneylines. The website visualizes exports; it does not replace, silently recalculate, or fabricate model outputs. The notebook also includes optional tempo/drive-efficiency profiles and matchup interaction diagnostics.

## Start here

1. Open **[the dashboard](https://jpometti-droid.github.io/NFL-Model/)** after GitHub Pages is enabled.
2. Run `notebooks/NFL_Confidence_Pool_Model_DraftKings_CurrentOdds_AutoWeek.ipynb` from top to bottom in Jupyter.
3. Use the notebook's **Dashboard Export** cell to create the CSVs listed in [the data contract](docs/data-contract.md).
4. In the dashboard, choose **Import model CSVs** and upload the exported files. Uploaded data stays in the browser session; it is not sent to a server.

No API key is required by the current notebook odds integration. The notebook obtains the upcoming week from `date.today()` and ESPN scoreboard metadata. Current prices may be absent; absent odds are displayed as **N/A**. No historical odds are reconstructed.

## Repository map

| Path | Purpose |
|---|---|
| `notebooks/` | Current Jupyter model, including a small export cell for the website |
| `index.html` | Static, dependency-free dashboard (HTML, CSS, JavaScript) |
| `docs/` | Data contract, model flow, agent workstream definitions, validation |
| `agents/` | Five scoped specialist task cards and shared coordination rules |
| `.github/workflows/` | GitHub Pages deployment and model automation |
| `data/` | Published weekly model outputs consumed by the website |

## Model flow

`date.today()` → ESPN week/season detection → TeamRankings data (strict 32-team validation) → season-weighted stats → power rankings → optional tempo/drive-efficiency profile → schedule and matchup predictions → current DraftKings matchup moneylines → CSV export → website.

The market odds are display-only. Model confidence is a relative pool-ranking score, **not** a calibrated win probability. Tempo/efficiency matchup features are diagnostics until validated against historical game outcomes.

## Development

This is a static GitHub Pages site. No build step, package manager, backend, secrets, or API key is required. See [the architecture](docs/architecture.md) and [agent task assignments](agents/README.md).

## Data and responsible use

- Team statistics remain sourced from TeamRankings as in the notebook.
- Schedules come from the notebook's documented source/fallback flow.
- ESPN's public odds feed is used for current DraftKings-listed prices; prices can be unavailable.
- Do not treat sample/demo display values as real predictions.
- Verify pool rules and manually confirm your entries before submitting.
