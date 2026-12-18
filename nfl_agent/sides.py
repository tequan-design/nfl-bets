"""Over vs. under: price both sides of every Kalshi ladder rung and any in-app option.

A ladder rung "Josh Allen: 250+ passing yards" can be bought YES (over) or NO (under). The payout
multiplier is 1 / price, so the cheap side pays more. Neither side is better by itself: the edge is where
our probability for a side beats the price we pay for it. Our probability blends the market price with
a simple model of the player's game log, adjusted for the opponent's defense rank and the weather.
"""
from __future__ import annotations

import math
from statistics import mean, pstdev

from . import espn, weather
from .common import norm_name
from .ledger import defense_table, load_player_games, stat_value

# Typical game-to-game spread as a fraction of the mean, used as a floor on the player's own spread
# (small samples understate how wide outcomes really are).
CV_FLOOR = {"pass_yds": 0.25, "pass_comp": 0.20, "pass_att": 0.18, "rush_yds": 0.45, "rush_att": 0.30,
            "rec_yds": 0.55, "rec": 0.40, "targets": 0.35, "rush_rec_yds": 0.40}
COUNT_STATS = {"pass_td", "anytime_td", "rec_td"}          # Poisson instead of normal
DEF_SIDE = {"pass_yds": "pass", "pass_comp": "pass", "pass_att": "pass", "pass_td": "pass", "rec_yds": "pass",
            "rec": "pass", "targets": "pass", "rush_yds": "rush", "rush_att": "rush", "rush_rec_yds": "rush",
            "anytime_td": "pts"}
PASSING = {"pass_yds", "pass_comp", "pass_td", "rec_yds", "rec", "targets"}
MODEL_WEIGHT = 0.5   # 0.5 = half market, half model ("price is truth, then context")
MAX_GAP = 0.30       # model vs market further apart than this = the market likely knows a role/injury change


def _phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def weather_factor(stat: str, wx: dict | None) -> tuple[float, str]:
    """Multiplier on the player's expected stat for the forecast. Wind hurts passing most."""
    if not wx or wx.get("indoor") or wx.get("gust_mph") is None:
        return 1.0, ""
    gust, wind = wx.get("gust_mph") or 0, wx.get("wind_mph") or 0
    f, why = 1.0, []
    if stat in PASSING or stat == "pass_att":
        if gust >= 35 or wind >= 20:
            f *= 0.75; why.append(f"gusts {gust}")
        elif gust >= 25 or wind >= 15:
            f *= 0.88; why.append(f"gusts {gust}")
        if wx.get("snow"):
            f *= 0.90; why.append("snow")
        elif (wx.get("precip_prob") or 0) >= 0.6:
            f *= 0.95; why.append("rain")
    elif stat in ("rush_yds", "rush_att") and (gust >= 25 or wx.get("snow")):
        f *= 1.04; why.append("bad weather = more runs")
    return f, ", ".join(why)


def player_model(player: str, stat: str, last: int = 6) -> dict | None:
    log = [g for g in load_player_games() if norm_name(g["player"]) == norm_name(player)]
    log.sort(key=lambda g: (int(g["season"]), int(g["week"])))
    is_qb = any((float(g.get("pass_att") or 0)) >= 10 for g in log)
    if is_qb:  # count only real QB games: a backup's kneel-downs and mop-up drives say nothing about a start
        log = [g for g in log if float(g.get("pass_att") or 0) >= 10]
    if not log:
        return None
    vals = [stat_value(g, stat) for g in log]
    vals = [v for v in vals if v is not None]
    if len(vals) < 3 or (stat not in COUNT_STATS and sum(v > 0 for v in vals) < 3):
        return None  # too little real usage to model
    recent = vals[-last:]
    mu = 0.6 * mean(recent) + 0.4 * mean(vals)
    sd = max(pstdev(vals), CV_FLOOR.get(stat, 0.4) * mu, 1.0)
    return {"team": log[-1]["team"], "mu": mu, "sd": sd, "games": len(vals), "low": min(vals), "high": max(vals)}


