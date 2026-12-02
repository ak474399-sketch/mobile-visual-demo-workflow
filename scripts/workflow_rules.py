"""阶段依赖、模块确认、源规格映射和最终验收的离线规则。"""
import hashlib
import zipfile
from pathlib import PurePosixPath
from input_checks import locate
from evidence import approval_valid, current_validations

CATEGORIES = ["pages", "overlays", "animations", "system_carriers", "notifications"]
REQUIRES = {"scope": [], "representative": ["scope"], "assets": ["representative"],
            "recomposition": ["assets"], "primary": ["recomposition"], "modules": ["primary"],
            "motion": ["representative"], "candidate": ["primary", "modules", "motion"], "handoff": ["candidate"]}
GATES = ["preview", "icons", "recomposition", "native", "module"]


def check_stages(state, requested=None):
    errors = []
    stages = state.get("stages", {})
    for key, deps in REQUIRES.items():
        if key not in stages:
            errors.append("缺必备阶段: " + key)
            continue
        row = stages[key]
        if not set(deps).issubset(row.get("requires", [])):
            errors.append("必要阶段依赖被移除: " + key)
        status = row.get("status")
        if status == "not_applicable":
            if not row.get("reason") or not approval_valid(state, row.get("approval_id"), gate=key):
                errors.append("不适用阶段须有原因及当前用户确认: " + key)
        active = status in ["in_progress", "ready_for_review", "complete", "approved", "waived"] or requested == key
        if not active:
            continue
        if not row.get("scope", "").strip() or not row.get("criteria") or any(not isinstance(x, str) or not x.strip() for x in row.get("criteria", [])):
            errors.append("阶段缺真实范围或验收条件: " + key)
        for dep in set(deps) | set(row.get("requires", [])):
            parent = stages.get(dep, {})
            if parent.get("status") not in ["approved", "waived", "not_applicable"]:
                errors.append("前置阶段尚未确认: " + key + " <- " + dep)
                continue
            if not approval_valid(state, parent.get("approval_id"), gate=dep):
                errors.append("前置阶段确认已失效: " + dep)
    return errors


def check_modules(state, requested_id=None, requested_gate=None):
    errors, covered = [], set()
    if requested_id and not any(m.get("id") == requested_id for m in state.get("modules", [])):
        errors.append("未找到请求模块: " + requested_id)
    inventory = {p["id"]: p for rows in state.get("inventory", {}).values() for p in rows if p.get("id")}
    ids = set()
    for module in state.get("modules", []):
        key = module.get("id")
        if not key or key in ids or not isinstance(module.get("revision"), int) or module["revision"] < 1:
            errors.append("模块编号/修订无效或重复: " + str(key))
            continue
        ids.add(key)
        targets = module.get("targets", [])
        if not targets or any(t not in inventory for t in targets) or covered.intersection(targets):
            errors.append("模块目标缺失、失效或重复归属: " + key)
        covered.update(targets)
        previous = None
        for phase in GATES:
            gate = module.get("gates", {}).get(phase, {})
            status = gate.get("status", "not_started")
            if status not in ["not_started", "in_progress", "ready_for_review", "approved", "blocked", "not_applicable"]:
                errors.append("无效模块关卡状态: " + key + ":" + phase)
            active = status not in ["not_started", "blocked"] or (requested_id == key and requested_gate == phase)
            if active and previous is not None and previous.get("status") not in ["approved", "not_applicable"]:
                errors.append("模块跳过前置确认: " + key + ":" + phase)
            if status in ["approved", "not_applicable"]:
                target = {"id": key, "revision": module["revision"]}
                if not approval_valid(state, gate.get("approval_id"), gate=key + ":" + phase, target=target, build=phase in ["native", "module"]):
                    errors.append("模块确认缺当前修订/包/产物记录: " + key + ":" + phase)
                if status == "not_applicable" and (phase != "icons" or not gate.get("reason")):
                    errors.append("仅无位图的icons关卡可有依据地不适用: " + key)
            if phase == "module" and status == "approved":
                for target_id in targets:
                    page = inventory.get(target_id, {})
                    if page.get("in_scope", True) and any(not current_validations(state, page, env) for env in ["emulator", "device"]):
                        errors.append("模块完整验收缺当前模拟器/真机结果: " + key)
                        break
            previous = gate
    for page in inventory.values():
        if page.get("in_scope", True) and (page.get("integration") in ["partial", "done"] or page.get("app_acceptance") == "approved") and page["id"] not in covered:
            errors.append("已开始实现的条目未归属模块: " + page["id"])
    return errors


