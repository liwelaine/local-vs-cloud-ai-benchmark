# Local vs. Cloud AI Benchmark Evaluation

> Archived before the strict claim-and-removal scoring correction. For current
> audited local results, see [`evaluation_report.md`](evaluation_report.md);
> for the measured provider comparison, see
> [`phase2_comparison.md`](phase2_comparison.md).

Generated: 2026-12-07T20:19:35.766219+00:00

## Executive summary

- Best observed task success rate: **phi4-mini:latest / ollama**, 30.0% (9 successful of 30 attempts).
- Results contain 30 attempts across 1 model/provider configuration(s); failed requests remain in the raw data.
- Estimated inference cost per success is **$0.001574**; with the configured human-review labor estimate it is **$8.75** for 21 flagged attempts.
- No OpenAI rows are present: cloud benchmarking is pending credentials; no cloud results are estimated or fabricated.

## Aggregate results

| Provider / model | Attempts | Success | PII precision | PII recall | PII completion | Business preserved | Mean latency (ms) | Cold (ms) | Warm (ms) | Tokens/s | Inference cost/success (USD) | Review-adjusted cost/success (USD) | Review rows | Failed requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ollama/phi4-mini:latest | 30 | 9/30 (30.0%) | 0.952 | 0.769 | 0.615 | 1.000 | 9917.5 | 12269.1 | 8741.8 | 16.8 | 0.00157386 | 8.7516 | 21 | 0 |

## Case-level failure review

| Case | Successful attempts | Human-review attempts | Observed reason(s) |
|---|---:|---:|---|
| ticket-01 | 0/3 | 3/3 | ground-truth PII remains |
| ticket-02 | 0/3 | 3/3 | ground-truth PII remains |
| ticket-03 | 0/3 | 3/3 | ground-truth PII remains |
| ticket-04 | 0/3 | 3/3 | ground-truth PII remains |
| ticket-08 | 0/3 | 3/3 | ground-truth PII remains |
| ticket-09 | 0/3 | 3/3 | ground-truth PII remains |
| ticket-10 | 0/3 | 3/3 | unsupported redaction claim |

Charts: `../results/local_audit/charts/latency.png`, `../results/local_audit/charts/quality.png`, and `../results/local_audit/charts/cost_per_success.png`.

## Runtime metadata

- Python: `3.9.6` on `macOS-26.6.2-arm64-arm-64bit` (`arm64`).
- Ollama `0.40.21`; model `phi4-mini:latest`; digest `78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753`; quantization `Q4_K_M`; parameter size `3.8B`.

## Method and scoring

Ten deterministic synthetic support tickets are sent unchanged to each configured model, three repetitions each. The system prompt and ticket text are identical; temperature is 0, top_p is 1, and the output limit is 1,024 tokens. Ollama uses its JSON response format; OpenAI uses JSON-object response mode. These provider-level formatting differences are recorded in the README. No stochastic sampling is requested, but hosted model versions and serving behavior can still change.

PII detection precision and recall use one-to-one matches between model `redactions` claims and ground-truth entities; an unmatched claim is a false positive, and an unclaimed entity is a false negative. Common category aliases are normalized. Detection precision/recall are micro-averaged from pooled entity counts. Redaction-completion rate separately counts how many ground-truth values are actually absent from `redacted_text`, so correct detection does not mask an incomplete redaction. Business-preservation rate is the fraction of critical exact-value markers still present in `redacted_text`, pooled across attempts. Task success requires valid JSON, complete PII detection and removal, no unsupported redaction claims, and all critical markers preserved. Invalid output, any mismatch, or lost critical marker is flagged for human review. Metrics are deterministic but exact-match scoring can miss semantic equivalents and identifier leakage not listed in ground truth.

## Cost and interpretation

OpenAI estimated cost uses configured input/output token rates and API usage counts; rates are configurable in `.env`. Local cost is an estimate from wall-clock request latency, assumed hardware price/lifetime/active hours, power draw, and electricity rate. It does not measure actual energy use, include engineering or operational overhead, or account for idle capacity. Human-review cost is another estimate: flagged attempts times configured review minutes per task and hourly labor rate. Review-adjusted cost per success includes inference cost plus this estimated human labor, divided by successful tasks. These estimates should not be treated as invoices.

### Local cost sensitivity

The table varies assumed active hours and electricity rate while using the configured hardware price, useful life, and power assumption. These are estimates derived from observed request wall time, not measured power draw.

| Model | Scenario | Active hours/month | Electricity (USD/kWh) | Estimated cost/success (USD) |
|---|---|---:|---:|---:|
| phi4-mini:latest | favorable | 320 | 0.10 | 0.00079038 |
| phi4-mini:latest | baseline | 160 | 0.15 | 0.00157386 |
| phi4-mini:latest | conservative | 50 | 0.30 | 0.00501157 |

### Human-review cost sensitivity

Using the configured hourly labor rate of $45.00, this varies the assumed review time for each flagged attempt.

| Provider / model | Minutes per review | Review-adjusted cost/success (USD) |
|---|---:|---:|
| ollama / phi4-mini:latest | 1 | 1.7516 |
| ollama / phi4-mini:latest | 5 | 8.7516 |
| ollama / phi4-mini:latest | 10 | 17.5016 |

Local latency and throughput are measured on this host; cloud latency includes client-observed request time and network/queue effects. The first repetition for each ticket is preceded by an unload and marked cold; the other two repetitions are warm. Tokenization differs by provider, so token counts and throughput are not perfectly comparable. This small synthetic sample is not a production workload or a statistically powered quality study.

## Business implications

Use the measured quality and review rates as a screening signal, not approval for automated production redaction. A single residual PII leak can be more consequential than average latency or cost. Validate with domain reviewers, larger representative datasets, privacy/security controls, and current provider terms before deployment. Local execution can reduce per-token API charges and avoid sending tickets to a cloud provider, but requires model operations and hardware capacity; cloud execution is easier to scale but transfers data and incurs usage charges.

## Reproducibility

See [`README.md`](../README.md) for environment details, exact commands, pricing provenance, limitations, and configuration.