def prob_at_least(mu: float, sd: float, threshold: float, stat: str) -> float:
    """P(stat >= threshold). Kalshi '250+' means 250 or more; a DFS 'over 249.5' is the same thing."""
    if stat in COUNT_STATS:
        k = math.ceil(threshold)
        return 1 - sum(math.exp(-mu) * mu ** i / math.factorial(i) for i in range(k))
    return 1 - _phi((math.ceil(threshold) - 0.5 - mu) / sd)


class Context:
    """Opponent + weather lookups for this week's games, cached."""

    def __init__(self, week: int, wx_override: dict | None = None, use_weather: bool = True):
        self.games = {}
        for g in espn.games(week):
            self.games[g["home"]] = (g, g["away"])
            self.games[g["away"]] = (g, g["home"])
        self.defense = {d["team"]: d for d in defense_table()}
        self.wx_override = wx_override or {}
        self.use_weather = use_weather
        self._wx = {}

    def opponent(self, team: str) -> str | None:
        return self.games.get(team, (None, None))[1]

    def weather(self, team: str) -> dict | None:
        g = self.games.get(team, (None,))[0]
        if not g:
            return None
        for t in (g["home"], g["away"]):
            if t in self.wx_override:
                return {"indoor": False, "gust_mph": self.wx_override[t], "wind_mph": self.wx_override[t] * 0.6}
        if not self.use_weather:
            return None
        if g["id"] not in self._wx:
            self._wx[g["id"]] = weather.kickoff_weather(g)
        return self._wx[g["id"]]

    def defense_factor(self, opp: str | None, stat: str) -> tuple[float, str]:
        d = self.defense.get(opp or "")
        side = DEF_SIDE.get(stat)
        if not d or not side:
            return 1.0, ""
        rank = d.get(f"{side}_allowed_rank")
        if rank is None:
            return 1.0, ""
        if rank <= 8:
            return 0.93, f"{opp} top-8 {side} D (#{rank})"
        if rank >= 25:
            return 1.07, f"{opp} bottom-8 {side} D (#{rank})"
        return 1.0, f"{opp} {side} D #{rank}"


def model_prob(player: str, stat: str, threshold: float, ctx: Context | None) -> dict | None:
    m = player_model(player, stat)
    if not m:
        return None
    mu, notes = m["mu"], []
    if ctx:
        opp = ctx.opponent(m["team"])
        f, why = ctx.defense_factor(opp, stat)
        mu *= f
        notes += [why] if why else []
        f, why = weather_factor(stat, ctx.weather(m["team"]))
        mu *= f
        notes += [why] if why else []
    sd = m["sd"] * (mu / m["mu"]) if m["mu"] else m["sd"]
    return {"p_over": prob_at_least(mu, sd, threshold, stat), "mu": round(mu, 1), "raw_mu": m["mu"], "team": m["team"],
            "games": m["games"], "low": m["low"], "high": m["high"], "notes": "; ".join(n for n in notes if n)}


def market_median(rungs: list[dict]) -> float | None:
    """Threshold where the ladder crosses 50% (linear interpolation between rungs)."""
    pts = sorted((r["threshold"], r["prob"]) for r in rungs if r.get("threshold") is not None)
    for (t1, p1), (t2, p2) in zip(pts, pts[1:]):
        if p1 >= 0.5 >= p2 and p1 != p2:
            return t1 + (p1 - 0.5) / (p1 - p2) * (t2 - t1)
    return None


