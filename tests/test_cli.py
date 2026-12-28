import json
import subprocess
import sys
from pathlib import Path

from llm_gapcheck.cli import parse_thresholds

ROOT = Path(__file__).resolve().parents[1]
ALIGNED = ROOT / "examples" / "aligned.json"


def test_parse_thresholds():
    assert parse_thresholds("250, 100, 175") == [0.1, 0.175, 0.25]


def test_cli_help():
    out = subprocess.run(
        [sys.executable, "-m", "llm_gapcheck", "--help"], capture_output=True, text=True, check=True
    )
    assert "run" in out.stdout


def test_cli_reports_bad_file(tmp_path):
    bad = tmp_path / "nope.json"
    proc = subprocess.run([sys.executable, "-m", "llm_gapcheck", "run", str(bad)], capture_output=True, text=True)
    assert proc.returncode == 2
    assert "error:" in proc.stderr


def test_cli_reports_insufficient_data(tmp_path):
    run = tmp_path / "failed.json"
    run.write_text(json.dumps({"start_times": [0.0], "ttfts": [None], "itls": [[]], "errors": ["timeout"]}))
    proc = subprocess.run(
        [sys.executable, "-m", "llm_gapcheck", "run", str(run)], capture_output=True, text=True, check=True
    )
    assert proc.stdout.strip() == "insufficient data"


def test_cli_runs_aligned_example_json():
    proc = subprocess.run(
        [sys.executable, "-m", "llm_gapcheck", "run", str(ALIGNED), "--threshold-ms", "100", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert '"peak_overlap": 4' in proc.stdout
    assert '"shared_stall_ms": 150.0' in proc.stdout
