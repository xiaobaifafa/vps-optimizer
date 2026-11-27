#!/usr/bin/env bash
set -Eeuo pipefail
log(){ printf '[%s] %s\n' "$(date -Is)" "$*" | tee -a "$RUN_DIR/run.log"; }
warn(){ log "警告：$*"; }
fail(){ log "错误：$*"; return 1; }
have(){ command -v "$1" >/dev/null 2>&1; }
init_run(){
  install -d -m 700 "$BASE_DIR" "$BASE_DIR/runs" "$BASE_DIR/transactions" "$RUN_DIR"
  : > "$RUN_DIR/run.log"; chmod 600 "$RUN_DIR/run.log"
  log "VPS Optimizer $APP_VERSION 启动；Run ID=$RUN_ID"
}
json_escape(){ python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))'; }
require_python(){ have python3 || fail '需要 Python 3（仅使用标准库）'; }
