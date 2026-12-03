# Dashboard CSV contract

## Files and locations

The notebook export cell writes files into `dashboard_exports/` for a manual local run. The scheduled GitHub Actions workflow sets `NFL_MODEL_EXPORT_DIR` to a temporary staging location, validates the exports, and publishes the same files to `data/current/`. It also copies each successful run into `data/archive/{season}/week-{week}/`.

| File | Source dataframe | Main fields / dashboard use |
|---|---|---|
| `power_rankings.csv` | `RANKINGS_DF` | 32 teams; rank, power score, offense/defense PPG, pass/rush yards per game and play percentages, yards allowed, and net pass/rush yards |
| `weekly_picks.csv` | `PICKS_DF` | season, week, home/away team, predicted winner, margin, confidence score and pool points |
| `current_moneylines.csv` | `DK_ODDS_DF` | current DraftKings home/away moneylines and source timestamps; may contain zero rows |
| `run_manifest.json` | notebook run metadata | generation timestamp, season/week, home-field adjustment, source labels, confidence notes and file row counts/hashes |

The dashboard fetches these six files from `data/current/` when the page opens. It displays the season/week, export timestamp, and home-field adjustment from the run manifest. The file-upload control is retained as a manual fallback.

In the Power Rankings table, Power Score is shown to two decimal places. Points per game, passing/rushing yards per game, yards allowed, and net pass/rush yards are rounded to one decimal place; pass/rush play percentages are shown to one decimal place with a percent sign.

In the Weekly Picks table, assigned **Confidence Points** remain the pool ranking (16 down to the number required for that week's slate); they are not converted into a percentage or treated as independent probability evidence because they are assigned from the model's margin/confidence ranking. **Model Win Prob. (Est.)** is a transparent, preliminary margin-based estimate: `P = 100 / (1 + exp(-abs(margin) / 7.5))`. The absolute predicted margin is used so an away-team favorite with a negative signed margin receives the same favored-team estimate as a home-team favorite with an equal positive margin. The scale factor 7.5 is a heuristic and has not yet been fitted or calibrated against historical outcomes; label it as an estimate, not a validated forecast. The dashboard also displays the approximate probability that all listed model picks win, calculated as the product of the individual estimated probabilities, assuming game outcomes are independent. **DK Implied Prob. (No-Vig)** converts both DraftKings American moneylines to implied probabilities, then divides the selected team's raw implied probability by the sum for both teams to remove the bookmaker margin. The selected team's original American moneyline remains displayed. The final **My Win% − DK Win% (PP)** column subtracts the selected team's no-vig DraftKings implied probability from the model's estimated win probability. It is a percentage-point difference: positive means the model is more bullish than the market, while negative means the market is more bullish. Missing odds or an unmatched selected side display as N/A.

## Home-field adjustment

The workflow accepts `home_field_advantage` as a manual-run input, from 0.0 to 5.0 points. It is passed to the notebook as `NFL_MODEL_HOME_FIELD_ADVANTAGE` and recorded in the manifest. The website's slider saves the chosen value in browser storage. Its **Run now** button copies the value and opens the GitHub Actions manual-run page; an authenticated user must paste the value into the workflow input and start the run. The latest published model changes only after a successful run.

## Validation and missing values

The workflow requires 32 unique teams in power rankings and 1–16 weekly picks matching the ESPN preflight slate. Required columns must be present. Confidence-pool points start at 16 and descend by one in descending confidence-score order: a 16-game slate receives 16–1, while a 14-game slate receives 16–3. The dashboard displays the 16-point pick first. The workflow rejects missing, duplicated, misordered, or incorrectly ranged pool-point assignments. The prior published data is left in place if notebook execution or validation fails. During the offseason, the workflow skips the run if ESPN does not confirm an upcoming regular-season slate.

The dashboard publishes the core power rankings, weekly picks, and current moneylines. Offensive/defensive points per game and confidence-pool points remain part of the core model. Missing matchup moneylines are valid and remain N/A.

Before pool entry, confirm the season/week, 32 ranked teams, correct schedule, unique confidence-point assignments, odds source/timestamp, and manually review every pick.
