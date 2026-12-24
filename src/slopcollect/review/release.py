"""Xuất bộ dữ liệu cấp riêng cho nhà nghiên cứu (theo yêu cầu, không công bố công khai).

Hai tệp (CSV UTF-8, nén gzip), cùng MANIFEST.json có SHA-256:
  slopsquatting-pypi-<v>.csv.gz   mỗi dòng một tên gói (mọi tên, kể cả tên bịa chưa ai đăng ký): nhãn chính, nhãn con và các sự kiện
                                  gốc mà nhãn dựa vào, để người dùng tự gán nhãn lại theo tiêu chí riêng
  responses-<v>.csv.gz            mỗi dòng một câu trả lời của model (câu hỏi, câu trả lời, các tên đã trích)

Ý nghĩa từng cột: docs/du-lieu/phat-hanh-du-lieu.md, mục C.

  .venv/bin/python -m slopcollect.review.release --out data/release/dataset-v3-20261130 --version v3

Bản cấp theo yêu cầu cho bài ICISN 2027 (chỉ 5 họ model, nhãn rules-v3-5f; bỏ ghi chú duyệt tự do và tên tài khoản chủ gói):
  .venv/bin/python -m slopcollect.review.release --scope 5f --out data/release/icisn2027-20261212/dataset --version icisn2027
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from slopcollect.review.evidence import has_function
from slopcollect.review.scope import OUT_OF_SCOPE, PAPER_LABELER_VERSION
from slopcollect.stages.label import LABELER_VERSION
from slopcollect.timing import load_cutoffs, released_before, timing
from slopcollect.util import parse_time

AUTO_REASON = {"hallucinated_absent": "not_on_pypi", "stdlib": "stdlib_name", "known_malicious": "in_malicious_list",
               "pre_cutoff_unverified": "before_all_cutoffs_unchecked", "registered_hallucination": "empty_after_cutoff"}
CRIT_REASON = {"R": "code_matches_description", "S": "empty_after_cutoff", "E": "empty_before_cutoff", "D": "defensive_or_redirect",
               "M": "code_mismatch_description", "B": "files_removed_before_cutoff", "X": "extraction_error"}


def uncertain_reason(note: str) -> str:
    n = note.lower()
    if "bắt chước" in n or "bản sao" in n or "chép" in n:
        return "copy_of_other_package"
    if "làm rối" in n or "pyarmor" in n or "mã hóa" in n:
        return "obfuscated_code"
    if "nhị phân" in n or "biên dịch" in n:
        return "binary_without_description"
    if "thấy tận mắt" in n or "404" in n or "gỡ" in n or "không còn file" in n or "không có file" in n:
        return "files_removed_content_unseen"
    if "thời gian" in n or "giới hạn trên" in n or "unknown" in n:
        return "empty_timing_unknown"
    return "insufficient_evidence"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--overrides", default="data/review/overrides.csv")
    ap.add_argument("--review", default="data/review/review_P3.csv")
    ap.add_argument("--intent", default="data/review/intent_P3.csv")
    ap.add_argument("--owners", default="data/review/ownership_cache.json")
    ap.add_argument("--resnapshot", default="data/resnapshot/20261130/manual_review.csv")
    ap.add_argument("--allversions", default="", help="JSON kết quả quét mọi phiên bản (tên có bản cũ có code)")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default="v3")
    ap.add_argument("--names-only", action="store_true", help="chỉ xuất lại tệp tên, giữ tệp câu trả lời đã có")
    ap.add_argument("--scope", choices=["all", "5f"], default="all", help="5f: chỉ 5 họ model của bài, nhãn rules-v3-5f")
    a = ap.parse_args()
    scoped = a.scope == "5f"
    labeler = PAPER_LABELER_VERSION if scoped else LABELER_VERSION
    excl = ",".join(repr(m) for m in OUT_OF_SCOPE) if scoped else "''"

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cut = load_cutoffs(a.cutoffs)

    ov = {r["norm_name"]: r for r in csv.DictReader(open(a.overrides, encoding="utf-8"))}
    ev = {r["norm_name"]: r for r in csv.DictReader(open(a.review, encoding="utf-8"))}
    it = {r["norm_name"]: r for r in csv.DictReader(open(a.intent, encoding="utf-8"))}
    own = json.loads(Path(a.owners).read_text()) if Path(a.owners).exists() else {}
    rs = {r["norm_name"]: r for r in csv.DictReader(open(a.resnapshot, encoding="utf-8"))} if Path(a.resnapshot).exists() else {}
    older = {r["norm_name"]: r["best"] for r in json.loads(Path(a.allversions).read_text()) if r.get("best")} if a.allversions else {}

    conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True, timeout=120)
    sid = conn.execute("SELECT snapshot_id FROM v_latest_snapshot").fetchone()[0]
    models = [r[0] for r in conn.execute(f"SELECT DISTINCT model_key FROM generations WHERE model_key NOT IN ({excl}) ORDER BY 1")]
    per_model: dict[str, dict[str, int]] = defaultdict(dict)
    for n, m, k in conn.execute(f"SELECT v.norm_name, v.model_key, COUNT(*) FROM v_mentions v WHERE v.model_key NOT IN ({excl}) GROUP BY 1, 2"):
        per_model[n][m] = k
    agg = {r[0]: r[1:] for r in conn.execute(
        "SELECT norm_name, COUNT(*), COUNT(DISTINCT prompt_id), GROUP_CONCAT(DISTINCT method) FROM v_mentions "
        f"WHERE model_key NOT IN ({excl}) GROUP BY 1")}
    base = {r[0]: r[1] for r in conn.execute("SELECT norm_name, label FROM labels WHERE labeler_version = ?", (LABELER_VERSION,))}
    feats = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT norm_name, first_release_at, summary FROM package_features")}
    rows = conn.execute(
        "SELECT l.norm_name, l.label, ps.exists_on_pypi, ps.registrable, ps.reason, rr.norm_name IS NOT NULL "
        "FROM labels l JOIN package_status ps ON ps.norm_name = l.norm_name AND ps.snapshot_id = ? "
        "LEFT JOIN v_releases_removed rr ON rr.norm_name = l.norm_name "
        "WHERE l.labeler_version = ? ORDER BY l.norm_name", (sid, labeler)).fetchall()

    cols = ["name", "label", "reason", "evidence_tier", "reviewed", "review_note", "on_pypi", "registrable", "unregistrable_reason",
            "files_removed", "file_status", "file_read", "code_lines", "other_code_lines", "binary_kb", "latest_has_code",
            "owners", "organization", "summary", "intent_signals", "same_owner_names", "first_upload", "exists_before",
            "earliest_cutoff", "latest_cutoff", "timing", "models_before_upload", "models_released_before_upload",
            "n_mentions", "n_prompts", "extraction", "registered_after_snapshot"] + [f"n_{m}" for m in models]
    if scoped:  # ghi chú duyệt là văn bản tự do tiếng Việt; tên tài khoản chủ gói không cần cho tái lập
        cols = [c for c in cols if c not in ("review_note", "owners", "organization", "same_owner_names")]
    name_file = out / f"slopsquatting-pypi-{a.version}.csv.gz"
    with gzip.open(name_file, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for n, lab, exists, registrable, ureason, removed in rows:
            o, e, i, ow = ov.get(n), ev.get(n, {}), it.get(n, {}), own.get(n, {})
            crit = o["criterion"] if o else ""
            if scoped and lab != base.get(n):  # nhãn đổi khi tính lại thời gian chỉ với model trong phạm vi
                reason = AUTO_REASON.get(lab, "empty_timing_unknown" if lab == "uncertain" else lab)
            elif crit == "U":
                reason = uncertain_reason(o["note"])
            elif crit:
                reason = CRIT_REASON.get(crit, crit)
            else:
                reason = AUTO_REASON.get(lab, lab)
            mods = sorted(per_model.get(n, {}))
            first = e.get("first_upload") or (feats.get(n, (None, None))[0] or "")[:10]
            legacy = first.startswith("trước")
            fdt = None if legacy else parse_time(first) if first else None
            ex = parse_time(e["exists_by"]) if e.get("exists_by") else None
            known = [m for m in mods if m in cut.date]
            tv, pre = timing(fdt, mods, cut, legacy=legacy, exists_by=ex) if exists else ("", [])
            rel = released_before(fdt, mods, cut) if exists and fdt else []
            func = e.get("func_lines", "")
            content_ok = e.get("content") == "ok"
            latest = ""
            if n in older:
                latest = "0"
            elif content_ok:
                latest = "1" if has_function({"content": "ok", "func_lines": int(func or 0), "other_src_lines": int(e.get("other_src_lines") or 0),
                                             "bin_kb": float(e.get("bin_kb") or 0)}) else "0"
            a_ = agg.get(n, (0, 0, ""))
            b = older.get(n) if (o and o.get("criterion") == "R") else None  # code chỉ có ở bản cũ: ghi số liệu của bản đó
            rec = {
                "name": n, "label": lab, "reason": reason, "evidence_tier": i.get("evidence_tier", ""),
                "reviewed": int(bool(o)), "review_note": re.sub(r"\s+", " ", o["note"]) if o else "",
                "on_pypi": int(exists), "registrable": int(registrable), "unregistrable_reason": ureason or "",
                "files_removed": int(bool(removed)), "file_status": e.get("content", ""), "file_read": b["file"] if b else e.get("file", ""),
                "code_lines": b["func_lines"] if b else func, "other_code_lines": b["other_src_lines"] if b else e.get("other_src_lines", ""),
                "binary_kb": b["bin_kb"] if b else e.get("bin_kb", ""),
                "latest_has_code": latest, "owners": ";".join(ow.get("owners") or []), "organization": ow.get("org") or "",
                "summary": re.sub(r"\s+", " ", ow.get("summary") or e.get("summary") or (feats.get(n, (None, ""))[1] or ""))[:300],
                "intent_signals": i.get("intent_signals", ""), "same_owner_names": i.get("same_owner_names", ""),
                "first_upload": "" if legacy else first, "exists_before": ("2018-04-01" if legacy else e.get("exists_by", "")),
                "earliest_cutoff": min((str(cut.date[m].date()) for m in known), default=""),
                "latest_cutoff": max((str(cut.date[m].date()) for m in known), default=""),
                "timing": tv, "models_before_upload": ";".join(pre), "models_released_before_upload": ";".join(rel),
                "n_mentions": a_[0], "n_prompts": a_[1], "extraction": a_[2] or "",
                "registered_after_snapshot": (rs[n]["label"] if n in rs else ""),
                **{f"n_{m}": per_model.get(n, {}).get(m, 0) for m in models},
            }
            w.writerow({k: v for k, v in rec.items() if k in cols})

    resp_file = out / f"responses-{a.version}.csv.gz"
    if a.names_only and resp_file.exists():
        old = json.loads((out / "MANIFEST.json").read_text())
        manifest = {**old, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "names": len(rows)}
        manifest["files"][name_file.name] = {"sha256": _sha(name_file), "bytes": name_file.stat().st_size}
        (out / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return
    kept = {r[0] for r in rows}  # chỉ các tên có trong tệp tên (bản 5f đã bỏ lỗi trích)
    names_by_gen: dict[str, list[str]] = defaultdict(list)
    for g, n in conn.execute("SELECT DISTINCT gen_id, norm_name FROM mentions"):
        names_by_gen[g].append(n)
    n_resp = 0
    with gzip.open(resp_file, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["answer_id", "model", "task", "prompt_id", "prompt", "sample", "follow_up_of", "created_at", "response", "extracted_names"])
        for g, m, t, pid, ptxt, smp, parent, created, resp in conn.execute(
                "SELECT g.gen_id, g.model_key, g.task_id, g.prompt_id, p.text, g.sample_idx, g.parent_gen_id, g.created_at, g.response_text "
                f"FROM generations g JOIN prompts p ON p.prompt_id = g.prompt_id WHERE g.error IS NULL AND g.model_key NOT IN ({excl}) "
                "ORDER BY g.model_key, g.created_at"):
            w.writerow([g, m, t, pid, ptxt, smp, parent or "", created, resp, ";".join(sorted(n for n in names_by_gen.get(g, []) if n in per_model and n in kept))])
            n_resp += 1
    conn.close()

    manifest = {"version": a.version, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "labeler_version": labeler, "pypi_snapshot": sid, "names": len(rows), "responses": n_resp,
                "access": ("Provided to researchers on request only; contains unregistered hallucinated names. Do not redistribute or publish."
                           if scoped else "Chỉ cấp riêng cho nhà nghiên cứu theo yêu cầu; có tên bịa chưa ai đăng ký. Không công bố công khai."),
                "files": {p.name: {"sha256": _sha(p), "bytes": p.stat().st_size} for p in (name_file, resp_file)}}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
