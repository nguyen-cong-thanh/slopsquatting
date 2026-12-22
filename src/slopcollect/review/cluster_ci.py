"""Khoảng tin cậy bootstrap theo cụm cho các tỷ lệ chính của luật nguồn gốc (góp ý lần hai của thầy Thọ, mục 5.4).

Wilson coi mỗi gói là một quan sát độc lập. Các gói có thể liên quan: cùng chủ sở hữu trên PyPI, hoặc tên gần giống
(cùng khóa cụm của bộ phát hiện, slopcollect.detect.data.cluster_key). Gộp các gói thành cụm bằng hợp nhất (chung chủ sở
hữu hoặc chung khóa cụm), rồi lấy lại cụm có hoàn lại 10.000 lần; khoảng tin cậy 95% theo phân vị.

Tỷ lệ: recall của luật trên 28 tên ảo giác đã bị đăng ký; precision trên 380 cảnh báo (và khi bỏ 31 tên chưa chắc chắn);
trên mẫu nội dung độc lập: tỷ lệ tên ảo giác đã bị đăng ký là đáng ngờ, recall và precision của luật.

  PYTHONPATH=src .venv/bin/python -m slopcollect.review.cluster_ci --out data/exports/cluster-ci-20261222
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from slopcollect.detect.data import MODELS, cluster_key

SEED = 20261222
B = 10_000


class DSU:
    def __init__(self):
        self.p: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: str, b: str) -> None:
        self.p[self.find(a)] = self.find(b)


def owners_of(intent: pd.DataFrame, cache: dict) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for n, o in zip(intent.norm_name, intent.owners):
        if isinstance(o, str) and o:
            out.setdefault(n, set()).update(x.strip() for x in o.replace(",", ";").split(";") if x.strip())
    for n, v in cache.items():
        if isinstance(v, dict) and v.get("owners"):
            out.setdefault(n, set()).update(v["owners"])
    return out


def clusters(names: list[str], own: dict[str, set[str]]) -> dict[str, str]:
    d = DSU()
    for n in names:
        d.union(f"n:{n}", f"k:{cluster_key(n)}")
        for o in own.get(n, ()):
            d.union(f"n:{n}", f"o:{o}")
    return {n: d.find(f"n:{n}") for n in names}


def boot(items: pd.DataFrame, cl: dict[str, str], rng: np.random.Generator) -> dict:
    """items: cột name, x (0/1). Tỷ lệ = tổng x / số dòng, lấy lại theo cụm."""
    items = items.assign(c=items.name.map(cl))
    g = items.groupby("c").x.agg(["sum", "size"])
    s, n = g["sum"].to_numpy(), g["size"].to_numpy()
    idx = rng.integers(0, len(g), size=(B, len(g)))
    r = s[idx].sum(1) / np.maximum(n[idx].sum(1), 1)
    lo, hi = np.percentile(r, [2.5, 97.5])
    return {"x": int(items.x.sum()), "n": int(len(items)), "clusters": int(len(g)), "point": round(100 * items.x.mean(), 1),
            "ci": [round(100 * lo, 1), round(100 * hi, 1)]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="data/exports/query-time-20261222/pairs.csv.gz")
    ap.add_argument("--intent", default="data/review/intent_P3.csv")
    ap.add_argument("--ownership", default="data/review/ownership_cache.json")
    ap.add_argument("--labels", default="review/doc-lap/nhan-chot.csv")
    ap.add_argument("--key", default="data/review/doc-lap/key.csv")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    e = pd.read_csv(a.pairs)
    e = e[e.model_id.isin(MODELS)]
    g = e.groupby("package_name").agg(flag=("temporal_flag", lambda s: bool((s == 1).any())), label=("content_label", "first"))
    own = owners_of(pd.read_csv(a.intent), json.loads(Path(a.ownership).read_text(encoding="utf-8")))
    L = pd.read_csv(a.labels, dtype=str).merge(pd.read_csv(a.key, dtype=str)[["id", "nhom", "luat_canh_bao"]], on="id")
    names = sorted(set(g.index) | set(L.ten_goi))
    cl = clusters(names, own)
    res: dict = {"seed": SEED, "replicates": B, "owners_known": {"flagged": int(sum(1 for n in g.index[g.flag] if n in own)),
                                                                   "flagged_total": int(g.flag.sum())}}
    rh = g[g.label == "registered_hallucination"]
    res["rule_recall_registered"] = boot(pd.DataFrame({"name": rh.index, "x": rh.flag.astype(int).values}), cl, rng)
    fl = g[g.flag]
    res["rule_precision_380"] = boot(pd.DataFrame({"name": fl.index, "x": (fl.label == "registered_hallucination").astype(int).values}), cl, rng)
    fl2 = fl[fl.label != "uncertain"]
    res["rule_precision_excl_uncertain"] = boot(pd.DataFrame({"name": fl2.index, "x": (fl2.label == "registered_hallucination").astype(int).values}), cl, rng)
    k = L[L.nhan_chot != "Chưa xác định"]
    rs = L[L.nhom == "registered_hallucination"]
    res["content_registered_suspicious"] = boot(pd.DataFrame({"name": rs.ten_goi, "x": (rs.nhan_chot == "Đáng ngờ").astype(int).values}), cl, rng)
    sp = k[k.nhan_chot == "Đáng ngờ"]
    res["content_rule_recall"] = boot(pd.DataFrame({"name": sp.ten_goi, "x": (sp.luat_canh_bao == "1").astype(int).values}), cl, rng)
    fk = k[k.luat_canh_bao == "1"]
    res["content_rule_precision"] = boot(pd.DataFrame({"name": fk.ten_goi, "x": (fk.nhan_chot == "Đáng ngờ").astype(int).values}), cl, rng)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
