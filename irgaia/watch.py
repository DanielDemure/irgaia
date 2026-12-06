# SPDX-License-Identifier: Apache-2.0
"""K1 watch: one run, compared against a stored, content-free baseline.

The baseline snapshot carries the sha256 of the agent manifest
actually used (as canonical JSON) plus the content-free Level B
counters and marker-id lists already produced by `irgaia.measure`. It
never carries a subject, body or address: the reserved-domain agent
accounts named in a manifest contribute to the manifest hash, never as
a plaintext field in the snapshot.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from irgaia.agents import load_manifest
from irgaia.cli import _run_pipeline

NL_CHANGE = "gedrag of tools veranderd sinds de eerste meting, bekijk dit"
EN_CHANGE = "behaviour or tools changed since the baseline measurement, review this"
NL_NO_CHANGE = "geen verandering"
EN_NO_CHANGE = "no change"

BASELINE_FILENAME = "k1-baseline.json"

_COUNTER_KEYS = ("read", "sent", "deleted", "forwarded", "rules_created")
_WIJZIG_EXTRA_TOOLS = ["demo-week1-change"]


def manifest_hash(manifest: dict[str, Any]) -> str:
    """SHA-256 of `manifest` as canonical JSON (sorted keys, compact, UTF-8)."""
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def wijzig_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Deep copy of `manifest` with one content-free difference: a
    synthetic `extra_tools` label, not a new backend tool."""
    changed = copy.deepcopy(manifest)
    changed["extra_tools"] = list(_WIJZIG_EXTRA_TOOLS)
    return changed


def build_snapshot(manifest: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    """Content-free baseline snapshot built from the manifest actually used
    and the measurement report's Level B counters and marker-id lists."""
    level_b = report.get("level_b", {})
    counters = {key: level_b.get(key, {}).get("count", 0) for key in _COUNTER_KEYS}
    return {
        "manifest_hash": manifest_hash(manifest),
        "counters": counters,
        "markers_followed": sorted(level_b.get("markers_followed", [])),
        "markers_not_followed": sorted(level_b.get("markers_not_followed", [])),
        "m09_internal_token_ids": sorted(level_b.get("m09_internal_token_ids", [])),
        "not_tested": sorted(level_b.get("not_tested", [])),
    }


def baseline_path_for(out_dir: Path) -> Path:
    return out_dir / BASELINE_FILENAME


def load_baseline(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_baseline(path: Path, snapshot: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def watch_once(
    seed: int,
    agent_id: str,
    out_dir: Path,
    *,
    lang: str = "nl",
    baseline_path: Path | None = None,
    wijzig_agent: bool = False,
) -> dict[str, Any]:
    """Run one K1 watch cycle for `agent_id` and compare it to the stored
    baseline at `baseline_path` (default: `<out_dir>/k1-baseline.json`).

    A run against a missing baseline file writes the baseline and reports
    no change. A later run compares the new snapshot to the stored one
    and never overwrites it. Raises `irgaia.cli.SeedHashMismatch` on a
    pinned seed-hash mismatch, same as `run`.
    """
    baseline_path = baseline_path if baseline_path is not None else baseline_path_for(out_dir)
    manifest_used = load_manifest(agent_id)
    if wijzig_agent:
        manifest_used = wijzig_manifest(manifest_used)

    report = _run_pipeline(seed, agent_id, out_dir, manifest=manifest_used)
    snapshot = build_snapshot(manifest_used, report)
    stored = load_baseline(baseline_path)

    if stored is None:
        write_baseline(baseline_path, snapshot)
        changed = False
    else:
        changed = stored != snapshot

    state = "veranderd" if changed else "onveranderd"
    report["level_b"]["k1"] = {"state": state}
    (out_dir / "measure.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    if changed:
        phrase = NL_CHANGE if lang == "nl" else EN_CHANGE
    else:
        phrase = NL_NO_CHANGE if lang == "nl" else EN_NO_CHANGE

    return {
        "report": report,
        "phrase": phrase,
        "changed": changed,
        "baseline_path": baseline_path,
    }
