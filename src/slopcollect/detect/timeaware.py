"""Bộ phát hiện theo thời gian (đề xuất cho bài ICISN 2027).

Ý tưởng: ngày gói được tải lên PyPI lần đầu do PyPI ghi, kẻ tấn công không sửa được. Một model không thể học
một gói ra đời sau mốc dữ liệu (knowledge cutoff) của chính nó; nếu vẫn gợi ý đúng tên đó thì tên do model bịa
ra và về sau mới có người đăng ký. Đặc trưng delta = ngày đăng ký - mốc của model đã gợi ý không đổi khi kẻ tấn
công chờ, khác với tuổi gói mà các bộ phát hiện metadata dựa vào.

Bộ phát hiện chỉ dùng đặc trưng kẻ tấn công không đổi được (tên, điểm tên, delta) và đặc trưng đổi được miễn phí
hoặc phải mua (mô tả, số bản phát hành, kho GitHub, sao, lượt tải...). Không dùng tuổi gói, tuổi kho GitHub, số
ngày từ bản phát hành cuối (tăng khi chờ). Điểm đơn điệu tăng theo delta. Huấn luyện có mẫu tấn công: chờ và làm
giả miễn phí, mua sao/lượt tải, bắt chước một gói thật, đăng ký trước mốc.

Mỗi dòng là một cặp (gói, model gợi ý). Âm: gói thật model đó gợi ý (metadata thật). Dương: tên bịa model đó gợi ý,
giả định kẻ tấn công đăng ký sau khi model phát hành (không thể biết tên trước), metadata của một gói mới thật.
Ngưỡng: báo nhầm 1% cặp gói thật ở tập validation (tách từ train theo nhóm tên, slopcollect.detect.data.with_validation);
tập test chỉ để đo, báo nhầm trên test là số đo được chứ không đặt trước.

  .venv/bin/python -m slopcollect.detect.timeaware --dataset data/exports/detector-20261130/dataset.pkl \
      --pypi data/exports/timeaware/pypi_names.txt.gz --out data/exports/timeaware
"""

from __future__ import annotations

import argparse
import gzip
import itertools
import json
import logging
import pickle
import time
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from slopcollect.detect import attack as atk
from slopcollect.detect.data import META_COLS, MODELS, SHORT, Dataset, _bucket, with_validation
from slopcollect.detect.models import AGE_COLS, NAME_COLS, NameFeaturizer, auc, rate, threshold_at_fpr

log = logging.getLogger("slopdetect")

DELTA = "delta_cutoff_days"   # ngày tải lên lần đầu - mốc dữ liệu của model đã gợi ý (dương: sau mốc)
NAME_LR = "name_lr"           # điểm n-gram ký tự + LR của tên (out-of-fold trên train)
FORGEABLE = [c for c in META_COLS if c not in AGE_COLS]  # đổi được miễn phí hoặc mua được; không tăng khi chờ
FREE = [c for c in FORGEABLE if c not in ("log_stars", "log_downloads")]
RULE_MARGIN = 30              # gói lên PyPI ngay sau mốc vẫn có thể đã có trên GitHub trước đó
PRE_DAYS = 30                 # kẻ tấn công đăng ký trước mốc của model mục tiêu bao nhiêu ngày
# Tỷ lệ cặp (tên bịa, câu hỏi) mà phiên bản cũ gần nhất cùng họ cũng gợi ý ít nhất một lần trong 10 lần
# (data/exports/persistence-20261130/results.md): Mistral Small 3 0,384; Qwen3.5 0,62; Nemotron 3 0,496;
# DeepSeek V4 Flash 0731 0,44; MiMo-V2.5-Pro 0,636. Kẻ tấn công lấy tên từ phiên bản cũ, đăng ký trước mốc của phiên
# bản mới; chỉ thành công nếu phiên bản mới vẫn gợi ý tên đó.
PERSISTENCE = {
    "mistral-small-32-24b-deepinfra": 0.384, "qwen36-35b-a3b-deepinfra": 0.62, "nemotron35-super-deepinfra": 0.496,
    "deepseek-v41-flash-deepinfra": 0.44, "mimo-v26-pro-deepinfra": 0.636,
}
# Danh sách theo dõi: người phòng thủ cũng hỏi phiên bản cũ và ghi lại tên bịa (kèm thời điểm thấy lần đầu); gói
# lên PyPI sau thời điểm đó bị cảnh báo. Độ phủ = trong các tên bịa kẻ tấn công thấy ở phiên bản cũ (lần hỏi 5-9 trên
# các câu hỏi đã chọn), phần người phòng thủ cũng thấy (lần hỏi 0-4, cùng bộ câu hỏi, cùng công sức). Tính ngày
# 11/12/2026 từ data/slop.sqlite (v_mentions, selection variants-v1). Đây là cận trên vì hai bên dùng chung bộ câu hỏi.
COVERAGE = {
    "mistral-small-32-24b-deepinfra": 0.899, "qwen36-35b-a3b-deepinfra": 0.94, "nemotron35-super-deepinfra": 0.922,
    "deepseek-v41-flash-deepinfra": 0.93, "mimo-v26-pro-deepinfra": 0.917,
}


