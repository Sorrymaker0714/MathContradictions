# Statistical analysis

Run the [reproduction commands](../REPRODUCING.md#tables-and-figures) from the repository root. The statistical analysis runs on CPU and uses only the supplied labels once the dependencies are installed. Allow about 8 GB of RAM and 1 GB of free disk space.

## Which records contribute to each result?

- **Natural exposure.** We sampled 16 continuations for each of 116 prefixes. We found 56 qualifying events across 14 prefixes. The main interval uses 20,000 bootstrap samples of prefixes stratified by source. The pooled interval is a separate comparison.
- **Natural recovery.** The original continuation after a contradiction and new samples from the same checkpoint answer different questions. The fresh-sample interval is reconstructed from prefix means and the recorded seed.
- **Controlled interventions.** The [controlled data](labels/controlled.csv.gz) contain 82,880 draws. Filter on `primary=1` for the paper's 143 problems, four models, twelve conditions and eight draws per cell (54,912 draws). The files use `HIST143` for this panel.

A later AI-assisted review flagged 11 witnesses for possible problems with attribution, stopping or disclosure of solution information. The [membership table](labels/MEMBERS.csv) records the resulting 132-problem subset separately. All main results use the original 143 problems. See the [label dictionary](labels/DICTIONARY.md) and [field inventory](FIELDS.csv) for definitions.

## Reading the estimates

We count a recovery when the model repairs the source error and the subsequent reasoning is valid. We evaluate final answers separately. Keep unknown outcomes distinct from failures and from fields that do not apply. The main panel includes 71 fallback evaluations and 111 unresolved process outcomes.

Table 1 pools known observations within cells. For each contrast we compute a rate for each problem and arm, then average the paired differences over problems. Interactions use the intersection across all required arms. Draw numbers in different arms do not identify matched responses.

The controlled comparisons use 5,000 paired bootstrap samples with seed 20261202 plus the number of problems. Intervals are pointwise. Each Holm correction applies within its own test family. The original eight conditions, matched extensions and weak reminder combinations came from three runs. A cross-run difference cannot isolate a wording effect.

## Further details

The [analysis scope](docs/SCOPE.md) explains the selection of examples and limits of the replication. The [implementation notes](scripts/SCOPE.md) cover generation and evaluation. The [final-answer verifier](scripts/verification/README.md) runs separately.

Earlier analyses are kept in `results/legacy/` when names would otherwise collide on case-insensitive filesystems. Keep Python assertions enabled during checks.
