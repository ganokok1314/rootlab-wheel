"""【已废弃】早期程序绘制版图标生成器，勿运行（会覆盖当前品牌图标）。

现行方案：python tool/gen_app_icons.py（从 assets/icon_source.png 生成）。

生成 Android 启动图标（普通图标 + Android 8+ 自适应图标前景）。

纯标准库实现，不依赖 Pillow。配色与 lib/theme.dart 的 LabColors 保持一致：
深蓝底 #0B1220，三段圆环分别对应 前缀 / 词根 / 后缀 的蓝 / 白 / 橙。

运行：python tool/gen_android_icons.py
"""

import math
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "android", "app", "src", "main", "res")

BG = (11, 18, 32)  # #0B1220
ARC = (
    (111, 149, 216),  # 前缀 / #6F95D8
    (247, 250, 255),  # 词根 / #F7FAFF
    (227, 183, 122),  # 后缀 / #E3B77A
)
INNER = (62, 100, 160)
CENTER = (158, 196, 255)  # #9EC4FF

DENSITIES = (
    ("mdpi", 1.0),
    ("hdpi", 1.5),
    ("xhdpi", 2.0),
    ("xxhdpi", 3.0),
    ("xxxhdpi", 4.0),
)


def rounded_square(u, v):
    """圆角方形命中测试，坐标归一化到 [-1, 1]。"""
    x, y = abs(u), abs(v)
    half, radius = 0.94, 0.26
    if x > half or y > half:
        return False
    corner = half - radius
    if x > corner and y > corner:
        return (x - corner) ** 2 + (y - corner) ** 2 <= radius ** 2
    return True


def sample(u, v, foreground):
    """返回单个采样点的 (r, g, b, a)。3x3 超采样做抗锯齿。"""
    if foreground:
        # 自适应图标前景：108dp 画布，图形收进中间 66dp 安全区。
        u, v = u * 1.55, v * 1.55
        base, base_a = (0, 0, 0), 0
    else:
        base, base_a = BG, 255 if rounded_square(u, v) else 0

    radius = math.hypot(u, v)
    angle = (math.atan2(v, u) + math.pi / 2) % (2 * math.pi)
    segment = 2 * math.pi / 3
    offset = angle % segment
    gap = 0.055

    if 0.60 <= radius <= 0.72 and gap < offset < segment - gap:
        color = ARC[int(angle // segment) % 3]
        return color[0], color[1], color[2], 255
    if 0.30 <= radius <= 0.335:
        return INNER[0], INNER[1], INNER[2], 255
    if 0.09 <= radius <= 0.20:
        return CENTER[0], CENTER[1], CENTER[2], 255
    if radius < 0.09:
        return BG[0], BG[1], BG[2], 255
    return base[0], base[1], base[2], base_a


def write_png(path, size, foreground):
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # PNG 每行滤波类型 0
        for x in range(size):
            r = g = b = a = 0
            for sy in range(3):
                for sx in range(3):
                    u = (x + (sx + 0.5) / 3) / size * 2 - 1
                    v = (y + (sy + 0.5) / 3) / size * 2 - 1
                    pr, pg, pb, pa = sample(u, v, foreground)
                    r += pr * pa
                    g += pg * pa
                    b += pb * pa
                    a += pa
            if a:
                r, g, b = r // a, g // a, b // a
                a //= 9
            raw.extend((r, g, b, a))

    def chunk(tag, data):
        body = tag + data
        return (
            struct.pack(">I", len(data))
            + body
            + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


def main():
    for density, scale in DENSITIES:
        folder = os.path.join(RES, "mipmap-" + density)
        os.makedirs(folder, exist_ok=True)
        write_png(
            os.path.join(folder, "ic_launcher.png"),
            int(48 * scale),
            False,
        )
        write_png(
            os.path.join(folder, "ic_launcher_foreground.png"),
            int(108 * scale),
            True,
        )
        print("icon:", density, int(48 * scale), "px")

    v26 = os.path.join(RES, "mipmap-anydpi-v26")
    os.makedirs(v26, exist_ok=True)
    with open(os.path.join(v26, "ic_launcher.xml"), "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '    <background android:drawable="@color/ic_launcher_background" />\n'
            '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
            '</adaptive-icon>\n'
        )
    with open(os.path.join(RES, "values", "colors.xml"), "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            "<resources>\n"
            '    <color name="ic_launcher_background">#FF0B1220</color>\n'
            "</resources>\n"
        )
    print("adaptive icon + colors.xml written")


if __name__ == "__main__":
    main()
