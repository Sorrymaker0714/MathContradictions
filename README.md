# The Diagnostic Value of Mathematical Contradictions in LLM Reasoning

If a derivation ends in $4 = 2$, will a language model go back and fix the mistake that led there?

We study how often errors in mathematical reasoning lead to visible contradictions. We then test whether showing a model the contradiction helps it repair the original error, and how that compares with simply asking it to check its work.

## Reproduce the results

In a fresh Python 3.12 environment, run these commands from the repository root.

```bash
cd core
python -m pip install -r requirements.txt
python -B scripts/run.py results
```

This computes the tables and plots from the recorded labels on CPU. You’ll find Table 1 in `core/results/TABLE1_HIST143.csv`. For another run, choose a new output directory.

## Explore the examples

The [paper index](reconstruct/PAPER_EXAMPLES.csv) links examples in the paper to individual runs. The [223 selected continuations](texts/components.json) include all 12 conditions for the same function problem shown in Figure 1, with eight samples per condition from Qwen3-4B.

See the [reproduction guide](REPRODUCING.md) for instructions on reconstructing the inputs from ProcessBench, checking the results, and testing the final-answer verifier.

*Private review copy. Please do not redistribute. No license is granted.*
