# Architecture

The notebook is the canonical model. The site is a local CSV viewer, not a competing prediction engine.

Flow: `date.today()` + ESPN week metadata → TeamRankings ingestion → team-label normalization and 32-team validation → weighted stats → power rankings → official schedule → matchup margin/confidence/points → current ESPN/DraftKings matchup-moneyline enrichment (optional) → optional TeamRankings tempo/drive-efficiency profile → matchup interaction diagnostics → CSV export → browser dashboard.

The browser never fetches odds, calculates picks, or invents rows. Imported CSV data stays in the current browser session. Missing prices render N/A. Model confidence is a relative pool score, not calibrated win probability.

GitHub Pages serves the root `index.html`; no build, backend, package manager or secrets are required.

## Optional AWS hosting

The dashboard can also be served from a private S3 bucket through CloudFront. See [the AWS deployment guide](../infra/aws/README.md). GitHub Actions assumes a narrowly scoped IAM role through GitHub OIDC; no AWS access keys are stored in the repository.


Tempo/efficiency features include time-of-possession share, seconds per play, plays and drives per game, plays per drive, and points per drive (direct when available; otherwise a labeled points/game ÷ drives/game proxy). Optional stats fail open to N/A and never invalidate the core 32-team model. The tempo × efficiency matchup table is descriptive; it does not override the predicted winner until historical game-level validation establishes an improvement.
