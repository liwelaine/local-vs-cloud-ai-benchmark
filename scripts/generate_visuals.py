#!/usr/bin/env python3
"""Generate portfolio SVGs from the scored Phase 1 summary CSV."""

import argparse
import csv
import html
import math
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = ROOT / "results" / "summary.csv"
ASSET_DIR = ROOT / "assets"
NAVY = "#14243B"
BLUE = "#3268D8"
BLUE_LIGHT = "#EAF1FF"
GREEN = "#18794E"
GREEN_LIGHT = "#EAF6EF"
AMBER = "#A85C00"
AMBER_LIGHT = "#FFF3DF"
RED = "#B54745"
RED_LIGHT = "#FCEDEC"
INK = "#26374D"
MUTED = "#65758B"
LINE = "#DCE4EF"
TRACK = "#E8EDF4"
WHITE = "#FFFFFF"
BG = "#F7F9FC"
FONT = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"


def text(x, y, value, size=20, color=INK, weight=400, anchor="start"):
    return (
        '<text x="{}" y="{}" font-family="{}" font-size="{}" '
        'font-weight="{}" fill="{}" text-anchor="{}">{}</text>'.format(
            x, y, FONT, size, weight, color, anchor, html.escape(str(value))
        )
    )


def rect(x, y, width, height, fill=WHITE, stroke=LINE, radius=18):
    return (
        '<rect x="{}" y="{}" width="{}" height="{}" rx="{}" '
        'fill="{}" stroke="{}" stroke-width="1"/>'
    ).format(x, y, width, height, radius, fill, stroke)


def line(x1, y1, x2, y2, color=LINE, width=2):
    return '<path d="M{} {} L{} {}" fill="none" stroke="{}" stroke-width="{}"/>'.format(
        x1, y1, x2, y2, color, width
    )


def svg_start(width, height, title, description):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" '
        'viewBox="0 0 {} {}" role="img" aria-labelledby="title desc">'.format(
            width, height, width, height
        ),
        "<title id=\"title\">{}</title>".format(html.escape(title)),
        "<desc id=\"desc\">{}</desc>".format(html.escape(description)),
        rect(0, 0, width, height, BG, BG, 0),
    ]


def save(name, parts):
    parts.append("</svg>")
    (ASSET_DIR / name).write_text("\n".join(parts), encoding="utf-8")


def money(value, places=5):
    return "${:,.{}f}".format(value, places)


def donut_path(cx, cy, radius, start_angle, end_angle):
    start = math.radians(start_angle)
    end = math.radians(end_angle)
    x1, y1 = cx + radius * math.cos(start), cy + radius * math.sin(start)
    x2, y2 = cx + radius * math.cos(end), cy + radius * math.sin(end)
    large = 1 if end_angle - start_angle > 180 else 0
    return "M {} {} A {} {} 0 {} 1 {} {} L {} {} Z".format(
        x1, y1, radius, radius, large, x2, y2, cx, cy
    )


def read_metrics(summary_path):
    summary_path = Path(summary_path)
    if not summary_path.is_absolute():
        summary_path = ROOT / summary_path
    with summary_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    row = next((item for item in rows if item.get("provider") == "ollama"), None)
    if row is None:
        raise ValueError("No Ollama Phase 1 row in summary: {}".format(summary_path))
    metrics = {}
    for key, value in row.items():
        if value in ("", None):
            continue
        try:
            metrics[key] = float(value)
        except ValueError:
            continue
    metrics["attempts"] = int(metrics["attempts"])
    metrics["successful_tasks"] = int(metrics["successful_tasks"])
    metrics["failed_requests"] = int(metrics["failed_requests"])
    metrics["human_review_rows"] = int(metrics["human_review_rows"])
    metrics["execution_reliability"] = (
        (metrics["attempts"] - metrics["failed_requests"]) / metrics["attempts"]
    )
    metrics["review_rate"] = metrics["human_review_rows"] / metrics["attempts"]
    return metrics


