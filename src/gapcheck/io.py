from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .models import Run

REQUIRED_KEYS = ("start_times", "ttfts", "itls", "errors")


class RunFormatError(ValueError):
    pass


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def load_run(path: str | Path) -> Run:
    path = Path(path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise RunFormatError(f"file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RunFormatError(f"{path}: invalid JSON: {exc}") from exc

    if not isinstance(raw, dict):
        raise RunFormatError("top-level JSON must be an object with keys " + ", ".join(REQUIRED_KEYS))

    missing = [k for k in REQUIRED_KEYS if k not in raw]
    if missing:
        raise RunFormatError("missing keys: " + ", ".join(missing))

    for key in REQUIRED_KEYS:
        if not isinstance(raw[key], list):
            raise RunFormatError(f"{key} must be a list")

    n = len(raw["start_times"])
    for key in REQUIRED_KEYS:
        if len(raw[key]) != n:
            raise RunFormatError(f"{key} has {len(raw[key])} entries, start_times has {n}")

    start_times: list[float] = []
    ttfts: list[float | None] = []
    itls: list[list[float] | None] = []
    errors: list[str | None] = []
    for i in range(n):
        st = raw["start_times"][i]
        if not _is_number(st) or st < 0:
            raise RunFormatError(f"start_times[{i}] must be a non-negative number")

        start_times.append(float(st))

        t = raw["ttfts"][i]
        if t is not None and (not _is_number(t) or t < 0):
            raise RunFormatError(f"ttfts[{i}] must be null or a non-negative number")

        ttfts.append(None if t is None else float(t))

        gaps = raw["itls"][i]
        if gaps is not None:
            if not isinstance(gaps, list) or any((not _is_number(g) or g < 0) for g in gaps):
                raise RunFormatError(f"itls[{i}] must be null or a list of non-negative numbers")

            gaps = [float(g) for g in gaps]

        itls.append(gaps)

        err = raw["errors"][i]
        if err is not None and not isinstance(err, str):
            raise RunFormatError(f"errors[{i}] must be null or a string")

        errors.append(err or None)

    return Run(start_times=start_times, ttfts=ttfts, itls=itls, errors=errors)
