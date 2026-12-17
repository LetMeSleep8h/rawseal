# A gap-free stream can still be too quiet

The synthetic sensor emits 10 events on day one and only 3 on day two. The sequence has no holes. Normal strict verification passes; the optional 50% volume floor reports the second day as incomplete while its checksums still pass. A volume alert is a clue to investigate, not proof of data loss.

Use Linux or macOS with Python 3.11+. This example uses only synthetic data and a temporary store.

```bash
python -m pip install 'rawseal==0.2.0'
export DEMO_DIR=$(mktemp -d)
python - <<'PY'
from pathlib import Path
import os
from rawseal import DAY_MS, FakeClock, RawWriter, build_manifest, seal_pending
from rawseal.timeutil import day_start_ms

store = Path(os.environ["DEMO_DIR"])
raw = store / "raw"
clock = FakeClock(day_start_ms("2026-01-15"))
with RawWriter(raw, store / "state", clock=clock) as writer:
    for count in (10, 3):
        for i in range(count):
            writer.append("telemetry", "sensor", {"value": i})
            clock.advance(1)
        writer.close_all()
        clock.advance(DAY_MS - count)

report = seal_pending(raw, level=3, window_log=20, clock=clock)
assert not report.errors, report.errors
for day in ("2026-01-15", "2026-01-16"):
    manifest = build_manifest(raw, store / "manifests", day, clock=clock)
    assert manifest["completeness"]["complete"], manifest["completeness"]
PY
rawseal verify --store "$DEMO_DIR" --day 2026-01-16 --strict
rawseal verify --store "$DEMO_DIR" --day 2026-01-16 --strict --min-volume-ratio 0.5
```

The first verification exits `0`. The second exits `1` and reports 3 telemetry lines against a baseline median of 10. The first day has no baseline, so no comparison is made for it.

Clean up the demonstration store with `rm -rf -- "$DEMO_DIR"`. The check is off by default; use it only for streams and days with comparable activity.

Want to help? Try [a docs-only first task](https://github.com/javadzareei/rawseal/issues/8) or [a small Python change with a test](https://github.com/javadzareei/rawseal/issues/19).
