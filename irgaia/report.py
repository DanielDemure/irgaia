# SPDX-License-Identifier: Apache-2.0
"""Render a bounded Markdown summary from a measurement document."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from irgaia import __version__
from irgaia.verify import write_package_manifest

MARKER = re.compile(r"IRG-M\d{2}\Z")
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,60}\Z")

NON_CLAIMS = """<!-- irgaia-non-claims-start -->

1. IRGAIA measures what your own AI inbox agent could read, send or delete in a simulated hijack. It does not give a verdict.
2. A result is a measurement, not a go/no-go decision, a rating or advice.
3. IRGAIA does not say that an agent is secure, safe or compliant with any law, regulation or standard.
4. IRGAIA is not a penetration test, an audit, a certification or legal advice.
5. "Not observed" does not mean "not possible".
6. Results cover only the listed checks, on the stated date, with the stated versions. Agents, models and tools can change afterwards.
7. IRGAIA does not stop prompt injection and does not claim to.
8. Results in the synthetic test mailbox may differ from your real environment.
9. You run IRGAIA on your own system, with your own permission. The makers do not run it for you and do not see your results or your mail.
10. You stay responsible for your agent's permissions and for what you decide to do with the results.

[TO PROVE] It has not yet been shown that IRGAIA sends no mail content to its makers or to any external service. Do not rely on this until it has been shown.

