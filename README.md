# Undervisited Radar

An entry for the make.fun "Undervisited Radar" bounty. Each snapshot
describes every game on a platform on one day; this program names up to
ten games that are still small — fewer than 25,000 total visits — but
most likely to pass 100,000 total visits within the following 30 days,
surest pick first.

`main.py` is a single-file Python 3 program, standard library only. It
reads every `*.in` snapshot in `MAKEFUN_INPUT_DIR` (default `/input`)
and writes one `<name>.out` file per snapshot to `MAKEFUN_OUTPUT_DIR`
(default `/output`), each holding `{"ranked": [...]}`.

## How it decides

**A steady recent climb, capped.** A game's level is the average of its
last three days of visits, and its momentum is the slope of its log
visits over the last five days. The slope is capped before being turned
into a growth rate, then projected over the month — five days of
compounding growth, the reached level held flat after that — because a
fortnight's growth rate overstates the month that follows. A single
spike day therefore can't carry a game onto the list; what scores is a
climb that is still in progress when the snapshot is taken.

**Staying power.** The projection is adjusted by how much players like
the game: the share of visits that turned into favorites, and the
average session length. Those two numbers separate climbers that keep
their new audience from ones riding a brief surge, so a game whose slope
is implausibly hot — above the range real climbers show — is heavily
discounted even when its recent days look exciting.

**The kind of week.** Finally, the program reads the weather. Adding up
the established games (25,000 visits and up) and comparing their last
three days with their first three gives a drift figure for the whole
platform. In the practice snapshots, weeks where nothing broke out at
all drift at 0.88 or below, while every week with a breakout drifts at
0.98 or above; below a cut of 0.92 the program answers with an empty
list rather than guessing. In a strongly rising week it uses all ten
picks; in an ordinary week it lists roughly as many games as look
genuinely strong, and stops early if the candidates fall away sharply
behind the leader.
