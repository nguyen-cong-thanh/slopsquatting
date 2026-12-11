"""Đặc trưng tên từ một code LM (chạy trên GPU, ví dụ Colab T4).

Với mỗi tên, tính log-xác suất các token của tên trong câu "pip install <tên>\\n" dưới một code LM không thuộc
5 họ model của bài (mặc định StarCoder2-3B, học trên The Stack v2). Tên gói thật thường xuất hiện trong code nên
quen với LM; tên bịa thì không nhất thiết. Đặc trưng chỉ phụ thuộc vào chuỗi tên, nên kẻ tấn công không đổi được.

Cột: lm_mean (trung bình log-xác suất trên token của tên, kể cả xuống dòng), lm_min, lm_sum, lm_ntok.

  python -m slopcollect.detect.name_lm --dataset dataset --model bigcode/starcoder2-3b
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

PREFIX = "pip install"


def score(names: list[str], model_id: str, batch: int = 256, device: str = "cuda") -> pd.DataFrame:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.float16).to(device).eval()
    pre = tok(PREFIX, add_special_tokens=False)["input_ids"]
    bos = [tok.bos_token_id] if tok.bos_token_id is not None else []
    pad = tok.pad_token_id if tok.pad_token_id is not None else (tok.eos_token_id or 0)
    out = np.zeros((len(names), 4), dtype=np.float32)
    t0 = time.time()
    for i in range(0, len(names), batch):
        chunk = names[i:i + batch]
        seqs, starts = [], []
        for n in chunk:
            full = tok(f"{PREFIX} {n}\n", add_special_tokens=False)["input_ids"]
            k = len(pre) if full[:len(pre)] == pre else 1  # điểm bắt đầu của phần tên
            seqs.append(bos + full)
            starts.append(len(bos) + k)
        L = max(map(len, seqs))
        ids = torch.full((len(seqs), L), pad, dtype=torch.long)
        mask = torch.zeros((len(seqs), L), dtype=torch.long)
        for j, s in enumerate(seqs):
            ids[j, :len(s)] = torch.tensor(s)
            mask[j, :len(s)] = 1
        ids, mask = ids.to(device), mask.to(device)
        with torch.no_grad():
            logp = torch.log_softmax(model(input_ids=ids, attention_mask=mask).logits.float(), -1)
        tgt = logp[:, :-1].gather(2, ids[:, 1:].unsqueeze(-1)).squeeze(-1).cpu().numpy()  # log p(token t | < t)
        for j, s in enumerate(seqs):
            lp = tgt[j, starts[j] - 1:len(s) - 1]
            out[i + j] = (lp.mean(), lp.min(), lp.sum(), len(lp))
        if (i // batch) % 50 == 0:
            print(f"{i + len(chunk)}/{len(names)} tên, {time.time() - t0:.0f} giây", flush=True)
    return pd.DataFrame(out, index=names, columns=["lm_mean", "lm_min", "lm_sum", "lm_ntok"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="dataset", help="thư mục có name_features.parquet; ghi name_lm.parquet vào đây")
    ap.add_argument("--model", default="bigcode/starcoder2-3b")
    ap.add_argument("--batch", type=int, default=256)
    a = ap.parse_args()
    names = list(pd.read_parquet(Path(a.dataset) / "name_features.parquet").index)
    df = score(names, a.model, a.batch)
    df.attrs["model"] = a.model
    df.to_parquet(Path(a.dataset) / "name_lm.parquet")
    print("đã ghi", Path(a.dataset) / "name_lm.parquet", df.describe().round(3).to_string())


if __name__ == "__main__":
    main()
