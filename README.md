# The Diagnostic Value of Mathematical Contradictions in LLM Reasoning

**Manuscript V4.1 · Reproduction materials V1.0 · Private review copy**  
This copy contains the full text supplement for internal review. Distribution is on hold. No project license is granted.

When a mathematical error leads to a visible contradiction, can a language model repair the premise that caused it? We study how often contradictions arise in natural continuations and what happens when we supply a short derivation that exposes one. We track revision, source repair and the validity of subsequent reasoning separately from final-answer correctness.

**Start with the statistical replay.** A CPU and the bundled labels are enough to reproduce the main tables and statistical plots once the dependencies are installed. The optional answer rules and example reader use separate instructions below. Replaying the statistics does not regenerate responses or establish the correctness of every recorded judgment.

| Task | Additional inputs | First result to inspect |
|---|---|---|
| [Reproduce the paper statistics](#1-statistical-replay) | Python and the statistical dependencies | `core/results/TABLE1_HIST143.csv` |
| [Test the answer rules](#2-optional-final-answer-rules) | Separate Python environment with verifier dependencies | Synthetic test results in the terminal |
| [Inspect individual examples](#3-d223-in-four-modes) | Four exact ProcessBench files for reconstruction | `full/01.json` and `full/RESULT.json` |

## File guide

| Goal | Files |
|---|---|
| Reproduce estimates without any source questions | `core/scripts/run.py`, `core/labels/`, `core/requirements.txt` |
| Interpret records and estimands | [Label dictionary](core/labels/DICTIONARY.md), [column inventory](core/FIELDS.csv), [analysis scope](core/docs/SCOPE.md) |
| Inspect the recorded generation and evaluation setup | [Implementation notes](core/scripts/IMPLEMENTATIONS.md), [script scope](core/scripts/SCOPE.md), `core/scripts/sampling.json`, `core/scripts/natural_config.json`, `core/prompts/`, `core/scripts/versions.csv` |
| Check the optional answer rules | [Verification guide](core/scripts/verification/README.md) |
| Locate examples and paper references | [Position manifest](reconstruct/MANIFEST.csv), [paper index](reconstruct/PAPER_EXAMPLES.csv), [input matrix](reconstruct/matrix.csv), [registration](reconstruct/registration.csv) |
| Reconstruct text offline | [Reader guide](reconstruct/README.md), `reconstruct/recipes.json`, `texts/components.json`, `strict/components.json` |
| Check provenance and restrictions | [Core notices](core/THIRD_PARTY_NOTICES.md), [example notices](reconstruct/THIRD_PARTY_NOTICES.md), `SHA256SUMS.txt` |

This guide describes the combined edition. The original component manuals are preserved byte for byte. The 40 examples mentioned in the historical core manual are the base subset of D223. The four component directories are already extracted here. The example manifest is the authority for this edition. Verify checksums on a fresh extraction before creating outputs. Paths in the root SHA-256 list are relative to this directory. Each component also has its own list.

## 1. Statistical replay

The reference runs used CPython 3.12.4. Start at the repository root. Create and activate a clean Python 3.12 environment. For example, run `python -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` in bash. For an offline installation, replace the pip line below with `python -m pip install --no-index --find-links /path/to/wheels -r requirements.txt` using a local directory that includes all dependencies. Skip installation when the environment is already prepared.

~~~bash
cd core
python -m pip install -r requirements.txt
python -B scripts/run.py results
python -B scripts/assemble.py
python -B tests/transport.py
python -B tests/check.py results
cd ..
~~~

A successful run prints `OFFLINE REPLAY COMPLETE` and ends the checks with `Integrity and design checks passed`. The file checks validate inputs and output structure. To compare results with the paper, start with the first row of `TABLE1_HIST143.csv`. The Qwen3-4B entry for unaided continuation is **22.0 (28.6)**, giving effective recovery and final-answer accuracy in percent. For natural exposure, the stratified row of `c1_intervals.csv` gives 56 of 1,856 continuations across 14 of 116 prefixes.

Keep Python assertions enabled. The output directory must not already exist. To repeat the run, use a new name in both the run and check commands. The first command after installation computes the tables and renders the plots. The other three check assembly, simulated transport and design integrity. The replay needs no model, network, source question files or verification environment. Do not run generation or scoring services.

Open these files under `core/results/`.

- `TABLE1_HIST143.csv` shows the 48 model-by-condition cells. `ARM_COUNTS.csv` gives denominators. `FIG3_HIST143.csv` and `BASELINES_HIST143.csv` contain the estimates behind the statistical views. `C1`, `FIG3` and `BASELINES` are rendered in PDF and PNG. They reproduce statistical content without reproducing manuscript typesetting.
- `c1_intervals.csv`, `boundary_counts.csv`, `boundary_effects.csv`, `natural.csv` and `fork_intervals_reconstructed.csv` cover natural exposure, boundary probes and recovery. `weak.csv` and `HOLM.csv` retain their separate comparison scopes. Older sensitivity panels are contextual results.

**Study populations.** Natural exposure uses 1,856 continuations from 116 prefixes with 56 historical positives. Absence of an observed event does not imply valid reasoning. The original suffix and the fresh fork are distinct. The intervention archive has 82,880 unique draws. Filter `controlled.csv.gz` by `primary=1` for HIST143, also called MAIN143 in historical records. These 54,912 positions cover 143 groups, four models, twelve conditions and eight draws per cell. The [membership file](core/labels/MEMBERS.csv) also records a later, AI-assisted review of witness eligibility. Its `MAIN132` flag excludes 11 cases with concerns about attribution, stopping or possible disclosure of solution information. The main replay retains the original 143 problems. The [dictionary](core/labels/DICTIONARY.md) distinguishes these flags from the historical selection. The original eight arms, matched extensions and weak combinations came from separate generation runs.

**Reading labels.** A records a revision attempt, R a repair, V the validity of the adopted post-repair chain and Relapse a return to the original error. Effective recovery is R AND V. F records independently evaluated new-answer correctness. Preserve structural non-applicability of V when R is false. Empty outcomes remain unknown. REVIEW by itself is not a negative label. Keep all 71 fallback evaluations and 111 unknown process endpoints in the primary panel. See the dictionary for stopping states, evaluator coverage and the three-valued outcome rules.

**Estimation.** Display cells pool known positions. Contrasts use equal weights over problems jointly evaluable for the required arms, with known outcomes within each problem. Slots in different arms are separate draws. For the main controlled comparisons the historical code uses 5,000 paired problem resamples and seed 20261202 plus the problem count. Intervals are pointwise. Holm families remain separate. The natural exposure interval uses 20,000 stratified draws. The fork uses prefix-level estimates.

**Generation scope.** The [generation helpers](core/scripts/generation.py) expose sampling keys, prompt rendering and submission logic. The [implementation excerpts](core/scripts/IMPLEMENTATIONS.md) document the historical setup. A full inference service, private reference registries and some external judge prompts are outside this package. See the [scope notes](core/scripts/SCOPE.md) before attempting new generation.

## 2. Optional final-answer rules

Start at the repository root with a separate, newly activated Python 3.12 environment. The same offline installation option applies. The two tests create disposable examples and need no reference files.

~~~text
cd core/scripts/verification
python -m pip install -r requirements.txt
python -B test_rules.py
python -B test_overlay.py
~~~

The tests use synthetic fixtures. For trusted, bounded inputs only, provide the authorized v0, v1 and v2 JSONL registries in REFERENCE_DIR as specified in the verification guide. They are not bundled. Without those registries, skip the following two commands. For a real replay, set the environment variable with `$env:REFERENCE_DIR = "C:\path\to\registries"` in PowerShell or `export REFERENCE_DIR="/path/to/registries"` in bash. Follow the [input schema](core/scripts/verification/README.md). From the same directory, choose a mode.

~~~text
python -B replay.py input.jsonl generic.jsonl
python -B replay.py input.jsonl historical.jsonl --historical-v2-overlay
~~~

Use new output paths. Supply only the model's new suffix as text. The default omits two study-specific V2 gates. Compatibility mode restores the documented referral rules for PBV13_01159 and PBV13_01177. Referral does not award correctness. Inspect production_route before using a result. The tests do not replay external judgments, private reference amendments or all 82,880 outputs. Statistics read the frozen F column. Return to the archive root before the next section.

## 3. D223 in four modes

Start at the repository root. This reader uses only the Python standard library. Supply your own permitted, byte-exact [ProcessBench](https://huggingface.co/datasets/Qwen/ProcessBench/tree/3bdcd5371ed567559a78f559c01c13a6deee7604) files in `data/` at the archive root. Use gsm8k.json, math.json, olympiadbench.json and omnimath.json. Check each digest against splits in `reconstruct/recipes.json`. Encoding changes and reformatting invalidate the digests. Treat formulas and diagram code as text only.

~~~text
python -B reconstruct/scripts/prepare_examples.py --processbench-dir data --core-dir core --output minimal
python -B reconstruct/scripts/prepare_examples.py --processbench-dir data --core-dir core --texts-dir strict --output filtered
python -B reconstruct/scripts/prepare_examples.py --processbench-dir data --core-dir core --texts-dir texts --base40 --require-complete --output base
python -B reconstruct/scripts/prepare_examples.py --processbench-dir data --core-dir core --texts-dir texts --require-complete --output full
~~~

| Output | Continuations | Complete prefills | Logical inputs | Model registrations |
|---|---:|---:|---:|---:|
| minimal or filtered | 0 | 136 | 36 | 144 |
| base | 40 | 40 | 144 | 576 |
| full | 223 | 223 | 144 | 576 |

Read the final RESULT.json and FIELDS.csv, then open a numbered file such as full/01.json. Use the manifest sequence to locate the example. Separate problem, prefix, applied context, prefill and new text. Null means unavailable. The initial base-pass console count precedes incorporation of reminder constants. The full supplement contains 223 outputs, one shared parent fragment and 48 construction components. The strict supplement is empty pending permissions. Running filtered does not remove the private full supplement from this archive.

The original 40 comprise 20 examples per study. The 183 additions complete three purposively selected comparisons with nine draws already present. PBV13_00074 and PBV13_01370 each have three boundary arms of 16. PBV13_00335 has eight Qwen3-4B draws in each of twelve arms. The resulting 110 exposure-side and 113 controlled positions cover 26 groups and 219 distinct nonempty continuations. Duplicated texts retain their separate identities. Twelve controlled roots have all twelve input constructions, giving 144 logical inputs linked to 576 archived model registrations. Those registrations do not imply that every output is included. The 51 paper index entries remain separate from the expansion. This set illustrates within-problem variation and cannot estimate overall frequencies or label accuracy.

**Reading boundaries.** PBV13_00350 shares the parent fragment from slot 3 up to character 512, exclusive. Its two fresh draws are separate from the original suffix. PBV13_01370 records negative radicals on the real solution path under the historical convention. A later rejection of real solutions or move to complex numbers does not show that the radical was adopted as a valid real value. The 32 positives include subsequent approvals. They did not all have initial dual agreement. The repeated supporting phrase in Same_side slot 9 uses the recorded first occurrence [77,103). For PBV13_00582 Cross slot 0 a secondary supporting phrase lacks an exact match and should not be quoted as verified evidence. For PBV13_01866 Q14 D_H slot 2 the primary and secondary validity and recovery labels differ. Both records stand. PBV13_00661 has development exposure.

## Integrity and scope

Keep the repository’s `.gitattributes` in place when adding files to Git. Checksums cover exact bytes, including line endings. The `.gitignore` excludes local input data and default replay output folders. For other output locations, keep generated data outside the repository.

All components remain private. No upstream source split, weights, external scoring credentials, private review cards or blanket redistribution rights are supplied. The examples alone cannot reconstruct the entire generated corpus or independently validate every judgment.
