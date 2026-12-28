from pathlib import Path

import pytest

from llm_gapcheck.io import load_run
from llm_gapcheck.metrics import (
    analyze,
    chunk_timeline,
    eligible_requests,
    peak_overlap,
    shared_stall_time,
    stall_intervals,
)
from llm_gapcheck.models import Run

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_eligible_requests_skips_errors_and_single_chunk():
    run = Run(
        start_times=[0.0, 0.0, 0.0, 0.0],
        ttfts=[0.1, None, 0.1, 0.1],
        itls=[[0.05, 0.05], [0.05], [], [0.2]],
        errors=[None, "timeout", None, None],
    )
    assert eligible_requests(run) == [0, 3]


def test_chunk_timeline():
    run = load_run(EXAMPLES / "aligned.json")
    times = chunk_timeline(run, 0)
    assert len(times) == 18
    assert times[0] == pytest.approx(0.1)
    assert times[15] == pytest.approx(0.85)
    assert times[16] == pytest.approx(1.10)
    assert times[-1] == pytest.approx(1.15)


def test_stall_intervals_only_counts_beyond_threshold():
    intervals = stall_intervals([0.0, 0.1, 0.2, 0.5], 0.1)
    assert len(intervals) == 1
    assert intervals[0] == pytest.approx((0.3, 0.5))
    assert stall_intervals([0.0, 0.1, 0.2], 0.1) == []


def test_peak_overlap_and_shared_stall_time():
    intervals = [(0.95, 1.10), (0.95, 1.10), (0.95, 1.10), (0.95, 1.10)]
    assert peak_overlap(intervals) == 4
    assert shared_stall_time(intervals) == pytest.approx(0.15)

    lonesome = [(0.95, 1.10), (1.25, 1.40)]
    assert peak_overlap(lonesome) == 1
    assert shared_stall_time(lonesome) == pytest.approx(0.0)
    assert shared_stall_time([]) == pytest.approx(0.0)

    touching = [(0.0, 1.0), (1.0, 2.0)]
    assert peak_overlap(touching) == 1
    assert shared_stall_time(touching) == pytest.approx(0.0)


def test_aligned_example_peak_and_shared_stall():
    run = load_run(EXAMPLES / "aligned.json")
    (result,) = analyze(run, [0.1])
    assert result.n_eligible == 4
    assert result.peak_overlap == 4
    assert result.shared_stall_s == pytest.approx(0.15)
    assert result.stalled_requests == 4


def test_staggered_example_has_no_shared_stall():
    run = load_run(EXAMPLES / "staggered.json")
    (result,) = analyze(run, [0.1])
    assert result.n_eligible == 4
    assert result.peak_overlap == 1
    assert result.shared_stall_s == pytest.approx(0.0)
    assert result.stalled_requests == 4
    assert result.per_request_stall_s["0"] == pytest.approx(0.15)


def test_high_threshold_means_no_stalls():
    run = load_run(EXAMPLES / "aligned.json")
    (result,) = analyze(run, [0.25])
    assert result.peak_overlap == 0
    assert result.shared_stall_s == pytest.approx(0.0)
    assert result.stalled_requests == 0


def test_no_eligible_requests():
    run = Run(start_times=[0.0], ttfts=[None], itls=[None], errors=["timeout"])
    (result,) = analyze(run, [0.1])
    assert result.n_eligible == 0
    assert result.peak_overlap == 0
    assert result.shared_stall_s == pytest.approx(0.0)
    assert result.per_request_stall_s == {}
