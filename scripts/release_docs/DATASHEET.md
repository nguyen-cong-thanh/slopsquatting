# Slopsquatting PyPI dataset (ICISN 2027 release)

Data for the paper "Slopsquatting in Open-Weight LLMs: A Time-Aware Labeled PyPI Dataset and a Provenance-Based Detector"
(Van Hieu Nguyen, Cong Thanh Nguyen, Duc Tho Mai).

**Access terms.** This dataset is shared with individual researchers on request. It contains hallucinated package names
that nobody has registered on PyPI yet, and anyone who reads them could register them. Do not redistribute the files,
do not publish lists of unregistered names, and do not register any of the names. Please cite the paper when you use
the data.

## Files

| File | Content |
|---|---|
| `slopsquatting-pypi-icisn2027.csv.gz` | one row per suggested package name (38,794 rows): label, the evidence behind it, per-model counts |
| `responses-icisn2027.csv.gz` | one row per model response (372,231 rows): question, response, extracted names |
| `cutoffs.csv` | training-data cutoff, release date and source for each model version |
| `detector/` | the pair-level detector dataset used in Section 6 (Parquet) |
| `MANIFEST.json` | versions, PyPI snapshot id and SHA-256 of the two CSV files |

All CSV files are UTF-8; the two large ones are gzip-compressed.

## Collection

- **Questions:** 18,033 Python programming questions from the prompt set of Spracklen et al. (USENIX Security 2025):
  Stack Overflow questions and LLM-written questions, each drawn from all years or from the most recent year.
- **Tasks:** three per question, following Spracklen et al.: write code; list packages for the question; list packages
  for the generated code.
- **Models:** 16 open-weight model versions in five families (Mistral Small, Qwen, Nemotron, DeepSeek, MiMo). The current
  version of each family answered all questions; older versions answered selected questions to measure persistence. A
  small local pilot ran Qwen3.5 4B. Model keys and dates are listed in `cutoffs.csv`.
- **Inference:** DeepInfra, 11 to 26 November 2026; reasoning modes disabled. The pilot ran on a local machine (Ollama).
- **Repeated questions:** for 250 (name, question) pairs per current model, the question was asked ten times in total.
- **PyPI:** names were normalized (PEP 503) and looked up in a PyPI snapshot taken on 12 November 2026
  (`pypi-20261112T031153-43535604`); a second snapshot on 30 November 2026 records later registrations.

## Labels (`label` column)

| Label | Meaning | Names |
|---|---|---:|
| `hallucinated_absent` | not on PyPI | 22,881 |
| `pre_cutoff_unverified` | on PyPI and first uploaded before the earliest cutoff (+30 days) of the suggesting models; content not checked | 14,355 |
| `real` | on PyPI, content inspected: functional code matching the description in at least one version | 747 |
| `placeholder` | defensive holder, redirect, or empty project that predates the cutoff | 381 |
| `stdlib` | name of a standard-library module | 285 |
| `uncertain` | inspected, evidence insufficient | 72 |
| `known_malicious` | on the OSV or Datadog malicious-package lists | 39 |
| `registered_hallucination` | registered more than 30 days after the cutoff of a suggesting model, and its content was seen to be empty | 32 |
| `extraction_error` | not a package name (extraction mistake) | 2 |

A `registered_hallucination` is an empty registration of a hallucinated name; the label does not claim malicious intent.
Timing uses the earliest cutoff among the models that suggested the name. Models without a published cutoff use the
release date of the weights as an upper bound (`cutoff_bound = upper` in `cutoffs.csv`).

## Columns of `slopsquatting-pypi-icisn2027.csv.gz`

| Column | Meaning |
|---|---|
| `name` | normalized package name (PEP 503) |
| `label`, `reason` | label (above) and sub-reason (below) |
| `evidence_tier` | for registered hallucinations: `observed` (registered between snapshots), `release` (after the model release), `cutoff` (after the cutoff only) |
| `reviewed` | 1 if the name was reviewed individually |
| `on_pypi`, `registrable`, `unregistrable_reason` | in the 12 Nov snapshot; still registrable, and if not, which PyPI rule blocks it |
| `files_removed`, `file_status` | project exists but all releases were removed; file status at collection (`ok`, `no_files`, `api_404`, `too_large`) |
| `file_read`, `code_lines`, `other_code_lines`, `binary_kb`, `latest_has_code` | file inspected; lines of functional Python; lines in other languages; KB of compiled code; whether the latest version has code (0 = code only in an older version) |
| `summary` | PyPI summary (truncated to 300 characters) |
| `intent_signals` | registrant signals: `multi_model`, `template_text`, `no_identity`, `reserve_words`, `burst`, `same_owner_<k>`, `owner_named`, `org_owner` |
| `first_upload`, `exists_before` | date of the first upload; if unknown, a date before which the project certainly existed |
| `earliest_cutoff`, `latest_cutoff`, `timing` | earliest and latest cutoff among the suggesting models; timing verdict `after` / `before` / `unknown` |
| `models_before_upload`, `models_released_before_upload` | suggesting models whose cutoff + 30 days precedes the upload; suggesting models released before the upload |
| `n_mentions`, `n_prompts`, `extraction` | number of mentions, number of questions, extraction methods |
| `registered_after_snapshot` | label of names registered between the two snapshots |
| `n_<model>` | mentions per model version |

`reason` values: `not_on_pypi`, `code_matches_description`, `empty_after_cutoff`, `empty_before_cutoff`,
`defensive_or_redirect`, `code_mismatch_description`, `copy_of_other_package`, `obfuscated_code`,
`binary_without_description`, `files_removed_content_unseen`, `empty_timing_unknown`, `files_removed_before_cutoff`,
`before_all_cutoffs_unchecked`, `stdlib_name`, `in_malicious_list`, `extraction_error`.

Relabeling examples: keep only certain registered hallucinations with `models_released_before_upload` non-empty; change
the "has code" threshold with `code_lines`, `other_code_lines`, `binary_kb`.

## Columns of `responses-icisn2027.csv.gz`

`answer_id`, `model`, `task`, `prompt_id`, `prompt`, `sample` (repetition index), `follow_up_of` (the code answer a
package-listing answer refers to), `created_at`, `response`, `extracted_names` (joins `name` above).

## Detector dataset (`detector/`)

Built by `python -m slopcollect.detect --export-dataset` from the same database. `names.parquet`: one row per name with
labels, split (by clusters of similar names) and metadata; `new_pkgs.parquet` and `random_pkgs.parquet`: metadata of
newly registered and random PyPI packages used to simulate squats; `variants.parquet`: names from repeated questions;
`name_features.parquet`: lexical name features. Section 6 of the paper and the code README show how to run it.

## Limitations

Python and PyPI only; one question set; one inference provider. Some cutoffs are community estimates or upper bounds.
Labels capture only empty registrations, so a squat with working code that is not on a malicious-package list is
labeled `real`. Review was done by LLM-based reviewers with author oversight (see the paper). PyPI changes over time:
the labels describe the 12 November 2026 snapshot.
