# alert-capacity-model

An M/M/c queueing model for alert/service triage capacity. Give it an arrival rate, a per-analyst service rate, and team size. It returns utilisation, minimum staffing, and the probability alerts get acknowledged or fully resolved within an SLA target.

Written to accompany [a post on modelling alert triage capacity](https://nullthought.dev/posts/detection-engineering-understanding-alert-capacity/).

Parameters used throughout:

- `lambda` (`--lam`): alert arrival rate (alerts / unit time)
- `mu` (`--mu`): per-analyst disposition rate (alerts / unit time)
- `c` (`--c`): number of triage analysts

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Point calculations (`cli.py`)

```
./cli.py capacity --c 5 --mu 2                    # C = c * mu
./cli.py rho --lam 9 --mu 2 --c 5                 # utilisation
./cli.py staffing --lam 9 --mu 2 --max-rho 0.85   # minimum analysts
./cli.py waitprob --lam 9 --mu 2 --c 5            # P(Tw > 0), Erlang C
./cli.py ack --lam 9 --mu 2 --c 5 --t 0.25        # P(acknowledged within t)
./cli.py disposition --lam 9 --mu 2 --c 5 --t 1   # P(dispositioned within t)
```

Solve the other direction: given an SLA target, how much alert volume (`lambda`) can the team absorb and still hit it.

```
./cli.py solve-ack --target 0.9 --t 0.25 --mu 2 --c 5          # max lambda, 90% ack'd within 15 min
./cli.py solve-disposition --target 0.9 --t 2 --mu 2 --c 6     # max lambda, 90% closed within 2 hours
```

Both raise `ValueError` if the target is infeasible. A disposition target, for example, can never exceed `1 - e^(-mu*t)`, the best case with zero wait. No amount of capacity changes that.

## Plots (`plot.py`)

Styling (`style.py`) uses a fixed light-gray chart surface with a single-hue accent and minimal chrome. A static PNG/SVG then reads cleanly on a light or dark page, instead of showing up as a jarring white or black box. Every ink/gridline colour clears a contrast check against that surface (see the comments in `style.py`). Titles and labels read as plain sentences rather than terse math notation.

Probability of acknowledgement/disposition within `t`, one line per staffing level:

```
./plot.py curve --kind ack --lam 9 --mu 2 --c 4 5 6 7 --tmax 2
./plot.py curve --kind disposition --lam 9 --mu 2 --c 4 5 6 7 --tmax 2
```

A metric swept across a range of one parameter:

```
./plot.py sweep --metric rho --vary lambda --values 4:12:0.5 --mu 2 --overlay-c 4 5 6
./plot.py sweep --metric ack --vary lambda --values 4:12:0.5 --mu 2 --t 0.25 --overlay-c 4 5 6
./plot.py sweep --metric waitprob --vary c --values 3,4,5,6,7,8 --lam 9 --mu 2
```

Sustainable alert capacity that still hits an SLA target, vs mu, c, or the SLA time itself. Answers "what's the payoff of another analyst?":

```
./plot.py capacity --kind ack --target 0.9 --vary c --values 3,4,5,6,7,8 --mu 2 --t 0.25
./plot.py capacity --kind disposition --target 0.9 --vary t --values 0.5:3:0.25 --mu 2 --c 5
```

Add `--output figure.png` to any plot command to save instead of opening an interactive window (useful over SSH / WSL without a display). Use `--output figure.svg` for vector output: it keeps text as real, selectable `<text>` instead of baked-in paths, so the file stays small and searchable.

## Tests

```
pytest
```

Tests cover:

- A known-answer check (5 analysts, mu=2/hr -> C=10/hr).
- The Erlang C formula collapsing to plain M/M/1 utilisation when c=1.
- Root-consistency checks for the `solve-ack` / `solve-disposition` capacity solvers.
