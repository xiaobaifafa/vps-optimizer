#!/usr/bin/env python3
"""Fail-closed per-item approval with editable, case-insensitive prompts."""
import json
import re
import sys


def clean_terminal_input(raw):
    """Remove terminal escape sequences and apply backspace/delete editing."""
    raw = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw)
    chars = []
    for char in raw:
        if char in ("\x08", "\x7f"):
            if chars:
                chars.pop()
        elif char == "\x1b":
            continue
        elif char.isprintable() or char == "\t":
            chars.append(char)
    return "".join(chars).strip().lower()


def ask_yes_no(prompt):
    while True:
        try:
            raw = input(prompt)
        except EOFError:
            print("\n输入结束，按 NO 处理。")
            return False
        answer = clean_terminal_input(raw)
        if answer in ("yes", "y"):
            return True
        if answer in ("", "no", "n", "q", "quit", "cancel"):
            return False
        print("无法识别输入。请输入 yes/y 或 no/n；可使用退格修正，输入 q 取消。")


def main():
    with open(sys.argv[1], encoding="utf-8") as stream:
        diagnosis = json.load(stream)
    approved = []
    decisions = []
    allowed = {"net.ipv4.tcp_congestion_control": {"bbr", "cubic", "reno"}}

    for item in diagnosis.get("recommendations", []):
        print("\n[" + item["category"] + "] " + item["name"])
        print("证据：" + ("; ".join(item.get("evidence", [])) or "无"))
        print("建议：" + item["recommendation"])
        print("风险：" + item["risk"])
        action = item.get("action")
        if not action:
            decisions.append({"id": item.get("id"), "decision": "informational"})
            print("此项仅提供诊断，不执行系统修改。")
            continue

        key = action.get("key")
        value = str(action.get("value", ""))
        if key not in allowed or value not in allowed[key]:
            decisions.append({"id": item.get("id"), "decision": "rejected_unknown_action"})
            print("拒绝：动作不在允许列表内。")
            continue

        if ask_yes_no("执行此项？输入 yes 才执行 [yes/no]："):
            persist = ask_yes_no(
                "是否写入 /etc/sysctl.d/99-vps-optimizer.conf，重启后继续生效？[yes/no]："
            )
            approved.append({
                "key": key, "value": value, "persist": persist,
                "recommendation_id": item.get("id")
            })
            decisions.append({
                "id": item.get("id"), "decision": "approved", "persistent": persist
            })
        else:
            decisions.append({"id": item.get("id"), "decision": "declined"})

    with open(sys.argv[2], "w", encoding="utf-8") as stream:
        json.dump(
            {"schema_version": 1, "approved": approved, "decisions": decisions},
            stream, ensure_ascii=False, indent=2
        )


if __name__ == "__main__":
    main()
