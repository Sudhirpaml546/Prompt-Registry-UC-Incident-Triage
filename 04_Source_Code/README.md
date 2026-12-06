# Versioned Prompt Registry for UC Incident Triage

**Student Name:** Sudhir Kumar  
**Student ID:** 2025paml546

---

## 1. Project Overview

This project implements a **Versioned Prompt Registry for Unified Communications (UC) Incident Triage** using Large Language Models (LLMs).

The objective is to design, manage, version, and evaluate prompts used in an AI-powered incident triage workflow.

The system uses multiple specialized prompts to extract incident information, classify incidents, validate outputs, and generate structured reports.

It also evaluates prompt performance across different LLMs and studies the impact of prompt version changes and model migration.

## 2. Project Objectives

- Develop a structured, version-controlled prompt registry.
- Implement specialized prompts for UC incident triage.
- Evaluate prompt performance across multiple LLMs.
- Compare different versions of classification prompts.
- Measure structured JSON output validity.
- Evaluate prompt repair and re-prompting strategies.
- Analyze the impact of migrating between different LLMs.
- Identify limitations and responsible AI considerations.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Development Environment | Google Colab |
| Hardware | NVIDIA Tesla T4 GPU |
| Deep Learning Framework | PyTorch |
| Model Loading | Hugging Face Transformers |
| Quantization | 4-bit NF4 |
| Models | Qwen3-8B, DeepSeek-R1-Distill-Qwen-7B, GPT-OSS-20B |
| Evaluation | Macro-F1, Schema Validity, Latency |
| Dataset | 30 synthetic golden test cases |

## 4. Prompt Registry

The project contains four specialized prompts.

| Prompt ID | Component | Version |
|---|---|---|
| P1 | Extractor | v1.0.0 |
| P2 | Classifier | v1.0.0 |
| P2 | Classifier | v1.1.0 |
| P3 | Validator | v1.0.0 |
| P4 | Reporter | v1.0.0 |

### Workflow

1. **Extractor:** Extracts relevant information from UC incident descriptions.
2. **Classifier:** Assigns the incident to an appropriate category.
3. **Validator:** Checks the generated output against validation requirements.
4. **Reporter:** Produces a structured incident report.

## 5. Models Evaluated

The following three models were evaluated:

- Qwen3-8B
- DeepSeek-R1-Distill-Qwen-7B
- GPT-OSS-20B

Qwen3-8B and DeepSeek-R1-Distill-Qwen-7B were evaluated locally using 4-bit NF4 quantization. GPT-OSS-20B was accessed through a hosted provider.

## 6. Dataset and Evaluation Methodology

The evaluation used a synthetic golden dataset containing:

- 30 test cases
- 9 edge and adversarial cases
- 40 prompt-version executions per model
- 120 total executions across three models

The experiments evaluated:

- Extraction and classification quality
- Macro-F1 score
- First-pass JSON schema validity
- Schema validity after repair
- Schema validity after re-prompting
- Median latency
- Prompt-version improvements
- Model migration compatibility

**Experimental configuration:**

- Random seed: 42
- Environment: Google Colab
- GPU: NVIDIA Tesla T4 (14.56 GB)
- Total prompt tokens: 9,891
- Observed endpoint errors: 0

## 7. Key Experimental Results

### Macro-F1 Scores

| Prompt | Qwen3-8B | DeepSeek-R1 | GPT-OSS-20B |
|---|---:|---:|---:|
| P1 Extractor v1.0.0 | 0.776 | 0.739 | 1.000 |
| P2 Classifier v1.0.0 | 0.790 | 0.663 | 0.928 |
| P2 Classifier v1.1.0 | 0.870 | 0.820 | 1.000 |
| P3 Validator v1.0.0 | 0.900 | 0.250 | 1.000 |
| P4 Reporter v1.0.0 | 1.000 | 1.000 | 1.000 |

### Important Observations

- GPT-OSS-20B achieved the strongest overall results in the evaluated experiments.
- Classifier prompt v1.1.0 improved macro-F1 across all three models compared with v1.0.0.
- DeepSeek-R1 showed weaker performance on the validator prompt.
- Qwen3-8B and DeepSeek-R1 required output repair or re-prompting to improve schema validity.
- Reporter prompt P4 achieved a macro-F1 score of 1.000 across all three models.

## 8. Model Migration Analysis

The project also evaluated migration from Qwen3-8B to DeepSeek-R1-Distill-Qwen-7B.

| Component | Migration Result |
|---|---|
| P1 Extractor | FAIL |
| P2 Classifier v1.1.0 | FAIL |
| P3 Validator | FAIL |
| P4 Reporter | PASS |
| Overall Migration | FAIL |

The experiment demonstrates that changing the underlying LLM does not guarantee equivalent prompt performance.

Prompt compatibility and output quality should be tested before deploying a replacement model.

## 9. Project Structure

Planned Repository Structure:

```text
Versioned-Prompt-Registry/
│
├── 01_Final_Project_Report/
│   └── Final_Project_Report.pdf
│
├── 02_Final_Presentation/
│   └── Final_Project_Presentation.pptx
│
├── 04_Colab_Notebook/
│   └── Prompt_Registry_Colab_Notebook.ipynb
│
├── 05_Source_Code/
│   └── Versioned_Prompt_Registry_Source_Code.zip
│
├── 06_Evaluation_Evidence/
│   └── Complete_Evaluation_Evidence_With_Raw_Results.zip
│
├── 07_Project_Documentation/
│
└── README.md
```

## 10. Execution Instructions

1. Open the project notebook in Google Colab.
2. Select a GPU runtime where avlable.
3. Install the dependencies specified in the notebook or project requirements.
4. Configure the required model access and provider credentials.
5. Load the golden evaluation dataset.
6. Execute the prompt registry and evaluation workflow.
7. Review the generated results and evaluation evidence.

**Important:** Hosted-model execution may require provider credentials and access. Do not commit API keys, tokens, or other secrets to GitHub.

## 11. Conclusion

This project demonstrates how prompt versioning, structured evaluation, and model comparison can improve the reliability and maintainability of LLM-based UC incident triage workflows.

The experiments show that prompt changes can improve classification performance, but model migration can introduce unexpected quality regressions.

A systematic evaluation process is therefore important before adopting new prompt versions or replacing the underlying LLM.

---

**Project:** Versioned Prompt Registry for UC Incident Triage  
**Student:** Sudhir Kumar  
**Student ID:** 2025paml546
