"""Đóng gói bản cấp theo yêu cầu cho bài ICISN 2027: mã nguồn tối thiểu + bộ dữ liệu 5 họ model.

Chỉ dùng khi có người xin (mã nguồn và dữ liệu không công bố công khai). Gói mã lấy từ commit HEAD (git archive), chỉ giữ:
src/, tests/ (trừ test riêng của máy tác giả), pyproject.toml, uv.lock, configs/tasks, configs/models và flows của 5 họ model
trong phạm vi bài, configs/cutoffs.toml đã lọc; bỏ docs/, paper/, scripts/, notebooks/, data/. Gói dữ liệu lấy thư mục do
`slopcollect.review.release --scope 5f` xuất ra, thêm bảng mốc dữ liệu (cutoffs.csv) và DATASHEET.md.

  .venv/bin/python scripts/make_release_bundle.py --dataset data/release/icisn2027-20261212/dataset --out data/release/icisn2027-20261212
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
import shutil
import subprocess
import tarfile
import tomllib
from pathlib import Path

OUT_OF_SCOPE = re.compile(r"glm|llama", re.I)
FLOWS = ["smoke", "pilot-new-main", "pilot-mimo", "mistral32-full", "qwen36-full", "nemotron35-full", "deepseek-full",
         "mimo-full", "label-enrich", "variants-api", "variants-new-main", "variants-mimo", "persistence-api", "persistence-v2",
         "persistence-v3", "persistence-mimo", "metadata-history", "detector-data"]
SKIP_TESTS = {"tests/test_overleaf_script.py"}
DOCS = Path(__file__).with_name("release_docs")
# Nguồn mốc dữ liệu (tóm tắt tiếng Anh của ghi chú trong configs/cutoffs.toml, kiểm 30/11/2026).
UB = "not disclosed; release date of {} used as an upper bound"
SOURCES = {
    "mistral-small-32-24b-deepinfra": "official: SYSTEM_PROMPT.txt of mistralai/Mistral-Small-3.2-24B-Instruct-2506",
    "mistral-small-24b-2501-deepinfra": "official: system prompt in the model card of mistralai/Mistral-Small-24B-Instruct-2501",
    "nemotron35-super-deepinfra": "official: model card of nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16 (data to December 2025)",
    "nemotron3-super-deepinfra": "official: model card of nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16 (pre-training cutoff June 2025)",
    "qwen36-35b-a3b-deepinfra": UB.format("Qwen/Qwen3.6-35B-A3B"),
    "qwen35-35b-a3b-deepinfra": UB.format("Qwen/Qwen3.5-35B-A3B"),
    "qwen35-4b-kali": UB.format("Qwen/Qwen3.5-4B"),
    "qwen3-30b-a3b-deepinfra": "not disclosed by Alibaba; OpenRouter API knowledge_cutoff of qwen/qwen3-30b-a3b",
    "deepseek-v3-deepinfra": "not disclosed by DeepSeek; OpenRouter API knowledge_cutoff of deepseek/deepseek-chat",
    "deepseek-v31-deepinfra": "not disclosed by DeepSeek; OpenRouter (2025-03-31) and Digit (07/2025) disagree; the later date is used",
    "deepseek-v32-deepinfra": "not disclosed by DeepSeek; OpenRouter value for V3.2-Exp (same base model)",
    "deepseek-v4-flash-deepinfra": "not disclosed by DeepSeek; DataLearner value for DeepSeek-V4-Flash-Base",
    "deepseek-v4-flash-0731-deepinfra": "fine-tune of V4 Flash on the same base (DataLearner value for DeepSeek-V4-Flash-Base)",
    "deepseek-v41-flash-deepinfra": UB.format("the first DeepSeek V4.1 Flash weights"),
    "mimo-v26-pro-deepinfra": UB.format("XiaomiMiMo/MiMo-V2.6-Pro-RL"),
    "mimo-v25-pro-deepinfra": UB.format("XiaomiMiMo/MiMo-V2.5-Pro"),
}


def git_files(root: Path) -> list[str]:
    return subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.split()


def head_bytes(root: Path, path: str) -> bytes:
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=root, capture_output=True, check=True).stdout


def filter_flow(text: str) -> str:
    """Bỏ các bước chạy model ngoài phạm vi và các dòng chú thích nhắc tới chúng."""
    head, *blocks = re.split(r"(?m)^(?=\[\[steps\]\])", text)
    keep = [b for b in blocks if not re.search(r'(?m)^model\s*=\s*"[^"]*(glm|llama)', b, re.I)]
    out = []
    for line in (head + "".join(keep)).splitlines():
        if line.lstrip().startswith("#") and OUT_OF_SCOPE.search(line):
            continue
        if line.startswith("reask_models") and OUT_OF_SCOPE.search(line):
            continue
        if line.startswith("models = ["):
            ms = [m for m in re.findall(r'"([^"]+)"', line) if not OUT_OF_SCOPE.search(m)]
            line = "models = [" + ", ".join(f'"{m}"' for m in ms) + "]"
        out.append(line.replace("label-enrich-glm.toml", "label-enrich.toml"))
    s = "\n".join(out) + "\n"
    if 'models = ["deepseek-v41-flash-deepinfra"]' in s:
        s = s.replace("n = 500", "n = 250")  # chọn 250 cặp mỗi model; trước đây chia 500 cho hai model
    return s


def filter_cutoffs(text: str) -> str:
    head, *secs = re.split(r"(?m)^(?=\[)", text)
    head = "# Training-data cutoffs (date), release dates (released) and sources of the models in the paper.\n" \
           "# bound = \"upper\": no reliable cutoff source; the release date is used as an upper bound.\n\n"
    return head + "".join(s for s in secs if not OUT_OF_SCOPE.search(s.splitlines()[0]))


def sanitize_model(text: str) -> str:
    text = re.sub(r'base_url = "http://[0-9.]+:11434"', 'base_url = "http://localhost:11434"', text)
    text = text.replace("trên máy kali (Tailscale)", "trên máy cục bộ").replace("trên máy kali", "trên máy cục bộ")
    return text.replace("trên kali (", "trên máy cục bộ (")


def cutoffs_csv(toml_text: str) -> str:
    data = tomllib.loads(toml_text)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["model", "cutoff", "cutoff_kind", "cutoff_bound", "released", "source", "source_url"])
    for k, v in data.items():
        url = " ".join(re.findall(r"https?://\S+", v.get("note", "")))
        w.writerow([k, v.get("date", ""), v.get("kind", ""), v.get("bound", "exact"), v.get("released", ""), SOURCES[k], url])
    return buf.getvalue()


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tar_dir(src: Path, dst: Path) -> None:
    with tarfile.open(dst, "w:gz") as t:
        t.add(src, arcname=src.name)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, help="thư mục do slopcollect.review.release --scope 5f xuất ra")
    ap.add_argument("--detector", default="data/exports/detector-5f-20261212/dataset", help="thư mục Parquet của bộ phát hiện")
    ap.add_argument("--pairs", default="data/exports/query-time-20261222/pairs.csv.gz",
                    help="bảng theo cặp (gói, model) do slopcollect.review.query_time ghi (góp ý lần hai, mục 6.4)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = Path(a.out)
    code = out / "slopsquatting-icisn2027-code"
    data = out / "slopsquatting-icisn2027-data"
    for d in (code, data):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    for f in git_files(root):
        keep = (f.startswith(("src/", "configs/tasks/")) or f in ("pyproject.toml", "uv.lock")
                or (f.startswith("tests/") and f not in SKIP_TESTS)
                or (f.startswith("configs/models/") and not OUT_OF_SCOPE.search(f))
                or (f.startswith("flows/") and Path(f).stem in FLOWS))
        if not keep:
            continue
        b = head_bytes(root, f)
        if f.startswith("flows/"):
            b = filter_flow(b.decode()).encode()
        elif f.startswith("configs/models/"):
            b = sanitize_model(b.decode()).encode()
        p = code / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    cut = filter_cutoffs(head_bytes(root, "configs/cutoffs.toml").decode())
    (code / "configs/cutoffs.toml").write_text(cut, encoding="utf-8")
    shutil.copy(DOCS / "README-code.md", code / "README.md")
    leaks = [str(f.relative_to(code)) for f in code.rglob("*") if f.is_file() and f.name != "pipreqs_mapping.txt"
             and re.search(r"glm|(?<!o)llama|zhipu|gmask", f.read_text(encoding="utf-8", errors="ignore"), re.I)]
    if leaks:
        raise SystemExit(f"gói mã còn nhắc model ngoài phạm vi: {leaks}")

    for f in Path(a.dataset).iterdir():
        if f.is_file():
            shutil.copy(f, data / f.name)
    shutil.copytree(a.detector, data / "detector")
    if Path(a.pairs).exists():
        shutil.copy(a.pairs, data / "pairs-icisn2027.csv.gz")
    (data / "cutoffs.csv").write_text(cutoffs_csv(cut), encoding="utf-8")
    shutil.copy(DOCS / "DATASHEET.md", data / "DATASHEET.md")

    sums = []
    for d in (code, data):
        t = out / f"{d.name}.tar.gz"
        tar_dir(d, t)
        sums.append(f"{sha(t)}  {t.name}")
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    print("\n".join(sums))


if __name__ == "__main__":
    main()
