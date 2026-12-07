# Manual Audit: Local `phi4-mini` Run

## Scope and method

Reviewed all 30 saved local responses (`results/raw_results.csv`): ten
synthetic tickets, three repetitions each. For every row, compared the full
`redacted_text` and `redactions` claims with the case's exact PII strings and
critical business markers in `data/test_cases.json`. All three repetitions
for each ticket returned identical output. No request failed.

## Findings

| Ticket | Manual finding across three repeats |
|---|---|
| 01 | Name was masked, but email, phone, and card last four remained visible; the claims list names the email and phone despite both remaining in the text. |
| 02 | Email was masked; the customer's name remained visible. |
| 03 | Name and phone were masked; the full street address remained visible. |
| 04 | Name was masked; email remained visible. |
| 05 | All listed PII was masked; critical business markers remained. |
| 06 | Name and email were masked; critical business markers remained. |
| 07 | Name and email were masked; the email claim gives only the domain fragment, not the complete address. |
| 08 | Email was masked; name and employee identifier remained visible. |
| 09 | Address was masked; name and account identifier remained visible. |
| 10 | Name and email were masked; an account-identifier claim was unsupported and the tenant ID remained in the text. |

No critical business marker was missing in any of the 30 responses. Six tickets
(01–04, 08–09) had residual ground-truth PII on every repetition; ticket 10
had an unsupported claim on every repetition. These 21 rows require review,
while the remaining nine rows (tickets 05–07) meet the strict success criteria.

## Scorer correction

The original aggregate mixed actual removal from `redacted_text` with
redaction-claim false positives. For example, ticket 01 received precision
1.000 despite claims for an email and phone that were both still visible. The
audited copy now reports one-to-one claim detection precision/recall separately
from actual redaction completion:

| Measure | Audited local result |
|---|---:|
| PII detection precision | 0.952 |
| PII detection recall | 0.769 |
| Ground-truth PII actually removed | 0.615 |
| Business-critical markers preserved | 1.000 |
| Strict task success | 9/30 (30.0%) |

The email claim on ticket 07 is a partial-domain string accepted as a contained
match to the full ground-truth email; that leniency is called out rather than
treated as exact-span evidence. The final output did mask the complete email.
The scorer and task-success rules remain deterministic; a production decision
should review this matching policy with privacy/domain owners.

## Cost interpretation

Measured local inference cost across all attempts is approximately **$0.0142**,
or **$0.00157 per successful attempt**, under the documented hardware and
electricity assumptions. With the configurable estimate of $45/hour and five
minutes per flagged attempt, review labor is **$78.75** and the
review-adjusted estimate is **$8.75 per successful attempt**. Review time and
labor rate are assumptions, not measured labor. The three benchmark
repetitions are costed separately, so the estimate is not a production staffing
forecast.

## Cloud status

No OpenAI request was made: neither the benchmark process environment nor this
worktree's ignored `.env` contained a configured `OPENAI_API_KEY`. Cloud
comparison is pending configuration; no cloud metric or outcome is inferred.
