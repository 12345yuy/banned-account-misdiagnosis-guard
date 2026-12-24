"""CLI shell: read an error-record JSON file, print the verdict."""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core import evaluate  # noqa: E402


def exit_code_for(category):
    if category == "account_banned":
        return 2
    if category == "unknown":
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Classify a platform failure before acting on it.")
    parser.add_argument("record", help="path to error-record JSON file")
    args = parser.parse_args(argv)

    with open(args.record, encoding="utf-8") as fh:
        record = json.load(fh)

    result = evaluate(record)
    print(json.dumps(result, indent=2))
    return exit_code_for(result["category"])


if __name__ == "__main__":
    sys.exit(main())
