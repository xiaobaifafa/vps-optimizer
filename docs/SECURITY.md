# Security policy

- Never execute NodeQuality or any downloaded script without explicit user confirmation.
- NodeQuality launcher is pinned to reviewed commit `a92fca6c0067df29ddd03fdc2fee6f3000f64545` and its Git blob SHA-1 is checked before execution.
- The downloaded launcher's in-repository `raw_file_prefix` is rewritten to the same immutable commit before execution, so `part/header.sh` and `part/swap.sh` do not silently follow upstream main.
- NodeQuality still calls external test services such as Hardware.Check.Place, IP.Check.Place and Net.Check.Place; those remote services are not pinned by this project and remain an external trust boundary.
- Do not follow arbitrary URLs from report content.
- Do not evaluate HTML or embedded JavaScript.
- Shared report pages are untrusted HTML; no embedded scripts are executed.
- Do not run NodeQuality without the user's explicit RUN confirmation; its test workload, downloads, chroot mounts and outbound traffic are material actions.
- Store snapshots and reports with restrictive permissions; avoid collecting secrets.
- Do not include environment variables, credentials, SSH private keys, or full process command lines containing secrets in reports.
- Destructive/network-lockout changes require separate recovery design and must remain disabled by default.
- Runtime sysctl changes are temporary unless the user separately approves persistence for that item. Persistent configuration is written only to the tool-owned `/etc/sysctl.d/99-vps-optimizer.conf`; an existing file without the tool marker is never overwritten. Original file contents/mode are backed up and rollback restores or removes the managed file.
