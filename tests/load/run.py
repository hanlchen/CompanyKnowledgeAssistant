"""Asks questions from more and more users at once. Usage: run.py <file with a token>"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np

SECONDS = 8
headers = {"Authorization": f"Bearer {Path(sys.argv[1]).read_text()}"}
client = httpx.Client(
    base_url="http://localhost:18000",
    headers=headers,
    timeout=70,
    limits=httpx.Limits(max_connections=200),
)


def user(number: int) -> list[tuple[int, float]]:
    """Asks again as soon as the answer is there, which real people don't."""
    end, done = time.monotonic() + SECONDS, []
    while time.monotonic() < end:
        start = time.monotonic()
        status = client.post("/chat", json={"question": f"Why {number} {start}?"}).status_code
        done.append((status, time.monotonic() - start))
    return done


print("at once | questions a minute | median s | slowest 5% s | errors")
failed = 0
for users in (1, 10, 20, 30, 45, 60):
    start = time.monotonic()
    with ThreadPoolExecutor(users) as pool:
        results = [row for rows in pool.map(user, range(users)) for row in rows]
    minutes = (time.monotonic() - start) / 60
    failed += sum(status != 200 for status, _ in results)
    middle, slow = np.percentile([seconds for _, seconds in results], [50, 95])
    errors = sum(status != 200 for status, _ in results)
    print(f"{users:7} | {len(results) / minutes:18.0f} | {middle:8.2f} | {slow:12.2f} | {errors}")
sys.exit(failed > 0)
