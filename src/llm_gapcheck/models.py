from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Run:
    # all times are in seconds from start of benchmark
    start_times: list[float]
    ttfts: list[float | None]  # None when request failed
    itls: list[list[float] | None]  # gaps between chunks after first one
    errors: list[str | None]

    @property
    def n_requests(self) -> int:
        return len(self.start_times)


@dataclass(frozen=True)
class ThresholdResult:
    threshold_s: float
    n_eligible: int = 0
    peak_overlap: int = 0
    shared_stall_s: float = 0.0
    stalled_requests: int = 0
    per_request_stall_s: dict[str, float] = field(default_factory=dict)
