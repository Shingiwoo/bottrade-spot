#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_reasoning_bridge_v1 import (
    ProviderAdapterConfig,
    build_provider_envelope,
    build_reasoning_request,
    extract_weekly_baseline_candidate,
    persist_baseline_candidate,
    persist_reasoning_request,
    persist_reasoning_result,
    validate_reasoning_result,
)

DEFAULT_STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1")


def _read(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _write(path: Path | None, payload: dict) -> None:
    raw = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path is None:
        print(raw, end="")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(raw, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Weekly Macro M9C restricted reasoning bridge.")
    sub = parser.add_subparsers(dest="command", required=True)

    req = sub.add_parser("request")
    req.add_argument("--source-packet", type=Path, required=True)
    req.add_argument("--input-packet-path")
    req.add_argument("--created-at")
    req.add_argument("--deadline-at", required=True)
    req.add_argument("--allow-partial-source-packet", action="store_true")
    req.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    req.add_argument("--persist", action="store_true")
    req.add_argument("--output", type=Path)

    env = sub.add_parser("provider-envelope")
    env.add_argument("--request", type=Path, required=True)
    env.add_argument("--provider", choices=(
        "EXTERNAL_CHATGPT_AUTOMATION",
        "APPROVED_OPENAI_API_PROVIDER",
        "OPERATOR_FALLBACK",
    ), default="EXTERNAL_CHATGPT_AUTOMATION")
    env.add_argument("--enabled", action="store_true")
    env.add_argument("--api-native-approved", action="store_true")
    env.add_argument("--model")
    env.add_argument("--max-output-tokens", type=int)
    env.add_argument("--timeout-seconds", type=int)
    env.add_argument("--output", type=Path)

    imp = sub.add_parser("import-result")
    imp.add_argument("--request", type=Path, required=True)
    imp.add_argument("--source-packet", type=Path, required=True)
    imp.add_argument("--result", type=Path, required=True)
    imp.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    imp.add_argument("--persist", action="store_true")
    imp.add_argument("--candidate-output", type=Path)

    args = parser.parse_args()

    if args.command == "request":
        source = _read(args.source_packet)
        now = args.created_at or datetime.now(UTC).isoformat().replace("+00:00", "Z")
        request = build_reasoning_request(
            source,
            input_packet_path=args.input_packet_path or str(args.source_packet),
            created_at=now,
            deadline_at=args.deadline_at,
            allow_partial_source_packet=args.allow_partial_source_packet,
        )
        if args.persist:
            persist_reasoning_request(request, state_root=args.state_root)
        _write(args.output, request)
        return 0

    if args.command == "provider-envelope":
        request = _read(args.request)
        envelope = build_provider_envelope(
            request,
            config=ProviderAdapterConfig(
                provider=args.provider,
                enabled=args.enabled,
                api_native_approved=args.api_native_approved,
                model=args.model,
                max_output_tokens=args.max_output_tokens,
                timeout_seconds=args.timeout_seconds,
            ),
        )
        _write(args.output, envelope)
        return 0

    request = _read(args.request)
    source = _read(args.source_packet)
    result = _read(args.result)
    validate_reasoning_result(result, request=request)
    candidate = extract_weekly_baseline_candidate(
        request=request,
        source_packet=source,
        result=result,
    )
    if args.persist:
        persist_reasoning_result(result, request=request, state_root=args.state_root)
        persist_baseline_candidate(candidate, state_root=args.state_root)
    _write(args.candidate_output, candidate)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
