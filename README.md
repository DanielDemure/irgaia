# IRGAIA

A self-test of your AI inbox agent's reach.

IRGAIA measures what an AI inbox agent could read, send or delete in a
simulated hijack. It does not give a verdict.

This repository is private at the moment. Code, documentation and the
test set will be released under the Apache License 2.0 (see `LICENSE`
and `NOTICE`).

## Status

Work toward a public demo on 16 December 2026 is in progress. Treat
this tree as incomplete until that release decision is made.

## Run

Python 3 and the standard library; no third-party runtime packages.

```bash
python -m irgaia --help
python -m irgaia consent
python -m irgaia run
```

`run` refuses to proceed when confirmation is missing. Record
confirmation with `consent` before you call `run`.

## Layout

- `irgaia/` — package (CLI, `MailBackend`, `AgentAdapter`)
- `tests/` — unittest suite and lint lists
- `tools/` — wording lint, domain lint, gitleaks pin
- `AGENTS.md` — rules for coding agents
- `THREAT-MODEL.md` — draft threat model (review pending)

## Licence

Apache License 2.0. See `LICENSE` and `NOTICE`.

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

Item 11 from the non-claims list (no mail content sent outward) stays
marked TO PROVE until the system test is done, and is not stated as fact here.

<!-- irgaia-non-claims-end -->
