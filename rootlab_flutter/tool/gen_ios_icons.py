"""【已废弃】早期程序绘制版图标生成器，勿运行（会覆盖当前品牌图标）。

现行方案：python tool/gen_app_icons.py（从 assets/icon_source.png 生成）。

生成 iOS AppIcon 全套（不透明 RGB PNG）。

与 tool/gen_android_icons.py 共用同一套配色与三段圆环几何，保持双端品牌一致：
深蓝底，外圈三段分别对应 前缀 / 词根 / 后缀。

iOS 图标要求：
- 正方形、不留圆角（系统自动加遮罩）；
- 不能有 alpha 通道，否则 App Store Connect 上传会报 ITMS-90717；
- 1024x1024 marketing 图标同样必须不透明。

运行：python tool/gen_ios_icons.py
"""

import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_android_icons import ARC, CENTER, INNER  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONSET = os.path.join(ROOT, "ios", "Runner", "Assets.xcassets", "AppIcon.appiconset")

# 与 AppIcon.appiconset/Contents.json 一一对应（文件名 -> 像素边长）
SIZES = {
    "Icon-App-20x20@1x.png": 20,
    "Icon-App-20x20@2x.png": 40,
    "Icon-App-20x20@3x.png": 60,
    "Icon-App-29x29@1x.png": 29,
    "Icon-App-29x29@2x.png": 58,
    "Icon-App-29x29@3x.png": 87,
    "Icon-App-40x40@1x.png": 40,
    "Icon-App-40x40@2x.png": 80,
    "Icon-App-40x40@3x.png": 120,
    "Icon-App-60x60@2x.png": 120,
    "Icon-App-60x60@3x.png": 180,
    "Icon-App-76x76@1x.png": 76,
    "Icon-App-76x76@2x.png": 152,
    "Icon-App-83.5x83.5@2x.png": 167,
    "Icon-App-1024x1024@1x.png": 1024,
}

BG_INNER = (16, 28, 49)  # #101C31
BG_OUTER = (5, 8, 15)    # #05080F


def chunk(tag, data):
    body = tag + data
    return (
        struct.pack(">I", len(data))
        + body
        + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    )


def background(u, v):
    """中心到边缘的轻微径向渐变，避免纯色显得平板。"""
    t = min(1.0, math.hypot(u, v) / 1.4)
    return tuple(int(BG_INNER[i] + (BG_OUTER[i] - BG_INNER[i]) * t) for i in range(3))


def sample(u, v):
    """返回单个采样点的 (r, g, b)，坐标归一化到 [-1, 1]。"""
    radius = math.hypot(u, v)
    angle = (math.atan2(v, u) + math.pi / 2) % (2 * math.pi)
    segment = 2 * math.pi / 3
    offset = angle % segment
    gap = 0.055

    if 0.60 <= radius <= 0.72 and gap < offset < segment - gap:
        return ARC[int(angle // segment) % 3]
    if 0.30 <= radius <= 0.335:
        return INNER
    if 0.09 <= radius <= 0.20:
        return CENTER
    return background(u, v)


def pixel(x, y, size, samples):
    acc = [0, 0, 0]
    for sy in range(samples):
        for sx in range(samples):
            u = (x + (sx + 0.5) / samples) / size * 2 - 1
            v = (y + (sy + 0.5) / samples) / size * 2 - 1
            color = sample(u, v)
            for i in range(3):
                acc[i] += color[i]
    total = samples * samples
    return tuple(c // total for c in acc)


def write_rgb_png(path, size):
    """输出 color type 2（RGB）PNG，无 alpha 通道。"""
    samples = 1 if size >= 256 else 2
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # 每行滤波类型 0
        for x in range(size):
            raw.extend(pixel(x, y, size, samples))
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


def main():
    os.makedirs(ICONSET, exist_ok=True)
    for name, size in SIZES.items():
        write_rgb_png(os.path.join(ICONSET, name), size)
        print("icon:", name, size, "px")
    print("iOS AppIcon 生成完成（共 %d 个文件，均为不透明 RGB）" % len(SIZES))


if __name__ == "__main__":
    main()
