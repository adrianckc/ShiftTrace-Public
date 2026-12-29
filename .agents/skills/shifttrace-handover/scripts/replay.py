"""Read-only, fixed-fixture ShiftTrace CLI runner; no caller-controlled paths."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[2]
MANIFEST = json.loads(
    (SKILL / "references" / "fixtures.json").read_text(encoding="utf-8")
)
MAX_FIXTURE = 64 * 1024
MAX_OUTPUT = 128 * 1024


def fixture_file(repo, name):
    if name not in MANIFEST:
        raise ValueError("Unknown synthetic fixture ID")
    spec = MANIFEST[name]
    path = repo / "examples" / spec["file"]
    for part in (path, *path.parents):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Redirected fixture paths are not permitted")
    if not path.is_file() or path.stat().st_size > MAX_FIXTURE:
        raise ValueError("Invalid synthetic fixture")
    raw = path.read_bytes()
    if len(raw) > MAX_FIXTURE or hashlib.sha256(raw).hexdigest() != spec["sha256"]:
        raise ValueError("Synthetic fixture integrity check failed")
    return path


def replay(name):
    fixture = fixture_file(REPO, name)
    env = {
        k: os.environ[k]
        for k in (
            "SYSTEMROOT",
            "SystemRoot",
            "WINDIR",
            "TEMP",
            "TMP",
            "HOME",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
        )
        if k in os.environ
    }
    result = subprocess.run(
        [sys.executable, "-E", "-B", str(REPO / "app.py"), str(fixture)],
        cwd=REPO,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=15,
        check=True,
    )
    if len(result.stdout) > MAX_OUTPUT:
        raise ValueError("Unexpected synthetic report size")
    report = json.loads(result.stdout)
    if (
        report.get("tool") != "ShiftTrace"
        or report.get("draft", {}).get("acknowledged") is not False
    ):
        raise ValueError("Unexpected synthetic report")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", choices=sorted(MANIFEST))
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                replay(args.fixture), ensure_ascii=True, allow_nan=False, indent=2
            )
        )
    except (ValueError, OSError, subprocess.SubprocessError):
        parser.exit(
            2,
            "Synthetic handover replay failed: verify the trusted checkout and Python environment.\n",
        )


if __name__ == "__main__":
    main()
