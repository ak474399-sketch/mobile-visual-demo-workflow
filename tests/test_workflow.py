"""仅用合成文件做离线测试，不读取产品凭证、操作设备或连接外部服务。"""
import copy
import csv
import io
import json
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from common import CheckError, sha256
from init_demo import initialize
from scan_zip import scan
from inspect_assets import inspect_png, inspect_asset, paeth
from report_progress import progress
from check_project import check
from input_checks import check_inputs


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def png(path, width, height, pixels, mode=0, color=6, depth=8, trns=None):
    channels = {6: 4, 4: 2, 3: 1}[color]
    stride = width * channels
    previous, rows = bytes(stride), []
    for y in range(height):
        raw = bytes(pixels[y * stride:(y + 1) * stride])
        encoded = bytearray(stride)
        for i, value in enumerate(raw):
            a = raw[i - channels] if i >= channels else 0
            b = previous[i]
            c = previous[i - channels] if i >= channels else 0
            predictor = [0, a, b, (a + b) // 2, paeth(a, b, c)][mode]
            encoded[i] = (value - predictor) & 255
        rows.append(bytes([mode]) + encoded)
        previous = raw
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, color, 0, 0, 0))
    if color == 3:
        data += chunk(b"PLTE", bytes([255, 255, 255, 0, 80, 200]))
    if trns is not None:
        data += chunk(b"tRNS", trns)
    data += chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b"")
    Path(path).write_bytes(data)


def base_state():
    return json.loads((ROOT / "assets/templates/project.json").read_text(encoding="utf-8"))


