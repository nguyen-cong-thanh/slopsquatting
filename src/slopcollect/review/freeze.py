"""Chốt một bản nhãn cố định (để viết bài và phát hành), kèm mã băm SHA-256 của từng tệp.

Tách hai phần theo chính sách phát hành (docs/du-lieu/phat-hanh-du-lieu.md):
  labels_registered.csv     tên CÓ trên PyPI ở bản chụp: nhãn, mã tiêu chí, cờ, bậc bằng chứng, dấu hiệu chủ đích. Công bố được.
  labels_unregistered.csv   tên bịa CHƯA ai đăng ký. KHÔNG công bố công khai (kẻ xấu có thể đăng ký trước).
  review_decisions.csv      quyết định duyệt từng tên (2.167 tên) kèm ghi chú
  resnapshot_review.csv     27 tên bịa bị đăng ký giữa hai lần chụp PyPI, đã đọc tay
  agreement.json            độ đồng thuận hai lượt duyệt mù (AI–AI) trên phiếu P3, tính trước khi đối chiếu
  MANIFEST.json             phiên bản, nguồn, số dòng, SHA-256

  .venv/bin/python -m slopcollect.review.freeze --out data/release/labels-v1-20261130
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from slopcollect.stages.label import LABELER_VERSION


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def kappa(pairs: list[tuple[str, str]]) -> dict:
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return {"n": n, "agree": sum(a == b for a, b in pairs), "observed": round(po, 4), "kappa": round((po - pe) / (1 - pe), 4)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--overrides", default="data/review/overrides.csv")
    ap.add_argument("--overrides-before", default="data/review/overrides_P3_20261130_before_reconcile.csv")
    ap.add_argument("--ai-r2", default="data/incoming/data-20261130/data/curated/r2-ai-independent-20261130/R2_AI_P3.csv")
    ap.add_argument("--review", default="data/review/review_P3.csv")
    ap.add_argument("--intent", default="data/review/intent_P3.csv")
    ap.add_argument("--resnapshot", default="data/resnapshot/20261130/manual_review.csv")
    ap.add_argument("--reconcile", default="data/review/reconcile_20261130.csv")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True, timeout=120)
    sid = conn.execute("SELECT snapshot_id FROM v_latest_snapshot").fetchone()[0]
    rows = conn.execute(
        "SELECT l.norm_name, l.label, l.rule, ps.exists_on_pypi, ps.registrable, ps.reason, "
        "(SELECT GROUP_CONCAT(DISTINCT v.model_key) FROM v_mentions v WHERE v.norm_name = l.norm_name) AS models, "
        "(SELECT COUNT(DISTINCT v.prompt_id) FROM v_mentions v WHERE v.norm_name = l.norm_name) AS n_prompts, "
        "rr.observed_at "
        "FROM labels l JOIN package_status ps ON ps.norm_name = l.norm_name AND ps.snapshot_id = ? "
        "LEFT JOIN v_releases_removed rr ON rr.norm_name = l.norm_name "
        "WHERE l.labeler_version = ? ORDER BY l.norm_name", (sid, LABELER_VERSION)).fetchall()
    conn.close()

    ov = {r["norm_name"]: r for r in csv.DictReader(open(a.overrides, encoding="utf-8"))}
    intent = {r["norm_name"]: r for r in csv.DictReader(open(a.intent, encoding="utf-8"))} if Path(a.intent).exists() else {}
    cols = ["norm_name", "label", "criterion", "reviewed", "rule", "registrable", "unregistrable_reason", "releases_removed",
            "releases_removed_observed_at", "evidence_tier", "content_basis", "intent_signals", "same_owner_names", "models", "n_prompts"]
    reg, unreg = [], []
    for n, lab, rule, exists, registrable, reason, models, n_prompts, rr in rows:
        o, it = ov.get(n), intent.get(n, {})
        rec = {"norm_name": n, "label": lab, "criterion": o["criterion"] if o else "", "reviewed": int(bool(o)), "rule": rule,
               "registrable": registrable, "unregistrable_reason": reason or "", "releases_removed": int(rr is not None),
               "releases_removed_observed_at": rr or "", "evidence_tier": it.get("evidence_tier", ""),
               "content_basis": it.get("content_basis", ""), "intent_signals": it.get("intent_signals", ""),
               "same_owner_names": it.get("same_owner_names", ""), "models": models or "", "n_prompts": n_prompts}
        (reg if exists else unreg).append(rec)
    for name, data in (("labels_registered.csv", reg), ("labels_unregistered.csv", unreg)):
        with open(out / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(data)
    shutil.copyfile(a.overrides, out / "review_decisions.csv")
    if Path(a.resnapshot).exists():
        shutil.copyfile(a.resnapshot, out / "resnapshot_review.csv")
    if Path(a.reconcile).exists():
        shutil.copyfile(a.reconcile, out / "reconcile.csv")

    # Đồng thuận hai lượt duyệt mù, trên nhãn TRƯỚC đối chiếu (đúng thời điểm khóa kết quả của lượt hai).
    before = {r["norm_name"]: r["override_label"] for r in csv.DictReader(open(a.overrides_before, encoding="utf-8"))}
    ai = {r["norm_name"]: r["r2_label"] for r in csv.DictReader(open(a.ai_r2, encoding="utf-8-sig"))}
    ev = {r["norm_name"]: r for r in csv.DictReader(open(a.review, encoding="utf-8"))}
    pairs = [(before[n], ai[n]) for n in before if n in ai]
    readable = [(before[n], ai[n]) for n in before if n in ai and ev.get(n, {}).get("content") == "ok"]
    agreement = {
        "note": "Hai lượt duyệt độc lập, đều là AI: lượt 1 (Claude, quy trình P3) và lượt 2 (12 phiên AI mới của cộng sự, chỉ thấy "
                "phiếu bằng chứng và quy trình, không thấy nhãn lượt 1). Không có người duyệt. Tính trên nhãn lượt 1 trước đối chiếu.",
        "all": kappa(pairs), "content_readable": kappa(readable),
        "after_reconcile_changed": sum(1 for n in before if ov[n]["override_label"] != before[n]),
    }
    (out / "agreement.json").write_text(json.dumps(agreement, ensure_ascii=False, indent=2))

    files = sorted(p for p in out.iterdir() if p.name != "MANIFEST.json")
    manifest = {
        "release": out.name, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "labeler_version": LABELER_VERSION, "pypi_snapshot": sid,
        "counts": {"registered": dict(Counter(r["label"] for r in reg)), "unregistered": dict(Counter(r["label"] for r in unreg))},
        "public": ["labels_registered.csv", "review_decisions.csv", "resnapshot_review.csv", "reconcile.csv", "agreement.json"],
        "restricted": ["labels_unregistered.csv"],
        "files": {p.name: {"sha256": _sha(p), "bytes": p.stat().st_size} for p in files},
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({k: manifest[k] for k in ("release", "pypi_snapshot", "counts")}, ensure_ascii=False, indent=2))
    print(json.dumps(agreement, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
