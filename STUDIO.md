# Microbench

Compare generated and reference state-preparation circuits on linear and fully connected graphs. Inspect logical versus physical wire layouts and replay a short unmeasured OpenQASM 2 example.

![Desktop view](docs/preview.png)

## Start locally

Use the `qcompiler-env` environment on this workstation. From this folder, run the following in PowerShell.

```powershell
& "$HOME\anaconda3\envs\qcompiler-env\python.exe" -B studio.py serve
```

Open [the application](http://127.0.0.1:8804/). The server binds to loopback only. Stop with Ctrl+C. Use the same interpreter for batch operation and tests.

```powershell
python studio.py run
python studio.py run --request request.json --out result.json
python -m unittest -v test_engine
```

The first batch command uses the reference workflow. The second reads a UTF-8 JSON object and creates a new file. The default data location is two levels above this repository under `datasets/04`. Set NEWGEN_DATA to override. Keep sensitive source files, outputs and large weights outside Git.

The opening view is a labeled saved run. Run benchmark recomputes all cases. To create a CSV, JSON report and legacy summary.md, submit `{"op":"export","output":"D:/study/bench-1"}`. For a custom circuit supply a qasm field. Inputs are limited to eight qubits and 512 operations. The public defaults validate the five files in datasets/04 against their pinned digests. The snapshot can be regenerated with `python studio.py run --out snapshot.json` in a fresh destination.

The separate legacy command `python microbench.py --backend linear --out results` runs the six original fixtures both directly and with a tket preprocessing stage followed by the same Qiskit router. The RSS column records process MiB after compilation there. The main engine reports Python peak allocations separately. Costs are simulator-side compile characteristics. The existing noncommercial attribution conditions remain in effect.

## Evidence and limits

96/96 compiled outputs verified after correcting wire layouts, covering 24 generated and reference pairs on two layouts with six additional holds. Each set used 29 CX gates on a line and 17 on full connectivity. Six tests passed and 12 legacy compiler runs verified.

**Remaining work.** Cirq and Braket remain explicitly skipped. No hardware-fidelity claims. Timing includes local noise and does not rank vendors.

Browser measurements and screenshots for this workstation are in the programme evidence folder under 04. The screenshot is a local example. See [the plan](PLAN.md) for source lineage and intended validation. Preserve attribution to Juhani Merilehto. The original authors and institutions assume no liability for results. Original notices and dataset restrictions continue to apply.
