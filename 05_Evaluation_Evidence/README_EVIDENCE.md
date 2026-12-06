# Evaluation Evidence Pack — Versioned Prompt Registry

## Contents
- `macro_f1_by_prompt_model.csv`: task macro-F1 by prompt version and model.
- `schema_validity_stages.csv`: first-pass, after-repair and after-re-prompt schema validity.
- `p2_classifier_version_comparison.csv`: reported P2 v1.0.0 to v1.1.0 deltas.
- `qwen_to_deepseek_migration.csv`: migration gate results.
- `migration_p95_latency.csv`: p95 latency values included in the migration section of the report.
- `failure_observations.csv`: qualitative failure observations explicitly described in the report.
- `execution_summary.csv`: dataset, run-count and environment facts reported in the final report.
- `Evaluation_Evidence_Summary.pdf`: human-readable evidence summary.

## Evidence provenance and limitation
The aggregate performance figures in this pack were transcribed from the user's `Final_Project_Report.pdf` (dated 5 December 2026), which states that its figures came from the executed Google Colab notebook's generated evaluation output.

The available uploaded notebook copy `Prompt_Registry_PartB_Colab_HuggingFace_RunCells_Updated.ipynb` was inspected separately. It contains the 30-case golden set and a mock-mode run, but the saved full-run cells for Qwen3-8B, DeepSeek-R1-Distill-Qwen-7B and GPT-OSS-20B have no stored cell outputs. Therefore this pack contains aggregate evidence transcribed from the final report, NOT original per-case model response logs. No per-case JSON logs, raw outputs, or original run metadata files have been fabricated or reconstructed.

For a fully auditable raw evidence submission, export from the actual Colab runtime the `eval/results/` directory containing each model's per-case JSON, summary JSON/CSV and run metadata. Re-run the notebook's verification/check cell after ensuring those files are present.

## Interpretation notes
- Macro-F1 is task quality and is distinct from schema validity.
- Validity columns are kept separate: first pass, after repair, after re-prompting.
- GPT-OSS-20B was hosted, while Qwen3-8B and DeepSeek 7B ran locally on a Tesla T4; latency is not a controlled same-hardware comparison.
- The overall Qwen3-8B to DeepSeek migration result is FAIL. Only P4 Reporter passed the listed gates.
- Zero injection successes in this small test set is not a security guarantee.
- Cost was not available in the source report and is not estimated here.


## Addendum: raw results archive received

A subsequent upload, `results.zip`, supplied the original per-case result files. The `raw_results/` directory in this evidence pack now contains those files, including `cases.jsonl`, `cases.csv`, and `summary.json` for each model/prompt-version run, plus the comparison and token-count files.

Structural validation performed on the uploaded archive:
- 3 model identifiers and all 5 prompt-version runs per model were present (15 summary files).
- 120 case executions total: 40 per model (7 + 10 + 10 + 7 + 6).
- Every run had the expected number of cases; case IDs were unique within each run.
- All 120 cases were scored; summary endpoint error total was 0.
- The same golden-dataset SHA-256 and seed 42 were recorded across runs.
- `RAW_RESULTS_AUDIT.json` contains the machine-readable validation summary.

These checks establish internal completeness and consistency of the supplied archive. They do not independently reproduce model inference or verify provider-side execution. Preserve the raw files unchanged as the audit trail. The aggregate metrics remain as reported; this addendum does not modify them.
