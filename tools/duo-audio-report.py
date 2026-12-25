#!/usr/bin/env python3
"""Reduce menu-audio stderr to timings without copying paths, titles or log lines."""
import json
import re
import sys


def summarize(lines):
    values = {}
    for line in lines:
        _, tag, message = line.partition("menu-audio ")
        if not tag:
            continue
        for field, raw in re.findall(
                r"\b(accepted_ms|setup_ms|close_ms|residual_wait_ms|safe_preflight_ms|closed_by_ms)=(\d+(?:\.\d+)?)\b",
                message):
            key = field
            if field == "setup_ms":
                reason = message.split()[0]
                key = (reason if reason in ("prime", "first-cue") else "other") + "_" + field
            values.setdefault(key, []).append(float(raw))
    return {k: dict(samples=len(v), min=min(v), max=max(v), last=v[-1])
            for k, v in sorted(values.items())}


if __name__ == "__main__":
    report = summarize(sys.stdin)
    if not report:
        sys.exit("No menu-audio timing fields found")
    print(json.dumps(report, indent=2))
