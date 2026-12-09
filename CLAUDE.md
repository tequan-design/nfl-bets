# Fantasy Football Agent — "Too HOT 4 TV"

This repo is a fantasy football **monitoring and advice agent** for Quan, who owns the
team "Too HOT 4 TV" in two Yahoo leagues. Scheduled cloud sessions open this repo and
run one of the playbooks in `agent/playbooks/`. A person may also open a session and
just ask questions; the same rules apply.

## What every run does

1. Read `agent/leagues.md` (league IDs, team IDs, scoring quirks, roster rules).
2. Read the playbook named in the prompt (`agent/playbooks/<name>.md`) and follow it.
3. Pull **live** data. Never reuse rosters, scores or injury news from memory or from a
   previous run's notes.
4. Write results to the dashboard (`agent/dashboard.md` explains the data store).
5. **Text Quan** with `python3 scripts/text.py "<message>"`: one plain line, under 450
   characters, leading with the action and league (e.g. "SWAP (End Zone Bound): start Chase
   Brown over Ollie Gordon before 1pm"). Quan asked for texts; the app push is only a backup.
   Text only when there's something to do or know. The transaction monitor doesn't text
   "nothing happened". Quiet hours are 11pm–7:30am ET (held unless `--urgent`; use
   `--urgent` only for a lineup move that must happen before a kickoff inside that window).
   If the script prints a status other than "sent", say so on the first line of the summary.
6. End with a short plain-text summary (it also goes out as an app push). First line = the
   single most important thing. If nothing needs action, say so in one line.

## Data sources, in priority order

| Need | Source |
|---|---|
| Rosters, lineups, matchups, standings, free agents, transactions | **Flaim Fantasy** connector (`mcp__Flaim_Fantasy__*`), Yahoo, season 2026 |
| Player production & usage (PPG in each league's scoring, targets, carries, playoff schedule) | `python3 scripts/player_stats.py "Name" ...` (ESPN game logs) |
| Injury status, depth charts, role changes, beat-writer news | `WebSearch` + fetch NFL.com, Yahoo, CBS, Rotowire, Fantasy Life, ESPN pages directly |
| Expert start/sit and waiver articles | Same sites; see `agent/playbooks/research.md` |
| Game spreads/totals → implied team totals; player props | `python3 scripts/odds.py` (The Odds API; credentials are injected by the proxy) |
| Prediction-market signals and NFL player props | **Billy Bets** connector (optional; show its attribution and disclosure lines if used) |
| Texting Quan | `python3 scripts/text.py "message"` (Gmail script → his phone; config lives in the cloud environment) |

Flaim session context: call `get_user_session` once, then `get_league_info` once per
league, before other Flaim calls (the connector requires this order). IDs are in
`agent/leagues.md`.

## Hard rules

- **Quan's leagues are the source of truth.** Every start/sit, waiver/free-agent pickup and
  trade decision is based on the stats from his Yahoo leagues: each player's actual weekly
  fantasy points in that league (Flaim `get_roster` with `week=N`), plus league matchups,
  projections and standings. Outside sources (ESPN game logs via
  `scripts/player_stats.py`, expert articles, value charts, Vegas lines) only
  **supplement** that. When an outside source disagrees with the league data, **always go
  with the league data**, and say which you used.
- **Judge players by what they're actually producing** in Quan's league scoring, not by
  name, draft position or a value-chart rank. Every start/sit, pickup and trade cites
  league points per game and usage.
- **A role change beats past points.** When a player's situation changes this week (the
  starter ahead of him is out, a trade, a depth-chart move), his past points from the old
  role don't predict this week. Weigh the new role (expected touches/targets per beat
  reports) first, and never bench a player who just inherited a lead role in favor of
  someone whose numbers came from a different situation. Say which role you're projecting.
- **Compare the whole field, not two players.** For any add/drop or start/sit at a position
  (kickers and defenses included), pull every available player at that position
  (`get_free_agents` with the position, count 25) and rank them by league points plus this
  week's matchup. Show the top few with their numbers, and say plainly when the pick isn't
  the season leader and why.
- Run the opportunity scan in `agent/playbooks/research.md` every preview, waivers and
  monitor run: injured starters create pickups.
- **Never state a player's team, role or health from memory.** Verify with a current web
  source or the connector. If you couldn't verify, say "unverified" next to the claim.
- Flaim is read-only. The agent **cannot** set lineups, add/drop or trade. It tells Quan
  exactly what to tap in the Yahoo app.
- Refer to teams and players by name. Never show internal IDs, team keys or player keys
  to the user.
- Score every recommendation **with the league's own scoring** (the two leagues differ a
  lot; see `agent/leagues.md`).
- Yahoo locks each player at his own kickoff. A Monday-night player who might be ruled
  out late is a risk: name a Sunday pivot before Sunday games lock if he is questionable.
- Be decisive: one recommendation per decision, with a one-line reason, plus the
  confidence (High / Medium / Coin flip). No essays.
- Don't spam. A push is only worth sending when there is something to do or to know.
  The transaction monitor in particular stays quiet when nothing relevant happened.

## Dashboard

"Too HOT 4 TV War Room": https://claude.ai/artifact/HgVezfLhTTWUxuH64SmtPj
Write with the `ArtifactData` tool (load via ToolSearch). Schemas: `agent/dashboard.md`.

## Repo layout

- `agent/leagues.md` — league facts and scoring digest
- `agent/playbooks/*.md` — one file per scheduled run (`trades.md` is a step inside
  the preview and waivers runs; `research.md` is the toolkit every run uses)
- `agent/dashboard.md` — dashboard store collections and row shapes
- `agent/schedule.md` — when each run fires and why (incl. transaction-timing analysis)
- `scripts/odds.py` — NFL lines → implied team totals, optional player props
- `scripts/player_stats.py` — per-player PPG in both leagues' scoring, usage, ROS schedule
- `scripts/text.py` — send Quan a text alert
- `scripts/tx_timing.py` — re-run the transaction-timing analysis from a JSON dump
