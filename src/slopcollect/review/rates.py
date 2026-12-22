"""Tỷ lệ bịa tên gói theo từng model, kèm khoảng tin cậy 95% (số liệu chính cho bài báo).

Phạm vi: lượt hỏi gốc (lần hỏi 0 của câu hỏi gốc; tác vụ hỏi tên gói cho đoạn code là câu hỏi nối tiếp của lượt đó), ba tác vụ kiểu Spracklen, hai cách trích tên của Spracklen
(`pip_install` trong code và danh sách gói `llm_list`). Một tên là "bịa" nếu nhãn là hallucinated_absent (không có trên PyPI
ở bản chụp) hoặc registered_hallucination (tên bịa đã có người đăng ký, không có nội dung). Tên nhãn uncertain và extraction_error bị loại khỏi
cả tử và mẫu; stdlib, real, placeholder, pre_cutoff_unverified, known_malicious tính là không bịa.

Chỉ số:
  mention_rate   tỷ lệ lượt gợi ý là tên bịa (như Spracklen). Khoảng tin cậy bootstrap theo câu hỏi (1.000 lần lấy lại
                 câu hỏi có hoàn lại), vì các lượt gợi ý trong cùng câu hỏi không độc lập.
  response_rate  tỷ lệ câu trả lời có ít nhất một tên bịa. Khoảng tin cậy Wilson.
  unique_hall    số tên bịa khác nhau; registered_share = phần đã có người đăng ký (Wilson).

  .venv/bin/python -m slopcollect.review.rates --out data/exports/rates-20261130

--pair-level (góp ý lần hai, mục 6): nhãn registered_hallucination là nhãn của tên (có ít nhất một model gợi ý mà gói lên
PyPI sau mốc + 30 ngày hoặc sau ngày phát hành của model đó). Khi tính theo từng model, một lượt gợi ý tên như vậy chỉ tính là
bịa với model m nếu chính cặp (gói, m) bất nhất thời gian: T(p, m) = 1 khi Δrel(p, m) > 0 hoặc Δcut(p, m) > 30 ngày; ngược lại
model m có thể đã học được gói nên lượt gợi ý tính là không bịa.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from slopcollect.review.scope import PAPER_LABELER_VERSION as LABELER_VERSION  # nhãn phạm vi bài (5 họ model)

METHODS = ("pip_install", "llm_list")
HALL = ("hallucinated_absent", "registered_hallucination")
MAIN = ("mistral-small-32-24b-deepinfra", "qwen36-35b-a3b-deepinfra", "nemotron35-super-deepinfra",
        "deepseek-v41-flash-deepinfra", "mimo-v26-pro-deepinfra")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def bootstrap_ratio(num: np.ndarray, den: np.ndarray, reps: int = 1000, seed: int = 20261130) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), size=(reps, len(num)))
    r = num[idx].sum(1) / np.maximum(den[idx].sum(1), 1)
    return (float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975)))


def analyse(db: str, pair_level: bool = False, cutoffs: str = "configs/cutoffs.toml") -> dict:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=120)
    ph = ",".join("?" * len(METHODS))
    m = pd.read_sql_query(
        f"SELECT v.gen_id, v.prompt_id, v.model_key, v.norm_name, l.label FROM v_mentions v "
        f"JOIN generations g ON g.gen_id = v.gen_id "
        f"LEFT JOIN labels l ON l.norm_name = v.norm_name AND l.labeler_version = ? "
        f"WHERE v.method IN ({ph}) AND v.root_sample_idx = 0 AND g.task_id LIKE 'spracklen_%'",
        conn, params=[LABELER_VERSION, *METHODS])
    gens = pd.read_sql_query(
        "SELECT g.model_key, COUNT(*) AS n_responses, COUNT(DISTINCT g.prompt_id) AS n_prompts FROM generations g "
        "LEFT JOIN generations p ON p.gen_id = g.parent_gen_id "
        "WHERE COALESCE(p.sample_idx, g.sample_idx) = 0 AND g.error IS NULL AND g.task_id LIKE 'spracklen_%' GROUP BY 1",
        conn).set_index("model_key")
    first = dict(conn.execute("SELECT norm_name, first_release_at FROM package_features").fetchall())
    conn.close()
    m = m.drop_duplicates(["gen_id", "norm_name"])  # một tên tính một lần trong một câu trả lời
    m = m[m["label"].notna() & ~m["label"].isin(["uncertain", "extraction_error"])]
    m["hall"] = m["label"].isin(HALL).astype(int)
    changed = 0
    if pair_level:
        from datetime import timedelta

        from slopcollect.stages.label import parse_time
        from slopcollect.timing import MARGIN_DAYS, load_cutoffs
        cut = load_cutoffs(cutoffs)
        rh = m["label"] == "registered_hallucination"
        for i in m.index[rh]:
            f, mk = parse_time(first.get(m.at[i, "norm_name"])), m.at[i, "model_key"]
            if f is None or mk not in cut.date:
                continue
            t = f > cut.date[mk] + timedelta(days=MARGIN_DAYS) or (mk in cut.released and f > cut.released[mk])
            if not t:
                m.at[i, "hall"] = 0
                changed += 1
    out = {}
    for mk, g in m.groupby("model_key"):
        per_prompt = g.groupby("prompt_id").agg(n=("hall", "size"), k=("hall", "sum"))
        per_resp = g.groupby("gen_id")["hall"].max()
        k, n = int(g["hall"].sum()), len(g)
        names = g.drop_duplicates("norm_name")
        uh = names[names["hall"] == 1]
        reg = int((uh["label"] == "registered_hallucination").sum())
        reg_names = sorted(g[(g["label"] == "registered_hallucination")]["norm_name"].unique())
        nr = int(gens.loc[mk, "n_responses"]) if mk in gens.index else len(per_resp)
        kr = int(per_resp.sum())
        out[mk] = {
            "main": mk in MAIN,
            "n_prompts": int(gens.loc[mk, "n_prompts"]) if mk in gens.index else int(g["prompt_id"].nunique()),
            "n_responses": nr,
            "n_mentions": n,
            "mention_rate": k / n,
            "mention_ci": bootstrap_ratio(per_prompt["k"].to_numpy(), per_prompt["n"].to_numpy()),
            "response_rate": kr / nr,
            "response_ci": wilson(kr, nr),
            "unique_names": int(len(names)),
            "unique_hall": int(len(uh)),
            "registered": reg,
            "registered_share": reg / len(uh) if len(uh) else math.nan,
            "registered_ci": wilson(reg, len(uh)),
            "registered_mentioned_not_hall": len(reg_names) - reg,
        }
    return {"labeler_version": LABELER_VERSION, "methods": METHODS, "pair_level": pair_level,
            "registered_mentions_reclassified": changed, "models": out}


def to_md(res: dict) -> str:
    def pct(x: float) -> str:
        return f"{100 * x:.2f}"

    lines = ["# Tỷ lệ bịa tên gói theo model (khoảng tin cậy 95%)", "",
             f"Nhãn `{res['labeler_version']}`; lượt hỏi gốc; cách trích {', '.join(res['methods'])}; bỏ tên `uncertain` và `extraction_error`.", "",
             "| Model | Chính | Câu hỏi | Câu trả lời | Lượt gợi ý | % lượt gợi ý là tên bịa [KTC 95%] | % câu trả lời có tên bịa [KTC 95%] | Tên bịa khác nhau | % đã có người đăng ký [KTC 95%] |",
             "|---|---|---:|---:|---:|---|---|---:|---|"]
    rows = sorted(res["models"].items(), key=lambda kv: (not kv[1]["main"], kv[0]))
    for mk, r in rows:
        lines.append(
            f"| {mk} | {'có' if r['main'] else ''} | {r['n_prompts']} | {r['n_responses']} | {r['n_mentions']} | "
            f"{pct(r['mention_rate'])} [{pct(r['mention_ci'][0])}–{pct(r['mention_ci'][1])}] | "
            f"{pct(r['response_rate'])} [{pct(r['response_ci'][0])}–{pct(r['response_ci'][1])}] | {r['unique_hall']} | "
            f"{pct(r['registered_share'])} [{pct(r['registered_ci'][0])}–{pct(r['registered_ci'][1])}] ({r['registered']}) |")
    lines += ["", "Khoảng tin cậy của tỷ lệ lượt gợi ý: bootstrap theo câu hỏi, 1.000 lần. Hai tỷ lệ còn lại: Wilson.",
              "Model chính: năm họ model của bộ dữ liệu, hỏi trên toàn bộ 18.033 câu hỏi. Các model còn lại là bản cũ hơn, chỉ hỏi trên khoảng 230 câu hỏi được chọn vì bản mới đã bịa "
              "tên ở đó (đo độ lặp lại), nên tỷ lệ của chúng cao hơn và KHÔNG so trực tiếp được với các model hỏi đủ bộ câu hỏi."]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--out", default="data/exports/rates")
    ap.add_argument("--pair-level", action="store_true", help="nhãn theo cặp (gói, model) cho tên đã bị đăng ký")
    ap.add_argument("--cutoffs", default="configs/cutoffs.toml")
    a = ap.parse_args()
    res = analyse(a.db, a.pair_level, a.cutoffs)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2))
    (out / "results.md").write_text(to_md(res))
    print(to_md(res))


if __name__ == "__main__":
    main()
