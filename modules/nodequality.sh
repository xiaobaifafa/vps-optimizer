#!/usr/bin/env bash
set -Eeuo pipefail
nodequality_choose_report(){
  printf '\nNodeQuality 报告来源：\n  1) 提交已有分享链接\n  2) 自动运行 NodeQuality 测试\n  3) 导入本地报告文件\n选择 [1/2/3]：'
  read -r NQ_MODE
  case "$NQ_MODE" in
    1)
      printf '请输入 NodeQuality 分享链接：'; read -r NQ_URL
      [[ "$NQ_URL" =~ ^https://nodequality\.com/r/[A-Za-z0-9_-]+/?$ ]] || { warn '分享链接格式不符合预期'; return 1; }
      nodequality_fetch_shared "$NQ_URL" "$RUN_DIR/nodequality"
      ;;
    2) nodequality_run "$RUN_DIR/nodequality" ;;
    3)
      printf '请输入本地报告文件路径：'; read -r NQ_FILE
      [[ -f "$NQ_FILE" ]] || { warn '文件不存在'; return 1; }
      local imported
      imported="$RUN_DIR/nodequality-import-$(basename -- "$NQ_FILE")"
      cp -- "$NQ_FILE" "$imported"
      NQ_REPORT="$imported"
      ;;
    *) warn '无效选择'; return 1 ;;
  esac
}
nodequality_fetch_shared(){
  local url="$1" dest="$2"
  mkdir -p "$dest"
  # Fetch only the user-supplied public report page; never execute page content.
  curl --fail --location --silent --show-error --max-time 30 "$url" -o "$dest/report.html" || { warn '无法获取分享页'; return 1; }
  # shellcheck disable=SC2034
  NQ_REPORT="$dest/report.html"
}
nodequality_run(){
  local dest script run_log rc share_url
  dest="$1"
  script="$dest/NodeQuality.sh"
  run_log="$dest/nodequality-run.log"
  mkdir -p "$dest"
  warn '自动模式将调用固定 commit 的 NodeQuality 官方脚本。'
  curl --fail --location --silent --show-error --max-time 30 https://raw.githubusercontent.com/LloydAsp/NodeQuality/a92fca6c0067df29ddd03fdc2fee6f3000f64545/NodeQuality.sh -o "$script" || { warn '下载 NodeQuality 失败'; return 1; }
  python3 - "$script" <<'PY'
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]); data=p.read_bytes()
expected="55cddcdf488682c642b1fc82b50c658717c19c4c"
actual=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
if actual!=expected: raise SystemExit("NodeQuality launcher Git blob SHA-1 mismatch; refusing to execute")
text=data.decode()
old='raw_file_prefix="https://raw.githubusercontent.com/LloydAsp/NodeQuality/refs/heads/main"'
new='raw_file_prefix="https://raw.githubusercontent.com/LloydAsp/NodeQuality/a92fca6c0067df29ddd03fdc2fee6f3000f64545"'
if old not in text: raise SystemExit("Cannot pin NodeQuality component source; refusing to execute")
text=text.replace(old,new)
work='work_dir=".nodequality$current_time"'
if work not in text: raise SystemExit("Cannot locate NodeQuality work directory declaration")
text=text.replace(work,work+'\npreserve_result_dir="$PWD/nodequality-results"',1)
cleanup='    post_check_mount\n\n    rm -rf $work_dir/BenchOs'
preserve='''    post_check_mount

    # Preserve benchmark JSON/logs outside the temporary BenchOS before upstream cleanup.
    if [[ -d "$work_dir/BenchOs/result" ]]; then
        mkdir -p "$preserve_result_dir"
        chmod 700 "$preserve_result_dir"
        cp -a "$work_dir/BenchOs/result/." "$preserve_result_dir/"
    fi
    if [[ -s "$work_dir/result.zip" ]]; then
        mkdir -p "$preserve_result_dir"
        chmod 700 "$preserve_result_dir"
        cp "$work_dir/result.zip" "$preserve_result_dir/nodequality-result.zip"
        chmod 600 "$preserve_result_dir/nodequality-result.zip"
    fi

    rm -rf $work_dir/BenchOs'''
if cleanup not in text: raise SystemExit("Cannot safely locate NodeQuality cleanup insertion point")
p.write_text(text.replace(cleanup,preserve,1))
PY
  chmod 700 "$script"
  printf '\n即将执行 NodeQuality 官方脚本（第三方代码），请先检查：%s\n确认执行请输入 RUN：' "$script"
  read -r approval
  [[ "$approval" == RUN ]] || { warn '用户取消 NodeQuality 执行'; return 1; }
  chmod 700 "$script"
  set +e
  (cd "$dest" && bash "$script") 2>&1 | tee "$run_log"
  rc=${PIPESTATUS[0]}
  set -e
  # Upstream cleanup currently exits with status 1; determine whether it emitted a public report URL.
  share_url="$(grep -Eo 'https://nodequality\.com/r/[A-Za-z0-9_-]+' "$run_log" | tail -n1 || true)"
  if [[ -n "$share_url" ]]; then
    nodequality_fetch_shared "$share_url" "$dest/shared-report"
    return $?
  fi
  if [[ -d "$dest/nodequality-results" ]]; then
    warn "NodeQuality 原始测试 JSON/日志已保存在：$dest/nodequality-results"
    # shellcheck disable=SC2034
    NQ_REPORT="$dest/nodequality-results"
  else
    warn "NodeQuality 运行结束（退出码 $rc），但没有保留下测试结果。日志已保存：$run_log"
    # shellcheck disable=SC2034
    NQ_REPORT="$run_log"
  fi
  return 0
}
parse_report(){
  local file="$1"
  [[ -f "$file" ]] || fail "文件不存在：$file"
  python3 "$ROOT_DIR/tools/report_parser.py" "$file"
}
