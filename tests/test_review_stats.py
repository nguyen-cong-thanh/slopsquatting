"""Hàm thống kê của bước duyệt và số liệu bài báo: khoảng tin cậy Wilson, bootstrap, Cohen's kappa."""

import math

import numpy as np

from slopcollect.review.freeze import kappa
from slopcollect.review.rates import bootstrap_ratio, wilson


def test_wilson_known_values():
    lo, hi = wilson(50, 100)
    assert math.isclose(lo, 0.4038, abs_tol=1e-3) and math.isclose(hi, 0.5962, abs_tol=1e-3)
    assert wilson(0, 10)[0] == 0.0 and wilson(10, 10)[1] == 1.0
    assert all(math.isnan(x) for x in wilson(0, 0))


def test_bootstrap_ratio_brackets_point_estimate():
    k = np.array([1, 0, 2, 0, 1] * 40)
    n = np.array([3, 2, 4, 1, 2] * 40)
    lo, hi = bootstrap_ratio(k, n, reps=500)
    assert lo < k.sum() / n.sum() < hi


def test_kappa():
    assert kappa([("a", "a"), ("b", "b")])["kappa"] == 1.0
    r = kappa([("a", "a")] * 45 + [("a", "b")] * 5 + [("b", "a")] * 5 + [("b", "b")] * 45)
    assert r["observed"] == 0.9 and r["kappa"] == 0.8
