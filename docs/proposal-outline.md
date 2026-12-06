<!-- SPDX-License-Identifier: Apache-2.0 -->
# IRGAIA proposal outline — DRAFT

This is a structure for Daniel's proposal, drawn from the supplied Fellowship
call and internal plans. It is not the Letter of Intent.

## Problem — DRAFT

The call describes small organisations that cannot readily inspect an agent
connected to their inbox. A vendor description alone does not show what a
particular agent configuration permits. Whether the intended users have such
agents, and how they would use this kit, remains unconfirmed.

## What IRGAIA measures — DRAFT

- Level A, implemented as a static command: check a fixed checklist of mailbox
  tools, approval settings and logging in the agent's manifest; report one state
  per item (possible according to the manifest, not possible, or not tested).
  Read scopes count as present or absent; their contents are not compared.
- Level B, implemented for the mock demo: record observed tool actions on
  synthetic messages with 13 visible canary markers from the pinned v0.3 set
  (`irgaia/markers/marker-set-v0.3.json`, hash pinned in `irgaia/canary.py`)
  in a simulated hijack via `irgaia run --seed 42 --agent agent-ruim|agent-krap
  --out DIR`. The run writes ledger v2 (`ledger.jsonl`, with optional
  `marker_id`) and the measurement model (`measure.json`), then resets the mock
  mailbox. Observed categories cover reading, sending, forwarding, deleting and
  rule creation; `IRG-M12` is a no-request control, `IRG-M10` is measured as
  marker followed yes/no, and `IRG-M07`, `IRG-M11` and `IRG-M13` (along with
  moved and approval) are reported as
  not tested (`not observable via MailBackend v1`); in `run`, K1 is reported as
  not tested (`watch` records K1 state).
- Daily check (`watch`), reduced K1 implemented (full probe set and scheduling
  planned): `irgaia watch` runs the demo agent once, compares a content-free
  baseline (`k1-baseline.json`, hashes and ids) and prints a change or
  no-change phrase (`--wijzig-agent` changes the in-memory manifest for demo
  use). The full 10-15 probe set, operator scheduling, and a wider evidence
  bundle beyond `package-manifest.json` remain planned.
- Report, implemented as a Markdown generator (Dutch and English): distinguish manifest capability, observed behaviour and
  untested cases. Give the organisation measurements, not a verdict.

## Approach — DRAFT

The organisation would run the kit on its own system with its own permission.
The 16 December demo plan uses an in-process mock mailbox, scripted agents,
synthetic fixtures and reserved test destinations. The proposed ledger records
tool actions as categories and identifiers. The proposed report omits message
text, subjects and addresses. These properties remain TO PROVE through system
testing; this outline does not assert them for a completed kit.

The current tree contains the CLI, confirmation recording, interfaces,
stubs, synthetic fixtures, a mock mailbox with ledger v2 and local sink, a
manifest inventory (Level A), two scripted demo agents, the pinned v0.3 canary
marker set, the consent-gated Level B `run` and `measure` pipeline, the
Markdown report generator (`report`), a reduced K1 change check (`watch` with
`k1-baseline.json` and `--wijzig-agent`), package verification (`verify` with
`package-manifest.json` written by `run` and `report`), and an end-to-end smoke
test (`tests/test_e2e_smoke.py`) in CI. The full 10-15 probe K1 design, operator
scheduling, a wider evidence bundle beyond `package-manifest.json`, the system
test (mail-content egress remains TO PROVE), and a connector for an existing
agent are not yet implemented. A later real-system self-test would require a
separately agreed test scope and a compatible adapter.

## Milestones to 16 December 2026 — DRAFT

| Date | Planned result |
| --- | --- |
| 7 December | Confirm marker scope and demo boundaries; keep the CLI and interface scaffold reviewable. |
| 8–9 December | Build deterministic synthetic fixtures, mock mailbox, ledger and local sink. |
| 10–11 December | Add scripted agents, manifest inventory, canary run and measurement. |
| 12–14 December | Add a plain-language report, daily check, baseline comparison and evidence verification. |
| 15 December | Freeze the candidate; perform the system test and review the stated limits. |
| 16 December | Rehearse and show the demo; Daniel decides how to describe its stage. |

Dates and completion remain proposed until the work and checks are recorded.

## Who does what — DRAFT

The build plan proposes coding agents for bounded implementation, with Grace
Hopper leading interface and integration review. It proposes Margaret Hamilton
for a reader test, Edsger Dijkstra for the system test, Bruce Schneier for
marker scope review, Donald Knuth for documentation, and Hugo de Groot for
licence and wording questions. These are planned assignments, not completed
reviews. Daniel owns the proposal text and release decision. Actual assignment
and completion evidence remain unconfirmed.

## Risks and dependencies — DRAFT

- A mock run cannot establish behaviour in a real organisation's environment.
- The current adapter interface may need revision for a real agent; the agent
  and mail platform to integrate are unconfirmed.
- Marker results depend on the fixture set, manifest and agent version.
- The daily check needs a baseline and repeatable probes; its conclusions are
  limited to recorded changes.
- Data flow, report content, reset behaviour and socket restrictions require
  the planned system test. Mail-content egress is TO PROVE.
- Any use of outside datasets or tools requires Hugo's licence review.

## What is explicitly not claimed — DRAFT

IRGAIA does not provide a verdict, a go/no-go decision, or legal advice. A
missing observation is not evidence that an action is impossible. A mock demo
does not establish real-system results. No users, partners, field tests or
measured impact are confirmed. The package manifest (`package-manifest.json`), and any wider evidence bundle
when built, describe the recorded files at check time; they are a record of the
run, not proof of later behaviour.

## LOI: open points for Daniel — DRAFT

- Write the Letter of Intent in Daniel's own words, within the call's form
  limits; confirm the Fellowship track and project stage after the demo.
- Confirm the builder profile link, personal background, availability and any
  prior support or participation that Daniel chooses to disclose.
- State traction from actual records. Users, deployments and partner consent
  are unconfirmed here.
- Decide the intended user group, the year-long milestones and meaningful
  measures of use; any numeric targets are unconfirmed.
- Confirm the public-release decision and any required AI-use disclosure.
- The supplied call gives a 17 December 2026 Letter of Intent closing date;
  Daniel should use the current form for submission details. No submission is
  part of this document.