def executive_dashboard(m):
    p = svg_start(
        1440, 780, "Phase 1 executive dashboard",
        "Thirty local model evaluations, 100 percent request reliability, "
        "30 percent task success, and estimated local inference cost."
    )
    p += [
        text(76, 80, "LOCAL VS. CLOUD AI", 18, BLUE, 700),
        text(76, 132, "Phase 1 | On-device evaluation", 38, NAVY, 700),
        text(76, 174, "phi4-mini on Apple M3 · Synthetic support tickets · Cloud phase pending",
             19, MUTED),
        rect(1160, 64, 206, 44, GREEN_LIGHT, GREEN_LIGHT, 22),
        text(1263, 92, "PHASE 1 COMPLETE", 14, GREEN, 700, "middle"),
    ]
    cards = [
        ("Evaluations", str(m["attempts"]), "10 tickets × 3 repetitions", BLUE, BLUE_LIGHT),
        ("Execution reliability", "{:.0%}".format(m["execution_reliability"]),
         "{} / {} requests completed".format(
             m["attempts"] - m["failed_requests"], m["attempts"]
         ), GREEN, GREEN_LIGHT),
        ("Business task success", "{:.0%}".format(m["task_success_rate"]),
         "{} / {} met every success criterion".format(
             m["successful_tasks"], m["attempts"]
         ), AMBER, AMBER_LIGHT),
        ("Inference cost / success", money(m["estimated_cost_per_success_usd"], 5),
         "Estimated from hardware + electricity assumptions", BLUE, BLUE_LIGHT),
    ]
    positions = [(76, 230), (720, 230), (76, 456), (720, 456)]
    for (label, value, note, color, tint), (x, y) in zip(cards, positions):
        p += [
            rect(x, y, 620, 190),
            rect(x + 24, y + 26, 7, 138, color, color, 3),
            text(x + 54, y + 58, label, 19, MUTED, 600),
            text(x + 54, y + 120, value, 44, color, 700),
            text(x + 54, y + 158, note, 16, MUTED),
        ]
    p += [
        line(76, 690, 1364, 690),
        text(76, 728, "Measured: execution, task success, latency, throughput, and review flags.",
             16, INK, 500),
        text(76, 755, "Estimated: local inference cost. Human-review dollars are illustrative; no cloud calls were made.",
             16, MUTED),
    ]
    save("executive-dashboard.svg", p)


def framework():
    p = svg_start(
        1440, 410, "AI evaluation framework",
        "A five-stage pipeline from synthetic support tickets to business insights."
    )
    p += [
        text(72, 72, "A controlled evaluation pipeline", 30, NAVY, 700),
        text(72, 108, "Same synthetic inputs and task prompt; quality, speed, and cost are assessed separately.",
             17, MUTED),
    ]
    nodes = [
        ("01", "Synthetic", "support tickets", BLUE, BLUE_LIGHT),
        ("02", "Model", "inference", BLUE, BLUE_LIGHT),
        ("03", "Evaluation", "framework", NAVY, "#EDF1F7"),
        ("04", "Quality · speed", "· economics", GREEN, GREEN_LIGHT),
        ("05", "Business", "insights", AMBER, AMBER_LIGHT),
    ]
    xs = [72, 354, 636, 918, 1200]
    for index, ((number, title, subtitle, color, tint), x) in enumerate(zip(nodes, xs)):
        p += [
            rect(x, 174, 218, 150, tint, tint, 18),
            text(x + 22, 208, number, 13, color, 700),
            text(x + 22, 254, title, 21, NAVY, 700),
            text(x + 22, 286, subtitle, 16, MUTED, 500),
        ]
        if index < len(nodes) - 1:
            p += [
                line(x + 220, 249, x + 267, 249, BLUE, 3),
                '<path d="M{} 242 L{} 249 L{} 256" fill="none" '
                'stroke="{}" stroke-width="3"/>'.format(x + 258, x + 267, x + 258, BLUE),
            ]
    p += [
        text(72, 372, "Inputs and criteria are versioned; outputs retain per-attempt raw text, usage, timing, and scores.",
             15, MUTED),
    ]
    save("evaluation-framework.svg", p)


