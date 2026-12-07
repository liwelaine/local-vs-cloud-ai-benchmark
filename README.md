# Local vs. Cloud AI Benchmark

### Research question

**When does on-device AI create better business value than cloud AI for enterprise support-ticket PII redaction?**

> **Phase 1 — On-Device AI Evaluation: COMPLETE** · **Phase 2 — Cloud AI Comparative Evaluation: COMPLETE**
>
> Both phases ran the same ten synthetic tickets three times per provider.
> Results below are measured observations from 60 requests, not a statistically
> powered or universal ranking.

## Executive dashboard

![Phase 1 dashboard: 30 local evaluations, 100% execution reliability, 20% strict business task success, and estimated local inference cost of $0.00236 per successful task](assets/executive-dashboard.svg)

In this sample, `gpt-4o-mini` had higher observed task success (63.3% vs. 20.0%
for local `phi4-mini`), higher PII redaction completion (96.2% vs. 61.5%), and
lower mean client-observed latency (2.21 s vs. 9.92 s). Local processing
preserved all labeled business-critical information (100% vs. 93.2% for cloud).
Both providers completed all 30 requests without request errors.

Inference-only cost per successful attempt is **estimated** at $0.00018 for
cloud API usage and $0.00236 for local hardware and electricity. With the
illustrative human-review assumptions, estimated cost per success is $2.17
cloud vs. $15.00 local. These are sample-based estimates, not measured payroll
or invoices. Neither result alone establishes production readiness or overall
provider superiority.

## Evaluation methodology and architecture

![Evaluation flow from synthetic support tickets through model inference and deterministic evaluation to quality, performance, economics, and business insights](assets/evaluation-framework.svg)

Ten realistic but fully synthetic tickets contain ground-truth PII and
business-critical markers. Each provider received the same ticket text and
system prompt, temperature `0`, `top_p=1`, a `1,024` token output limit, and
three repetitions. Phase 1 used Ollama `phi4-mini:latest` on an Apple M3;
Phase 2 used OpenAI `gpt-4o-mini`. Ollama's JSON format mode and OpenAI's
JSON-object response mode are provider-level formatting differences.

The evaluation separates request reliability, correctly claimed-and-removed
PII, actual output redaction, business-information preservation, latency,
throughput, and estimated economics.

## Benchmark results

![Corrected Phase 1 quality metrics: PII claim-and-removal precision 61.9%, recall 50.0%, PII removal 61.5%, business preservation 100%, execution reliability 100%, and task success 20%](assets/quality-metrics.svg)

| Metric | Local `phi4-mini` | Cloud `gpt-4o-mini` |
|---|---:|---:|
| Executions | 30 / 30 | 30 / 30 |
| Execution reliability | **100%** | **100%** |
| Strict business task success | **20.0% (6 / 30)** | **63.3% (19 / 30)** |
| PII claim-and-removal precision | 61.9% | 86.2% |
| PII claim-and-removal recall | 50.0% | 96.2% |
| Ground-truth PII values actually removed | 61.5% | 96.2% |
| Business-critical information preserved | **100%** | **93.2%** |
| Attempts flagged for human review | 24 / 30 (80.0%) | 11 / 30 (36.7%) |
| Mean client-observed latency | 9.92 s | 2.21 s |
| Cold / warm mean latency | 12.27 s / 8.74 s | Not measured separately |
| Throughput figure | 16.8 tokens/s, Ollama timing | 65.7 tokens/s, completion tokens ÷ client latency |
| Measured token totals | 5,685 input / 3,891 output | 5,895 input / 4,333 output |
| Estimated inference cost per success | $0.00236 | $0.000183 |
| Estimated review-adjusted cost per success | $15.00 | $2.17 |

![Measured request latency comparison and local cold-versus-warm latency](results/phase2_comparison/charts/latency.png)

![Corrected quality comparison across local and cloud providers](results/phase2_comparison/charts/quality.png)

![Estimated inference-only and review-adjusted costs per successful task](results/phase2_comparison/charts/cost_per_success.png)

The local cold/warm split is available because the first local request for each
ticket followed an unload; the cloud run did not isolate cold starts. Cloud
latency includes client/network/queue time. The cloud throughput figure is a
client-latency proxy, unlike Ollama's generation-timing measurement, and is not
directly comparable.

## Three business insights

### 1. Technical success is not business success

![Thirty local executions split into 24 attempts requiring review and six successful business tasks](assets/business-success-gap.svg)

Both providers returned 30 responses, but the strict rubric passed only 6 local
and 19 cloud attempts. The remaining 24 local and 11 cloud attempts need review.
Operational reliability is necessary; it does not demonstrate that output is
safe or useful.

### 2. Better PII removal can still lose business information

![Local output removed 61.5% of labeled PII; 38.5% remained visible](assets/privacy-gap.svg)

Local redaction completion was 61.5%; cloud was 96.2%. However, local preserved
100% of the labeled business-critical markers while cloud preserved 93.2%.
Cloud still had residual PII in some outputs, and local's stronger preservation
does not offset its PII leakage. Validate both dimensions before deployment.

### 3. Low inference cost is not low business cost

![Local inference cost, measured review-flag rate, and illustrative review-adjusted cost scenarios](assets/ai-economics.svg)

