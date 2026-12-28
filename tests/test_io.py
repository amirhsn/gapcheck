from pathlib import Path

import pytest

from llm_gapcheck.io import RunFormatError, load_run

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_load_examples():
    aligned = load_run(EXAMPLES / "aligned.json")
    assert aligned.n_requests == 4
    assert aligned.errors == [None, None, None, None]
    assert aligned.ttfts == [0.1, 0.1, 0.1, 0.1]
    assert all(len(gaps) == 17 for gaps in aligned.itls if gaps is not None)

    staggered = load_run(EXAMPLES / "staggered.json")
    assert staggered.start_times == [0.0, 0.3, 0.6, 0.9]


def test_rejects_mismatched_lengths(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"start_times": [0, 1], "ttfts": [0.1], "itls": [[0.1], [0.1]], "errors": [null, null]}')
    with pytest.raises(RunFormatError, match="ttfts"):
        load_run(bad)


def test_rejects_missing_keys(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"start_times": []}')
    with pytest.raises(RunFormatError, match="missing keys"):
        load_run(bad)


def test_rejects_negative_ttft(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"start_times": [0], "ttfts": [-0.1], "itls": [[0.1]], "errors": [null]}')
    with pytest.raises(RunFormatError, match="ttfts"):
        load_run(bad)


def test_rejects_negative_gap(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"start_times": [0], "ttfts": [0.1], "itls": [[-0.1]], "errors": [null]}')
    with pytest.raises(RunFormatError, match="itls"):
        load_run(bad)
