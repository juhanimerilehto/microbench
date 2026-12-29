# Local action log

- 2026-12-29 19:48:52 UTC · Started from 91343fd3255f36cb2dd6c99652062fcfac2ddb7f. Source revisions and validation criteria are in PLAN.md. Next, implement and test the core workflow.
- 2026-12-29 19:51 UTC · The initial legacy run exposed three failed tket SWAP imports. Re-ran using the extended QASM2 instructions. All twelve real compilation paths verified. Both runs retained in evidence/04.
- 2026-12-29 19:51:38 UTC · Implemented and exercised local app, engine, CLI and tests. 96/96 compiled outputs verified after correcting wire layouts, covering 24 generated and reference pairs on two layouts with six additional holds. Each set used 29 CX gates on a line and 17 on full connectivity. Six tests passed and 12 legacy compiler runs verified. Next, Cirq and Braket remain explicitly skipped. No hardware-fidelity claims. Timing includes local noise and does not rank vendors.
