# Reading a model continuation

Start with the [paper index](PAPER_EXAMPLES.csv). Each row describes a problem, an input or a particular draw. The `related_seq` column points to rows in the [manifest](MANIFEST.csv). Where a paper example refers to a group, the associated responses illustrate that group.

## Reconstruct the input

Use Python 3.10 or later. The reader uses only the standard library. Download the exact [ProcessBench revision](https://huggingface.co/datasets/Qwen/ProcessBench/tree/3bdcd5371ed567559a78f559c01c13a6deee7604) and put the four unmodified files `gsm8k.json`, `math.json`, `olympiadbench.json` and `omnimath.json` in `data/` at the repository root. Run the following from that root with a new output directory.

```bash
python -B reconstruct/scripts/prepare_examples.py --processbench-dir data --core-dir core --texts-dir texts --require-complete --output full
```

Open `full/01.json`. The `prefix` ends where we stopped the original solution. The `applied` field contains any extra context supplied to the model. Together they form `prefill`. Only `text` is the new model response. Treat any embedded diagram code as text.

The reader verifies the source files and record hashes before applying the edits in [recipes.json](recipes.json). It joins steps with two line breaks. All offsets use Unicode code points, starting at zero and excluding the right endpoint. The error and propagation spans refer to the prefix. `RESULT.json` gives the final totals and `FIELDS.csv` lists the recovered hashes. Missing strings appear as null.

## What the examples cover

We selected 40 continuations, 20 per study, to illustrate cases in the paper and a range of model responses. We added 183 draws to complete three comparisons. Nine of the draws in these comparisons already belonged to the original 40.

| Problem | Comparison | Draws |
|---|---|---:|
| 00074 | Original, same-side edit and boundary-crossing edit | 3 × 16 |
| 01370 | Original, same-side edit and boundary-crossing edit | 3 × 16 |
| 00335 | Qwen3-4B on the function problem in Figure 1 | 12 × 8 |

The 223 draws cover 26 problems and contain 219 distinct response texts. Identical responses keep their original draw identifiers. Use the full [statistical data](../core/README.md) for rates. These examples were chosen to illustrate behavior and cannot estimate overall label accuracy.

The [input matrix](matrix.csv) lists all 12 conditions for each of 12 controlled problems. The [registration table](registration.csv) associates the 144 inputs with four models. Only the selected responses are included.

## Matching labels

| Study | File under `core/labels/` | Keys |
|---|---|---|
| Natural exposure | `exposure.csv` | root and slot |
| Boundary edits | `boundary.csv` | root_id, arm and slot_index |
| Fresh continuations | `fork.csv` | root, parent slot, arm and repeat |
| Controlled interventions | `controlled.csv.gz` | draw |

For the initial 40 examples, add `--base40`. To inspect inputs without the text supplement, omit both `--texts-dir texts` and `--require-complete`. This recovers all 223 problems and prefixes, 136 complete prefills and 36 logical inputs. The [empty supplement](../strict/README.md) tests the same case explicitly.

## Notes on individual cases

- **00350.** The two fresh draws share the first 512 code points of slot 3. Sequence 29 adds the warning. Sequence 30 continues directly. Neither is the original suffix.
- **00404.** The source expression appears twice. Sequence 17 uses the occurrence identified by the recorded step coordinates.
- **00582.** A secondary supporting phrase for the boundary-crossing edit in slot 0 has no exact match. Do not treat it as a verified quotation.
- **00661.** This development prefix is excluded from the main natural recovery analysis.
- **00760.** The example uses Gemma with the matched continuation.
- **01370.** The historical rule counted an explicit negative radical on a real solution path. The model may subsequently rule out real solutions or switch to complex numbers. The 32 positives include later approvals. For same-side slot 9 the supporting span uses the first occurrence, [77, 103).
- **01866.** The two evaluators disagree about post-repair validity and effective recovery for Qwen3-14B under the symptom cue in slot 2. Both readings are retained.
