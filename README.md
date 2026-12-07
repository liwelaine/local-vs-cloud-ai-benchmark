# Local vs. Cloud AI Benchmark

### Research question

**When does on-device AI create better business value than cloud AI for enterprise support-ticket PII redaction?**

> **Phase 1 — On-Device AI Evaluation: COMPLETE** · **Phase 2 — Cloud AI Comparative Evaluation: PENDING**
>
> Phase 1 evaluates `phi4-mini` locally on synthetic support tickets. No OpenAI
> API calls or cloud benchmark results are included. No local-versus-cloud
> superiority claim is made.

## Executive dashboard

![Phase 1 dashboard: 30 evaluations, 100% execution reliability, 30% business task success, and estimated local inference cost of $0.00157 per successful task](assets/executive-dashboard.svg)

Thirty requests completed, yet fewer than one-third met the full business
success bar. The local model preserved every labeled business-critical marker,
but left PII visible in six of the ten tickets. This is a useful portfolio
screening result—not evidence that the workflow is production-ready.

## Evaluation methodology and architecture

![Evaluation flow from synthetic support tickets through model inference and deterministic evaluation to quality, performance, economics, and business insights](assets/evaluation-framework.svg)

Ten realistic but fully synthetic tickets contain exact PII labels and
business-critical markers. Each model receives the same ticket text and system
prompt with temperature `0`, `top_p=1`, a `1,024` token output limit, and three
repetitions per ticket. Phase 1 used Ollama `phi4-mini:latest`; Phase 2 is
designed for OpenAI `gpt-4o-mini`.

The evaluator separates three questions:

1. **Did the service execute?** A valid response arrived without a request error.
2. **Did the model identify the labeled entities?** Structured redaction claims
   are matched one-to-one against ground truth.
3. **Did the output solve the business task?** PII is actually removed, no
   unsupported redaction claims are made, and every critical business marker is
   preserved.

## Phase 1 benchmark results

![Phase 1 quality metrics: PII detection precision 95.2%, detection recall 76.9%, actual PII redaction recall 61.5%, business information preservation 100%, execution reliability 100%, and business task success 30%](assets/quality-metrics.svg)

| Metric | Phase 1 result | What it means |
|---|---:|---|
| Executions | **30 / 30** | Ten tickets × three repetitions |
| Execution reliability | **100%** | No request-level failures |
| Business task success | **30% (9 / 30)** | All predeclared task criteria passed |
| PII detection precision | **95.2%** | Precision of the model's structured entity claims |
| PII detection recall | **76.9%** | Labeled entities represented in those claims |
| **PII redaction recall / completion** | **61.5%** | Labeled PII values actually absent from final text |
| Business information preserved | **100%** | All critical markers remained in all 30 outputs |
| Cold-start mean latency | **12.27 s** | First repetition per ticket after model unload |
| Warm mean latency | **8.74 s** | Remaining two repetitions per ticket |
| Mean generation throughput | **16.8 tokens/s** | Ollama-reported generation timing |
| Inference cost per successful attempt | **$0.00157 estimated** | Hardware amortization + electricity assumptions |

![Measured local inference performance: 12.27 second cold-start mean, 8.74 second warm mean, and 16.8 tokens per second generation throughput](assets/inference-performance.svg)

**Scoring clarification:** PII detection precision/recall score the model's
structured `redactions` claims. The separate **61.5% redaction recall** checks
the final text and counts a ground-truth value only when it is actually removed.
This distinction prevents a correct claim from being mistaken for a successful
mask.

## Three business insights

### 1. Technical success is not business success

![Thirty successful executions split into 21 attempts requiring review and nine business tasks that pass; technical success is not business success](assets/business-success-gap.svg)

All 30 requests returned, but 21 outputs were flagged: six tickets repeatedly
contained residual PII, and one repeatedly included an unsupported identifier
claim. The deterministic rubric passed only nine attempts. Reliability is a
service metric; task success is the outcome the business buys.

### 2. Local processing is not effective data protection

![Donut chart: 61.5% of labeled PII values were removed and 38.5% remained visible](assets/privacy-gap.svg)

The workflow kept data on-device, but **38.5% of labeled PII values remained in
the output**. Six tickets had residual PII on every repetition. Data residency
reduces one exposure path; it does not replace effective redaction, output
validation, or escalation.

### 3. Low inference cost is not low business cost

![Estimated local inference cost is $0.00157 per successful task; 70% of attempts were flagged for review, producing illustrative review-adjusted costs of $1.75, $8.75, and $17.50 per success for one-, five-, and ten-minute reviews at $45 per hour](assets/ai-economics.svg)

The local inference estimate is a fraction of a cent per successful attempt.
When the observed 70% review-flag rate is paired with an illustrative five
minutes of review at $45/hour, estimated cost rises to **$8.75 per successful
attempt**. Human-review time is hypothetical, not measured payroll; the chart
shows sensitivity rather than an invoice.

## Enterprise deployment recommendations

- **Do not deploy unattended redaction from this result.** A 61.5% redaction
  completion rate leaves too much labeled PII in output.
