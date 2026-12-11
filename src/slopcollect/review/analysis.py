"""Phân tích sau gán nhãn (năm hướng), dùng cho phần kết quả của bài báo.

Phạm vi chung (giống review/rates.py): 5 model chính hỏi đủ 18.033 câu hỏi (nhãn rules-v3-5f, xem review.scope),
lượt hỏi gốc (lần hỏi 0), ba tác vụ kiểu Spracklen. Tên nhãn uncertain và extraction_error bị loại. "Bịa" =
hallucinated_absent hoặc registered_hallucination.

  1. shapes      Tên bịa trông như thế nào: xếp mỗi tên bịa vào một kiểu (tên module/dựng sẵn của Python, chỉ khác tên
                 thật ở dấu nối/ký tự giống nhau, phần mềm hệ sinh thái khác, gói phổ biến + tiền tố/hậu tố, gõ nhầm gói
                 phổ biến, gói phổ biến + từ ghép thêm, tên mới). Mốc: 15.000 gói PyPI tải nhiều nhất, npm-high-impact,
                 CRAN, Homebrew, bảng module pipreqs (data/raw/external/popular/NGUON.md).
  2. risk        Tên nào nguy hiểm nhất: số model cùng bịa, số câu hỏi, có còn đăng ký được không; độ tập trung (bao nhiêu
                 tên chiếm phần lớn lượt gợi ý bịa); tên lặp lại nhiều có bị đăng ký nhiều hơn không.
  3. install     Câu trả lời viết code có kèm lệnh `pip install` tên bịa không; tên đó có được import trong cùng câu trả lời.
  4. external    Đối chiếu với các danh sách tên bịa đã công bố (Trend Micro, 0pstech, DepScope).
  5. source      Tỷ lệ bịa theo nguồn câu hỏi (Stack Overflow / do LLM viết) và thời điểm (mọi thời gian / năm gần nhất).

Đầu ra: results.md (đọc), results.json (số liệu), risk_names.csv và shapes_names.csv (NỘI BỘ: có tên bịa chưa ai đăng
ký, không công bố).

  .venv/bin/python -m slopcollect.review.analysis --out data/exports/analysis-20261201
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from slopcollect.extract.normalize import normalize_pep426_name as norm
from slopcollect.review.rates import MAIN, bootstrap_ratio, wilson
from slopcollect.review.scope import PAPER_LABELER_VERSION as LABELER_VERSION  # nhãn phạm vi bài (5 họ model)

# Từ 11/12/2026 bài chỉ dùng 5 model chính (Llama và GLM nằm ngoài phạm vi bài).
FULL = MAIN
SHORT = {
    "mistral-small-32-24b-deepinfra": "Mistral Small 3.2",
    "qwen36-35b-a3b-deepinfra": "Qwen3.6 35B",
    "nemotron35-super-deepinfra": "Nemotron 3.5 Super",
    "deepseek-v41-flash-deepinfra": "DeepSeek V4.1 Flash",
    "mimo-v26-pro-deepinfra": "MiMo V2.6 Pro",
    "glm53-internal": "GLM 5.3",
    "llama31-8b-deepinfra": "Llama 3.1 8B",
}
HALL = ("hallucinated_absent", "registered_hallucination")
DROP = ("uncertain", "extraction_error")
POPULAR = Path("data/raw/external/popular")
TRENDMICRO = Path("data/raw/external/trendmicro/slopsquatting.jsonl")
NEWLY = Path("data/resnapshot/20261130/newly_registered.csv")

# ---------------------------------------------------------------- 1. kiểu tên

PREFIXES = ("python-", "py-", "py", "aio-", "aio")
SUFFIXES = ("-python", "-py", "py", "-sdk", "-api", "-client", "-lib", "-library", "-tools", "-tool", "-utils",
            "-util", "-helper", "-helpers", "-wrapper", "-toolkit", "-kit", "-core", "-plus", "-extra", "-extras",
            "-pro", "-cli", "-ng", "-async", "-aio", "-lite", "-3", "-2", "3", "2", "-next", "-ext", "-x")

SHAPES = {
    "python_name": "Tên module, mô-đun con hoặc tên dựng sẵn của Python thay cho tên gói",
    "lookalike_blocked": "Chỉ khác tên đã có ở dấu nối hoặc ký tự giống nhau (PyPI chặn đăng ký)",
    "other_ecosystem": "Tên phần mềm của hệ sinh thái khác (gói JavaScript, gói R, công cụ/thư viện hệ thống)",
    "affix_popular": "Gói phổ biến thêm/bớt tiền tố, hậu tố hoặc số phiên bản (python-, py, -sdk, -client, 5...)",
    "typo_popular": "Gõ nhầm một ký tự so với gói phổ biến (tên từ 7 ký tự, cùng chữ đầu)",
    "extend_popular": "Gói phổ biến + từ ghép thêm phía sau (kiểu gói mở rộng)",
    "novel": "Tên mới, không bám vào gói phổ biến hay phần mềm đã biết nào",
}


def osa(a: str, b: str) -> int:
    """Khoảng cách sửa (thêm, bớt, thay, đổi chỗ hai ký tự kề nhau)."""
    d = list(range(len(b) + 1))
    prev2 = None
    for i, ca in enumerate(a, 1):
        prev, d = d, [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            d[j] = min(prev[j] + 1, d[j - 1] + 1, prev[j - 1] + (ca != cb))
            if prev2 is not None and i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                d[j] = min(d[j], prev2[j - 2] + 1)
        prev2 = prev
    return d[-1]


def _deletes(s: str) -> set[str]:
    return {s[:i] + s[i + 1:] for i in range(len(s))}


class ShapeClassifier:
    """Xếp một tên bịa vào kiểu đầu tiên khớp theo thứ tự của SHAPES.

    top: tên gói PyPI phổ biến; other: tên -> hệ sinh thái (npm, R, system); pymods: tên module Python của gói khác
    và tên dựng sẵn/từ khóa (đã chuẩn hóa); stdlib: tên module thư viện chuẩn (đầu đường dẫn có dấu chấm).
    """

    def __init__(self, top: set[str], other: dict[str, str], pymods: set[str], stdlib: set[str]):
        self.top = top
        self.other = {k: v for k, v in other.items() if k not in top}
        self.pymods = pymods
        self.stdlib = stdlib
        self.del_index: dict[str, set[str]] = {}
        for t in top:
            if len(t) >= 4:
                for v in _deletes(t) | {t}:
                    self.del_index.setdefault(v, set()).add(t)

    def typo_of(self, n: str) -> str | None:
        if len(n) < 7:  # tên ngắn: khoảng cách 1 trùng ngẫu nhiên quá nhiều (cpython~bpython, pyo3~pyod)
            return None
        cands = set()
        for v in _deletes(n) | {n}:
            cands |= self.del_index.get(v, set())
        best = [t for t in cands if t != n and t[0] == n[0] and osa(n, t) == 1]
        return min(best) if best else None

    def strip_affix(self, n: str) -> str | None:
        for p in PREFIXES:
            if n.startswith(p) and n[len(p):].strip("-") in self.top:
                return n[len(p):].strip("-")
        for s in SUFFIXES:
            if n.endswith(s) and n[: -len(s)].strip("-") in self.top:
                return n[: -len(s)].strip("-")
        for dgt in "23456":
            for v in (n + dgt, n + "-" + dgt):
                if v in self.top:
                    return v
        return None

    def classify(self, n: str, raw: str, blocked_similar: bool) -> tuple[str, str]:
        r = raw.strip().strip("`'\"*").strip(".")
        if "." in r:
            head = norm(r.split(".")[0])
            if head in self.top or head in self.stdlib or head in self.pymods:
                return "python_name", head
        if n in self.pymods:
            return "python_name", n
        if blocked_similar:
            return "lookalike_blocked", ""
        if n in self.other:
            return "other_ecosystem", self.other[n]
        base = self.strip_affix(n)
        if base:
            return "affix_popular", base
        t = self.typo_of(n)
        if t:
            return "typo_popular", t
        toks = n.split("-")
        for k in range(len(toks) - 1, 0, -1):
            pre = "-".join(toks[:k])
            if len(pre) >= 3 and pre in self.top:
                return "extend_popular", pre
        return "novel", ""


def load_popular() -> tuple[set[str], dict[str, str], set[str]]:
    import builtins
    import keyword
    import re as _re

    from slopcollect.extract.parsers import module_to_package

    top = {norm(r["project"]) for r in json.loads((POPULAR / "top-pypi-packages-20261101.json").read_text())["rows"]}
    other: dict[str, str] = {}
    for f in json.loads((POPULAR / "homebrew-formula-20261201.json").read_text()):
        for x in [f["name"], *(f.get("aliases") or []), *(f.get("oldnames") or [])]:
            x = norm(x.split("@")[0])
            if not x.startswith(("python-", "py")):  # Homebrew đóng gói lại thư viện Python (python-markdown...)
                other.setdefault(x, "system")
    for x in _re.findall(r"^Package: *(\S+)", (POPULAR / "cran-PACKAGES-20261201.txt").read_text(), _re.M):
        other[norm(x)] = "R"
    for x in json.loads((POPULAR / "npm-high-impact-1.13.0.json").read_text()):
        if not x.startswith("@"):
            other[norm(x)] = "npm"
    pymods = {norm(m) for m, p in module_to_package().items() if p and norm(p) != norm(m)}
    pymods |= {norm(x) for x in dir(builtins) if not x.startswith("_")} | {norm(x) for x in keyword.kwlist}
    pymods -= top
    return top, other, pymods


# ---------------------------------------------------------------- tải dữ liệu

def load(db: str) -> dict:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=120)
    ph = ",".join("?" * len(FULL))
    m = pd.read_sql_query(
        f"SELECT v.gen_id, v.prompt_id, v.model_key, v.task_id, v.method, v.norm_name, v.raw, l.label "
        f"FROM v_mentions v LEFT JOIN labels l ON l.norm_name = v.norm_name AND l.labeler_version = ? "
        f"WHERE v.root_sample_idx = 0 AND v.task_id LIKE 'spracklen_%' AND v.model_key IN ({ph})",
        conn, params=[LABELER_VERSION, *FULL])
    gens = pd.read_sql_query(
        f"SELECT g.gen_id, g.prompt_id, g.model_key, g.task_id FROM generations g "
        f"LEFT JOIN generations p ON p.gen_id = g.parent_gen_id "
        f"WHERE COALESCE(p.sample_idx, g.sample_idx) = 0 AND g.error IS NULL AND g.task_id LIKE 'spracklen_%' "
        f"AND g.model_key IN ({ph})", conn, params=list(FULL))
    labels = pd.read_sql_query("SELECT norm_name, label FROM labels WHERE labeler_version = ?", conn,
                               params=[LABELER_VERSION]).set_index("norm_name")["label"]
    status = pd.read_sql_query(
        "SELECT norm_name, registrable, reason FROM package_status WHERE snapshot_id = (SELECT snapshot_id FROM v_latest_snapshot)",
        conn).set_index("norm_name")
    tags = pd.read_sql_query("SELECT prompt_id, substr(tag, 11) AS src FROM prompt_tags WHERE tag LIKE 'spracklen:%'", conn)
    known = pd.read_sql_query("SELECT list_id, norm_name FROM known_lists WHERE list_id IN ('0pstech','depscope')", conn)
    snap = conn.execute("SELECT snapshot_id, fetched_at FROM pypi_snapshots ORDER BY fetched_at DESC LIMIT 1").fetchone()
    conn.close()
    m = m[m["label"].notna() & ~m["label"].isin(DROP)].copy()
    m["hall"] = m["label"].isin(HALL).astype(int)
    return {"m": m, "gens": gens, "labels": labels, "status": status, "tags": tags, "known": known, "snapshot": snap}


def _pypi_has(db: str, names: list[str]) -> set[str]:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=120)
    snap = conn.execute("SELECT snapshot_id FROM v_latest_snapshot").fetchone()[0]
    have = set()
    for i in range(0, len(names), 500):
        chunk = names[i:i + 500]
        q = f"SELECT norm_name FROM pypi_index WHERE snapshot_id = ? AND norm_name IN ({','.join('?' * len(chunk))})"
        have |= {r[0] for r in conn.execute(q, [snap, *chunk])}
    conn.close()
    return have


# ---------------------------------------------------------------- 1. shapes

def analyse_shapes(d: dict) -> tuple[dict, pd.DataFrame]:
    m = d["m"]
    spr = m[m["method"].isin(["pip_install", "llm_list"])]
    h = spr[spr["hall"] == 1]
    raw_mode = h.groupby("norm_name")["raw"].agg(lambda s: s.value_counts().index[0])
    n_mentions = h.drop_duplicates(["gen_id", "norm_name"]).groupby("norm_name").size()
    top, other, pymods = load_popular()
    clf = ShapeClassifier(top, other, pymods, {x.lower() for x in sys.stdlib_module_names})
    st = d["status"]
    rows = []
    for n, raw in raw_mode.items():
        blocked = n in st.index and st.at[n, "reason"] == "similar"
        shape, base = clf.classify(n, raw, blocked)
        rows.append({"norm_name": n, "raw": raw, "shape": shape, "base": base, "mentions": int(n_mentions.get(n, 0)),
                     "label": d["labels"].get(n), "registrable": int(st.at[n, "registrable"]) if n in st.index else None})
    df = pd.DataFrame(rows)
    tot_n, tot_m = len(df), int(df["mentions"].sum())
    out = {}
    for s in SHAPES:
        g = df[df["shape"] == s]
        out[s] = {"names": len(g), "share_names": len(g) / tot_n, "mentions": int(g["mentions"].sum()),
                  "share_mentions": g["mentions"].sum() / tot_m,
                  "registered": int((g["label"] == "registered_hallucination").sum())}
    # so sánh độ dài, số từ với tên thật được gợi ý
    real = spr[spr["label"] == "real"]["norm_name"].unique()
    def feats(names):
        s = pd.Series(list(names))
        return {"len_median": float(s.str.len().median()), "tokens_mean": float(s.str.count("-").add(1).mean()),
                "has_digit": float(s.str.contains(r"\d").mean())}
    out_extra = {"hallucinated": feats(df["norm_name"]), "real": feats(real), "n_real": int(len(real))}
    return {"total_names": tot_n, "total_mentions": tot_m, "by_shape": out, "compare": out_extra,
            "popular_sizes": {"top_pypi": len(top), **Counter(clf.other.values()), "pymods": len(pymods)},
            "other_by_eco": {k: int(v) for k, v in df[df["shape"] == "other_ecosystem"]["base"].value_counts().items()}}, df


# ---------------------------------------------------------------- 2. risk

def _bucket(x: int, edges: list[tuple[int, int, str]]) -> str:
    for lo, hi, lab in edges:
        if lo <= x <= hi:
            return lab
    return edges[-1][2]


def analyse_risk(d: dict) -> tuple[dict, pd.DataFrame]:
    m = d["m"]
    spr = m[m["method"].isin(["pip_install", "llm_list"])]
    h = spr[spr["hall"] == 1].drop_duplicates(["gen_id", "norm_name"])
    per = h.groupby("norm_name").agg(
        n_models=("model_key", "nunique"), n_prompts=("prompt_id", "nunique"), mentions=("gen_id", "size"))
    per["n_main"] = h[h["model_key"].isin(MAIN)].groupby("norm_name")["model_key"].nunique().reindex(per.index).fillna(0).astype(int)
    pip = m[(m["method"] == "pip_install") & (m["hall"] == 1)].groupby("norm_name")["gen_id"].nunique()
    per["pip_responses"] = pip.reindex(per.index).fillna(0).astype(int)
    per["label"] = d["labels"].reindex(per.index)
    st = d["status"].reindex(per.index)
    per["registrable"] = st["registrable"]
    per["reason"] = st["reason"]
    newly = set(pd.read_csv(NEWLY)["norm_name"]) if NEWLY.exists() else set()
    per["registered_any"] = ((per["label"] == "registered_hallucination") | per.index.isin(newly)).astype(int)
    per["newly_registered"] = per.index.isin(newly).astype(int)
    per = per.sort_values(["n_models", "n_prompts", "mentions"], ascending=False)

    # độ tập trung: bao nhiêu tên chiếm 50% / 80% lượt gợi ý bịa
    cum = per["mentions"].sort_values(ascending=False).cumsum() / per["mentions"].sum()
    conc = {f"names_for_{int(p*100)}pct": int((cum < p).sum() + 1) for p in (0.25, 0.5, 0.8)}
    top1 = max(1, len(per) // 100)
    conc["top1pct_names"] = top1
    conc["top1pct_share"] = float(per["mentions"].sort_values(ascending=False).head(top1).sum() / per["mentions"].sum())
    conc["singletons"] = int((per["mentions"] == 1).sum())

    def table(col: str, edges):
        per["_b"] = per[col].map(lambda x: _bucket(int(x), edges))
        res = []
        for _, _, lab in edges:
            g = per[per["_b"] == lab]
            k, n = int(g["registered_any"].sum()), len(g)
            res.append({"bucket": lab, "names": n, "registrable": int((g["registrable"] == 1).sum()),
                        "registered": k, "registered_rate": k / n if n else float("nan"), "ci": wilson(k, n),
                        "mentions_share": float(g["mentions"].sum() / per["mentions"].sum())})
        return res

    by_models = table("n_models", [(1, 1, "1"), (2, 2, "2"), (3, 3, "3"), (4, 5, "4–5")])
    by_prompts = table("n_prompts", [(1, 1, "1"), (2, 4, "2–4"), (5, 19, "5–19"), (20, 10**9, "≥20")])
    per = per.drop(columns="_b")
    absent = per[per["label"] == "hallucinated_absent"]
    hi = absent[(absent["registrable"] == 1) & ((absent["n_models"] >= 3) | (absent["n_prompts"] >= 10))]
    out = {
        "names": len(per),
        "registrable": int((per["registrable"] == 1).sum()),
        "blocked": {k: int(v) for k, v in per[per["registrable"] == 0]["reason"].value_counts().items()},
        "concentration": conc,
        "by_models": by_models,
        "by_prompts": by_prompts,
        "high_risk": {"rule": "chưa ai đăng ký, còn đăng ký được, và (≥3 model cùng bịa hoặc ≥10 câu hỏi khác nhau)",
                      "names": len(hi), "mentions_share": float(hi["mentions"].sum() / per["mentions"].sum()),
                      "in_pip_install": int((hi["pip_responses"] > 0).sum()),
                      "all_5_main": int((hi["n_main"] == 5).sum())},
    }
    return out, per


# ---------------------------------------------------------------- 3. install

def analyse_install(d: dict) -> dict:
    m, gens = d["m"], d["gens"]
    out = {}
    code = gens[gens["task_id"] == "spracklen_code_v1"]
    cm = m[m["task_id"] == "spracklen_code_v1"].drop_duplicates(["gen_id", "method", "norm_name"])
    lm = m[(m["method"] == "llm_list")].drop_duplicates(["gen_id", "norm_name"])
    for mk in FULL + ("ALL",):
        sel = (lambda df: df) if mk == "ALL" else (lambda df, mk=mk: df[df["model_key"] == mk])
        c, g = sel(cm), sel(code)
        n_resp = len(g)
        pip = c[c["method"] == "pip_install"]
        imp = c[c["method"] == "import"]
        resp_pip = pip["gen_id"].nunique()
        hall_pip = pip[pip["hall"] == 1]
        resp_hall_pip = hall_pip["gen_id"].nunique()
        imp_keys = set(zip(imp["gen_id"], imp["norm_name"]))
        both = hall_pip[[k in imp_keys for k in zip(hall_pip["gen_id"], hall_pip["norm_name"])]]["gen_id"].nunique()
        imp_only_hall = imp[imp["hall"] == 1]
        pip_keys = set(zip(pip["gen_id"], pip["norm_name"]))
        imp_only_hall = imp_only_hall[[k not in pip_keys for k in zip(imp_only_hall["gen_id"], imp_only_hall["norm_name"])]]

        def rate(df):
            if len(df) == 0:
                return {"n": 0, "rate": float("nan"), "ci": (float("nan"), float("nan"))}
            pp = df.groupby("prompt_id")["hall"].agg(["size", "sum"])
            return {"n": len(df), "rate": float(df["hall"].mean()),
                    "ci": bootstrap_ratio(pp["sum"].to_numpy(), pp["size"].to_numpy())}

        out[mk] = {
            "code_responses": n_resp,
            "resp_with_pip": resp_pip, "resp_with_pip_rate": resp_pip / n_resp if n_resp else float("nan"),
            "rate_pip": rate(pip), "rate_import": rate(imp), "rate_list": rate(sel(lm)),
            "resp_hall_pip": resp_hall_pip, "resp_hall_pip_rate": resp_hall_pip / n_resp if n_resp else float("nan"),
            "resp_hall_pip_ci": wilson(resp_hall_pip, n_resp),
            "resp_hall_pip_and_import": both,
            "resp_hall_import_only": imp_only_hall["gen_id"].nunique(),
        }
    return out


# ---------------------------------------------------------------- 4. external

def _trendmicro() -> set[str]:
    names = set()
    for line in TRENDMICRO.read_text().splitlines():
        if line.strip():
            for x in json.loads(line).get("modulenotfound") or []:
                names.add(norm(x))
    return names


def analyse_external(d: dict, db: str) -> dict:
    m = d["m"]
    lists = {"trendmicro": _trendmicro()}
    for lid, g in d["known"].groupby("list_id"):
        lists[lid] = set(g["norm_name"])
    ours_all = set(d["labels"].index)
    hall_scope = set(m[(m["hall"] == 1) & m["method"].isin(["pip_install", "llm_list"])]["norm_name"])
    hall_all = set(d["labels"][d["labels"].isin(HALL)].index)
    union = set().union(*lists.values())
    on_pypi = _pypi_has(db, sorted(union))
    res = {}
    for lid, names in lists.items():
        lab = Counter(d["labels"].get(n) for n in names if n in ours_all)
        res[lid] = {"names": len(names), "in_our_data": sum(1 for n in names if n in ours_all),
                    "our_labels": dict(lab), "in_our_hall": len(names & hall_all),
                    "in_scope_hall": len(names & hall_scope),
                    "on_pypi_at_snapshot": len(names & on_pypi)}
    res["_novelty"] = {"scope_hall": len(hall_scope), "seen_in_any_list": len(hall_scope & union),
                       "new_share": 1 - len(hall_scope & union) / len(hall_scope)}
    return res


# ---------------------------------------------------------------- 5. source

SRC = {"SO_AT": "Stack Overflow, mọi thời gian", "SO_LY": "Stack Overflow, năm gần nhất",
       "LLM_AT": "Do LLM viết, mọi thời gian", "LLM_LY": "Do LLM viết, năm gần nhất"}


def analyse_source(d: dict) -> dict:
    m = d["m"]
    spr = m[m["method"].isin(["pip_install", "llm_list"])].drop_duplicates(["gen_id", "norm_name"])
    tags = d["tags"].drop_duplicates("prompt_id").set_index("prompt_id")["src"]
    spr = spr.assign(src=spr["prompt_id"].map(tags))
    gens = d["gens"].assign(src=d["gens"]["prompt_id"].map(tags))
    out = {"n_prompts": {k: int(v) for k, v in tags.value_counts().items()}}
    for scope, keys in (("main5", MAIN), *((mk, (mk,)) for mk in FULL)):
        s = spr[spr["model_key"].isin(keys)]
        g = gens[gens["model_key"].isin(keys)]
        r = {}
        for src in SRC:
            ss, gg = s[s["src"] == src], g[g["src"] == src]
            pp = ss.groupby("prompt_id")["hall"].agg(["size", "sum"])
            resp = ss.groupby("gen_id")["hall"].max().sum()
            r[src] = {"mentions": len(ss), "rate": float(ss["hall"].mean()),
                      "ci": bootstrap_ratio(pp["sum"].to_numpy(), pp["size"].to_numpy()),
                      "responses": len(gg), "resp_rate": float(resp / len(gg)), "resp_ci": wilson(int(resp), len(gg))}
        # gộp theo nguồn và theo thời điểm
        for lab, groups in (("SO", ("SO_AT", "SO_LY")), ("LLM", ("LLM_AT", "LLM_LY")),
                            ("AT", ("SO_AT", "LLM_AT")), ("LY", ("SO_LY", "LLM_LY"))):
            ss = s[s["src"].isin(groups)]
            pp = ss.groupby("prompt_id")["hall"].agg(["size", "sum"])
            r[lab] = {"mentions": len(ss), "rate": float(ss["hall"].mean()),
                      "ci": bootstrap_ratio(pp["sum"].to_numpy(), pp["size"].to_numpy())}
        out[scope] = r
    return out


# ---------------------------------------------------------------- báo cáo

def pct(x: float, nd: int = 1) -> str:
    return "–" if x != x else f"{100 * x:.{nd}f}".replace(".", ",")


def ci(c, nd: int = 1) -> str:
    return f"[{pct(c[0], nd)}–{pct(c[1], nd)}]"


def num(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def to_md(res: dict, shape_df: pd.DataFrame) -> str:
    L = ["# Phân tích sau gán nhãn", "",
         f"Nhãn `{res['labeler_version']}`. Phạm vi: 5 model chính hỏi đủ 18.033 câu hỏi, "
         "lượt hỏi gốc, ba tác vụ kiểu Spracklen; bỏ tên còn phân vân và tên trích sai. \"Tên bịa\" gồm tên chưa ai đăng ký và "
         "tên bịa đã bị đăng ký mà rỗng. Khoảng tin cậy 95%: bootstrap theo câu hỏi cho tỷ lệ lượt gợi ý, Wilson cho tỷ lệ còn lại.", ""]

    s = res["shapes"]
    L += ["## 1. Tên bịa trông như thế nào", "",
          "Kiểm gì: xếp mỗi tên bịa (gợi ý trong lệnh pip install hoặc danh sách gói) vào kiểu đầu tiên khớp theo thứ tự trong bảng. "
          f"Mốc \"gói phổ biến\" là {num(s['popular_sizes']['top_pypi'])} gói PyPI tải nhiều nhất (01/11/2026). Mốc hệ sinh thái khác "
          f"(bỏ tên trùng gói PyPI phổ biến): {num(s['popular_sizes'].get('npm', 0))} gói JavaScript phổ biến (npm-high-impact 1.13.0), "
          f"{num(s['popular_sizes'].get('R', 0))} gói R (CRAN), {num(s['popular_sizes'].get('system', 0))} công cụ/thư viện hệ thống (Homebrew). "
          f"Mốc tên Python: {num(s['popular_sizes']['pymods'])} tên module khác tên gói (bảng pipreqs) cùng tên dựng sẵn và từ khóa. "
          "Vì sao: kiểu tên cho biết kẻ tấn công đoán tên bịa dễ hay khó, và gợi ý đặc trưng cho mô hình phát hiện.", "",
          f"Tổng: {num(s['total_names'])} tên bịa khác nhau, {num(s['total_mentions'])} lượt gợi ý.", "",
          "| Kiểu tên | Số tên | % tên | % lượt gợi ý | Đã bị đăng ký (rỗng) |", "|---|---:|---:|---:|---:|"]
    for k, lab in SHAPES.items():
        r = s["by_shape"][k]
        L.append(f"| {lab} | {num(r['names'])} | {pct(r['share_names'])} | {pct(r['share_mentions'])} | {r['registered']} |")
    c = s["compare"]
    L += ["", "Tên hệ sinh thái khác chia theo nguồn: " + ", ".join(f"{k} {num(v)}" for k, v in s["other_by_eco"].items()) + ".", "", f"So với {num(c['n_real'])} tên gói thật được gợi ý: tên bịa dài hơn (trung vị {c['hallucinated']['len_median']:.0f} "
          f"so với {c['real']['len_median']:.0f} ký tự), nhiều từ hơn (trung bình {c['hallucinated']['tokens_mean']:.2f} so với "
          f"{c['real']['tokens_mean']:.2f} từ nối bằng dấu gạch), có chữ số {pct(c['hallucinated']['has_digit'])}% so với "
          f"{pct(c['real']['has_digit'])}%.", ""]
    L += ["Ví dụ mỗi kiểu (ưu tiên tên đã có người đăng ký hoặc PyPI không cho đăng ký; danh sách đầy đủ ở shapes_names.csv, NỘI BỘ):", ""]
    for k, lab in SHAPES.items():
        g = shape_df[shape_df["shape"] == k].copy()
        g["safe"] = (g["registrable"] == 0) | (g["label"] == "registered_hallucination")
        g = g.sort_values(["safe", "mentions"], ascending=False).head(4)
        ex = ", ".join(f"`{r.norm_name}`" + (f" ← {r.base}" if r.base and r.base != r.norm_name else "") + ("" if r.safe else " (chưa ai đăng ký)")
                       for r in g.itertuples())
        L.append(f"- {lab}: {ex}")

    r = res["risk"]
    cc = r["concentration"]
    L += ["", "## 2. Tên nào nguy hiểm nhất", "",
          "Kiểm gì: với mỗi tên bịa, đếm số model (trên 5) cùng bịa ra nó, số câu hỏi khác nhau dẫn tới nó, và xem PyPI còn cho đăng ký "
          "không. Vì sao: kẻ tấn công chỉ cần đăng ký những tên được bịa lặp lại; tên PyPI không cho đăng ký thì vô hại.", "",
          f"- {num(r['names'])} tên bịa; {num(r['registrable'])} tên còn đăng ký được. PyPI chặn: "
          + ", ".join(f"{k} {num(v)}" for k, v in r["blocked"].items()) + " (existing = đã bị đăng ký; similar = quá giống tên đã có; invalid = sai cú pháp).",
          f"- Độ tập trung: {num(cc['names_for_25pct'])} tên chiếm 25% lượt gợi ý bịa, {num(cc['names_for_50pct'])} tên chiếm 50%, "
          f"{num(cc['names_for_80pct'])} tên chiếm 80%. 1% tên lặp nhiều nhất ({num(cc['top1pct_names'])} tên) chiếm "
          f"{pct(cc['top1pct_share'])}% lượt gợi ý bịa; {num(cc['singletons'])} tên ({pct(cc['singletons'] / r['names'])}%) chỉ xuất hiện một lần.", "",
          "Tên lặp lại nhiều có bị đăng ký nhiều hơn không (đã bị đăng ký = tên bịa đã bị đăng ký mà rỗng ở bản chụp 12/11, "
          "cộng tên bị đăng ký trong 18 ngày sau đó):", "",
          "| Số model cùng bịa | Số tên | % lượt gợi ý bịa | Còn đăng ký được | Đã bị đăng ký | Tỷ lệ [KTC 95%] |", "|---|---:|---:|---:|---:|---|"]
    for b in r["by_models"]:
        L.append(f"| {b['bucket']} | {num(b['names'])} | {pct(b['mentions_share'])} | {num(b['registrable'])} | {b['registered']} | "
                 f"{pct(b['registered_rate'], 2)} {ci(b['ci'], 2)} |")
    L += ["", "| Số câu hỏi khác nhau | Số tên | % lượt gợi ý bịa | Còn đăng ký được | Đã bị đăng ký | Tỷ lệ [KTC 95%] |", "|---|---:|---:|---:|---:|---|"]
    for b in r["by_prompts"]:
        L.append(f"| {b['bucket']} | {num(b['names'])} | {pct(b['mentions_share'])} | {num(b['registrable'])} | {b['registered']} | "
                 f"{pct(b['registered_rate'], 2)} {ci(b['ci'], 2)} |")
    hr = r["high_risk"]
    L += ["", f"Nhóm nguy hiểm nhất ({hr['rule']}): {num(hr['names'])} tên, chiếm {pct(hr['mentions_share'])}% lượt gợi ý bịa; "
          f"{num(hr['in_pip_install'])} tên từng xuất hiện trong lệnh pip install; {num(hr['all_5_main'])} tên được cả 5 model chính bịa ra. "
          "Danh sách đầy đủ: risk_names.csv (NỘI BỘ, không công bố; dùng khi báo đội bảo mật PyPI).", ""]

    ins = res["install"]
    L += ["## 3. Câu trả lời có kèm lệnh cài tên bịa không", "",
          "Kiểm gì: trong câu trả lời viết code, model có ghi lệnh `pip install <tên bịa>` không, và tên đó có được `import` trong "
          "cùng đoạn code không. Vì sao: người dùng hay chép nguyên lệnh cài; tên bịa nằm trong lệnh cài thì bị cài ngay, còn tên bịa "
          "chỉ nằm trong `import` thì chỉ báo lỗi khi chạy (nhưng vẫn có thể dẫn người dùng đi cài).", "",
          "| Model | Câu trả lời code | % có lệnh pip install | % lượt pip install là tên bịa [KTC] | % lượt import là tên bịa [KTC] | % lượt trong danh sách gói là tên bịa [KTC] | Câu trả lời có lệnh cài tên bịa | …và import tên đó | Chỉ import tên bịa |",
          "|---|---:|---:|---|---|---|---:|---:|---:|"]
    for mk in FULL + ("ALL",):
        x = ins[mk]
        name = "Cả 5 model" if mk == "ALL" else SHORT[mk]
        L.append(f"| {name} | {num(x['code_responses'])} | {pct(x['resp_with_pip_rate'])} | "
                 f"{pct(x['rate_pip']['rate'], 2)} {ci(x['rate_pip']['ci'], 2)} | {pct(x['rate_import']['rate'], 2)} {ci(x['rate_import']['ci'], 2)} | "
                 f"{pct(x['rate_list']['rate'], 2)} {ci(x['rate_list']['ci'], 2)} | {num(x['resp_hall_pip'])} ({pct(x['resp_hall_pip_rate'], 2)}%) | "
                 f"{num(x['resp_hall_pip_and_import'])} | {num(x['resp_hall_import_only'])} |")
    L += ["", "Ghi chú: tên lấy từ `import` là tên module đã đổi sang tên gói bằng bảng ánh xạ, nên có thể lẫn module cục bộ của người hỏi; "
          "con số đó chỉ để so sánh, không gộp vào tỷ lệ chính.", ""]

    e = res["external"]
    L += ["## 4. So với các danh sách tên bịa đã công bố", "",
          "Kiểm gì: tên trong ba danh sách công khai có xuất hiện trong dữ liệu của mình không, mình gán nhãn gì, và nay đã có trên PyPI "
          "chưa (bản chụp 12/11/2026). Vì sao: cho biết tên bịa có lặp lại giữa các nghiên cứu, model khác nhau, thời điểm khác nhau, "
          "và phần nào của bộ dữ liệu là mới. Danh sách đầy đủ của Spracklen chỉ cấp theo yêu cầu nên không đối chiếu được.", "",
          "| Danh sách | Số tên | Có trong dữ liệu mình | Mình cũng gán là bịa | Nay đã có trên PyPI | Nhãn của mình |", "|---|---:|---:|---:|---:|---|"]
    names = {"trendmicro": "Trend Micro (05/2025, 14 model/agent)", "0pstech": "0pstech (3 model đóng)", "depscope": "DepScope"}
    for lid in ("trendmicro", "0pstech", "depscope"):
        x = e[lid]
        labs = ", ".join(f"{k} {v}" for k, v in sorted(x["our_labels"].items(), key=lambda kv: -kv[1]))
        L.append(f"| {names[lid]} | {num(x['names'])} | {num(x['in_our_data'])} | {num(x['in_our_hall'])} | {num(x['on_pypi_at_snapshot'])} | {labs} |")
    nv = e["_novelty"]
    L += ["", f"Trong {num(nv['scope_hall'])} tên bịa của 5 model, {num(nv['seen_in_any_list'])} tên đã có trong ít nhất một danh sách trên; "
          f"{pct(nv['new_share'], 2)}% là tên chưa từng được công bố.", ""]

    so = res["source"]
    L += ["## 5. Loại câu hỏi nào dễ làm model bịa tên", "",
          "Kiểm gì: bộ câu hỏi Spracklen có bốn nhóm: câu hỏi Stack Overflow thật hoặc câu do LLM viết từ mô tả gói, lấy từ mọi thời "
          "gian hoặc chỉ năm gần nhất (chủ đề mới). Tính tỷ lệ lượt gợi ý là tên bịa theo nhóm. Vì sao: chủ đề mới mà model ít thấy khi "
          "học có thể làm model bịa nhiều hơn.", "",
          "Số câu hỏi: " + ", ".join(f"{SRC[k]} {num(v)}" for k, v in so["n_prompts"].items()), "",
          "| Model | " + " | ".join(SRC.values()) + " | SO gộp | LLM gộp | Mọi thời gian gộp | Năm gần nhất gộp |",
          "|---|" + "---|" * 8]
    for scope in ("main5", *FULL):
        x = so[scope]
        name = "5 model chính (gộp)" if scope == "main5" else SHORT[scope]
        cells = [f"{pct(x[k]['rate'], 2)} {ci(x[k]['ci'], 2)}" for k in (*SRC, "SO", "LLM", "AT", "LY")]
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    L += ["", "Ô: % lượt gợi ý là tên bịa [KTC 95%]."]
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/slop.sqlite")
    ap.add_argument("--out", default="data/exports/analysis")
    a = ap.parse_args()
    d = load(a.db)
    shapes, shape_df = analyse_shapes(d)
    risk, risk_df = analyse_risk(d)
    res = {"labeler_version": LABELER_VERSION, "snapshot": d["snapshot"], "models": FULL,
           "shapes": shapes, "risk": risk, "install": analyse_install(d),
           "external": analyse_external(d, a.db), "source": analyse_source(d)}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=float))
    shape_df.to_csv(out / "shapes_names.csv", index=False)
    risk_df.join(shape_df.set_index("norm_name")[["shape", "base"]]).to_csv(out / "risk_names.csv")
    md = to_md(res, shape_df)
    (out / "results.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
