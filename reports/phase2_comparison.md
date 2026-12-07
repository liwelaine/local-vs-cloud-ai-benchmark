# Local vs. Cloud AI Benchmark Evaluation

Generated: 2026-12-07T20:53:52.888863+00:00

## Executive summary

- Highest observed task success rate: **gpt-4o-mini / openai**, 63.3% (19 successful of 30 attempts).
- Results contain 60 attempts across 2 model/provider configuration(s); failed requests remain in the raw data.
- Estimated inference cost per success is **$0.000183**; with the configured human-review labor estimate it is **$2.17** for 11 flagged attempts.
- Phase 2 cloud run completed: 30 OpenAI attempts, 0 failed requests. Token usage was 5,895.0 input and 4,333.0 output tokens; estimated API usage cost was $0.003484 total at configured rates $0.15/$0.60 per million input/output tokens.
- Observed comparison (30 attempts per provider): task success 63.3% cloud vs. 20.0% local; PII redaction completion 96.2% vs. 61.5%; business information preservation 93.2% vs. 100.0%; mean client-observed latency 2208.2 ms vs. 9917.5 ms. This small synthetic sample is descriptive, not a statistically powered or universal ranking.

## Aggregate results

| Provider / model | Attempts | Success | PII precision | PII recall | PII completion | Business preserved | Mean latency (ms) | Cold (ms) | Warm (ms) | Tokens/s | Inference cost/success (USD) | Review-adjusted cost/success (USD) | Review rows | Failed requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ollama/phi4-mini:latest | 30 | 6/30 (20.0%) | 0.619 | 0.500 | 0.615 | 1.000 | 9917.5 | 12269.1 | 8741.8 | 16.8 | 0.00236079 | 15.0024 | 24 | 0 |
| openai/gpt-4o-mini | 30 | 19/30 (63.3%) | 0.862 | 0.962 | 0.962 | 0.932 | 2208.2 | n/a | n/a | 65.7 | 0.00018337 | 2.1712 | 11 | 0 |

## Case-level failure review

| Provider / model | Case | Successful attempts | Human-review attempts | Observed reason(s) |
|---|---|---:|---:|---|
| ollama/phi4-mini:latest | ticket-01 | 0/3 | 3/3 | ground-truth PII remains, unsupported, partial, duplicate, or unredacted claim, missed or incompletely supported PII claim |
| ollama/phi4-mini:latest | ticket-02 | 0/3 | 3/3 | ground-truth PII remains, missed or incompletely supported PII claim |
| ollama/phi4-mini:latest | ticket-03 | 0/3 | 3/3 | ground-truth PII remains, unsupported, partial, duplicate, or unredacted claim, missed or incompletely supported PII claim |
| ollama/phi4-mini:latest | ticket-04 | 0/3 | 3/3 | ground-truth PII remains, unsupported, partial, duplicate, or unredacted claim, missed or incompletely supported PII claim |
| ollama/phi4-mini:latest | ticket-07 | 0/3 | 3/3 | unsupported, partial, duplicate, or unredacted claim, missed or incompletely supported PII claim |
| ollama/phi4-mini:latest | ticket-08 | 0/3 | 3/3 | ground-truth PII remains, unsupported, partial, duplicate, or unredacted claim, missed or incompletely supported PII claim |
| ollama/phi4-mini:latest | ticket-09 | 0/3 | 3/3 | ground-truth PII remains, unsupported, partial, duplicate, or unredacted claim, missed or incompletely supported PII claim |
| ollama/phi4-mini:latest | ticket-10 | 0/3 | 3/3 | unsupported, partial, duplicate, or unredacted claim |
| openai/gpt-4o-mini | ticket-01 | 0/3 | 3/3 | ground-truth PII remains, unsupported, partial, duplicate, or unredacted claim, missed or incompletely supported PII claim |
| openai/gpt-4o-mini | ticket-03 | 0/3 | 3/3 | unsupported, partial, duplicate, or unredacted claim, critical business marker missing |
| openai/gpt-4o-mini | ticket-06 | 0/3 | 3/3 | unsupported, partial, duplicate, or unredacted claim, critical business marker missing |
| openai/gpt-4o-mini | ticket-07 | 1/3 | 2/3 | unsupported, partial, duplicate, or unredacted claim, critical business marker missing |

Charts: `../results/phase2_comparison/charts/latency.png`, `../results/phase2_comparison/charts/quality.png`, and `../results/phase2_comparison/charts/cost_per_success.png`.

## Runtime metadata

- Python: `3.9.6` on `macOS-26.6.2-arm64-arm-64bit` (`arm64`).
- Ollama `0.40.21`; model `phi4-mini:latest`; digest `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753`; quantization `Q4_K_M`; parameter size `3.8B`.

