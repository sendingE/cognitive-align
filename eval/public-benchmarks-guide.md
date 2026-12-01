# Public Open-Source Benchmarks Reuse Guide

Rather than inventing synthetic evaluation prompts from scratch, `cognitive-align` combines **four established open-source benchmarks** hosted on HuggingFace Datasets to evaluate every subsystem objectively:

| Subsystem Evaluated | Open-Source Dataset | Native Ground-Truth Signal | How `cognitive-align` Uses It |
|---|---|---|---|
| **1. Engineering QA Signal Density** | [`allenai/WildBench`](https://huggingface.co/datasets/allenai/WildBench) (`v2/test`) | 9–16 expert binary `checklist` items per prompt + GPT-4 reference length | Measures **Checklist Recall vs. Word Count** (verifies conciseness never drops critical technical points) |
| **2. Multi-Source Fair Comparison** | [`allenai/deepresearch-bench`](https://huggingface.co/datasets/allenai/deepresearch-bench) (`en/test`) | RACE `dimension_weights` (`readability`, `insight`, `comprehensiveness`, `instruction_following`) + sub-criteria | Tests orthogonal Pugh `0-Baseline` comparisons & `Kill Criteria` against unaligned prose |
| **3. Dynamic Knowledge State Evolution** | [`bowen-upenn/PersonaMem-v2`](https://huggingface.co/datasets/bowen-upenn/PersonaMem-v2) (`benchmark`) | `prev_pref -> preference` (`updated=True`) + 1 correct aligned response & 3–4 stale distractors | Verifies `UPDATE_STATE` prevents stale user history from polluting recommendations |
| **4. Explicit Constraint & Glossary Adherence** | [`siyanzhao/prefeval_explicit`](https://huggingface.co/datasets/siyanzhao/prefeval_explicit) (`train`) | Explicit user constraint + `explanation` of default LLM prior traps | Verifies strict adherence to user constraints and terminology locks |

## Rebuilding the 30-Item English Suite

```bash
python3 eval/fetch_public_benchmarks.py
python3 eval/build_promptfoo_config.py
```
