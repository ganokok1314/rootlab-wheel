"""从 assets/icon_source.png（圆角透明 PNG）生成双端全套应用图标。

纯标准库实现，不依赖 Pillow。源图为「词根实验室」品牌图：深紫底、黄色"词根"、
蓝色独眼小怪物；已裁掉外部黑边并把圆角外设为透明。

输出：
- Android: mipmap-{density}/ic_launcher.png（圆角透明）
           mipmap-{density}/ic_launcher_foreground.png（内容收进 108dp 中间 66dp 安全区）
- iOS:     AppIcon.appiconset/ 全套 15 张（不透明 RGB，圆角外填深紫 #2C0D42）

运行：python tool/gen_app_icons.py
"""

import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "assets", "icon_source.png")
RES = os.path.join(ROOT, "android", "app", "src", "main", "res")
ICONSET = os.path.join(ROOT, "ios", "Runner", "Assets.xcassets", "AppIcon.appiconset")
BG = (44, 13, 66)  # #2C0D42，与 colors.xml 的 ic_launcher_background 一致

DENSITIES = (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192))
IOS_SIZES = {
    "Icon-App-20x20@1x.png": 20, "Icon-App-20x20@2x.png": 40, "Icon-App-20x20@3x.png": 60,
    "Icon-App-29x29@1x.png": 29, "Icon-App-29x29@2x.png": 58, "Icon-App-29x29@3x.png": 87,
    "Icon-App-40x40@1x.png": 40, "Icon-App-40x40@2x.png": 80, "Icon-App-40x40@3x.png": 120,
    "Icon-App-60x60@2x.png": 120, "Icon-App-60x60@3x.png": 180,
    "Icon-App-76x76@1x.png": 76, "Icon-App-76x76@2x.png": 152,
    "Icon-App-83.5x83.5@2x.png": 167, "Icon-App-1024x1024@1x.png": 1024,
}


def read_png(path):
    """读取 8-bit RGBA、非隔行的 PNG，返回 (w, h, bytearray RGBA)。"""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, idat, w, h = 8, bytearray(), 0, 0
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        if tag == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert (depth, ctype, interlace) == (8, 6, 0), "need 8-bit RGBA non-interlaced PNG"
        elif tag == b"IDAT":
            idat.extend(body)
        elif tag == b"IEND":
            break
        pos += 12 + length
    raw = zlib.decompress(bytes(idat))
    stride, prev, pixels, p = w * 4, bytearray(w * 4), bytearray(w * h * 4), 0
    for y in range(h):
        ft = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        for x in range(stride):
            a = line[x - 4] if x >= 4 else 0
            b = prev[x]
            c = prev[x - 4] if x >= 4 else 0
            if ft == 1:
                line[x] = (line[x] + a) & 0xFF
            elif ft == 2:
                line[x] = (line[x] + b) & 0xFF
            elif ft == 3:
                line[x] = (line[x] + ((a + b) // 2)) & 0xFF
            elif ft == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 0xFF
        pixels[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, pixels


def sample(src, sw, sh, u, v):
    """双线性采样源图，返回 (r, g, b, a)。"""
    fx, fy = u * (sw - 1), v * (sh - 1)
    x0, y0 = max(0, min(sw - 1, int(fx))), max(0, min(sh - 1, int(fy)))
    x1, y1 = min(sw - 1, x0 + 1), min(sh - 1, y0 + 1)
    tx, ty = fx - x0, fy - y0
    out = []
    for k in range(4):
        def at(x, y):
            return src[(y * sw + x) * 4 + k]
        a = at(x0, y0) * (1 - tx) + at(x1, y0) * tx
        b = at(x0, y1) * (1 - tx) + at(x1, y1) * tx
        out.append(a * (1 - ty) + b * ty)
    return out


def chunk(tag, data):
    body = tag + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_png(path, size, pixels, opaque):
    """输出 color type 6 (RGBA) 或 2 (RGB) 的 PNG。"""
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        row = pixels[y * size * (4 if not opaque else 3):(y + 1) * size * (4 if not opaque else 3)]
        raw.extend(row)
    ctype = 2 if opaque else 6
    ihdr = struct.pack(">IIBBBBB", size, size, 8, ctype, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def generate(src, sw, sh, size, mode):
    """mode: 'launcher' 圆角透明；'foreground' 66% 安全区；'ios' 不透明 RGB。"""
    opaque = mode == "ios"
    stride = 3 if opaque else 4
    out = bytearray(size * size * stride)
    subs = 3 if size < 256 else 1
    scale = 0.66 if mode == "foreground" else 1.0
    lo = (1 - scale) / 2
    for y in range(size):
        for x in range(size):
            acc = [0.0, 0.0, 0.0, 0.0]
            for sy in range(subs):
                for sx in range(subs):
                    u = (x + (sx + 0.5) / subs) / size
                    v = (y + (sy + 0.5) / subs) / size
                    if u < lo or u > lo + scale or v < lo or v > lo + scale:
                        continue
                    r, g, b, a = sample(src, sw, sh, (u - lo) / scale, (v - lo) / scale)
                    alpha = a / 255.0
                    acc[0] += r * alpha
                    acc[1] += g * alpha
                    acc[2] += b * alpha
                    acc[3] += alpha
            n = subs * subs
            i = (y * size + x) * stride
            if opaque:
                alpha = acc[3] / n
                for k in range(3):
                    fg = acc[k] / acc[3] if acc[3] else BG[k]
                    out[i + k] = round(fg * alpha + BG[k] * (1 - alpha))
            else:
                if acc[3]:
                    for k in range(3):
                        out[i + k] = round(acc[k] / acc[3])
                out[i + 3] = round(acc[3] / n * 255)
    return out


def main():
    sw, sh, src = read_png(SOURCE)
    print("source:", sw, "x", sh)
    for density, base in DENSITIES:
        write_png(os.path.join(RES, "mipmap-" + density, "ic_launcher.png"),
                  base, generate(src, sw, sh, base, "launcher"), False)
        fg_size = round(base * 108 / 48)
        write_png(os.path.join(RES, "mipmap-" + density, "ic_launcher_foreground.png"),
                  fg_size, generate(src, sw, sh, fg_size, "foreground"), False)
        print("android:", density, base, "px")
    for name, size in IOS_SIZES.items():
        write_png(os.path.join(ICONSET, name), size,
                  generate(src, sw, sh, size, "ios"), True)
        print("ios:", name, size, "px")
    print("应用图标生成完成：Android 10 张 + iOS 15 张")


if __name__ == "__main__":
    main()