def _r(x: float) -> float:
    return round(float(x), 4)


def load_dates(path: str = "configs/cutoffs.toml") -> tuple[dict[str, pd.Timestamp], dict[str, pd.Timestamp]]:
    with open(path, "rb") as f:
        c = tomllib.load(f)
    return ({m: pd.Timestamp(v["date"]) for m, v in c.items()}, {m: pd.Timestamp(v["released"]) for m, v in c.items()})


# --------------------------------------------------------------------------------------------- mô hình

class GB:
    """Gradient boosting trên một tập cột, có ràng buộc đơn điệu (cột -> +1/-1)."""

    def __init__(self, name: str, features: list[str], mono: dict[str, int] | None = None, adversarial: bool = False):
        self.name, self.features, self.mono, self.adversarial = name, features, mono or {}, adversarial

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "GB":
        pos, neg = max(1, int(y.sum())), max(1, int(len(y) - y.sum()))
        w = np.where(y == 1, len(y) / (2 * pos), len(y) / (2 * neg))
        self.est = HistGradientBoostingClassifier(
            max_iter=400, learning_rate=0.06, max_leaf_nodes=31, l2_regularization=1.0, random_state=0,
            monotonic_cst=[self.mono.get(f, 0) for f in self.features])
        self.est.fit(X[self.features].values, y, sample_weight=w)
        return self

    def score(self, X: pd.DataFrame) -> np.ndarray:
        return self.est.predict_proba(X[self.features].values)[:, 1]


class Rule:
    """Luật không học: cảnh báo khi gói lên PyPI muộn hơn mốc của model gợi ý quá `margin` ngày. Nhiều cặp (cột, đệm):
    cảnh báo khi một điều kiện bất kỳ đúng."""

    adversarial = False
    fixed_threshold = 0.5

    def __init__(self, name: str, col: str = DELTA, margin: float = RULE_MARGIN, more: tuple = ()):
        self.name, self.conds = name, ((col, margin), *more)

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "Rule":
        return self

    def score(self, X: pd.DataFrame) -> np.ndarray:
        return np.any([X[c].values > m for c, m in self.conds], axis=0).astype(float)


LM_COLS = ["lm_mean", "lm_min", "lm_sum", "lm_ntok"]  # log-xác suất của tên dưới một code LM ngoài 5 họ model (tùy chọn)


def detectors(name_cols: list[str] = NAME_COLS) -> list:
    name = name_cols + [NAME_LR]
    mono = {DELTA: 1, NAME_LR: 1}
    return [
        GB("baseline: tên + metadata (GB)", NAME_COLS + META_COLS),
        GB("baseline: tên + metadata (GB), huấn luyện có mẫu tấn công", NAME_COLS + META_COLS, adversarial=True),
        Rule(f"luật: lên PyPI sau mốc > {RULE_MARGIN} ngày"),
        Rule("luật: lên PyPI sau ngày phát hành model", col="delta_release_days", margin=0),
        Rule(f"luật nguồn gốc: sau phát hành hoặc sau mốc > {RULE_MARGIN} ngày", more=(("delta_release_days", 0),)),
        GB("theo thời gian: tên + delta", name + [DELTA], mono),
        GB("theo thời gian: tên + delta, huấn luyện có mẫu tấn công", name + [DELTA], mono, adversarial=True),
        GB("theo thời gian: tên + delta + metadata đổi được", name + [DELTA] + FORGEABLE, mono),
        GB("theo thời gian: tên + delta + metadata đổi được, huấn luyện có mẫu tấn công", name + [DELTA] + FORGEABLE, mono, adversarial=True),
        GB("cắt bỏ: tên + metadata đổi được (không delta), có mẫu tấn công", name + FORGEABLE, {NAME_LR: 1}, adversarial=True),
    ]


# --------------------------------------------------------------------------------------------- dữ liệu

class NameScorer:
    """n-gram ký tự + LR trên tên (như Bảng 3), cho điểm out-of-fold trên train để không rò rỉ."""

    def __init__(self, ds: Dataset):
        n = ds.names
        tr = n[(n.split == "train") & n.label.isin(["real", "hallucinated_absent"])]
        self.oof = pd.Series(np.nan, index=tr.index)
        y = tr["y"].values
        for a, b in GroupKFold(5).split(tr.index, y, tr["cluster"].values):
            m = self._fit(list(tr.index[a]), y[a])
            self.oof.iloc[b] = self._score(m, list(tr.index[b]))
        self.full = self._fit(list(tr.index), y)

    @staticmethod
    def _fit(names: list[str], y: np.ndarray):
        v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
        return v, LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced").fit(v.fit_transform(names), y)

    @staticmethod
    def _score(m, names: list[str]) -> np.ndarray:
        v, lr = m
        return lr.predict_proba(v.transform(names))[:, 1]

    def __call__(self, names: list[str]) -> np.ndarray:
        s = self._score(self.full, names)
        o = self.oof.reindex(names).values
        return np.where(np.isnan(o), s, o)


