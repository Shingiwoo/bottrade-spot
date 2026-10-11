#!/usr/bin/env python3
"""Build narrow P2 M7 stage from the current live file; do not publish/restart."""
from pathlib import Path
import hashlib
import sys

def replace_one(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, (old[:80], text.count(old))
    return text.replace(old, new, 1)

def prepare(source: Path, target: Path) -> str:
    source = Path(source)
    target = Path(target)
    content = source.read_text()
    content = replace_one(content,
        'REBASE_REASONS = {\n',
        '# W42 additive support without requiring an M1 V1.4 parser import.\n'
        'SUPPORTED_SOP_VERSIONS = frozenset({\n'
        '    "SOP_WEEKLY_MACRO_BTC_V1_1",\n'
        '    "SOP_WEEKLY_MACRO_BTC_V1_4",\n'
        '})\nREBASE_REASONS = {\n')
    content = replace_one(content,
        '    if data.get("sop_version") != SOP_VERSION:\n'
        '        errors.append(f"sop_version:MUST_EQUAL_{SOP_VERSION}")\n',
        '    if data.get("sop_version") not in SUPPORTED_SOP_VERSIONS:\n'
        '        errors.append("sop_version:UNSUPPORTED_CANONICAL_VERSION")\n')
    content = replace_one(content,
        '            if data.get("week_id") != base.get("week_id"):\n'
        '                errors.append("week_id:MISMATCH_ACTIVE_BASELINE")\n',
        '            if data.get("week_id") != base.get("week_id"):\n'
        '                errors.append("week_id:MISMATCH_ACTIVE_BASELINE")\n'
        '            if data.get("sop_version") != base.get("sop_version"):\n'
        '                errors.append("sop_version:MISMATCH_ACTIVE_BASELINE_SOP")\n')
    content = replace_one(content,
        '    current = _active_revision(root)\n\n    if current:\n',
        '    current = _active_revision(root)\n'
        '    # An old-week active revision is history, not the new-week parent.\n'
        '    if current and (\n'
        '        current.get("baseline_id") != baseline.get("baseline_id")\n'
        '        or current.get("week_id") != baseline.get("week_id")\n'
        '    ):\n'
        '        current = None\n\n'
        '    if current:\n')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    return hashlib.sha256(target.read_bytes()).hexdigest()

if __name__ == "__main__":
    assert len(sys.argv)==3
    print(prepare(Path(sys.argv[1]),Path(sys.argv[2])))