def price_rung(row: dict, ctx: Context | None, med: float | None = None) -> list[dict]:
    """Both sides of one Kalshi ladder rung, with payout multiplier, our probability and EV per $1.
    If the market's median is far from the player's own average (before weather/defense), his role has
    probably changed (backup now starting, starter back from injury, new team): trust the market only."""
    mp = model_prob(row["player"], row["stat"], row["threshold"], ctx) if row.get("threshold") else None
    if mp and med and row["stat"] not in COUNT_STATS:
        ratio = mp["raw_mu"] / med if med else 1
        if not 0.6 <= ratio <= 1.6:
            mp = dict(mp, notes=f"ROLE CHANGE? log avg {mp['raw_mu']:.0f} vs market median {med:.0f}: market only")
            mp["p_over"] = None
    p_mkt = row["prob"]
    if mp and mp["p_over"] is not None and abs(mp["p_over"] - p_mkt) > MAX_GAP:
        mp = dict(mp, p_over=None, notes=f"model {mp['p_over']:.0%} vs market {p_mkt:.0%}: gap too big, check role/news; market only")
    p_over = p_mkt if not mp or mp["p_over"] is None else (1 - MODEL_WEIGHT) * p_mkt + MODEL_WEIGHT * mp["p_over"]
    yes_cost = row.get("yes_ask") or p_mkt
    no_cost = 1 - row["yes_bid"] if row.get("yes_bid") else 1 - p_mkt
    out = []
    for side, q, cost in (("YES (over)", p_over, yes_cost), ("NO (under)", 1 - p_over, no_cost)):
        if not cost or cost <= 0 or cost >= 1:
            continue
        out.append({
            "player": row["player"], "stat": row["stat"], "rung": f"{row['threshold']:g}+", "side": side,
            "cost": round(cost, 2), "multiplier": round(1 / cost, 2), "market_hit": round(p_mkt if side[0] == "Y" else 1 - p_mkt, 3),
            "our_hit": round(q, 3), "ev_per_dollar": round(q / cost - 1, 3),
            "model_avg": mp["mu"] if mp else None, "season_low_high": f"{mp['low']:g}-{mp['high']:g}" if mp else None,
            "why": mp["notes"] if mp else "no game log (market only)", "game": row.get("game"),
            "market_only": not mp or mp["p_over"] is None,
        })
    return out


def best_sides(rows: list[dict], ctx: Context | None, min_hit: float = 0.55, min_ev: float = 0.0) -> list[dict]:
    groups: dict = {}
    for r in rows:
        groups.setdefault((r["player"], r["stat"], r.get("event")), []).append(r)
    priced = [s for g in groups.values() for r in g for s in price_rung(r, ctx, market_median(g))]
    keep = [s for s in priced if not s["market_only"] and s["our_hit"] >= min_hit and s["ev_per_dollar"] >= min_ev]
    return sorted(keep, key=lambda s: (-s["ev_per_dollar"], -s["our_hit"]))


def compare(player: str, stat: str, options: list[str], ctx: Context | None) -> dict:
    """In-app choice, e.g. options ['o224.5:3.0', 'u249.5:2.2'] = side+line : payout multiplier for that pick.
    Returns our hit chance and EV per $1 for each so you can take the better one."""
    rows = []
    for o in options:
        spec, _, mult = o.partition(":")
        side, line = spec[0].lower(), float(spec[1:])
        mp = model_prob(player, stat, math.floor(line) + 1 if line != int(line) else line, ctx)
        if not mp:
            return {"error": f"no game log for {player} {stat}"}
        q = mp["p_over"] if side == "o" else 1 - mp["p_over"]
        r = {"pick": f"{'Over' if side == 'o' else 'Under'} {line:g}", "our_hit": round(q, 3)}
        if mult:
            r.update(multiplier=float(mult), ev_per_dollar=round(q * float(mult) - 1, 3),
                     breakeven_hit=round(1 / float(mult), 3))
        rows.append(r)
    best = max(rows, key=lambda r: r.get("ev_per_dollar", r["our_hit"]))
    return {"player": player, "stat": stat, "model_avg": mp["mu"], "why": mp["notes"],
            "options": rows, "better_pick": best["pick"],
            "note": "Model only (no market blend). Compare against Kalshi/book prices before trusting a big gap."}
