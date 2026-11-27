#!/usr/bin/env bash
set -Eeuo pipefail
identity_check(){
  local host="$1" report="$2"
  python3 "$ROOT_DIR/tools/identity_check.py" "$host" "$report"
}
