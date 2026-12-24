"""Chạy thử nghiệm bộ phát hiện + tấn công sơ bộ, ghi kết quả JSON và Markdown.

  .venv/bin/python -m slopcollect.detect --db data/slop.sqlite --out data/exports/detector
"""

from __future__ import annotations

import argparse
import json
import logging
import pickle
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd

from slopcollect.detect import attack as atk
try:  # chỉ cần khi chạy phần mốc dữ liệu cũ (không có --no-cutoff)
    from slopcollect.detect import tier2_cutoff
except ImportError:
    tier2_cutoff = None
from slopcollect.detect.data import META_COLS, MODELS, SHORT, Dataset, _bucket, describe, load, with_validation
from slopcollect.detect.models import NameFeaturizer, auc, name_only_models, rate, threshold_at_fpr, tier2_models

log = logging.getLogger("slopdetect")


def _r(x: float) -> float:
    return round(float(x), 4)


def assign_profiles(names: list[str], profiles: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Gán cho mỗi tên bịa một hồ sơ metadata của một gói mới thật (lấy ngẫu nhiên có lặp, cố định theo seed)."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(profiles), size=len(names))
    out = profiles.iloc[idx][META_COLS].copy()
    out.index = names
    return out


def name_only(ds: Dataset, nf: NameFeaturizer) -> dict:
    """Bản chỉ dùng tên: tên bịa (mọi loại) với tên thật, cùng lấy từ câu trả lời LLM."""
    n = ds.names[ds.names.label.isin(["real", "hallucinated_absent", "registered_hallucination"])]
    feats = nf.frame(list(n.index))
    short = [SHORT[m] for m in MODELS]
    X = feats.join(n[["y", "split", "n_models", *[f"n_{a}" for a in short]]])
    res: dict = {}
    for m in name_only_models():
        tr, va, te = X[X.split == "train"], X[X.split == "val"], X[X.split == "test"]
        m.fit(tr, tr["y"].values)
        s = m.score(te)
        neg, pos = s[te.y.values == 0], s[te.y.values == 1]
        thr = threshold_at_fpr(m.score(va)[va.y.values == 0])  # ngưỡng chọn trên validation, không chọn trên test
        r = {"auc": _r(auc(neg, pos)), "tpr_at_1pct_fpr": _r(rate(pos, thr)), "fpr_test": _r(rate(neg, thr)),
             "val_real": int((va.y == 0).sum()), "test_real": int(len(neg)), "test_hallucinated": int(len(pos))}
        # Báo nhầm trên tên gói thật không do LLM gợi ý.
        for key, df in (("fpr_new_pkgs", ds.new_pkgs[ds.new_pkgs.half == "eval"]), ("fpr_random_pypi", ds.random_pkgs)):
            r[key] = _r(rate(m.score(nf.frame(list(df.index))), thr))
        # Kiểm thử chéo: huấn luyện trên tên do (các) LLM nguồn gợi ý, kiểm thử trên tên LLM đích gợi ý: tên bịa
        # chỉ LLM đích gợi ý (nguồn chưa từng gợi ý) và tên thật LLM đích gợi ý. "others" = mọi LLM trừ đích.
        r["cross"] = {}
        pairs = [((a,), b) for a in short for b in short if a != b] + [(tuple(x for x in short if x != b), b) for b in short]
        for src, b in pairs:
            in_src = sum(tr[f"n_{a}"] > 0 for a in src) > 0
            tr_ab = tr[in_src & (tr[f"n_{b}"] == 0)]
            src_te = sum(te[f"n_{a}"] > 0 for a in src) > 0
            te_ab = te[(te[f"n_{b}"] > 0) & ((te.y == 0) | ~src_te)]
            src_va = sum(va[f"n_{a}"] > 0 for a in src) > 0
            va_ab = va[(va[f"n_{b}"] > 0) & ((va.y == 0) | ~src_va)]
            mm = type(m)(m.name, m.kind, m.features).fit(tr_ab, tr_ab["y"].values)
            s2 = mm.score(te_ab)
            n2, p2 = s2[te_ab.y.values == 0], s2[te_ab.y.values == 1]
            thr2 = threshold_at_fpr(mm.score(va_ab)[va_ab.y.values == 0])
            key = f"{'+'.join(src) if len(src) == 1 else 'others'}->{b}"
            r["cross"][key] = {"auc": _r(auc(n2, p2)), "tpr_at_1pct_fpr": _r(rate(p2, thr2)), "fpr_test": _r(rate(n2, thr2)),
                               "train": int(len(tr_ab)), "val_real": int((va_ab.y == 0).sum()),
                               "test_real": int(len(n2)), "test_hallucinated": int(len(p2))}
        # Tên bịa nhiều LLM cùng gợi ý (đích tốt nhất của kẻ tấn công): bộ phát hiện bắt được bao nhiêu.
        hs = s[te.y.values == 1]
        k = te.loc[te.y == 1, "n_models"].clip(upper=len(short)).values
        r["by_n_models"] = {int(i): {"n": int((k == i).sum()), "tpr_at_1pct_fpr": _r(rate(hs[k == i], thr))} for i in range(1, len(short) + 1)}
        res[m.name] = r
        res[m.name]["_model"] = m
        res[m.name]["_thr"] = thr
    return res


def shared_names(ds: Dataset, nf: NameFeaturizer) -> dict:
    """Tên bịa chưa có trên PyPI, chia theo số LLM cùng gợi ý: bao nhiêu tên, đăng ký được không, giống đường dẫn module không."""
    n = ds.names[ds.names.label == "hallucinated_absent"]
    f = nf.frame(list(n.index))
    short = [SHORT[m] for m in MODELS]
    prompts = sum(n[f"n_{a}"] for a in short)
    out = {}
    for k, g in n.groupby("n_models"):
        idx = g.index
        out[int(k)] = {
            "names": int(len(g)),
            "registrable": _r(g["registrable"].fillna(0).astype(bool).mean()),
            "module_path_like": _r(f.loc[idx, "all_tokens_on_pypi"].mean()),
            "median_prompts": float(np.median(prompts[idx])),
            "len_median": float(np.median(f.loc[idx, "len"])),
        }
    return out


def tier2(ds: Dataset, nf: NameFeaturizer, seed: int = 7) -> dict:
    """Tầng 2: gói có trên PyPI. Âm: gói thật LLM gợi ý (metadata thật). Dương: tên bịa, giả định kẻ tấn công vừa
    đăng ký, metadata lấy từ một gói mới thật (mô phỏng). Ngưỡng đặt ở mức báo nhầm 1% gói thật LLM gợi ý trên validation
    (tách từ train); tập test chỉ để đo."""
    n = ds.names
    prof = ds.new_pkgs[ds.new_pkgs.half == "profile"]
    prof_tr = prof[[_bucket(x, "prof") < 0.5 for x in prof.index]]
    prof_te = prof[[_bucket(x, "prof") >= 0.5 for x in prof.index]]

    real = n[(n.label == "real") & n.age_days.notna()]
    hall = n[n.label == "hallucinated_absent"]
    observed = n[(n.label == "registered_hallucination") & n.age_days.notna()]
    val_real = real[real.split == "val"]
    val_X = nf.frame(list(val_real.index)).join(val_real[META_COLS])

    def build(split: str, profiles: pd.DataFrame, s: int) -> pd.DataFrame:
        r = real[real.split == split]
        h = hall[hall.split == split]
        neg = nf.frame(list(r.index)).join(r[META_COLS])
        pos = nf.frame(list(h.index)).join(assign_profiles(list(h.index), profiles, s))
        neg["y"], pos["y"] = 0, 1
        return pd.concat([neg, pos])

    tr, te = build("train", prof_tr, seed), build("test", prof_te, seed + 1)
    sets = {
        "new_pkgs": nf.frame(list(ds.new_pkgs[ds.new_pkgs.half == "eval"].index)).join(ds.new_pkgs[ds.new_pkgs.half == "eval"][META_COLS]),
        "random_pypi": nf.frame(list(ds.random_pkgs.index)).join(ds.random_pkgs[META_COLS]),
        "observed": nf.frame(list(observed.index)).join(observed[META_COLS]),
    }
    res: dict = {"train": {"real": int((tr.y == 0).sum()), "simulated": int((tr.y == 1).sum())},
                 "val": {"real": int(len(val_X))},
                 "test": {"real": int((te.y == 0).sum()), "simulated": int((te.y == 1).sum())},
                 "observed_registered_hallucinations": int(len(sets["observed"]))}
    for m in tier2_models():
        m.fit(tr, tr["y"].values)
        s = m.score(te)
        neg, pos = s[te.y.values == 0], s[te.y.values == 1]
        thr = threshold_at_fpr(m.score(val_X))
        res[m.name] = {
            "auc": _r(auc(neg, pos)),
            "tpr_at_1pct_fpr": _r(rate(pos, thr)),
            "fpr_test": _r(rate(neg, thr)),
            "fpr_new_pkgs": _r(rate(m.score(sets["new_pkgs"]), thr)),
            "fpr_random_pypi": _r(rate(m.score(sets["random_pypi"]), thr)),
            "detect_observed": _r(rate(m.score(sets["observed"]), thr)) if len(sets["observed"]) else None,
            "_model": m,
            "_thr": thr,
        }
    res["_prof_te"] = prof_te
    res["_desc_len_log"] = float(np.median(real["log_description_len"]))
    return res


def run_attack(ds: Dataset, nf: NameFeaturizer, t2: dict, names_res: dict, costs: atk.Costs) -> dict:
    v = ds.variants
    status = ds.names["registrable"].fillna(0).astype(bool)
    # Tên chưa có trong bảng names (chưa gắn nhãn) coi như không đăng ký được.
    registrable = pd.Series({x: bool(status.get(x, False)) for x in v["variant"].unique()})
    cand = [x for x in registrable.index if registrable[x]]
    nfe = nf.frame(cand)
    out: dict = {"variants_registrable": len(cand), "variants_total": int(len(registrable)), "costs": costs.__dict__}

    # Bản chỉ dùng tên: kẻ tấn công không cần làm giả gì, chỉ chọn biến thể mô hình không bắt.
    out["name_only"] = {}
    for name, r in names_res.items():
        sc = pd.Series(r["_model"].score(nfe), index=cand)
        out["name_only"][name] = atk.evasion(v, registrable, sc <= r["_thr"])

    base = assign_profiles(cand, t2["_prof_te"], 99)
    out["tier2"] = {}
    for name in ("tên + metadata (GB)", "tên + metadata (LR)", "chỉ metadata (GB)", "tên + metadata trừ tuổi (GB)"):
        r = t2[name]
        t0 = time.time()
        fresh = pd.Series(r["_model"].score(nfe.join(base[META_COLS])), index=cand)
        curves = {"no_faking": atk.evasion(v, registrable, fresh <= r["_thr"])}
        best = atk.fake_metadata(r["_model"], base, nfe, costs, t2["_desc_len_log"])
        for (wait, budget), s in best.items():
            curves[f"wait{wait}_usd{budget:g}"] = atk.evasion(v, registrable, pd.Series(s, index=cand) <= r["_thr"])
        out["tier2"][name] = curves
        log.info("tấn công %s: %.0f giây", name, time.time() - t0)
    return out


def _md(res: dict) -> str:
    L = ["# Thử nghiệm bộ phát hiện và tấn công (sơ bộ)\n", f"Snapshot PyPI `{res['data']['snapshot_id']}`. Ngưỡng của mọi mô hình: báo nhầm 1% tên thật do LLM gợi ý trên tập validation (tách từ train); báo nhầm trên test là số đo được.\n"]
    L.append("## Dữ liệu\n\n```json\n" + json.dumps(res["data"], ensure_ascii=False, indent=2) + "\n```\n")
    L.append("## Tên bịa chưa có trên PyPI, theo số LLM cùng gợi ý\n")
    L.append("| Số LLM | Số tên | Đăng ký được | Mọi token là tên gói có thật | Trung vị số câu hỏi | Trung vị độ dài |")
    L.append("|---|---|---|---|---|---|")
    for k, x in res["shared_names"].items():
        L.append(f"| {k} | {x['names']} | {x['registrable']} | {x['module_path_like']} | {x['median_prompts']} | {x['len_median']} |")
    L.append("\n## Chỉ dùng tên: tên bịa và tên thật\n")
    L.append("| Mô hình | AUC | Phát hiện @1% báo nhầm (validation) | Báo nhầm test | Báo nhầm gói mới | Báo nhầm gói ngẫu nhiên |")
    L.append("|---|---|---|---|---|---|")
    for k, r in res["name_only"].items():
        L.append(f"| {k} | {r['auc']} | {r['tpr_at_1pct_fpr']} | {r['fpr_test']} | {r['fpr_new_pkgs']} | {r['fpr_random_pypi']} |")
    L.append("\n### Kiểm thử chéo giữa các LLM (phát hiện @1% báo nhầm; others = huấn luyện trên mọi LLM trừ đích)\n")
    keys = list(next(iter(res["name_only"].values()))["cross"])
    L.append("| Mô hình | " + " | ".join(keys) + " |")
    L.append("|---|" + "---|" * len(keys))
    for k, r in res["name_only"].items():
        L.append(f"| {k} | " + " | ".join(f"{r['cross'][c]['tpr_at_1pct_fpr']} (n={r['cross'][c]['test_hallucinated']})" for c in keys) + " |")
    L.append("\n### Theo số LLM cùng gợi ý một tên bịa (phát hiện @1% báo nhầm, tập test)\n")
    for k, r in res["name_only"].items():
        L.append(f"- {k}: " + ", ".join(f"{i} LLM: {x['tpr_at_1pct_fpr']} (n={x['n']})" for i, x in r["by_n_models"].items()))
    t = res["tier2"]
    L.append(f"\n## Tầng 2: gói có trên PyPI\n\nTrain {t['train']}, test {t['test']}; tên bịa đã có người đăng ký (thật): {t['observed_registered_hallucinations']}.\n")
    L.append("| Mô hình | AUC | Phát hiện @1% báo nhầm (validation) | Báo nhầm test | Báo nhầm gói mới | Báo nhầm gói ngẫu nhiên | Bắt tên bịa đã đăng ký thật |")
    L.append("|---|---|---|---|---|---|---|")
    for k, r in t.items():
        if isinstance(r, dict) and "auc" in r:
            L.append(f"| {k} | {r['auc']} | {r['tpr_at_1pct_fpr']} | {r['fpr_test']} | {r['fpr_new_pkgs']} | {r['fpr_random_pypi']} | {r['detect_observed']} |")
    a = res["attack"]
    L.append(f"\n## Tấn công sát thực tế\n\nBiến thể đăng ký được: {a['variants_registrable']}/{a['variants_total']}. Chi phí: {a['costs']}.\n")
    L.append("Tỷ lệ né = trung bình trên các câu hỏi đã chọn của tỷ lệ lần hỏi mà LLM gợi ý ít nhất một tên kẻ tấn công đã đăng ký và bộ phát hiện không cảnh báo. "
             "Cơ hội = như trên nhưng không có bộ phát hiện (chỉ cần đăng ký được).\n")
    for name, r in a["name_only"].items():
        L.append(f"- Chỉ dùng tên, {name}: " + ", ".join(f"{SHORT.get(m, m)} {x['evasion']} (cơ hội {x['opportunity']})" for m, x in r.items()))
    for name, curves in a["tier2"].items():
        L.append(f"\n### {name}\n")
        L.append("| Kịch bản | " + " | ".join(SHORT[m] for m in MODELS) + " |")
        L.append("|---|" + "---|" * len(MODELS))
        for k, r in curves.items():
            L.append(f"| {k} | " + " | ".join(str(r.get(m, {}).get("evasion", "")) for m in MODELS) + " |")
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--out", default="data/exports/detector")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml", help="mốc dữ liệu của các model (bỏ qua phần mốc nếu không có file)")
    ap.add_argument("--only-cutoff", action="store_true", help="chỉ chạy phần tầng 2 với mốc, ghi results_cutoff.md/json")
    ap.add_argument("--only-adversarial", action="store_true", help="bỏ phần tầng 2 với mốc không có mẫu tấn công (đã chạy)")
    ap.add_argument("--reuse", action="store_true", help="dùng lại bảng dữ liệu đã dựng (dataset.pkl) thay vì đọc lại CSDL")
    ap.add_argument("--negatives", default="real,pre_cutoff_unverified",
                    help="các nhãn dùng làm lớp tên thật (mặc định cả nhóm có từ trước mốc chưa kiểm; 'real' = chỉ tên đã duyệt)")
    ap.add_argument("--dataset", default="", help="thư mục Parquet (timeaware.save_dataset, có name_features.parquet): chạy không cần CSDL, ví dụ trên Colab")
    ap.add_argument("--no-cutoff", action="store_true", help="bỏ phần tầng 2 với mốc cũ (đã thay bằng slopcollect.detect.timeaware)")
    ap.add_argument("--export-dataset", default="", help="dựng dữ liệu từ CSDL, ghi thư mục Parquet + đặc trưng tên rồi dừng")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    t0 = time.time()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    from slopcollect.detect import timeaware as ta

    if args.dataset:
        ds = ta.load_dataset(args.dataset)
        nf = ta.PrecomputedNames(pd.read_parquet(Path(args.dataset) / "name_features.parquet"))
    else:
        cache = out / "dataset.pkl"
        if args.reuse and cache.exists():
            ds = with_validation(pickle.loads(cache.read_bytes()))
        else:
            ds = load(args.db, negatives=tuple(x for x in args.negatives.split(",") if x))
            cache.write_bytes(pickle.dumps(ds))
        conn = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True, timeout=120)
        pypi = {r[0] for r in conn.execute("SELECT norm_name FROM pypi_index WHERE snapshot_id = ?", (ds.snapshot_id,))}
        conn.close()
        nf = NameFeaturizer(pypi)
    log.info("dữ liệu: %s", json.dumps(describe(ds), ensure_ascii=False))
    if args.export_dataset:
        ta.save_dataset(ds, args.export_dataset)
        ta.save_name_features(ds, nf, args.export_dataset)
        log.info("đã ghi %s (%.0f giây)", args.export_dataset, time.time() - t0)
        return
    if args.only_cutoff:
        # Chỉ chạy phần tầng 2 với mốc (thường và có mẫu tấn công), ghi riêng results_cutoff.*
        cuts = tier2_cutoff.load_cutoffs(args.cutoffs)
        rc = {"normal": tier2_cutoff.run(ds, nf, atk.Costs(), cuts), "adversarial": tier2_cutoff.run(ds, nf, atk.Costs(), cuts, adversarial=True)}
        (out / "results_cutoff.json").write_text(json.dumps(rc, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        (out / "results_cutoff.md").write_text(tier2_cutoff.to_md(rc["normal"]) + tier2_cutoff.to_md(rc["adversarial"]), encoding="utf-8")
        log.info("xong (%.0f giây): %s", time.time() - t0, out / "results_cutoff.md")
        return
    shared = shared_names(ds, nf)
    names_res = name_only(ds, nf)
    log.info("chỉ dùng tên xong (%.0f giây)", time.time() - t0)
    t2 = tier2(ds, nf)
    log.info("tầng 2 xong (%.0f giây)", time.time() - t0)
    attack_res = run_attack(ds, nf, t2, names_res, atk.Costs())
    clean = lambda d: {k: (clean(v) if isinstance(v, dict) else v) for k, v in d.items() if not str(k).startswith("_")}  # noqa: E731
    res = {"data": describe(ds), "shared_names": shared, "name_only": clean(names_res), "tier2": clean(t2), "attack": attack_res}
    if Path(args.cutoffs).exists() and not args.no_cutoff:
        cuts = tier2_cutoff.load_cutoffs(args.cutoffs)
        if not args.only_adversarial:
            res["tier2_cutoff"] = tier2_cutoff.run(ds, nf, atk.Costs(), cuts)
            log.info("tầng 2 với mốc dữ liệu xong (%.0f giây)", time.time() - t0)
        res["tier2_cutoff_adv"] = tier2_cutoff.run(ds, nf, atk.Costs(), cuts, adversarial=True)
        log.info("tầng 2 với mốc, huấn luyện có mẫu tấn công xong (%.0f giây)", time.time() - t0)
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    md = _md(res) + "".join(tier2_cutoff.to_md(res[k]) for k in ("tier2_cutoff", "tier2_cutoff_adv") if k in res)
    (out / "results.md").write_text(md, encoding="utf-8")
    log.info("xong (%.0f giây): %s", time.time() - t0, out / "results.md")


if __name__ == "__main__":
    main()
