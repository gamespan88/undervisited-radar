# undervisited-radar

Entry for the make.fun bounty **Undervisited Radar: Rank the Next Roblox
Breakout**. `main.py` reads one snapshot of game records from
`/input/<id>.in` and writes a ranked shortlist of game ids to
`/output/<id>.out`: the games under 25,000 total visits it expects to pass
100,000 visits within the 30 days after the snapshot, likeliest first.

How it decides, fitted on the twelve public practice snapshots and their
known outcomes:

- **Recent climb, capped.** A breakout comes from a game whose last five
  days climb steadily, not from a flat projection of its level and not
  from a launch spike. The recent log-slope (capped at 0.18/day) drives a
  short projection: five days of growth, then the reached level held flat.
- **Staying power.** The favorites share and the average session length
  multiply the projection; they separate climbers that keep climbing from
  ones that stall. A slope above 0.30/day is treated as a spike and cut.
- **The week's weather.** The established games' drift names the kind of
  week: hard downward drift means nothing broke out and the answer is an
  empty list; strong upward drift (a viral week) fills all ten slots.
