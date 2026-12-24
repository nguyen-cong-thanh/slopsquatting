"""Mẫu cho lần chấm nhãn độc lập bằng nội dung gói (B5, góp ý lần hai của thầy Thọ, 21/12/2026).

Lấy mẫu phân tầng 232 gói theo đề xuất của thầy:
  32 registered_hallucination (toàn bộ, gồm cả 4 tên chỉ model đời cũ gợi ý)
  100 real: 50 bị luật nguồn gốc cảnh báo, 50 không
  50 placeholder: toàn bộ gói bị cảnh báo (11), phần còn lại không bị cảnh báo
  50 pre_cutoff_unverified (luật không cảnh báo nhóm này theo định nghĩa)
và 5 gói chấm thử (ngoài mẫu): 2 real, 2 placeholder, 1 pre_cutoff_unverified.

Luật nguồn gốc (giống slopcollect.detect.timeaware): gói bị cảnh báo nếu có ít nhất một model hiện hành đã gợi ý tên
mà gói lên PyPI sau ngày phát hành model, hoặc sau mốc dữ liệu + 30 ngày. Ngày lên PyPI = snapshot - age_days.

Phiếu (review/doc-lap/phieu-<người>.csv) là phiếu mù: chỉ tên gói và đường dẫn, không nhóm, không nhãn cũ, không ngày.
Thứ tự trộn theo seed. File khóa (nhóm, nhãn cũ, cờ của luật) ghi vào data/ (không đưa lên git), không gửi người chấm.

  .venv/bin/python -m slopcollect.review.independent
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
import pandas as pd

from slopcollect.detect.data import MODELS, SHORT
from slopcollect.detect.timeaware import RULE_MARGIN, load_dates

SEED = 20261221
PLAN = {"registered_hallucination": None, "real": (50, 50), "placeholder": 50, "pre_cutoff_unverified": 50}
FILL = ["xem_duoc", "code", "khop_mo_ta", "giu_cho_hop_le", "mo_ta_mau", "chi_giu_ten", "khong_danh_tinh",
        "chu_nhieu_goi_rong", "chep_goi_khac", "tai_chay_ma_ngoai", "khac_mo_ta", "nhan", "tin_cay", "bang_chung",
        "da_biet", "claude_goi_y"]


def flags(d: pd.DataFrame, now: pd.Timestamp, cutoffs: str) -> pd.Series:
    cut, rel = load_dates(cutoffs)
    first = now - pd.to_timedelta(d["age_days"], unit="D")
    f = pd.Series(False, index=d.index)
    for m in MODELS:
        sug = d[f"n_{SHORT[m]}"] > 0
        f |= sug & ((first > rel[m]) | (first > cut[m] + pd.Timedelta(days=RULE_MARGIN)))
    return f & d["age_days"].notna()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--names", default="data/exports/detector-5f-20261212/dataset/names.parquet")
    ap.add_argument("--now", default="2026-11-12T03:11:53")
    ap.add_argument("--registered", default="../slopsquatting-provenance/data/registered_hallucinations.csv")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    ap.add_argument("--out", default="review/doc-lap")
    ap.add_argument("--key", default="data/review/doc-lap/key.csv")
    ap.add_argument("--people", default="thanh,hieu")
    a = ap.parse_args()

    rng = np.random.default_rng(SEED)
    d = pd.read_parquet(a.names)
    d["flag"] = flags(d, pd.Timestamp(a.now), a.cutoffs)
    rh = [r["name"] for r in csv.DictReader(open(a.registered))]

    def pick(pool: pd.Index, k: int) -> list[str]:
        pool = sorted(pool)
        return [pool[i] for i in rng.choice(len(pool), size=min(k, len(pool)), replace=False)]

    rows = [(n, "registered_hallucination", bool(d["flag"].get(n, False))) for n in rh]
    real = d[d.label_orig == "real"]
    rows += [(n, "real", True) for n in pick(real.index[real.flag], 50)]
    rows += [(n, "real", False) for n in pick(real.index[~real.flag], 50)]
    ph = d[d.label_orig == "placeholder"]
    ph_flag = sorted(ph.index[ph.flag])
    rows += [(n, "placeholder", True) for n in ph_flag]
    rows += [(n, "placeholder", False) for n in pick(ph.index[~ph.flag], 50 - len(ph_flag))]
    pc = d[d.label_orig == "pre_cutoff_unverified"]
    rows += [(n, "pre_cutoff_unverified", False) for n in pick(pc.index, 50)]
    used = {r[0] for r in rows}
    assert len(used) == len(rows) == 232, len(rows)

    trial = []
    for lab, k in (("real", 2), ("placeholder", 2), ("pre_cutoff_unverified", 1)):
        pool = d.index[(d.label_orig == lab) & ~d.index.isin(list(used))]
        trial += [(n, lab, bool(d.at[n, "flag"])) for n in pick(pool, k)]

    order = rng.permutation(len(rows))
    rows = [rows[i] for i in order]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    Path(a.key).parent.mkdir(parents=True, exist_ok=True)

    def sheet(path: Path, items: list, prefix: str) -> None:
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "ten_goi", "link_inspector", "link_pypi"] + FILL)
            for i, (n, _, _) in enumerate(items, 1):
                w.writerow([f"{prefix}{i:03d}", n, f"https://inspector.pypi.io/project/{n}/",
                            f"https://pypi.org/project/{n}/"] + [""] * len(FILL))

    for p in a.people.split(","):
        sheet(out / f"phieu-{p}.csv", rows, "G")
        sheet(out / f"thu-{p}.csv", trial, "T")
    with open(a.key, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "ten_goi", "nhom", "luat_canh_bao", "seed"])
        for i, (n, lab, fl) in enumerate(rows, 1):
            w.writerow([f"G{i:03d}", n, lab, int(fl), SEED])
        for i, (n, lab, fl) in enumerate(trial, 1):
            w.writerow([f"T{i:03d}", n, lab, int(fl), SEED])
    print(pd.DataFrame([(lab, fl) for _, lab, fl in rows], columns=["nhom", "canh_bao"]).value_counts().sort_index())
    print("phiếu:", out, "| khóa:", a.key)


if __name__ == "__main__":
    main()
