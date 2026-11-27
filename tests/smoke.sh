#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash -n "$ROOT/vps-optimizer.sh"
grep -q 'run_all' "$ROOT/vps-optimizer.sh"
grep -q 'save_rollback' "$ROOT/vps-optimizer.sh"
grep -q 'try_bbr' "$ROOT/vps-optimizer.sh"
bash "$ROOT/vps-optimizer.sh" help >/dev/null
echo 'Smoke tests passed.'
