#!/usr/bin/env python3
"""按唯一库存编号分别统计；不会从截图/帧数或测试数量推定页面数。"""
import argparse
from pathlib import Path
from common import read_json, output

CATEGORIES = {"pages": "页面组", "overlays": "覆盖层/弹窗", "animations": "动画模式",
              "system_carriers": "系统外部载体", "notifications": "通知模板"}


def progress(state):
    result = {}
    for key, title in CATEGORIES.items():
        rows = state.get("inventory", {}).get(key, [])
        active = [row for row in rows if row.get("in_scope", True)]
        result[key] = {"label": title, "source_total": len(rows), "in_scope": len(active),
                       "excluded": len(rows) - len(active),
                       "designed": sum(row.get("design") in ["draft", "approved"] for row in active),
                       "design_approved": sum(row.get("design") == "approved" for row in active),
                       "integrated": sum(row.get("integration") == "done" for row in active),
                       "widget_verified": sum("widget" in row.get("verified_on", []) for row in active),
                       "emulator_verified": sum("emulator" in row.get("verified_on", []) for row in active),
                       "device_verified": sum("device" in row.get("verified_on", []) for row in active),
                       "app_approved": sum(row.get("app_acceptance") == "approved" for row in active),
                       "remaining_ids": [row["id"] for row in active if row.get("integration") != "done"]}
    return {"project": state.get("project", {}).get("name"),
            "latest_build_id": state.get("latest_build_id"), "counts_are_declarations": True,
            "note": "计数来自台账；需配合check_project及实际证据，不等于独立运行验证。", "categories": result}


def markdown(data):
    lines = ["# 当前源规格进度", "", "|类别|原资料|本版范围|排除|设计通过|已接入|模拟器|真机|App用户通过|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in data["categories"].values():
        fields = [row["label"], row["source_total"], row["in_scope"], row["excluded"], row["design_approved"],
                  row["integrated"], row["emulator_verified"], row["device_verified"], row["app_approved"]]
        lines.append("|" + "|".join(str(v) for v in fields) + "|")
    lines += ["", "数量来自当前台账，不把状态图、帧数或测试项数计为页面组。", ""]
    for row in data["categories"].values():
        if row["remaining_ids"]:
            lines.append(row["label"] + "未接入：" + "、".join(row["remaining_ids"]))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown")
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        data = progress(read_json(args.project))
        if args.format == "json":
            output(data, args.output)
        else:
            text = markdown(data)
            if args.output:
                Path(args.output).parent.mkdir(parents=True, exist_ok=True)
                Path(args.output).write_text(text, encoding="utf-8")
            else:
                print(text, end="")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
