#!/usr/bin/env python3
"""Visualise the alert triage capacity model.

Three subcommands:

  curve:    P(ack|disposition < t) vs t, one line per team size (c).
      ./plot.py curve --kind ack --lam 9 --mu 2 --c 4 5 6 7 --tmax 2

  sweep:    a metric (rho, waitprob, ack, disposition) vs lambda, mu, or c.
      ./plot.py sweep --metric rho --vary lambda --values 4:12:0.5 --mu 2 --overlay-c 4 5 6
      ./plot.py sweep --metric ack --vary lambda --values 4:12:0.5 --mu 2 --t 0.25 --overlay-c 4 5 6

  capacity: the alert capacity (max sustainable lambda) that still hits an
            ack/disposition SLA target, vs mu, c, or the SLA time t itself.
      ./plot.py capacity --kind ack --target 0.9 --vary c --values 3,4,5,6,7 --mu 2 --t 0.25
      ./plot.py capacity --kind disposition --target 0.9 --vary t --values 0.25:2:0.25 --mu 2 --c 5

Pass --output FILE.png to save instead of opening an interactive window.
"""
import argparse

import matplotlib.pyplot as plt
import numpy as np

import queueing as q
import style

METRICS = {
    "rho": lambda lam, mu, c, t: q.utilisation(lam, mu, c),
    "waitprob": lambda lam, mu, c, t: q.prob_wait_gt_0(lam, mu, c),
    "ack": lambda lam, mu, c, t: q.prob_ack_within(t, lam, mu, c),
    "disposition": lambda lam, mu, c, t: q.prob_disposition_within(t, lam, mu, c),
}

METRIC_LABEL = {
    "rho": "utilisation, ρ = λ/(cμ)",
    "waitprob": "P(an alert waits before triage starts)",
    "ack": "P(acknowledged within t)",
    "disposition": "P(dispositioned within t)",
}

METRIC_HEADLINE = {
    "rho": "How much of the triage team's time is spent working alerts?",
    "waitprob": "How often does an alert have to wait before someone picks it up?",
    "ack": "What share of alerts get acknowledged in time?",
    "disposition": "What share of alerts get fully closed out in time?",
}


def parse_values(spec):
    """'start:stop:step' or a comma list '3,4,5' -> list of floats."""
    if ":" in spec:
        start, stop, step = (float(x) for x in spec.split(":"))
        return list(np.arange(start, stop + step / 2, step))
    return [float(x) for x in spec.split(",")]


def finish(fig, output):
    if output:
        fig.savefig(output, dpi=150, bbox_inches="tight")
        print(f"saved {output}")
    else:
        plt.show()


def cmd_curve(args):
    style.apply()
    fn = q.prob_ack_within if args.kind == "ack" else q.prob_disposition_within
    ts = np.linspace(0, args.tmax, 200)
    fig, ax = plt.subplots(figsize=(7, 4.5))

    stable_c = [c for c in args.c if q.utilisation(args.lam, args.mu, c) < 1]
    for c in args.c:
        if c not in stable_c:
            rho = q.utilisation(args.lam, args.mu, c)
            print(f"skipping c={c}: unstable (rho={rho:.2f} >= 1, capacity={q.capacity(c, args.mu)} < lambda={args.lam})")

    colors = style.ordinal_colors(len(stable_c))
    linestyles = style.ordinal_linestyles(len(stable_c))
    for c, color, ls in zip(stable_c, colors, linestyles):
        ys = [fn(t, args.lam, args.mu, c) for t in ts]
        ax.plot(ts, ys, label=f"c = {c}", color=color, linestyle=ls)

    action = "acknowledged" if args.kind == "ack" else "fully dispositioned"
    style.titled(
        fig, ax,
        f"How quickly are alerts {action}?",
        f"λ = {args.lam}/hr, μ = {args.mu}/hr, each line a different team size",
    )
    ax.set_xlabel("time since alert arrival, t (hours)")
    ax.set_ylabel(f"P({action} within t)")
    ax.set_ylim(0, 1)
    style.legend_outside(ax)
    style.clean(ax)
    finish(fig, args.output)


