# Security policy

- Never execute NodeQuality or any downloaded script without explicit user confirmation.
- Before production release, pin NodeQuality to a reviewed commit and verify SHA-256.
- Do not follow arbitrary URLs from report content.
- Do not evaluate HTML or embedded JavaScript.
- Store snapshots and reports with restrictive permissions; avoid collecting secrets.
- Never include environment variables, credentials, SSH private keys, or full process command lines containing secrets in reports.
- Destructive/network-lockout changes require separate recovery design and must remain disabled by default.
