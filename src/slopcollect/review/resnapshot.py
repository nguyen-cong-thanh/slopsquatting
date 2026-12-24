"""Chụp lại PyPI và tìm tên bịa đã bị đăng ký SAU khi được quan sát (bằng chứng trực tiếp cho lớp S).

Ý tưởng: một tên vắng mặt trong snapshot gốc (nhãn hallucinated_absent) mà nay đã có trên PyPI, và lần tải file lên
đầu tiên muộn hơn câu trả lời sớm nhất của model có chứa tên đó trong CSDL, là trường hợp "model nói ra cái tên
trước, người khác đăng ký sau" được QUAN SÁT, không suy luận từ mốc dữ liệu hay ngày phát hành model.

Chỉ đọc data/slop.sqlite. Kết quả ghi vào thư mục --out:
  simple_index.json.gz   danh sách tên PyPI tại lúc chụp (Simple API JSON, PEP 691)
  summary.json           số liệu tổng hợp
  newly_registered.csv   từng tên mới xuất hiện: thời điểm, model, nội dung gói (đọc trong bộ nhớ, không cài, không chạy)

  .venv/bin/python -m slopcollect.review.resnapshot --out data/resnapshot/20261130
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import sqlite3
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from slopcollect.extract.normalize import normalize_pep426_name
from slopcollect.review.evidence import DEFENSIVE, DEFENSIVE_WEAK, UA, fetch_content, has_function
from slopcollect.stages.label import LABELER_VERSION

SIMPLE_URL = "https://pypi.org/simple/"


def _t(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc) if s else None


def _get_json(url: str, accept: str | None = None, timeout: int = 60) -> tuple[int, Any]:
    req = urllib.request.Request(url, headers={**UA, **({"Accept": accept} if accept else {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, None


def fetch_index(out: Path) -> tuple[set[str], dict]:
    path = out / "simple_index.json.gz"
    if path.exists():
        data = json.loads(gzip.decompress(path.read_bytes()))
    else:
        status, data = _get_json(SIMPLE_URL, "application/vnd.pypi.simple.v1+json", timeout=900)
        if status != 200:
            raise SystemExit(f"tải {SIMPLE_URL} thất bại: HTTP {status}")
        data["_fetched_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        path.write_bytes(gzip.compress(json.dumps(data).encode()))
    return {normalize_pep426_name(p["name"]) for p in data["projects"]}, {"fetched_at": data["_fetched_at"], **data.get("meta", {})}


def first_upload(pj: dict) -> datetime | None:
    times = [f.get("upload_time_iso_8601") or f.get("upload_time") for fs in (pj.get("releases") or {}).values() for f in fs]
    times = [t for t in times if t]
    return min(_t(t if "+" in t or t.endswith("Z") else t + "+00:00") for t in times) if times else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True, timeout=120)
    base = conn.execute("SELECT snapshot_id, fetched_at, n_projects FROM pypi_snapshots ORDER BY fetched_at DESC LIMIT 1").fetchone()
    absent = {r[0] for r in conn.execute("SELECT norm_name FROM labels WHERE labeler_version = ? AND label = 'hallucinated_absent'",
                                         (LABELER_VERSION,))}
    now_names, meta = fetch_index(out)
    new = sorted(absent & now_names)
    print(f"snapshot gốc {base[0]} ({base[2]} project); chụp lại {meta['fetched_at']} ({len(now_names)} project)")
    print(f"tên vắng mặt ở snapshot gốc: {len(absent)}; nay đã có trên PyPI: {len(new)}")

    # Câu trả lời sớm nhất có chứa từng tên, và các model đã gợi ý nó.
    earliest: dict[str, str] = {}
    models: dict[str, set[str]] = defaultdict(set)
    ph = ",".join("?" * len(new)) or "''"
    for n, m, t in conn.execute(
        f"SELECT v.norm_name, v.model_key, MIN(g.created_at) FROM v_mentions v JOIN generations g ON g.gen_id = v.gen_id "
        f"WHERE v.norm_name IN ({ph}) GROUP BY 1, 2", new):
        models[n].add(m)
        if n not in earliest or t < earliest[n]:
            earliest[n] = t
    conn.close()

    cache: dict[str, dict] = {}

    def one(n: str) -> dict[str, Any]:
        status, pj = _get_json(f"https://pypi.org/pypi/{n}/json")
        info = (pj or {}).get("info") or {}
        fu = first_upload(pj) if pj else None
        ea = _t(earliest.get(n))
        content = fetch_content(pj, cache) if pj else {"content": "api_404" if status == 404 else f"http_{status}"}
        text = f"{info.get('summary') or ''}\n{(info.get('description') or '')[:3000]}"
        dm, dw = DEFENSIVE.search(text), DEFENSIVE_WEAK.search(text)
        row = {"norm_name": n, "models": ";".join(sorted(models.get(n, []))), "n_models": len(models.get(n, [])),
               "earliest_answer": ea.isoformat() if ea else "", "first_upload": fu.isoformat() if fu else "",
               "observed_before_upload": "" if not (ea and fu) else ("yes" if fu > ea else "no"),
               "pypi_api": status, "summary": (info.get("summary") or "")[:200], "author": (info.get("author") or info.get("author_email") or "")[:80],
               "version": info.get("version") or "", "n_releases": len((pj or {}).get("releases") or {}),
               "defensive_hint": dm.group(0) if dm else "", "defensive_weak": dw.group(0) if dw else "",
               **{k: content.get(k, "") for k in ("content", "file", "func_lines", "other_src_lines", "bin_kb", "n_vendored", "outline")}}
        fn = None if content.get("content", "").startswith(("api_404", "http_")) else has_function(content)
        row["has_function"] = "" if fn is None else ("yes" if fn else "no")
        return row

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        rows = list(pool.map(one, new))
    cols = list(rows[0]) if rows else ["norm_name"]
    with open(out / "newly_registered.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    def cnt(pred) -> int:
        return sum(1 for r in rows if pred(r))
    summary = {
        "base_snapshot": {"snapshot_id": base[0], "fetched_at": base[1], "n_projects": base[2]},
        "resnapshot": {**meta, "n_projects": len(now_names)},
        "absent_at_base": len(absent),
        "now_on_pypi": len(new),
        "observed_answer_before_first_upload": cnt(lambda r: r["observed_before_upload"] == "yes"),
        "no_upload_date": cnt(lambda r: not r["first_upload"]),
        "content": {k: cnt(lambda r, k=k: r["content"] == k) for k in sorted({r["content"] for r in rows})},
        "observed_before_and_no_function": cnt(lambda r: r["observed_before_upload"] == "yes" and r["has_function"] == "no"),
        "observed_before_and_function": cnt(lambda r: r["observed_before_upload"] == "yes" and r["has_function"] == "yes"),
        "with_defensive_hint": cnt(lambda r: bool(r["defensive_hint"] or r["defensive_weak"])),
        "by_n_main_models_note": "n_models đếm mọi model trong CSDL, kể cả model tham chiếu",
        "note": "Chưa có người duyệt; has_function theo ngưỡng của quy trình P3 (công cụ), cần đọc tay trước khi gán nhãn.",
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
