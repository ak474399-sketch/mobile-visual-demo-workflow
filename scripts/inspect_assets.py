#!/usr/bin/env python3
"""只读PNG结构、Alpha和主体像素检查；支持非交错8位PNG，不修改图片。"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path
from common import CheckError, inside, output, read_json, sha256

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def paeth(a, b, c):
    p = a + b - c
    distances = [abs(p - a), abs(p - b), abs(p - c)]
    return [a, b, c][distances.index(min(distances))]


def inspect_png(path, max_pixels=40000000):
    return inspect_png_bytes(Path(path).read_bytes(), max_pixels)


def inspect_png_bytes(raw, max_pixels=40000000):
    if not raw.startswith(SIGNATURE):
        raise CheckError("不是PNG文件")
    offset, header, chunks, transparency, ended = 8, None, [], None, False
    while offset < len(raw):
        if offset + 12 > len(raw):
            raise CheckError("PNG块截断")
        length = struct.unpack(">I", raw[offset:offset + 4])[0]
        kind = raw[offset + 4:offset + 8]
        start, end = offset + 8, offset + 8 + length
        if end + 4 > len(raw):
            raise CheckError("PNG块长度超出文件")
        data = raw[start:end]
        crc = struct.unpack(">I", raw[end:end + 4])[0]
        if zlib.crc32(kind + data) & 0xffffffff != crc:
            raise CheckError("PNG CRC校验失败")
        if kind == b"IHDR":
            if header is not None or length != 13:
                raise CheckError("无效IHDR")
            header = struct.unpack(">IIBBBBB", data)
        elif kind == b"IDAT":
            chunks.append(data)
        elif kind == b"tRNS":
            transparency = data
        elif kind == b"IEND":
            ended = True
            break
        offset = end + 4
    if not header or not ended or not chunks:
        raise CheckError("PNG缺少必要块")
    width, height, depth, color, compression, filtering, interlace = header
    if width < 1 or height < 1 or width * height > max_pixels:
        raise CheckError("PNG尺寸无效或超出本次检查像素预算")
    result = {"width": width, "height": height, "bit_depth": depth, "color_type": color,
              "sha256": hashlib.sha256(raw).hexdigest(), "analysis": "unsupported"}
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color)
    if depth != 8 or interlace != 0 or not channels or compression != 0 or filtering != 0:
        result["reason"] = "只分析非交错8位PNG；不推定未知编码没有透明"
        return result
    stride = width * channels
    expected = (stride + 1) * height
    decoder = zlib.decompressobj()
    pixels = decoder.decompress(b"".join(chunks), expected + 1)
    if len(pixels) != expected or decoder.unconsumed_tail or not decoder.eof:
        raise CheckError("PNG解压像素长度/数据流不匹配")
    previous = bytearray(stride)
    zero = partial = visible = edge_opaque = 0
    min_x, min_y, max_x, max_y = width, height, -1, -1
    rgb_key = struct.unpack(">HHH", transparency) if color == 2 and transparency and len(transparency) == 6 else None
    gray_key = struct.unpack(">H", transparency)[0] if color == 0 and transparency and len(transparency) == 2 else None
    for y in range(height):
        start = y * (stride + 1)
        mode = pixels[start]
        row = bytearray(pixels[start + 1:start + 1 + stride])
        if mode not in range(5):
            raise CheckError("PNG过滤器无效")
        for i in range(stride) if mode else []:
            a = row[i - channels] if i >= channels else 0
            b = previous[i]
            c = previous[i - channels] if i >= channels else 0
            predictor = a if mode == 1 else b if mode == 2 else (a + b) // 2 if mode == 3 else paeth(a, b, c)
            row[i] = (row[i] + predictor) & 255
        for x in range(width):
            i = x * channels
            if color in [4, 6]:
                alpha = row[i + channels - 1]
            elif color == 3 and transparency:
                alpha = transparency[row[i]] if row[i] < len(transparency) else 255
            elif color == 2 and rgb_key:
                alpha = 0 if tuple(row[i:i + 3]) == rgb_key else 255
            elif color == 0 and gray_key is not None:
                alpha = 0 if row[i] == gray_key else 255
            else:
                alpha = 255
            zero += alpha == 0
            partial += 0 < alpha < 255
            if alpha > 16:
                visible += 1
                min_x, min_y, max_x, max_y = min(min_x, x), min(min_y, y), max(max_x, x), max(max_y, y)
            if x in [0, width - 1] or y in [0, height - 1]:
                edge_opaque += alpha > 240
        previous = row
    total = width * height
    bounds = [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1] if visible else None
    result.update(analysis="complete", transparent_fraction=zero / total,
                  translucent_fraction=partial / total, has_transparency=zero + partial > 0,
                  visible_bounds_alpha_gt_16=bounds,
                  visible_fraction=visible / total, opaque_edge_pixels=edge_opaque)
    return result


def inspect_asset(root, asset):
    report = {"id": asset.get("id"), "path": asset.get("path"), "errors": [], "warnings": []}
    try:
        data = inspect_png(inside(root, asset["path"]))
        report.update(data)
        if data["analysis"] != "complete":
            report["errors"].append("该PNG编码尚无法完整分析，需其他工具复核")
            return report
        bounds = data["visible_bounds_alpha_gt_16"]
        if not bounds:
            report["errors"].append("没有可见主体")
        if asset.get("requires_transparency") and not data["has_transparency"]:
            report["errors"].append("要求透明但全部像素不透明；可能是白底或画入的棋盘格")
        if asset.get("requires_transparency") and data["transparent_fraction"] < .001:
            report["warnings"].append("全透明区域极少，请人工检查是否为真正独立抠图")
        if data["opaque_edge_pixels"]:
            report["warnings"].append("边缘有不透明像素，检查是否被切边/残留背景；不自动判定不合格")
        display = asset.get("display_dp")
        dpr = asset.get("dpr")
        if display and dpr and bounds:
            if len(display) != 2 or min(display) <= 0 or dpr <= 0:
                raise CheckError("显示尺寸或DPR必须为正数")
            width, height = bounds[2:] if asset.get("crop_to_bounds", True) else [data["width"], data["height"]]
            scale = min(display[0] * dpr / width, display[1] * dpr / height)
            report.update(target_box_physical_pixels=[v * dpr for v in display], required_native_scale=scale)
            if scale > 1:
                report["errors"].append("实际显示需要放大原生主体，需确认清晰度或更换源图")
        if bounds and bounds[2] * bounds[3] / (data["width"] * data["height"]) < .25:
            report["warnings"].append("主体包围框占画布较小，核对留白/有效显示大小")
    except (OSError, CheckError, KeyError, ValueError, zlib.error) as error:
        report["errors"].append(str(error))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--manifest", required=True, help="读取project.json中的assets列表")
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        items = [inspect_asset(args.root, item) for item in read_json(args.manifest).get("assets", [])]
        data = {"ok": bool(items) and all(not item["errors"] for item in items), "items": items,
                "note": "不修改图片；尺寸/Alpha检查不证明美感或源图从未放大"}
        output(data, args.output)
        raise SystemExit(0 if data["ok"] else 1)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
