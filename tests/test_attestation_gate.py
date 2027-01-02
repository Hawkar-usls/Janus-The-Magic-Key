import base64
import json
import unittest
from datetime import datetime, timezone, timedelta
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from tools.attestation_gate import canonical_claim_bytes, verify_attestation
from tools.json_trust_gate import TrustGateError

class AttestationTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()  # ephemeral test fixture, not a production signer
        self.public = self.key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
        now = datetime(2026, 12, 23, 9, tzinfo=timezone.utc)
        self.now = now
        self.claims = dict(schema="JANUS/MAGIC_KEY/ATTESTATION/v1", issuer="independent-maat",
                           repo="Hawkar-usls/Janus-Demiurge", commit="a"*40, run_id=123,
                           subject_sha256="b"*64, decision="PASS",
                           issued_at=now.isoformat().replace("+00:00","Z"),
                           expires_at=(now+timedelta(minutes=10)).isoformat().replace("+00:00","Z"),
                           nonce="fresh-unique-123")
    def pack(self, claims=None, key=None):
        claims = claims or self.claims
        key = key or self.key
        return json.dumps({"claims":claims,"signature":base64.b64encode(
            key.sign(canonical_claim_bytes(claims))).decode()}).encode()
    def verify(self, raw, **changes):
        opts = dict(trusted_keys={"independent-maat":self.public},
                    expected_issuer="independent-maat",
                    expected_repo="Hawkar-usls/Janus-Demiurge",
                    expected_commit="a"*40, expected_run_id=123,
                    expected_subject_sha256="b"*64,
                    seen_nonces=set(), now=self.now)
        opts.update(changes)
        return verify_attestation(raw, **opts)
    def test_valid_signature(self):
        self.assertEqual(self.verify(self.pack())["decision"],"PASS")
    def test_tampered_decision(self):
        raw = json.loads(self.pack())
        raw["claims"]["decision"] = "FAIL"
        with self.assertRaises(TrustGateError):
            self.verify(json.dumps(raw).encode())
    def test_untrusted_signer(self):
        with self.assertRaises(TrustGateError):
            self.verify(self.pack(key=Ed25519PrivateKey.generate()))
    def test_wrong_commit(self):
        with self.assertRaises(TrustGateError):
            self.verify(self.pack(),expected_commit="c"*40)
    def test_replay(self):
        with self.assertRaises(TrustGateError):
            self.verify(self.pack(),seen_nonces={"fresh-unique-123"})
    def test_expired(self):
        with self.assertRaises(TrustGateError):
            self.verify(self.pack(),now=self.now+timedelta(hours=1))
    def test_self_issued_claim_rejected(self):
        with self.assertRaises(TrustGateError):
            self.verify(self.pack(),trusted_keys={})

if __name__ == "__main__":
    unittest.main()
