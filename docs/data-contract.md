# Dashboard CSV contract

Run notebook through the Dashboard Export cell and import files in `dashboard_exports/`.

| File | Source dataframe | Fields displayed |
|---|---|---|
| power_rankings.csv | RANKINGS_DF | rank, team, power, pass_net, rush_net |
| weekly_picks.csv | PICKS_DF | season, week, away_team, home_team, pick, margin, confidence, points |
| current_moneylines.csv | DK_ODDS_DF | matchup, away/home moneyline |

The UI accepts common aliases. It preserves the CSV values and displays N/A for absent matchup moneylines.

| team_tempo_efficiency.csv | TEMPO_EFFICIENCY_DF | possession %, seconds/play, plays/drive, estimated points/drive, tempo-efficiency archetype |
| matchup_tempo_efficiency.csv | MATCHUP_TEMPO_DF | style clash, expected drives, descriptive drive-points proxy, efficiency differential |

Tempo measures are optional current-season TeamRankings inputs; unavailable fields remain blank. `points_per_drive_est` is a proxy when the source's direct points-per-drive column is unavailable. Matchup drive-points are diagnostics, not calibrated totals or winner probabilities.

Before pool entry: confirm 32 ranked teams, correct week's schedule, unique points according to pool rules, proper odds side/timestamp, and manually review every pick.