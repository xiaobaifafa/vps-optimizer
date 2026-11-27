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
- [x] Add bounded TCP connect and HTTPS timing; distinguish ICMP filtering from application reachability.\n- [ ] Add route tracing with bounded runtime and hop-level parsing.
- [x] Add initial evidence-backed rules for CPU/memory/I/O PSI, OOM clues, disk capacity, NIC errors, TCP counters/backlog, conntrack and failed services.\n- [ ] Add CPU steal/iowait deltas, disk latency/IOPS sampling, NIC queue diagnostics and security posture rules.
- [x] Implement versioned plan schema, strict sysctl key/value allow-list, BBR availability precondition, per-item YES/NO and separate persistence approval.
- [x] Add opt-in before/after ICMP, TCP-connect and HTTPS timing comparison.\n- [ ] Add statistical confidence, repeated benchmark windows and regression thresholds.
- [x] Add transaction journal, interrupted-apply recovery, persistent config ownership marker, backup and rollback verification tests.\n- [ ] Add crash/fault-injection testing across real filesystems and distro-specific sysctl loaders.
- [x] Redact sensitive-key fields from raw NodeQuality metric excerpts in reports.\n- [ ] Add comprehensive snapshot/report redaction and privacy review.
- [x] Add Bash syntax, Python compilation, unit tests and ShellCheck CI.\n- [ ] Add Debian/Ubuntu/RHEL/Alpine and common hypervisor compatibility matrix.
- [ ] Perform real VPS tests; publish only after clean test results.
