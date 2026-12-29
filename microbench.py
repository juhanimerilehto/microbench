#!/usr/bin/env python3
"""Legacy compiler fixtures with routing and unitary checks. RSS is process MiB after compilation."""

from __future__ import annotations
import argparse, csv, json, time
from pathlib import Path
from typing import Callable, Dict
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.random import random_circuit
from qiskit.circuit.library import QFT
import numpy as np

# ────────────────────────────────────────────────────────────────────────
# Circuit corpus – all guaranteed to work on stock Qiskit
# ────────────────────────────────────────────────────────────────────────
CIRCUIT_FACTORY: Dict[str, Callable[[], QuantumCircuit]] = {
    # 4‑qubit ripple‑carry adder (proper implementation)
    "ripple_adder": lambda: _create_ripple_adder(),
    "qft_5": lambda: QFT(5).decompose(),
    "grover_3": lambda: _create_grover_3(),
    "hea_8": lambda: _create_hea_8(),
    "rand_cliff_8": lambda: random_circuit(
        8, depth=15, measure=False, seed=123, max_operands=2
    ),
    "mod_mult_7": lambda: _create_mod_mult_7(),
}


def _create_ripple_adder():
    """Create a proper 4-qubit ripple-carry adder circuit"""
    qc = QuantumCircuit(4)
    # a0, a1, b0, b1 where we compute a + b
    # Half adder for LSB
    qc.cx(0, 2)  # a0 XOR b0
    qc.ccx(0, 1, 3)  # carry from a0 AND b0 (using ancilla)
    # Full adder for MSB
    qc.cx(1, 3)  # a1 XOR carry
    qc.cx(2, 3)  # result XOR b1
    qc.ccx(1, 2, 0)  # generate carry out
    qc.cx(3, 0)  # final carry
    return qc


def _create_grover_3():
    """Create proper 3-qubit Grover's algorithm circuit"""
    qc = QuantumCircuit(3)
    # Initialize superposition
    qc.h([0, 1, 2])
    # Oracle: mark |111⟩ state
    qc.ccx(0, 1, 2)
    qc.z(2)
    qc.ccx(0, 1, 2)
    # Diffusion operator
    qc.h([0, 1, 2])
    qc.x([0, 1, 2])
    qc.ccx(0, 1, 2)
    qc.z(2)
    qc.ccx(0, 1, 2)
    qc.x([0, 1, 2])
    qc.h([0, 1, 2])
    return qc


def _create_hea_8():
    """Create proper 8-qubit Hardware Efficient Ansatz"""
    qc = QuantumCircuit(8)
    # Layer 1: RY rotations
    for i in range(8):
        qc.ry(np.pi / 4 * (i + 1), i)
    # Layer 1: entangling gates
    for i in range(0, 8, 2):
        qc.cx(i, (i + 1) % 8)
    # Layer 2: RY rotations
    for i in range(8):
        qc.ry(np.pi / 3 * (i + 1), i)
    # Layer 2: entangling gates (shifted)
    for i in range(1, 8, 2):
        qc.cx(i, (i + 1) % 8)
    return qc


def _create_mod_mult_7():
    """Create 7-qubit modular multiplication circuit"""
    qc = QuantumCircuit(7)
    # Simple modular multiplication by 2 mod 7 using 7 qubits
    # Input in qubits 0-2, ancilla in 3-6
    qc.h([0, 1, 2])  # Initialize input
    # Multiply by 2 (left shift)
    qc.cx(0, 3)  # Copy LSB to ancilla
    qc.cx(1, 4)  # Copy middle bit
    qc.cx(2, 5)  # Copy MSB
    # Add modular reduction logic
    qc.ccx(5, 4, 6)  # Detect if >= 4
    qc.cx(6, 3)  # Subtract 7 if needed
    qc.cx(6, 4)
    qc.cx(6, 5)
    qc.x(6)
    # Copy result back
    qc.cx(3, 0)
    qc.cx(4, 1)
    qc.cx(5, 2)
    return qc


# ────────────────────────────────────────────────────────────────────────
# Keep the six original fixtures. Both paths use the same final Qiskit
# routing stage, so label tket as a preprocessing pass, not an independent router.
from qiskit import qasm2
from qiskit.quantum_info import Operator
from qiskit.transpiler import CouplingMap
import psutil


def compile_path(original, name, topology, seed):
    c = original
    if name == "tket+qiskit":
        from pytket.passes import FullPeepholeOptimise
        from pytket.qasm import circuit_from_qasm_str, circuit_to_qasm_str

        src = transpile(original, basis_gates=["cx", "u3"], optimization_level=0)
        tk = circuit_from_qasm_str(qasm2.dumps(src))
        FullPeepholeOptimise().apply(tk)
        tk.replace_implicit_wire_swaps()
        c = qasm2.loads(
            circuit_to_qasm_str(tk),
            custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS,
        )
    elif name != "qiskit":
        raise ValueError(f"No verified output adapter for {name}")
    cm = (
        CouplingMap.from_line(c.num_qubits)
        if topology == "line"
        else CouplingMap.from_full(c.num_qubits)
    )
    return transpile(
        c,
        coupling_map=cm,
        basis_gates=["u", "cx"],
        optimization_level=3,
        seed_transpiler=seed,
    )


def profile(original, name, topology, seed):
    process = psutil.Process()
    start = time.perf_counter()
    out = compile_path(original, name, topology, seed)
    duration = time.perf_counter() - start
    rss = process.memory_info().rss / (1024**2)
    if not Operator.from_circuit(out).equiv(Operator(original)):
        raise ValueError("Logical operator changed during compilation")
    for item in out.data:
        ids = [out.find_bit(w).index for w in item.qubits]
        if item.operation.name not in {"u", "cx"} or (
            topology == "line" and len(ids) == 2 and abs(ids[0] - ids[1]) != 1
        ):
            raise ValueError("Output violates target")
    return dict(
        compiler=name,
        topology=topology,
        depth=out.depth(),
        twoq=out.count_ops().get("cx", 0),
        time=duration,
        rss=rss,
        verified=True,
        seed=seed,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Compile the six legacy fixtures with verified outputs"
    )
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument(
        "--backend", choices=["linear", "line", "full"], default="linear"
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    names = ["benchmark.csv", "summary.md", "skipped.json"]
    if any((args.out / k).exists() for k in names):
        parser.error(
            "Choose a fresh output directory to avoid overwriting an earlier run."
        )
    rows = []
    skipped = [
        {"compiler": n, "reason": "No verified QASM output adapter in this environment"}
        for n in ("braket", "cirq")
    ]
    for title, factory in CIRCUIT_FACTORY.items():
        circ = factory()
        for name in ("qiskit", "tket+qiskit"):
            try:
                item = profile(
                    circ,
                    name,
                    "line" if args.backend == "linear" else args.backend,
                    args.seed,
                )
                rows.append(dict(circuit=title, **item))
            except Exception as exc:
                skipped.append(dict(compiler=name, circuit=title, reason=str(exc)))
    if not rows:
        raise RuntimeError(skipped)
    with (args.out / names[0]).open("x", newline="", encoding="utf-8") as file:
        w = csv.DictWriter(file, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    for filename, records in zip(names[1:], [rows, skipped]):
        with (args.out / filename).open("x", encoding="utf8") as f:
            json.dump(records, f, indent=2)
    print(
        f"{len(rows)} verified. See skipped.json for {len(skipped)} unavailable paths or failures."
    )


if __name__ == "__main__":
    main()
