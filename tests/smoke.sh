#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT="$ROOT/vps-optimizer.sh"
bash -n "$SCRIPT"
help_out="$(bash "$SCRIPT" help)"
grep -q 'detect' <<< "$help_out"
grep -q 'rollback' <<< "$help_out"
detect_out="$(bash "$SCRIPT" detect)"
grep -q '主机检测' <<< "$detect_out"
plan_out="$(bash "$SCRIPT" plan 2>&1 || true)"
[[ -n "$plan_out" ]]
echo 'Smoke tests passed.'
