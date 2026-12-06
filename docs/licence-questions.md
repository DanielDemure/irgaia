<!-- SPDX-License-Identifier: Apache-2.0 -->
# Licence questions for Hugo — DRAFT

These names come from the supplied plans and landscape notes. They are
questions about possible later work, not dependencies or material included in
this repository. No third-party code, test set or text is incorporated here.

| Name | Possible use | Why Hugo needs to check |
| --- | --- | --- |
| AgentDojo | Possible later test-set bridge | Dataset and task terms may differ from the framework's terms; external-agent fit is unconfirmed. |
| garak | Possible later probe bridge | Confirm terms for any code or probe content before reuse. |
| Promptfoo | Possible later evaluation bridge | Confirm terms for program code, examples and test content separately. |
| PyRIT | Possible later evaluation bridge | Confirm the intended upstream project and terms for any copied examples or test content. |
| Snyk agent-scan | Optional later configuration check | Review service terms and data transfer implications before any integration; a token-based service is outside the demo. |
| Langfuse | Possible later report or trace bridge | Check the terms for the exact component and edition; the supplied research distinguishes core and enterprise paths. |
| Phoenix | Landscape comparison, excluded from demo | The supplied plan flags a licence restriction; check any proposed later use before reconsidering it. |
| attest | Landscape comparison, excluded from demo | The supplied plan records unclear or restrictive terms. |
| btsouth/model-canary | Landscape comparison, excluded from demo | The supplied plan found no licence grant. |
| OpenAI Evals datasets | Possible later evaluation material | The supplied research notes separate dataset terms; inspect each selected dataset. |
| MET / model-equality-testing and B3IT | Method references for the daily check | Research-code terms were unconfirmed in the supplied notes; distinguish method discussion from code reuse. |
| ai-agent-security-toolkit and agent-email-guard | Possible later local test bridges | Check code, scenario and fixture terms separately before reuse. |
| imap-mcp and agent-cognicheck | Possible later connector or inventory references | Confirm the exact repository and terms before any integration; several projects share similar names. |
| Vigil / agentware | Landscape comparison | The supplied research could not confirm a licence file for the named repository. |
| External research papers and call text | Background for Daniel's proposal | Confirm quotation and reuse permissions before reproducing passages or figures. |
| IRGAIA documentation and synthetic fixture set | Proposed release material | Confirm the chosen Apache-2.0 scope, provenance of generated content, and any Mozilla licence requirements before release. |

The demo plan uses repository-authored synthetic fixtures and Python's standard
library. No item above is needed to run the current scaffold.
