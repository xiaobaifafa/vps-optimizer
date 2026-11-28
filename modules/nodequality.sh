#!/usr/bin/env bash
set -Eeuo pipefail
nodequality_choose_report(){
  printf '\nNodeQuality 报告来源：\n  1) 提交已有分享链接\n  2) 自动运行 NodeQuality 测试\n  3) 导入本地报告文件\n'
  while true; do
    printf '选择 [1/2/3]：'
    read -e -r NQ_MODE
    case "$NQ_MODE" in
      1)
        printf '请输入 NodeQuality 分享链接：'
        read -e -r NQ_URL
        [[ "$NQ_URL" =~ ^https://nodequality\.com/r/[A-Za-z0-9_-]+/?$ ]] || { warn '分享链接格式不符合预期'; continue; }
        nodequality_fetch_shared "$NQ_URL" "$RUN_DIR/nodequality"
        return $?
        ;;
      2) nodequality_run "$RUN_DIR/nodequality"; return $? ;;
      3)
        printf '请输入本地报告文件路径：'
        read -e -r NQ_FILE
        [[ -f "$NQ_FILE" || -d "$NQ_FILE" ]] || { warn '文件或目录不存在，请重新输入'; continue; }
        if [[ -d "$NQ_FILE" ]]; then
          NQ_REPORT="$NQ_FILE"
        else
          local imported
          imported="$RUN_DIR/nodequality-import-$(basename -- "$NQ_FILE")"
          cp -- "$NQ_FILE" "$imported"
          NQ_REPORT="$imported"
        fi
        return 0
        ;;
      q|Q) warn '用户取消 NodeQuality 报告选择'; return 1 ;;
      *) warn '无效选择，请输入 1、2、3 或 q 取消' ;;
    esac
  done
}
nodequality_fetch_shared(){
  local url="$1" dest="$2" archive="$2/nodequality-record.zip"
  mkdir -p "$dest"
  if python3 "$ROOT_DIR/tools/fetch_nodequality_report.py" "$url" --output "$archive" --meta-output "$dest/record-meta.json"; then
    log "NodeQuality 分享报告 API 已解析，原始 ZIP：$archive"
    # shellcheck disable=SC2034
    NQ_REPORT="$dest"
    return 0
  fi
  warn 'NodeQuality API 读取失败，退回保存分享页 HTML；HTML 不会被误当作测试指标。'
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
  local missing=0 cmd avail_kb
  for cmd in curl tar chroot mount umount base64; do
    if ! have "$cmd"; then warn "缺少 NodeQuality 依赖命令：$cmd"; missing=1; fi
  done
  (( missing == 0 )) || return 1
  avail_kb="$(df -Pk "$dest" 2>/dev/null | awk 'NR==2 {print $4}')"
  if [[ -n "$avail_kb" && "$avail_kb" -lt 1048576 ]]; then warn '可用磁盘空间不足 1 GiB，拒绝启动 NodeQuality 临时测试环境'; return 1; fi
  warn '自动模式将调用固定 commit 的 NodeQuality 官方脚本。'
  curl --fail --location --silent --show-error --max-time 30 https://raw.githubusercontent.com/LloydAsp/NodeQuality/a92fca6c0067df29ddd03fdc2fee6f3000f64545/NodeQuality.sh -o "$script" || { warn '下载 NodeQuality 失败'; return 1; }
  python3 "$ROOT_DIR/tools/prepare_nodequality.py" "$script" || return 1
  chmod 700 "$script"
  printf '\n即将执行 NodeQuality 官方脚本（第三方代码），请先检查：%s\n确认执行请输入 RUN：' "$script"
  read -e -r approval
  [[ "$approval" == RUN ]] || { warn '用户取消 NodeQuality 执行'; return 1; }
  chmod 700 "$script"
  set +e
  (cd "$dest" && bash "$script") 2>&1 | tee "$run_log"
  rc=${PIPESTATUS[0]}
  set -e
  share_url="$(grep -Eo 'https://nodequality\.com/r/[A-Za-z0-9_-]+' "$run_log" | tail -n1 || true)"
  if [[ -n "$share_url" ]]; then
    if nodequality_fetch_shared "$share_url" "$dest/shared-report"; then
      if [[ -d "$dest/nodequality-results" ]]; then
        if [[ -f "$dest/shared-report/report.html" ]]; then cp "$dest/shared-report/report.html" "$dest/nodequality-results/shared-report.html"; fi
        # shellcheck disable=SC2034
        NQ_REPORT="$dest/nodequality-results"
      fi
      return 0
    fi
    warn '分享报告下载失败；继续使用本地保留的 NodeQuality 测试数据（如果存在）'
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
  [[ -f "$file" || -d "$file" ]] || fail "文件或目录不存在：$file"
  python3 "$ROOT_DIR/tools/report_parser.py" "$file"
}
