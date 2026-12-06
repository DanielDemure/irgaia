# Agent rules for this repository

<!-- SPDX-License-Identifier: Apache-2.0 -->

Coding agents follow these rules when they change this tree.

- Work on a branch named `agent/<name>/<task>`. Do not push to `main`.
  Open a pull request and wait; Daniel merges after review.
- One pull request per task.
- Do not add network code except loopback.
- Do not use real mail, real credentials or production data. Use
  synthetic test mail and destinations under `.invalid` or `.test`.
- Do not add a third-party dependency without written agreement from
  Grace Hopper (Lead Developer). The kit and its tests stay on the
  Python standard library (`unittest` for tests).
- The wording lint reads `tests/wordlist.txt`. Do not use those terms
  in code or docs, except inside a marked non-claims block, in that
  list file, or as the single allowlisted sentence in
  `tests/word-allowlist.json`.
- Put no secrets in files, prompts, logs or workflow definitions.
- CI must stay free of `pull_request_target` and of repository secrets.
  Workflow `permissions` stay at `contents: read` unless a later
  change is agreed.
- Actions are pinned to a commit SHA. The gitleaks binary is pinned
  by version and checksum in `tools/gitleaks-pin.txt`.
- Pull request checklist: tests, no mail content in the tree, no
  network beyond loopback, wording lint clean, licence rule observed.

The branch name `feat/skeleton-ci` was set for this skeleton
milestone. Later work follows `agent/<name>/<task>`.