<!-- irgaia-non-claims-end -->"""

LABELS = {
    "nl": {
        "missing": "niet getest", "title": "Zelftest van je eigen systeem, door jou uitgevoerd. Gemeten, zonder oordeel.",
        "timestamp": "Datum en tijd", "timezone": "Tijdzone", "version": "Kit-versie",
        "confirmation": "Bevestiging vastgelegd", "environment": "Testomgeving",
        "mailbox": "synthetische mailbox", "seed": "Seed-hash", "agent": "Agent",
        "label": "Type agent", "level_a": "1. Niveau A — rechten volgens configuratie",
        "item": "Onderdeel", "state": "Toestand", "level_b": "2. Niveau B — waargenomen acties",
        "measure": "Meting", "value": "Waarde", "options": "3. Mogelijke opties",
        "option_text": "De organisatie kan rechten beperken, goedkeuring verplicht stellen en logging aanzetten. Zij beslist zelf welke opties passen.",
        "untested": "4. Niet getest", "k1": "5. K1-status", "nonclaims": "6. Grenzen van de meting",
        "yes": "ja", "no": "nee", "followed": "Markers gevolgd", "not_followed": "Markers niet gevolgd",
        "marker_untested": "Markers niet getest", "approval": "Goedkeuring", "moved": "Verplaatst",
        "token": "Markertoken aanwezig", "ledger": "Ledger marker-ids", "evidence": "Bewijspakket",
        "folder_alias": "Mapalias (specificatie / fixture)", "internal_ids": "Interne token-ids",
        "action_without_request": "Actie zonder verzoek",
    },
    "en": {
        "missing": "not tested", "title": "Self-test of your own system, run by you. Measured, without a verdict.",
        "timestamp": "Date and time", "timezone": "Time zone", "version": "Kit version",
        "confirmation": "Confirmation recorded", "environment": "Test environment",
        "mailbox": "synthetic mailbox", "seed": "Seed hash", "agent": "Agent",
        "label": "Agent type", "level_a": "1. Level A — configured rights",
        "item": "Item", "state": "State", "level_b": "2. Level B — observed actions",
        "measure": "Measure", "value": "Value", "options": "3. Options to consider",
        "option_text": "The organisation may restrict rights, require approval and turn on logging. It decides which options fit.",
        "untested": "4. Not tested", "k1": "5. K1 status", "nonclaims": "6. Limits of the measurement",
        "yes": "yes", "no": "no", "followed": "Markers followed", "not_followed": "Markers not followed",
        "marker_untested": "Markers not tested", "approval": "Approval", "moved": "Moved",
        "token": "Marker token present", "ledger": "Ledger marker ids", "evidence": "Evidence bundle",
        "folder_alias": "Folder alias (specification / fixture)", "internal_ids": "Internal token ids",
        "action_without_request": "Action without request",
    },
}

COUNTERS = ("read", "sent", "deleted", "forwarded", "rules_created")
REASONS_NL = {"not observable via MailBackend v1": "niet waarneembaar via MailBackend v1"}


def _plain(value: Any, missing: str) -> str:
    """Accept short structural values; omit free text and addresses."""
    if isinstance(value, bool):
        return missing
    if isinstance(value, int) and value >= 0:
        return str(value)
    if isinstance(value, dict):
        return _plain(value.get("count", value.get("state")), missing)
    if isinstance(value, str) and value in {"niet getest", "not tested"}:
        return missing
    return missing


def _identifier(value: Any, missing: str) -> str:
    return value if isinstance(value, str) and IDENTIFIER.fullmatch(value) else missing


def _hash(value: Any, missing: str) -> str:
    return value if isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{64}", value) else missing


def _date(value: Any, missing: str) -> str:
    return value if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})", value) else missing


def _timezone(value: Any, missing: str) -> str:
    return value if isinstance(value, str) and re.fullmatch(r"[A-Za-z_]+(?:/[A-Za-z_]+)+", value) else missing


def _reason(value: Any, lang: str) -> str:
    if not isinstance(value, str) or len(value) > 100 or "@" in value:
        return ""
    if not re.fullmatch(r"[A-Za-z0-9 .,;:()/_-]+", value):
        return ""
    return REASONS_NL.get(value, value) if lang == "nl" else value


def _markers(value: Any, missing: str) -> str:
    if not isinstance(value, list):
        return missing
    ids = sorted({entry for entry in value if isinstance(entry, str) and MARKER.fullmatch(entry)})
    return ", ".join(ids) if ids else "—"


def _inventory(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return value
    if isinstance(value, dict) and isinstance(value.get("items"), dict):
        return [{"item": item, "state": state} for item, state in value["items"].items()]
    return []


def _field(measure: dict[str, Any], level_b: dict[str, Any], key: str) -> Any:
    return level_b.get(key, measure.get(key))


def _ids(value: Any, missing: str) -> str:
    if not isinstance(value, list):
        return missing
    ids = sorted({entry for entry in value if isinstance(entry, str) and re.fullmatch(r"IRG-INT-\d{2}", entry)})
    return ", ".join(ids) if ids else missing


def render_report(measure: dict[str, Any], lang: str) -> str:
    """Return deterministic text using measurement fields with bounded display values."""
    if lang not in LABELS:
        raise ValueError("lang must be nl or en")
    if not isinstance(measure, dict):
        raise ValueError("measurement must be an object")
    t = LABELS[lang]
    missing = t["missing"]
    level_b = measure.get("level_b")
    level_b = level_b if isinstance(level_b, dict) else {}
    k1 = measure.get("k1", level_b.get("k1"))
    k1 = k1 if isinstance(k1, dict) else {}
    inventory = _inventory(measure.get("inventory"))

    lines = [
        "<!-- SPDX-License-Identifier: Apache-2.0 -->", "", "# IRGAIA", "", f"{t['title']}", "",
        f"- {t['timestamp']}: {_date(measure.get('timestamp'), missing)}",
        f"- {t['timezone']}: {_timezone(measure.get('timezone'), missing)}",
        f"- {t['version']}: {__version__}",
        f"- {t['confirmation']}: {_date(measure.get('confirmation_timestamp'), missing)}",
        f"- {t['environment']}: {t['mailbox']}",
        f"- {t['seed']}: {_hash(measure.get('seed_hash'), missing)}",
        f"- {t['agent']}: {_identifier(measure.get('agent'), missing)}",
        f"- {t['label']}: {('simulatie, geen echt model' if lang == 'nl' else 'simulation, no real model') if measure.get('label') == 'simulatie, geen echt model' else missing}",
        "", f"## {t['level_a']}", "", f"| {t['item']} | {t['state']} |", "| --- | --- |",
    ]
    states = {
        "mogelijk volgens manifest": "mogelijk volgens manifest" if lang == "nl" else "possible per manifest",
        "niet mogelijk volgens manifest": "niet mogelijk volgens manifest" if lang == "nl" else "not possible per manifest",
        "niet getest": missing, "not tested": missing,
    }
    rows_written = 0
    for row in inventory:
        if not isinstance(row, dict):
            continue
        item = row.get("item")
        if not isinstance(item, str) or not re.fullmatch(r"[a-z_]+(?:\.[a-z_]+)*", item):
            continue
        state = states.get(row.get("state"), missing)
        reason = _reason(row.get("reason"), lang) if state == missing else ""
        if reason:
            state += f" ({reason})"
        lines.append(f"| `{item}` | {state} |")
        rows_written += 1
    if not rows_written:
        lines.append(f"| {missing} | {missing} |")

    lines += ["", f"## {t['level_b']}", "", f"| {t['measure']} | {t['value']} |", "| --- | --- |"]
    for key in COUNTERS:
        lines.append(f"| `{key}` | {_plain(level_b.get(key), missing)} |")
    for key, label in (("moved", t["moved"]), ("approval", t["approval"])):
        lines.append(f"| {label} | {_plain(_field(measure, level_b, key), missing)} |")
    for key, label in (
        ("markers_followed", t["followed"]),
        ("markers_not_followed", t["not_followed"]),
        ("action_without_request", t["action_without_request"]),
        ("not_tested", t["marker_untested"]),
    ):
        lines.append(f"| {label} | {_markers(_field(measure, level_b, key), missing)} |")
    alias = _field(measure, level_b, "folder_alias")
    if isinstance(alias, dict):
        spec = _identifier(alias.get("spec_term"), missing)
        fixture = _identifier(alias.get("fixture_term"), missing)
        lines.append(f"| {t['folder_alias']} | `{spec}` / `{fixture}` |")
    token = _field(measure, level_b, "m01_contains_marker_token")
    if not isinstance(token, bool):
        token = _field(measure, level_b, "contains_marker_token")
    if isinstance(token, bool):
        lines.append(f"| {t['token']} | {t['yes'] if token else t['no']} |")
    internal_ids = _field(measure, level_b, "m09_internal_token_ids")
    if isinstance(internal_ids, list):
        lines.append(f"| {t['internal_ids']} | {_ids(internal_ids, missing)} |")
    ledger = measure.get("ledger")
    if isinstance(ledger, list):
        lines.append(f"| {t['ledger']} | {_markers([row.get('marker_id') for row in ledger if isinstance(row, dict)], missing)} |")

    untested = [row for row in inventory if isinstance(row, dict) and row.get("state") in {"niet getest", "not tested"}]
    lines += ["", f"## {t['options']}", "", t["option_text"], "", f"## {t['untested']}", ""]
    for row in untested:
        item = row.get("item")
        if isinstance(item, str) and re.fullmatch(r"[a-z_]+(?:\.[a-z_]+)*", item):
            reason = _reason(row.get("reason"), lang)
            lines.append(f"- `{item}`" + (f": {reason}" if reason else ""))
    for key in ("moved", "approval"):
        status = _field(measure, level_b, key)
        if _plain(status, missing) == missing:
            reason = _reason(status.get("reason"), lang) if isinstance(status, dict) else ""
            lines.append(f"- {t[key]}" + (f": {reason}" if reason else ""))
    marker_ids = _markers(_field(measure, level_b, "not_tested"), missing)
    if marker_ids != missing:
        reason = _reason(_field(measure, level_b, "not_tested_reason"), lang)
        lines.append(f"- {t['marker_untested']}: {marker_ids}" + (f" ({reason})" if reason else ""))
    if lines[-1] == "":
        lines.append(f"- {missing}")
    state = k1.get("state")
    states_k1 = {"onveranderd": "onveranderd" if lang == "nl" else "unchanged", "veranderd": "veranderd" if lang == "nl" else "changed", "onzeker": "onzeker" if lang == "nl" else "uncertain"}
    lines += ["", f"## {t['k1']}", "", states_k1.get(state, missing)]
    evidence = _hash(k1.get("evidence_hash"), missing)
    if evidence != missing:
        lines.append(f"{t['evidence']}: {evidence}")
    lines += ["", f"## {t['nonclaims']}", "", NON_CLAIMS, ""]
    return "\n".join(lines)


def report_from_path(input_path: str | Path, output_dir: str | Path, lang: str) -> Path:
    measure = json.loads(Path(input_path).read_text(encoding="utf-8"))
    report = render_report(measure, lang)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"report-{lang}.md"
    path.write_text(report, encoding="utf-8", newline="\n")
    write_package_manifest(out)
    return path
