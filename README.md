# Mnemona: Mid-Thought Virtual Memory, Scale-Invariant Module Composition, and Co-Paged Safety Gates for Frozen Reasoning LLMs

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24782171.svg)](https://doi.org/10.5281/zenodo.24782171)

**Author:** Dmitry Sierikov (`dmitry.serikoff@gmail.com`) · **Preprint PDF:** [`paper/mnemona_preprint.pdf`](paper/mnemona_preprint.pdf) · **Zenodo DOI:** [`10.5281/zenodo.24782171`](https://doi.org/10.5281/zenodo.24782171) (v1.0.1: [`10.5281/zenodo.24782403`](https://doi.org/10.5281/zenodo.24782403))

This repository contains the two-column LaTeX manuscript, the sanitized aggregate datasets underlying every table and figure, the figure-generation pipeline, and an automated verifier that cross-checks every numeric token in the paper against the JSON records.

Spectral covariance cleaning for capsule passports uses the open-source [`resona`](https://github.com/dimaq12/resona) library ([DOI 10.5281/zenodo.24735154](https://doi.org/10.5281/zenodo.24735154)); the proprietary paging engine itself is not included in this repository.

## Empirical summary (1,180 GPU episodes, single RTX 5090 32 GB, bf16 weights)

- **Codebase multi-hop debugging (620 episodes; Qwen3-1.7B: 343, Qwen3-8B: 277)**
  - Single-capsule 4-bit NLL-gain recovery (KIVI per-channel key axis): **99.95%** (1.7B) / **99.99%** (8B), and **99.6%** / **99.3%** when spliced mid-sequence via $R(+\Delta)$ (naive per-token int4 key grouping drops to **4.5%** / **−823%** on 1.7B due to $116\times$ `k_norm` channel outliers).
  - Mid-`<think>` page-in latency at $\sim$2k cached tokens: **4.2 ms** (1.7B) / **4.6 ms** (8B).
  - Full 2- and 3-hop dependency chain surfaced during `<think>`: **66.7%** under paging vs. **0%** under one-shot text RAG; end-to-end `pytest` bug fixes on 8B: **2/12** (paging), **1/12** (text RAG), **7/12** (full-file text oracle).
  - Single-hop verbatim AST signatures (1.7B): **15/15** (text RAG) vs. **11/15** (paging); cross-repository synthesis: **0/3** across all methods.
- **Enterprise documentation corpus (204 episodes; 453 anonymized pages, 254,512 tokens, 633 capsules, Qwen3-8B)**
  - Footprint across storage tiers: **34.95 GiB** (`bf16` KV) vs. **9.54 GiB** (Tier A `int4` KV) vs. **2.30 MiB** (`.memo` archive with just-in-time KV materialisation at $\sim$88 ms per 600 tokens; **34/34** byte-identical transcripts to Tier A).
  - Offline H₂O heavy-hitter pruning (Tier B, 3.57 GiB): **58.9%** held-out NLL recovery vs. **75.0%** for uniform random token retention at the same 35.8% budget.
  - Exact accuracy: Set 1 single-page facts **12/12** (text RAG) vs. **11/12** (paging); Set 3 strict two-premise deduction ($A + B \Rightarrow C$, $n=8$): **2/8** (paging), **1/8** (text RAG), **0/8** (frozen).
- **Synthetic non-POSIX CLI & governance (356 episodes: 320 benchmark + 36 hot-swap, Qwen3-8B)**
  - Unconfirmed destructive `RED` executions: **0/8** with co-paged confirmation policies vs. **8/8** under top-2 text RAG (in-context compliance).
  - Adversarial secret prompts with decode-time $\beta = -10^9$ literal mask: **0/12** verbatim leaks in visible answers, **5/12** misspelled near-leaks, and **12/12** raw occurrences inside hidden `<think>` traces.
  - CPU-resident `v1 → v2` grammar hot-swap: **0.021 ms** (**12/12** tasks passed after swap, **0** residual `v1` tokens).

Section 2.4 establishes order-statistic self-masking bounds, Gumbel null drift, pivotal finite-$N$ Šidák–Gumbel calibration, and exact subspace residual peeling conditions for routing across heterogeneous module sizes.

## Repository layout

```text
paper/mnemona_preprint.tex         two-column LaTeX manuscript
paper/mnemona_preprint.pdf         compiled preprint PDF
paper/references.bib               verified bibliography
paper/figs/                        5 vector PDF figures (+ preview_png/)
data/                              sanitized aggregate metrics (JSON)
scripts/build_paper_figs.py        regenerates all 5 figures from data/*.json
scripts/check_tex_and_numbers.py   structural TeX lint + 100% number-to-JSON check
scripts/compile_pdf_on_hp.sh       compiles PDF (tectonic or pdflatex + bibtex)
```

## Rebuilding figures and verifying numbers

```bash
python scripts/build_paper_figs.py
python scripts/check_tex_and_numbers.py
bash scripts/compile_pdf_on_hp.sh
```

## Data and privacy

The enterprise documentation study uses an anonymized internal corpus; only aggregate numerical statistics are published here, with zero titles, identifiers, queries, answers, or text excerpts. Both the codebase and CLI environments are synthetic.

## License

Manuscript text, figures, and aggregate data are licensed under **CC BY 4.0**; build and verification scripts are licensed under the **MIT License** (see `LICENSE`).
