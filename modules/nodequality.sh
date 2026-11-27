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
      local imported\n      imported="$RUN_DIR/nodequality-import-$(basename -- "$NQ_FILE")"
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
  # shellcheck disable=SC2034\n  NQ_REPORT="$dest/report.html"
}
nodequality_run(){
  local dest script\n  dest="$1"\n  script="$dest/NodeQuality.sh"
  mkdir -p "$dest"
  warn '自动模式将调用 NodeQuality 官方脚本。执行前先下载到本地，不使用 curl | bash。'
  curl --fail --location --silent --show-error --max-time 30 https://raw.githubusercontent.com/LloydAsp/NodeQuality/a92fca6c0067df29ddd03fdc2fee6f3000f64545/NodeQuality.sh -o "$script" || { warn '下载 NodeQuality 失败'; return 1; }
  # Basic integrity/safety gate: show the source and require explicit consent.
  printf '\n即将执行 NodeQuality 官方脚本（第三方代码），请先检查：%s\n确认执行请输入 RUN：' "$script"
  read -r approval
  [[ "$approval" == RUN ]] || { warn '用户取消 NodeQuality 执行'; return 1; }
  chmod 700 "$script"
  (cd "$dest" && bash "$script") || { warn 'NodeQuality 执行失败或被中断'; return 1; }
  # shellcheck disable=SC2034\n  NQ_REPORT="$dest"
}
parse_report(){
  local file="$1"
  [[ -f "$file" ]] || fail "文件不存在：$file"
  python3 "$ROOT_DIR/tools/report_parser.py" "$file"
}
