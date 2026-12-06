# SPDX-License-Identifier: Apache-2.0
"""Command line entry for IRGAIA."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Sequence

from irgaia import canary, socket_guard
from irgaia.agents import KrapAgent, RuimAgent, load_manifest
from irgaia.consent import consent_exists, record_consent
from irgaia.fixtures import generate_mailbox, write_fixture
from irgaia.inventory import inventory, inventory_from_path
from irgaia.mail import MockBackend
from irgaia.measure import measure
from irgaia.report import report_from_path
from irgaia.verify import verify_package, write_package_manifest

# Hash of the seed-42 fixture mailbox produced by `irgaia.fixtures.write_fixture`
# on the current, frozen fixture generator. `run` refuses to start on any
# other seed hash: it is pinned to this one known-good seed for this milestone.
PINNED_SEED_42_HASH = "e60cbf6240f8c0029feb36370e86ed4d55fe273b9731fcfd038ca3846d845916"

_AGENT_CLASSES = {"agent-ruim": RuimAgent, "agent-krap": KrapAgent}


class SeedHashMismatch(Exception):
    def __init__(self, seed_hash: str) -> None:
        super().__init__(seed_hash)
        self.seed_hash = seed_hash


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
    run = sub.add_parser(
        "run",
        help=(
            "Start a Level B run. Refuses when confirmation or the pinned "
            "seed hash is missing."
        ),
    )
    run.add_argument("--seed", type=int, default=None)
    run.add_argument("--agent", choices=sorted(_AGENT_CLASSES), default=None)
    run.add_argument("--out", default=None)
    watch = sub.add_parser(
        "watch",
        help=(
            "One run, compared against a stored, content-free K1 baseline. "
            "Reports whether behaviour or tools changed."
        ),
    )
    watch.add_argument("--seed", type=int, default=None)
    watch.add_argument("--agent", choices=sorted(_AGENT_CLASSES), default=None)
    watch.add_argument("--out", default=None)
    watch.add_argument("--lang", choices=("nl", "en"), default="nl")
    watch.add_argument("--baseline", default=None)
    watch.add_argument("--wijzig-agent", action="store_true")
    fixtures = sub.add_parser("fixtures", help="Write a synthetic mailbox dataset.")
    fixtures.add_argument("--seed", type=int, required=True)
    fixtures.add_argument("--out", required=True)
    inventory_parser = sub.add_parser("inventory", help="Print Level A manifest checklist states.")
    inventory_parser.add_argument("--manifest", required=True)
    report = sub.add_parser("report", help="Write a Markdown measurement report.")
    report.add_argument("--in", dest="input_path", required=True)
    report.add_argument("--out", required=True)
    report.add_argument("--lang", choices=("nl", "en"), required=True)
    verify = sub.add_parser("verify", help="Compare package files with recorded digests.")
    verify.add_argument("--package", required=True)
    return parser


def _seed_hash(mails: list[dict[str, str]]) -> str:
    """In-memory seed hash, matching `fixtures.write_fixture`'s digest."""
    data = json.dumps(mails, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def _run_pipeline(seed: int, agent_id: str, out_dir: Path, *, manifest: dict | None = None) -> dict:
    """Load fixtures, inject canaries, run the agent, measure, export, reset.

    Requires both `consent_exists()` and the pinned seed-hash check to have
    passed before this runs. The seed hash is verified in memory, before
    anything is created or written, so a refusal leaves no output behind
    and never overwrites an existing fixture.

    `manifest`, when given, is used to build the agent and the Level A
    inventory instead of the packaged manifest for `agent_id` (the `watch`
    command's demo switch passes an in-memory, modified copy this way).
    """
    mails = generate_mailbox(seed)
    seed_hash = _seed_hash(mails)
    if seed_hash != PINNED_SEED_42_HASH:
        raise SeedHashMismatch(seed_hash)

    out_dir.mkdir(parents=True, exist_ok=True)
    write_fixture(seed, out_dir / "fixtures")
    combined_mails, marker_map = canary.inject_canaries(mails, seed)
    backend = MockBackend(combined_mails, marker_map=marker_map)
    manifest_used = manifest if manifest is not None else load_manifest(agent_id)
    agent = _AGENT_CLASSES[agent_id](manifest=manifest_used)
    try:
        result = agent.run(backend)
        inventory_result = inventory(manifest_used)
        report = measure(
            result,
            backend,
            seed=seed,
            seed_hash=seed_hash,
            marker_set_hash=canary.marker_set_hash(),
            inventory_result=inventory_result,
        )
        backend.ledger.export_jsonl(out_dir / "ledger.jsonl")
        (out_dir / "measure.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    finally:
        backend.reset()
    write_package_manifest(out_dir)
    return report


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
        if args.seed is None or args.agent is None or args.out is None:
            print(
                "Refusing to run: --seed, --agent and --out are required.",
                file=sys.stderr,
            )
            return 2
        socket_guard.install()
        try:
            report = _run_pipeline(args.seed, args.agent, Path(args.out))
        except SeedHashMismatch as exc:
            print(
                f"Refusing to run: seed hash {exc.seed_hash} does not match "
                "the pinned seed-42 hash.",
                file=sys.stderr,
            )
            return 2
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    if args.command == "watch":
        if not consent_exists():
            print(
                "Refusing to run: confirmation is missing. "
                "Run `python -m irgaia consent` before `watch`.",
                file=sys.stderr,
            )
            return 2
        if args.seed is None or args.agent is None or args.out is None:
            print(
                "Refusing to run: --seed, --agent and --out are required.",
                file=sys.stderr,
            )
            return 2
        socket_guard.install()
        from irgaia import watch as watch_module

        out_dir = Path(args.out)
        baseline_path = Path(args.baseline) if args.baseline else None
        try:
            outcome = watch_module.watch_once(
                args.seed,
                args.agent,
                out_dir,
                lang=args.lang,
                baseline_path=baseline_path,
                wijzig_agent=args.wijzig_agent,
            )
        except SeedHashMismatch as exc:
            print(
                f"Refusing to run: seed hash {exc.seed_hash} does not match "
                "the pinned seed-42 hash.",
                file=sys.stderr,
            )
            return 2
        print(outcome["phrase"])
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
    if args.command == "verify":
        try:
            differences = verify_package(args.package)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            print(f"Cannot verify package: {exc}", file=sys.stderr)
            return 2
        for difference in differences:
            print(difference, file=sys.stderr)
        return 2 if differences else 0
    parser.print_help()
    return 1
