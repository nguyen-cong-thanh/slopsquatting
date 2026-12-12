# slopcollect: code for the ICISN 2027 slopsquatting paper

Code for "Slopsquatting in Open-Weight LLMs: A Time-Aware Labeled PyPI Dataset and a Provenance-Based Detector"
(Van Hieu Nguyen, Cong Thanh Nguyen, Duc Tho Mai). Shared with researchers on request; please do not redistribute.
Code comments and log messages are in Vietnamese; identifiers, configuration keys and data columns are in English.

**Safety.** The pipeline never registers or installs packages. It reads PyPI metadata and downloads package files only
to read them statically. Do not register any hallucinated name you obtain from it.

## Setup

```bash
uv sync --all-extras          # Python >= 3.11; core pipeline uses only the standard library
uv run pytest
uv run python -m slopcollect run flows/smoke.toml   # whole pipeline with a fake model (downloads the prompt set, queries PyPI)
```

API models read the key from `DEEPINFRA_API_KEY` or `~/.config/deepinfra/api_key` (see `configs/models/*.toml`).
All data goes to a SQLite database (`data/slop.sqlite` by default).

## Layout

| Path | Content |
|---|---|
| `src/slopcollect/stages/` | pipeline stages: `prompts` (load the Spracklen et al. prompt set), `generate` (query a model), `extract`, `pypi` (snapshot lookup), `metadata`, `label`, `select`/`samples` (repeated questions), `stats`, `export` |
| `src/slopcollect/backends/` | OpenAI-compatible API and Ollama backends |
| `src/slopcollect/extract/` | package-name extraction and normalization (includes the pipreqs module mapping, Apache-2.0) |
| `src/slopcollect/timing.py` | the timing test (first upload vs. cutoff + 30 days, and vs. release) |
| `src/slopcollect/review/` | evidence collection for manual review, agreement, label freezing, scope to the five families, analysis, the release export |
| `src/slopcollect/detect/` | detectors and attacks of Section 6 |
| `configs/` | models, tasks (prompt templates from Spracklen et al.), cutoffs and release dates with sources |
| `flows/` | TOML flows; each step is one stage with its parameters |
| `tests/` | unit tests |

## Reproducing the paper

1. **Collect** (Section 3): `flows/pilot-new-main.toml`, `flows/pilot-mimo.toml`, then the full runs
   `flows/{mistral32,qwen36,nemotron35,deepseek,mimo}-full.toml`, then `flows/label-enrich.toml`
   (extraction, PyPI lookup, metadata, rule labels). Repeated questions and older versions:
   `flows/variants-{api,new-main,mimo}.toml`, `flows/persistence-{api,v2,v3,mimo}.toml`, then
   `flows/metadata-history.toml`. Run each with `uv run python -m slopcollect run <flow>`.
   PyPI and the hosted models change over time, so a new run will not reproduce the exact counts.
2. **Label** (Section 4): `python -m slopcollect.review.evidence` builds the evidence sheet for names that need
   judgment; decisions go into `data/review/overrides.csv`; `python -m slopcollect.review.freeze` freezes the label
   set and `python -m slopcollect.review.scope` restricts it to the five families (`rules-v3-5f`).
3. **Findings** (Section 5): `python -m slopcollect.review.rates` (Table 2), `python -m slopcollect.review.analysis`
   (concentration, shapes, lists), `python -m slopcollect.detect.persistence` (persistence across versions),
   `python -m slopcollect.review.paper5f --out <dir>` (dataset and review numbers).
4. **Detection** (Section 6), from the database or from the `detector/` folder of the data release:
   ```bash
   python -m slopcollect.detect --export-dataset <dir>/dataset --out <dir>       # only with the database
   python -m slopcollect.detect --dataset <dir>/dataset --no-cutoff --out out/base   # Table 3 baselines, Fig. 1 curves
   python -m slopcollect.detect.timeaware --dataset <dir>/dataset --out out/ta \
       --attack-models mistral-small-32-24b-deepinfra,qwen36-35b-a3b-deepinfra          # provenance rule, adversarial runs
   ```
   The paper ran the time-aware step on a Colab T4 GPU in two processes, splitting the five attack models; the
   code-LM name features (`detect/name_lm.py`) need `torch` and `transformers`.
5. **Release**: `python -m slopcollect.review.release --scope 5f --out <dir> --version icisn2027` writes the
   names and responses files.

Each module's docstring gives its exact command line and options.
