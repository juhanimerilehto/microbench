╔═══════════════════════════════════════════════════════════════╗
║  ┌─┐     ╔╦╗╦╔═╗╦═╗╔═╗╔╗ ╔═╗╔╗╔╔═╗╦ ╦                       ║
║  │─│ ─── ║║║║║  ╠╦╝║ ║╠╩╗║╣ ║║║║  ╠═╣                         ║
║  └─┘     ╩ ╩╩╚═╝╩╚═╚═╝╚═╝╚═╝╝╚╝╚═╝╩ ╩                       ║
║                                                               ║
║  ──[Q]──[H]──●──[M]──  Quantum Circuit Benchmarking         ║
║              │                                                ║
║  ──[Q]───────⊕──[M]──  ~200 lines of simple Python         ║
╚═══════════════════════════════════════════════════════════════╝


# microbench: NISQ Compiler Benchmark Harness

A lightweight benchmarking harness for quantum circuit compilers, designed for reproducibility and extensibility. Includes a core benchmarking script and a plotting utility for visualizing results.

## Features

- Benchmarks multiple quantum circuit compilers (Qiskit, tket, Cirq, Braket)
- Outputs raw metrics and summary in CSV and JSON formats
- Simple plotting script for depth distribution visualization

## Installation

### Using Conda

```bash
conda env create -f microbench/environment.yml
conda activate qcompiler-env
```

### Using pip

```bash
pip install -r microbench/requirements.txt
```

## Usage

### Benchmarking

```bash
python microbench/microbench.py --out microbench/results
```

### Plotting

```bash
python microbench/plot_depths.py
```

## Output

- `results/benchmark.csv` – Raw metrics per (circuit, compiler)
- `results/summary.md` – JSON array (easy to preview)
- `results/depth_boxplot.png` – Boxplot of circuit depths by compiler

## Author & Metadata

- **Author:** Juhani Merilehto
- **GitHub:** [@juhanimerilehto](https://github.com/juhanimerilehto)
- **Affiliations:** University of Vaasa, University of Jyväskylä
- **Role:** Techpriest, analyst, researcher

## License

This project is licensed for non-commercial use only. You are free to use, modify, and share the code for non-commercial purposes, provided that proper credit is given to the author. For commercial use, please contact the author for permission. 