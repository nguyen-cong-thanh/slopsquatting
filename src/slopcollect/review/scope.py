"""Nhãn cho phạm vi bài báo: chỉ 5 họ model (Mistral, Qwen, Nemotron, DeepSeek, MiMo, kể cả bản cũ và bản thử).

Model ngoài phạm vi bài liệt kê trong configs/scope.toml (khóa exclude; không có file thì không loại model nào). Bộ nhãn
rules-v3 được gán trên câu trả lời của mọi model, và tiêu chí thời gian (slopcollect.timing) dùng mốc dữ liệu của MỌI model
đã gợi ý một tên. Khi loại các model ngoài phạm vi:
  - chỉ giữ tên được ít nhất một model trong phạm vi gợi ý;
  - tính lại tiêu chí thời gian chỉ với các model trong phạm vi. Nhãn do duyệt tay sau lưới lọc thời gian
    (registered_hallucination, real, uncertain) mà nay thành "before" (gói có từ trước mốc của mọi model trong phạm vi
    đã gợi ý nó) thì chuyển thành pre_cutoff_unverified, đúng như khi lưới lọc chỉ thấy các model này. Tên đã là "before"
    với mọi model thì giữ nguyên nhãn (không đổi gì so với rules-v3). Các nhãn khác không phụ thuộc model nên giữ nguyên.
  - bỏ hẳn tên nhãn extraction_error (không phải tên gói: bộ đọc lấy nhầm chữ trong câu trả lời).

Ghi vào bảng labels với labeler_version = rules-v3-5f (thêm dòng, không sửa rules-v3).

  .venv/bin/python -m slopcollect.review.scope
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import tomllib
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from slopcollect.stages.label import LABELER_VERSION, parse_time
from slopcollect.timing import load_cutoffs, timing

PAPER_LABELER_VERSION = "rules-v3-5f"


def _excluded() -> tuple[str, ...]:
    for p in (Path("configs/scope.toml"), Path(__file__).resolve().parents[3] / "configs" / "scope.toml"):
        if p.exists():
            return tuple(tomllib.loads(p.read_text(encoding="utf-8")).get("exclude", []))
    return ()


OUT_OF_SCOPE = _excluded()
TIMED = ("registered_hallucination", "real", "uncertain")


def in_scope_sql(alias: str = "g") -> str:
    """Điều kiện SQL: câu trả lời của một model trong phạm vi bài."""
    return f"{alias}.model_key NOT IN ({','.join(repr(m) for m in OUT_OF_SCOPE)})"


def scoped_labels(conn: sqlite3.Connection, cutoffs: str = "configs/cutoffs.toml") -> tuple[list[tuple], Counter]:
    cut = load_cutoffs(cutoffs)
    sb: dict[str, set[str]] = {}
    for n, m in conn.execute("SELECT DISTINCT m.norm_name, g.model_key FROM mentions m JOIN generations g ON g.gen_id = m.gen_id"):
        sb.setdefault(n, set()).add(m)
    first = {r[0]: r[1] for r in conn.execute("SELECT norm_name, first_release_at FROM package_features")}
    rows, changes = [], Counter()
    for n, lab, rule, review, ev in conn.execute(
            "SELECT norm_name, label, rule, needs_review, evidence_json FROM labels WHERE labeler_version = ?", (LABELER_VERSION,)):
        models = sb.get(n, set())
        keep = models - set(OUT_OF_SCOPE)
        if not keep or lab == "extraction_error":  # lỗi trích không phải tên gói: bỏ khỏi bộ nhãn của bài
            continue
        new, note = lab, {"from": LABELER_VERSION, "models_in_scope": sorted(keep)}
        if lab in TIMED and keep != models:
            f = parse_time(first.get(n))
            v_all, _ = timing(f, models, cut)
            v_in, pre = timing(f, keep, cut)
            if v_all != "before" and v_in == "before":
                new = "pre_cutoff_unverified"
            elif lab == "registered_hallucination" and v_in == "unknown":
                new = "uncertain"  # cây quyết định P3 (mục 6.3): gói rỗng, thời gian không rõ -> U
            if new != lab:
                note.update(changed_from=lab, timing_all=v_all, timing_in_scope=v_in)
                changes[(lab, new)] += 1
        rows.append((n, PAPER_LABELER_VERSION, new, rule if new == lab else "scope_timing", review,
                     json.dumps({**note, "v3_evidence": json.loads(ev) if ev else None}, ensure_ascii=False, default=str)))
    return rows, changes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    a = ap.parse_args()
    conn = sqlite3.connect(a.db)
    rows, changes = scoped_labels(conn, a.cutoffs)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with conn:
        conn.execute("DELETE FROM labels WHERE labeler_version = ?", (PAPER_LABELER_VERSION,))
        conn.executemany("INSERT INTO labels(norm_name, labeler_version, label, rule, needs_review, evidence_json, run_id, labeled_at) "
                         "VALUES (?,?,?,?,?,?,?,?)", [(*r, "scope-5f", now) for r in rows])
    print(f"{PAPER_LABELER_VERSION}: {len(rows)} tên; đổi nhãn: {dict(changes)}")
    print(dict(Counter(r[2] for r in rows).most_common()))


if __name__ == "__main__":
    main()
