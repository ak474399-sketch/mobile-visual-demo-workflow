"""离线核对开工资料；文件存在与哈希一致不代表内容完整或用户已确认。"""
from pathlib import Path
import hashlib
import zipfile
from common import sha256

PLACEHOLDERS = {"待填写", "待确认", "待定", "todo", "tbd", "unknown", "pending", "?"}


def filled(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip().lower() not in PLACEHOLDERS


def locate(root, value):
    path = Path(value)
    return path if path.is_absolute() else Path(root) / path


def check_inputs(state, root):
    errors = []
    data = state.get("inputs", {})
    project, scope = state.get("project", {}), state.get("scope", {})
    fields = {"产品名称": project.get("name"), "目标平台": project.get("platform"),
              "产品用途": data.get("purpose"), "交付终点": data.get("delivery_goal"),
              "项目位置": data.get("project_root"), "Git决定": project.get("git", {}).get("decision")}
    for key, value in fields.items():
        if not filled(value):
            errors.append("必填输入缺失或未确认: " + key)
    if project.get("platform") not in ["android", "ios", "both"]:
        errors.append("目标平台必须是android/ios/both")
    if data.get("delivery_goal") != "visual_demo":
        errors.append("本轮交付终点必须明确为visual_demo")
    if project.get("git", {}).get("decision") not in ["none", "local", "remote"]:
        errors.append("Git决定必须是none/local/remote，不得默认创建")
    for key, value in [("页面语言", scope.get("interface_languages")), ("首版范围", data.get("first_release_scope"))]:
        if not isinstance(value, list) or not value or any(not filled(v) for v in value):
            errors.append("必填输入缺失或未确认: " + key)
    for key in ["preserve", "change"]:
        if not filled(data.get("visual_direction", {}).get(key)):
            errors.append("视觉方向缺失: " + key + "（无要求也须明确填写）")
    for key in ["cadence", "simulator", "real_device"]:
        if not filled(data.get("review_plan", {}).get(key)):
            errors.append("验收安排缺失: " + key)
    if filled(data.get("project_root")):
        if locate(root, data["project_root"]).resolve() != Path(root).resolve():
            errors.append("项目位置与当前检查根目录不一致")
    spec = data.get("spec_zip", {})
    try:
        path = locate(root, spec.get("path", ""))
        if not path.is_file() or not zipfile.is_zipfile(path):
            errors.append("必填规格zip缺失或不可读")
        elif not spec.get("sha256") or sha256(path) != spec["sha256"]:
            errors.append("规格zip哈希缺失或已变化")
        else:
            with zipfile.ZipFile(path) as archive:
                if archive.testzip() is not None:
                    errors.append("规格zip成员校验失败")
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        errors.append("规格zip读取失败: " + str(error))
    refs = data.get("reference_screenshots", [])
    if not isinstance(refs, list) or not refs:
        errors.append("必填截图参考缺失（zip内截图可引用成员）")
        return errors
    for index, ref in enumerate(refs, 1):
        try:
            if not isinstance(ref, dict) or not filled(ref.get("role")):
                errors.append("截图参考缺用途: " + str(index))
                continue
            if ref.get("archive") and ref.get("member"):
                with zipfile.ZipFile(locate(root, ref["archive"])) as archive:
                    raw = archive.read(ref["member"])
            else:
                raw = locate(root, ref.get("path", "")).read_bytes()
            valid = raw.startswith(b"\x89PNG\r\n\x1a\n") or raw.startswith(b"\xff\xd8\xff") or (raw.startswith(b"RIFF") and raw[8:12] == b"WEBP")
            if not valid:
                errors.append("截图参考不是受支持的PNG/JPEG/WebP: " + str(index))
            if not ref.get("sha256") or hashlib.sha256(raw).hexdigest() != ref["sha256"]:
                errors.append("截图参考哈希缺失或已变化: " + str(index))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
            errors.append("截图参考读取失败: " + str(index) + " " + str(error))
    return errors
