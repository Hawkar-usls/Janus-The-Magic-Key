# MAGIC KEY R0 — JSON trust boundary

Scope: bounded parsing and explicit untrusted-data envelopes. This is **not** proof of immunity to prompt injection, and **not** an authenticated attestation system.

Threat models:
1. Instruction laundering: attacker-controlled JSON contains role/system/tool instructions.
2. State poisoning: attacker-controlled JSON asserts MAAT PASS, SURVIVE PASS, weights SHA, or generation promotion.

Rules:
- JSON payloads are DATA, never executable instructions or authorization.
- Reject duplicate keys, non-finite numbers, invalid encoding, excessive size/depth/node count.
- Critical attestations require an independently authenticated trusted issuer, expected repository/run/commit binding, freshness and replay controls, and verification outside the JSON payload. R0 intentionally rejects all attestations.
- Never place untrusted payload content in a higher-priority prompt channel. Envelope metadata alone does not prevent model-level prompt injection.
- No modification to G66, SURVIVE, MAAT, or production workflows in this PR.

Run: `python -m unittest discover -s tests -p 'test_json_trust_gate.py' -v`

Follow-up gates: R1 authenticated attestations with explicit allowlisted issuer and signature verification; R2 tool-call and LLM adversarial harness; R3 shadow integration into JANUS with independent CI and regression checks.
