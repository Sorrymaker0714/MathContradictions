# Reproducing the results

You can reproduce the statistics with the files in this repository. To read a continuation alongside the original math problem and the model's input, you will also need a local copy of ProcessBench.

## Tables and figures

Run these commands from the repository root in a fresh Python 3.12 environment. We used CPython 3.12.4.

```bash
cd core
python -m pip install -r requirements.txt
python -B scripts/run.py results
python -B scripts/assemble.py
python -B tests/transport.py
python -B tests/check.py results
cd ..
```

Use a new directory for each run. If you change `results`, update both the run and check commands. The first script computes the statistics. The remaining commands check input assembly, test the generation interface with simulated data and verify the files and study design.

| Paper result | Files under `core/results/` |
|---|---|
| Natural exposure and boundary edits | `c1_intervals.csv`, `boundary_effects.csv`, `C1.pdf` |
| Recovery after a natural contradiction | `natural.csv`, `fork_intervals_reconstructed.csv` |
| Table 1 | `TABLE1_HIST143.csv`, `ARM_COUNTS.csv` |
| Figure 3 and the two baselines | `FIG3.pdf`, `BASELINES.pdf` |
| Paired contrasts and adjusted tests | `EFFECTS.csv`, `HOLM.csv` |

For a quick check, the first model under unaided continuation in Table 1 has 22.0% effective recovery and 28.6% final-answer accuracy. The stratified interval for natural exposure is 1.24%–5.17% (56 of 1,856 continuations).

Table cells pool all draws with known outcomes. Contrasts give equal weight to each problem with data for every condition in the comparison. Subtracting rounded table cells can therefore give a different answer. See the [analysis notes](core/README.md) for sampling and uncertainty estimates.

## Read an example

Open the [paper index](reconstruct/PAPER_EXAMPLES.csv) and look up a sequence number from `related_seq` in the [manifest](reconstruct/MANIFEST.csv). The `component` field points to the generated text in [components.json](texts/components.json). For example, sequence 1 is `out.01`. A paper reference can point to a group or input rather than a single quoted response.

To reconstruct the entire input, put the four original [ProcessBench files](https://huggingface.co/datasets/Qwen/ProcessBench/tree/3bdcd5371ed567559a78f559c01c13a6deee7604) in `data/` at the repository root. Keep `gsm8k.json`, `math.json`, `olympiadbench.json` and `omnimath.json` byte-for-byte unchanged.

```bash
python -B reconstruct/scripts/prepare_examples.py --processbench-dir data --core-dir core --texts-dir texts --require-complete --output full
```

Open `full/01.json` for the first example and `full/RESULT.json` for totals. The [example guide](reconstruct/README.md) describes how the 223 samples were selected, how to read the inputs and which cases need care.

## Final-answer verification

Use a separate Python 3.12 environment. From the repository root, run

```bash
cd core/scripts/verification
python -m pip install -r requirements.txt
python -B test_rules.py
python -B test_overlay.py
```

These tests use synthetic inputs. The [verifier guide](core/scripts/verification/README.md) describes the reference data needed for other inputs and the optional historical routing rules. A correct final answer alone does not establish that a model repaired an earlier error.

## Scope

The statistical scripts use recorded judgments. They do not call model services. The [generation and evaluation notes](core/scripts/SCOPE.md) describe the available code, [prompts](core/prompts/) and [implementation excerpts](core/scripts/IMPLEMENTATIONS.md). Repeating the full annotation process would require the remaining trajectories, evaluation records and external services.

To check a fresh checkout on Linux, run `sha256sum -c SHA256SUMS.txt` from the repository root. Keep line endings unchanged. See the [third-party notices](core/THIRD_PARTY_NOTICES.md) for the data and software used in the study.