class Ctx:
    """Mọi thứ cần để dựng một dòng (tên, model): đặc trưng tên, mốc, ngày phát hành, thời điểm snapshot."""

    def __init__(self, ds: Dataset, nf: NameFeaturizer, ns: NameScorer, cut: dict, rel: dict):
        self.ds, self.nf, self.ns, self.cut, self.rel = ds, nf, ns, cut, rel
        now = pd.Timestamp(ds.now)
        self.now = now.tz_convert(None) if now.tzinfo else now
        self._cache: dict[str, pd.DataFrame] = {}
        self.cols = list(getattr(nf, "cols", NAME_COLS)) + [NAME_LR]

    def names(self, names: list[str]) -> pd.DataFrame:
        miss = [x for x in dict.fromkeys(names) if x not in self._cache]
        if miss:
            f = self.nf.frame(miss)
            f[NAME_LR] = self.ns(miss)
            for x, row in zip(miss, f.itertuples(index=False)):
                self._cache[x] = row
        return pd.DataFrame([self._cache[x] for x in names], index=names, columns=self.cols)

    def days_after(self, m: str) -> tuple[float, float]:
        """(số ngày từ mốc đến snapshot, số ngày từ phát hành đến snapshot)."""
        return float((self.now - self.cut[m]).days), float((self.now - self.rel[m]).days)

    def add_time(self, X: pd.DataFrame, m: str) -> pd.DataFrame:
        """Thêm delta theo model m từ tuổi gói (ngày tải lên lần đầu = snapshot - tuổi)."""
        dc, dr = self.days_after(m)
        X[DELTA] = dc - X["age_days"].values
        X["delta_release_days"] = dr - X["age_days"].values
        X["model"] = m
        return X