def quality_metrics(m):
    p = svg_start(
        1440, 780, "Phase 1 quality metrics",
        "Precision and recall for redaction claims, actual PII removal, "
        "business information preservation, execution reliability, and task success."
    )
    p += [
        text(76, 72, "Quality is more than a successful API call", 30, NAVY, 700),
        text(76, 108,         "A PII claim counts only when the exact labeled value is actually removed.",
             17, MUTED),
    ]
    entries = [
        ("PII claim-and-removal precision", m["pii_precision"], BLUE, "Exact claims whose values were removed"),
        ("PII claim-and-removal recall", m["pii_recall"], BLUE, "Expected values correctly claimed and removed"),
        ("PII redaction recall", m["pii_redaction_completion_rate"], AMBER, "Ground-truth values actually removed"),
        ("Business information preserved", m["business_preservation_rate"], GREEN, "Critical markers retained"),
        ("Execution reliability", m["execution_reliability"], GREEN, "Requests returning a response"),
        ("Business task success", m["task_success_rate"], AMBER, "All strict criteria satisfied"),
    ]
    xbar, barmax = 520, 690
    y = 194
    for label, value, color, note in entries:
        p += [
            text(82, y + 8, label, 19, NAVY, 650),
            text(82, y + 34, note, 14, MUTED),
            rect(xbar, y - 10, barmax, 32, TRACK, TRACK, 10),
            rect(xbar, y - 10, barmax * value, 32, color, color, 10),
            text(xbar + barmax + 24, y + 14, "{:.1%}".format(value), 22, color, 700),
        ]
        y += 86
    p += [
        text(82, 730, "Precision/recall score the model's structured detection claims; redaction recall checks the output text itself.",
             15, MUTED),
    ]
    save("quality-metrics.svg", p)


def performance(m):
    p = svg_start(
        1440, 650, "Local model inference performance",
        "Measured cold and warm end-to-end latency and local generation throughput."
    )
    p += [
        text(76, 72, "Local inference performance", 30, NAVY, 700),
        text(76, 108, "Measured on one Apple M3 host; cold = first repetition per ticket after unload.",
             17, MUTED),
        rect(76, 150, 880, 430),
        text(112, 198, "End-to-end latency", 20, NAVY, 700),
        text(112, 230, "Mean seconds per request", 15, MUTED),
        line(200, 520, 850, 520, LINE, 2),
    ]
    max_value = max(m["cold_start_latency_ms"], m["warm_latency_ms"])
    chart_height = 230
    bar_specs = [
        ("Cold start", m["cold_start_latency_ms"] / 1000, BLUE, 350),
        ("Warm inference", m["warm_latency_ms"] / 1000, GREEN, 640),
    ]
    for label, value, color, x in bar_specs:
        height = chart_height * value / max_value
        y = 520 - height
        p += [
            rect(x, y, 128, height, color, color, 12),
            text(x + 64, y - 18, "{:.2f}s".format(value), 22, color, 700, "middle"),
            text(x + 64, 556, label, 16, INK, 600, "middle"),
        ]
    p += [
        rect(994, 150, 370, 430, BLUE_LIGHT, BLUE_LIGHT),
        text(1032, 198, "Generation throughput", 18, MUTED, 600),
        text(1032, 278, "{:.1f}".format(m["mean_generation_tokens_per_second"]),
             52, BLUE, 700),
        text(1032, 318, "tokens / second", 18, NAVY, 600),
        line(1032, 352, 1326, 352, "#CBD8EE", 2),
        text(1032, 396, "10 cold observations", 17, NAVY, 600),
        text(1032, 427, "20 warm observations", 17, NAVY, 600),
        text(1032, 485, "Network not included", 15, MUTED),
        text(76, 620, "Local request timing is measured; throughput is based on Ollama's generation timing.",
             15, MUTED),
    ]
    save("inference-performance.svg", p)