- **Fail closed.** Hold outputs with residual PII, invalid schema, unsupported
  claims, or missing business facts for human review.
- **Keep preservation checks in the acceptance gate.** Phase 1 preserved all
  labeled business markers; retain that requirement while improving PII recall.
- **Price the workflow, not just tokens.** Measure reviewer minutes and loaded
  labor cost in a real pilot before using the illustrative adjusted-cost figure
  for budgeting.
- **Wait for the controlled cloud comparison.** Use the exact same synthetic
  cases, prompt, scoring code, and three repetitions in Phase 2. Until then,
  local-versus-cloud quality, speed, privacy trade-offs, and cost are unknown.

## Methodology, limitations, and cost assumptions

### Scoring criteria

- **Detection precision / recall:** one-to-one matches of `redactions` claims
  to labeled PII values and categories. Category aliases are normalized;
  exact and contained entity strings can match. Unsupported claims count as
  false positives; unclaimed labels count as false negatives.
- **Redaction recall:** fraction of exact ground-truth PII values absent from
  `redacted_text`.
- **Business preservation:** fraction of exact critical values still appearing
  in output text.
- **Task success:** valid JSON schema, every labeled PII entity claimed and
  removed, no unsupported claim, and all business-critical markers preserved.
- **Human review flag:** malformed output, any residual PII, incomplete entity
  claims, unsupported claims, or missing business markers.

The manual review found the three repeated outputs identical for each ticket.
Ticket 07's email was fully masked, but the model's claim contained only the
domain fragment; the evaluator accepts contained strings, so this is a
documented scorer leniency. See the [complete manual audit](reports/local_manual_audit.md)
and [per-attempt raw data](results/raw_results.csv).

### Measured performance vs. estimated economics

Latency, token counts, throughput, execution outcome, model outputs, quality
scores, and review flags are **measured from the run**. No actual energy meter
or human review session was used.

- **Local inference cost is estimated:** defaults assume a $1,299 machine,
  48-month lifetime, 160 active hours/month, 15 W incremental draw, and
  $0.15/kWh. Sensitivity scenarios are included in the report.
- **Human-review cost is illustrative:** defaults are $45/hour and five minutes
  per flagged attempt. The report also shows one- and ten-minute scenarios.
- **Cloud cost is pending:** OpenAI list pricing is configurable at
  `$0.15 / 1M` input and `$0.60 / 1M` output tokens for `gpt-4o-mini`, from the
  [official API pricing page](https://developers.openai.com/api/docs/pricing),
  checked 2026-12-07. Rates can change; no cloud token use or cost was measured.

### Limitations

This is a small, hand-authored synthetic dataset—not a representative,
statistically powered enterprise study. Exact-string checks can miss unseen
PII, semantic business loss, and unlisted identifiers. The contained-string
matching rule may accept partial entity claims. Latency reflects one Apple M3
host, one model digest, local runtime state, and current system load. Hosted
model versions and network conditions can vary. Three identical repetitions
do not establish robustness. Review-adjusted cost depends strongly on
assumptions about review time and labor rate.

Observed Phase 1 environment: Python 3.9.6, Ollama 0.40.21,
`phi4-mini:latest` (`Q4_K_M`, 3.8B parameters), Apple M3 MacBook Air with 16 GB
RAM. The exact model digest and run metadata are stored in the raw results.

## Phase 2 roadmap: Cloud AI Comparative Evaluation

**Status: PENDING — no OpenAI API request has been made.**

1. Configure a real OpenAI key locally; never commit `.env` or paste a key into
   benchmark output.
2. Run `gpt-4o-mini` on the same ten tickets, prompt, settings, and repetitions.
3. Score outputs with the same evaluator; compare quality, preservation, cold/
   warm latency where measurable, throughput, token use, inference cost, and
   review-adjusted cost.
4. Publish a recommendation only after inspecting failed cases and reporting
   the observed results and residual uncertainty.

## Reproducibility

From the repository root, install the pinned dependencies and confirm Ollama
has the model:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama list
```

Re-run Phase 1 without overwriting published results:

```bash
python benchmark.py --providers ollama \
  --output results/phase1_rerun_raw.csv
python evaluate.py --input results/phase1_rerun_raw.csv \
  --output results/phase1_rerun_scored.csv
python analyze.py --input results/phase1_rerun_scored.csv \
  --output-dir results/phase1_rerun \
  --report-output reports/phase1_rerun.md
python scripts/generate_visuals.py
```

For Phase 2, copy `.env.example` to a local, ignored `.env`, add the key only
there, and run:

```bash
python benchmark.py --providers openai \
  --output results/openai_raw_results.csv
python evaluate.py --input results/openai_raw_results.csv \
  --output results/openai_scored_results.csv
python analyze.py \
  --input results/raw_results.csv \
  --input results/openai_scored_results.csv \
  --output-dir results/phase2_comparison \
  --report-output reports/phase2_comparison.md
```

The command writes provider-specific files and leaves Phase 1 results intact.
`OPENAI_API_KEY` is blank in `.env.example`; cloud execution is never simulated
or silently substituted.