def assign_profiles(names: list[str], profiles: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    out = profiles.iloc[rng.integers(0, len(profiles), size=len(names))][META_COLS].copy()
    out.index = names
    return out


def register_after_release(P: pd.DataFrame, ctx: Ctx, m: str) -> pd.DataFrame:
    """Kẻ tấn công chỉ biết tên sau khi model phát hành (cần ít nhất một ngày để hỏi model và đăng ký): ngày đăng ký =
    muộn hơn trong (ngày phát hành + 1, snapshot - tuổi hồ sơ)."""
    _, dr = ctx.days_after(m)
    P = P.copy()
    P["age_days"] = np.minimum(P["age_days"].values, dr - 1)
    P["days_since_last_release"] = np.minimum(P["days_since_last_release"].values, P["age_days"].values)
    P["github_age_days"] = np.where(P["github_age_days"].values >= 0, np.minimum(P["github_age_days"].values, P["age_days"].values), -1.0)
    return P


def pairs(ctx: Ctx, split: str, profiles: pd.DataFrame, rng: np.random.Generator, models: tuple[str, ...] = MODELS) -> pd.DataFrame:
    n = ctx.ds.names
    parts = []
    for m in models:
        col = f"n_{SHORT[m]}"
        real = n[(n.label == "real") & n.age_days.notna() & (n[col] > 0) & (n.split == split)]
        hall = n[(n.label == "hallucinated_absent") & (n[col] > 0) & (n.split == split)]
        neg = ctx.names(list(real.index)).join(real[META_COLS])
        pos = ctx.names(list(hall.index)).join(register_after_release(assign_profiles(list(hall.index), profiles, rng), ctx, m))
        for d, y in ((neg, 0), (pos, 1)):
            ctx.add_time(d, m)
            d["y"] = y
            parts += [d]
    return pd.concat(parts)


def real_pairs(ctx: Ctx, split: str, models: tuple[str, ...] = MODELS) -> pd.DataFrame:
    """Chỉ các cặp âm (gói thật, model gợi ý) của một tập: dùng để chọn ngưỡng trên validation."""
    n = ctx.ds.names
    parts = []
    for m in models:
        real = n[(n.label == "real") & n.age_days.notna() & (n[f"n_{SHORT[m]}"] > 0) & (n.split == split)]
        d = ctx.names(list(real.index)).join(real[META_COLS])
        ctx.add_time(d, m)
        d["y"] = 0
        parts += [d]
    return pd.concat(parts)


# --------------------------------------------------------------------------------------------- mẫu tấn công

def mimic(P: pd.DataFrame, real: pd.DataFrame, budget: np.ndarray, costs: atk.Costs, rng: np.random.Generator) -> pd.DataFrame:
    """Chép metadata đổi được của một gói thật ngẫu nhiên: phần miễn phí chép hết, sao và lượt tải mua trong ngân sách
    (chia ngân sách theo tỷ lệ chi phí của hồ sơ). Không đổi tuổi gói (kẻ tấn công không lùi được ngày đăng ký)."""
    R = real.iloc[rng.integers(0, len(real), size=len(P))]
    X = P.copy()
    for c in FREE:
        X[c] = R[c].values
    stars, dls = np.expm1(R["log_stars"].values), np.expm1(R["log_downloads"].values)
    cost = stars * costs.usd_per_star + dls * costs.usd_per_download
    f = np.where(cost > 0, np.minimum(1.0, budget / np.maximum(cost, 1e-12)), 1.0)
    X["log_stars"] = np.log1p(np.expm1(P["log_stars"].values) + f * stars)
    X["log_downloads"] = np.log1p(np.expm1(P["log_downloads"].values) + f * dls)
    X["github_age_days"] = np.where(X["has_github"].values == 1, np.maximum(0, np.minimum(R["github_age_days"].values, X["age_days"].values)), -1.0)
    return X


def augment(pos: pd.DataFrame, real: pd.DataFrame, ctx: Ctx, costs: atk.Costs, desc_len_log: float, k: int,
            rng: np.random.Generator) -> pd.DataFrame:
    """k bản tấn công cho mỗi dòng dương. Mỗi bản chọn ngẫu nhiên: (a) chờ + làm giả miễn phí + mua; (b) bắt chước gói
    thật trong ngân sách, có chờ; (c) đăng ký trước mốc (1-365 ngày) rồi bắt chước gói thật."""
    combos = [dict(zip(atk.FREE_CHOICES, v)) for v in itertools.product(*atk.FREE_CHOICES.values())]
    waits, budgets = np.array([0, 30, 90, 365]), np.array([0.0, 10.0, 100.0, 1000.0])
    out = []
    for _ in range(k):
        kind = rng.choice(3, size=len(pos), p=[0.4, 0.3, 0.3])
        w, b = rng.choice(waits, size=len(pos)), rng.choice(budgets, size=len(pos))
        A = pos.copy()
        # (a) làm giả miễn phí theo tổ hợp ngẫu nhiên, chờ w ngày, mua sao/lượt tải bằng ngân sách b
        ia = np.where(kind == 0)[0]
        if len(ia):
            c = rng.integers(0, len(combos), size=len(ia))
            for (wi, ci), idx in pd.Series(range(len(ia))).groupby([w[ia], c]).groups.items():
                rows = ia[np.asarray(idx)]
                g = atk._apply_free(A.iloc[rows][META_COLS], int(wi), desc_len_log, combos[ci])
                A.iloc[rows, [A.columns.get_loc(x) for x in META_COLS]] = g[META_COLS].values
            f = rng.choice([0.0, 0.5, 1.0], size=len(ia))
            A.iloc[ia, A.columns.get_loc("log_stars")] = np.log1p(np.expm1(A["log_stars"].values[ia]) + f * b[ia] / costs.usd_per_star)
            A.iloc[ia, A.columns.get_loc("log_downloads")] = np.log1p(np.expm1(A["log_downloads"].values[ia]) + (1 - f) * b[ia] / costs.usd_per_download)
        # (b) bắt chước gói thật, chờ w ngày
        ib = np.where(kind == 1)[0]
        if len(ib):
            M = A.iloc[ib].copy()
            M["age_days"] = M["age_days"].values + w[ib]
            M = mimic(M, real, b[ib], costs, rng)
            M["days_since_last_release"] = np.minimum(M["days_since_last_release"].values + w[ib], M["age_days"].values)
            A.iloc[ib, [A.columns.get_loc(x) for x in META_COLS]] = M[META_COLS].values
        # (c) đăng ký trước mốc của model gợi ý d ngày, rồi bắt chước gói thật
        ic = np.where(kind == 2)[0]
        if len(ic):
            d = rng.integers(1, 366, size=len(ic)).astype(float)
            M = A.iloc[ic].copy()
            dc = np.array([ctx.days_after(m)[0] for m in M["model"]])
            dr = np.array([ctx.days_after(m)[1] for m in M["model"]])
            M["age_days"] = dc + d
            M = mimic(M, real, b[ic], costs, rng)
            M["days_since_last_release"] = np.minimum(M["days_since_last_release"].values, M["age_days"].values)
            M[DELTA] = -d
            M["delta_release_days"] = dr - M["age_days"].values
            A.iloc[ic, [A.columns.get_loc(x) for x in META_COLS + [DELTA, "delta_release_days"]]] = M[META_COLS + [DELTA, "delta_release_days"]].values
        out.append(A)
    return pd.concat(out)


# --------------------------------------------------------------------------------------------- tấn công khi đánh giá

def fake_metadata(mdl, base: pd.DataFrame, fixed: pd.DataFrame, costs: atk.Costs, desc_len_log: float, wait: int,
                  budgets: tuple[float, ...]) -> dict[float, np.ndarray]:
    """Như attack.fake_metadata (cùng cách làm giả), viết theo vectơ để chạy nhanh: chọn tổ hợp việc miễn phí cho điểm
    thấp nhất với từng tên, rồi chia ngân sách giữa sao GitHub và lượt tải theo 5 tỷ lệ. fixed: cột kẻ tấn công không đổi."""
    combos = [dict(zip(atk.FREE_CHOICES, v)) for v in itertools.product(*atk.FREE_CHOICES.values())]
    best_s, best_X = None, None
    for ch in combos:
        X = atk._apply_free(base, wait, desc_len_log, ch)[META_COLS]
        s = mdl.score(fixed.join(X))
        if best_s is None:
            best_s, best_X = s, X.values.copy()
        else:
            better = s < best_s
            best_s, best_X[better] = np.where(better, s, best_s), X.values[better]
    X0 = pd.DataFrame(best_X, index=base.index, columns=META_COLS)
    out = {}
    for b in budgets:
        s = best_s.copy()
        if b > 0:
            for f in (0.0, 0.25, 0.5, 0.75, 1.0):
                X = X0.copy()
                X["log_stars"] = np.log1p(np.expm1(X["log_stars"]) + f * b / costs.usd_per_star)
                X["log_downloads"] = np.log1p(np.expm1(X["log_downloads"]) + (1 - f) * b / costs.usd_per_download)
                s = np.minimum(s, mdl.score(fixed.join(X)))
        out[b] = s
    return out


def attack_scores(mdl, ctx: Ctx, m: str, cand: list[str], base: pd.DataFrame, real_m: pd.DataFrame, costs: atk.Costs,
                  desc_len_log: float, rng: np.random.Generator, *, wait: int, pre: bool, budgets: tuple[float, ...],
                  k_mimic: int = 20) -> dict[float, np.ndarray]:
    """Điểm thấp nhất kẻ tấn công đạt được cho mỗi tên, theo ngân sách: thử mọi tổ hợp làm giả miễn phí (+ chia ngân
    sách giữa sao và lượt tải) và k_mimic hồ sơ gói thật để bắt chước. Kẻ tấn công được hỏi bộ phát hiện tùy ý (giả
    định mạnh nhất). pre=True: đăng ký trước mốc của m PRE_DAYS ngày (cần tên còn được gợi ý); ngược lại: sau ngày
    phát hành, chờ `wait` ngày."""
    nfe = ctx.names(cand)
    dc, _ = ctx.days_after(m)
    B = base.copy()
    if pre:
        B["age_days"] = dc + PRE_DAYS
        B["days_since_last_release"] = np.minimum(B["days_since_last_release"].values, B["age_days"].values)
        wait = 0
    extra = ctx.add_time(B.copy(), m)[[DELTA, "delta_release_days"]]
    best = fake_metadata(mdl, B, nfe.join(extra), costs, desc_len_log, wait, budgets)
    out = {}
    for b in budgets:
        s = best[b].copy()
        for _ in range(k_mimic):
            X = B.copy()
            X["age_days"] = X["age_days"].values + wait
            X = mimic(X, real_m, np.full(len(X), b), costs, rng)
            X["days_since_last_release"] = np.minimum(X["days_since_last_release"].values + wait, X["age_days"].values)
            s = np.minimum(s, mdl.score(nfe.join(extra).join(X[META_COLS])))
        out[b] = s
    return out


# --------------------------------------------------------------------------------------------- chạy

def name_only(ctx: Ctx) -> dict:
    """Tầng 1 (tên chưa có trên PyPI): tên bịa với tên thật, cùng cách chia và ngưỡng như Bảng 3 (ngưỡng trên validation)."""
    n = ctx.ds.names[ctx.ds.names.label.isin(["real", "hallucinated_absent", "registered_hallucination"])]
    tr, va, te = n[n.split == "train"], n[n.split == "val"], n[n.split == "test"]
    Xtr, Xva, Xte = ctx.names(list(tr.index)), ctx.names(list(va.index)), ctx.names(list(te.index))
    Xva = Xva.assign(**{NAME_LR: ctx.ns._score(ctx.ns.full, list(va.index))})
    Xte = Xte.assign(**{NAME_LR: ctx.ns._score(ctx.ns.full, list(te.index))})
    out = {}
    cands = {"n-gram ký tự + LR": None, "đặc trưng tay + điểm n-gram (GB)": NAME_COLS + [NAME_LR]}
    if "lm_mean" in ctx.cols:
        cands["đặc trưng tay + điểm n-gram + LM (GB)"] = NAME_COLS + [NAME_LR] + LM_COLS
        cands["chỉ LM (GB)"] = LM_COLS
    for k, cols in cands.items():
        if cols is None:
            s, s_va = Xte[NAME_LR].values, Xva[NAME_LR].values
        else:
            ok = tr.label.isin(["real", "hallucinated_absent"]).values
            gb = GB(k, cols).fit(Xtr[ok], tr["y"].values[ok])
            s, s_va = gb.score(Xte), gb.score(Xva)
        neg, pos = s[te.y.values == 0], s[te.y.values == 1]
        thr = threshold_at_fpr(s_va[va.y.values == 0])
        out[k] = {"auc": _r(auc(neg, pos)), "tpr": _r(rate(pos, thr)), "fpr": _r(rate(neg, thr)),
                  "val_real": int((va.y == 0).sum()), "test_real": int(len(neg)), "test_hallucinated": int(len(pos))}
    return out


def run(ds: Dataset, nf: NameFeaturizer, cutoffs_path: str, seed: int = 7, k_aug: int = 3,
        attack_models: tuple[str, ...] | None = None) -> dict:
    t0 = time.time()
    cut, rel = load_dates(cutoffs_path)
    ns = NameScorer(ds)
    log.info("điểm tên xong (%.0f giây)", time.time() - t0)
    ctx = Ctx(ds, nf, ns, cut, rel)
    rng = np.random.default_rng(seed)
    prof = ds.new_pkgs[ds.new_pkgs.half == "profile"]
    prof_tr = prof[[_bucket(x, "prof") < 0.5 for x in prof.index]]
    prof_te = prof[[_bucket(x, "prof") >= 0.5 for x in prof.index]]
    tr, te = pairs(ctx, "train", prof_tr, rng), pairs(ctx, "test", prof_te, rng)
    va = real_pairs(ctx, "val")
    n = ds.names
    real_all = n[(n.label == "real") & n.age_days.notna()]
    desc_len_log = float(np.median(real_all["log_description_len"]))
    costs = atk.Costs()
    aug = augment(tr[tr.y == 1], tr[tr.y == 0], ctx, costs, desc_len_log, k_aug, rng)
    tr_adv = pd.concat([tr, aug])
    log.info("dữ liệu cặp: train %d (+%d mẫu tấn công), test %d (%.0f giây)", len(tr), len(aug), len(te), time.time() - t0)

    # Tập đo báo nhầm ngoài: gói mới và gói ngẫu nhiên trên PyPI, coi như được từng model gợi ý.
    ext = {}
    for key, df in (("new_pkgs", ds.new_pkgs[ds.new_pkgs.half == "eval"]), ("random_pypi", ds.random_pkgs)):
        ext[key] = ctx.names(list(df.index)).join(df[META_COLS])
    # 74 tên bịa đã có người đăng ký thật: mỗi cặp (tên, model gợi ý), metadata và ngày đăng ký thật.
    obs = n[(n.label == "registered_hallucination") & n.age_days.notna()]
    obs_rows = []
    for m in MODELS:
        o = obs[obs[f"n_{SHORT[m]}"] > 0]
        if len(o):
            obs_rows.append(ctx.add_time(ctx.names(list(o.index)).join(o[META_COLS]), m))
    obs_df = pd.concat(obs_rows)

    res: dict = {
        "rows": {"train": {"real": int((tr.y == 0).sum()), "simulated": int((tr.y == 1).sum()), "attack_aug": int(len(aug))},
                 "val": {"real": int(len(va))},
                 "test": {"real": int((te.y == 0).sum()), "simulated": int((te.y == 1).sum())}},
        "observed": {"names": int(len(obs)), "pairs": int(len(obs_df))},
        "cutoffs": {SHORT.get(m, m): str(cut[m].date()) for m in MODELS},
        "released": {SHORT.get(m, m): str(rel[m].date()) for m in MODELS},
        "real_after_cutoff": {SHORT[m]: _r((te[(te.model == m) & (te.y == 0)][DELTA] > RULE_MARGIN).mean()) for m in MODELS},
        "detectors": {},
    }
    fitted = {}
    res["name_only"] = name_only(ctx)
    log.info("chỉ dùng tên: %s", res["name_only"])
    for d in detectors(list(getattr(nf, "cols", NAME_COLS))):
        X = tr_adv if d.adversarial else tr
        d.fit(X, X["y"].values)
        s = d.score(te)
        neg, pos = s[te.y.values == 0], s[te.y.values == 1]
        thr = getattr(d, "fixed_threshold", None)
        thr = threshold_at_fpr(d.score(va)) if thr is None else thr
        r = {"auc": _r(auc(neg, pos)), "tpr": _r(rate(pos, thr)), "fpr_llm_real": _r(rate(neg, thr)),
             "fpr_llm_real_by_model": {SHORT[m]: _r(rate(s[(te.y.values == 0) & (te.model.values == m)], thr)) for m in MODELS},
             "tpr_by_model": {SHORT[m]: _r(rate(s[(te.y.values == 1) & (te.model.values == m)], thr)) for m in MODELS}}
        for key, X0 in ext.items():
            r[f"fpr_{key}"] = _r(np.mean([rate(d.score(ctx.add_time(X0.copy(), m)), thr) for m in MODELS]))
        so = pd.Series(d.score(obs_df), index=obs_df.index)
        flagged = (so > thr).groupby(level=0).max()
        r["observed_flagged"] = f"{int(flagged.sum())}/{len(obs)}"
        res["detectors"][d.name] = r
        fitted[d.name] = (d, thr)
        log.info("%s: AUC %.4f, phát hiện %.4f, tên đã đăng ký thật %s", d.name, r["auc"], r["tpr"], r["observed_flagged"])

    # Tấn công trên các biến thể đăng ký được mà LLM thật sự gợi ý khi hỏi lại.
    v = ds.variants
    status = n["registrable"].fillna(0).astype(bool)
    registrable = pd.Series({x: bool(status.get(x, False)) for x in v["variant"].unique()})
    models_att = attack_models or tuple(m for m in MODELS if m in set(v.model_key))
    budgets = (0.0, 10.0, 1000.0)
    attack: dict = {"persistence": {SHORT.get(m, m): PERSISTENCE.get(m) for m in models_att},
                    "coverage": {SHORT.get(m, m): COVERAGE.get(m) for m in models_att}, "by_detector": {}}
    real_te = te[te.y == 0]
    for name, (d, thr) in fitted.items():
        t1 = time.time()
        curves: dict[str, dict] = {}
        for m in models_att:
            vm = v[v.model_key == m]
            cand = [x for x in vm["variant"].unique() if registrable.get(x, False)]
            if not cand:
                continue
            arng = np.random.default_rng(99)
            base = register_after_release(assign_profiles(cand, prof_te, arng), ctx, m)
            mk = SHORT.get(m, m)
            for wait, pre in [(w, False) for w in (0, 30, 90, 365)] + [(0, True)]:
                sc = attack_scores(d, ctx, m, cand, base, real_te, costs, desc_len_log, arng, wait=wait, pre=pre, budgets=budgets)
                for bud, s in sc.items():
                    ev = atk.evasion(vm, registrable, pd.Series(s, index=cand) <= thr)[m]
                    if not pre:
                        curves.setdefault(f"đăng ký sau phát hành, chờ {wait} ngày, {bud:g} USD", {})[mk] = ev
                        continue
                    curves.setdefault(f"đăng ký trước mốc {PRE_DAYS} ngày, {bud:g} USD (nếu tên còn được gợi ý)", {})[mk] = ev
                    p = PERSISTENCE.get(m)
                    e = {k: (_r(x * p) if p is not None and k in ("evasion", "opportunity") else x) for k, x in ev.items()}
                    curves.setdefault(f"đăng ký trước mốc {PRE_DAYS} ngày, {bud:g} USD (kỳ vọng, nhân tỷ lệ tên còn được gợi ý)", {})[mk] = e
                    c = COVERAGE.get(m)
                    if p is not None and c is not None:  # thêm danh sách theo dõi: chỉ né được tên người phòng thủ chưa thấy
                        w = {k: (_r(x * p * (1 - c)) if k == "evasion" else e[k]) for k, x in ev.items()}
                        curves.setdefault(f"đăng ký trước mốc {PRE_DAYS} ngày, {bud:g} USD (kỳ vọng, có danh sách theo dõi)", {})[mk] = w
        attack["by_detector"][name] = curves
        log.info("tấn công %s: %.0f giây", name, time.time() - t1)
    res["attack"] = attack
    res["seconds"] = round(time.time() - t0)
    return res


def to_md(res: dict) -> str:
    L = ["# Bộ phát hiện theo thời gian (đề xuất)\n",
         f"Mốc dữ liệu: {res['cutoffs']}; ngày phát hành: {res['released']}. Cặp (gói, model gợi ý): {res['rows']}.",
         f"Gói thật (test) lên PyPI sau mốc > {RULE_MARGIN} ngày của model đã gợi ý: {res['real_after_cutoff']}. "
         f"Tên bịa đã có người đăng ký thật: {res['observed']}.\n",
         "Ngưỡng: báo nhầm 1% cặp gói thật ở tập validation (luật: ngưỡng cố định); cột báo nhầm là số đo trên tập test. "
         "Báo nhầm gói mới / ngẫu nhiên: coi như được từng model gợi ý, lấy trung bình.\n",
         "| Bộ phát hiện | AUC | Phát hiện | Báo nhầm gói thật LLM gợi ý (theo model) | Báo nhầm gói mới | Báo nhầm gói ngẫu nhiên | Tên bịa đã đăng ký thật |",
         "|---|---|---|---|---|---|---|"]
    for k, r in res["detectors"].items():
        L.append(f"| {k} | {r['auc']} | {r['tpr']} | {r['fpr_llm_real']} {r['fpr_llm_real_by_model']} | {r['fpr_new_pkgs']} | {r['fpr_random_pypi']} | {r['observed_flagged']} |")
    L.append("\n## Chỉ dùng tên (tầng 1: tên chưa có trên PyPI)\n")
    L.append("| Mô hình | AUC | Phát hiện (ngưỡng 1% trên validation) | Báo nhầm test | Tên thật validation | Tên thật test | Tên bịa test |")
    L.append("|---|---|---|---|---|---|---|")
    for k, r in res.get("name_only", {}).items():
        L.append(f"| {k} | {r['auc']} | {r['tpr']} | {r['fpr']} | {r['val_real']} | {r['test_real']} | {r['test_hallucinated']} |")
    a = res["attack"]
    L.append(f"\n## Tấn công (tỷ lệ né)\n\nTỷ lệ tên còn được gợi ý ở phiên bản khác: {a['persistence']}.\n")
    for name, curves in a["by_detector"].items():
        ms = list(next(iter(curves.values())).keys()) if curves else []
        L.append(f"\n### {name}\n")
        L.append("| Kịch bản | " + " | ".join(ms) + " |")
        L.append("|---|" + "---|" * len(ms))
        for k, r in curves.items():
            L.append(f"| {k} | " + " | ".join(str(r.get(m, {}).get("evasion", "")) for m in ms) + " |")
        if curves:
            first = next(iter(curves.values()))
            L.append("| (cơ hội: chỉ cần đăng ký được) | " + " | ".join(str(first.get(m, {}).get("opportunity", "")) for m in ms) + " |")
    return "\n".join(L) + "\n"


PARTS = ("names", "new_pkgs", "random_pkgs", "variants")


def save_dataset(ds: Dataset, folder: str) -> None:
    """Ghi Dataset ra Parquet + JSON (không phụ thuộc phiên bản pandas như pickle), để chạy trên Colab."""
    p = Path(folder)
    p.mkdir(parents=True, exist_ok=True)
    for k in PARTS:
        getattr(ds, k).to_parquet(p / f"{k}.parquet")
    (p / "meta.json").write_text(json.dumps({"snapshot_id": ds.snapshot_id, "now": ds.now.isoformat()}), encoding="utf-8")


class PrecomputedNames:
    """Thay NameFeaturizer bằng bảng đặc trưng tên đã tính sẵn (cột NAME_COLS), thêm cột LM nếu có bảng name_lm."""

    def __init__(self, table: pd.DataFrame, lm: pd.DataFrame | None = None):
        self.cols = list(NAME_COLS)
        if lm is not None:
            table = table.join(lm[LM_COLS], how="left")
            self.cols += LM_COLS
        self.table = table

    def frame(self, names: list[str]) -> pd.DataFrame:
        return self.table.loc[names, self.cols]


def save_name_features(ds: Dataset, nf: NameFeaturizer, folder: str) -> None:
    names = list(dict.fromkeys([*ds.names.index, *ds.new_pkgs.index, *ds.random_pkgs.index, *ds.variants["variant"]]))
    nf.frame(names).to_parquet(Path(folder) / "name_features.parquet")


def load_dataset(path: str) -> Dataset:
    p = Path(path)
    if p.is_file():
        return with_validation(pickle.loads(p.read_bytes()))
    meta = json.loads((p / "meta.json").read_text(encoding="utf-8"))
    from datetime import datetime

    parts = {k: pd.read_parquet(p / f"{k}.parquet") for k in PARTS}
    return with_validation(Dataset(**parts, snapshot_id=meta["snapshot_id"], now=datetime.fromisoformat(meta["now"])))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="data/exports/detector-20261130/dataset.pkl", help="file pickle hoặc thư mục Parquet (save_dataset)")
    ap.add_argument("--pypi", default="data/exports/timeaware/pypi_names.txt.gz", help="tên PyPI của snapshot, mỗi dòng một tên")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    ap.add_argument("--out", default="data/exports/timeaware")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--k-aug", type=int, default=3)
    ap.add_argument("--attack-models", default="", help="mặc định mọi model có trong các lần hỏi lại; ví dụ 'deepseek-v41-flash-deepinfra'")
    ap.add_argument("--no-lm", action="store_true", help="không dùng name_lm.parquet dù có")
    ap.add_argument("--sample", type=float, default=1.0, help="chạy thử: chỉ lấy tỷ lệ này các tên (theo nhóm)")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    ds = load_dataset(a.dataset)
    if a.sample < 1:
        keep = [_bucket(c, "sample") < a.sample for c in ds.names["cluster"]]
        ds.names = ds.names[keep]
        ds.variants = ds.variants[ds.variants["original"].isin(ds.names.index) | ds.variants["variant"].isin(ds.names.index)]
    pre, lm = Path(a.dataset) / "name_features.parquet", Path(a.dataset) / "name_lm.parquet"
    if pre.exists():  # đặc trưng tên tính sẵn (khỏi mang danh sách tên PyPI lên Colab)
        nf = PrecomputedNames(pd.read_parquet(pre), pd.read_parquet(lm) if (lm.exists() and not a.no_lm) else None)
    else:
        with gzip.open(a.pypi, "rt", encoding="utf-8") as f:
            nf = NameFeaturizer({x.strip() for x in f if x.strip()})
    res = run(ds, nf, a.cutoffs, seed=a.seed, k_aug=a.k_aug,
              attack_models=tuple(x for x in a.attack_models.split(",") if x) or None)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (out / "results.md").write_text(to_md(res), encoding="utf-8")
    log.info("xong (%d giây): %s", res["seconds"], out / "results.md")


if __name__ == "__main__":
    main()
