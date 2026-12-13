"""Finite exact representation benchmark on observed DEMIURGE Actions records.
Uses historical R1 Mgr unmodified. No network, no execution of input data.
"""
import hashlib
import itertools
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "heritage/executable"))
from mk_bceg_r1_scale_order import Mgr

def verify_source():
    manifest = json.loads((ROOT / "heritage/EXECUTABLE_INDEX.json").read_text())
    for r in manifest["records"]:
        if r["local_path"]:
            raw = (ROOT / r["local_path"]).read_bytes()
            h = hashlib.sha1(b"blob " + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()
            if h != r["sha"] or len(raw) != r["size"]:
                raise ValueError("Source integrity failed")

def compile_truth(bits, order):
    mgr = Mgr(order)
    def build(level, ids):
        vals = [bits[i] for i in ids]
        if all(v == vals[0] for v in vals):
            return int(vals[0])
        var = order[level]
        return mgr.mk(var, build(level + 1, [i for i in ids if not (i >> (var-1)) & 1]),
                      build(level + 1, [i for i in ids if (i >> (var-1)) & 1]))
    return mgr, build(0, list(range(len(bits))))

def main():
    verify_source()
    path = ROOT / "data/demiurge_runs_snapshot.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["observations"]
    n = len(rows)
    assert 2 <= n <= 64 and len({r["id"] for r in rows}) == n
    width = math.ceil(math.log2(n))
    domain = 1 << width
    fields = ("name", "status", "conclusion", "event")
    predicates = [(f, v) for f in fields for v in sorted({r[f] for r in rows}, key=lambda v: json.dumps(v))]
    tables = [[i < n and rows[i][f] == v for i in range(domain)] for f, v in predicates]
    tables.append([i < n for i in range(domain)])
    fixed = tuple(range(1, width+1))
    orders = list(itertools.permutations(fixed))
    results = []
    for order in orders:
        start = time.perf_counter_ns()
        nodes = 0
        checks = 0
        for bits in tables:
            mgr, root = compile_truth(bits, order)
            nodes += len(mgr.reachable(root))
            for i, expected in enumerate(bits):
                assignment = {v: bool(i & (1 << (v-1))) for v in fixed}
                if mgr.eval(root, assignment) != expected:
                    raise AssertionError("Semantic mismatch")
                checks += 1
        results.append({"order": order, "nodes": nodes, "checks": checks, "elapsed_ns_including_verification": time.perf_counter_ns()-start})
    baseline = results[0]
    best = min(results, key=lambda r: (r["nodes"], r["order"]))
    result = {"status":"PASS_FINITE_EXACT_QUERY_REPLAY", "source":data["source_repository"],
        "snapshot_sha256":hashlib.sha256(path.read_bytes()).hexdigest(), "observed_runs":n,
        "predicates":len(tables), "orders_tested":len(results),
        "semantic_checks":sum(r["checks"] for r in results), "semantic_mismatches":0,
        "fixed_order":baseline, "best_observed_order":best,
        "total_search_and_verification_ns":sum(r["elapsed_ns_including_verification"] for r in results),
        "node_reduction_fraction":(baseline["nodes"]-best["nodes"])/baseline["nodes"] if baseline["nodes"] else None,
        "limitations":["in-sample exhaustive order selection", "node count excludes record ID mapping and raw payload", "not a storage compression or end-to-end acceleration claim", "no neural training or prospective prediction", "finite observed status queries only"]}
    print(json.dumps(result, indent=2))
if __name__ == "__main__":
    main()
