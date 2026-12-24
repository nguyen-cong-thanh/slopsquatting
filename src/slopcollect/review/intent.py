"""Bậc bằng chứng và dấu hiệu chủ đích cho nhóm "tên bịa bị đăng ký, không có nội dung" (registered_hallucination).

Nhóm này KHÔNG được gọi là "bị chiếm tên": nhãn chỉ nói tên bịa đã có người đăng ký và gói không có chức năng. Lệnh này
thêm hai lớp thông tin để người đọc tự đánh giá mức tin cậy, không đổi nhãn:

Bậc bằng chứng về thứ tự "model nói ra trước, người khác đăng ký sau" (evidence_tier):
  observed   tên vắng ở bản chụp PyPI trước, có câu trả lời model đã ghi TRƯỚC lần tải lên đầu tiên (chụp lại PyPI)
  release    đăng ký sau ngày phát hành của ít nhất một model đã gợi ý tên
  cutoff     chỉ suy ra: đăng ký sau mốc dữ liệu + khoảng đệm của model

Nhóm con theo nội dung (content_basis):
  inspected      đã đọc file phát hành, không có chức năng
  files_removed  PyPI JSON trả 404 lúc thu (đã gỡ hết bản phát hành): nhãn dựa vào lúc rà, nay không kiểm lại được

Dấu hiệu chủ đích (intent_signals, chỉ là dấu hiệu, không chứng minh ý đồ):
  same_owner_k    cùng chủ sở hữu PyPI với k tên khác trong tập đã duyệt (tên rỗng/giữ chỗ/không chắc)
  burst           cùng chủ tải lên một tên khác trong tập trong vòng 60 phút
  reserve_words   mô tả tự nhận giữ tên / placeholder / coming soon
  template_text   mô tả là văn bản mẫu của công cụ tạo dự án ("Add your description here"...) hoặc trống
  no_identity     không tác giả, không URL dự án
  multi_model     ≥ 2 model (kể cả bản cũ) đã gợi ý tên
  owner_named     tên chủ sở hữu xuất hiện trong mô tả (có danh tính gắn với dự án; giảm nghi ngờ)
  org_owner       chủ là một tổ chức trên PyPI hoặc tài khoản chính thức (ví dụ aws); cần xem tổ chức có liên quan tới tên không

Chỉ đọc PyPI JSON (trường ownership, ngày tải lên). Không tải, không cài, không chạy gói.

  .venv/bin/python -m slopcollect.review.intent --out data/review/intent_P3.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from slopcollect.review.evidence import UA

RESERVE = re.compile(r"place ?holder|reserv|coming soon|name (?:hold|squat)|no (?:code|functionality)|not yet functional|early[- ]stage", re.I)
TEMPLATE = re.compile(r"^\s*$|add your description here|a short description|my (?:new )?(?:package|project)|^#\s*[\w.-]+\s*$", re.I)
OFFICIAL = {"aws", "google", "microsoft", "azure", "meta", "nvidia", "pypa", "python"}
REF_MODELS_SUFFIX = ("-deepinfra", "-internal", "-kali")


def _get(name: str) -> tuple[int, dict | None]:
    req = urllib.request.Request(f"https://pypi.org/pypi/{name}/json", headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, None


def fetch(names: list[str], cache_path: Path, workers: int = 8) -> dict[str, dict]:
    cache: dict[str, dict] = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    todo = [n for n in names if n not in cache]

    def one(n: str) -> tuple[str, dict]:
        status, pj = _get(n)
        if not pj:
            return n, {"status": status}
        times = [f.get("upload_time_iso_8601") for fs in (pj.get("releases") or {}).values() for f in fs if f.get("upload_time_iso_8601")]
        info = pj.get("info") or {}
        own = pj.get("ownership") or {}
        return n, {"status": status, "owners": sorted(r["user"] for r in own.get("roles") or []), "org": own.get("organization"),
                   "first_upload": min(times) if times else None, "author": info.get("author") or info.get("author_email") or "",
                   "urls": bool(info.get("project_urls") or info.get("home_page")), "summary": info.get("summary") or "",
                   "desc": (info.get("description") or "")[:1500]}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for n, v in pool.map(one, todo):
            cache[n] = v
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=0))
    return cache


def _dt(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--overrides", default="data/review/overrides.csv")
    ap.add_argument("--review", default="data/review/review_P3.csv")
    ap.add_argument("--resnapshot", default="data/resnapshot/20261130/manual_review.csv")
    ap.add_argument("--cache", default="data/review/ownership_cache.json")
    ap.add_argument("--out", default="data/review/intent_P3.csv")
    a = ap.parse_args()

    ov = {r["norm_name"]: r for r in csv.DictReader(open(a.overrides, encoding="utf-8"))}
    ev = {r["norm_name"]: r for r in csv.DictReader(open(a.review, encoding="utf-8"))}
    rs = {r["norm_name"]: r for r in csv.DictReader(open(a.resnapshot, encoding="utf-8"))} if Path(a.resnapshot).exists() else {}

    # Tập so khớp chủ sở hữu: mọi tên đã duyệt không phải gói thật, cộng các tên mới đăng ký đã duyệt tay.
    pool_names = sorted({n for n, r in ov.items() if r["override_label"] != "real"} | set(rs))
    meta = fetch(pool_names, Path(a.cache))
    by_owner: dict[str, list[str]] = defaultdict(list)
    for n in pool_names:
        for u in meta.get(n, {}).get("owners") or []:
            by_owner[u].append(n)

    targets = [n for n, r in ov.items() if r["override_label"] == "registered_hallucination"]
    targets += [n for n, r in rs.items() if r["label"] == "registered_hallucination"]
    rows = []
    for n in sorted(set(targets)):
        m, e = meta.get(n, {}), ev.get(n, {})
        if n in rs:
            tier, basis, models = "observed", "inspected", []
            src = "resnapshot-20261130"
        else:
            tier = "release" if e.get("released_before_upload") else "cutoff"
            basis = "files_removed" if e.get("pypi_api") == "404" or m.get("status") == 404 else "inspected"
            models = [x for x in (e.get("models") or "").split(";") if x]
            src = "snapshot-20261112"
        sig = []
        owners = m.get("owners") or []
        others = sorted({o for u in owners for o in by_owner[u]} - {n})
        if others:
            sig.append(f"same_owner_{len(others)}")
        fu = _dt(m.get("first_upload"))
        if fu and any((t := _dt(meta.get(o, {}).get("first_upload"))) and abs(t - fu) <= timedelta(minutes=60) for o in others):
            sig.append("burst")
        text = f"{m.get('summary', '')}\n{m.get('desc', '')}" if m else f"{e.get('summary', '')}\n{e.get('desc_head', '')}"
        if RESERVE.search(text):
            sig.append("reserve_words")
        if TEMPLATE.search((m.get("summary") if m else e.get("summary")) or ""):
            sig.append("template_text")
        if m and not m.get("author") and not m.get("urls"):
            sig.append("no_identity")
        n_models = len(models) if models else int(rs.get(n, {}).get("n_models") or 0)
        if n_models >= 2:
            sig.append("multi_model")
        if any(re.sub(r"[^a-z0-9]", "", u.lower()) in re.sub(r"[^a-z0-9]", "", text.lower()) and len(u) >= 4 for u in owners):
            sig.append("owner_named")
        if any(u.lower() in OFFICIAL for u in owners) or m.get("org"):
            sig.append("org_owner")
        rows.append({"norm_name": n, "source": src, "evidence_tier": tier, "content_basis": basis,
                     "first_upload": m.get("first_upload") or e.get("first_upload") or "", "n_models": n_models,
                     "owners": ";".join(owners), "same_owner_names": ";".join(others), "intent_signals": ";".join(sig)})

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} tên; bậc bằng chứng:", dict(Counter(r["evidence_tier"] for r in rows)))
    print("bậc × nội dung:", dict(Counter((r["evidence_tier"], r["content_basis"]) for r in rows)))
    print("dấu hiệu:", dict(Counter(s.split("_")[0] + "_owner" if s.startswith("same_owner") else s
                                    for r in rows for s in r["intent_signals"].split(";") if s)))
    print("không có dấu hiệu nào:", sum(1 for r in rows if not r["intent_signals"]))
    big = Counter(u for r in rows for u in r["owners"].split(";") if u)
    print("chủ giữ ≥2 tên trong nhóm:", {u: k for u, k in big.items() if k >= 2})


if __name__ == "__main__":
    main()
