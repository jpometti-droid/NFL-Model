# Dashboard CSV contract

Run notebook through the Dashboard Export cell and import files in `dashboard_exports/`.

| File | Source dataframe | Fields displayed |
|---|---|---|
| power_rankings.csv | RANKINGS_DF | rank, team, power, pass_net, rush_net, Super Bowl odds |
| weekly_picks.csv | PICKS_DF | season, week, away_team, home_team, pick, margin, confidence, points |
| super_bowl_odds.csv | DK_SUPER_BOWL_ODDS_DF | team and available moneyline |
| current_moneylines.csv | DK_ODDS_DF | matchup, away/home moneyline |

The UI accepts common aliases. It preserves the CSV values and displays N/A for absent odds.

Before pool entry: confirm 32 ranked teams, correct week's schedule, unique points according to pool rules, proper odds side/timestamp, and manually review every pick.