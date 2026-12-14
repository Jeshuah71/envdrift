"""Compare dotenv files without displaying values."""

import argparse
import json
import re
import sys
from pathlib import Path

ASSIGNMENT = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)")


def is_empty(raw: str) -> bool:
    value = raw.strip()
    if value.startswith(("'", '"')):
        quote = value[0]
        escaped = False
        for index, char in enumerate(value[1:], 1):
            if char == quote and not escaped:
                tail = value[index + 1:].strip()
                if tail and not tail.startswith("#"):
                    raise ValueError
                return index == 1
            escaped = char == "\\" and not escaped
        raise ValueError
    return not value or (raw.startswith((" ", "\t")) and value.startswith("#"))


def parse(path: Path, label: str) -> tuple[set[str], set[str], set[str]]:
    keys: set[str] = set()
    empty: set[str] = set()
    duplicates: set[str] = set()
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, ValueError):
        raise ValueError(f"Cannot read {label} as UTF-8") from None

    for number, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        error = f"Invalid assignment in {label} at line {number}"
        match = ASSIGNMENT.fullmatch(line)
        if not match:
            raise ValueError(error)
        key, raw = match.groups()
        if key in keys:
            duplicates.add(key)
        keys.add(key)
        try:
            if is_empty(raw):
                empty.add(key)
        except ValueError:
            raise ValueError(error) from None
    return keys, empty, duplicates


def compare(env: Path, example: Path) -> dict[str, list[str]]:
    actual, empty, duplicates = parse(env, "env")
    expected, _, repeated = parse(example, "example")
    return {
        "missing": sorted(expected - actual),
        "undocumented": sorted(actual - expected),
        "empty": sorted(empty),
        "duplicates_env": sorted(duplicates),
        "duplicates_example": sorted(repeated),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("env", nargs="?", type=Path, default=Path(".env"))
    parser.add_argument("example", nargs="?", type=Path, default=Path(".env.example"))
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()
    try:
        report = compare(args.env, args.example)
    except ValueError as error:
        if args.json:
            print(json.dumps({"error": str(error)}))
        else:
            print(error, file=sys.stderr)
        return 2

    drift = any(report.values())
    if args.json:
        print(json.dumps(report))
    elif drift:
        for category, keys in report.items():
            if keys:
                print(category.replace("_", " ").capitalize() + ": " + ", ".join(keys))
    else:
        print("No inconsistencies found.")
    return int(drift)


if __name__ == "__main__":
    sys.exit(main())
