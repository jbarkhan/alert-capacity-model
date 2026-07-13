"""M/M/c queueing formulas for alert triage capacity modelling.

lambda (lam): alert arrival rate (alerts / unit time)
mu:           per-analyst disposition rate (alerts / unit time)
c:            number of triage analysts (servers)
"""
import math


def capacity(c, mu):
    """Model one: max sustainable alert rate, C = c * mu."""
    return c * mu


def utilisation(lam, mu, c):
    """Traffic intensity rho = lambda / (c * mu). Stable iff rho < 1."""
    return lam / (c * mu)


def min_analysts(lam, mu, max_rho=0.85):
    """Smallest integer c keeping utilisation below max_rho."""
    if not 0 < max_rho < 1:
        raise ValueError("max_rho must be in (0, 1)")
    c = max(1, math.ceil(lam / (mu * max_rho)))
    while utilisation(lam, mu, c) >= max_rho:
        c += 1
    return c


def erlang_b(c, a):
    """Erlang B recursion. Numerically stable alternative to a^c/c!."""
    b = 1.0
    for n in range(1, c + 1):
        b = (a * b) / (n + a * b)
    return b


def erlang_c(c, a):
    """Erlang C formula: P(an arrival must wait), via the Erlang B recursion."""
    if a >= c:
        raise ValueError(f"unstable queue: offered load a={a} must be < c={c}")
    b = erlang_b(c, a)
    return (c * b) / (c - a * (1 - b))


def prob_wait_gt_0(lam, mu, c):
    """P(Tw > 0): probability an alert waits before triage starts."""
    return erlang_c(c, lam / mu)


def prob_ack_within(t, lam, mu, c):
    """P(Tw < t): probability an alert is acknowledged within t."""
    pi = prob_wait_gt_0(lam, mu, c)
    return 1 - pi * math.exp(-(c * mu - lam) * t)


def prob_disposition_within(t, lam, mu, c, eps=1e-9):
    """P(Td < t): probability an alert is fully dispositioned within t."""
    pi = prob_wait_gt_0(lam, mu, c)
    d = (c - 1) * mu - lam
    if abs(d) < eps:
        return 1 - (1 + pi * mu * t) * math.exp(-mu * t)
    return (
        1
        - (1 + pi * mu / d) * math.exp(-mu * t)
        + (pi * mu / d) * math.exp(-(c * mu - lam) * t)
    )


def _max_lambda_for_target(prob_of_lambda, target_prob, mu, c, tol=1e-9, max_iter=200):
    """Largest lambda in (0, c*mu) with prob_of_lambda(lambda) >= target_prob.

    prob_of_lambda must be continuous and (weakly) decreasing in lambda over
    (0, c*mu). This holds for both prob_ack_within and prob_disposition_within:
    heavier load only ever slows triage down.
    """
    if not 0 < target_prob < 1:
        raise ValueError("target_prob must be in (0, 1)")
    lo, hi = 1e-9, c * mu - 1e-9
    if prob_of_lambda(lo) < target_prob:
        raise ValueError("target is unattainable even as lambda -> 0")
    if prob_of_lambda(hi) > target_prob:
        raise ValueError("target is attainable right up to the stability limit c*mu; no binding lambda below it")
    for _ in range(max_iter):
        mid = (lo + hi) / 2
        if prob_of_lambda(mid) > target_prob:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def max_lambda_for_ack(target_prob, t, mu, c):
    """Alert capacity: largest lambda keeping P(ack within t) >= target_prob."""
    return _max_lambda_for_target(lambda lam: prob_ack_within(t, lam, mu, c), target_prob, mu, c)


def max_lambda_for_disposition(target_prob, t, mu, c):
    """Alert capacity: largest lambda keeping P(disposition within t) >= target_prob."""
    return _max_lambda_for_target(lambda lam: prob_disposition_within(t, lam, mu, c), target_prob, mu, c)
