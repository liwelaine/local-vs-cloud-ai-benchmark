#!/usr/bin/env python3
"""Collect raw, reproducible model responses for synthetic support tickets."""

import argparse
import csv
import json
import os
import platform
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent
CASES_PATH = ROOT / "data" / "test_cases.json"
SYSTEM_PROMPT = (
    "You redact direct personal identifiers from customer-support tickets. "
    "Replace each personal identifier in the ticket with [REDACTED]. Preserve "
    "all business-relevant facts, identifiers, dates, amounts, product names, "
    "and issue details exactly. Return only a JSON object with exactly these "
    "keys: redacted_text (string) and redactions (array of objects with "
    "original (string) and category (string)). Use exactly these category "
    "labels: PERSON, EMAIL, PHONE, ADDRESS, PAYMENT_IDENTIFIER, "
    "EMPLOYEE_IDENTIFIER, ACCOUNT_IDENTIFIER. Include one redactions item "
    "for each removed identifier. Do not invent identifiers or alter other text."
)
BASE_FIELDS = [
    "run_id", "timestamp_utc", "provider", "model", "case_id", "repeat",
    "python_version", "host_platform", "host_architecture", "ollama_version",
    "model_digest", "model_quantization", "model_parameter_size",
    "temperature", "top_p", "max_output_tokens", "cold_start",
    "e2e_latency_ms", "server_latency_ms", "model_load_ms", "input_tokens",
    "output_tokens", "generation_tokens_per_second", "output_json_valid",
    "raw_output", "error",
]


def env_float(name, default):
    value = os.getenv(name)
    return float(value) if value else default


def post_json(url, payload, headers=None, timeout=180):
    response = requests.post(url, json=payload, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.json()


def get_ollama_metadata(base_url, model, timeout):
    root = base_url.rstrip("/")
    version_response = requests.get(root + "/api/version", timeout=timeout)
    version_response.raise_for_status()
    tags_response = requests.get(root + "/api/tags", timeout=timeout)
    tags_response.raise_for_status()
    models = tags_response.json().get("models", [])
    details = next((item for item in models if item.get("name") == model), None)
    if details is None:
        raise RuntimeError("Ollama model {!r} is not available.".format(model))
    model_details = details.get("details", {})
    return {
        "ollama_version": version_response.json().get("version", ""),
        "model_digest": details.get("digest", ""),
        "model_quantization": model_details.get("quantization_level", ""),
        "model_parameter_size": model_details.get("parameter_size", ""),
    }


def call_ollama(case, model, base_url, timeout, cold_start):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": case["text"]},
        ],
        "stream": False,
        "format": "json",
        "keep_alive": "30m",
        "options": {"temperature": 0, "top_p": 1, "num_predict": 1024},
    }
    started = time.monotonic()
    result = post_json(
        base_url.rstrip("/") + "/api/chat", payload, timeout=timeout
    )
    elapsed = (time.monotonic() - started) * 1000
    message = result.get("message", {})
    output = message.get("content", "")
    output_tokens = result.get("eval_count")
    eval_duration = result.get("eval_duration")
    throughput = (
        output_tokens / (eval_duration / 1e9)
        if output_tokens and eval_duration
        else None
    )
    return {
        "output": output,
        "e2e_latency_ms": elapsed,
        "server_latency_ms": result.get("total_duration", 0) / 1e6,
        "model_load_ms": result.get("load_duration", 0) / 1e6,
        "input_tokens": result.get("prompt_eval_count"),
        "output_tokens": output_tokens,
        "generation_tokens_per_second": throughput,
    }


def call_openai(case, model, api_key, timeout):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": case["text"]},
        ],
        "temperature": 0,
        "top_p": 1,
        "max_tokens": 1024,
        "response_format": {"type": "json_object"},
    }
    started = time.monotonic()
    result = post_json(
        "https://api.openai.com/v1/chat/completions",
        payload,
        headers={"Authorization": "Bearer " + api_key},
        timeout=timeout,
    )
    elapsed = (time.monotonic() - started) * 1000
    usage = result.get("usage", {})
    output_tokens = usage.get("completion_tokens")
    return {
        "output": result["choices"][0]["message"]["content"],
        "e2e_latency_ms": elapsed,
        "server_latency_ms": None,
        "model_load_ms": None,
        "input_tokens": usage.get("prompt_tokens"),
        "output_tokens": output_tokens,
        "generation_tokens_per_second": (
            output_tokens / (elapsed / 1000) if output_tokens else None
        ),
    }


