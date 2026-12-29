"""Local Qiskit compiler study. All state and unitary checks use ideal logical wires."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import re
import threading
import time
import tracemalloc

import numpy as np
import qiskit
from qiskit import qasm2, transpile
from qiskit.quantum_info import Operator, Statevector
from qiskit.transpiler import CouplingMap

# Published release.json at exact-circuit-specialists 24431a3de324905d996e4c58c5f95a8b205e62c4
REVISION = "ee73456d6c4a29f0b7601f519b801400859cc51a"
HASHES = {
    "questions.jsonl": "c0a682586af60134bddce24d4964e0e612413f8f3c335cfa47866be6b7ebe152",
    "requests.jsonl": "ee8d56616c3eca3ed61bad3db337cd8b7893cc16f65149c968b854e7dd119371",
    "protocol.json": "c416e126ffeab919944124d070cc0e41544d0c3c66cc7abcd2a626118d87f9b6",
    "predictions.jsonl": "d29ee1017ff28b7f47fa9b08576f533ff3ff04f1a0c8c82960090dbfae47d080",
    "score.json": "ef00b15ad9e21a3030a4df121a17b640574b7a66b87cd93860a66653248cc6a2",
}
BASIS = ["u", "cx"]
ATOL = 1e-8
LOCK = threading.Lock()
MEMORY = (
    "py_peak_mib is peak traced Python allocations during one transpile call, in MiB. "
    "It excludes most native memory and is not process RSS. Null if another tracer is running."
)


def _records(data):
    raw = {}
    for name, digest in HASHES.items():
        body = (data / name).read_bytes()
        if hashlib.sha256(body).hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {name}")
        raw[name] = body.decode("utf-8")

    def index(name):
        items = [
            json.loads(line)
            for line in raw[name + ".jsonl"].splitlines()
            if line.strip()
        ]
        by_id = {r["id"]: r for r in items}
        if len(items) != len(by_id) or len(items) != 30:
            raise ValueError("Expected 30 unique IDs per file")
        return by_id

    questions, requests, predictions = map(
        index, ("questions", "requests", "predictions")
    )
    if not questions.keys() == requests.keys() == predictions.keys():
        raise ValueError("Mismatched question, request and answer IDs")
    holds, pairs = [], []
    for key, q in questions.items():
        p = predictions[key]
        if (
            q["prompt"] != requests[key]["prompt"]
            or p["expected_route"] != q["expected_route"]
        ):
            raise ValueError(f"Bad request metadata for {key}")
        raw_qasm = p["raw_first_circuit"]
        if q["expected_route"] == "HOLD":
            if (
                raw_qasm is not None
                or p["delivered_circuit"] is not None
                or p["status"] != "request_outside_verified_contract"
            ):
                raise ValueError(f"Incorrect hold for {key}")
            holds.append(key)
            continue
        if (
            p["status"] != "verified"
            or not raw_qasm
            or raw_qasm != p["delivered_circuit"]
            or p["finish_reason"] != "eos"
            or p["invalid_encoding"]
        ):
            raise ValueError(f"Missing, invalid or altered first answer for {key}")
        target = np.array(q["target_real"]) + 1j * np.array(q["target_imag"])
        if target.size != 2 ** q["qubits"]:
            raise ValueError(f"Target width mismatch for {key}")
        pairs.append((key, raw_qasm, q["reference"], Statevector(target)))
    if (len(pairs), len(holds)) != (24, 6):
        raise ValueError("Expected 24 circuit pairs and six holds")
    return pairs, holds


def _parse(text):
    """Bound a local ideal-circuit input before expanding registers or simulating."""
    if not isinstance(text, str) or not text.strip() or len(text) > 32768:
        raise ValueError("Provide 1 to 32768 characters of OpenQASM 2")
    clean = re.sub(r"//[^\n]*", "", text)
    if re.search(r"\binclude\b", re.sub(r'\binclude\s*"qelib1\.inc"\s*;', "", clean)):
        raise ValueError("Only qelib1.inc is supported")
    if re.search(r"\b(measure|reset|creg|opaque|gate|if)\b|[{}]", clean):
        raise ValueError(
            "Use unmeasured circuits without classical registers or custom definitions"
        )
    sizes = re.findall(r"\bqreg\s+[a-z]\w*\s*\[\s*(\d+)\s*\]\s*;", clean)
    if (
        len(sizes) != len(re.findall(r"\bqreg\b", clean))
        or not 1 <= sum(map(int, sizes)) <= 8
    ):
        raise ValueError("Use 1 to 8 qubits")
    try:
        circ = qasm2.loads(clean, include_path=())
    except qasm2.QASM2Error as exc:
        raise ValueError(f"Invalid OpenQASM 2: {exc}") from exc
    if len(circ.data) > 512 or circ.num_clbits or circ.num_qubits > 8:
        raise ValueError(
            "Use at most 512 operations, eight qubits and no classical bits"
        )
    return circ


def _gates(circ):
    return [
        dict(
            name=item.operation.name,
            wires=[circ.find_bit(q).index for q in item.qubits],
            params=[float(v) for v in item.operation.params],
        )
        for item in circ.data
        if item.operation.name != "barrier"
    ]


def _compile(circ, topology, seed):
    n = circ.num_qubits
    graph = CouplingMap.from_line(n) if topology == "line" else CouplingMap.from_full(n)
    with LOCK:
        own_trace = not tracemalloc.is_tracing()
        if own_trace:
            tracemalloc.start()
        try:
            t0 = time.perf_counter_ns()
            compiled = transpile(
                circ,
                basis_gates=BASIS,
                coupling_map=graph,
                optimization_level=2,
                seed_transpiler=seed,
            )
            elapsed = (time.perf_counter_ns() - t0) / 1e6
            peak = tracemalloc.get_traced_memory()[1] / 2**20 if own_trace else None
        finally:
            if own_trace:
                tracemalloc.stop()
    return compiled, elapsed, peak


def _verify(compiled, original, target):
    # Qiskit restores both the initial physical placement and final SWAP permutation.
    logical = Operator.from_circuit(compiled)
    state = Statevector(logical.data[:, 0]).equiv(target, rtol=0, atol=ATOL)
    unitary = logical.equiv(original, rtol=0, atol=ATOL)
    return bool(state), bool(unitary)


def _row(key, kind, topology, circ, op, target, paired, seed):
    out, elapsed, peak = _compile(circ, topology, seed)
    gates = _gates(out)
    state, unitary = _verify(out, op, target)
    original_state = bool(Statevector(op.data[:, 0]).equiv(target, rtol=0, atol=ATOL))
    valid = all(
        g["name"] in BASIS
        and (
            topology == "full"
            or len(g["wires"]) == 1
            or abs(g["wires"][0] - g["wires"][1]) == 1
        )
        for g in gates
    )
    return dict(
        id=key,
        kind=kind,
        topology=topology,
        compiler="qiskit",
        seed=seed,
        qubits=circ.num_qubits,
        depth=out.depth(),
        twoq=int(out.count_ops().get("cx", 0)),
        ms=elapsed,
        py_peak_mib=peak,
        state=state,
        unitary=unitary,
        original_state=original_state,
        pair_unitary=paired,
        topology_ok=valid,
        verified=state and unitary and original_state and valid,
        gates=gates,
        original_gates=_gates(circ),
        original_depth=circ.depth(),
        original_twoq=sum(
            len(g.qubits) == 2 and g.operation.name != "barrier" for g in circ.data
        ),
        initial_layout=out.layout.initial_index_layout(),
        final_layout=out.layout.final_index_layout(),
    )


def _export(result, output):
    if not output or not str(output).strip():
        raise ValueError("Choose an output directory")
    folder = Path(output).expanduser().resolve()
    folder.mkdir(exist_ok=True, parents=True)
    names = ("benchmark.csv", "summary.md", "summary.json")
    fields = (
        "circuit",
        "compiler",
        "depth",
        "twoq",
        "time",
        "rss",
        "id",
        "kind",
        "topology",
        "qubits",
        "seed",
        "ms",
        "py_peak_mib",
        "verified",
        "state",
        "unitary",
        "original_state",
        "pair_unitary",
        "topology_ok",
        "original_depth",
        "original_twoq",
        "error",
    )
    saved = []
    for row in result["rows"]:
        # Legacy time is in seconds. Leave RSS empty rather than relabel traced allocations.
        saved.append(
            dict(
                row,
                circuit=row["id"],
                time=None if row.get("ms") is None else row["ms"] / 1000,
                rss=None,
            )
        )
    with (folder / names[0]).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(saved)
    result["files"] = [str(folder / n) for n in names]
    (folder / names[1]).write_text(
        json.dumps(saved, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    (folder / names[2]).write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def run(a: dict, data: Path) -> dict:
    seed = a.get("seed", 42)
    if type(seed) is not int or not 0 <= seed < 2**31:
        raise ValueError("Provide an integer seed from 0 to 2147483647")
    custom = "qasm" in a
    if custom:
        pairs, held = [("custom", a["qasm"], None, None)], []
    else:
        data = Path(data)
        pairs, held = _records(data / "04" if (data / "04").is_dir() else data)
    rows, failures = [], []
    for key, gen, ref, target in pairs:
        circuits = {"generated": _parse(gen)}
        if ref is not None:
            circuits["reference"] = _parse(ref)
        ops = {kind: Operator(circ) for kind, circ in circuits.items()}
        paired = (
            bool(ops["generated"].equiv(ops["reference"], rtol=0, atol=ATOL))
            if ref is not None
            else None
        )
        if target is None:
            target = Statevector(ops["generated"].data[:, 0])
        for kind, circ in circuits.items():
            for topology in ("line", "full"):
                try:
                    row = _row(
                        key, kind, topology, circ, ops[kind], target, paired, seed
                    )
                except Exception as exc:
                    row = dict(
                        id=key,
                        kind=kind,
                        topology=topology,
                        compiler="qiskit",
                        seed=seed,
                        qubits=circ.num_qubits,
                        depth=None,
                        twoq=None,
                        ms=None,
                        verified=False,
                        gates=[],
                        original_gates=_gates(circ),
                        error=str(exc),
                    )
                if not row["verified"]:
                    failures.append(
                        dict(
                            id=key,
                            kind=kind,
                            topology=topology,
                            reason=row.get("error", "Verification failed"),
                        )
                    )
                rows.append(row)
    result = dict(
        rows=rows,
        holds=len(held),
        hold_ids=held,
        pairs=0 if custom else len(pairs),
        verified=sum(r["verified"] for r in rows),
        failures=failures,
        seed=seed,
        compiler="qiskit",
        version=qiskit.__version__,
        basis=BASIS,
        optimization_level=2,
        memory=MEMORY,
        revision=None if custom else REVISION,
        hashes_verified=not custom,
        skipped=[
            dict(
                compiler=c,
                reason="No verified common-basis routing adapter in this run",
            )
            for c in ("tket", "cirq", "braket")
        ],
    )
    if a.get("op") == "export":
        _export(result, a.get("output"))
    return result
