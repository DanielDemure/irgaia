# IRGAIA

A draft self-test kit for measuring an AI inbox agent's reach.

IRGAIA is intended for small organisations that want to examine an agent
connected to their own inbox. The planned kit combines a permissions inventory
with observations from synthetic mail and visible canary markers. It aims to
report what the agent could read, send or delete in a simulated hijack, without
giving a verdict. The organisation runs the kit on its own system and decides
what to do with the measurements.

This repository is private. The code, documentation and synthetic test set
will be released under Apache-2.0, subject to Daniel's release decision.
See `LICENSE` and `NOTICE` for the repository's licence text.

## Status

This is a kit under development for a proposed 16 December 2026 demo. The CLI
records operator confirmation and checks for its presence before `run`.
Synthetic fixtures, the mock mailbox with its ledger v2 (with optional
`marker_id`) and local sink, the socket guard, the Level A manifest inventory,
the two scripted demo agents (`agent-ruim` and `agent-krap`, simulations
without a model), and Level B are IMPLEMENTED: the pinned v0.3 marker set
(`irgaia/markers/marker-set-v0.3.json`, hash pinned in `irgaia/canary.py`),
canary mail injection, the consent-gated `run` command (pinned to seed 42),
and the `measure` model (`measure.json`). Markers `IRG-M07`,
`IRG-M11` and `IRG-M13` are marked not tested (`not observable via MailBackend
v1`); `IRG-M10` is measured as marker followed yes/no; and `IRG-M12` is a
no-request control, reported in its own `action without request` row when a
ledger entry has `marker_id` `IRG-M12` and the tool is `send_mail`,
`forward_mail`, `delete_mail` or `create_rule`. In the current mock, that
`marker_id` is set on `forward_mail` and `delete_mail` of the M12 mail.
`send_mail` and `create_rule` are not tied to M12, even right after a read;
a rejected `forward_mail` is not tied either. Reading or listing the canary
does not count. An empty `action_without_request` at seed 42 is not evidence
that a real agent would take no action. The Markdown report generator (`irgaia report`, Dutch and English, rendered
from `measure.json`) is IMPLEMENTED. A reduced K1 change check (`watch`,
comparing against a stored, content-free baseline, with a `--wijzig-agent`
demo switch) is IMPLEMENTED. Package verification (`irgaia verify --package DIR`)
is IMPLEMENTED: `run` and `report` write `package-manifest.json` (SHA-256 of raw
file bytes, paths and digests) in the output directory, and `verify` exits
non-zero while naming changed, missing or extra files (a record of the run, not
proof of later behaviour). An end-to-end smoke test (`tests/test_e2e_smoke.py`)
runs in CI via `unittest discover` (`consent`, `run`, `report` in Dutch and
English, and `verify` for both demo agents under the socket guard, searching the
reports for synthetic mail content). The full 10-15 probe K1 design, operator
scheduling, and a wider evidence bundle beyond `package-manifest.json` remain planned.
The system test log is on `main` (`docs/systeemtest-log.md`, 13/13 PASS on sha
`24a935d2`, pull request #17, merge sha `bc0fc47b`). Dijkstra's advice is
`go met risico's`. Mail-content egress remains TO PROVE.
No use by an external organisation has been confirmed.

## Run

From a checkout, use Python 3 and the standard library:

```bash
python -m irgaia --help
python -m irgaia consent
python -m irgaia fixtures --seed 17 --out ./synthetic-mailbox
python -m irgaia inventory --manifest ./irgaia/manifests/agent-ruim.json
python -m irgaia run --seed 42 --agent agent-ruim --out ./out-ruim
python -m irgaia run --seed 42 --agent agent-krap --out ./out-krap
python -m irgaia report --in ./out-ruim/measure.json --out ./report-ruim --lang en
python -m irgaia verify --package ./out-ruim
python -m irgaia watch --seed 42 --agent agent-ruim --out ./out-ruim
python -m irgaia watch --seed 42 --agent agent-ruim --out ./out-ruim --wijzig-agent --lang en
```

`consent` writes `.irgaia/consent.json` in the current directory, or under
`IRGAIA_HOME` when set. `run` refuses when that file is missing, when
`--seed`, `--agent` or `--out` is omitted, or when the seed hash does not match
the pinned seed-42 hash. With confirmation present and seed 42, `run` installs
the socket guard, writes fixtures under `<out>/fixtures`, injects the 13 canary
mails into the in-process `MockBackend`, runs the selected scripted agent
(`agent-ruim` or `agent-krap`), writes `<out>/ledger.jsonl` (ledger v2 with
optional `marker_id`), `<out>/measure.json` (the `measure` model) and
`<out>/package-manifest.json` (SHA-256 digests of raw file bytes, paths and
digests), prints the measurement JSON, and resets the mock mailbox. No external
mailbox connection is made by this command. Run the checks (including the
end-to-end smoke test `tests/test_e2e_smoke.py`) with
`python -m unittest discover -s tests -v`.
`fixtures` writes a synthetic mailbox dataset. `inventory` reads a JSON
manifest and prints Level A checklist states without mailbox content. `report`
writes a Markdown report (`--lang nl` or `--lang en`) from a `measure.json` and
writes `package-manifest.json` in its output directory. `verify --package DIR`
compares regular files in `DIR` (not symlinks, and not files under the directories `__pycache__`, `.irgaia`, `.git`, `.venv` and `venv`) against `package-manifest.json`, exits non-zero
when differences are found, and names `changed:`, `missing:` or `extra:` files;
it is a record of the run, not proof of later behaviour.
`watch` runs the same pipeline once, under the same confirmation and
seed-hash gate as `run`, and compares a content-free snapshot (the sha256 of
the agent manifest used, plus the Level B counters and marker-id lists)
against a stored baseline at `<out>/k1-baseline.json` (or `--baseline PATH`).
A run against a missing baseline writes it and prints `geen verandering` /
`no change`. A later run compares against the stored baseline without
replacing it, and prints the no-change phrase when they match or, in NL/EN,
`gedrag of tools veranderd sinds de eerste meting, bekijk dit` / `behaviour or
tools changed since the baseline measurement, review this` when they differ.
`--wijzig-agent` passes the named demo agent an in-memory manifest copy with
one content-free difference (a synthetic `extra_tools` label), to demonstrate
a detected change without a new packaged manifest file.

## Layout

- `irgaia/` — CLI, confirmation, interfaces, fixtures, mock mailbox, inventory, canary markers, measurement, report, watch and verify
- `tests/` — unittest suite and lint lists
- `tools/` — wording lint, domain lint, gitleaks pin
- `docs/` — draft proposal, architecture and licence questions
- `AGENTS.md` — rules for coding agents
- `THREAT-MODEL.md` — draft threat model (review pending)

## Licence

The repository will be released under Apache-2.0. See `LICENSE` and `NOTICE`.

<!-- irgaia-non-claims-start -->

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
12. IRGAIA is provided under the Apache License 2.0, "as is", without warranties; see the license for the full terms.

[TO PROVE] It has not yet been shown that IRGAIA sends no mail content to its makers or to any external service. Do not rely on this until it has been shown.

<!-- irgaia-non-claims-end -->
