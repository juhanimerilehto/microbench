"""Offline acceptance checks. Requires the pinned public data in datasets/04."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector

import engine


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "datasets" / "04"
EXAMPLE = 'OPENQASM 2.0; include "qelib1.inc"; qreg q[3]; h q[0]; cx q[0],q[2];'


class EngineTests(unittest.TestCase):
    def test_pinned_public_study(self):
        result = engine.run({}, DATA)
        json.dumps(result, allow_nan=False)
        self.assertTrue(result["hashes_verified"])
        self.assertEqual(
            (result["pairs"], result["holds"], result["verified"]), (24, 6, 96)
        )
        self.assertEqual(result["failures"], [])
        self.assertEqual(len(result["skipped"]), 3)
        rows = result["rows"]
        self.assertEqual(len({(r["id"], r["kind"], r["topology"]) for r in rows}), 96)
        self.assertTrue(any(r["initial_layout"] != r["final_layout"] for r in rows))
        for r in rows:
            self.assertTrue(r["state"] and r["unitary"] and r["topology_ok"])
            self.assertEqual(r["twoq"], sum(g["name"] == "cx" for g in r["gates"]))
            self.assertTrue(all(g["name"] in ("u", "cx") for g in r["gates"]))
            self.assertGreaterEqual(r["ms"], 0)
            if r["topology"] == "line":
                self.assertTrue(
                    all(
                        abs(a - b) == 1
                        for a, b in (
                            g["wires"] for g in r["gates"] if g["name"] == "cx"
                        )
                    )
                )

    def test_corrupted_fixture_aborts(self):
        with TemporaryDirectory(dir=HERE) as tmp:
            (Path(tmp) / "questions.jsonl").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                engine.run({}, Path(tmp))

    def test_zero_state_and_complete_unitary_are_different_checks(self):
        identity = Operator(QuantumCircuit(1))
        expected = Statevector.from_label("0")
        z = QuantumCircuit(1)
        z.z(0)
        self.assertEqual(engine._verify(z, identity, expected), (True, False))
        x = QuantumCircuit(1)
        x.x(0)
        self.assertEqual(engine._verify(x, identity, expected), (False, False))
        phase = QuantumCircuit(1, global_phase=0.37)
        self.assertEqual(engine._verify(phase, identity, expected), (True, True))

    def test_custom_export_and_deterministic_routing(self):
        with TemporaryDirectory(dir=HERE) as tmp:
            result = engine.run(
                dict(qasm=EXAMPLE, seed=7, op="export", output=tmp), DATA
            )
            repeat = engine.run(dict(qasm=EXAMPLE, seed=7), DATA)
            self.assertEqual(
                (result["pairs"], result["holds"], result["verified"]), (0, 0, 2)
            )
            self.assertFalse(result["hashes_verified"])
            self.assertEqual(
                [r["gates"] for r in result["rows"]],
                [r["gates"] for r in repeat["rows"]],
            )
            with (Path(tmp) / "benchmark.csv").open(newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["rss"], "")
            self.assertAlmostEqual(float(rows[0]["ms"]) / 1000, float(rows[0]["time"]))
            self.assertEqual(
                json.loads((Path(tmp) / "summary.json").read_text("utf-8")), result
            )
            self.assertEqual(
                len(json.loads((Path(tmp) / "summary.md").read_text("utf-8"))), 2
            )

    def test_compile_failure_is_visible(self):
        with patch.object(engine, "_compile", side_effect=ValueError("injected")):
            r = engine.run(dict(qasm=EXAMPLE), DATA)
        self.assertEqual(r["verified"], 0)
        self.assertEqual(len(r["failures"]), 2)
        self.assertTrue(
            all(row["error"] == "injected" and not row["gates"] for row in r["rows"])
        )

    def test_invalid_inputs(self):
        for text in (
            "",
            "noise",
            EXAMPLE + "measure q[0];",
            EXAMPLE + "reset q[0];",
            EXAMPLE.replace("qelib1.inc", "custom.inc"),
            EXAMPLE.replace("q[3]", "q[99]"),
            EXAMPLE + "bad q[2];",
            EXAMPLE + "h q[1];" * 513,
        ):
            with self.subTest(qasm=text[:45]), self.assertRaises(ValueError):
                engine.run(dict(qasm=text), DATA)
        with self.assertRaises(ValueError):
            engine.run(dict(qasm=EXAMPLE, seed=-1), DATA)


if __name__ == "__main__":
    unittest.main()
