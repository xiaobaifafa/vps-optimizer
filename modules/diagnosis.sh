#!/usr/bin/env bash
set -Eeuo pipefail
diagnose_host(){
  local host="$1" report="$2" output="$3"
  python3 "$ROOT_DIR/tools/diagnose.py" "$host" "$report" "$output"
}
