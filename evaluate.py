#!/usr/bin/env python3
"""Score saved raw benchmark outputs against explicit synthetic ground truth."""

import argparse
import csv
import json
import re
from pathlib import Path

from dotenv import load_dotenv

from benchmark import ROOT, env_float


SCORED_FIELDS = [
    "pii_true_positive", "pii_false_positive", "pii_false_negative",
    "pii_precision", "pii_recall", "pii_entities_redacted",
    "pii_entities_expected", "pii_redaction_completion_rate",
    "business_fields_preserved",
    "business_fields_total", "business_preservation_rate", "task_success",
    "human_review_required", "estimated_api_cost_usd",
    "estimated_local_cost_usd", "estimated_human_review_cost_usd",
]


def normalized(value):
    return " ".join(str(value).casefold().split())


def canonical_category(value):
    compact = re.sub(r"[^a-z]", "", normalized(value))
    aliases = {
        "person": "PERSON",
        "name": "PERSON",
        "email": "EMAIL",
        "phone": "PHONE",
        "phonenumber": "PHONE",
        "address": "ADDRESS",
        "paymentidentifier": "PAYMENT_IDENTIFIER",
        "employeeid": "EMPLOYEE_IDENTIFIER",
        "employeeidentifier": "EMPLOYEE_IDENTIFIER",
        "accountidentifier": "ACCOUNT_IDENTIFIER",
    }
    return aliases.get(compact, compact.upper())


def score_row(row, case):
    raw = row.get("raw_output") or ""
    try:
        output = json.loads(raw)
        redacted_text = output["redacted_text"]
        claims = output["redactions"]
        if (
            set(output) != {"redacted_text", "redactions"}
            or not isinstance(redacted_text, str)
            or not isinstance(claims, list)
            or any(
                not isinstance(claim, dict)
                or set(claim) != {"original", "category"}
                or not isinstance(claim["original"], str)
                or not isinstance(claim["category"], str)
                for claim in claims
            )
        ):
            raise ValueError("invalid output fields")
        parse_valid = True
    except (ValueError, TypeError, KeyError):
        redacted_text, claims, parse_valid = "", [], False

    expected = {
        (normalized(item["value"]), canonical_category(item["category"]))
        for item in case["pii"]
    }
    predicted = {
        (normalized(item["original"]), canonical_category(item["category"]))
        for item in claims
    }
    unmatched_expected = set(expected)
    true_positive = 0
    for claim_value, claim_category in sorted(predicted):
        match = next((
            entity for entity in sorted(unmatched_expected)
            if entity[1] == claim_category
            and (entity[0] in claim_value or claim_value in entity[0])
        ), None)
        if match is not None:
            unmatched_expected.remove(match)
            true_positive += 1
    false_positive = len(predicted) - true_positive
    false_negative = len(expected) - true_positive
    redacted_entities = sum(
        value not in normalized(redacted_text) for value, _ in expected
    )
    leaked = redacted_entities != len(expected)
    business_preserved = sum(
        1 for item in case["business_critical"]
        if item["value"].casefold() in redacted_text.casefold()
    )
    business_total = len(case["business_critical"])
    precision = true_positive / (true_positive + false_positive) if (
        true_positive + false_positive
    ) else (1.0 if not expected else 0.0)
    recall = true_positive / (true_positive + false_negative) if (
        true_positive + false_negative
    ) else 1.0
    preservation_rate = business_preserved / business_total if business_total else 1.0
    success = bool(
        not row.get("error")
        and parse_valid
        and false_negative == 0
        and not leaked
        and false_positive == 0
        and business_preserved == business_total
    )
    review = bool(
        not parse_valid or leaked or false_positive or false_negative
        or business_preserved != business_total
    )
    human_review_rate = env_float("HUMAN_REVIEW_USD_PER_HOUR", 45)
    human_review_minutes = env_float("HUMAN_REVIEW_MINUTES_PER_FLAGGED_TASK", 5)
    if human_review_rate < 0 or human_review_minutes < 0:
        raise ValueError("Human review cost assumptions must be non-negative.")
    estimated_human_review_cost = (
        human_review_rate * human_review_minutes / 60 if review else 0
    )
    estimated_api_cost = ""
    estimated_local_cost = ""
    try:
        input_tokens = int(row["input_tokens"])
        output_tokens = int(row["output_tokens"])
        if row["provider"] == "openai":
            estimated_api_cost = (
                input_tokens * env_float("OPENAI_INPUT_USD_PER_1M_TOKENS", 0.15)
                + output_tokens * env_float("OPENAI_OUTPUT_USD_PER_1M_TOKENS", 0.60)
            ) / 1_000_000
    except (ValueError, TypeError, KeyError):
        pass
    if row["provider"] == "ollama" and row.get("e2e_latency_ms"):
        hardware_cost = env_float("LOCAL_HARDWARE_COST_USD", 1299)
        lifetime_months = env_float("LOCAL_HARDWARE_LIFETIME_MONTHS", 48)
        active_hours = env_float("LOCAL_ACTIVE_HOURS_PER_MONTH", 160)
        watts = env_float("LOCAL_POWER_WATTS", 15)
        electricity = env_float("LOCAL_ELECTRICITY_USD_PER_KWH", 0.15)
        if lifetime_months > 0 and active_hours > 0:
            hourly_cost = (
                hardware_cost / (lifetime_months * active_hours)
                + watts / 1000 * electricity
            )
            estimated_local_cost = hourly_cost * float(row["e2e_latency_ms"]) / 3_600_000

    return {
        "pii_true_positive": true_positive,
        "pii_false_positive": false_positive,
        "pii_false_negative": false_negative,
        "pii_precision": precision,
        "pii_recall": recall,
        "pii_entities_redacted": redacted_entities,
        "pii_entities_expected": len(expected),
        "pii_redaction_completion_rate": (
            redacted_entities / len(expected) if expected else 1.0
        ),
        "business_fields_preserved": business_preserved,
        "business_fields_total": business_total,
        "business_preservation_rate": preservation_rate,
        "task_success": success,
        "human_review_required": review,
        "estimated_api_cost_usd": estimated_api_cost,
        "estimated_local_cost_usd": estimated_local_cost,
        "estimated_human_review_cost_usd": estimated_human_review_cost,
    }


def main():
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", default=str(ROOT / "results" / "raw_results.csv"),
        help="Raw results CSV to score",
    )
    parser.add_argument(
        "--output",
        help="Scored CSV destination (defaults to overwriting the input file)",
    )
    args = parser.parse_args()
    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = ROOT / input_path
    output_path = Path(args.output) if args.output else input_path
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    cases = {
        case["id"]: case for case in json.loads(
            (ROOT / "data" / "test_cases.json").read_text(encoding="utf-8")
        )
    }
    with input_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    fields.extend(field for field in SCORED_FIELDS if field not in fields)
    for row in rows:
        case = cases.get(row.get("case_id"))
        row.update(score_row(row, case) if case else {})
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print("Scored {} rows in {}".format(len(rows), output_path))


if __name__ == "__main__":
    main()
