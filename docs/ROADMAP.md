# v3.0 completion gates

This checklist is intentionally explicit. A feature is not complete merely because a stub exists.

- [x] Create isolated development branch.
- [x] Introduce modular Bash entrypoint and module boundaries.
- [x] Implement local host inventory JSON.
- [x] Implement NodeQuality submitted-link, automatic-run, and local-import entry paths.
- [x] Refuse to claim metrics from unverified report HTML.
- [x] Add initial JSON/ZIP/directory report normalization.
- [x] Add initial identity comparison and conservative recommendation framework.
- [x] Add allow-listed transactional sysctl executor and rollback primitive.
- [x] Add initial report generation and CI test workflow.
- [ ] Persist identity decision as machine-readable data and enforce trust gate in diagnosis.
- [ ] Pin NodeQuality to reviewed immutable commit and verify SHA-256.
- [ ] Verify official NodeQuality prompts, output files, and cleanup on clean Debian/Ubuntu VPS.
- [ ] Implement tested extraction of real shared-report data, if a supported public endpoint exists.
- [ ] Add actual network tests (multi-target latency/loss/jitter/route) with bounded runtime and clear consent.
- [ ] Expand evidence-backed rules for CPU, memory, disk, kernel, network, services, and security.
- [ ] Implement a real plan schema with safe actions and per-item YES/NO; default-deny unknown actions.
- [ ] Add before/after comparable benchmark orchestration and regression detection.
- [ ] Improve transaction journaling, crash recovery, config persistence, and rollback tests.
- [ ] Add redaction for sensitive data in snapshots/reports.
- [ ] Add distro/hypervisor compatibility tests and shellcheck.
- [ ] Perform real VPS tests; publish only after clean test results.
