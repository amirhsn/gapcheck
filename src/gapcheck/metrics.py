from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import pairwise

from .models import Run, ThresholdResult


def eligible_requests(run: Run) -> list[int]:
    out: list[int] = []
    for i in range(run.n_requests):
        if run.errors[i] is not None or run.ttfts[i] is None or not run.itls[i]:
            continue
        out.append(i)
    return out


def chunk_timeline(run: Run, index: int) -> list[float]:
    t = run.start_times[index] + (run.ttfts[index] or 0.0)
    timeline = [t]
    for gap in run.itls[index] or []:
        t += gap
        timeline.append(t)
    return timeline


def stall_intervals(chunk_times: Sequence[float], threshold_s: float) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for t0, t1 in pairwise(chunk_times):
        if t1 - t0 > threshold_s:
            # only part of the gap that past the threshold
            out.append((t0 + threshold_s, t1))
    return out


def _events(intervals: Iterable[tuple[float, float]]) -> list[tuple[float, int]]:
    events: list[tuple[float, int]] = []
    for start, end in intervals:
        if end > start:
            events.append((start, 1))
            events.append((end, -1))
    # end before start on same timestamp, so touching interval not count as overlap
    events.sort(key=lambda event: (event[0], event[1]))
    return events


def peak_overlap(intervals: Iterable[tuple[float, float]]) -> int:
    active = best = 0
    for _, delta in _events(intervals):
        active += delta
        best = max(best, active)
    return best


def shared_stall_time(intervals: Iterable[tuple[float, float]], min_overlap: int = 2) -> float:
    events = _events(intervals)
    if not events:
        return 0.0
    active = 0
    shared = 0.0
    prev = events[0][0]
    for t, delta in events:
        if active >= min_overlap:
            shared += t - prev
        active += delta
        prev = t
    return shared


def analyze(run: Run, thresholds_s: Sequence[float]) -> list[ThresholdResult]:
    indices = eligible_requests(run)
    if not indices:
        return [ThresholdResult(threshold_s=t, n_eligible=0) for t in thresholds_s]

    timelines = [chunk_timeline(run, i) for i in indices]
    results: list[ThresholdResult] = []
    for threshold_s in thresholds_s:
        per_request: dict[str, float] = {}
        flat: list[tuple[float, float]] = []
        for idx, timeline in zip(indices, timelines, strict=True):
            intervals = stall_intervals(timeline, threshold_s)
            per_request[str(idx)] = sum(end - start for start, end in intervals)
            flat.extend(intervals)
        results.append(
            ThresholdResult(
                threshold_s=threshold_s,
                n_eligible=len(indices),
                peak_overlap=peak_overlap(flat),
                shared_stall_s=shared_stall_time(flat),
                stalled_requests=sum(1 for total in per_request.values() if total > 0),
                per_request_stall_s=per_request,
            )
        )
    return results
