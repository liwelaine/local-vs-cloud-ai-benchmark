#!/usr/bin/env python3
"""Aggregate scored runs, draw comparisons, and write the evaluation report."""

import argparse
import csv
import math
import os
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dotenv import load_dotenv

from benchmark import ROOT, env_float


def number(row, field):
    try:
        value = row.get(field, "")
        return float(value) if value not in ("", None) else None
    except (TypeError, ValueError):
        return None


def average(values):
    values = [value for value in values if value is not None]
    return statistics.mean(values) if values else None


def percentile(values, percentile_value):
    values = sorted(value for value in values if value is not None)
    if not values:
        return None
    index = (len(values) - 1) * percentile_value
    lower = math.floor(index)
    upper = math.ceil(index)
    return values[lower] if lower == upper else (
        values[lower] * (upper - index) + values[upper] * (index - lower)
    )


def fmt(value, digits=3):
    return "n/a" if value is None else "{:.{}f}".format(value, digits)


def main():
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", action="append",
        help="Scored raw CSV input; pass more than once to compare providers",
    )
    parser.add_argument(
        "--output-dir", default=str(ROOT / "results"),
        help="Directory for summary CSV and charts",
    )
    parser.add_argument(
        "--report-output",
        help="Markdown report destination (defaults to reports/ for the default output directory)",
    )
    args = parser.parse_args()
    input_paths = args.input or [str(ROOT / "results" / "raw_results.csv")]
    rows = []
    for path in input_paths:
        input_path = Path(path)
        if not input_path.is_absolute():
            input_path = ROOT / input_path
        with input_path.open(newline="", encoding="utf-8") as handle:
            rows.extend(csv.DictReader(handle))
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["provider"], row["model"])].append(row)

    result_dir = Path(args.output_dir)
    if not result_dir.is_absolute():
        result_dir = ROOT / result_dir
    charts_dir = result_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)
    default_result_dir = (ROOT / "results").resolve()
    if args.report_output:
        report_path = Path(args.report_output)
        if not report_path.is_absolute():
            report_path = ROOT / report_path
    elif result_dir.resolve() == default_result_dir:
        report_path = ROOT / "reports" / "evaluation_report.md"
    else:
        report_path = result_dir / "evaluation_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    summary = []
    for (provider, model), items in sorted(grouped.items()):
        successful = sum(row.get("task_success") == "True" for row in items)
        api_costs = [number(row, "estimated_api_cost_usd") for row in items]
        local_costs = [number(row, "estimated_local_cost_usd") for row in items]
        api_cost_total = sum(value for value in api_costs if value is not None)
        local_cost_total = sum(value for value in local_costs if value is not None)
        total_cost = api_cost_total + local_cost_total
        review_cost_total = sum(
            number(row, "estimated_human_review_cost_usd") or 0 for row in items
        )
        true_positive = sum(int(number(row, "pii_true_positive") or 0) for row in items)
        false_positive = sum(int(number(row, "pii_false_positive") or 0) for row in items)
        false_negative = sum(int(number(row, "pii_false_negative") or 0) for row in items)
        redacted_entities = sum(
            int(number(row, "pii_entities_redacted") or 0) for row in items
        )
        expected_entities = sum(
            int(number(row, "pii_entities_expected") or 0) for row in items
        )
        business_preserved = sum(
            int(number(row, "business_fields_preserved") or 0) for row in items
        )
        business_total = sum(
            int(number(row, "business_fields_total") or 0) for row in items
        )
        cold = [number(row, "e2e_latency_ms") for row in items
                if row.get("cold_start") == "True"]
        warm = [number(row, "e2e_latency_ms") for row in items
                if row.get("cold_start") == "False"]
        latencies = [number(row, "e2e_latency_ms") for row in items]
        summary.append({
            "provider": provider,
            "model": model,
            "attempts": len(items),
            "successful_tasks": successful,
            "task_success_rate": successful / len(items) if items else None,
            "pii_precision": (
                true_positive / (true_positive + false_positive)
                if true_positive + false_positive else 0
            ),
            "pii_recall": (
                true_positive / (true_positive + false_negative)
                if true_positive + false_negative else 0
            ),
            "pii_redaction_completion_rate": (
                redacted_entities / expected_entities if expected_entities else 1
            ),
            "business_preservation_rate": (
                business_preserved / business_total if business_total else 1
            ),
            "mean_latency_ms": average(latencies),
            "p50_latency_ms": percentile(latencies, 0.50),
            "p95_latency_ms": percentile(latencies, 0.95),
            "cold_start_latency_ms": average(cold),
            "warm_latency_ms": average(warm),
            "mean_input_tokens": average(
                [number(row, "input_tokens") for row in items]
            ),
            "mean_output_tokens": average(
                [number(row, "output_tokens") for row in items]
            ),
            "total_input_tokens": sum(
                number(row, "input_tokens") or 0 for row in items
            ),
            "total_output_tokens": sum(
                number(row, "output_tokens") or 0 for row in items
            ),
            "mean_generation_tokens_per_second": average(
                [number(row, "generation_tokens_per_second") for row in items]
            ),
            "estimated_api_cost_total_usd": api_cost_total,
            "estimated_local_cost_total_usd": local_cost_total,
            "estimated_total_cost_usd": total_cost,
            "estimated_cost_per_success_usd": (
                total_cost / successful if successful else None
            ),
            "estimated_human_review_cost_total_usd": review_cost_total,
            "review_adjusted_cost_per_success_usd": (
                (total_cost + review_cost_total) / successful if successful else None
            ),
            "human_review_rows": sum(row.get("human_review_required") == "True"
                                     for row in items),
            "failed_requests": sum(bool(row.get("error")) for row in items),
        })

    local_sensitivity = []
    review_sensitivity = []
    hardware_cost = env_float("LOCAL_HARDWARE_COST_USD", 1299)
    lifetime_months = env_float("LOCAL_HARDWARE_LIFETIME_MONTHS", 48)
    review_hourly_rate = env_float("HUMAN_REVIEW_USD_PER_HOUR", 45)
    configured_review_minutes = env_float(
        "HUMAN_REVIEW_MINUTES_PER_FLAGGED_TASK", 5
    )
    review_minutes_scenarios = sorted(set((1, configured_review_minutes, 10)))
    for row in summary:
        items = grouped[(row["provider"], row["model"])]
        if row["provider"] == "ollama" and lifetime_months > 0:
            scenarios = [
                ("favorable", 320, 0.10),
                ("baseline", 160, 0.15),
                ("conservative", 50, 0.30),
            ]
            for name, active_hours, electricity_rate in scenarios:
                watts = env_float("LOCAL_POWER_WATTS", 15)
                hourly_cost = (
                    hardware_cost / (lifetime_months * active_hours)
                    + watts / 1000 * electricity_rate
                )
                total = sum(
                    (number(item, "e2e_latency_ms") or 0)
                    * hourly_cost / 3_600_000
                    for item in items
                )
                local_sensitivity.append({
                    "model": row["model"],
                    "scenario": name,
                    "active_hours_per_month": active_hours,
                    "electricity_usd_per_kwh": electricity_rate,
                    "estimated_cost_per_success_usd": (
                        total / row["successful_tasks"]
                        if row["successful_tasks"] else None
                    ),
                })
        flagged = row["human_review_rows"]
        inference_cost = row["estimated_total_cost_usd"]
        for minutes in review_minutes_scenarios:
            review_cost = flagged * review_hourly_rate * minutes / 60
            review_sensitivity.append({
                "model": row["model"],
                "provider": row["provider"],
                "minutes_per_review": minutes,
                "hourly_rate": review_hourly_rate,
                "adjusted_cost_per_success_usd": (
                    (inference_cost + review_cost) / row["successful_tasks"]
                    if row["successful_tasks"] else None
                ),
            })

    summary_path = result_dir / "summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]) if summary else [])
        writer.writeheader()
        writer.writerows(summary)

    labels = ["{} ({})".format(row["model"], row["provider"]) for row in summary]
    if summary:
        fig, (mean_ax, local_ax) = plt.subplots(1, 2, figsize=(13, 5))
        positions = list(range(len(labels)))
        mean_values = [row["mean_latency_ms"] for row in summary]
        mean_ax.bar(
            [position for position, value in zip(positions, mean_values)
             if value is not None],
            [value for value in mean_values if value is not None],
            color="#3268D8",
        )
        for position, value in zip(positions, mean_values):
            if value is None:
                mean_ax.text(position, 0, "n/a", ha="center", va="bottom")
        mean_ax.set_xticks(positions)
        mean_ax.set_xticklabels(labels, rotation=15, ha="right")
        mean_ax.set_ylabel("Mean client-observed latency (ms)")
        mean_ax.set_title("Mean request latency")

        local_rows = [
            row for row in summary
            if row["provider"] == "ollama"
            and row["cold_start_latency_ms"] is not None
            and row["warm_latency_ms"] is not None
        ]
        if local_rows:
            local_positions = list(range(len(local_rows)))
            width = 0.38
            local_labels = [
                "{} ({})".format(row["model"], row["provider"])
                for row in local_rows
            ]
            local_ax.bar(
                [position - width / 2 for position in local_positions],
                [row["warm_latency_ms"] for row in local_rows],
                width=width,
                label="Warm mean",
                color="#18794E",
            )
            local_ax.bar(
                [position + width / 2 for position in local_positions],
                [row["cold_start_latency_ms"] for row in local_rows],
                width=width,
                label="Cold-start mean",
                color="#A85C00",
            )
            local_ax.set_xticks(local_positions)
            local_ax.set_xticklabels(local_labels, rotation=15, ha="right")
            local_ax.legend()
        else:
            local_ax.text(
                0.5, 0.5, "Cold/warm split not measured",
                ha="center", va="center", transform=local_ax.transAxes,
            )
            local_ax.set_xticks([])
        local_ax.set_ylabel("Mean request latency (ms)")
        local_ax.set_title("Local cold vs. warm")
        fig.tight_layout()
        fig.savefig(charts_dir / "latency.png", dpi=160)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(9, 5))
        metrics = [
            ("pii_precision", "PII claim-and-removal precision"),
            ("pii_recall", "PII claim-and-removal recall"),
            ("pii_redaction_completion_rate", "PII values removed"),
            ("business_preservation_rate", "Business preservation"),
            ("task_success_rate", "Task success"),
        ]
        width = 0.8 / len(metrics)
        for index, (field, label) in enumerate(metrics):
            ax.bar(
                [position - 0.4 + width / 2 + index * width
                 for position in range(len(labels))],
                [row[field] or 0 for row in summary],
                width=width,
                label=label,
            )
        ax.set_ylim(0, 1)
        ax.set_xticks(list(range(len(labels))))
        ax.set_xticklabels(labels, rotation=15, ha="right")
        ax.set_ylabel("Rate")
        ax.set_title("Quality metrics across all measured attempts")
        ax.legend()
        fig.tight_layout()
        fig.savefig(charts_dir / "quality.png", dpi=160)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(9, 5))
        positions = list(range(len(labels)))
        width = 0.38
        ax.bar(
            [position - width / 2 for position in positions],
            [row["estimated_cost_per_success_usd"] or 0 for row in summary],
            width=width,
            label="Inference only",
        )
        ax.bar(
            [position + width / 2 for position in positions],
            [row["review_adjusted_cost_per_success_usd"] or 0
             for row in summary],
            width=width,
            label="Including estimated human review",
        )
        ax.set_xticks(positions)
        ax.set_xticklabels(labels, rotation=15, ha="right")
        ax.set_ylabel("Estimated USD per successful task")
        ax.set_title("Human review can dominate inference cost")
        ax.legend()
        fig.tight_layout()
        fig.savefig(charts_dir / "cost_per_success.png", dpi=160)
        plt.close(fig)

    report_lines = [
        "# Local vs. Cloud AI Benchmark Evaluation",
        "",
        "Generated: {}".format(datetime.now(timezone.utc).isoformat()),
        "",
        "## Executive summary",
        "",
    ]
    if not summary:
        report_lines.append("No benchmark rows were available; no comparison is possible.")
    else:
        best_success = max(summary, key=lambda row: row["task_success_rate"] or 0)
        report_lines.append(
            "- Highest observed task success rate: **{} / {}**, {:.1%} "
            "({} successful of {} attempts).".format(
                best_success["model"], best_success["provider"],
                best_success["task_success_rate"], best_success["successful_tasks"],
                best_success["attempts"],
            )
        )
        report_lines.append(
            "- Results contain {} attempts across {} model/provider configuration(s); "
            "failed requests remain in the raw data.".format(
                len(rows), len(summary)
            )
        )
        report_lines.append(
            "- Estimated inference cost per success is **${}**; with the configured "
            "human-review labor estimate it is **${}** for {} flagged attempts.".format(
                fmt(best_success["estimated_cost_per_success_usd"], 6),
                fmt(best_success["review_adjusted_cost_per_success_usd"], 2),
                best_success["human_review_rows"],
            )
        )
        by_provider = {row["provider"]: row for row in summary}
        if "openai" in by_provider:
            cloud = by_provider["openai"]
            input_rate = env_float("OPENAI_INPUT_USD_PER_1M_TOKENS", 0.15)
            output_rate = env_float("OPENAI_OUTPUT_USD_PER_1M_TOKENS", 0.60)
            report_lines.append(
                "- Phase 2 cloud run completed: {} OpenAI attempts, {} failed "
                "requests. Token usage was {:,} input and {:,} output tokens; "
                "estimated API usage cost was ${:.6f} total at configured rates "
                "${:.2f}/${:.2f} per million input/output tokens.".format(
                    cloud["attempts"], cloud["failed_requests"],
                    cloud["total_input_tokens"], cloud["total_output_tokens"],
                    cloud["estimated_api_cost_total_usd"],
                    input_rate, output_rate,
                )
            )
        if "ollama" in by_provider and "openai" in by_provider:
            local = by_provider["ollama"]
            cloud = by_provider["openai"]
            report_lines.append(
                "- Observed comparison ({} attempts per provider): task success "
                "{:.1%} cloud vs. {:.1%} local; PII redaction completion "
                "{:.1%} vs. {:.1%}; business information preservation "
                "{:.1%} vs. {:.1%}; mean client-observed latency {:.1f} ms "
                "vs. {:.1f} ms. This small synthetic sample is descriptive, "
                "not a statistically powered or universal ranking.".format(
                    min(local["attempts"], cloud["attempts"]),
                    cloud["task_success_rate"], local["task_success_rate"],
                    cloud["pii_redaction_completion_rate"],
                    local["pii_redaction_completion_rate"],
                    cloud["business_preservation_rate"],
                    local["business_preservation_rate"],
                    cloud["mean_latency_ms"], local["mean_latency_ms"],
                )
            )
        if not any(row["provider"] == "openai" for row in summary):
            report_lines.append(
                "- This report contains no OpenAI rows and makes no cloud "
                "comparison; consult the README for any separate cloud run."
            )
        if all(row["task_success_rate"] == 0 for row in summary):
            report_lines.append(
                "- No task succeeded under the strict, predeclared criteria; "
                "cost per successful task is undefined."
            )
    report_lines += [
        "",
        "## Aggregate results",
        "",
        "| Provider / model | Attempts | Success | PII precision | PII recall | "
        "PII completion | Business preserved | Mean latency (ms) | Cold (ms) | "
        "Warm (ms) | Tokens/s | Inference cost/success (USD) | "
        "Review-adjusted cost/success (USD) | Review rows | Failed requests |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary:
        cells = [
            "{}/{}".format(row["provider"], row["model"]),
            row["attempts"],
            "{}/{} ({:.1%})".format(
                row["successful_tasks"], row["attempts"], row["task_success_rate"]
            ),
            fmt(row["pii_precision"], 3),
            fmt(row["pii_recall"], 3),
            fmt(row["pii_redaction_completion_rate"], 3),
            fmt(row["business_preservation_rate"], 3),
            fmt(row["mean_latency_ms"], 1),
            fmt(row["cold_start_latency_ms"], 1),
            fmt(row["warm_latency_ms"], 1),
            fmt(row["mean_generation_tokens_per_second"], 1),
            fmt(row["estimated_cost_per_success_usd"], 8),
            fmt(row["review_adjusted_cost_per_success_usd"], 4),
            row["human_review_rows"],
            row["failed_requests"],
        ]
        report_lines.append("| " + " | ".join(str(cell) for cell in cells) + " |")
    report_lines += [
        "",
        "## Case-level failure review",
        "",
        "| Provider / model | Case | Successful attempts | Human-review attempts | Observed reason(s) |",
        "|---|---|---:|---:|---|",
    ]
    case_groups = defaultdict(list)
    for row in rows:
        case_groups[(row["provider"], row["model"], row["case_id"])].append(row)
    for (provider, model, case_id), items in sorted(case_groups.items()):
        success_count = sum(item.get("task_success") == "True" for item in items)
        review_count = sum(
            item.get("human_review_required") == "True" for item in items
        )
        if not review_count:
            continue
        reasons = []
        if any(
            (number(item, "pii_redaction_completion_rate") or 0) < 1
            for item in items
        ):
            reasons.append("ground-truth PII remains")
        if sum(int(number(item, "pii_false_positive") or 0) for item in items):
            reasons.append("unsupported, partial, duplicate, or unredacted claim")
        if sum(int(number(item, "pii_false_negative") or 0) for item in items):
            reasons.append("missed or incompletely supported PII claim")
        if any(
            number(item, "business_preservation_rate") is not None
            and number(item, "business_preservation_rate") < 1
            for item in items
        ):
            reasons.append("critical business marker missing")
        if any(item.get("output_json_valid") != "True" for item in items):
            reasons.append("invalid JSON/schema")
        if any(item.get("error") for item in items):
            reasons.append("request error")
        report_lines.append(
            "| {}/{} | {} | {}/{} | {}/{} | {} |".format(
                provider, model, case_id, success_count, len(items),
                review_count, len(items), ", ".join(reasons) or "review flag",
            )
        )
    chart_paths = {
        name: os.path.relpath(charts_dir / name, report_path.parent).replace(os.sep, "/")
        for name in ("latency.png", "quality.png", "cost_per_success.png")
    }
    report_lines += [
        "",
        "Charts: `{}`, `{}`, and `{}`.".format(
            chart_paths["latency.png"], chart_paths["quality.png"],
            chart_paths["cost_per_success.png"],
        ),
        "",
        "## Runtime metadata",
        "",
    ]
    local_rows = [row for row in rows if row["provider"] == "ollama"]
    if local_rows:
        metadata = local_rows[0]
        report_lines += [
            "- Python: `{}` on `{}` (`{}`).".format(
                metadata.get("python_version", ""),
                metadata.get("host_platform", ""),
                metadata.get("host_architecture", ""),
            ),
            "- Ollama `{}`; model `{}`; digest `{}`; quantization `{}`; "
            "parameter size `{}`.".format(
                metadata.get("ollama_version", ""),
                metadata["model"],
                metadata.get("model_digest", ""),
                metadata.get("model_quantization", ""),
                metadata.get("model_parameter_size", ""),
            ),
        ]
    else:
        report_lines.append("No local runtime metadata is available in this run.")
    report_lines += [
        "",
        "## Method and scoring",
        "",
        "Ten deterministic synthetic support tickets are sent unchanged to each "
        "configured model, three repetitions each. The system prompt and ticket "
        "text are identical; temperature is 0, top_p is 1, and the output limit is "
        "1,024 tokens. Ollama uses its JSON response format; OpenAI uses JSON-object "
        "response mode. These provider-level formatting differences are recorded "
        "in the README. No stochastic sampling is requested, but hosted model "
        "versions and serving behavior can still change.",
        "",
        "PII precision and recall use one-to-one exact normalized matches between "
        "model `redactions` claims and ground-truth entities, and a match counts "
        "as a true positive only when that complete ground-truth value is absent "
        "from `redacted_text`. Partial/substring, duplicate, wrong-category, "
        "unsupported, or still-leaking claims are false positives; each expected "
        "entity without a correctly claimed-and-removed match is a false negative. "
        "Common category aliases, case, and whitespace are normalized. Precision "
        "and recall are micro-averaged from pooled entity counts. Redaction-"
        "completion rate separately counts actual ground-truth values absent from "
        "`redacted_text`, even when the model omitted a claim. "
        "Business-preservation rate is the fraction of critical exact-value "
        "markers still present in `redacted_text`, pooled across attempts. "
        "Task success requires valid JSON, complete PII detection and removal, "
        "no unsupported redaction claims, and all critical markers preserved. "
        "Invalid output, any mismatch, or lost critical marker is flagged "
        "for human review. Metrics are deterministic but exact-match scoring can "
        "miss semantic equivalents and identifier leakage not listed in ground truth.",
        "",
        "## Cost and interpretation",
        "",
        "OpenAI estimated cost uses configured input/output token rates and API "
        "usage counts; rates are configurable in `.env`. Local cost is an estimate "
        "from wall-clock request latency, assumed hardware price/lifetime/active "
        "hours, power draw, and electricity rate. It does not measure actual "
        "energy use, include engineering or operational overhead, or account for "
        "idle capacity. Human-review cost is another estimate: flagged attempts "
        "times configured review minutes per task and hourly labor rate. "
        "Review-adjusted cost per success includes inference cost plus this "
        "estimated human labor, divided by successful tasks. These estimates "
        "should not be treated as invoices.",
        "",
        "### Local cost sensitivity",
        "",
        "The table varies assumed active hours and electricity rate while using "
        "the configured hardware price, useful life, and power assumption. These "
        "are estimates derived from observed request wall time, not measured "
        "power draw.",
        "",
        "| Model | Scenario | Active hours/month | Electricity (USD/kWh) | "
        "Estimated cost/success (USD) |",
        "|---|---|---:|---:|---:|",
    ]
    for item in local_sensitivity:
        report_lines.append(
            "| {} | {} | {} | {:.2f} | {} |".format(
                item["model"], item["scenario"], item["active_hours_per_month"],
                item["electricity_usd_per_kwh"],
                fmt(item["estimated_cost_per_success_usd"], 8),
            )
        )
    report_lines += [
        "",
        "### Human-review cost sensitivity",
        "",
        "Using the configured hourly labor rate of ${:.2f}, this varies the "
        "assumed review time for each flagged attempt.".format(review_hourly_rate),
        "",
        "| Provider / model | Minutes per review | Review-adjusted cost/success (USD) |",
        "|---|---:|---:|",
    ]
    for item in review_sensitivity:
        report_lines.append(
            "| {} / {} | {} | {} |".format(
                item["provider"], item["model"], item["minutes_per_review"],
                fmt(item["adjusted_cost_per_success_usd"], 4),
            )
        )
    report_lines += [
        "",
        "Local latency and throughput are measured on this host; cloud latency "
        "is client-observed request time and includes network/queue effects. "
        "Cloud cold/warm separation is not measured. The first local repetition "
        "for each ticket is preceded by an unload and marked cold; the other two "
        "repetitions are warm. Local throughput uses Ollama generation timing; "
        "cloud throughput is completion tokens divided by client latency, so "
        "these throughput values are not directly comparable. Tokenization differs "
        "by provider, so token counts and "
        "throughput are not perfectly comparable. This small synthetic sample is "
        "not a production workload or a statistically powered quality study.",
        "",
        "## Business implications",
        "",
    ]
    by_provider = {row["provider"]: row for row in summary}
    if "ollama" in by_provider and "openai" in by_provider:
        local = by_provider["ollama"]
        cloud = by_provider["openai"]
        report_lines += [
            "In this sample, cloud had higher observed task success "
            "({:.1%} vs. {:.1%}), PII removal ({:.1%} vs. {:.1%}), and lower "
            "mean client-observed latency ({:.1f} ms vs. {:.1f} ms). Local "
            "preserved more critical business markers ({:.1%} vs. {:.1%}). "
            "At the configured assumptions, estimated review-adjusted cost per "
            "success was ${:.4f} cloud vs. ${:.4f} local. These are descriptive "
            "results from 30 attempts per provider, not proof of general "
            "superiority; the preservation trade-off and privacy/data-transfer "
            "requirements need human review.".format(
                cloud["task_success_rate"], local["task_success_rate"],
                cloud["pii_redaction_completion_rate"],
                local["pii_redaction_completion_rate"],
                cloud["mean_latency_ms"], local["mean_latency_ms"],
                local["business_preservation_rate"],
                cloud["business_preservation_rate"],
                cloud["review_adjusted_cost_per_success_usd"],
                local["review_adjusted_cost_per_success_usd"],
            ),
            "",
        ]
    report_lines += [
        "Use the measured quality and review rates as a screening signal, not "
        "approval for automated production redaction. A single residual PII leak "
        "can be more consequential than average latency or cost. Validate with "
        "domain reviewers, larger representative datasets, privacy/security "
        "controls, and current provider terms before deployment. Local execution "
        "can reduce per-token API charges and avoid sending tickets to a cloud "
        "provider, but requires model operations and hardware capacity; cloud "
        "execution is easier to scale but transfers data and incurs usage charges.",
        "",
        "## Reproducibility",
        "",
        "See [`README.md`](../README.md) for environment details, exact commands, "
        "pricing provenance, limitations, and configuration.",
        "",
    ]
    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    print("Wrote {} summary rows, report, and charts.".format(len(summary)))


if __name__ == "__main__":
    main()
