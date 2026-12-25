# Evaluation harness (CUAD)

Measures how well ClauseFlow finds and classifies the 10 playbook clauses, using CUAD: 510 commercial
contracts with expert clause annotations by [The Atticus Project](https://www.atticusprojectai.org/cuad)
(CC BY 4.0). The dataset is downloaded locally and not redistributed with this repository.

## 1. Get the data

```bash
.venv/bin/python -m eval.download_cuad      # downloads data.zip from the CUAD GitHub repository into eval/data/
```

## 2. Extraction: rules baseline vs Claude

```bash
# Free, offline baseline on the dev split (30 contracts)
.venv/bin/python -m eval.run_extraction --cuad eval/data/CUADv1.json --engine baseline --split dev

# Claude on Bedrock: try 5 contracts first. Prints a cost estimate and stops unless you add --yes.
LLM_PROVIDER=bedrock .venv/bin/python -m eval.run_extraction --cuad eval/data/CUADv1.json \
    --engine llm --split dev --limit 5 --yes
```

Each run writes `eval/results/<timestamp>-<engine>-<split>/` with `metrics.md` (a table ready for the README),
`metrics.json`, `predictions.jsonl` and `run_info.json` (engine, model, prompt and playbook versions).
Model replies are cached in `eval/.cache/llm_cache.db`, so re-running the same configuration costs nothing.

**Split.** The first run fixes a reproducible split of supply, services and distribution-type contracts in
`eval/splits/cuad_split_v1.json`: 30 dev contracts (tune prompts here) and 50 test contracts (report final numbers;
never tune on them). Commit that file.

**Match rule.** A predicted quote is correct when it covers at least 50% of an annotated span's tokens and
at least 50% of its own tokens fall inside the annotated spans for that clause's CUAD categories (see
`metrics.py`). Each clause also reports missing-clause accuracy: how often the engine correctly says
"not present" on contracts without that clause.

## 3. Classification (hand labels)

CUAD has no playbook labels, so classification is scored against your own labels:

```bash
.venv/bin/python -m eval.run_extraction --cuad eval/data/CUADv1.json --engine llm --split test --classify --yes
.venv/bin/python -m eval.make_labeling_sheet eval/results/<run folder>
# fill in gold_level (D0, D1, D2, D3, DM) in labeling_sheet.csv; save it as eval/labels/deviation_labels.csv
.venv/bin/python -m eval.run_classification --predictions eval/results/<run folder>/predictions.jsonl \
    --labels eval/labels/deviation_labels.csv
```

The report gives accuracy, a confusion matrix, and **red-flag (D3) recall**, the number that matters most,
because a missed red flag is the costliest error. Budget about 6 hours to label 50 contracts × 10 clauses.

## 4. Reporting honestly

Publish the test-split numbers for both engines side by side, plus two or three failure examples and their
likely causes. Never report dev-split numbers as final results.