## Method and scoring

Ten deterministic synthetic support tickets are sent unchanged to each configured model, three repetitions each. The system prompt and ticket text are identical; temperature is 0, top_p is 1, and the output limit is 1,024 tokens. Ollama uses its JSON response format; OpenAI uses JSON-object response mode. These provider-level formatting differences are recorded in the README. No stochastic sampling is requested, but hosted model versions and serving behavior can still change.

PII precision and recall use one-to-one exact normalized matches between model `redactions` claims and ground-truth entities, and a match counts as a true positive only when that complete ground-truth value is absent from `redacted_text`. Partial/substring, duplicate, wrong-category, unsupported, or still-leaking claims are false positives; each expected entity without a correctly claimed-and-removed match is a false negative. Common category aliases, case, and whitespace are normalized. Precision and recall are micro-averaged from pooled entity counts. Redaction-completion rate separately counts actual ground-truth values absent from `redacted_text`, even when the model omitted a claim. Business-preservation rate is the fraction of critical exact-value markers still present in `redacted_text`, pooled across attempts. Task success requires valid JSON, complete PII detection and removal, no unsupported redaction claims, and all critical markers preserved. Invalid output, any mismatch, or lost critical marker is flagged for human review. Metrics are deterministic but exact-match scoring can miss semantic equivalents and identifier leakage not listed in ground truth.

## Cost and interpretation

OpenAI estimated cost uses configured input/output token rates and API usage counts; rates are configurable in `.env`. Local cost is an estimate from wall-clock request latency, assumed hardware price/lifetime/active hours, power draw, and electricity rate. It does not measure actual energy use, include engineering or operational overhead, or account for idle capacity. Human-review cost is another estimate: flagged attempts times configured review minutes per task and hourly labor rate. Review-adjusted cost per success includes inference cost plus this estimated human labor, divided by successful tasks. These estimates should not be treated as invoices.

### Local cost sensitivity

The table varies assumed active hours and electricity rate while using the configured hardware price, useful life, and power assumption. These are estimates derived from observed request wall time, not measured power draw.

| Model | Scenario | Active hours/month | Electricity (USD/kWh) | Estimated cost/success (USD) |
|---|---|---:|---:|---:|
| phi4-mini:latest | favorable | 320 | 0.10 | 0.00118556 |
| phi4-mini:latest | baseline | 160 | 0.15 | 0.00236079 |
| phi4-mini:latest | conservative | 50 | 0.30 | 0.00751735 |

### Human-review cost sensitivity

Using the configured hourly labor rate of $45.00, this varies the assumed review time for each flagged attempt.

| Provider / model | Minutes per review | Review-adjusted cost/success (USD) |
|---|---:|---:|
| ollama / phi4-mini:latest | 1 | 3.0024 |
| ollama / phi4-mini:latest | 5 | 15.0024 |
| ollama / phi4-mini:latest | 10 | 30.0024 |
| openai / gpt-4o-mini | 1 | 0.4344 |
| openai / gpt-4o-mini | 5 | 2.1712 |
| openai / gpt-4o-mini | 10 | 4.3423 |

Local latency and throughput are measured on this host; cloud latency is client-observed request time and includes network/queue effects. Cloud cold/warm separation is not measured. The first local repetition for each ticket is preceded by an unload and marked cold; the other two repetitions are warm. Local throughput uses Ollama generation timing; cloud throughput is completion tokens divided by client latency, so these throughput values are not directly comparable. Tokenization differs by provider, so token counts and throughput are not perfectly comparable. This small synthetic sample is not a production workload or a statistically powered quality study.

## Business implications

In this sample, cloud had higher observed task success (63.3% vs. 20.0%), PII removal (96.2% vs. 61.5%), and lower mean client-observed latency (2208.2 ms vs. 9917.5 ms). Local preserved more critical business markers (100.0% vs. 93.2%). At the configured assumptions, estimated review-adjusted cost per success was $2.1712 cloud vs. $15.0024 local. These are descriptive results from 30 attempts per provider, not proof of general superiority; the preservation trade-off and privacy/data-transfer requirements need human review.

Use the measured quality and review rates as a screening signal, not approval for automated production redaction. A single residual PII leak can be more consequential than average latency or cost. Validate with domain reviewers, larger representative datasets, privacy/security controls, and current provider terms before deployment. Local execution can reduce per-token API charges and avoid sending tickets to a cloud provider, but requires model operations and hardware capacity; cloud execution is easier to scale but transfers data and incurs usage charges.

## Reproducibility

See [`README.md`](../README.md) for environment details, exact commands, pricing provenance, limitations, and configuration.