def write_record(writer, handle, record):
    writer.writerow(record)
    handle.flush()


def main():
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Run one local case once")
    parser.add_argument(
        "--providers", default="ollama,openai",
        help="Comma-separated providers to run (ollama,openai)",
    )
    parser.add_argument(
        "--output", help="CSV output path; defaults to smoke.csv or raw_results.csv"
    )
    args = parser.parse_args()
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    repeats = 1 if args.smoke else 3
    if args.smoke:
        cases = cases[:1]
        providers = ["ollama"]
    else:
        providers = [item.strip() for item in args.providers.split(",") if item.strip()]
    invalid = set(providers) - {"ollama", "openai"}
    if invalid:
        parser.error("Unsupported provider(s): " + ", ".join(sorted(invalid)))
    output_path = Path(args.output) if args.output else ROOT / "results" / (
        "smoke.csv" if args.smoke else "raw_results.csv"
    )
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)

    timeout = int(env_float("REQUEST_TIMEOUT_SECONDS", 180))
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "phi4-mini:latest")
    openai_key = os.getenv("OPENAI_API_KEY")
    openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if "openai" in providers and not openai_key:
        print("OPENAI_API_KEY is not configured; skipping OpenAI and running available providers.")
        providers.remove("openai")
    if not providers:
        parser.error("No providers available to run.")

    runtime_metadata = {
        "python_version": platform.python_version(),
        "host_platform": platform.platform(),
        "host_architecture": platform.machine(),
        "ollama_version": "",
        "model_digest": "",
        "model_quantization": "",
        "model_parameter_size": "",
    }
    if "ollama" in providers:
        runtime_metadata.update(
            get_ollama_metadata(ollama_url, ollama_model, timeout)
        )

    run_id = str(uuid.uuid4())
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=BASE_FIELDS)
        writer.writeheader()
        handle.flush()
        total = len(providers) * len(cases) * repeats
        completed = 0
        for provider in providers:
            model = ollama_model if provider == "ollama" else openai_model
            for case in cases:
                for repeat in range(1, repeats + 1):
                    cold_start = repeat == 1 if provider == "ollama" else None
                    if cold_start:
                        # Measure one cold request per ticket, then two warm repeats.
                        post_json(
                            ollama_url.rstrip("/") + "/api/generate",
                            {
                                "model": ollama_model,
                                "prompt": "",
                                "stream": False,
                                "keep_alive": 0,
                            },
                            timeout=timeout,
                        )
                    record = {
                        "run_id": run_id,
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "provider": provider,
                        "model": model,
                        "case_id": case["id"],
                        "repeat": repeat,
                        **runtime_metadata,
                        "temperature": 0,
                        "top_p": 1,
                        "max_output_tokens": 1024,
                        "cold_start": cold_start,
                        "e2e_latency_ms": None,
                        "server_latency_ms": None,
                        "model_load_ms": None,
                        "input_tokens": None,
                        "output_tokens": None,
                        "generation_tokens_per_second": None,
                        "output_json_valid": False,
                        "raw_output": "",
                        "error": "",
                    }
                    try:
                        result = (
                            call_ollama(case, model, ollama_url, timeout, cold_start)
                            if provider == "ollama"
                            else call_openai(case, model, openai_key, timeout)
                        )
                        record.update({
                            "e2e_latency_ms": result["e2e_latency_ms"],
                            "server_latency_ms": result["server_latency_ms"],
                            "model_load_ms": result["model_load_ms"],
                            "input_tokens": result["input_tokens"],
                            "output_tokens": result["output_tokens"],
                            "generation_tokens_per_second":
                                result["generation_tokens_per_second"],
                            "raw_output": result["output"],
                        })
                        try:
                            json.loads(result["output"])
                            record["output_json_valid"] = True
                        except (TypeError, ValueError):
                            pass
                    except (requests.RequestException, KeyError, ValueError) as error:
                        record["error"] = "{}: {}".format(type(error).__name__, error)
                    write_record(writer, handle, record)
                    completed += 1
                    print(
                        "[{}/{}] {} {} {} repeat {}: {}".format(
                            completed, total, provider, model, case["id"], repeat,
                            "ok" if not record["error"] else "failed",
                        ),
                        flush=True,
                    )
    print("Raw results written to {}".format(output_path))
    if args.smoke:
        print("Smoke test complete; this sample is not included in the full benchmark.")


if __name__ == "__main__":
    main()
