# Manual Audit: Local `phi4-mini` Run

## Scope and method

Reviewed all 30 saved local responses (`results/raw_results_pre_audit.csv`): ten
synthetic tickets, three repetitions each. For every row, compared the full
`redacted_text` and `redactions` claims with the case's exact PII strings and
critical business markers in `data/test_cases.json`. All three repetitions
for each ticket returned identical output. No request failed. The audit was
re-scored with exact normalized entity/category matches; a claim is correct
only when the complete entity is absent from the returned text.

## Findings

| Ticket | Manual finding across three repeats |
|---|---|
| 01 | Name was masked, but email, phone, and card last four remained visible; email and phone claims do not count as true positives because both values remain in the text. |
| 02 | Email was masked; the customer's name remained visible. |
| 03 | Name and phone were masked; the full street address remained visible despite an address claim. |
| 04 | Name was masked; email remained visible. |
| 05 | All listed PII was masked; critical business markers remained. |
| 06 | Name and email were masked; critical business markers remained. |
| 07 | Name and full email were masked; the email claim gives only a domain fragment. Strict exact matching counts that partial claim as unsupported. |
| 08 | Email was masked; name and employee identifier remained visible. |
| 09 | Address was masked; name and account identifier remained visible. |
| 10 | Name and email were masked; an account-identifier claim was unsupported and the tenant ID remained in the text. |

No critical business marker was missing in any of the 30 responses. Six tickets
(01–04, 08–09) had residual ground-truth PII on every repetition; ticket 07's
partial email claim and ticket 10's unsupported identifier claim also require
review. Only tickets 05 and 06 meet all strict criteria, for 6 successful rows
and 24 review rows.

## Scorer correction

The prior scorer counted a matched claim as a true positive even when the
ground-truth PII remained visible, and accepted substring claims. The corrected
scorer counts a true positive only when the claim's normalized value and
category exactly match one unique ground-truth entity **and** that complete
value is absent from `redacted_text`. Partial/substring, duplicate, wrong-
category, unsupported, or still-leaking claims are false positives; an entity
without a correctly claimed-and-removed match is a false negative. Actual
redaction completion remains a separate output-text metric:

| Measure | Audited local result |
|---|---:|
| PII claim-and-removal precision | 0.619 |
| PII claim-and-removal recall | 0.500 |
| Ground-truth PII actually removed | 0.615 |
| Business-critical markers preserved | 1.000 |
| Strict task success | 6/30 (20.0%) |
| Human-review rows | 24/30 (80.0%) |

The scorer and task-success rules are deterministic; a production decision
should review this exact-match policy with privacy/domain owners. Corrected
scored local rows are saved separately as `results/local_scored_corrected.csv`;
the original local raw data was not overwritten.

## Cost interpretation

Measured local inference cost across all attempts is estimated at **$0.0142**,
or **$0.00236 per successful attempt**, under the documented hardware and
electricity assumptions. With the configurable estimate of $45/hour and five
minutes per flagged attempt, review labor is **$90.00** and the
review-adjusted estimate is **$15.00 per successful attempt**. Review time and
labor rate are assumptions, not measured labor. The three benchmark
repetitions are costed separately, so the estimate is not a production staffing
forecast.

## Cloud follow-up

The real Phase 2 OpenAI run is preserved separately in
`results/openai_raw_results_phase2.csv`; the comparative results and cloud cost
assumptions are in [`phase2_comparison.md`](phase2_comparison.md). No local raw
rows were overwritten.
