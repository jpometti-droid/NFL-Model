# Architecture

The notebook is the canonical model. The website is a static viewer for validated notebook exports, not a competing prediction engine.

## Automated weekly flow

1. GitHub Actions starts the workflow each Wednesday at 14:00 UTC, or through manual workflow dispatch.
2. An ESPN preflight checks whether the upcoming Sunday has a confirmed regular-season slate. During the offseason it skips the run and leaves the latest data untouched.
3. The workflow executes the canonical notebook in Python 3.11. The notebook fetches TeamRankings statistics, builds rankings and matchup picks, adds optional tempo/drive-efficiency diagnostics, and attempts current DraftKings moneyline enrichment.
4. The export cell writes five CSVs and a `run_manifest.json` into a temporary staging directory.
5. The runner validates 32 unique ranking rows, 32 tempo-profile rows, 1–16 weekly picks, the exact ESPN slate size, and one tempo matchup row per pick. Only after validation does it replace `data/current/` and archive a snapshot under `data/archive/{season}/week-{week}/`.
6. The workflow commits the published files and deploys the static site. The dashboard fetches the latest files from `data/current/` automatically on page load.

A failed preflight request, notebook execution, or validation does not overwrite the last successful snapshot. Empty current moneylines are valid and display as N/A; they do not invalidate the model run.

## Home-field adjustment

The notebook reads `NFL_MODEL_HOME_FIELD_ADVANTAGE`, defaulting to 1.5 points. The website slider supports 0.0–5.0 points in 0.5-point steps. This adjustment is added to the home team's power score before the signed matchup margin, selected winner, and confidence indicator are calculated. It does not change team power rankings. The workflow's manual `home_field_advantage` input passes the selected value into the notebook; the export manifest records the value used so the published result is auditable.

The static site cannot securely start a GitHub Actions run directly because doing so would require a write credential in the public browser. The **Run now** control instead saves the value locally, copies it, and opens the authenticated GitHub Actions run page. The user pastes the copied value into the workflow input and starts the run. No GitHub token is embedded in the site.

## Website behavior

GitHub Pages serves `index.html` and the latest static data files. The browser loads `run_manifest.json`, `power_rankings.csv`, `weekly_picks.csv`, `current_moneylines.csv`, `team_tempo_efficiency.csv`, and `matchup_tempo_efficiency.csv` from `data/current/`. Cache-busting query parameters and `cache: no-store` prevent the page from deliberately reusing an older browser copy. Manual CSV import remains available as a fallback. The browser does not calculate picks or invent rows.

## Tempo and efficiency diagnostics

Tempo/efficiency features include time-of-possession share, seconds per play, plays and drives per game, plays per drive, and points per drive (direct when available; otherwise a labeled points/game ÷ drives/game proxy). Optional stats fail open to N/A and never invalidate the core 32-team model. The tempo × efficiency matchup table is descriptive; it does not override the predicted winner until historical game-level validation establishes an improvement.

## Deployment

The deployment path uses GitHub Actions and GitHub Pages only. No AWS resources, AWS credentials, S3 bucket, or CloudFront distribution are part of this repository's deployment path.
