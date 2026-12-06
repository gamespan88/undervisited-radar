# Undervisited Radar

A make.fun entry for the "Undervisited Radar" bounty: given a snapshot of
games on a platform, name up to ten games that are still small today
(fewer than 25,000 visits) but most likely to pass 100,000 total visits
within the next 30 days.

`main.py` is a single-file Python 3 program using only the standard
library. It reads every `*.in` snapshot in `MAKEFUN_INPUT_DIR` (default
`/input`) and writes one `<name>.out` file per snapshot to
`MAKEFUN_OUTPUT_DIR` (default `/output`), each containing
`{"ranked": [...]}` — game ids ordered likeliest-first. Some weeks the
right answer is an empty list, and the program is willing to say so.

## How it decides

**A capped, steady climb, projected honestly.** Each candidate's current
level is the average of its last three days of visits. Its growth rate
comes from the slope of log-visits over the last five days, but that slope
is capped before it becomes a daily growth factor, so a single explosive
day cannot carry a game to the top of the list. The projection compounds
the capped growth for five days and then holds the reached level flat for
the remaining twenty-five days of the month. A game whose recent slope is
extremely steep is treated as spiking rather than climbing and has its
score cut down accordingly.

**Staying power breaks the tie between raw numbers.** The projection is
divided by the visits still needed to reach 100,000, then scaled by a
quality factor built from favorites per visit and average session length.
A game that players favorite and play for a long time is far more likely
to keep growing than one with the same traffic and no attachment, so it
ranks higher.

**The platform itself says what kind of week it is.** Before ranking
anything, the program looks at games that are already above 25,000
visits and compares their last three days with their first three. If the
big games are sagging, the week is cold: almost nothing breaks out, and
the program returns an empty list rather than inventing picks. If the
platform is surging, it names the full ten candidates. In an ordinary
week it names a shorter list, sized by how many candidates project
strongly, and stops early once the remaining candidates are much weaker
than the leader.

The parameters — the slope cap, the five-day ramp, the quality weights,
the drift thresholds — were fitted against the contest's practice
snapshots.
