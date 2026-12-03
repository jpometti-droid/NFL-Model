# Coordination and acceptance gates

- Coordinator publishes one season/week and run timestamp for all lanes.
- Labeling normalizes using notebook TEAM_NAME_MAP; missing/duplicate teams stop model execution.
- Model lane preserves current weights, power formula, confidence scale and points unless a reviewed change is requested.
- Odds lane labels provider/source/time; absent or unparsable quote remains N/A; no historical reconstruction or silent bookmaker substitution.
- UI/QA lane checks data contract, table rendering, no sample predictions, browser-only import and documentation.
- Model/statistics and schedule validation are required. Odds enrichment may fail independently.
- Human checks pool rules and submits entries.

## Handoff report

Scope/files · Inputs/source · Outputs · Checks · Missing fields · Recipient · Human review