Cloud API usage cost was estimated at $0.003484 total for 30 attempts, while
local inference cost was estimated at $0.014165 under hardware and power
assumptions. At five minutes per flagged attempt and $45/hour, estimated
review-adjusted cost per success is $2.17 cloud and $15.00 local. Review time
and labor rates are assumptions, not measured payroll.

## Enterprise deployment recommendations

- **Use neither configuration for unattended production redaction yet.** Both
  have residual PII; cloud also lost some labeled business-critical information.
- **Fail closed.** Validate schema, exact PII removal, unsupported claims, and
  critical business markers before releasing output; route failures to review.
- **Treat cloud as a supervised-pilot candidate, not a universal winner.** It
  performed better on this synthetic sample's task success, PII removal,
  latency, and estimated review-adjusted cost; local preserved more business
  markers and keeps processing on-device.
- **Measure review effort in a real pilot.** The current cost comparison uses
  an assumed $45/hour and five minutes per flagged attempt.
- **Expand and adjudicate the test set.** Thirty attempts per provider and ten
  hand-authored tickets are insufficient for broad deployment claims.

## Methodology, limitations, and cost assumptions

### Scoring criteria

- **PII precision / recall:** one-to-one exact normalized matches between
  `redactions` claims and ground-truth entities. A true positive requires both
  an exact value/category match **and** the complete ground-truth value to be
  absent from `redacted_text`. Partial/substring, duplicate, wrong-category,
  unsupported, or still-leaking claims count as false positives. Expected
  entities without a correctly claimed-and-removed match count as false
  negatives.
- **PII removal completion:** fraction of exact ground-truth PII values absent
  from output text, independent of whether the model claimed them.
- **Business preservation:** fraction of exact critical values still present in
  output text.
- **Task success:** valid JSON schema, every labeled PII entity correctly
  claimed and removed, no unsupported claim, and all business-critical markers
  preserved.
- **Human-review flag:** malformed output, any residual PII, missing or
  unsupported claim, or missing business marker.

The manual audit reviewed all 30 local rows. Ticket 03 claimed an address that
remained visible; ticket 07's email was removed but the partial-domain claim
does not count as an exact match; ticket 10 included an unsupported identifier
claim. See the [complete manual audit](reports/local_manual_audit.md), the
[corrected local scores](results/local_scored_corrected.csv), and both raw
datasets: [local](results/raw_results_pre_audit.csv) and
[cloud](results/openai_raw_results_phase2.csv).

### Measured performance vs. estimated economics

Request outcomes, token counts, output text, quality scores, review flags, and
latency are measured from the recorded runs. Local hardware cost, cloud API
charges, and human-review dollars are estimates.

- **Local inference estimate:** $1,299 machine, 48-month lifetime, 160 active
  hours/month, 15 W incremental draw, and $0.15/kWh. Sensitivity scenarios are
  in the comparison report.
- **Cloud API estimate:** configured at $0.15 / 1M input and $0.60 / 1M output
  tokens for `gpt-4o-mini`, from the
  [official API pricing page](https://developers.openai.com/api/docs/pricing),
  checked 2026-12-07. The observed 30-call token usage was 5,895 input and
  4,333 output tokens; usage cost was estimated, not taken from an invoice.
- **Human review estimate:** $45/hour and five minutes per flagged attempt by
  default. The report also shows one- and ten-minute scenarios. This is
  hypothetical labor, not observed reviewer time.

This is a small, hand-authored synthetic dataset—not a representative,
statistically powered enterprise study. Exact-string checks can miss unseen
PII, semantic business loss, and unlisted identifiers. Strict exact matching
can reject legitimate partial claims. Latency reflects one Apple M3 host, one
local model digest, current system load, and one cloud run. Hosted model aliases
and network conditions can vary. Three repetitions do not establish
robustness. Results should not be generalized to other ticket distributions,
models, or deployment conditions.

## Phase 2 status and next steps

**Phase 2 — Cloud AI Comparative Evaluation: COMPLETE.** Thirty real
`gpt-4o-mini` requests used the same ten synthetic cases and three repetitions.
The [comparative report](reports/phase2_comparison.md) includes case-level
failures, costs, and charts. No cloud output is simulated.

Next, validate with a larger privacy-reviewed dataset, measure real human
review time, test policy controls for cloud data transfer, and reassess scoring
with domain/privacy reviewers before making a deployment decision.

## Reproducibility

From the repository root, install the pinned dependencies. For local runs,
confirm Ollama has the model:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama list
```

The included cloud raw results can be rescored and compared without making API
calls:

```bash
python evaluate.py --input results/raw_results_pre_audit.csv \
  --output results/local_scored_corrected.csv
python evaluate.py --input results/openai_raw_results_phase2.csv \
  --output results/openai_scored_corrected.csv
python analyze.py \
  --input results/local_scored_corrected.csv \
  --input results/openai_scored_corrected.csv \
  --output-dir results/phase2_comparison \
  --report-output reports/phase2_comparison.md
python scripts/generate_visuals.py \
  --summary results/phase2_comparison/summary.csv
```

To run a new cloud benchmark, put the API key only in a local `.env` copied
from `.env.example` (already ignored by Git), then run **without wrapping the
command in backticks**:

```bash
python benchmark.py --providers openai \
  --output results/openai_raw_results_rerun.csv
```

The command makes 30 API calls and may incur usage charges. Never commit `.env`
or share the key. Cloud results are stored separately and do not overwrite the
local raw dataset.
