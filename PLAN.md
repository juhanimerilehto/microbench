# 04 · Microbench

## Purpose and compatibility

Compare actual circuit compiler output on equivalent inputs and explicit target graphs. Keep existing metrics and original circuits available. Do not rank placeholder compiler results.

## Implementation

Wire diagrams, topology comparison and performance plots. Use a common basis, deterministic transpilation, final layout correction, state verification and separate full circuit checks. CSV and machine-readable reports.

Extend microbench on a local new-gen branch. Preserve the upstream base and keep original command entry points working.

Use the same tested Python core for the loopback web app and batch CLI. Keep long jobs away from interaction handlers. Persist reproducible outputs and never silently substitute fixtures for missing inputs.

## Milestones and evidence

1. Inspect upstream code, pin data, record baseline and risks.
2. Test the computation and file interfaces independently of the browser.
3. Build the interface around a representative real example.
4. Verify edge cases, run offline, measure time and memory, inspect desktop and mobile layouts.
5. Record reproducible commands, screenshots, limitations and the next step. Commit locally.

Run the pinned public questions, answers and six holds. Verify 24 generated and reference pairs on two layouts. Include negative controls, skipped adapters and memory measurement semantics.

## Source revisions

- [microbench](https://github.com/juhanimerilehto/microbench/tree/91343fd3255f36cb2dd6c99652062fcfac2ddb7f) · main · `91343fd3255f36cb2dd6c99652062fcfac2ddb7f`
- [exact-circuit-specialists](https://github.com/juhanimerilehto/exact-circuit-specialists/tree/24431a3de324905d996e4c58c5f95a8b205e62c4) · main · `24431a3de324905d996e4c58c5f95a8b205e62c4`

Retain attribution and source-specific notices. Do not publish external data, private inputs or model weights as code.
Current status · Verified. Cirq and Braket remain explicitly skipped. No hardware-fidelity claims. Timing includes local noise and does not rank vendors.

Review build · Keep large files, private sources and full study inputs separate. Use the new-gen review branch without changing the existing default branch.
