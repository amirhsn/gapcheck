from __future__ import annotations

import json
from typing import Any

from .models import Run, ThresholdResult


def format_table(results: list[ThresholdResult], run: Run) -> str:
    eligible = results[0].n_eligible if results else 0
    lines = [
        f"requests: {run.n_requests} total, {eligible} eligible",
        "",
        "threshold_ms   peak_overlap   shared_stall_ms   stalled_requests",
        "-------------  ------------   ---------------   ----------------",
    ]
    for r in results:
        lines.append(
            f"{r.threshold_s * 1000:>13.1f}  {r.peak_overlap:>12d}"
            f"   {r.shared_stall_s * 1000:>15.1f}   {r.stalled_requests:>16d}"
        )
    return "\n".join(lines)


def to_json(results: list[ThresholdResult], run: Run) -> str:
    payload: dict[str, Any] = {
        "run": {"n_requests": run.n_requests, "n_eligible": results[0].n_eligible if results else 0},
        "thresholds": [
            {
                "threshold_ms": round(r.threshold_s * 1000, 3),
                "n_eligible": r.n_eligible,
                "peak_overlap": r.peak_overlap,
                "shared_stall_ms": round(r.shared_stall_s * 1000, 3),
                "shared_stall_s": r.shared_stall_s,
                "stalled_requests": r.stalled_requests,
                "per_request_stall_ms": {k: round(v * 1000, 3) for k, v in r.per_request_stall_s.items()},
            }
            for r in results
        ],
    }
    return json.dumps(payload, indent=2)
