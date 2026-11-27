# v3.0 completion gates

A feature is not complete merely because a stub exists. CI success is not equivalent to real VPS validation.

- [x] Create isolated development branch.
- [x] Introduce modular Bash entrypoint and module boundaries.
- [x] Implement local host inventory JSON.
- [x] Add read-only memory, swap, filesystem, uptime and load inventory.
- [x] Implement NodeQuality submitted-link, automatic-run, and local-import entry paths.
- [x] Pin NodeQuality launcher to an immutable upstream commit.
- [x] Capture NodeQuality console output and attempt to extract a generated public report URL.
- [x] Verify the NodeQuality launcher blob, pin its in-repository component scripts, and preserve JSON/log/ZIP results before cleanup.
- [x] Parse NodeQuality result directories and ZIP files with archive size/path safety limits.
- [x] Extract supplementary NetQuality SVG URLs and upload-failure hints from logs.
- [x] Refuse to claim metrics from unverified report HTML.
- [x] Add JSON/ZIP/directory report normalization.
- [x] Add initial identity comparison and conservative recommendation framework.
- [x] Require IPv4 plus an independent CPU/core identity signal and a NodeQuality timestamp no older than 30 days before trusting report-derived diagnostics.
- [x] Add bounded opt-in ICMP probes to three fixed public targets.
- [x] Add bounded TCP-connect and HTTPS timing probes with before/after comparison.
- [x] Add evidence-only CPU load, disk pressure and swap pressure recommendations.
- [x] Add allow-listed transactional sysctl executor and rollback primitive.
- [x] Add separately approved persistent sysctl config with ownership marker, backup, and rollback tests.
- [x] Add initial report generation and CI test workflow.
- [ ] Verify official NodeQuality prompts, output files, upload response and cleanup on clean Debian/Ubuntu VPS.
- [ ] Confirm NodeQuality share page's supported structured-data endpoint, then implement and test metric extraction.
- [ ] Validate identity matching against real NodeQuality JSON (IP, CPU, memory, virtualization and test timestamp).
- [ ] Add TCP connect/HTTPS timing and route tracing with bounded runtime; distinguish ICMP filtering from packet loss.
- [ ] Expand evidence-backed rules for CPU steal/iowait, memory pressure/OOM, disk latency/IOPS, NIC queues, TCP retransmits, services and security.
- [ ] Implement full plan schema validation, action preconditions and per-item YES/NO for every mutable action.
- [ ] Add before/after comparable benchmarks and regression detection.
- [ ] Improve transaction journaling, crash recovery, config persistence, rollback verification and persistent sysctl file ownership.
- [ ] Add redaction for sensitive data in snapshots/reports.
- [ ] Add distro/hypervisor compatibility tests and clean ShellCheck.
- [ ] Perform real VPS tests; publish only after clean test results.
