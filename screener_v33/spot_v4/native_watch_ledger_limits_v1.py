"""Single source of truth for Native WATCH ledger capacity limits (A4c, Option X).

Pure constants plus one pure helper. Importing this module must never pull the
ledger writer, pandas, or any third-party dependency, so root-only ops tools can
load it by path instead of importing the ``screener_v33`` package.

Decision record
---------------
The 2026-12-01 decision document (A2) said "do not raise MAX_SEGMENTS" because
an append was measured at 7,7 s and was expected to grow with the cap. That
premise died with A4b (sealed-segment manifest + id index) and R1 (no per-cycle
reload of the whole archive): append cost is now linear in the number of
segments, measured at 12,2 ms for N=512 on a synthetic ledger and 3,37-4,94 ms
steady on a copy of production.

A4c (Option X, 2026-12-03) therefore raises the cap through this one constant and
adds an 80 % operational alarm. There is no data migration: existing segments
000001-64 stay valid and the cap is only an admission gate.

2048 runbook (2026-12-10) raises the same gate to 2048 and the manifest ceiling
to 4 MB. The 2048 benchmark measured a 1.0 MB manifest, so 4 MB keeps a ~4x
margin; MAX_TOTAL_BYTES admits a completely full 2048 x 8 MB archive.
"""
from __future__ import annotations

MODEL = "SPOT_V4_NATIVE_WATCH_LEDGER_LIMITS_V1"

# Sealed archive ceiling. Raising it needs no migration. Never lower it below the
# number of segments already sealed: the cap also bounds _segments() validation,
# so segments above it would become unreadable.
MAX_SEGMENTS = 2048

# Per-segment size cap. Unchanged by A4c or the 2048 runbook.
MAX_BYTES = 8_000_000

# Whole-ledger ceiling for the root-only L0 snapshot tool and the sealed
# manifest. 2048 segments x 8 MB = 16,384 GB, so 18,5 GB admits a completely
# full archive plus slack.
MAX_TOTAL_BYTES = 18_500_000_000

# Sealed manifest ceiling. Measured 1.003.582 B at 2048 entries (2026-12-09
# benchmark); 4 MB keeps ~4x headroom against larger production entries.
MAX_MANIFEST_BYTES = 4_000_000

# Operational alarm: warn before the archive is full, not when it is.
CAPACITY_ALARM_FRACTION = 0.80
CAPACITY_ALARM_SEGMENTS = round(MAX_SEGMENTS * CAPACITY_ALARM_FRACTION)


def capacity_alarm(segment_count: int) -> dict:
    """Return the capacity state for `segment_count` sealed segments.

    Read-only and dependency-free so any caller can embed the result in its own
    report. `alarm` is the operational 80 % warning; it never means corruption.
    """
    if isinstance(segment_count, bool) or not isinstance(segment_count, int):
        raise ValueError("NATIVE_SEGMENT_COUNT_INVALID")
    if segment_count < 0:
        raise ValueError("NATIVE_SEGMENT_COUNT_INVALID")
    return {
        "model": MODEL,
        "segment_count": segment_count,
        "segment_cap": MAX_SEGMENTS,
        "alarm_segments": CAPACITY_ALARM_SEGMENTS,
        "used_fraction": round(segment_count / MAX_SEGMENTS, 4),
        "remaining_segments": max(MAX_SEGMENTS - segment_count, 0),
        "alarm": segment_count >= CAPACITY_ALARM_SEGMENTS,
    }
