"""Read-only verification of frozen historical Git blob identities."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    index = json.loads((ROOT / "heritage/INDEX.json").read_text(encoding="utf-8"))
    imported = [r for r in index["records"] if r["local_path"] is not None]
    if not imported:
        raise SystemExit("No imported records")
    results = []
    for record in imported:
        path = (ROOT / record["local_path"]).resolve()
        if not path.is_relative_to(ROOT / "heritage/original"):
            raise SystemExit("Unsafe archive path")
        raw = path.read_bytes()
        actual = hashlib.sha1(f"blob {len(raw)}\\0".replace("\\0", "\0").encode() + raw).hexdigest()
        results.append({"name": record["name"], "match": actual == record["git_blob_sha"] and len(raw) == record["bytes"]})
    print(json.dumps({"kind": "HERITAGE_INTEGRITY_ONLY", "indexed": len(index["records"]), "imported": len(imported), "passed": sum(r["match"] for r in results), "results": results}, indent=2))
    return 0 if all(r["match"] for r in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
