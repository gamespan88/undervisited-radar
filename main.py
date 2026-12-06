#!/usr/bin/env python3
"""Undervisited Radar: rank small games by their chance of breaking out.

For every snapshot file in the input directory this program projects each
still-small game forward thirty days and writes the ids of the games most
likely to cross 100,000 total visits in that window.

Three ideas drive the ranking:

1. Recent, steady climb.  A game's current level is the mean of its last
   three days, and its momentum is the least-squares slope of log(visits+1)
   over the last five days.  That slope is capped before it is turned into
   a growth factor, so a one-day spike or a launch-day surge cannot
   dominate the projection; only a climb that is still in progress counts.
   Growth is projected for five days of compounding and then held flat at
   the level reached, because a snapshot's growth rate overstates the
   month that follows it.

2. Staying power.  The projection is scaled by a quality factor built
   from the share of visits that became favorites and from the average
   session length.  Games people bookmark and play for a long time keep
   the audience a climb brings them; games with a hot slope but thin
   favorites and short sessions are treated as spikes and penalised.

3. The kind of week.  The established games (25,000 visits or more) are
   combined into a single drift figure: the sum of their last three days
   over the sum of their first three days.  Their combined trend reflects
   the platform's week rather than one small game's luck, so it names
   what kind of week the snapshot was taken in.  In the practice
   snapshots the weeks where nothing broke out sit at a drift of 0.88 or
   below, while the quietest week that still produced a breakout sits at
   0.98; the cut is placed at 0.92, inside that empty band.  Below it the
   answer is an empty list.  At the other end, a drift of 1.15 or more
   marks a rising week, where the full ten picks are used.
"""

import json
import math
import os
import sys

# Cap on the daily log-slope before it becomes a growth factor, and the
# small boost applied to that factor: fitted on the practice snapshots.
SLOPE_CAP = 0.18
GROWTH_BOOST = 1.1

ELIGIBLE_BELOW = 25000      # a game may be picked only below this
BREAKOUT_AT = 100000        # the visit total a pick must reach
DRIFT_EMPTY_BELOW = 0.92    # below this drift, nothing breaks out
DRIFT_FULL_AT = 1.15        # at or above this drift, use all ten picks
MAX_PICKS = 10


def recent_slope(daily, count=5):
    """Least-squares slope of log(v + 1) over the last `count` values."""
    tail = daily[-count:]
    n = len(tail)
    if n < 3:
        return 0.0
    xs = list(range(n))
    ys = [math.log(v + 1.0) for v in tail]
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den = sum((x - mean_x) ** 2 for x in xs)
    if den == 0:
        return 0.0
    return num / den


def project_thirty_days(level, slope):
    """Projected visits over the next 30 days from `level` at `slope`."""
    g = math.exp(min(0.9 * slope, SLOPE_CAP) * GROWTH_BOOST)
    if g <= 1.0:
        return level * 30.0 * g
    # Five days of compounding growth, then the reached level held flat:
    # snapshot growth overstates the month that follows, so it is not
    # compounded for all thirty days.
    return level * (g * (g ** 5 - 1.0) / (g - 1.0) + 25.0 * g ** 5)


def platform_drift(games):
    """Combined trend of the established games: last 3 days / first 3."""
    first = 0
    last = 0
    seen = False
    for game in games:
        if game["visits"] >= ELIGIBLE_BELOW:
            daily = game["daily_visits"]
            first += sum(daily[:3])
            last += sum(daily[-3:])
            seen = True
    if not seen or first == 0:
        return 1.0
    return last / first


def rank_games(games):
    """Return the ranked list of ids to write for one snapshot."""
    drift = platform_drift(games)
    if drift < DRIFT_EMPTY_BELOW:
        return []

    scored = []
    for game in games:
        visits = game["visits"]
        if visits >= ELIGIBLE_BELOW:
            continue
        daily = game["daily_visits"]
        level = sum(daily[-3:]) / 3.0
        slope = recent_slope(daily)
        projected = project_thirty_days(level, slope)
        ratio = projected / (BREAKOUT_AT - visits)
        # Staying power: favorites share and session length scale the
        # projection; a slope that is too hot is a spike, not a climb.
        quality = (1.0 + 1.2 * game["favorites"] / max(visits, 1)) * (
            1.0 + max(0.0, game["avg_session_min"] - 10.0) / 10.0
        )
        if slope > 0.30:
            quality *= 0.3
        scored.append((ratio * quality, ratio, game["id"]))

    # Surest first: by score, ties broken by the raw projection ratio.
    scored.sort(key=lambda item: (-item[0], -item[1]))

    if drift >= DRIFT_FULL_AT:
        count = MAX_PICKS
    else:
        strong = sum(1 for _, ratio, _ in scored if ratio > 0.7)
        count = max(3, min(8, round(strong * 0.7)))

    picks = []
    for index, (_, ratio, game_id) in enumerate(scored[:count]):
        # Past the fourth pick, stop if the candidates fall off a cliff
        # relative to the leader; a rising week (handled above) skips this.
        if drift < DRIFT_FULL_AT and index >= 4 and scored:
            if ratio < 0.40 * scored[0][1]:
                break
        picks.append(game_id)
    return picks


def process_file(in_path, out_path):
    with open(in_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    ranked = rank_games(snapshot["games"])
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"ranked": ranked}, handle)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if name.endswith(".in"):
            process_file(
                os.path.join(in_dir, name),
                os.path.join(out_dir, name[:-3] + ".out"),
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
