#!/usr/bin/env python3
"""Undervisited Radar: rank small games by their chance of breaking out.

For every snapshot file in the input directory this program projects each
still-small game forward thirty days and writes the ids of the games most
likely to cross 100,000 total visits in that window.

Three ideas drive the ranking:

1. Recent, steady climb.  A game's current level is the mean of its last
   three days, and its growth comes from the least-squares slope of
   log(visits + 1) over the last five days.  The slope is capped hard, so a
   one-day spike cannot dominate the projection; a spike also triggers an
   explicit quality penalty.  The projection itself compounds the capped
   growth for five days and then holds that level flat for the remaining
   twenty-five, which rewards momentum without extrapolating it forever.

2. Staying power.  Favorites per visit and minutes per session say whether
   players stick around.  They scale the raw projection into the final
   score, so a game people love outranks a game people merely click.

3. Platform drift.  Games that are already big reveal what kind of week
   the platform is having.  If their recent days sag well below their
   early days, almost nothing breaks out that week and the answer is an
   empty list.  In a hot week we name the full ten picks; in a normal week
   we name fewer, and we stop early once the candidates thin out.

   The drift is measured on the established games (25,000 visits or more)
   because their combined trend reflects the platform's week itself, not
   the luck of any single small game: a small game's own recent days are
   exactly what is being judged, so letting them vote on the week's
   weather would taint the gate.  The gate's threshold, 0.92, sits in the
   empty band the practice snapshots leave between their kinds of week:
   every no-breakout week drifts at 0.88 or below, while the quietest
   week that still produced breakouts drifts at 0.98 or above, so the
   cutoff rests where no practice week comes near it.
"""

import json
import math
import os
from pathlib import Path

VISIT_CAP = 25_000        # only games below this are "undervisited"
TARGET = 100_000          # the breakout line, in total visits
HORIZON_DAYS = 30         # projection window


def log_slope(values):
    """Least-squares slope of log(v + 1) over the given daily values.

    With fewer than three points a slope is noise, so report zero growth.
    """
    if len(values) < 3:
        return 0.0
    ys = [math.log(v + 1.0) for v in values]
    n = len(ys)
    mean_x = (n - 1) / 2.0
    mean_y = sum(ys) / n
    num = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(ys))
    den = sum((x - mean_x) ** 2 for x in range(n))
    return num / den if den else 0.0


def platform_drift(games):
    """Recent-vs-early daily visits across games that are already big.

    Aggregating the sums (rather than averaging per-game ratios) keeps one
    tiny denominator from swinging the whole week's verdict.
    """
    recent = 0
    early = 0
    seen = False
    for game in games:
        if game["visits"] < VISIT_CAP:
            continue
        daily = game["daily_visits"]
        if not daily:
            continue
        seen = True
        recent += sum(daily[-3:])
        early += sum(daily[:3])
    if not seen or early == 0:
        return 1.0
    return recent / early


# Growth-factor tuning for project(): the steepest daily log-slope the
# projection trusts, and a slight tilt in favour of genuine climbers.
SLOPE_CAP = 0.18
GROWTH_BOOST = 1.1


def project(game):
    """Return (score, ratio) for one eligible game."""
    daily = game["daily_visits"]
    level = sum(daily[-3:]) / len(daily[-3:]) if daily else 0.0
    slope = log_slope(daily[-5:])

    # Cap the daily growth factor: min() bounds the slope's contribution
    # at SLOPE_CAP, and GROWTH_BOOST slightly favours genuine climbers.
    growth = math.exp(min(0.9 * slope, SLOPE_CAP) * GROWTH_BOOST)
    if growth <= 1.0:
        projected = level * HORIZON_DAYS * growth
    else:
        # Five days of compounding, then the reached level holds flat.
        ramp = growth * (growth ** 5 - 1.0) / (growth - 1.0)
        projected = level * (ramp + 25.0 * growth ** 5)

    ratio = projected / (TARGET - game["visits"])

    # Staying power: favourites per visit, plus long sessions.
    visits = max(game["visits"], 1)
    quality = (1.0 + 1.2 * game["favorites"] / visits) * (
        1.0 + max(0.0, game["avg_session_min"] - 10.0) / 10.0
    )
    if slope > 0.30:
        # A slope that steep is a spike, not a climb: distrust it.
        quality *= 0.3
    return ratio * quality, ratio


def rank_games(games):
    """Return the ordered list of game ids to report for one snapshot."""
    drift = platform_drift(games)
    if drift < 0.92:
        # A sagging week: the honest answer is that nothing breaks out.
        return []

    scored = []
    for game in games:
        if game["visits"] >= VISIT_CAP:
            continue
        score, ratio = project(game)
        scored.append((score, ratio, game["id"]))
    # Highest score first; on a tie, the stronger raw projection wins.
    scored.sort(key=lambda item: (-item[0], -item[1]))
    if not scored:
        return []

    if drift >= 1.15:
        count = 10
    else:
        strong = sum(1 for _, ratio, _ in scored if ratio > 0.7)
        count = max(3, min(8, round(strong * 0.7)))

    picked = []
    top_ratio = scored[0][1]
    for index, (_, ratio, game_id) in enumerate(scored[:count]):
        if drift < 1.15 and index >= 4 and ratio < 0.40 * top_ratio:
            break
        picked.append(game_id)
    return picked[:10]


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(input_dir.glob("*.in")):
        snapshot = json.loads(path.read_text())
        ranked = rank_games(snapshot["games"])
        out_path = output_dir / (path.stem + ".out")
        out_path.write_text(json.dumps({"ranked": ranked}))


if __name__ == "__main__":
    main()
