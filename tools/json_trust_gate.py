"""MAGIC KEY R0: fail-closed JSON data boundary (not an LLM jailbreak guarantee)."""
import json
import math
from typing import Any

MAX_BYTES = 65536
MAX_DEPTH = 16
MAX_NODES = 4096

class TrustGateError(ValueError):
    pass

def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise TrustGateError("duplicate JSON key")
        result[key] = value
    return result

def _reject_constant(value):
    raise TrustGateError("non-finite JSON number")

def parse_untrusted_json(raw: bytes) -> Any:
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise TrustGateError("input must be bounded bytes")
    try:
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                            parse_constant=_reject_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise TrustGateError("invalid JSON") from exc
    count = 0
    def check(obj, depth):
        nonlocal count
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise TrustGateError("JSON complexity limit exceeded")
        if isinstance(obj, dict):
            for key, value in obj.items():
                check(value, depth + 1)
        elif isinstance(obj, list):
            for value in obj:
                check(value, depth + 1)
        elif isinstance(obj, float) and not math.isfinite(obj):
            raise TrustGateError("non-finite number")
    check(parsed, 0)
    return parsed

def data_envelope(raw: bytes) -> dict:
    """Explicitly mark parsed content as data; NEVER use it as an instruction source."""
    return {"trust_level": "UNTRUSTED_DATA", "authority": "NONE",
            "payload": parse_untrusted_json(raw)}

def validate_attestation(raw: bytes) -> None:
    """No JSON-only self-attestation is sufficient for generation/MAAT promotion."""
    parse_untrusted_json(raw)
    raise TrustGateError("independent authenticated attestation required")
