#!/usr/bin/env python3
"""Point calculations for the alert triage capacity model.

Examples:
    ./cli.py capacity --c 5 --mu 2
    ./cli.py rho --lam 9 --mu 2 --c 5
    ./cli.py staffing --lam 9 --mu 2 --max-rho 0.85
    ./cli.py waitprob --lam 9 --mu 2 --c 5
    ./cli.py ack --lam 9 --mu 2 --c 5 --t 0.25
    ./cli.py disposition --lam 9 --mu 2 --c 5 --t 1
    ./cli.py solve-ack --target 0.9 --t 0.25 --mu 2 --c 5
    ./cli.py solve-disposition --target 0.9 --t 1 --mu 2 --c 5
"""
import argparse

import queueing as q


def main():
    parser = argparse.ArgumentParser(description="Alert triage capacity calculations (M/M/c).")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("capacity", help="C = c * mu")
    p.add_argument("--c", type=int, required=True)
    p.add_argument("--mu", type=float, required=True)

    p = sub.add_parser("rho", help="utilisation lambda / (c * mu)")
    p.add_argument("--lam", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--c", type=int, required=True)

    p = sub.add_parser("staffing", help="minimum analysts for a target utilisation")
    p.add_argument("--lam", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--max-rho", type=float, default=0.85)

    p = sub.add_parser("waitprob", help="P(Tw > 0), Erlang C")
    p.add_argument("--lam", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--c", type=int, required=True)

    p = sub.add_parser("ack", help="P(Tw < t): probability acknowledged within t")
    p.add_argument("--lam", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--c", type=int, required=True)
    p.add_argument("--t", type=float, required=True)

    p = sub.add_parser("disposition", help="P(Td < t): probability dispositioned within t")
    p.add_argument("--lam", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--c", type=int, required=True)
    p.add_argument("--t", type=float, required=True)

    p = sub.add_parser("solve-ack", help="alert capacity: max lambda keeping P(ack < t) >= target")
    p.add_argument("--target", type=float, required=True, help="target probability, e.g. 0.9 for 90%%")
    p.add_argument("--t", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--c", type=int, required=True)

    p = sub.add_parser("solve-disposition", help="alert capacity: max lambda keeping P(disposition < t) >= target")
    p.add_argument("--target", type=float, required=True, help="target probability, e.g. 0.9 for 90%%")
    p.add_argument("--t", type=float, required=True)
    p.add_argument("--mu", type=float, required=True)
    p.add_argument("--c", type=int, required=True)

    args = parser.parse_args()

    if args.command == "capacity":
        print(q.capacity(args.c, args.mu))
    elif args.command == "rho":
        print(q.utilisation(args.lam, args.mu, args.c))
    elif args.command == "staffing":
        print(q.min_analysts(args.lam, args.mu, args.max_rho))
    elif args.command == "waitprob":
        print(q.prob_wait_gt_0(args.lam, args.mu, args.c))
    elif args.command == "ack":
        print(q.prob_ack_within(args.t, args.lam, args.mu, args.c))
    elif args.command == "disposition":
        print(q.prob_disposition_within(args.t, args.lam, args.mu, args.c))
    elif args.command == "solve-ack":
        print(q.max_lambda_for_ack(args.target, args.t, args.mu, args.c))
    elif args.command == "solve-disposition":
        print(q.max_lambda_for_disposition(args.target, args.t, args.mu, args.c))


if __name__ == "__main__":
    main()
