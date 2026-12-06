# Undervisited Radar: rank the games under 25,000 visits most likely to
# pass 100,000 visits within 30 days of the snapshot.
#
# Built from the twelve public practice snapshots and their known outcomes:
# - A breakout almost never comes from a flat projection of the current
#   level; it comes from a game whose last five days climb steadily. The
#   recent log-slope, capped so launch spikes and one-day wonders cannot
#   dominate, drives a short growth projection: five days of growth at
#   that rate, then the reached level held flat for the rest of the month.
# - Staying power multiplies the projection: the share of visits that
#   became favorites, and the average session length, both separate the
#   climbers that keep climbing from the ones that stall.
# - The whole platform's drift (the established games' last three days
#   against their first three) names the kind of week. In a week drifting
#   down hard, nothing breaks out and the only scoring answer is an
#   empty list; in a viral week the list runs to the full ten.
import json
import math
import os


def recent_slope(daily, k):
    d = daily[-k:]
    m = len(d)
    if m < 3:
        return 0.0
    ys = [math.log(v + 1.0) for v in d]
    my = sum(ys) / m
    mx = (m - 1) / 2.0
    num = sum((x - mx) * (y - my) for x, y in enumerate(ys))
    den = sum((x - mx) ** 2 for x in range(m))
    return num / den if den else 0.0


def projection(level, slope):
    # Growth factor from the recent slope: the slope is scaled, capped at
    # 0.18 a day, and shrunk a little, because snapshot growth overstates
    # the month that follows.
    g = math.exp(min(0.9 * slope, 0.18) * 1.1)
    if g <= 1.0:
        return level * 30.0 * g
    k = 5
    grown = g * (g ** k - 1.0) / (g - 1.0) + (30 - k) * g ** k
    return level * grown


def rank_snapshot(games):
    # Platform drift from the established games only: their trend is the
    # week's weather, untainted by the small games we are judging.
    first = last = 0
    for g in games:
        if g["visits"] >= 25000:
            d = g["daily_visits"]
            first += sum(d[:3])
            last += sum(d[-3:])
    drift = (last / first) if first else 1.0
    if drift < 0.92:
        return []  # a week where nothing broke out: any pick scores 0

    scored = []
    for g in games:
        if g["visits"] >= 25000:
            continue
        d = g["daily_visits"]
        level = sum(d[-3:]) / 3.0
        s5 = recent_slope(d, 5)
        ratio = projection(level, s5) / (100000 - g["visits"])
        fav = g["favorites"] / max(g["visits"], 1)
        quality = (1.0 + 1.2 * fav) * (1.0 + max(0.0, g["avg_session_min"] - 10.0) / 10.0)
        if s5 > 0.30:  # too hot to be a climb: a spike or a launch plateau
            quality *= 0.3
        scored.append((ratio * quality, ratio, g["id"]))
    scored.sort(reverse=True)
    if not scored:
        return []

    if drift >= 1.15:
        count = 10  # viral week: breakouts outnumber the list; fill it
    else:
        strong = sum(1 for _, r, _ in scored if r > 0.7)
        count = max(3, min(8, round(strong * 0.7)))

    picks = []
    for i, (_, ratio, gid) in enumerate(scored[:count]):
        if drift < 1.15 and i >= 4 and ratio < 0.40 * scored[0][1]:
            break  # the tail has fallen off a cliff; stop diluting
        picks.append(gid)
    return picks


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), encoding="utf-8") as fh:
            snap = json.load(fh)
        picks = rank_snapshot(snap["games"])
        out_path = os.path.join(out_dir, name[:-3] + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump({"ranked": picks}, fh)


if __name__ == "__main__":
    main()
