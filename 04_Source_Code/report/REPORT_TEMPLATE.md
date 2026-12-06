# Versioned Prompt Registry — Part B report (max 8 pages)

## Anchor (≈1 page)
- Organisation and domain
- Business process and pain point: who, how long, how often it goes wrong
- Why an LLM with structured output; what "correct" means here
- Prompt workflow diagram
- Data source and data handling statement

## Apply (≈3 pages)
- Registry architecture: storage, retrieval API, versioning policy, model-variant resolution
- Prompt inventory table: ID | Role | Version(s) | Tokens (tokenizer) | Input schema | Output schema
- Schema design: key models, constraints, business-rule validator(s) and the rule each encodes
- Prompt-engineering choices: few-shot selection, ordering, format enforcement, injection defences
- Version diff: what changed and why

## Analyse (≈3 pages)
- Golden set: composition, provenance, checking
- Evaluation set-up: models, size, quantisation, provider/hardware, parameters, seeds
- Results table (paste from eval/results/comparison.md)
- Error analysis with 2–3 annotated examples (from cases.jsonl)
- Version comparison v1 vs v2
- Migration plan OR model selection: recommendation, evidence, gates, rollback/canary, variant changes

## Reflect (≈1 page)
- Surprises across model families
- Limits of a 20-case golden set; how to grow it and keep it current
- Production needs: monitoring, drift, governance and approval, cost control
- One thing you would do differently
