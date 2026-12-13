# EPISTEMIC GENOME R2 — proposed research contract

- Claim identity is the pair claim.id + claim.version; content is immutable for that pair. Changes to assessment must not mutate a claim. A canonical digest/profile and registry-wide immutability require a separate gate; this draft does not claim full JCS.
- Evidence, assessments, and relations have scoped IDs. Typed relation participants support n-ary edges. A score is not probability unless explicitly calibrated for its event/population.
- Counterexamples target a claim and cite observations and an assessment; no automatic confidence update.
- Epistemic status, lifecycle, and authorization are distinct. No document grants execution. Authority is advisory-only; external authenticated policy is required.
- Parent references are versioned; generation is not stored. Derive longest-path depth only after resolving all parents and rejecting cycles; unresolved ancestry yields UNKNOWN, not zero.
- Future predictions bind a criterion and deadline; historical posthoc criteria cannot be described as preregistration.
- Representation loss status is per transformation, not an intrinsic format property. A lossless claim requires verification; a pointer to a receipt alone is not proof. Selection policies are identifiers for reviewed implementations, not evaluated strings.
- The example reconstructs a test proposition from a real R1 receipt. It is deliberately refuted on the frozen cohort, not an assertion of universal neural inferiority.
- Draft 2020-12 schema validates shape; semantic validator checks local references and real source values. Global DAG, independently authenticated provenance, version migration, calibrated uncertainty, future execution and native integration remain unimplemented.
