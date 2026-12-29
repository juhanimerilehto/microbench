# Microbench

Compare generated and reference state-preparation circuits on linear and fully connected graphs. Inspect logical versus physical wire layouts and replay a short unmeasured OpenQASM 2 example.

![Desktop view](docs/preview.png)

## First run from GitHub

Use Python 3.13 in an isolated environment. Run these commands from the repository directory in PowerShell.

```powershell
python -m pip install -r requirements-studio.txt
python prepare_example.py
$env:NEWGEN_DATA = (Resolve-Path .example-data).Path
python studio.py serve
```

Open [the local app](http://127.0.0.1:8804/) and stop it with Ctrl+C. For macOS or Linux, use `export NEWGEN_DATA="$PWD/.example-data"` in place of the PowerShell assignment. In the same environment, `python studio.py run` returns JSON. The setup script is a one-time step.

The setup downloads the [pinned public study](https://huggingface.co/datasets/merileijona/exact-circuit-specialists-benchmark/tree/ee73456d6c4a29f0b7601f519b801400859cc51a) and checks each file against the release digests. The first launch compiles the circuits locally if no saved run is present. The benchmark supports local QASM input.

### Workstation setup

The development workspace keeps the larger study files outside Git. To use them, unset NEWGEN_DATA or set it to the full input directory. Some integration tests require those files and report skips on a standalone checkout.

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

The opening view labels saved and live runs separately. Run benchmark recomputes all cases. To create a CSV, JSON report and legacy summary.md, submit `{"op":"export","output":"D:/study/bench-1"}`. For a custom circuit supply a qasm field. Inputs are limited to eight qubits and 512 operations. The public defaults validate the five files in datasets/04 against their pinned digests. The snapshot can be regenerated with `python studio.py run --out snapshot.json` in a fresh destination.

The separate legacy command `python microbench.py --backend linear --out results` runs the six original fixtures both directly and with a tket preprocessing stage followed by the same Qiskit router. The RSS column records process MiB after compilation there. The main engine reports Python peak allocations separately. Costs are simulator-side compile characteristics. The existing noncommercial attribution conditions remain in effect.

## Evidence and limits

96/96 compiled outputs verified after correcting wire layouts, covering 24 generated and reference pairs on two layouts with six additional holds. Each set used 29 CX gates on a line and 17 on full connectivity. Six tests passed and 12 legacy compiler runs verified.

**Remaining work.** Cirq and Braket remain explicitly skipped. No hardware-fidelity claims. Timing includes local noise and does not rank vendors.

Browser measurements and screenshots for this workstation are in the programme evidence folder under 04. The screenshot is a local example. See [the plan](PLAN.md) for source lineage and intended validation. Preserve attribution to Juhani Merilehto. The original authors and institutions assume no liability for results. Original notices and dataset restrictions continue to apply.
