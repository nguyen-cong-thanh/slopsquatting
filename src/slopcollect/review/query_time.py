"""Thời điểm truy vấn model so với hai bản chụp PyPI (góp ý lần hai của thầy Thọ, mục 7; việc B4).

Câu trả lời được thu từ 11 đến 26/11/2026, bản chụp PyPI thứ nhất ngày 12/11, thứ hai ngày 30/11. Với mỗi tên trong phạm vi
bài (nhãn rules-v3-5f), so lần tải lên đầu tiên (package_features.first_release_at) với lần đầu tiên một model trong phạm
vi gợi ý tên đó (MIN generations.created_at qua v_mentions), rồi xếp vào một trong bốn trạng thái:

  registered_at_query     tải lên trước lần gợi ý đầu tiên
  registered_after_query  có trong bản chụp nhưng tải lên sau lần gợi ý đầu tiên
  absent_at_snapshots     không có trong bản chụp (nhãn hallucinated_absent; tên mới có ở bản chụp 30/11 tính riêng)
  indeterminate           có trong bản chụp nhưng không biết ngày tải lên (gói đã gỡ file, thiếu lịch sử)

Cùng lần quét, ghi bảng theo cặp (gói, model) (góp ý mục 6.4, việc B3) cho mọi tên đã có trên PyPI: pairs.csv.gz với
package_name, model_id, query_timestamp (lần đầu model gợi ý tên), first_upload_timestamp, cutoff_timestamp, cutoff_source,
release_timestamp, delta_cutoff_days, delta_release_days, temporal_flag (T(p, m) = 1 khi Δrel > 0 hoặc Δcut > 30 ngày),
content_label (nhãn của tên), registry_status (trạng thái ở trên). File này thuộc bộ dữ liệu cấp khi có yêu cầu; repo
công khai chỉ nhận các dòng của 32 tên ảo giác đã bị đăng ký.

  PYTHONPATH=src .venv/bin/python -m slopcollect.review.query_time --out data/exports/query-time-20261222
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path

import tomllib

import pandas as pd

from slopcollect.review.scope import PAPER_LABELER_VERSION, in_scope_sql
from slopcollect.util import parse_time


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--resnapshot", default="data/resnapshot/20261130/manual_review.csv")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    ap.add_argument("--out", required=True)
    ap.add_argument("--reuse", action="store_true", help="dùng lại name_model_first_query.parquet đã ghi (khỏi quét v_mentions)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True, timeout=120)
    lab = pd.read_sql_query("SELECT norm_name, label FROM labels WHERE labeler_version = ?", conn,
                            params=[PAPER_LABELER_VERSION]).set_index("norm_name")
    first = pd.read_sql_query("SELECT norm_name, first_release_at FROM package_features", conn).set_index("norm_name")
    q = (f"SELECT v.norm_name, g.model_key, MIN(g.created_at) AS first_query, MAX(g.created_at) AS last_query FROM v_mentions v "
         f"JOIN generations g ON g.gen_id = v.gen_id WHERE {in_scope_sql('g')} GROUP BY v.norm_name, g.model_key")
    cache = out / "name_model_first_query.parquet"
    if a.reuse and cache.exists():
        P = pd.read_parquet(cache)
    else:
        P = pd.read_sql_query(q, conn)
        P.to_parquet(cache)
    m = P.groupby("norm_name").agg(first_query=("first_query", "min"), last_query=("last_query", "max"))
    d = lab.join(m, how="left").join(first, how="left")
    fq = d.first_query.map(lambda x: parse_time(x) if isinstance(x, str) else None)
    fu = d.first_release_at.map(lambda x: parse_time(x) if isinstance(x, str) else None)

    def status(lb, q, u):
        if lb == "hallucinated_absent":
            return "absent_at_snapshots"
        if lb == "stdlib":
            return "stdlib"
        if pd.isna(u) or pd.isna(q):
            return "indeterminate"
        return "registered_after_query" if u >= q else "registered_at_query"

    d["status"] = [status(lb, q, u) for lb, q, u in zip(d.label, fq, fu)]
    res = {"labeler_version": PAPER_LABELER_VERSION, "names": int(len(d)),
           "query_window": [str(fq.dropna().min()), str(max(parse_time(x) for x in d.last_query if isinstance(x, str)))],
           "status": dict(Counter(d.status)),
           "status_by_label": {k: dict(Counter(g.status)) for k, g in d.groupby("label")}}
    after = d[d.status == "registered_after_query"]
    res["registered_after_query"] = {"by_label": dict(Counter(after.label)),
                                     "names": sorted(after.index) if len(after) <= 60 else None}
    rh = d[d.label == "registered_hallucination"]
    res["registered_hallucinations"] = dict(Counter(rh.status))
    rs = pd.read_csv(a.resnapshot)
    rs = rs[rs.norm_name.isin(m.index)]  # chỉ tên do model trong phạm vi gợi ý
    res["new_in_second_snapshot"] = {"names": int(len(rs)), "labels": dict(Counter(rs.label))}
    # bảng theo cặp (gói, model) cho các tên đã có trên PyPI
    with open(a.cutoffs, "rb") as f:
        cfg = tomllib.load(f)
    E = P[P.norm_name.isin(d.index[~d.label.isin(["hallucinated_absent", "stdlib"])])].copy()
    E = E[E.model_key.isin(cfg)]
    fu_map = {k: v for k, v in fu.items() if not pd.isna(v)}
    E["first_upload_timestamp"] = E.norm_name.map(fu_map)
    E["cutoff_timestamp"] = E.model_key.map(lambda k: pd.Timestamp(cfg[k]["date"]))
    E["release_timestamp"] = E.model_key.map(lambda k: pd.Timestamp(cfg[k]["released"]))
    E["cutoff_source"] = E.model_key.map(lambda k: "upper_bound" if cfg[k].get("bound") == "upper" else cfg[k].get("kind", ""))
    up = pd.to_datetime(E.first_upload_timestamp, utc=True).dt.tz_convert(None)
    E["delta_cutoff_days"] = (up - E.cutoff_timestamp).dt.days
    E["delta_release_days"] = (up - E.release_timestamp).dt.days
    E["temporal_flag"] = ((E.delta_release_days > 0) | (E.delta_cutoff_days > 30)).astype("Int64").where(up.notna())
    E["content_label"] = E.norm_name.map(d.label)
    E["registry_status"] = E.norm_name.map(d.status)
    E = E.rename(columns={"norm_name": "package_name", "model_key": "model_id", "first_query": "query_timestamp"}).drop(columns="last_query")
    E.to_csv(out / "pairs.csv.gz", index=False)
    res["pairs"] = {"rows": int(len(E)), "names": int(E.package_name.nunique()),
                    "temporal_flag": {str(k): int(v) for k, v in E.temporal_flag.value_counts(dropna=False).items()},
                    "registered_hallucination_pairs": int((E.content_label == "registered_hallucination").sum()),
                    "registered_hallucination_pairs_flagged": int(((E.content_label == "registered_hallucination") & (E.temporal_flag == 1)).sum())}
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    d[["label", "first_query", "first_release_at", "status"]].to_parquet(out / "status.parquet")
    print(json.dumps(res, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
