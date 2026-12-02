"""只按当前包、模块修订、证据引用和安装记录识别有效验证；不替代设备回读。"""


def artifact_refs_valid(state, refs):
    artifacts = {a.get("id"): a for a in state.get("artifacts", [])}
    return bool(refs) and all(key in artifacts for key in refs)


def approval_valid(state, approval_id, gate=None, target=None, build=False):
    row = next((a for a in state.get("approvals", []) if a.get("id") == approval_id), {})
    if not row or row.get("status", "active") != "active":
        return False
    if not all(row.get(k) for k in ["user_quote", "at", "scope", "artifacts"]):
        return False
    artifacts = {a.get("id"): a for a in state.get("artifacts", [])}
    for ref in row["artifacts"]:
        actual = artifacts.get(ref.get("id"), {})
        if not actual.get("sha256") or ref.get("sha256") != actual["sha256"]:
            return False
    if gate and gate not in row.get("gates", []):
        return False
    if target and target not in row.get("targets", []):
        return False
    return not build or bool(state.get("latest_build_id") and row.get("build_id") == state["latest_build_id"])


def current_validations(state, item, environment=None, platform=None):
    build_id = state.get("latest_build_id")
    build = next((b for b in state.get("builds", []) if b.get("id") == build_id), {})
    artifacts = {a.get("id"): a for a in state.get("artifacts", [])}
    package = artifacts.get(build.get("artifact_id"), {})
    modules = {m.get("id"): m for m in state.get("modules", [])}
    matches = []
    for row in state.get("validations", []):
        if row.get("result") != "passed" or not build_id or row.get("build_id") != build_id:
            continue
        if environment and row.get("environment") != environment:
            continue
        if platform and row.get("platform") != platform:
            continue
        if row.get("platform") != build.get("platform") or not package.get("sha256") or row.get("package_sha256") != package["sha256"]:
            continue
        module = modules.get(row.get("module_id"), {})
        if not module or row.get("module_revision") != module.get("revision") or item.get("id") not in module.get("targets", []):
            continue
        if {"id": item.get("id"), "revision": item.get("revision")} not in row.get("targets", []):
            continue
        refs = row.get("evidence", [])
        if not row.get("id") or not row.get("at") or not artifact_refs_valid(state, refs):
            continue
        if row.get("environment") not in ["widget", "browser", "emulator", "device"]:
            continue
        if row.get("environment") in ["emulator", "device"]:
            if not row.get("device_id"):
                continue
            if not any(artifacts[k].get("kind") in ["device_capture", "device_report"] for k in refs):
                continue
            installed = any(i.get("device_id") == row["device_id"] and i.get("environment") == row["environment"]
                            and i.get("platform") == row["platform"] and i.get("installed_sha256") == package["sha256"]
                            and i.get("application_id") == build.get("application_id") and i.get("version") == build.get("version")
                            and i.get("evidence") in artifacts for i in build.get("installations", []))
            if not installed:
                continue
        matches.append(row)
    return matches
