# Third-party notices

## NodeQuality

- Upstream: https://github.com/LloydAsp/NodeQuality
- Pinned commit: `a92fca6c0067df29ddd03fdc2fee6f3000f64545`
- License: AGPL-3.0
- The launcher is downloaded at runtime and checked against its Git blob SHA-1 before use.
- `tools/prepare_nodequality.py` applies a small local patch to pin repository component scripts and preserve result JSON/log/ZIP files before upstream cleanup. The modified launcher is generated locally and is not committed as a vendored upstream copy.
- The patch logic is included in this repository so the change can be reviewed and reproduced. Anyone redistributing a modified NodeQuality copy or offering it as part of a network service must assess and comply with the applicable AGPL-3.0 source and notice obligations. This notice is informational, not legal advice.
- NodeQuality invokes external test services (including Hardware.Check.Place, IP.Check.Place and Net.Check.Place). Those services have separate operators, policies and availability and are not covered by NodeQuality's license.
