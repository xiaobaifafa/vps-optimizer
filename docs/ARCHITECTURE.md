# VPS Optimizer 3.0 Architecture

## Data flow

Interactive entry -> read-only host collector -> NodeQuality adapter (signed public record API / automatic pinned launcher / local JSON, ZIP or directory import) -> report normalizer -> identity and freshness verification -> evidence-driven local rules -> per-item approval -> transactional allow-listed executor -> post-change snapshot and optional repeat network probes -> Markdown report.

## NodeQuality integration

- Share URL mode obtains the public record token, requests the API's current IP/time challenge, computes the dynamic request signature, retrieves the record JSON, decodes the Base64 ZIP and parses its JSON/log members.
- If the API rejects the request, the share page HTML is saved only as an untrusted fallback; no browser JavaScript is executed.
- Automatic mode downloads the launcher at a pinned commit, verifies its Git blob SHA-1, pins repository component scripts to that commit, and patches cleanup to preserve raw JSON/log/ZIP files outside the temporary BenchOS directory.
- NodeQuality invokes independent external test services. Those remain an external trust boundary and may change independently of the pinned repository source.

## Trust boundaries

1. NodeQuality is an external executable and an external source of measurements.
2. A shared report page is untrusted HTML. Never execute its scripts or infer metrics from missing data.
3. A report is historical evidence, not a live view of the VPS.
4. Identity requires the current public IPv4 plus an independent CPU model/core signal. A report timestamp must be known and no older than 30 days before report-derived diagnostics are trusted.
5. No report-derived action is allowed when identity or freshness is mismatched, stale or unverifiable.
6. ICMP, TCP connect and HTTPS timings are distinct measurements. ICMP filtering is not equivalent to application packet loss.

## Local inventory

The collector records OS/kernel/virtualization, CPU, memory, public addresses, interface counters, TCP and conntrack counters, PSI, disk capacity, one-second CPU steal/iowait and block-device latency samples, failed systemd units, OOM log match counts, SSH effective settings, firewall service state and listening ports. It avoids collecting full process command lines or secret-bearing environment variables.

## Transaction model

Each optimization transaction stores exact prior sysctl values and a journal before applying changes. Only allow-listed keys and values are accepted. Persistent settings require a separate explicit approval and are written only to the tool-owned /etc/sysctl.d/99-vps-optimizer.conf; an unmarked existing file is never overwritten. Writes are read back. Any failed write triggers best-effort restoration. Interrupted applying transactions can be rolled back. Rollback restores runtime values and the prior managed config file, then verifies the sysctl read-back.

## Required future test gates

- Validate the signed NodeQuality API against a real public report and test API error/expiry cases.
- Validate NodeQuality JSON schemas and identity matching against multiple real report variants.
- Real VPS tests on clean Debian, Ubuntu, RHEL-family and Alpine environments.
- Test common hypervisors and virtual NICs.
- Simulated missing commands, network failure, malformed JSON, corrupt/oversized ZIP, stale report, mismatched identity, partial apply, process interruption, rollback failure and persistence conflicts.
- Repeated benchmark windows and regression thresholds; do not claim improvement from one short sample.
