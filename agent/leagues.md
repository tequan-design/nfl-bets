# Leagues

Both leagues: Yahoo, football, `season_year` 2026, head-to-head points, regular season
weeks 1–17 (check `get_league_info` for playoff weeks), trade deadline **2026-11-28**.
Trades are ratified by league vote: Dirty South allows 1 day to reject, End Zone Bound 2
days, so a trade must be accepted by ~11/27 (Dirty South) or ~11/26 (End Zone Bound).
Lineup: QB, RB, RB, WR, WR, TE, W/R/T (flex), K, DEF + 6 bench.

**Both leagues pay a 3rd-place prize.** A semifinal loss does not end Quan's season: keep
running full previews, waivers and start/sit for the 3rd-place game in Week 17 exactly as
for a title game. Only a team with no game left is done.

| | Dirty South League 1 | End Zone Bound |
|---|---|---|
| Flaim `league_id` | `470.l.11840` | `470.l.63194` |
| Quan's `team_id` | `5` | `7` |
| Teams | 12 | 10 |
| IR slots | 2 | 3 |
| Waivers | **None in practice**: waiver time 0, dropped players are free agents right away. Fast reactions win. | Rolling priority, 1-day waiver on drops, **game-time** rule (players lock to waivers at kickoff). Waivers process **Wednesday ~4:45–5:00am ET**. |
| FAAB | No | No |

## Scoring digest (what changes player value)

### Dirty South League 1 — full PPR with big yardage bonuses
- Receptions **1.0**. Pass TD 6, pass yds 0.04, INT −2.
- Rush/Rec yds 0.1 with bonuses: rush 125 (+5), 150 (+2), 175 (+5);
  rec 125 (+5), 150 (+2), 200 (+5). Pass yds 350 (+3), 400 (+5).
- → Boom-capable workhorses and alpha WRs gain extra; target volume is king.
- K: misses cost −3 inside 30, −2 at 30–39.
- DEF: points-allowed tiers (0 → 15, 1–6 → 7, 7–13 → 4, 14–20 → 1, 21–27 → 0,
  28–34 → −1, 35+ → −4) plus sacks, INTs, fumbles, TDs. No yardage component.

### End Zone Bound — half PPR, QB-volume scoring, long-TD bonuses
- Receptions **0.5**. QB: completions **+0.5**, incompletions **−0.5**, sacks taken **−1**,
  pick-six −1 extra. Pass TD 6, 300-yd bonus +3.
- Rush/Rec 100-yd bonus +3 each. **40+ yard TDs +5** (pass, rush, rec).
- Return yards count (0.1/yd, 100-yd bonus) → return men have extra value.
- → Accurate, low-sack QBs beat gunslingers; big-play WRs/RBs gain; pure PPR
  slot WRs lose some value.
- K: misses are harsh (−3 to −5 at every distance), PAT miss −1 → prefer accurate kickers
  in domes/good weather.
- DEF: points-allowed tiers (0 → 10 … 35+ → −4) **plus yards-allowed tiers**
  (0–99 +3 … 500+ −3), 3-and-outs +1, 4th-down stops +1.

## Team-name map (opponents)

Dirty South: 1 Wildcats (kenyatta), 2 Darnell A Town Team, 3 New Kids On The Block (Dyron),
4 D.U.K.E.'s CRUSHING IT! (Laduke), 5 **Too HOT 4 TV**, 6 Black Reign, 7 Valley Mobsters,
8 Big B Money (brian, the league's most active trader of the waiver wire), 9 A-Town Money Snatchers,
10 Kings Of Chaos (Trey), 11 Arthur's Okay Team, 12 Magic Move David.

End Zone Bound: 1 Da Blue Wall (Dap, very active), 2 A-TOWN JAGS, 3 EaglesR#1,
4 Golden Soul Team, 5 Blindside Jawan, 6 Miami Mitch, 7 **Too HOT 4 TV**, 8 Aye-Parlay,
9 ItsTooEzy, 10 Anonymous.
