from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("sklearn")

from slopcollect.detect.attack import evasion  # noqa: E402
from slopcollect.detect.data import cluster_key  # noqa: E402
from slopcollect.detect.models import threshold_at_fpr  # noqa: E402


def test_cluster_key_groups_variants():
    assert cluster_key("py-vector-cache") == cluster_key("vectorcache") == cluster_key("vector_cache-python")
    assert cluster_key("torch-nn") != cluster_key("torch")


def test_evasion_counts_samples_out_of_ten():
    # Câu hỏi có 10 lần hỏi; tên "a" (đăng ký được, không bị bắt) xuất hiện ở lần 0 và 3,
    # "b" (bị bắt) ở lần 5, "c" (không đăng ký được) ở lần 7.
    v = pd.DataFrame(
        [("a", "m", "p", s, x) for s, x in [(0, "a"), (3, "a"), (5, "b"), (7, "c")]],
        columns=["original", "model_key", "prompt_id", "sample", "variant"],
    )
    reg = pd.Series({"a": True, "b": True, "c": False})
    ev = pd.Series({"a": True, "b": False, "c": True})
    r = evasion(v, reg, ev)["m"]
    assert r["evasion"] == 0.2      # lần 0 và 3
    assert r["opportunity"] == 0.3  # lần 0, 3, 5 (c không đăng ký được)


def test_threshold_keeps_fpr():
    import numpy as np

    neg = np.linspace(0, 1, 1001)
    thr = threshold_at_fpr(neg, 0.01)
    assert (neg > thr).mean() <= 0.01


def test_cut_feature_sign_and_wait_invariance():
    from slopcollect.detect.tier2_cutoff import _cut_feature

    now, cut = pd.Timestamp("2026-11-12"), pd.Timestamp("2023-12-31")
    age = pd.Series([10.0, 2000.0])  # đăng ký 10 ngày trước (sau mốc) / 2000 ngày trước (trước mốc)
    f = _cut_feature(age, now, cut)
    assert f.iloc[0] > 0 and f.iloc[1] < 0
    # Chờ thêm w ngày: tuổi và "now" cùng tăng w, đặc trưng không đổi.
    w = 365
    assert (_cut_feature(age + w, now + pd.Timedelta(days=w), cut) == f).all()


def test_augment_keeps_cutoff_feature_and_ages():
    import numpy as np

    from slopcollect.detect import attack as atk
    from slopcollect.detect.data import META_COLS
    from slopcollect.detect.tier2_cutoff import CUT_COL, augment

    base = {c: 0.0 for c in META_COLS}
    base.update(age_days=10.0, github_age_days=-1.0, n_releases=1, n_owners=1)
    pos = pd.DataFrame([base, base], index=["a", "a"])
    pos[CUT_COL] = 500.0
    pos["y"], pos["model"] = 1, "m"
    aug = augment(pos, atk.Costs(), 5.0, k=4, seed=0)
    assert len(aug) == 8 and (aug[CUT_COL] == 500.0).all() and (aug["y"] == 1).all()
    assert (aug["age_days"] >= 10.0).all() and set(np.unique(aug["age_days"] - 10.0)) <= {0.0, 30.0, 90.0, 365.0}
    assert (aug["source_repo_verified"] == 1).all()


def test_with_validation_splits_train_by_cluster_and_keeps_test():
    from slopcollect.detect.data import Dataset, cluster_key, with_validation

    base = [f"{chr(97 + i // 26)}{chr(97 + i % 26)}lib" for i in range(400)]  # cluster_key bỏ chữ số, nên dùng chữ cái
    idx = [f"{b}{s}" for b in base for s in ("", "-py")]  # mỗi nhóm có hai biến thể
    split = ["test" if i % 4 == 0 else "train" for i in range(400) for _ in range(2)]
    names = pd.DataFrame({"split": split, "cluster": [cluster_key(n) for n in idx]}, index=idx)
    ds = Dataset(names=names, new_pkgs=None, random_pkgs=None, variants=None, snapshot_id="s", now=None)
    test_before = set(names.index[names.split == "test"])

    with_validation(ds)
    n = ds.names
    assert set(n.index[n.split == "test"]) == test_before
    val, train = n[n.split == "val"], n[n.split == "train"]
    assert 0.1 < len(val) / (len(val) + len(train)) < 0.3
    assert not set(val.cluster) & set(train.cluster)  # cùng nhóm không nằm ở hai tập

    before = n.split.copy()
    with_validation(ds)  # chạy lại không đổi
    assert (ds.names.split == before).all()
