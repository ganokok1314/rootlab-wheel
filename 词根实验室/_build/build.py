#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把原需求包里的「数据层 + 64 段女声音频」原样搬进新页面骨架。
运行： python _build/build.py
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = Path(r"C:\Users\Administrator\Downloads\词根实验室_pkg\rootlab\index.html")

src = SRC.read_text(encoding="utf-8")

# --- 数据层 A：ROOTS + WORDS ---
a0 = src.index("const ROOTS = {")
a1 = src.index("/* 通用时间轴")
data_a = src[a0:a1].rstrip() + "\n"

# --- 数据层 B：SCENES / LABELS / HOME_WORDS / ROOT_WORDS / BRIEF ---
b0 = src.index("const SCENES = {")
b1 = src.index("/* 预生成的中文女声 MP3")
data_b = src[b0:b1].rstrip() + "\n"

# --- 音频层：64 段 base64 MP3（单行，约 2.3 MB）---
m = re.search(r"^const AUDIO = \{[\s\S]*?\};/\* AUDIO_END \*/$", src, re.M)
audio = m.group(0)

part1 = (HERE / "part1.html").read_text(encoding="utf-8")
part2 = (HERE / "part2.html").read_text(encoding="utf-8")

html = part1.replace("/*__DATA_A__*/", data_a) + \
       part2.replace("/*__DATA_B__*/", data_b).replace("/*__AUDIO__*/", audio)

out = ROOT / "index.html"
out.write_text(html, encoding="utf-8")
print(f"OK -> {out}  ({out.stat().st_size/1024:.0f} KB)")
print(f"  words={data_a.count('{id:')}  audio_keys={audio.count('data:audio/mpeg')}")
