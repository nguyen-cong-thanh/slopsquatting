"""Đánh giá bổ sung cho bài ICISN 2027 theo góp ý lần hai của thầy Thọ (21/12/2026), mục B1, B2, B5.

Dùng lại đúng dữ liệu, mô hình, seed và ngưỡng của các lần chạy trong bài (data/exports/detector-5f-val/base cho các bộ
phát hiện trên tên, slopcollect.detect.timeaware cho luật nguồn gốc); không chỉnh ngưỡng trên tập test.

  B1  Kết quả theo nhóm tuổi gói (0-30, 31-90, 91-365, >365 ngày tại snapshot 12/11/2026) cho bộ phát hiện metadata và
      luật nguồn gốc, kèm phép so khớp tuổi (mỗi tên ảo giác đã bị đăng ký lấy các gói thật gần tuổi nhất làm âm).
  B2  TP/FP/FN/TN của từng bộ phát hiện, ghi đơn vị (tên hay cặp tên-model); bảng 380 cảnh báo của luật trên tên đã có
      trên PyPI, tính lại từ CSDL (mọi cách trích tên, nhãn rules-v3-5f).
  B5  Precision/Recall/F1 trên 232 gói đã chấm theo nội dung (review/doc-lap/nhan-chot.csv), dương = "Đáng ngờ",
      bỏ các gói "Chưa xác định". Gói thuộc tập train của bộ phát hiện học được cho điểm out-of-fold (5 nhóm theo cụm tên).

  PYTHONPATH=src .venv/bin/python -m slopcollect.detect.extra_eval --out data/exports/extra-eval-20261222
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sqlite3
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from slopcollect.detect import timeaware as ta
from slopcollect.detect.__main__ import assign_profiles
from slopcollect.detect.data import META_COLS, MODELS, SHORT, _bucket, metadata_frame
from slopcollect.detect.models import NameFeaturizer, auc, rate, threshold_at_fpr, tier2_models

log = logging.getLogger("slopdetect")

BINS = [(0, 30, "0-30"), (31, 90, "31-90"), (91, 365, "91-365"), (366, math.inf, ">365")]
META_DETECTORS = ("chỉ metadata (GB)", "tên + metadata (GB)", "tên + metadata trừ tuổi (GB)")
EN = {"chỉ metadata (GB)": "Metadata only (GB)", "tên + metadata (GB)": "Name + metadata (GB)",
      "tên + metadata trừ tuổi (GB)": "Name + metadata, no age (GB)", "name_lr": "Name only, n-gram + LR",
      "rule": "Provenance rule"}
SEED = 7
MATCH_K = 20


def wilson(x: int, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [float("nan"), float("nan")]
    p = x / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(100 * (c - r), 1), round(100 * (c + r), 1)]


def age_bin(a: float) -> str | None:
    if a is None or (isinstance(a, float) and math.isnan(a)):
        return None
    for lo, hi, k in BINS:
        if lo <= math.floor(a) <= hi:
            return k
    return None


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else float("nan")
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(100 * p, 1), "precision_ci": wilson(tp, tp + fp),
            "recall": round(100 * r, 1), "recall_ci": wilson(tp, tp + fn), "f1": round(f, 3)}


class Tier2:
    """Dựng lại tập huấn luyện của tầng 2 (slopcollect.detect.__main__.tier2) với cùng seed, để huấn luyện lại đúng các
    mô hình đã báo cáo và cho điểm out-of-fold."""

    def __init__(self, ds, nf):
        n = ds.names
        prof = ds.new_pkgs[ds.new_pkgs.half == "profile"]
        prof_tr = prof[[_bucket(x, "prof") < 0.5 for x in prof.index]]
        prof_te = prof[[_bucket(x, "prof") >= 0.5 for x in prof.index]]
        real = n[(n.label == "real") & n.age_days.notna()]
        hall = n[n.label == "hallucinated_absent"]
        vr = real[real.split == "val"]
        self.val_X = nf.frame(list(vr.index)).join(vr[META_COLS])

        def build(split, profiles, s):
            r, h = real[real.split == split], hall[hall.split == split]
            neg = nf.frame(list(r.index)).join(r[META_COLS])
            pos = nf.frame(list(h.index)).join(assign_profiles(list(h.index), profiles, s))
            neg["y"], pos["y"] = 0, 1
            return pd.concat([neg, pos])

        self.tr, self.te = build("train", prof_tr, SEED), build("test", prof_te, SEED + 1)
        self.tr["cluster"] = [n.at[x, "cluster"] for x in self.tr.index]
        self.models, self.thr = {}, {}
        for m in tier2_models():
            if m.name not in META_DETECTORS:
                continue
            m.fit(self.tr, self.tr["y"].values)
            self.models[m.name], self.thr[m.name] = m, threshold_at_fpr(m.score(self.val_X))

    def oof(self, name: str, X: pd.DataFrame) -> np.ndarray:
        """Điểm cho X; dòng nào có tên nằm trong tập train thì lấy điểm out-of-fold (mô hình không thấy tên đó)."""
        m = self.models[name]
        s = m.score(X)
        tr = self.tr
        idx = np.where(np.isin(X.index, tr.index))[0]
        if len(idx):
            for a, b in GroupKFold(5).split(tr.index, tr["y"].values, tr["cluster"].values):
                held = set(tr.index[b])
                rows = [i for i in idx if X.index[i] in held]
                if not rows:
                    continue
                mm = type(m)(m.name, m.kind, m.features).fit(tr.iloc[a], tr["y"].values[a])
                s[rows] = mm.score(X.iloc[rows])
        return s


def rule_flag(age: pd.Series, sugg: pd.DataFrame, now: pd.Timestamp, cut: dict, rel: dict) -> pd.Series:
    """Luật nguồn gốc theo tên: có ít nhất một model hiện hành đã gợi ý mà gói lên PyPI sau ngày phát hành của model hoặc
    sau mốc + 30 ngày (T_package = max_m T(p, m))."""
    first = now - pd.to_timedelta(age, unit="D")
    f = pd.Series(False, index=age.index)
    for m in MODELS:
        s = sugg[f"n_{SHORT[m]}"] > 0
        f |= s & ((first > rel[m]) | (first > cut[m] + pd.Timedelta(days=ta.RULE_MARGIN)))
    return f & age.notna()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="data/exports/detector-5f-20261212/dataset")
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    ap.add_argument("--labels", default="review/doc-lap/nhan-chot.csv")
    ap.add_argument("--key", default="data/review/doc-lap/key.csv")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ds = ta.load_dataset(a.dataset)
    nf = ta.PrecomputedNames(pd.read_parquet(Path(a.dataset) / "name_features.parquet"))
    cut, rel = ta.load_dates(a.cutoffs)
    now = pd.Timestamp(ds.now)
    now = now.tz_convert(None) if now.tzinfo else now
    n = ds.names
    res: dict = {"snapshot": str(now), "bins": [b[2] for b in BINS]}

    # ---------------------------------------------------------------- huấn luyện lại (giống bài)
    t2 = Tier2(ds, nf)
    ns = ta.NameScorer(ds)
    ctx = ta.Ctx(ds, nf, ns, cut, rel)
    va = n[(n.split == "val") & n.label.isin(["real", "hallucinated_absent", "registered_hallucination"])]
    thr_lr = threshold_at_fpr(ns._score(ns.full, list(va[va.y == 0].index)))
    obs = n[(n.label == "registered_hallucination") & n.age_days.notna()]
    Xobs = nf.frame(list(obs.index)).join(obs[META_COLS])
    rule_obs = rule_flag(obs.age_days, obs, now, cut, rel)
    res["reproduce"] = {EN[k]: f"{int((t2.models[k].score(Xobs) > t2.thr[k]).sum())}/{len(obs)}" for k in META_DETECTORS}
    res["reproduce"]["rule"] = f"{int(rule_obs.sum())}/{len(obs)}"
    log.info("tái lập: %s (%.0f giây)", res["reproduce"], time.time() - t0)

    # ---------------------------------------------------------------- B2: TP/FP/FN/TN
    cm = []
    te_n = n[(n.split == "test") & n.label.isin(["real", "hallucinated_absent", "registered_hallucination"])]
    s = ns._score(ns.full, list(te_n.index))
    pos, neg = s[te_n.y.values == 1], s[te_n.y.values == 0]
    cm.append({"detector": EN["name_lr"], "unit": "names", "pos": len(pos), "neg": len(neg),
               "tp": int((pos > thr_lr).sum()), "fp": int((neg > thr_lr).sum()), "auc": round(auc(neg, pos), 4)})
    for k in META_DETECTORS:
        m, thr = t2.models[k], t2.thr[k]
        sc = m.score(t2.te)
        p_, n_ = sc[t2.te.y.values == 1], sc[t2.te.y.values == 0]
        cm.append({"detector": EN[k], "unit": "names", "pos": len(p_), "neg": len(n_), "tp": int((p_ > thr).sum()),
                   "fp": int((n_ > thr).sum()), "auc": round(auc(n_, p_), 4)})
    rp = ta.real_pairs(ctx, "test")
    rflag = ta.Rule("rule", more=(("delta_release_days", 0),)).score(rp) > 0.5
    n_sim_pairs = sum(int(((n.label == "hallucinated_absent") & (n.split == "test") & (n[f"n_{SHORT[m]}"] > 0)).sum()) for m in MODELS)
    cm.append({"detector": EN["rule"], "unit": "(name, model) pairs", "pos": n_sim_pairs, "neg": int(len(rp)),
               "tp": n_sim_pairs, "fp": int(rflag.sum()), "note": "simulated positives flagged by construction"})
    for r in cm:
        r["fn"], r["tn"] = r["pos"] - r["tp"], r["neg"] - r["fp"]
        r["recall"], r["fpr"] = round(100 * r["tp"] / r["pos"], 1), round(100 * r["fp"] / r["neg"], 2)
    res["confusion"] = cm

    # 380 cảnh báo trên tên đã có trên PyPI, từ CSDL (mọi cách trích tên trong phạm vi 5 họ)
    from slopcollect.review.scope import PAPER_LABELER_VERSION, in_scope_sql
    from slopcollect.stages.label import parse_time
    conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True, timeout=120)
    lab = dict(conn.execute("SELECT norm_name, label FROM labels WHERE labeler_version = ?", (PAPER_LABELER_VERSION,)))
    first = dict(conn.execute("SELECT norm_name, first_release_at FROM package_features"))
    sb: dict[str, set] = {}
    cur = set(MODELS)
    for x, m in conn.execute(f"SELECT DISTINCT v.norm_name, v.model_key FROM v_mentions v WHERE {in_scope_sql('v')}"):
        if m in cur:
            sb.setdefault(x, set()).add(m)
    rows = []
    for x, ms in sb.items():
        lb = lab.get(x)
        if lb in (None, "hallucinated_absent", "stdlib"):
            continue
        f = parse_time(first.get(x)) if first.get(x) else None
        f = pd.Timestamp(f).tz_convert(None) if f is not None and pd.Timestamp(f).tzinfo else (pd.Timestamp(f) if f is not None else None)
        fl = f is not None and any(f > rel[m] or f > cut[m] + pd.Timedelta(days=ta.RULE_MARGIN) for m in ms)
        rows.append((x, lb, f is not None, fl))
    W = pd.DataFrame(rows, columns=["name", "label", "dated", "flag"])
    res["warnings_existing"] = {"flagged_by_label": {k: int(v) for k, v in W[W.flag].label.value_counts().items()},
                                "existing_by_label": {k: int(v) for k, v in W.label.value_counts().items()},
                                "undated_by_label": {k: int(v) for k, v in W[~W.dated].label.value_counts().items()}}
    fl = W[W.flag]
    tp = int((fl.label == "registered_hallucination").sum())
    npos = int((W.label == "registered_hallucination").sum())
    negs = W[~W.label.isin(["registered_hallucination", "uncertain"])]
    res["rule_names"] = {"positives": npos, "tp": tp, "fn": npos - tp, "flagged": int(len(fl)),
                         "fp_incl_uncertain": int(len(fl)) - tp, "uncertain_flagged": int((fl.label == "uncertain").sum()),
                         "negatives_excl_uncertain": int(len(negs)), "fp_excl_uncertain": int(negs.flag.sum()),
                         "tn_excl_uncertain": int(len(negs) - negs.flag.sum()),
                         "precision": round(100 * tp / len(fl), 2), "precision_ci": wilson(tp, int(len(fl))),
                         "precision_excl_uncertain": round(100 * tp / (len(fl) - (fl.label == "uncertain").sum()), 2),
                         "recall": round(100 * tp / npos, 1), "recall_ci": wilson(tp, npos),
                         "f1": round(2 * tp / (2 * tp + (len(fl) - tp) + (npos - tp)), 3)}
    log.info("cảnh báo trên tên có sẵn: %s", res["warnings_existing"]["flagged_by_label"])

    # ---------------------------------------------------------------- B1: theo nhóm tuổi
    te = t2.te.copy()
    te["bin"] = [age_bin(x) for x in te.age_days]
    tneg = te[te.y == 0]
    tneg_rule = rule_flag(n.loc[tneg.index, "age_days"], n.loc[tneg.index], now, cut, rel)
    new = ds.new_pkgs[ds.new_pkgs.half == "eval"]
    Xnew = nf.frame(list(new.index)).join(new[META_COLS])
    Xnew["bin"] = [age_bin(x) for x in Xnew.age_days]
    ob = Xobs.copy()
    ob["bin"] = [age_bin(x) for x in ob.age_days]
    tab = []
    for _, _, b in BINS:
        r = {"bin": b, "reg_hall": int((ob.bin == b).sum()), "simulated": int(((te.y == 1) & (te.bin == b)).sum()),
             "test_negatives": int(((te.y == 0) & (te.bin == b)).sum()), "new_genuine": int((Xnew.bin == b).sum())}
        for k in META_DETECTORS:
            m, thr = t2.models[k], t2.thr[k]
            o = ob[ob.bin == b]
            r[f"{EN[k]}|reg_hall_recall"] = f"{int((m.score(o) > thr).sum())}/{len(o)}" if len(o) else "N/A"
            sp = te[(te.y == 1) & (te.bin == b)]
            r[f"{EN[k]}|sim_recall"] = round(100 * rate(m.score(sp), thr), 1) if len(sp) else "N/A"
            sn = tneg[tneg.bin == b]
            r[f"{EN[k]}|fpr"] = round(100 * rate(m.score(sn), thr), 2) if len(sn) else "N/A"
            nw = Xnew[Xnew.bin == b]
            r[f"{EN[k]}|fpr_new"] = round(100 * rate(m.score(nw), thr), 1) if len(nw) else "N/A"
        o = rule_obs[ob.bin == b]
        r["rule|reg_hall_recall"] = f"{int(o.sum())}/{len(o)}" if len(o) else "N/A"
        sn = tneg_rule[tneg.bin == b]
        r["rule|fpr"] = round(100 * sn.mean(), 2) if len(sn) else "N/A"
        tab.append(r)
    res["age_strata"] = tab
    res["age_median"] = {"reg_hall": float(ob.age_days.median()), "test_negatives": float(tneg.age_days.median()),
                         "simulated_test": float(te[te.y == 1].age_days.median()), "new_genuine": float(Xnew.age_days.median())}
    # So khớp tuổi: mỗi tên ảo giác đã bị đăng ký lấy MATCH_K gói thật (âm của tập test) gần tuổi nhất, không lặp lại.
    pool = tneg.age_days.sort_values()
    used: set = set()
    match = []
    for x, age in ob.age_days.sort_values().items():
        d = (pool - age).abs().sort_values()
        pick = [i for i in d.index if i not in used][:MATCH_K]
        used.update(pick)
        match += pick
    M = tneg.loc[match]
    mres = {"negatives": len(M), "neg_age_median": float(M.age_days.median()), "pos_age_median": float(ob.age_days.median())}
    for k in META_DETECTORS:
        m, thr = t2.models[k], t2.thr[k]
        sn, sp = m.score(M), m.score(Xobs)
        mres[EN[k]] = {"auc": round(auc(sn, sp), 3), "recall": f"{int((sp > thr).sum())}/{len(sp)}",
                       "fpr": round(100 * rate(sn, thr), 1)}
    mr = tneg_rule.loc[match]
    mres[EN["rule"]] = {"recall": f"{int(rule_obs.sum())}/{len(rule_obs)}", "fpr": round(100 * mr.mean(), 1)}
    res["age_matched"] = mres
    log.info("nhóm tuổi xong (%.0f giây)", time.time() - t0)

    # ---------------------------------------------------------------- B5: trên 232 gói chấm theo nội dung
    L = pd.read_csv(a.labels, dtype=str).merge(pd.read_csv(a.key, dtype=str)[["id", "nhom", "luat_canh_bao"]], on="id")
    names = list(L.ten_goi)
    have = [x for x in names if x in n.index]
    miss = [x for x in names if x not in n.index]
    F = nf.table.reindex(have)[nf.cols]
    meta = n.loc[have, META_COLS]
    if miss:  # tên chỉ model đời cũ gợi ý: không có trong bảng names của bộ phát hiện, lấy từ CSDL
        sid = ds.snapshot_id
        pypi = {r[0] for r in conn.execute("SELECT norm_name FROM pypi_index WHERE snapshot_id = ?", (sid,))}
        F = pd.concat([F, NameFeaturizer(pypi).frame(miss)])
        meta = pd.concat([meta, metadata_frame(conn, miss, ds.now).reindex(miss)])
    X = F.join(meta).loc[names]
    sc = {}
    tr_names = set(n.index[(n.split == "train") & n.label.isin(["real", "hallucinated_absent"])])
    lr = ns._score(ns.full, names)
    oof = ns.oof.reindex(names).values
    lr = np.where(np.isin(names, list(tr_names)) & ~np.isnan(oof), oof, lr)
    sc[EN["name_lr"]] = lr > thr_lr
    for k in META_DETECTORS:
        sc[EN[k]] = t2.oof(k, X) > t2.thr[k]
    sc[EN["rule"]] = (L.luat_canh_bao == "1").values
    L["pos"] = L.nhan_chot == "Đáng ngờ"
    keep = L.nhan_chot != "Chưa xác định"
    b5 = {"sample": len(L), "excluded_indeterminate": int((~keep).sum()), "evaluated": int(keep.sum()),
          "suspicious": int(L.pos[keep].sum()), "labels": dict(Counter(L.nhan_chot)), "detectors": {}}
    for k, f in sc.items():
        f = pd.Series(f, index=L.index)
        tp = int((f & L.pos & keep).sum())
        fp = int((f & ~L.pos & keep).sum())
        fn = int((~f & L.pos & keep).sum())
        b5["detectors"][k] = {**prf(tp, fp, fn), "flagged_by_group": {g: f"{int(f[(L.nhom == g) & keep].sum())}/{int(((L.nhom == g) & keep).sum())}" for g in sorted(L.nhom.unique())}}
    res["content_validation"] = b5
    res["seconds"] = round(time.time() - t0)
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    log.info("xong (%d giây): %s", res["seconds"], out / "results.json")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
