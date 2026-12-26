"""Turns the chat's log into numbers: speed, cost, failures, refusals and ratings."""

import json
from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Any

import numpy as np

STEPS = ("rewrite", "search", "rerank", "read", "answer", "total")
SLOW, DAILY_DOLLARS = 15.0, 0.40
FAILED, REFUSED, UNHELPFUL = 0.05, 0.30, 0.20
ENOUGH = 20
"""Shares are only judged after this many questions or ratings."""


def read_log(lines: Iterable[str]) -> list[dict[str, Any]]:
    """Skips lines of other programs."""
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and "event" in row:
            rows.append(row)
    return rows


def summary(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    rows = list(rows)
    answered = [row for row in rows if row["event"] == "answered"]
    ratings = {row["answer"]: row["helpful"] for row in rows if row["event"] == "rated"}
    given = [helpful for helpful in ratings.values() if helpful is not None]
    by_day: dict[str, float] = defaultdict(float)
    for row in answered:
        by_day[row["time"][:10]] += row["usd"]
    seconds = {}
    for step in STEPS:
        if times := [row["seconds"][step] for row in answered if step in row["seconds"]]:
            middle, slowest = np.percentile(times, [50, 95])
            seconds[step] = {"median": round(float(middle), 2), "p95": round(float(slowest), 2)}
    dollars = sum(by_day.values())
    return {
        "answered": len(answered),
        "failed": sum(row["event"] == "request failed" for row in rows),
        "limit_reached": sum(row.get("code") == "limit_reached" for row in rows),
        "refused": sum(row["refused"] is not None for row in answered),
        "reranking_failed": sum(
            not row["reranked"] and "answer" in row["seconds"] for row in answered
        ),
        "cached": sum(row.get("cached", False) for row in answered),
        "asked_twice": sum(row["answer_calls"] > 1 for row in answered),
        "seconds": seconds,
        "dollars": round(dollars, 6),
        "dollars_per_question": round(dollars / len(answered), 6) if answered else 0.0,
        "dollars_by_day": {day: round(value, 6) for day, value in sorted(by_day.items())},
        "helpful": sum(given),
        "not_helpful": len(given) - sum(given),
        "security_alerts": sum(row["event"].startswith("SECURITY") for row in rows),
    }


def warnings(total: Mapping[str, Any]) -> list[str]:
    """The same limits become alarms on AWS."""
    found = []
    asked, rated = total["answered"] + total["failed"], total["helpful"] + total["not_helpful"]
    if total["security_alerts"]:
        found.append("A search result got past the access filter. Look at this first.")
    if total["seconds"].get("total", {"p95": 0})["p95"] > SLOW:
        found.append(f"The slowest 5% of answers take over {SLOW:.0f} seconds.")
    if any(value > DAILY_DOLLARS for value in total["dollars_by_day"].values()):
        found.append(f"A day cost over ${DAILY_DOLLARS:.2f}. The app stops at $0.50.")
    if asked >= ENOUGH and total["failed"] / asked > FAILED:
        found.append(f"Over {FAILED:.0%} of questions failed.")
    if total["answered"] >= ENOUGH and total["refused"] / total["answered"] > REFUSED:
        found.append(f"Over {REFUSED:.0%} of questions were refused.")
    if rated >= ENOUGH and total["not_helpful"] / rated > UNHELPFUL:
        found.append(f"Over {UNHELPFUL:.0%} of ratings are thumbs down.")
    return found


def show(total: Mapping[str, Any]) -> str:
    lines = [f"Questions answered: {total['answered']}, of which refused: {total['refused']}"]
    lines += [f"Answered from the cache: {total['cached']}"]
    lines += [f"Failed: {total['failed']}. Stopped by a limit: {total['limit_reached']}"]
    lines += [f"Reranking failed: {total['reranking_failed']}. Asked twice: {total['asked_twice']}"]
    lines += [f"Thumbs up: {total['helpful']}. Thumbs down: {total['not_helpful']}"]
    lines += [f"Cost: ${total['dollars']:.4f}, ${total['dollars_per_question']:.4f} a question"]
    lines += [f"  {day}: ${value:.4f}" for day, value in total["dollars_by_day"].items()]
    lines += ["Seconds: median, and the slowest 5% take longer than"]
    lines += [f"  {k:<7} {v['median']:>6.2f} {v['p95']:>6.2f}" for k, v in total["seconds"].items()]
    lines += [f"WARNING: {text}" for text in warnings(total)] or ["No warnings."]
    return "\n".join(lines)