def cmd_sweep(args):
    style.apply()
    values = parse_values(args.values)
    overlay = args.overlay_c if args.vary != "c" else [None]
    colors = style.ordinal_colors(len(overlay))
    linestyles = style.ordinal_linestyles(len(overlay))
    fig, ax = plt.subplots(figsize=(7, 4.5))

    for c_line, color, ls in zip(overlay, colors, linestyles):
        ys = []
        for v in values:
            lam = v if args.vary == "lambda" else args.lam
            mu = v if args.vary == "mu" else args.mu
            c = int(v) if args.vary == "c" else c_line
            try:
                ys.append(METRICS[args.metric](lam, mu, c, args.t))
            except ValueError:
                ys.append(np.nan)
        label = f"c = {c_line}" if args.vary != "c" else None
        line_color = style.ACCENT if args.vary == "c" else color
        ax.plot(values, ys, label=label, color=line_color, linestyle=ls)

    if args.metric == "rho":
        ax.axhline(1.0, color=style.BASELINE, linestyle="--", linewidth=1.2)
        ax.annotate("instability (ρ = 1)", xy=(values[0], 1.0), xytext=(0, 4),
                    textcoords="offset points", fontsize=8.5, color=style.INK_MUTED)

    fixed_bits = []
    if args.vary != "lambda" and args.lam is not None:
        fixed_bits.append(f"λ = {args.lam}/hr")
    if args.vary != "mu" and args.mu is not None:
        fixed_bits.append(f"μ = {args.mu}/hr")
    if args.metric in ("ack", "disposition"):
        fixed_bits.append(f"t = {args.t}h")
    subtitle = ", ".join(fixed_bits)
    if args.vary != "c" and len(overlay) > 1:
        subtitle += ", each line a different team size"

    style.titled(fig, ax, METRIC_HEADLINE[args.metric], subtitle)
    ax.set_xlabel(style.VAR_LABEL[args.vary])
    ax.set_ylabel(METRIC_LABEL[args.metric])
    # Pin the x-axis to the full requested sweep range instead of autoscaling.
    # Autoscale crops to wherever the widest surviving line still has data.
    # ack/disposition go NaN past each line's instability point. The axis
    # would otherwise shrink to wherever that happened, even though every
    # metric was swept over the same --values.
    span = values[-1] - values[0]
    margin = span * 0.05 if span else 1
    ax.set_xlim(values[0] - margin, values[-1] + margin)
    if args.metric == "rho":
        # rho climbing arbitrarily far past 1 isn't informative. Once you're
        # unstable, how unstable barely matters. Cap headroom above the
        # instability line instead of letting autoscale stretch to the data max.
        _, top = ax.get_ylim()
        ax.set_ylim(0, min(top, 1.2))
    elif args.metric in ("waitprob", "ack", "disposition"):
        ax.set_ylim(bottom=0)
    if args.vary != "c" and len(overlay) > 1:
        style.legend_outside(ax)
    style.clean(ax)
    finish(fig, args.output)


def cmd_capacity(args):
    style.apply()
    solver = q.max_lambda_for_ack if args.kind == "ack" else q.max_lambda_for_disposition
    values = parse_values(args.values)
    fig, ax = plt.subplots(figsize=(7, 4.5))

    xs, ys = [], []
    for v in values:
        mu = v if args.vary == "mu" else args.mu
        c = int(v) if args.vary == "c" else args.c
        t = v if args.vary == "t" else args.t
        try:
            xs.append(v)
            ys.append(solver(args.target, t, mu, c))
        except ValueError as e:
            xs.pop()
            print(f"skipping {args.vary}={v}: {e}")

    ax.plot(xs, ys, color=style.ACCENT)

    action = "acknowledgement" if args.kind == "ack" else "disposition"
    fixed_bits = []
    if args.vary != "mu":
        fixed_bits.append(f"μ = {args.mu}/hr")
    if args.vary != "c":
        fixed_bits.append(f"c = {args.c}")
    if args.vary != "t":
        fixed_bits.append(f"t = {args.t}h")
    subtitle = f"{int(args.target * 100)}% {action} target, " + ", ".join(fixed_bits)

    style.titled(
        fig, ax,
        f"How much alert volume can the team absorb and still hit its {action} target?",
        subtitle,
    )
    ax.set_xlabel(style.VAR_LABEL[args.vary])
    ax.set_ylabel("sustainable alert rate, λ (alerts/hr)")
    ax.set_ylim(bottom=0)
    style.clean(ax)
    finish(fig, args.output)


def main():
    parser = argparse.ArgumentParser(description="Plot the M/M/c alert triage capacity model.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("curve", help="P(ack|disposition < t) vs t")
    p.add_argument("--kind", choices=["ack", "disposition"], required=True)
    p.add_argument("--lam", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--c", type=int, nargs="+", required=True, help="one or more team sizes to overlay")
    p.add_argument("--tmax", type=float, default=2.0)
    p.add_argument("--output")
    p.set_defaults(func=cmd_curve)

    p = sub.add_parser("sweep", help="a metric vs lambda, mu, or c")
    p.add_argument("--metric", choices=list(METRICS), required=True)
    p.add_argument("--vary", choices=["lambda", "mu", "c"], required=True)
    p.add_argument("--values", required=True, help="'start:stop:step' or comma list")
    p.add_argument("--lam", type=float, help="fixed lambda (when not varied)")
    p.add_argument("--mu", type=float, help="fixed mu (when not varied)")
    p.add_argument(
        "--overlay-c", type=int, nargs="+", default=[5],
        help="team size(s) to hold fixed / overlay as separate lines (ignored if --vary c)",
    )
    p.add_argument("--t", type=float, default=0.25, help="threshold t, used by ack/disposition metrics")
    p.add_argument("--output")
    p.set_defaults(func=cmd_sweep)

    p = sub.add_parser("capacity", help="max sustainable lambda hitting an SLA target, vs mu, c, or t")
    p.add_argument("--kind", choices=["ack", "disposition"], required=True)
    p.add_argument("--target", type=float, required=True, help="target probability, e.g. 0.9 for 90%%")
    p.add_argument("--vary", choices=["mu", "c", "t"], required=True)
    p.add_argument("--values", required=True, help="'start:stop:step' or comma list")
    p.add_argument("--mu", type=float, help="fixed mu (when not varied)")
    p.add_argument("--c", type=int, help="fixed c (when not varied)")
    p.add_argument("--t", type=float, help="fixed SLA time threshold (when not varied)")
    p.add_argument("--output")
    p.set_defaults(func=cmd_capacity)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
