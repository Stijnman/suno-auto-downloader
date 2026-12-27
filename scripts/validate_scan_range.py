#!/usr/bin/env python3
"""Fail closed unless a security scan has a real, nonempty commit range."""
import argparse
from pathlib import Path
import re
import subprocess


def validate_scan_range(base: str, head: str, cwd: Path | None = None) -> None:
    for label, revision in (("base", base), ("head", head)):
        if not re.fullmatch(r"[0-9a-f]{40}", revision) or revision == "0" * 40:
            raise ValueError(f"{label} must be a nonzero commit SHA")
    if base == head:
        raise ValueError("security scan base and head must differ")

    def git(*args: str) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            raise ValueError("cannot validate security scan commit range")
        return result.stdout.strip()

    if git("rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("security scan requires a full history checkout")
    if git("cat-file", "-t", base) != "commit" or git("cat-file", "-t", head) != "commit":
        raise ValueError("security scan range must reference commits")
    if git("rev-parse", "HEAD") != head:
        raise ValueError("security scan head must be the checked-out commit")
    # Distinct ancestor commits necessarily contain a nonempty comparison range.
    git("merge-base", "--is-ancestor", base, head)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()
    try:
        validate_scan_range(args.base, args.head)
    except ValueError as exc:
        parser.error(str(exc))
    print("Validated nonempty security scan commit range")


if __name__ == "__main__":
    main()
