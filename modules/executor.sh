#!/usr/bin/env bash
set -Eeuo pipefail
# Transactional sysctl executor. It only applies explicitly approved, allow-listed keys.
apply_approved_plan(){
  local plan="$1" txn="$BASE_DIR/transactions/$RUN_ID"
  mkdir -p "$txn"; chmod 700 "$txn"
  python3 "$ROOT_DIR/tools/apply_plan.py" "$plan" "$txn"
}
rollback_latest(){
  local txn
  txn="$(find "$BASE_DIR/transactions" -mindepth 1 -maxdepth 1 -type d -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -n1 | cut -d' ' -f2-)"
  [[ -n "$txn" && -f "$txn/before.json" ]] || { echo '没有可回滚的优化事务。'; return 1; }
  python3 "$ROOT_DIR/tools/rollback.py" "$txn"
}