def item(key="P01"):
    return {"id": key, "title": "Synthetic page", "revision": 1, "in_scope": True,
            "states": ["normal", "empty"], "design": "draft", "integration": "not_started",
            "verified_on": [], "app_acceptance": "pending", "evidence": []}


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def artifact(self, state, key="art", name="artifact.txt", data=b"synthetic"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        row = {"id": key, "path": name, "sha256": sha256(path), "kind": "doc"}
        state["artifacts"].append(row)
        return row

    def confirm_scope(self, state):
        artifact = self.artifact(state, "scope", "scope.md")
        state["scope"]["confirmed"] = True
        state["approvals"].append({"id": "scope-ok", "kind": "gate", "scope": "demo only",
            "user_quote": "合成测试确认，仅用于单元测试", "at": "2000-01-01", "gates": ["scope"],
            "artifacts": [{"id": artifact["id"], "sha256": artifact["sha256"]}]})
        state["stages"]["scope"].update(status="approved", approval_id="scope-ok", scope="Synthetic scope", criteria=["Synthetic confirmation"])

    def fill_inputs(self, state):
        png(self.root / "reference.png", 1, 1, [20, 80, 200, 255])
        with zipfile.ZipFile(self.root / "spec.zip", "w") as archive:
            archive.writestr("spec.md", "Synthetic specification only")
            archive.write(self.root / "reference.png", "reference.png")
        state["project"].update(name="Synthetic demo", platform="android")
        state["project"]["git"]["decision"] = "none"
        state["scope"]["interface_languages"] = ["en"]
        state["inputs"] = {"spec_zip": {"path": "spec.zip", "sha256": sha256(self.root / "spec.zip")},
            "reference_screenshots": [{"path": "reference.png", "sha256": sha256(self.root / "reference.png"), "role": "layout reference"}],
            "purpose": "Synthetic visual demo", "delivery_goal": "visual_demo", "first_release_scope": ["home"],
            "visual_direction": {"preserve": "hierarchy", "change": "palette"},
            "review_plan": {"cadence": "per module", "simulator": "planned", "real_device": "not available; pending device"},
            "project_root": "."}

    def fill_mapping(self, state):
        import hashlib
        with zipfile.ZipFile(self.root / "spec.zip") as archive:
            files = [{"member": n, "sha256": hashlib.sha256(archive.read(n)).hexdigest(), "role": "requirements" if n.endswith(".md") else "reference", "reason": "Synthetic fixture", "reviewed": True} for n in archive.namelist()]
        if not any(a.get("id") == "scope" for a in state["artifacts"]):
            self.artifact(state, "scope", "scope.md")
        a = next(a for a in state["artifacts"] if a["id"] == "scope")
        units = []
        for cat, rows in state["inventory"].items():
            for row in rows:
                units.append({"id": "S-" + row["id"], "member": "spec.md", "locator": "Synthetic section " + row["id"], "category": cat, "target": row["id"]})
        if not units:
            state["inventory"]["pages"] = [item()]
            units = [{"id": "S-P01", "member": "spec.md", "locator": "Synthetic home", "category": "pages", "target": "P01"}]
        state["source_review"] = {"zip_sha256": sha256(self.root / "spec.zip"), "complete": True, "files": files, "units": units, "approval_id": "source-ok"}
        state["approvals"].append({"id": "source-ok", "kind": "gate", "scope": "Synthetic source review", "user_quote": "Synthetic only", "at": "2000-01-01", "gates": ["source_review"], "artifacts": [{"id": a["id"], "sha256": a["sha256"]}]})

    def test_strict_inputs_block_missing_zip_or_screenshot(self):
        state = base_state(); self.fill_inputs(state)
        self.assertEqual([], check_inputs(state, self.root))
        state["inputs"]["reference_screenshots"] = []
        self.assertFalse(check(state, self.root, inputs=True)["ok"])
        self.fill_inputs(state); (self.root / "spec.zip").unlink()
        self.assertFalse(check(state, self.root, inputs=True)["ok"])

    def test_inputs_reject_placeholders_and_changed_files(self):
        state = base_state(); self.fill_inputs(state)
        state["project"]["name"] = "待确认"
        self.assertTrue(check_inputs(state, self.root))
        state["project"]["name"] = "Synthetic"
        state["scope"]["interface_languages"] = ["unknown"]
        self.assertTrue(check_inputs(state, self.root))
        self.fill_inputs(state); (self.root / "reference.png").write_bytes(b"changed")
        self.assertTrue(check_inputs(state, self.root))

    def test_archived_reference_and_unavailable_device_plan_are_valid_inputs(self):
        state = base_state(); self.fill_inputs(state)
        ref = state["inputs"]["reference_screenshots"][0]
        ref.pop("path"); ref.update(archive="spec.zip", member="reference.png")
        (self.root / "reference.png").unlink()
        self.assertEqual([], check_inputs(state, self.root))
        self.assertTrue(check(state, self.root, inputs=True)["ok"])
        self.assertEqual([], state["builds"])

    def test_input_gate_applies_before_generation_but_allows_intake(self):
        state = base_state()
        self.assertTrue(check(state, self.root)["ok"])
        state["stages"]["representative"]["status"] = "in_progress"
        self.assertFalse(check(state, self.root)["ok"])
        state["stages"]["representative"]["status"] = "not_started"
        self.assertTrue(check(state, self.root)["ok"])
        self.assertFalse(check(state, self.root, stage="assets")["ok"])

    def test_init_creates_only_documents_and_refuses_overwrite(self):
        result = initialize(self.root, "Synthetic demo")
        self.assertFalse(result["git_created"])
        self.assertFalse(result["app_created"])
        self.assertFalse((self.root / ".git").exists())
        before = (self.root / "workflow/project.json").read_bytes()
        with self.assertRaises(CheckError):
            initialize(self.root, "Overwrite")
        self.assertEqual(before, (self.root / "workflow/project.json").read_bytes())

    def test_zip_read_only_metadata_csv_and_unsafe_paths(self):
        path = self.root / "source.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("spec/data.csv", "name,value\none,1\ntwo,2\n")
            archive.writestr("__MACOSX/._data.csv", b"metadata")
            archive.writestr("../escape.sh", b"do not execute")
        data = scan(path)
        self.assertEqual(data["members"][0]["csv_data_rows"], 2)
        self.assertTrue(data["members"][1]["unsafe_extraction_path"])
        self.assertEqual(len(data["ignored_metadata"]), 1)
        self.assertFalse((self.root / "spec").exists())

    def test_all_five_png_filters_produce_same_alpha_bounds(self):
        pixels = []
        for y in range(3):
            for x in range(4):
                pixels.extend([20, 80, 200, 255 if y == 1 and x in [1, 2] else 0])
        for mode in range(5):
            path = self.root / (str(mode) + ".png")
            png(path, 4, 3, pixels, mode)
            data = inspect_png(path)
            self.assertTrue(data["has_transparency"])
            self.assertEqual(data["visible_bounds_alpha_gt_16"], [1, 1, 2, 1])

    def test_palette_and_grayscale_alpha_supported(self):
        path = self.root / "palette.png"
        png(path, 2, 1, [0, 1], color=3, trns=bytes([0, 255]))
        self.assertEqual(inspect_png(path)["transparent_fraction"], .5)
        png(path, 2, 1, [10, 0, 200, 255], color=4)
        self.assertEqual(inspect_png(path)["transparent_fraction"], .5)

    def test_fake_checkerboard_is_not_transparency(self):
        path = self.root / "fake.png"
        png(path, 2, 2, [200, 200, 200, 255, 255, 255, 255, 255] * 2)
        result = inspect_asset(self.root, {"id": "fake", "path": "fake.png", "requires_transparency": True})
        self.assertTrue(result["errors"])
        self.assertFalse(result["has_transparency"])

    def test_small_subject_fails_effective_pixel_requirement(self):
        pixels = []
        for y in range(128):
            for x in range(128):
                pixels.extend([20, 80, 200, 255 if 60 <= x < 68 and 60 <= y < 68 else 0])
        png(self.root / "small.png", 128, 128, pixels)
        result = inspect_asset(self.root, {"id": "small", "path": "small.png", "requires_transparency": True,
                                          "display_dp": [56, 56], "dpr": 3, "crop_to_bounds": True})
        self.assertGreater(result["required_native_scale"], 1)
        self.assertTrue(result["errors"])

    def test_crc_corruption_and_unsupported_depth_do_not_pass(self):
        path = self.root / "corrupt.png"
        png(path, 1, 1, [0, 0, 0, 255])
        data = bytearray(path.read_bytes()); data[20] ^= 1; path.write_bytes(data)
        with self.assertRaises(CheckError):
            inspect_png(path)
        png(path, 1, 1, [0, 0, 0, 255], depth=16)
        self.assertEqual(inspect_png(path)["analysis"], "unsupported")

    def test_asset_path_escape_rejected(self):
        result = inspect_asset(self.root, {"id": "escape", "path": "../outside.png"})
        self.assertTrue(result["errors"])

    def test_progress_does_not_count_states_frames_or_excluded_as_complete(self):
        state = base_state(); page = item(); page.update(states=["state"] * 100, frames=500, integration="done")
        excluded = item("P02"); excluded.update(in_scope=False, exclusion_reason="out of scope", integration="not_started")
        state["inventory"]["pages"] = [page, excluded]
        state["source_review"]["units"] = [{"id": "S1", "category": "pages", "target": "P01"}, {"id": "S2", "category": "pages", "target": "P02"}]
        row = progress(state)["categories"]["pages"]
        self.assertEqual((row["source_total"], row["in_scope"], row["integrated"], row["excluded"]), (2, 1, 1, 1))

    def test_changed_artifact_hash_and_revision_invalidate_approval(self):
        state = base_state(); artifact = self.artifact(state)
        page = item(); page["design"] = "approved"; state["inventory"]["pages"] = [page]
        state["approvals"] = [{"id": "ok", "kind": "design", "scope": "P01", "at": "2000-01-01",
            "user_quote": "synthetic acceptance", "targets": [{"id": "P01", "revision": 1}],
            "artifacts": [{"id": "art", "sha256": artifact["sha256"]}]}]
        self.assertTrue(check(state, self.root)["ok"])
        page["revision"] = 2
        self.assertFalse(check(state, self.root)["ok"])
        page["revision"] = 1
        (self.root / "artifact.txt").write_text("changed")
        self.assertFalse(check(state, self.root)["ok"])

    def test_superseded_approval_does_not_block_a_new_draft(self):
        state = base_state(); artifact = self.artifact(state)
        page = item(); page["revision"] = 2; state["inventory"]["pages"] = [page]
        state["approvals"] = [{"id": "old", "kind": "design", "status": "superseded", "scope": "old P01",
            "at": "2000-01-01", "user_quote": "synthetic old acceptance",
            "targets": [{"id": "P01", "revision": 1}], "artifacts": [{"id": "art", "sha256": "old-hash"}]}]
        self.assertTrue(check(state, self.root)["ok"])
        page["design"] = "approved"
        self.assertFalse(check(state, self.root)["ok"])

    def test_app_approval_needs_current_build_and_completed_integration(self):
        state = base_state(); artifact = self.artifact(state); page = item()
        page.update(app_acceptance="approved", integration="done", evidence=["art"])
        state["modules"] = [{"id": "home", "revision": 1, "targets": ["P01"], "gates": {}}]
        state["inventory"]["pages"] = [page]
        state["approvals"] = [{"id": "app-ok", "kind": "app", "scope": "P01", "at": "2000-01-01",
            "user_quote": "synthetic", "targets": [{"id": "P01", "revision": 1}],
            "artifacts": [{"id": "art", "sha256": artifact["sha256"]}], "build_id": None}]
        self.assertFalse(check(state, self.root)["ok"])
        state["latest_build_id"] = "b2";state["builds"] = [{"id": "b2", "artifact_id": "art"}];state["approvals"][0]["build_id"] = "b1"
        self.assertFalse(check(state, self.root)["ok"])
        state["approvals"][0]["build_id"] = "b2"
        self.assertTrue(check(state, self.root)["ok"])
        page["integration"] = "partial"
        self.assertFalse(check(state, self.root)["ok"])

    def test_inventory_duplicates_and_missing_evidence_fail(self):
        state = base_state(); state["inventory"]["pages"] = [item(), item()]
        self.assertFalse(check(state, self.root)["ok"])
        state["inventory"]["pages"] = [item()];state["inventory"]["pages"][0]["integration"] = "done"
        self.assertFalse(check(state, self.root)["ok"])

    def test_stage_needs_scope_and_matching_gate(self):
        state = base_state();self.confirm_scope(state)
        stage = state["stages"]["assets"]
        stage.update(scope="icons", criteria=["visible and approved"], status="approved", approval_id="scope-ok")
        self.assertFalse(check(state, self.root, stage="assets")["ok"])
        stage.update(status="in_progress", approval_id=None, requires=["representative"])
        self.assertFalse(check(state, self.root, stage="assets")["ok"])

    def test_delivery_identity_installation_and_hash_guards(self):
        initialize(self.root, "Metadata test")
        state = base_state();self.confirm_scope(state);self.fill_inputs(state);self.fill_mapping(state)
        artifact = self.artifact(state, "package", "candidate.bin", b"synthetic, not an actual APK")
        state["project"]["test_application_id"] = "dev.example.test"
        state["latest_build_id"] = "b1"
        build = {"id": "b1", "artifact_id": "package", "application_id": "dev.example.test", "version": "1+1",
                 "environment": "test", "platform": "android", "signing": "debug", "sdk_mode": "disabled", "identity_verified": True,
                 "identity_evidence": "scope", "installations": []}
        state["builds"] = [build]
        self.assertTrue(check(state, self.root, delivery=True)["ok"])
        build["environment"] = "production"
        self.assertFalse(check(state, self.root, delivery=True)["ok"])
        build["environment"] = "test";build["application_id"] = "wrong.product"
        self.assertFalse(check(state, self.root, delivery=True)["ok"])
        build["application_id"] = "dev.example.test"
        build["installations"] = [{"device_id": "synthetic-emulator", "application_id": "dev.example.test",
            "version": "1+1", "installed_sha256": "wrong", "evidence": "scope"}]
        self.assertFalse(check(state, self.root, delivery=True)["ok"])

    def test_empty_inventory_is_not_complete_and_template_is_not_ready(self):
        state = base_state()
        self.assertTrue(check(state, self.root)["ok"])
        self.assertFalse(check(state, self.root, stage="assets")["ok"])
        self.assertFalse(check(state, self.root, require_complete=True)["ok"])

    def test_source_file_fingerprint_detects_changed_input(self):
        path = self.root / "source.md";path.write_text("original")
        state = base_state();state["sources"] = [{"id": "s1", "type": "file", "path": "source.md", "sha256": sha256(path)}]
        self.assertTrue(check(state, self.root)["ok"])
        path.write_text("changed")
        self.assertFalse(check(state, self.root)["ok"])


if __name__ == "__main__":
    unittest.main()
