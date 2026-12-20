# The Diagnostic Value of Mathematical Contradictions in LLM Reasoning

If a derivation ends in $4 = 2$, will a language model go back and fix the mistake that led there?

We study how often errors in mathematical reasoning lead to visible contradictions. We then test whether showing a model the contradiction helps it repair the original error, and how that compares with simply asking it to check its work.

## Reproduce the results

From the repository root, run the following in a fresh Python 3.12 environment.

```bash
cd core
python -m pip install -r requirements.txt
python -B scripts/run.py results
```

The script uses the [recorded labels](core/labels/DICTIONARY.md) and runs on CPU. It writes the tables and plots to `core/results/`. Start with `TABLE1_HIST143.csv` for Table 1. Choose a new output directory for each run.

## Explore the examples

The [paper index](reconstruct/PAPER_EXAMPLES.csv) links examples in the paper to individual runs. The [223 selected continuations](texts/components.json) include all 12 conditions for the function problem in Figure 1, with eight samples per condition from Qwen3-4B.

See the [reproduction guide](REPRODUCING.md) for instructions on checking the results, reconstructing inputs from ProcessBench and testing the final-answer verifier.