def success_gap(m):
    p = svg_start(
        1440, 560, "Business success gap",
        "Thirty completed executions split into nine successful tasks and "
        "twenty-one requiring human review."
    )
    p += [
        text(76, 72, "A completed request is not a completed business task", 30, NAVY, 700),
        text(76, 108, "All requests returned; strict quality and preservation criteria decide task success.",
             17, MUTED),
        rect(76, 226, 290, 170, BLUE_LIGHT, BLUE_LIGHT),
        text(221, 280, "30", 46, BLUE, 700, "middle"),
        text(221, 320, "completed executions", 18, NAVY, 600, "middle"),
        text(221, 354, "100% execution reliability", 15, MUTED, 500, "middle"),
        line(366, 310, 544, 310, NAVY, 3),
        line(544, 310, 635, 207, NAVY, 3),
        line(544, 310, 635, 418, NAVY, 3),
        rect(635, 142, 428, 144, AMBER_LIGHT, AMBER_LIGHT),
        text(672, 192, "21", 38, AMBER, 700),
        text(750, 187, "require human review", 21, NAVY, 700),
        text(672, 230, "{:.0%} of attempts · PII, claim, or business-check exception".format(
            m["human_review_rows"] / m["attempts"] if m["attempts"] else 0
        ), 16, MUTED),
        rect(635, 346, 428, 144, GREEN_LIGHT, GREEN_LIGHT),
        text(672, 396, "9", 38, GREEN, 700),
        text(750, 391, "business tasks pass", 21, NAVY, 700),
        text(672, 434, "30% meet every predeclared criterion", 16, MUTED),
        rect(1102, 223, 262, 196, NAVY, NAVY),
        text(1233, 280, "TECHNICAL", 14, "#B8D0FF", 700, "middle"),
        text(1233, 318, "success", 24, WHITE, 700, "middle"),
        text(1233, 354, "≠", 32, "#F6C36A", 700, "middle"),
        text(1233, 393, "business success", 20, WHITE, 700, "middle"),
        text(76, 530, "A response is operationally available but not automatically safe or usable.",
             15, MUTED),
    ]
    save("business-success-gap.svg", p)


def privacy_gap(m):
    removed = m["pii_redaction_completion_rate"]
    missed = 1 - removed
    p = svg_start(
        1440, 620, "PII privacy gap",
        "The local model removed 61.5 percent of labeled PII values and left "
        "38.5 percent visible."
    )
    p += [
        text(76, 72, "Local processing does not guarantee effective redaction", 30, NAVY, 700),
        text(76, 108, "Phase 1 measured the output text against exact synthetic PII labels.",
             17, MUTED),
    ]
    cx, cy, r, stroke = 390, 350, 150, 52
    p += [
        '<circle cx="{}" cy="{}" r="{}" fill="none" stroke="{}" stroke-width="{}"/>'.format(
            cx, cy, r, TRACK, stroke
        ),
    ]
    start = -90
    sweep = 360 * removed
    p += [
        '<path d="{}" fill="{}"/>'.format(
            donut_path(cx, cy, r, start, start + sweep), GREEN
        ),
        '<circle cx="{}" cy="{}" r="{}" fill="{}"/>'.format(
            cx, cy, r - stroke - 4, WHITE
        ),
        text(cx, cy - 3, "{:.1%}".format(removed), 42, GREEN, 700, "middle"),
        text(cx, cy + 30, "PII removed", 16, MUTED, 600, "middle"),
        rect(708, 196, 590, 140, GREEN_LIGHT, GREEN_LIGHT),
        text(752, 252, "{:.1%}".format(removed), 38, GREEN, 700),
        text(900, 245, "successfully redacted", 21, NAVY, 700),
        text(752, 290, "Ground-truth PII values absent from output text", 16, MUTED),
        rect(708, 364, 590, 140, RED_LIGHT, RED_LIGHT),
        text(752, 420, "{:.1%}".format(missed), 38, RED, 700),
        text(900, 413, "remained visible", 21, NAVY, 700),
        text(752, 458, "Residual PII requires review before downstream use", 16, MUTED),
        text(76, 574, "38.5% of labeled values remained in text across repeated attempts; six tickets had repeated leaks.",
             15, MUTED),
    ]
    save("privacy-gap.svg", p)


