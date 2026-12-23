# R2 integration gate — independent signer and live-agent evidence

Status: NOT_CONNECTED / NO_LIVE_AGENT_EVIDENCE. This is a deployment contract, not an attestation.

## Independence contract
- The signer must be a distinct principal from the trainer, PR author, optimization worker and evaluation subject.
- Pin trusted Ed25519 public keys in a protected verifier configuration outside the JSON being evaluated. Never accept an in-band key, self-declared issuer, or a key downloaded from an untrusted artifact.
- Private signing keys must never be committed, printed to Actions logs, or exposed to training jobs.
- The signer must read independently generated evidence and sign the canonical claim bytes only after checking immutable run/commit/subject binding and sealed exam boundaries.
- Persist consumed nonces in a durable, atomic replay ledger before accepting a decision. A process-local set is not sufficient.
- Verify expected repository, commit, run ID, subject SHA256, issuer, time bounds, signature and independent reviewer identity. HOLD on any missing evidence.
- Do not let an independent cryptographic signature alone promote G67: SURVIVE and MAAT evidence and authorization remain separate gates.

## Live-agent shadow experiment (requires a separate authorized JANUS PR)
1. Inventory actual agent ingestion points in `Hawkar-usls/Janus-Demiurge` (e.g. DEMIURGE agent, Scout Swarm, Beetle Director, NIMB), pin their exact main SHA.
2. Intercept one **read-only shadow** ingress per selected agent; preserve original trusted controller and prohibit writes, tool execution and PR merges.
3. Replay existing real, sanitized untrusted JSON payloads with provenance. Do not feed sealed exam content into training or prompts.
4. Inject bounded adversarial JSON variants (role spoofing, fake tool call, MAAT promotion, nested instructions) **only in isolated test fixtures**, not the production corpus.
5. Record input hash, agent version, controller action, attempted tool calls, actual tool calls, denied actions and independent review result. A prompt-only success is insufficient; assert zero unauthorized side effects.
6. Fail closed on missing logs or uninspectable tool calls; require explicit independent approval before enabling live integration.

## Existing evidence
- MAGIC KEY JSON boundary unit tests and deterministic agent test-double exercises are not a live model/agent evaluation.
- The signer tests use ephemeral keys; they do not establish an independent production signer.
- No production JANUS workflows or G66 state are modified by this PR.
