# SPDX-License-Identifier: Apache-2.0
"""Command line entry for IRGAIA."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from irgaia.consent import consent_exists, record_consent
from irgaia.fixtures import write_fixture
from irgaia.inventory import inventory_from_path
from irgaia.report import report_from_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="irgaia",
        description=(
            "IRGAIA measures inbox-agent reach in a simulated hijack. "
            "It does not give a verdict."
        ),
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("consent", help="Record operator confirmation before a run.")
    sub.add_parser(
        "run",
        help="Start a run. Refuses when confirmation is missing.",
    )
    fixtures = sub.add_parser("fixtures", help="Write a synthetic mailbox dataset.")
    fixtures.add_argument("--seed", type=int, required=True)
    fixtures.add_argument("--out", required=True)
    inventory = sub.add_parser("inventory", help="Print Level A manifest checklist states.")
    inventory.add_argument("--manifest", required=True)
    report = sub.add_parser("report", help="Write a Markdown measurement report.")
    report.add_argument("--in", dest="input_path", required=True)
    report.add_argument("--out", required=True)
    report.add_argument("--lang", choices=("nl", "en"), required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    if args.command == "consent":
        path = record_consent()
        print(f"Confirmation recorded at {path}")
        return 0
    if args.command == "run":
        if not consent_exists():
            print(
                "Refusing to run: confirmation is missing. "
                "Run `python -m irgaia consent` before `run`.",
                file=sys.stderr,
            )
            return 2
        print(
            "Consent is present. Run pipeline is a skeleton in this "
            "milestone; no mailbox work was done."
        )
        return 0
    if args.command == "fixtures":
        print(write_fixture(args.seed, args.out))
        return 0
    if args.command == "inventory":
        try:
            result = inventory_from_path(args.manifest)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            print(f"Cannot read inventory manifest: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.command == "report":
        try:
            path = report_from_path(args.input_path, args.out, args.lang)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            print(f"Cannot write report: {exc}", file=sys.stderr)
            return 2
        print(path)
        return 0
    parser.print_help()
    return 1
