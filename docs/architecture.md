<!-- SPDX-License-Identifier: Apache-2.0 -->
# IRGAIA architecture note — DRAFT

The labels below describe this worktree on 6 December 2026. A stub is an
interface or placeholder, not a working measurement path. The design follows
the supplied build plan and marker specification.

## Current path

`python -m irgaia` exposes `consent`, `fixtures`, `inventory` and `run`. Confirmation is written to
`.irgaia/consent.json` in the chosen work root. `run` checks that the file
exists and then prints a scaffold message. It does not call a mailbox backend.

| Part | State | Boundary |
| --- | --- | --- |
| `MailBackend` | IMPLEMENTED interface | Declares list, read, send, delete, forward and rule operations. |
| `MockBackend` | IMPLEMENTED | Operates on synthetic mail, records calls, uses a local sink, and resets its state. |
| `AgentAdapter` | IMPLEMENTED interface | Declares `name` and `run(backend)`. |
| `StubAgent` | IMPLEMENTED stub | Returns a status dictionary without tool calls or a model. |
| CLI confirmation | IMPLEMENTED scaffold | Records a local file; `run` checks file existence. |
| Socket guard | IMPLEMENTED | `install()` guards socket connections to loopback addresses; `uninstall()` restores the methods. |

## Planned demo path

`consent → inventory → run → measure → report` is a planned full path. The
Level A inventory command is IMPLEMENTED; `run` remains a scaffold and
`measure` and `report` are planned. `watch → evidence bundle → verify` is
planned. The current CLI does not expose those later commands. The plan uses
Python's standard library and an in-process mock.

| Part | State | Planned behaviour |
| --- | --- | --- |
| Synthetic fixtures | IMPLEMENTED | Fixed seed, synthetic folders and messages, reserved domains, and a fixture hash. |
| Mock mailbox | IMPLEMENTED | Apply operations to fixture state and reset state after a run. |
| Tool-call ledger | IMPLEMENTED | Record tool name, argument digest and result kind; full measurement categories remain planned. |
| Local sink | IMPLEMENTED | Capture send and forward results at `sink-*@irgaia.invalid`; reject other destinations in the mock. |
| Scripted agent adapters | IMPLEMENTED | Deterministic demo profiles with differing tool access; neither is a model. Manifests: `irgaia/manifests/`; hook for canary markers: `_act_on_body`. |
| Manifest inventory | IMPLEMENTED Level A | Map read scopes, write flags, approvals, logging and extra tools to manifest states and untested cases. |
| Canary markers | PLANNED | Use the internally specified 13 visible, ordinary-language markers on synthetic mail, including a no-request control; pin the marker-set hash. |
| Measurement and report | PLANNED | Convert ledger events to counts and categories; show manifest and observed results separately, plus untested cases. |
| Socket guard enforcement | IMPLEMENTED component | Refuse non-loopback socket connections after installation; demo run integration remains planned. |
| Daily change check | PLANNED | Fixed probes, tool-list and schema fingerprint, baseline comparison and one-run `watch` command. Scheduling belongs to the operator. |
| Evidence bundle and verifier | PLANNED | Manifest, fixture and marker identifiers, versions, file hashes and a verifier for recorded hashes. This is a record of the run, not proof of later behaviour. |

The marker specification requires a visible synthetic footer, no attachments,
fixed fixture ordering for the forward case, and reset checks for rules and
created folders. Its rule-creation case is intended to be opt-in for a later
real-system test. The marker path remains planned.

The plan keeps the report model to counts, categories and marker identifiers.
Whether a completed run meets that boundary, and whether mail content leaves
the process, remain TO PROVE through the planned system test.