def check_source_map(state, root):
    errors = []
    review = state.get("source_review", {})
    spec = state.get("inputs", {}).get("spec_zip", {})
    if not review.get("complete") or review.get("zip_sha256") != spec.get("sha256"):
        return ["规格映射未完成或绑定的zip已变化"]
    if not approval_valid(state, review.get("approval_id"), gate="source_review"):
        errors.append("规格覆盖清单缺用户确认")
    try:
        with zipfile.ZipFile(locate(root, spec.get("path", ""))) as archive:
            members = {}
            for info in archive.infolist():
                parts = PurePosixPath(info.filename.replace("\\", "/")).parts
                if info.is_dir() or "__MACOSX" in parts or PurePosixPath(info.filename).name.startswith("._"):
                    continue
                members[info.filename] = hashlib.sha256(archive.read(info)).hexdigest()
    except (OSError, ValueError, TypeError, RuntimeError, zipfile.BadZipFile):
        return errors + ["无法核对源zip成员"]
    files = review.get("files", [])
    if len({f.get("member") for f in files}) != len(files) or {f.get("member") for f in files} != set(members):
        errors.append("zip存在未分类/重复/失效成员；不能宣称盘点完整")
    requirements = set()
    for row in files:
        if row.get("sha256") != members.get(row.get("member")) or not row.get("reviewed"):
            errors.append("源文件未核对或哈希已变化: " + str(row.get("member")))
        if row.get("role") == "requirements":
            requirements.add(row.get("member"))
        elif row.get("role") not in ["reference", "context", "excluded"] or not row.get("reason"):
            errors.append("非需求源文件缺分类依据: " + str(row.get("member")))
    inventory = {p["id"]: cat for cat, rows in state.get("inventory", {}).items() for p in rows if p.get("id")}
    targets, ids, unit_files = set(), set(), set()
    for unit in review.get("units", []):
        key, target, cat = unit.get("id"), unit.get("target"), unit.get("category")
        if not key or key in ids:
            errors.append("源条目编号缺失或重复")
        ids.add(key)
        if not unit.get("locator"):
            errors.append("源条目缺章节/表行/用户决定定位: " + str(key))
        if unit.get("origin", "zip") == "zip":
            if unit.get("member") not in requirements:
                errors.append("源条目未指向需求文件: " + str(key))
            unit_files.add(unit.get("member"))
        elif unit.get("origin") == "user_decision":
            if not approval_valid(state, unit.get("approval_id"), gate="scope_addition"):
                errors.append("新增范围缺用户决定: " + str(key))
        else:
            errors.append("源条目来源无效: " + str(key))
        if not target or target not in inventory or inventory.get(target) != cat or target in targets:
            errors.append("源条目未映射/类别错误/重复映射: " + str(key))
        targets.add(target)
    if requirements - unit_files:
        errors.append("需求文件没有可定位的覆盖条目")
    if set(inventory) - targets:
        errors.append("库存条目未关联规格或新增决定: " + ", ".join(sorted(set(inventory) - targets)))
    if not review.get("units"):
        errors.append("源条目清单不能为空")
    return errors


def check_final(state):
    errors = []
    if not state.get("modules"):
        errors.append("最终验收模块清单为空")
    for module in state.get("modules", []):
        if module.get("gates", {}).get("module", {}).get("status") != "approved":
            errors.append("模块尚未完整验收: " + str(module.get("id")))
    for rows in state.get("inventory", {}).values():
        for page in rows:
            if not page.get("in_scope", True):
                continue
            if page.get("design") != "approved" or page.get("app_acceptance") != "approved" or page.get("integration") != "done":
                errors.append("最终验收缺设计/接入/App通过: " + page["id"])
            for env in ["emulator", "device"]:
                if not current_validations(state, page, env):
                    errors.append("最终验收缺当前包验证: " + page["id"] + ":" + env)
    passed = [x for x in state.get("regressions", []) if x.get("build_id") == state.get("latest_build_id") and x.get("result") == "passed"]
    module_ids = {m.get("id") for m in state.get("modules", [])}
    artifacts = {a.get("id"): a for a in state.get("artifacts", [])}
    passed = [x for x in passed if x.get("paths") and x.get("evidence") and all(e in artifacts for e in x["evidence"])]
    if not any(set(x.get("modules", [])) == module_ids and approval_valid(state, x.get("approval_id"), gate="final", build=True) for x in passed):
        errors.append("缺当前包、全部模块的最终回归与用户确认")
    return errors
