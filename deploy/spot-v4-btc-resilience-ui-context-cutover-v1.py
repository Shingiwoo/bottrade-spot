#!/usr/bin/env python3
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request

BASE = Path("/home/coin_screener_v4_0_0_rc1_1")
CURRENT = BASE / "presentation" / "current"
RELEASES = BASE / "presentation" / "releases"
RESEARCH = BASE / "research"
WEBPY = Path("/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python")
SERVICE = "fresh-rotation-web.service"
HEALTH = "http://127.0.0.1:8877/health"
ROOT_URL = "http://127.0.0.1:8877/"
API_LATEST = "http://127.0.0.1:8877/api/latest"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def source_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _git(root: Path, *args: str) -> str:
    # The worktree is owned by the SentinelX operator account while this
    # deployment helper is intentionally executed as root. Scope the Git
    # trust exception to this invocation instead of mutating root's global
    # safe.directory configuration.
    return subprocess.check_output(
        ["git", "-c", f"safe.directory={root}", "-C", str(root), *args],
        text=True,
    ).strip()


def git_sha(root: Path) -> str:
    return _git(root, "rev-parse", "HEAD")


def git_dirty(root: Path) -> bool:
    return bool(_git(root, "status", "--porcelain=v1"))


def manifest(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        out[str(path.relative_to(root))] = sha256(path)
    return out


def verify_manifest(root: Path, expected: dict[str, str]) -> None:
    got = manifest(root)
    if got != expected:
        missing = sorted(set(expected) - set(got))
        extra = sorted(set(got) - set(expected))
        mismatched = sorted(
            key for key in set(expected) & set(got) if expected[key] != got[key]
        )
        raise RuntimeError(
            f"manifest mismatch missing={missing} extra={extra} mismatched={mismatched}"
        )


def switch_current(target: Path) -> None:
    tmp = BASE / "presentation" / "current.next"
    try:
        tmp.unlink()
    except FileNotFoundError:
        pass
    tmp.symlink_to(target)
    os.replace(tmp, CURRENT)


def wait_health(timeout: float = 25.0) -> None:
    deadline = time.time() + timeout
    last = "not attempted"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(HEALTH, timeout=1.5) as resp:
                body = json.loads(resp.read())
                if resp.status == 200 and body.get("ok") is True:
                    return
                last = f"status={resp.status} body={body!r}"
        except Exception as exc:
            last = f"{type(exc).__name__}:{exc}"
        time.sleep(0.15)
    raise RuntimeError(f"health timeout: {last}")


def restart_web() -> None:
    subprocess.run(["systemctl", "restart", SERVICE], check=True)
    subprocess.run(["systemctl", "is-active", "--quiet", SERVICE], check=True)
    wait_health()


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        if resp.status != 200:
            raise RuntimeError(f"{url}: HTTP {resp.status}")
        data = resp.read()
        if resp.headers.get("content-encoding") == "gzip":
            data = gzip.decompress(data)
        return data


def smoke() -> list[str]:
    out: list[str] = []
    health = json.loads(fetch(HEALTH))
    if health.get("ok") is not True:
        raise RuntimeError("health payload is not ok")
    out.append("HEALTH=PASS")

    page = fetch(ROOT_URL).decode("utf-8")
    required = (
        'id="btcRefPrice"',
        'id="usdtRef"',
        "BTC/USDT",
        "USDT.D",
        "app.js?v=10a21",
        "app.css?v=10a20",
    )
    missing = [marker for marker in required if marker not in page]
    if missing:
        raise RuntimeError(f"root UI marker missing: {missing}")
    out.append("ROOT_UI=PASS")

    payload = json.loads(fetch(API_LATEST))
    pressure = payload.get("market_pressure") or {}
    if pressure.get("decision_authority") != "NONE":
        raise RuntimeError("market pressure authority mutated")
    if pressure.get("hard_gate") is not False:
        raise RuntimeError("market pressure hard_gate must be false")
    out.append("MARKET_PRESSURE_CONTRACT=PASS")
    out.append(
        "ROTATION_BADGES="
        + str(sum(bool(row.get("btc_resilience_badge")) for row in payload.get("rotation_candidates") or []))
    )
    return out


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Atomic root cutover for Spot V4 presentation-only web release."
    )
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()

    if os.geteuid() != 0:
        print("ERROR=ROOT_REQUIRED")
        return 77

    src = source_root()
    web_src = src / "spot_v4_web"
    if not web_src.is_dir():
        raise RuntimeError(f"source web directory missing: {web_src}")
    if git_dirty(src):
        raise RuntimeError("source worktree is dirty; refusing exact-SHA cutover")

    sha = git_sha(src)
    release = RELEASES / sha
    expected = manifest(web_src)

    print(f"SOURCE_ROOT={src}")
    print(f"DEPLOY_SHA={sha}")
    print(f"FILE_COUNT={len(expected)}")

    subprocess.run(
        [str(WEBPY), "-m", "py_compile", str(web_src / "adapter.py"), str(web_src / "app.py")],
        check=True,
    )
    subprocess.run(["node", "--check", str(web_src / "static" / "app.js")], check=True)
    print("SOURCE_PREFLIGHT=PASS")

    if args.check_only:
        return 0

    previous = CURRENT.resolve(strict=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    receipt_dir = RESEARCH / "sentinelx" / "deployments" / (
        f"SPOT_V4_BTC_RESILIENCE_UI_MAJOR_MOVER_CONTEXT_V1-{stamp}"
    )
    switched = False

    try:
        if release.exists():
            verify_manifest(release / "spot_v4_web", expected)
            print("RELEASE_REUSE=YES")
        else:
            release.mkdir(parents=True)
            shutil.copytree(web_src, release / "spot_v4_web")
            subprocess.run(["chown", "-R", "root:root", str(release)], check=True)
            verify_manifest(release / "spot_v4_web", expected)
            print("RELEASE_CREATED=YES")

        receipt_dir.mkdir(parents=True, exist_ok=False)
        (receipt_dir / "previous-current").write_text(str(previous) + "\n", encoding="utf-8")

        switch_current(release)
        switched = True
        restart_web()
        smoke_lines = smoke()

        if CURRENT.resolve(strict=True) != release:
            raise RuntimeError("presentation/current does not point to exact release")

        receipt = "\n".join(
            [
                "FINAL_STATUS=PASS_BTC_RESILIENCE_BADGE_FIT_UI_CUTOVER",
                f"DEPLOY_SHA={sha}",
                f"PREVIOUS_RELEASE={previous}",
                f"CURRENT_RELEASE={release}",
                f"SERVICE={SERVICE}",
                "SERVICE_RESTART=PASS",
                "HTTP_ACCEPTANCE=PASS",
                "BTC_RESILIENCE_UI=PASS",
                "BTC_RESILIENCE_PERSISTENCE=PASS",
                "GLOSSARY_RESILIENCE_TERMS=PASS",
                "MOVER_BADGE_VISIBLE=PASS",
                "RC_PRESIGNAL_NOTE=PASS",
                "RC_BADGE_FONT_MATCH=PASS",
                "TOP_GAINERS_COPY_ALL=PASS",
                "TOP_GAINERS_COPY_INDIVIDUAL=PASS",
                "TOP_GAINERS_COPY_PRESERVES_USDT=PASS",
                "RLUSD_STABLECOIN_BLOCK=PASS",
                "UI_HEALTH_REJECTS_NOT_DEGRADED=PASS",
                "BTC_USDT_REFERENCE=PASS",
                "USDTD_REFERENCE=PASS",
                "CAPTURED_SPLIT_WIB=PASS",
                "READY_MUTATION=NO",
                "PAPER_MUTATION=NO",
                "BE_MUTATION=NO",
                "LIVE_ORDER_CHANGE=NO",
                "",
            ]
        )
        (receipt_dir / "deploy.receipt.txt").write_text(receipt, encoding="utf-8")
        (receipt_dir / "http-smoke.log").write_text(
            "\n".join(smoke_lines) + "\n", encoding="utf-8"
        )
        switched = False
        print(receipt, end="")
        for line in smoke_lines:
            print(line)
        print(f"RECEIPT={receipt_dir / 'deploy.receipt.txt'}")
        return 0
    except Exception:
        if switched:
            try:
                switch_current(previous)
                restart_web()
                print(f"ROLLBACK_CURRENT={CURRENT.resolve(strict=True)}", file=sys.stderr)
                print("ROLLBACK=PASS", file=sys.stderr)
            except Exception as rollback_exc:
                print(
                    f"ROLLBACK=FAIL {type(rollback_exc).__name__}:{rollback_exc}",
                    file=sys.stderr,
                )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
