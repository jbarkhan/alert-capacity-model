import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import queueing as q


def test_capacity_is_analysts_times_rate():
    assert q.capacity(c=5, mu=2) == 10


def test_erlang_c_reduces_to_rho_for_mm1():
    lam, mu = 3.0, 5.0
    rho = q.utilisation(lam, mu, c=1)
    assert math.isclose(q.prob_wait_gt_0(lam, mu, c=1), rho, rel_tol=1e-9)


def test_unstable_queue_raises():
    with pytest.raises(ValueError):
        q.prob_wait_gt_0(lam=20, mu=2, c=5)


def test_disposition_singularity_matches_nearby_limit():
    lam, mu, c, t = 8.0, 4.0, 3, 0.5  # lambda == (c - 1) * mu, the removable singularity
    at_singularity = q.prob_disposition_within(t, lam, mu, c)
    just_off = q.prob_disposition_within(t, lam + 1e-6, mu, c)
    assert math.isclose(at_singularity, just_off, abs_tol=1e-4)


def test_min_analysts_is_stable_and_minimal():
    lam, mu, max_rho = 9.0, 2.0, 0.85
    c = q.min_analysts(lam, mu, max_rho)
    assert q.utilisation(lam, mu, c) < max_rho
    assert q.utilisation(lam, mu, c - 1) >= max_rho


def test_max_lambda_for_ack_is_a_root_of_prob_ack_within():
    target, t, mu, c = 0.9, 0.25, 2.0, 5
    lam = q.max_lambda_for_ack(target, t, mu, c)
    assert math.isclose(q.prob_ack_within(t, lam, mu, c), target, abs_tol=1e-6)
    assert lam < c * mu


def test_max_lambda_for_disposition_is_a_root_of_prob_disposition_within():
    target, t, mu, c = 0.9, 2.0, 2.0, 5  # t must be loose enough that 1 - e^(-mu*t) can clear target
    lam = q.max_lambda_for_disposition(target, t, mu, c)
    assert math.isclose(q.prob_disposition_within(t, lam, mu, c), target, abs_tol=1e-6)
    assert lam < c * mu


def test_max_lambda_increases_with_looser_sla_time():
    mu, c, target = 2.0, 5, 0.9
    tight = q.max_lambda_for_ack(target, 0.1, mu, c)
    loose = q.max_lambda_for_ack(target, 1.0, mu, c)
    assert loose > tight


def test_max_lambda_for_target_rejects_bad_target():
    with pytest.raises(ValueError):
        q.max_lambda_for_ack(target_prob=1.5, t=0.25, mu=2.0, c=5)


def test_max_lambda_for_disposition_rejects_infeasible_target():
    # even with zero wait, disposition time is service time ~ Exp(mu): the best
    # possible P(disposition < t) is 1 - e^(-mu*t), independent of capacity.
    with pytest.raises(ValueError):
        q.max_lambda_for_disposition(target_prob=0.9, t=1.0, mu=2.0, c=5)
