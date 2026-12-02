"""状态脚本共用的只读路径与哈希检查；不执行项目代码。"""
import hashlib
import json
from pathlib import Path


class CheckError(ValueError):
    pass


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def inside(root, relative):
    """产物必须是根目录内的相对路径，连同符号链接逃逸一起检查。"""
    root = Path(root).resolve()
    part = Path(relative)
    if part.is_absolute():
        raise CheckError("产物路径必须相对项目根目录: " + str(relative))
    path = (root / part).resolve()
    try:
        path.relative_to(root)
    except ValueError as error:
        raise CheckError("产物路径越出项目目录: " + str(relative)) from error
    return path


def sha256(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def output(data, destination=None):
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if destination:
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
