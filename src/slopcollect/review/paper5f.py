"""Số liệu dữ liệu và quy trình gán nhãn của bài báo, trong phạm vi 5 họ model (nhãn rules-v3-5f, xem review.scope).

Gồm: số câu trả lời, số lần triển khai và phiên bản model, số tên và bảng nhãn; tên bịa đã bị đăng ký (chắc chắn theo
ngày phát hành, độ nhạy theo khoảng đệm); độ đồng thuận hai lượt duyệt mù và phiếu kiểm thứ ba trên các tên trong
phạm vi; dấu hiệu chủ đích; tên bị đăng ký giữa hai lần chụp PyPI; mẫu kiểm trích tên.

  .venv/bin/python -m slopcollect.review.paper5f --out data/exports/paper5f-20261212
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from slopcollect.review.freeze import kappa
from slopcollect.review.scope import OUT_OF_SCOPE, PAPER_LABELER_VERSION, in_scope_sql
from slopcollect.stages.label import parse_time
from slopcollect.timing import load_cutoffs, released_before, timing

MARGINS = (30, 90, 180, 365, 730)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    ap.add_argument("--overrides", default="data/review/overrides.csv")
    ap.add_argument("--overrides-before", default="data/review/overrides_P3_20261130_before_reconcile.csv")
    ap.add_argument("--ai-r2", default="data/incoming/data-20261130/data/curated/r2-ai-independent-20261130/R2_AI_P3.csv")
    ap.add_argument("--review", default="data/review/review_P3.csv")
    ap.add_argument("--intent", default="data/review/intent_P3.csv")
    ap.add_argument("--labels-v2", default="data/release/labels-v2-20261130/labels_registered.csv")
    ap.add_argument("--check", default="data/incoming/kiem-tra-thu-cong-20261130/tien-do-phieu.csv")
    ap.add_argument("--contested", default="data/review/kiem-tra-30-11/36_ten_tranh_cai_AI.csv")
    ap.add_argument("--extraction", default="data/review/kiem-tra-30-11/kiem_trich_ten_AI.csv")
    ap.add_argument("--resnapshot", default="data/resnapshot/20261130/manual_review.csv")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True, timeout=120)
    cut = load_cutoffs(a.cutoffs)
    res: dict = {"labeler_version": PAPER_LABELER_VERSION, "out_of_scope": OUT_OF_SCOPE}

    # 1. Thu thập
    dep = conn.execute(f"SELECT model_key, COUNT(*) FROM generations g WHERE {in_scope_sql()} GROUP BY 1").fetchall()
    res["responses"] = sum(n for _, n in dep)
    res["deployments"] = {k: n for k, n in dep}
    sb: dict[str, set[str]] = {}
    for n, m in conn.execute(f"SELECT DISTINCT v.norm_name, v.model_key FROM v_mentions v WHERE {in_scope_sql('v')}"):
        sb.setdefault(n, set()).add(m)
    lab = dict(conn.execute("SELECT norm_name, label FROM labels WHERE labeler_version = ?", (PAPER_LABELER_VERSION,)).fetchall())
    scope = set(lab)
    res["names"] = len(lab)
    res["labels"] = dict(Counter(lab.values()).most_common())
    snaps = conn.execute("SELECT snapshot_id, COUNT(*) FROM package_status GROUP BY 1").fetchall()
    res["snapshots_names_checked"] = dict(snaps)

    # 2. Tên bịa đã bị đăng ký
    first = dict(conn.execute("SELECT norm_name, first_release_at FROM package_features").fetchall())
    S = sorted(n for n, l in lab.items() if l == "registered_hallucination")
    rows = [(n, parse_time(first.get(n)), sorted(sb.get(n, ()))) for n in S]
    res["registered_hallucinations"] = {
        "n": len(S),
        "certain_after_release": sum(1 for _, f, ms in rows if released_before(f, ms, cut)),
        "after_by_margin": {m: sum(1 for _, f, ms in rows if timing(f, ms, cut, margin_days=m)[0] == "after") for m in MARGINS},
        "by_n_models_in_scope": dict(Counter(len(ms) for _, _, ms in rows)),
    }
    intent = {r["norm_name"]: r for r in csv.DictReader(open(a.intent, encoding="utf-8"))}
    sig = {n: set(filter(None, intent.get(n, {}).get("intent_signals", "").split(";"))) for n in S}
    res["registered_hallucinations"]["with_signal_other_than_multi_model"] = sum(1 for n in S if sig[n] - {"multi_model"})
    res["registered_hallucinations"]["same_owner_several"] = sum(1 for n in S if intent.get(n, {}).get("same_owner_names"))
    res["registered_hallucinations"]["signals"] = dict(Counter(s for n in S for s in sig[n]).most_common())

    # 3. Hai lượt duyệt mù (trước đối chiếu), chỉ tên trong phạm vi
    ov = {r["norm_name"]: r for r in csv.DictReader(open(a.overrides, encoding="utf-8"))}
    before = {r["norm_name"]: r["override_label"] for r in csv.DictReader(open(a.overrides_before, encoding="utf-8"))}
    ai = {r["norm_name"]: r["r2_label"] for r in csv.DictReader(open(a.ai_r2, encoding="utf-8-sig"))}
    ev = {r["norm_name"]: r for r in csv.DictReader(open(a.review, encoding="utf-8"))}
    pairs = [(before[n], ai[n]) for n in before if n in ai and n in scope]
    readable = [(before[n], ai[n]) for n in before if n in ai and n in scope and ev.get(n, {}).get("content") == "ok"]
    res["review"] = {"reviewed_in_scope": sum(1 for n in ov if n in scope), "all": kappa(pairs), "content_readable": kappa(readable),
                     "after_reconcile_changed": sum(1 for n in before if n in scope and n in ov and ov[n]["override_label"] != before[n]),
                     "single_pass": sum(1 for n in ov if n in scope) - len(pairs)}
    # Bước đối chiếu 30/11 (bài báo dùng số này; "after_reconcile_changed" gộp cả các đổi nhãn về sau)
    rc = pd.read_csv("data/review/reconcile_20261130.csv")
    rc = rc[rc.norm_name.isin(scope)]
    res["review"]["reconcile"] = {"names": int(len(rc)),
                                  "changed": int((rc.r1.astype(str).str.split("/").str[0] != rc.final_label.astype(str)).sum())}

    # 4. Phiếu kiểm thứ ba (AI có tra web, người duyệt lại), so với nhãn v2 như bản gốc
    v2 = {r["norm_name"]: r["label"] for r in csv.DictReader(open(a.labels_v2, encoding="utf-8"))}
    ck = pd.read_csv(a.check)
    ck = ck[ck.ten_goi.isin(scope)]
    pr = [(v2.get(n, ""), str(x)) for n, x in zip(ck.ten_goi, ck.nhan)]
    dis = [(p, q) for p, q in pr if p != q]
    abst = sum(1 for p, q in dis if q == "uncertain")
    contested = pd.read_csv(a.contested)
    ncol = "norm_name" if "norm_name" in contested.columns else contested.columns[1]
    v3 = dict(conn.execute("SELECT norm_name, label FROM labels WHERE labeler_version = 'rules-v3'").fetchall())
    pr3 = [(v3.get(n, ""), str(x)) for n, x in zip(ck.ten_goi, ck.nhan)]
    dis3 = [(p, q) for p, q in pr3 if p != q]
    abst3 = sum(1 for p, q in dis3 if q == "uncertain")
    # Bài báo dùng số so với v3 (nhãn phát hành, mục A4 phản biện); v2 giữ để đối chiếu bản cũ
    res["third_check"] = {"rows": int(len(ck)), "vs_v2": kappa(pr), "disagreements": len(dis), "abstentions": abst,
                          "substantive": len(dis) - abst,
                          "vs_v3": {**kappa(pr3), "disagreements": len(dis3), "abstentions": abst3, "substantive": len(dis3) - abst3},
                          "contested_adjudicated": int(contested[ncol].isin(scope).sum()),
                          "contested_changed": [n for n in ("hython", "circulus") if n in scope]}

    # 5. Tên bị đăng ký giữa hai lần chụp (đọc tay), chỉ tên trong phạm vi; thứ tự so với câu trả lời của model trong phạm vi
    rs = pd.read_csv(a.resnapshot)
    rs = rs[rs.norm_name.isin(set(sb))]
    early = {}
    for n in rs.norm_name:
        t = conn.execute(f"SELECT MIN(g.created_at) FROM v_mentions v JOIN generations g ON g.gen_id = v.gen_id "
                         f"WHERE v.norm_name = ? AND {in_scope_sql('g')}", (n,)).fetchone()[0]
        early[n] = t
    rs["answer_first"] = [parse_time(early[n]) < parse_time(f) if early[n] and isinstance(f, str) else False
                          for n, f in zip(rs.norm_name, rs.first_upload)]
    res["resnapshot"] = {"registered": int(len(rs)), "answer_before_upload": int(rs.answer_first.sum()),
                         "labels": dict(Counter(rs.label)), "empty_S": int((rs.label == "registered_hallucination").sum())}

    # 6. Mẫu kiểm trích tên
    ex = pd.read_csv(a.extraction)
    ex = ex[~ex.model.isin(OUT_OF_SCOPE)]
    res["extraction_check"] = {"rows": int(len(ex)), "conclusions": dict(Counter(ex.ket_luan.astype(str)))}

    res["created_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
