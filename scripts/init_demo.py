#!/usr/bin/env python3
"""创建文档骨架；不会创建Flutter/Git、安装工具或覆盖已有项目状态。"""
import argparse
import json
from pathlib import Path
from common import CheckError, output


def initialize(root, name, platform=None, framework="flutter", application_id=None):
    root = Path(root).resolve()
    template = Path(__file__).resolve().parent.parent / "assets" / "templates"
    state = json.loads((template / "project.json").read_text(encoding="utf-8"))
    state["project"].update(name=name, platform=platform, framework=framework,
                             test_application_id=application_id)
    state["inputs"]["project_root"] = "."
    writes = {root / "workflow/project.json": json.dumps(state, ensure_ascii=False, indent=2) + "\n"}
    for name in ["PROJECT_HANDOFF.md", "INPUT_BRIEF.md", "INTERACTION_CONTRACT.md",
                 "VISUAL_SPEC.md", "ASSET_REVIEW.md", "MOTION_REVIEW.md", "DELIVERY.md",
                 "DEPENDENCY_CHECK.md", "SOURCE_MAP.md"]:
        target = root / name if name == "PROJECT_HANDOFF.md" else root / "docs" / name
        writes[target] = (template / name).read_text(encoding="utf-8")
    existing = [str(path) for path in writes if path.exists()]
    if existing:
        raise CheckError("拒绝覆盖已有文件，请接手现有状态: " + ", ".join(existing))
    for path, text in writes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return {"root": str(root), "created": [str(p.relative_to(root)) for p in writes],
            "git_created": False, "app_created": False, "ready_to_build": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--platform", required=True, choices=["android", "ios", "both"])
    parser.add_argument("--framework", default="flutter")
    parser.add_argument("--application-id")
    args = parser.parse_args()
    try:
        output(initialize(args.root, args.name, args.platform, args.framework, args.application_id))
    except (CheckError, OSError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
