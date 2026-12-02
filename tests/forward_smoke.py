#!/usr/bin/env python3
"""隔离合成项目的CLI串联检查；不调用Flutter/设备或伪称真实用户验收。"""
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from test_workflow import png, item
sys.path.insert(0, str(ROOT / "scripts"))
from common import sha256


def run(script, *args, expect=0):
    process = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)],
                             capture_output=True, text=True, timeout=30)
    if process.returncode != expect:
        raise RuntimeError(script + " returned " + str(process.returncode) + ": " + process.stderr + process.stdout)
    return process.stdout


def main():
    with tempfile.TemporaryDirectory(prefix="mobile-demo-skill-") as directory:
        base = Path(directory)
        project = base / "demo"
        run("init_demo.py", "--root", project, "--name", "Synthetic album demo", "--platform", "android", "--application-id", "dev.example.demo")
        source = base / "reference.zip"
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr("spec.md", "Synthetic fixture only: P01 home, P02 album, O01 delete, A01 process. X01 system widget excluded.")
            archive.writestr("copy.csv", "key,text\nhome,Home\n")
        result = json.loads(run("scan_zip.py", source))
        assert result["extracted"] is False
        state_path = project / "workflow/project.json"
        state = json.loads(state_path.read_text())
        image = project / "icon.png"
        pixels = []
        for y in range(8):
            for x in range(8):
                pixels.extend([30, 110, 220, 255 if 2 <= x < 6 and 2 <= y < 6 else 0])
        png(image, 8, 8, pixels, mode=4)
        state["sources"] = [{"id": "input", "type": "file", "path": str(source), "sha256": sha256(source)}]
        state["assets"] = [{"id": "icon", "path": "icon.png", "display_dp": [2, 2], "dpr": 1, "requires_transparency": True}]
        state["inventory"]["pages"] = [item("P01"), item("P02")]
        state["inventory"]["overlays"] = [item("O01")]
        state["inventory"]["animations"] = [item("A01")]
        excluded = item("X01");excluded.update(in_scope=False, exclusion_reason="visual demo only")
        state["inventory"]["system_carriers"] = [excluded]
        state["source_review"]["units"] = [{"id": "S-" + row["id"], "category": cat, "target": row["id"]} for cat, rows in state["inventory"].items() for row in rows]
        state_path.write_text(json.dumps(state))
        run("check_project.py", state_path, "--root", project, "--inputs", expect=1)
        state["project"]["git"]["decision"] = "none"
        state["scope"]["interface_languages"] = ["en"]
        state["inputs"].update(spec_zip={"path": str(source), "sha256": sha256(source)},
            reference_screenshots=[{"path": "icon.png", "sha256": sha256(image), "role": "synthetic layout fixture"}],
            purpose="Synthetic test", delivery_goal="visual_demo", first_release_scope=["home"],
            visual_direction={"preserve": "layout", "change": "colors"},
            review_plan={"cadence": "module", "simulator": "planned", "real_device": "unavailable; pending"})
        state_path.write_text(json.dumps(state))
        run("check_project.py", state_path, "--root", project, "--inputs")
        inspected = json.loads(run("inspect_assets.py", "--root", project, "--manifest", state_path))
        assert inspected["ok"]
        run("check_project.py", state_path, "--root", project)
        run("check_project.py", state_path, "--root", project, "--stage", "assets", expect=1)
        run("check_project.py", state_path, "--root", project, "--delivery", expect=1)
        data = json.loads(run("report_progress.py", state_path, "--format", "json"))
        assert data["categories"]["pages"]["source_total"] == 2
        assert data["categories"]["system_carriers"]["excluded"] == 1
        assert data["categories"]["pages"]["integrated"] == 0
        run("init_demo.py", "--root", project, "--name", "Overwrite", "--platform", "android", expect=1)
    print(json.dumps({"fixture_cli_sequence": "passed", "scripts_exercised": 5,
        "scope": "synthetic files only", "real_app_build": False, "device_test": False,
        "real_user_acceptance": False, "external_network": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
