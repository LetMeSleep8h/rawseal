"""Tests for the opt-in low-volume check in ``verify``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from rawseal import verify_volume
from rawseal.cli import main as cli_main

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write(manifest_dir: Path, day: str, lines: dict[str, int]) -> dict:
    manifest_dir.mkdir(parents=True, exist_ok=True)
    man = {"day": day, "stats": {name: {"lines": n} for name, n in lines.items()}}
    (manifest_dir / f"{day}.json").write_text(json.dumps(man))
    return man


def test_thin_day_is_flagged_against_the_recent_median(tmp_path: Path) -> None:
    for day, n in (("2026-01-01", 1000), ("2026-01-02", 1100), ("2026-01-03", 900)):
        _write(tmp_path, day, {"trades": n, "book": 500})
    thin = _write(tmp_path, "2026-01-04", {"trades": 300, "book": 480})
    probs = verify_volume(tmp_path, "2026-01-04", thin, min_ratio=0.5)
    assert len(probs) == 1
    assert "stream trades has 300 lines" in probs[0]
    assert "median 1000" in probs[0]


def test_missing_stream_counts_as_zero_and_normal_day_passes(tmp_path: Path) -> None:
    _write(tmp_path, "2026-01-01", {"trades": 1000, "book": 500})
    normal = _write(tmp_path, "2026-01-02", {"trades": 950, "book": 510})
    assert verify_volume(tmp_path, "2026-01-02", normal, min_ratio=0.5) == []
    gone = _write(tmp_path, "2026-01-03", {"trades": 990})
    probs = verify_volume(tmp_path, "2026-01-03", gone, min_ratio=0.5)
    assert probs and "stream book has 0 lines" in probs[0]


def test_baseline_uses_only_earlier_days_and_first_day_has_none(tmp_path: Path) -> None:
    first = _write(tmp_path, "2026-01-01", {"trades": 10})
    _write(tmp_path, "2026-01-02", {"trades": 1000})
    assert verify_volume(tmp_path, "2026-01-01", first, min_ratio=0.9) == []
    # Only the last baseline_days earlier manifests count.
    for day, n in (("2026-01-03", 1000), ("2026-01-04", 10)):
        _write(tmp_path, day, {"trades": n})
    today = _write(tmp_path, "2026-01-05", {"trades": 10})
    assert verify_volume(tmp_path, "2026-01-05", today, min_ratio=0.5, baseline_days=1) == []
    assert verify_volume(tmp_path, "2026-01-05", today, min_ratio=0.5, baseline_days=3) != []


def test_bad_arguments_are_rejected(tmp_path: Path) -> None:
    man = _write(tmp_path, "2026-01-01", {"trades": 1})
    with pytest.raises(ValueError):
        verify_volume(tmp_path, "2026-01-01", man, min_ratio=0)
    with pytest.raises(ValueError):
        verify_volume(tmp_path, "2026-01-01", man, min_ratio=0.5, baseline_days=0)
    assert cli_main(["verify", "--store", str(tmp_path), "--min-volume-ratio", "1.5"]) == 2
    assert cli_main(["verify", "--store", str(tmp_path), "--min-volume-ratio", "0.5", "--chain-only"]) == 2
    assert cli_main(["verify", "--store", str(tmp_path), "--baseline-days", "0"]) == 2


def test_cli_verify_accepts_the_flag_on_a_real_store(tmp_path: Path) -> None:
    import subprocess

    store = tmp_path / "store"
    rec = subprocess.run(
        [sys.executable, "examples/record_feed.py", "--store", str(store)],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    assert rec.returncode == 0, rec.stderr
    assert cli_main(["seal", "--store", str(store), "--level", "3", "--window-log", "20"]) == 0
    assert cli_main(["manifest", "--store", str(store), "--day", "2026-01-15"]) == 0
    # A single day has no baseline, so the check passes.
    assert cli_main(["verify", "--store", str(store), "--strict", "--min-volume-ratio", "0.5"]) == 0


def test_zero_line_baseline_days_do_not_switch_the_check_off(tmp_path: Path) -> None:
    for day, n in (("2026-01-01", 1000), ("2026-01-02", 0), ("2026-01-03", 0), ("2026-01-04", 0)):
        _write(tmp_path, day, {"trades": n})
    today = _write(tmp_path, "2026-01-05", {"trades": 0})
    probs = verify_volume(tmp_path, "2026-01-05", today, min_ratio=0.5)
    assert probs == [
        "2026-01-05: stream trades has 0 lines, below 0.5 x the median 1000 of the 1 earlier day(s)"
    ]


def test_unreadable_baseline_manifest_is_reported(tmp_path: Path) -> None:
    _write(tmp_path, "2026-01-01", {"trades": 1000})
    (tmp_path / "2026-01-02.json").write_text("{not json")
    today = _write(tmp_path, "2026-01-03", {"trades": 1000})
    probs = verify_volume(tmp_path, "2026-01-03", today, min_ratio=0.5)
    assert probs == [
        "2026-01-03: baseline manifest 2026-01-02 is unreadable and was left out of the volume baseline"
    ]


def test_stream_with_no_earlier_lines_is_not_compared(tmp_path: Path) -> None:
    _write(tmp_path, "2026-01-01", {"trades": 1000})
    today = _write(tmp_path, "2026-01-02", {"trades": 1000, "book": 1})
    assert verify_volume(tmp_path, "2026-01-02", today, min_ratio=0.5) == []


def test_shared_day_list_and_cache_give_the_same_result(tmp_path: Path) -> None:
    for i in range(1, 10):
        _write(tmp_path, f"2026-01-0{i}", {"trades": 1000 if i != 9 else 100})
    days = sorted(p.stem for p in tmp_path.glob("*.json"))
    cache: dict = {}
    for day in days:
        man = json.loads((tmp_path / f"{day}.json").read_text())
        plain = verify_volume(tmp_path, day, man, min_ratio=0.5)
        fast = verify_volume(tmp_path, day, man, min_ratio=0.5, days=days, cache=cache)
        assert plain == fast
    assert set(cache) == set(days[:-1])


def test_expected_low_day_is_not_flagged_and_stays_out_of_baselines(tmp_path: Path) -> None:
    for day in ("2026-01-01", "2026-01-02", "2026-01-03"):
        _write(tmp_path, day, {"trades": 1000})
    holiday = _write(tmp_path, "2026-01-04", {"trades": 100})
    assert verify_volume(tmp_path, "2026-01-04", holiday, min_ratio=0.5) != []
    expected = {"2026-01-04"}
    assert verify_volume(tmp_path, "2026-01-04", holiday, min_ratio=0.5, expected_low_days=expected) == []
    # The next day's baseline skips the holiday and reaches back to ordinary days.
    nxt = _write(tmp_path, "2026-01-05", {"trades": 400})
    assert verify_volume(tmp_path, "2026-01-05", nxt, min_ratio=0.5, baseline_days=1) == []
    probs = verify_volume(
        tmp_path, "2026-01-05", nxt, min_ratio=0.5, baseline_days=1, expected_low_days=expected
    )
    assert probs and "median 1000" in probs[0]
    with pytest.raises(ValueError):
        verify_volume(tmp_path, "2026-01-05", nxt, min_ratio=0.5, expected_low_days={"Jan 4"})


def test_cli_expect_low_volume_flag(tmp_path: Path) -> None:
    store = tmp_path
    assert cli_main(["verify", "--store", str(store), "--expect-low-volume", "2026-01-04"]) == 2
    assert cli_main([
        "verify", "--store", str(store), "--min-volume-ratio", "0.5", "--expect-low-volume", "bad-day",
    ]) == 2
