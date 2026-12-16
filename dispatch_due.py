"""Dispatch Market Watch workflows that are due in the current 5-minute UTC window."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone

REPO = "jq10xi-cmd/market-watch"

# Cron targets in UTC. The orchestrator runs every 5 minutes and catches
# any slot that fell in the last 5 minutes.
JOBS = (
    {
        "name": "Refresh Market Watch",
        "file": "refresh-market-watch.yml",
        "minutes": {3, 13, 23, 33, 43, 53},
    },
    {
        "name": "Keep Market Watch Online",
        "file": "keep-market-watch-online.yml",
        "minutes": {5, 15, 25, 35, 45, 55},
    },
    {
        "name": "Refresh News",
        "file": "refresh-news.yml",
        "minutes": {18},
    },
    {
        "name": "Refresh Calendar",
        "file": "refresh-calendar.yml",
        "minutes": {17},
        "hours": {11},
    },
    {
        "name": "Refresh Bonds",
        "file": "refresh-bonds.yml",
        "minutes": {33},
        "hours": {23},
    },
    {
        "name": "Append StockWe Sectors",
        "file": "append-stockwe.yml",
        "minutes": {19},
        "hours": {4},
    },
    {
        "name": "Refresh Pre-Market",
        "file": "refresh-premarket.yml",
        "minutes": {7, 17, 27, 37, 47, 57},
        "hours": {11, 12, 13, 14},
        "weekdays": {0, 1, 2, 3, 4},
    },
)


def gh(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def slot_times(now: datetime) -> list[datetime]:
    base = now.replace(second=0, microsecond=0)
    return [base - timedelta(minutes=delta) for delta in range(5)]


def due(job: dict, now: datetime) -> datetime | None:
    for stamp in slot_times(now):
        if "weekdays" in job and stamp.weekday() not in job["weekdays"]:
            continue
        if "hours" in job and stamp.hour not in job["hours"]:
            continue
        if stamp.minute in job["minutes"]:
            return stamp
    return None


def already_started(workflow_file: str, since: datetime) -> bool:
    result = gh(
        "run",
        "list",
        "--repo",
        REPO,
        "--workflow",
        workflow_file,
        "--limit",
        "10",
        "--json",
        "status,createdAt,event",
    )
    if result.returncode != 0:
        print(f"  warn list failed for {workflow_file}: {(result.stderr or result.stdout).strip()}")
        return False
    try:
        rows = json.loads(result.stdout or "[]")
    except Exception:
        return False
    for row in rows:
        created = datetime.fromisoformat(str(row.get("createdAt", "")).replace("Z", "+00:00"))
        if created >= since and row.get("status") in {
            "queued",
            "in_progress",
            "waiting",
            "pending",
            "completed",
        }:
            return True
    return False


def busy(workflow_file: str) -> bool:
    result = gh(
        "run",
        "list",
        "--repo",
        REPO,
        "--workflow",
        workflow_file,
        "--limit",
        "5",
        "--json",
        "status",
    )
    if result.returncode != 0:
        return False
    try:
        rows = json.loads(result.stdout or "[]")
    except Exception:
        return False
    return any(row.get("status") in {"queued", "in_progress", "waiting", "pending"} for row in rows)


def dispatch(workflow_file: str) -> tuple[bool, str]:
    result = gh("workflow", "run", workflow_file, "--repo", REPO, "--ref", "main")
    if result.returncode == 0:
        return True, "dispatched"
    return False, (result.stderr or result.stdout or "dispatch failed").strip()


def main() -> int:
    force_all = "--force" in sys.argv
    now = datetime.now(timezone.utc)
    print(f"dispatch-due {now.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    started = 0
    for job in JOBS:
        stamp = now.replace(second=0, microsecond=0) if force_all else due(job, now)
        if stamp is None:
            continue
        since = stamp - timedelta(minutes=1)
        if already_started(job["file"], since):
            print(f"  skip {job['name']} · already started for {stamp.strftime('%H:%M')} UTC")
            continue
        if busy(job["file"]):
            print(f"  skip {job['name']} · a run is already active")
            continue
        ok, detail = dispatch(job["file"])
        print(f"  {'ok' if ok else 'fail'} {job['name']} · {detail}")
        if ok:
            started += 1
    print(f"dispatched {started}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
