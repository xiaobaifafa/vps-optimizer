# VPS Optimizer 3.0 Architecture

## Data flow

Interactive entry -> host collector -> NodeQuality adapter (submitted URL / automatic upstream script / local import) -> normalizer -> identity verification -> evidence-driven rules -> per-item approval -> transactional allow-listed executor -> post-check -> Markdown report.

## Trust boundaries

1. NodeQuality is an external executable and an external source of measurements.
2. A shared report page is untrusted HTML. Never execute its scripts or infer metrics from missing data.
3. A report is historical evidence, not a live view of the VPS.
4. Host identity is multi-signal. IP can change; virtual CPU and memory presentation can vary.
5. No report-derived action is allowed when identity is mismatched or unverifiable.

## Transaction model

Each optimization transaction stores the exact prior sysctl values before applying changes. Only allow-listed keys are accepted. Each write is read back. Any failed write triggers best-effort restoration of all captured values. Rollback restores the transaction snapshot.

## Required future test gates

- Unit tests for report parser and identity matcher.
- Shell syntax and ShellCheck.
- Debian/Ubuntu/RHEL-family compatibility.
- Containers and common VPS hypervisors.
- Simulated missing commands, network failure, malformed JSON, corrupt ZIP, stale report, mismatched IP, partial apply, rollback failure.
- Real VPS tests before release.