def economics(m):
    hourly = float(os.getenv("HUMAN_REVIEW_USD_PER_HOUR", "45"))
    review_rate = m["review_rate"]
    attempts = m["attempts"]
    successes = m["successful_tasks"]
    inference_total = m["estimated_total_cost_usd"]
    inference_success = m["estimated_cost_per_success_usd"]
    p = svg_start(
        1440, 760, "Inference and human review economics",
        "Estimated local inference cost is 0.00157 dollars per successful task. "
        "At a measured 70 percent review flag rate, illustrative labor scenarios "
        "produce higher adjusted cost estimates."
    )
    p += [
        text(76, 72, "Inference is cheap; exception handling can dominate", 30, NAVY, 700),
        text(76, 108, "Measured review flags are paired with illustrative labor assumptions—not observed payroll.",
             17, MUTED),
        rect(76, 156, 380, 242, BLUE_LIGHT, BLUE_LIGHT),
        text(112, 204, "ESTIMATED INFERENCE", 13, BLUE, 700),
        text(112, 260, money(inference_success, 5), 38, BLUE, 700),
        text(112, 297, "per successful task", 17, NAVY, 600),
        text(112, 354, "Estimated benchmark total: {}".format(money(inference_total, 5)),
             15, MUTED),
        rect(76, 424, 380, 208, AMBER_LIGHT, AMBER_LIGHT),
        text(112, 472, "MEASURED REVIEW FLAG RATE", 13, AMBER, 700),
        text(112, 530, "{:.0%}".format(review_rate), 42, AMBER, 700),
        text(112, 570, "{} of {} attempts flagged".format(
            m["human_review_rows"], attempts
        ), 16, NAVY, 600),
        text(520, 176, "Illustrative review-adjusted cost per successful task",
             22, NAVY, 700),
        text(520, 212, "Assumption: ${:.0f}/hour · {} successful attempts · "
             "{} review flags".format(hourly, successes, m["human_review_rows"]),
             16, MUTED),
    ]
    y = 282
    for minutes in (1, 5, 10):
        review_cost = m["human_review_rows"] * hourly * minutes / 60
        adjusted = (inference_total + review_cost) / successes if successes else 0
        p += [
            rect(520, y - 32, 800, 82, WHITE, LINE, 14),
            text(550, y + 1, "{} min per review".format(minutes), 18, NAVY, 600),
            text(830, y + 1, "review labor {}".format(money(review_cost, 2)),
                 16, MUTED),
            text(1278, y + 1, money(adjusted, 2), 22, AMBER, 700, "end"),
        ]
        y += 104
    p += [
        line(520, 622, 1320, 622, LINE, 2),
        text(520, 660, "Inference dollars are modeled from time, hardware, and power. "
             "Review dollars are hypothetical labor scenarios.", 15, MUTED),
        text(520, 688, "Neither is an observed invoice; Phase 2 API pricing is pending.",
             15, MUTED),
        rect(76, 674, 380, 54, NAVY, NAVY, 14),
        text(266, 708, "LOW INFERENCE COST ≠ LOW BUSINESS COST", 13, WHITE, 700, "middle"),
    ]
    save("ai-economics.svg", p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--summary", default=str(SUMMARY_PATH),
        help="Summary CSV containing the Phase 1 Ollama metrics",
    )
    args = parser.parse_args()
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    metrics = read_metrics(args.summary)
    executive_dashboard(metrics)
    framework()
    quality_metrics(metrics)
    performance(metrics)
    success_gap(metrics)
    privacy_gap(metrics)
    economics(metrics)
    print("Generated 7 SVGs from {}".format(args.summary))


if __name__ == "__main__":
    main()
