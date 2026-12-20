# Error exposure and recovery · V4.1 statistical release candidate · private

## Offline replay

Use CPython 3.12.4 with the installed versions in requirements.txt. From a clean extraction run the first command below with a new output directory. The next three commands are checks. Use a CPU workstation with at least 8 GB RAM and 1 GB free space as a planning allowance. Allow several minutes. No GPU, network, raw responses or external reference tables are needed for this command.

~~~text
python -B scripts/run.py results
python -B scripts/assemble.py
python -B tests/transport.py
python -B tests/check.py results
~~~

The independent F module uses a separate environment pinned in scripts/verification/requirements.txt. From scripts/verification run python -B test_rules.py for 13 synthetic fixtures and python -B test_overlay.py for both overlay modes. See its README for the three authorized reference registries needed for real inputs. Never infer the process labels from a correct answer.

## What is included

The label population includes 1,856 calibrated exposure continuations and 82,880 controlled positions, of which 54,912 belong to HIST143. The separate purposive example attachment targets 40 continuations (20 exposure-side and 20 controlled). Redistribution is pending for all 40. Zero are cleared in this candidate. No license is granted. The 51 empirical index entries were checked against the supplied V4.1 source. The separate EXAMPLES_RECONSTRUCTION package supplies stable keys and local reconstruction with zero continuation texts embedded. Its optional private supplement can restore additional fields. The strict simulation withholds pending components. Study membership and estimates are independent of example choice.

Start with labels/DICTIONARY.md, FIELDS.csv, docs/SCOPE.md, scripts/SCOPE.md and scripts/IMPLEMENTATIONS.md. prompts/ contains frozen components and explicitly scoped extracts tracked by scripts/versions.csv. Examples are held separately. Optional scripts/verification has its own test and dependencies. No generated result tables are shipped.

Use TABLE1_HIST143, FIG3_HIST143, BASELINES_HIST143 and ARM_COUNTS for the four-model, twelve-condition historical panel. The later author decision and alternative pools in MEMBERS are an index only. They do not change this replay. Data include additional historical records for traceability, with separate earlier checks. Figures are statistical views, not exact typesetting.



The calibrated natural estimate uses the stratified 20,000 draw interval. The pooled variant is for comparison. The fresh fork interval is a reconstruction from root means and the recorded seed. Boundary comparisons use separate direction panels. Reported historical estimates on earlier samples remain historical. Lowercase results replay selected legacy analyses including original baseline arms, 152 pre-answer comparisons, wider panels and secondary samples. Coverage does not include all manuscript statistics, human decisions, model runs, exact typesetting or a new adjudication.

Use pooled known outcomes for table cells. For contrasts average within each problem on known positions then use equal weights over complete paired problems. Compute interactions on the full joint intersection. The original 5,000 draws use multinomial resampling with seed 20261202 plus problem count. Intervals are pointwise. Holm families remain separate. Later decisions are retrospective. Generation runs are not a single interleaved experiment. No isolated wording effect follows from a comparison across runs.

For the original V4 regression, legacy/arm_counts.csv, legacy/contrasts.csv and legacy/agreement.csv are deliberately separated from the HIST143 ARM_COUNTS.csv and AGREEMENT.csv on case-insensitive filesystems. On Windows the run uses a Python audit hook restricting module file access to the package, output and installed Python environment. This is a replay check, not a security sandbox.

The separate tests103.json and boundary_same_side.csv reproduce the native historical checks and within-subset counts. scripts/generation.py exposes the prefill and submission methods for inspection. No generation or live grading command is part of the default run.

## Release and compatibility boundaries

See THIRD_PARTY_NOTICES.md. All material remains private pending authorization. This is a CPU replay from recorded labels using the existing HIST143 analysis. The reader package and raw histories are unnecessary for that command. Output plots reproduce statistical data, not the exact artwork. Old source names in provenance codes identify historical channels. Historic32 uses ai_assisted_strict_any. Blank stays unobserved. The original 200-group appendix is not fully replayed. Some native simulation sequences were checked at the statistic level only.

Rule replay is a separate, optional operation. Its default omits two study-specific V2 gates. See scripts/verification/README.md for --historical-v2-overlay. External verifier message payloads are withheld, including the xVerify template. Retained prompt components are listed in scripts/versions.csv. The original fixed examples and complete licensed reference registries are not included. This package does not run external scoring or regenerate experiments.
