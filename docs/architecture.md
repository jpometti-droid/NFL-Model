# Architecture

The notebook is the canonical model. The site is a static viewer for the published model outputs, not a competing prediction engine.

Flow: `date.today()` + ESPN week metadata → TeamRankings ingestion → team-label normalization and 32-team validation → weighted stats → power rankings → optional TeamRankings tempo/drive-efficiency profile → official schedule → matchup margin/confidence/points → current ESPN/DraftKings matchup-moneyline enrichment (optional) → CSV publication → browser dashboard.

The browser does not calculate picks or invent rows. It reads the published CSVs from `data/current/`; missing prices and optional metrics remain N/A. Model confidence is a relative pool score, not calibrated win probability.

GitHub Pages serves the static `index.html` and published CSV files. GitHub Actions runs the notebook on a weekly schedule and updates the published data when the run passes validation.

## Tempo and efficiency diagnostics

Tempo/efficiency features include time-of-possession share, seconds per play, plays and drives per game, plays per drive, and points per drive (direct when available; otherwise a labeled points/game ÷ drives/game proxy). Optional stats fail open to N/A and never invalidate the core 32-team model. The tempo × efficiency matchup table is descriptive; it does not override the predicted winner until historical game-level validation establishes an improvement.
