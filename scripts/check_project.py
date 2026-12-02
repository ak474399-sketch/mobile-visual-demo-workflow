#!/usr/bin/env python3
"""校验声明、产物哈希、验收修订与交付身份；不证明视觉/用户原话/设备事实。"""
import argparse
from pathlib import Path
from common import CheckError, inside, output, read_json, sha256
from report_progress import CATEGORIES, progress
from input_checks import check_inputs
from workflow_rules import check_stages, check_modules, check_source_map, check_final
from evidence import current_validations

STATES = {"not_started", "in_progress", "ready_for_review", "complete", "approved", "waived", "blocked", "not_applicable"}


def check(state, root, stage=None, delivery=False, require_complete=False, inputs=False, final=False, module_id=None, module_gate=None):
    errors, warnings = [], []
    if not isinstance(state, dict):
        return {"ok": False, "errors": ["项目台账根节点必须为对象"], "warnings": [], "progress": None}
    for field in ["project", "scope", "inputs", "stages", "inventory", "source_review"]:
        if not isinstance(state.get(field, {}), dict):
            errors.append(field + "必须为对象，不能为null或列表")
    for field in ["spec_zip", "review_plan", "visual_direction"]:
        if isinstance(state.get("inputs", {}), dict) and not isinstance(state.get("inputs", {}).get(field, {}), dict):
            errors.append("inputs." + field + "必须为对象，不能为null或列表")
    if errors:
        return {"ok": False, "errors": errors, "warnings": [], "progress": None}
    delivery = delivery or final
    require_complete = require_complete or final
    def fail(message):
        errors.append(message)
    if state.get("schema_version") != 2:
        fail("schema_version必须为2；旧台账先按迁移说明补齐，不自动继承验收")
    if state.get("scope", {}).get("mode") != "visual_demo":
        fail("本skill校验范围仅为visual_demo；真实功能需另行明确实施范围")
    input_errors = check_inputs(state, root)
    module_active = any(g.get("status", "not_started") not in ["not_started", "blocked"]
                        for m in state.get("modules", []) for g in m.get("gates", {}).values())
    active = module_active or any(key != "scope" and row.get("status") not in ["not_started", "not_applicable", "blocked"]
                 for key, row in state.get("stages", {}).items())
    if inputs or delivery or require_complete or module_id or active or (stage and stage != "scope"):
        errors.extend(input_errors)
    elif input_errors:
        warnings.append("必填输入未齐；仅可盘点补材料，不能开始设计/生成/实现。运行 --inputs 查看缺项")
    artifacts = {}
    for row in state.get("artifacts", []):
        key = row.get("id")
        if not key or key in artifacts:
            fail("产物id缺失或重复: " + str(key))
            continue
        artifacts[key] = row
        try:
            path = inside(root, row.get("path", ""))
            if not path.is_file():
                fail("产物不存在: " + str(key))
            elif not row.get("sha256") or sha256(path) != row["sha256"]:
                fail("产物哈希缺失或不匹配: " + str(key))
        except (CheckError, OSError) as error:
            fail(str(error))
    for source in state.get("sources", []):
        if source.get("type") != "file":
            continue
        try:
            source_path = Path(source.get("path", ""))
            if not source_path.is_absolute():
                source_path = inside(root, source.get("path", ""))
            if not source_path.is_file() or not source.get("sha256") or sha256(source_path) != source["sha256"]:
                fail("输入文件缺失或哈希不匹配: " + str(source.get("id")))
        except (CheckError, OSError) as error:
            fail(str(error))
    approvals = {}
    for row in state.get("approvals", []):
        key = row.get("id")
        if not key or key in approvals:
            fail("验收id缺失或重复: " + str(key))
            continue
        approvals[key] = row
        if not row.get("user_quote", "").strip() or not row.get("at") or not row.get("scope", "").strip():
            fail("验收缺用户原话、时间或范围: " + str(key))
        if row.get("status", "active") not in ["active", "superseded"]:
            fail("无效验收记录状态: " + str(key))
        if row.get("status") == "superseded":
            continue
        for ref in row.get("artifacts", []):
            actual = artifacts.get(ref.get("id"))
            if not actual or actual.get("sha256") != ref.get("sha256"):
                fail("验收绑定产物不存在/已过期: " + str(key))
    def accepted(item, kind):
        for row in approvals.values():
            if row.get("status") == "superseded" or row.get("kind") != kind:
                continue
            targets = row.get("targets", [])
            match = any(v.get("id") == item["id"] and v.get("revision") == item.get("revision") for v in targets)
            if not match or not row.get("artifacts"):
                continue
            if kind == "app" and (not state.get("latest_build_id") or row.get("build_id") != state.get("latest_build_id")):
                continue
            return True
        return False
    build_ids = [row.get("id") for row in state.get("builds", [])]
    if len(build_ids) != len(set(build_ids)):
        fail("构建id重复")
    if state.get("latest_build_id") is not None and state["latest_build_id"] not in build_ids:
        fail("latest_build_id没有对应构建记录")
    inventory_ids = set()
    for category in CATEGORIES:
        for row in state.get("inventory", {}).get(category, []):
            key = row.get("id")
            if not key or key in inventory_ids:
                fail("库存id缺失或跨类别重复: " + str(key))
                continue
            inventory_ids.add(key)
            if not isinstance(row.get("revision"), int) or row["revision"] < 1:
                fail("库存revision必须为正整数: " + key)
            if row.get("design") not in ["not_started", "draft", "approved"]:
                fail("无效design状态: " + key)
            if row.get("integration") not in ["not_started", "partial", "done"]:
                fail("无效integration状态: " + key)
            if row.get("app_acceptance") not in ["pending", "approved"]:
                fail("无效app_acceptance状态: " + key)
            if not row.get("in_scope", True) and not row.get("exclusion_reason", "").strip():
                fail("排除项缺原因: " + key)
            if row.get("design") == "approved" and not accepted(row, "design"):
                fail("设计通过缺当前修订的绑定验收: " + key)
            if row.get("app_acceptance") == "approved" and row.get("integration") != "done":
                fail("尚未完整接入不能标App通过: " + key)
            if row.get("app_acceptance") == "approved" and not accepted(row, "app"):
                fail("App通过缺当前修订/当前包的绑定验收: " + key)
            refs = row.get("evidence", [])
            for env in row.get("verified_on", []):
                if not current_validations(state, row, env):
                    warnings.append("历史/未绑定验证不计当前进度: " + key + ":" + env)
            if row.get("integration") == "done" and not refs:
                fail("已接入项缺证据引用: " + key)
            if any(ref not in artifacts for ref in refs):
                fail("库存证据引用失效: " + key)
            platforms = row.get("verified_on", [])
            if any(value not in ["widget", "browser", "emulator", "device"] for value in platforms):
                fail("无效验证环境: " + key)
            if platforms and not refs:
                fail("有验证声明但无证据: " + key)
    stages = state.get("stages", {})
    for key, row in stages.items():
        status = row.get("status")
        if status not in STATES:
            fail("无效阶段状态: " + key)
        if status in ["approved", "waived"] and (row.get("approval_id") not in approvals or approvals[row["approval_id"]].get("status") == "superseded"):
            fail("阶段通过/用户免审缺验收引用: " + key)
        elif status in ["approved", "waived"] and key not in approvals[row["approval_id"]].get("gates", []):
            fail("阶段验收范围不匹配: " + key)
        if status == "not_applicable" and not row.get("reason", "").strip():
            fail("不适用阶段缺原因: " + key)
    errors.extend(check_stages(state, stage))
    errors.extend(check_modules(state, module_id, module_gate))
    if active or delivery or module_id or (stage and stage != "scope") or state.get("scope", {}).get("confirmed"):
        errors.extend(check_source_map(state, root))
    if (delivery or active or module_id or (stage and stage != "scope")) and not state.get("scope", {}).get("confirmed"):
        fail("本轮范围尚未确认")
    if state.get("scope", {}).get("confirmed") and stages.get("scope", {}).get("status") not in ["approved", "waived"]:
        fail("范围确认缺scope阶段的通过/授权记录")
    if stage:
        if stage not in stages:
            fail("阶段不存在: " + stage)
        else:
            current = stages[stage]
            if not current.get("scope", "").strip() or not current.get("criteria"):
                fail("阶段未准备好：缺scope或criteria: " + stage)
            for key in current.get("requires", []):
                status = stages.get(key, {}).get("status")
                requires_review = stages.get(key, {}).get("requires_user_review", False)
                valid = ["approved", "waived", "not_applicable"] if requires_review else ["complete", "approved", "waived", "not_applicable"]
                if status not in valid:
                    fail("前置阶段未满足本项目约定: " + key)
    if delivery:
        builds = {row.get("id"): row for row in state.get("builds", [])}
        build = builds.get(state.get("latest_build_id"))
        if not build:
            fail("未指定有效latest_build_id")
        else:
            if build.get("environment") != "test":
                fail("视觉Demo交付必须标明独立test环境")
            expected = state.get("project", {}).get("test_application_id")
            platform = state.get("project", {}).get("platform")
            if platform not in ["android", "ios"] or build.get("platform") != platform:
                fail("候选须按android/ios分平台建台账并匹配构建platform；both不能作为单一交付身份")
            if not expected or build.get("application_id") != expected:
                fail("交付包身份与本项目测试包名不一致")
            if build.get("signing") not in ["debug", "test", "simulator"]:
                fail("签名类别不是已声明的测试/调试身份")
            if build.get("sdk_mode") not in ["disabled", "mock", "isolated_test"]:
                fail("SDK状态未知或非隔离测试配置")
            if not build.get("version") or not build.get("identity_verified"):
                fail("缺版本或实际身份核对声明")
            if build.get("identity_evidence") not in artifacts:
                fail("缺身份核对证据产物")
            artifact = artifacts.get(build.get("artifact_id"))
            if not artifact:
                fail("交付包缺有效产物引用")
            for installation in build.get("installations", []):
                if not artifact or installation.get("installed_sha256") != artifact.get("sha256"):
                    fail("安装哈希与交付包不一致")
                if installation.get("platform") != build.get("platform") or installation.get("environment") not in ["emulator", "device"]:
                    fail("安装记录缺匹配平台或模拟器/真机类别")
                if installation.get("application_id") != expected or installation.get("version") != build.get("version"):
                    fail("设备回读身份/版本与候选不一致")
                if not installation.get("device_id") or installation.get("evidence") not in artifacts:
                    fail("设备安装声明缺目标或证据")
            if not build.get("installations"):
                warnings.append("没有设备安装回读，本次只能报告已构建而非已安装")
        for name in ["PROJECT_HANDOFF.md", "docs/DELIVERY.md"]:
            if not (Path(root) / name).is_file():
                fail("交付缺说明文件: " + name)
    if final:
        errors.extend(check_stages(state, "handoff"))
        errors.extend(check_final(state))
    data = progress(state)
    remaining = [key for row in data["categories"].values() for key in row["remaining_ids"]]
    if require_complete and not state.get("inventory", {}).get("pages"):
        fail("最终完整交付的页面清单不能为空")
    if require_complete and remaining:
        fail("本版范围还有未接入项: " + ", ".join(remaining))
    if not state.get("inventory", {}).get("pages"):
        warnings.append("页面清单为空；模板通过结构检查不代表需求盘点完成或可以构建")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "proves": "declared metadata, references and local file hashes only", "progress": data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("--root")
    parser.add_argument("--stage")
    parser.add_argument("--inputs", action="store_true", help="严格检查开工必填输入")
    parser.add_argument("--delivery", action="store_true")
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--module-id")
    parser.add_argument("--module-gate", choices=["preview", "icons", "recomposition", "native", "module"])
    parser.add_argument("--final", action="store_true", help="最终验收：含当前设计/模块/设备/回归与用户确认，不允许用候选检查代替")
    parser.add_argument("--output")
    args = parser.parse_args()
    if bool(args.module_id) != bool(args.module_gate):
        parser.error("--module-id与--module-gate必须同时提供")
    root = args.root or Path(args.project).resolve().parent.parent
    try:
        data = check(read_json(args.project), root, args.stage, args.delivery, args.require_complete, args.inputs, args.final, args.module_id, args.module_gate)
        output(data, args.output)
        raise SystemExit(0 if data["ok"] else 1)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
