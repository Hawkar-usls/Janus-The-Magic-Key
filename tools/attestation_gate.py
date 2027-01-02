"""Verify externally signed JANUS attestations; no keys are generated or trusted here."""
import base64
import binascii
import json
from datetime import datetime, timezone
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from tools.json_trust_gate import parse_untrusted_json, TrustGateError

EXPECTED_FIELDS = {"schema", "issuer", "repo", "commit", "run_id", "subject_sha256",
                   "decision", "issued_at", "expires_at", "nonce"}
ALLOWED_DECISIONS = {"PASS", "FAIL", "HOLD"}

def canonical_claim_bytes(claims):
    return json.dumps(claims, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")

def verify_attestation(raw: bytes, *, trusted_keys: dict, expected_issuer: str,
                       expected_repo: str, expected_commit: str, expected_run_id: int,
                       expected_subject_sha256: str, seen_nonces: set, now=None):
    """Caller must supply independent trusted public keys and durable replay state.

    Does not mutate seen_nonces: caller must atomically persist nonce before acting.
    """
    doc = parse_untrusted_json(raw)
    if not isinstance(doc, dict) or set(doc) != {"claims", "signature"}:
        raise TrustGateError("invalid attestation envelope")
    claims, signature = doc["claims"], doc["signature"]
    if not isinstance(claims, dict) or set(claims) != EXPECTED_FIELDS:
        raise TrustGateError("invalid attestation claims")
    if any(type(claims[k]) is not str for k in EXPECTED_FIELDS - {"run_id"}):
        raise TrustGateError("invalid claim types")
    if type(claims["run_id"]) is not int:
        raise TrustGateError("invalid run id")
    if claims["schema"] != "JANUS/MAGIC_KEY/ATTESTATION/v1":
        raise TrustGateError("wrong schema")
    if (claims["issuer"], claims["repo"], claims["commit"], claims["run_id"],
        claims["subject_sha256"]) != (expected_issuer, expected_repo, expected_commit,
                                     expected_run_id, expected_subject_sha256):
        raise TrustGateError("attestation context mismatch")
    if claims["decision"] not in ALLOWED_DECISIONS:
        raise TrustGateError("invalid decision")
    if not isinstance(claims["nonce"], str) or not claims["nonce"] or claims["nonce"] in seen_nonces:
        raise TrustGateError("replayed or invalid nonce")
    def timestamp(value):
        if not value.endswith("Z"):
            raise TrustGateError("timestamps must be UTC")
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise TrustGateError("invalid timestamp") from exc
    issued, expires = timestamp(claims["issued_at"]), timestamp(claims["expires_at"])
    now = now or datetime.now(timezone.utc)
    if not issued <= now < expires or (expires - issued).total_seconds() > 3600:
        raise TrustGateError("expired, future or overlong attestation")
    public_key = trusted_keys.get(claims["issuer"])
    if not isinstance(public_key, bytes) or len(public_key) != 32:
        raise TrustGateError("untrusted issuer")
    if not isinstance(signature, str):
        raise TrustGateError("invalid signature")
    try:
        sig = base64.b64decode(signature, validate=True)
        Ed25519PublicKey.from_public_bytes(public_key).verify(sig, canonical_claim_bytes(claims))
    except (ValueError, binascii.Error, InvalidSignature) as exc:
        raise TrustGateError("signature verification failed") from exc
    return claims
