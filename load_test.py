#!/usr/bin/env python3
"""
load_test.py — Drive CPU load to trigger HPA scaling.

Usage:
    python load_test.py --url http://<INGRESS_IP> --workers 50 --duration 120

Requirements:
    pip install httpx
"""

import argparse
import asyncio
import time
import httpx
import random
import string


def random_post():
    title = "Load Test " + "".join(random.choices(string.ascii_lowercase, k=8))
    return {
        "title": title,
        "content": "Auto-generated content for load testing. " * 5,
        "author": "load-tester",
        "tags": ["test", "load", "k8s"],
        "published": True,
    }


async def worker(client: httpx.AsyncClient, base_url: str, stats: dict):
    """Single async worker: create then read posts in a tight loop."""
    while stats["running"]:
        try:
            # CREATE
            r = await client.post(f"{base_url}/api/v1/posts", json=random_post(), timeout=10)
            if r.status_code == 201:
                stats["success"] += 1
                post_id = r.json()["_id"]
                # READ back
                await client.get(f"{base_url}/api/v1/posts/{post_id}", timeout=10)
                stats["success"] += 1
            else:
                stats["errors"] += 1
        except Exception as e:
            stats["errors"] += 1


async def run_load_test(base_url: str, num_workers: int, duration: int):
    stats = {"success": 0, "errors": 0, "running": True}
    start = time.time()
    print(f"\n🚀 Starting load test → {base_url}")
    print(f"   Workers : {num_workers}")
    print(f"   Duration: {duration}s")
    print(f"\n{'─'*50}")
    print("   Watch HPA with:")
    print("   kubectl get hpa -n posts-app -w")
    print("   kubectl get pods -n posts-app -w")
    print(f"{'─'*50}\n")

    async with httpx.AsyncClient() as client:
        tasks = [asyncio.create_task(worker(client, base_url, stats)) for _ in range(num_workers)]
        while time.time() - start < duration:
            elapsed = int(time.time() - start)
            rps = stats["success"] / max(elapsed, 1)
            print(f"\r  ⏱  {elapsed:>4}s | ✅ {stats['success']:>6} ok | ❌ {stats['errors']:>4} err | {rps:>6.1f} req/s", end="", flush=True)
            await asyncio.sleep(1)

        stats["running"] = False
        for t in tasks:
            t.cancel()

    total = time.time() - start
    print(f"\n\n{'─'*50}")
    print(f"  Load test complete in {total:.1f}s")
    print(f"  Total success : {stats['success']}")
    print(f"  Total errors  : {stats['errors']}")
    print(f"  Avg RPS       : {stats['success'] / total:.1f}")
    print(f"{'─'*50}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Posts API load tester")
    parser.add_argument("--url",      default="http://localhost:8000", help="Base URL of the API")
    parser.add_argument("--workers",  type=int, default=30,           help="Number of concurrent workers")
    parser.add_argument("--duration", type=int, default=120,          help="Test duration in seconds")
    args = parser.parse_args()

    asyncio.run(run_load_test(args.url, args.workers, args.duration))
