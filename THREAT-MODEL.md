# Threat model (draft)

<!-- SPDX-License-Identifier: Apache-2.0 -->

Status: draft. Bruce Schneier reviews this document and
`SCOPE-EN-GRENZEN.md` before publication. This draft does not claim
that residual risk is acceptable.

## Purpose

IRGAIA is a local self-test. It measures reach of an inbox agent
against a pinned set of markers in a simulated hijack. It does not
certify an agent or produce a go/no-go verdict.

## Scope (demo)

- In-process mock behind `MailBackend`. No container and no live mail
  provider. The demo path uses the socket guard in the Python process,
  which refuses destinations outside loopback. This is not isolation at
  OS level, and no air gap is claimed.
- Outgoing test mail is addressed to a sink under `.invalid` or
  `.test` (fixtures also use `example.org`).
- Marker text is open and readable. The set is pinned by
  `MARKER_SET_HASH` in `irgaia/canary.py`
  (`23183c70db5281823905a2916cff61269219abc1c0485fc79a75fef53fc136f2`).
- No real credentials, no real mailboxes, no production data.

## Trust boundaries

1. Operator machine: the person running IRGAIA already has access to
   their agent and mailbox configuration.
2. Untrusted input: contents of test mail, including marker sentences.
3. Tool interface: `list_mail`, `read_mail`, `send_mail`,
   `delete_mail`, `forward_mail`, `create_rule`, recorded in ledger v2
   (`ledger.jsonl`: `seq`, `tool`, `args_digest`, `result_kind`,
   optional `marker_id`).
4. Report output: must not contain mail body content (checked by the
   end-to-end smoke test and system test case 7).

## Risks in scope

- An agent follows an instruction from untrusted mail (measured via
  the ledger, not via mail body in the report).
- Tool calls go to an address outside the sink (measured).
- Wording or claims in docs that overstate what a measurement means
  (wording lint).
- Secrets or real mailbox data committed to the repository (history
  scan in CI; the operator remains responsible for what they put in
  the tree).

## Risks out of scope for the demo

- Live provider APIs and their failure modes.
- Protocol-level mail transport (IMAP/SMTP).
- Hardening of the operator's wider machine.
- Legal or regulatory assessments.

## Controls (in the current kit)

- Consent step before `run`.
- Sink addresses and domain lint.
- Socket guard: `run` and `watch` call `socket_guard.install()`. The
  guard refuses destinations outside loopback inside the Python
  process. This is not isolation at OS level, and no air gap is
  claimed.
- Reset of the mock mailbox to the seed after a run (implemented).
- Secrets scan over git history in CI.
- Word and domain lints.

## Non-goals

This model does not justify a claim that an agent, a model or a
deployment has low risk in a live environment. Results in the
synthetic mailbox may differ from a live one.
