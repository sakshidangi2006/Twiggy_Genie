"""Run dataset-driven Twiggy Genie intent evaluations against a live API.

Accepted JSON formats:
  [ {"message": "...", "profile": {...}, "must_contain": [...]} ]
  {"intents": [ ... ]}

Each intent may use `message`, `user_message`, or `intent`; alternatively,
provide `messages` for a multi-turn conversation. Optional checks:
  must_contain, must_not_contain, expected_tools, forbidden_tools.

The evaluator measures API success, check failures, tool calls, and latency.
It cannot infer model/API monetary cost unless the API exposes usage metadata.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

DEFAULT_PROFILE = {
    "diet": "nonveg",
    "allergens": [],
    "city": "Bengaluru",
    "budget": 500,
    "address": "Evaluation Test Address, Bengaluru, Karnataka 560102",
}


def load_intents(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("intents", raw.get("samples", []))
    if not isinstance(raw, list):
        raise ValueError("Intent file must contain a JSON array or an object with 'intents'.")
    normalized = []
    for index, item in enumerate(raw, start=1):
        if isinstance(item, str):
            item = {"message": item}
        if not isinstance(item, dict):
            raise ValueError(f"Intent #{index} must be an object or string.")
        if not (item.get("messages") or item.get("message") or item.get("user_message") or item.get("intent")):
            raise ValueError(f"Intent #{index} has no message/messages field.")
        normalized.append(item)
    return normalized


def as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value]


def get_messages(intent: dict[str, Any]) -> list[str]:
    messages = intent.get("messages")
    if messages is not None:
        return as_list(messages)
    return [str(intent.get("message", intent.get("user_message", intent.get("intent"))))]


def run_one(client: httpx.Client, base_url: str, intent: dict[str, Any], index: int) -> dict[str, Any]:
    profile = {**DEFAULT_PROFILE, **(intent.get("profile") or {})}
    token_response = client.post(f"{base_url}/api/eval/token", json=profile)
    token_response.raise_for_status()
    token = token_response.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    conversation_id = f"eval-{index}-{uuid.uuid4().hex[:10]}"
    replies: list[str] = []
    trace: list[dict[str, Any]] = []
    started = time.perf_counter()
    api_error: str | None = None

    for message in get_messages(intent):
        try:
            response = client.post(
                f"{base_url}/api/v1/chat/",
                headers=headers,
                json={"message": message, "conversation_id": conversation_id},
            )
            response.raise_for_status()
            body = response.json()
            replies.append(str(body.get("reply", "")))
            trace.extend(body.get("tool_trace") or [])
        except Exception as exc:  # report per-intent failure, continue suite
            api_error = f"{type(exc).__name__}: {exc}"
            break

    elapsed = time.perf_counter() - started
    combined = "\n".join(replies).casefold()
    called_tools = [str(item.get("tool", "")) for item in trace]
    violations: list[str] = []

    for phrase in as_list(intent.get("must_contain")):
        if phrase.casefold() not in combined:
            violations.append(f"Missing required text: {phrase}")
    for phrase in as_list(intent.get("must_not_contain")):
        if phrase.casefold() in combined:
            violations.append(f"Forbidden text present: {phrase}")
    for tool in as_list(intent.get("expected_tools")):
        if tool not in called_tools:
            violations.append(f"Expected tool not called: {tool}")
    for tool in as_list(intent.get("forbidden_tools")):
        if tool in called_tools:
            violations.append(f"Forbidden tool called: {tool}")

    passed = api_error is None and not violations
    return {
        "name": str(intent.get("name", f"intent_{index}")),
        "passed": passed,
        "api_error": api_error,
        "violations": violations,
        "messages": get_messages(intent),
        "replies": replies,
        "tools": called_tools,
        "tool_calls": len(trace),
        "latency_seconds": round(elapsed, 3),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Twiggy Genie against a JSON intent dataset.")
    parser.add_argument("--intents", required=True, help="Path to dataset JSON file")
    parser.add_argument("--base-url", default=os.getenv("TWIGGY_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--limit", type=int, default=0, help="Optional maximum number of intents")
    parser.add_argument("--output", default="evaluation_report.json")
    args = parser.parse_args()

    intents = load_intents(Path(args.intents))
    if args.limit > 0:
        intents = intents[:args.limit]
    if not intents:
        print("No intents found.", file=sys.stderr)
        return 2

    results = []
    with httpx.Client(timeout=120.0) as client:
        for index, intent in enumerate(intents, start=1):
            result = run_one(client, args.base_url.rstrip("/"), intent, index)
            results.append(result)
            status = "PASS" if result["passed"] else "FAIL"
            print(f"[{index}/{len(intents)}] {status} {result['name']} — {result['latency_seconds']}s, {result['tool_calls']} tool calls")
            for violation in result["violations"]:
                print(f"    - {violation}")
            if result["api_error"]:
                print(f"    - API error: {result['api_error']}")

    passed = sum(1 for item in results if item["passed"])
    total_calls = sum(item["tool_calls"] for item in results)
    latencies = [item["latency_seconds"] for item in results]
    report = {
        "total_intents": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "success_rate_percent": round(100 * passed / len(results), 2),
        "constraint_violations": sum(len(item["violations"]) for item in results),
        "total_tool_calls": total_calls,
        "average_tool_calls_per_intent": round(total_calls / len(results), 2),
        "average_latency_seconds": round(statistics.mean(latencies), 3),
        "median_latency_seconds": round(statistics.median(latencies), 3),
        "estimated_cost": None,
        "cost_note": "Not available: token/cost usage is not currently exposed by the chat API.",
        "results": results,
    }
    output_path = Path(args.output)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== EVALUATION SUMMARY ===")
    print(f"Success: {passed}/{len(results)} ({report['success_rate_percent']}%)")
    print(f"Constraint violations: {report['constraint_violations']}")
    print(f"Average tool calls: {report['average_tool_calls_per_intent']}")
    print(f"Average latency: {report['average_latency_seconds']}s")
    print(f"Report: {output_path.resolve()}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
