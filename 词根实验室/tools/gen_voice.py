#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
词根实验室 · 女声语音生成 / 页面改造工具
============================================================
作用：
  1) 把 index.html 的语音层改造成
     「播放预生成 MP3 + 自动播放解锁提示 + Web Speech 降级」
  2) 读取 index.html 内的 CONFIG 纯数据，用 edge-tts 生成中文女声 MP3
  3) 以 base64 data URL 内嵌回 index.html —— 单文件、无外部依赖

为什么不用浏览器自带 speechSynthesis：
  它依赖用户设备本地安装的中文 TTS 语音包，且页面自动朗读会被浏览器
  自动播放策略静默拦截，两者任一不满足就完全无声。预生成音频可彻底规避。

扩展方式：
  往 WORDS 或 ROOT_WORDS 追加词后，重跑本脚本即自动补齐新音频；
  页面渲染代码无需改动。移植小程序/App 时把 data URL 换成音频文件 URL 即可。

运行：
  pip install edge-tts
  python3 tools/gen_voice.py
依赖：edge-tts、node
"""
import asyncio
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

try:
    import edge_tts
except ImportError:
    sys.exit("缺少依赖，请先执行：pip install edge-tts")

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "index.html"

VOICE = "zh-CN-XiaoxiaoNeural"   # 晓晓：温暖中文女声
RATE = "-4%"                     # 略慢，配合动画讲解更清晰
CONCURRENCY = 6

# ---------------------------------------------------------------------------
# 一、页面代码改造（幂等：检测到 voice-hint 样式即视为已改造，只更新音频）
# ---------------------------------------------------------------------------
PATCHES = []

# 1. 提示条样式
PATCHES.append((
"""  .voice-btn.off{opacity:.38; text-decoration:line-through;}""",
"""  .voice-btn.off{opacity:.38; text-decoration:line-through;}
  .voice-btn.playing{opacity:1; color:var(--deep);}
  .voice-btn.playing::after{content:''; display:inline-block; width:5px; height:5px;
    margin-left:6px; border-radius:50%; background:var(--deep); animation:voicePulse .8s infinite;}
  @keyframes voicePulse{0%,100%{opacity:.25}50%{opacity:1}}
  /* 自动播放被浏览器拦截时的低调提示；点击页面或提示即可解锁语音 */
  .voice-hint{
    position:fixed; top:46px; left:50%; z-index:6;
    transform:translateX(-50%) translateY(-8px);
    padding:6px 15px; border-radius:20px;
    background:rgba(30,64,175,.07); color:var(--deep);
    border:1px solid rgba(30,64,175,.18);
    font-size:12px; letter-spacing:1px; white-space:nowrap;
    opacity:0; pointer-events:none; transition:opacity .4s ease,transform .4s ease;
  }
  .voice-hint.show{opacity:1; transform:translateX(-50%) translateY(0); pointer-events:auto; cursor:pointer;}
  @media(max-width:600px){ .voice-hint{top:42px; font-size:11px;} }"""))

# 2. classic 页解说文案更口语化（中文女声读起来自然）
PATCHES.append((
"""  classic: '{word}，{meaning}',""",
"""  classic: '{word}，意思是{meaning}',"""))

# 3. 音频数据占位 + 挂到 config
PATCHES.append((
"""const RootLabConfig = {roots:ROOTS, words:WORDS, timeline:TIMELINE,
  classicTimeline:CLASSIC_TIMELINE, narration:NARRATION, scenes:SCENES,
  classic:{home:HOME_WORDS, roots:ROOT_WORDS, brief:BRIEF}};""",
"""/* 预生成的中文女声 MP3（base64 data URL），键为解说文本的 FNV-1a hash。
   真实音频不依赖用户设备的 TTS 语音包；移植到小程序 / App 时把 data URL
   换成音频文件 URL 即可。新增词后重跑 tools/gen_voice.py 自动补齐。 */
const AUDIO = {};//__AUDIO_DATA__

const RootLabConfig = {roots:ROOTS, words:WORDS, timeline:TIMELINE,
  classicTimeline:CLASSIC_TIMELINE, narration:NARRATION, scenes:SCENES, audio:AUDIO,
  classic:{home:HOME_WORDS, roots:ROOT_WORDS, brief:BRIEF}};"""))

# 4. Platform 注释
PATCHES.append((
"""  /* 语音：Web 用 SpeechSynthesis；小程序/App 换成原生 TTS SDK */
  speak(text){ Speech.speak(text); },
  cancelSpeech(){ Speech.cancel(); },""",
"""  /* 语音：Web 播放预生成女声 MP3（缺失时降级 SpeechSynthesis）；
     小程序/App 换成原生 audio / TTS SDK，接口保持不变 */
  speak(text){ Speech.speak(text); },
  cancelSpeech(){ Speech.cancel(); },"""))

# 5. 语音适配器整体重写
PATCHES.append((
r"""/* 女声语音适配器：自动挑选中文女声；pitch 略高使音色更偏女声 */
const Speech = {
  enabled:true, voice:null, available:false,
  init(){
    const sy=window.speechSynthesis;
    if(!sy || !window.SpeechSynthesisUtterance){ this.available=false; return; }
    this.available=true;
    const pick=()=>{
      const all=sy.getVoices()||[];
      const zh=all.filter(v=>/zh|cmn|Chinese/i.test((v.lang||'')+' '+(v.name||'')));
      this.voice = zh.find(v=>/female|女|Ting-?Ting|Huihui|Yaoyao|Xiaoxiao|Mei-?Jia|Sinji|Google/i.test(v.name||''))
                || zh.find(v=>v.gender==='female') || zh[0] || all[0] || null;
    };
    pick();
    sy.onvoiceschanged=pick;
    const saved=Platform.storage.get('rootlab.voice');
    if(saved!==null) this.enabled = saved==='1';
  },
  speak(text){
    if(!this.enabled || !this.available || !text) return;
    try{
      const u=new SpeechSynthesisUtterance(text);
      u.lang='zh-CN'; u.rate=.94; u.pitch=1.15; u.volume=1;
      if(this.voice) u.voice=this.voice;
      window.speechSynthesis.speak(u);
    }catch(e){}
  },
  cancel(){ try{ window.speechSynthesis && window.speechSynthesis.cancel(); }catch(e){} },
  setEnabled(v){
    this.enabled=v; Platform.storage.set('rootlab.voice',v?'1':'0');
    if(!v) this.cancel();
  }
};""",
r"""/* 女声语音适配器
   1) 优先播放预生成的真实中文女声 MP3 —— 不依赖设备是否安装 TTS 语音包
   2) 无预置音频时降级到浏览器 SpeechSynthesis（自动挑中文女声）
   3) 浏览器拦截自动播放时显示低调提示，用户点击页面/提示即解锁并补播完整解说
   移植到小程序 / App：只需替换 playAudio 为原生播放器，其余逻辑不变 */
const Speech = {
  enabled:true, available:true, unlocked:false, el:null, voice:null, pendingText:null,
  init(){
    try{
      this.el=document.createElement('audio');
      this.el.preload='auto'; this.el.style.display='none'; this.el.volume=.95;
      document.body.appendChild(this.el);
      const mark=on=>{ const b=document.getElementById('voiceBtn'); if(b) b.classList.toggle('playing',on); };
      this.el.addEventListener('playing',()=>mark(true));
      this.el.addEventListener('ended',()=>mark(false));
      this.el.addEventListener('pause',()=>mark(false));
    }catch(e){ this.el=null; }
    const sy=window.speechSynthesis;
    if(sy && window.SpeechSynthesisUtterance){
      const pick=()=>{
        const all=sy.getVoices()||[];
        const zh=all.filter(v=>/zh|cmn|Chinese/i.test((v.lang||'')+' '+(v.name||'')));
        this.voice=zh.find(v=>/female|女|Ting|Huihui|Yaoyao|Xiaoxiao|Mei|Sinji|Google/i.test(v.name||''))||zh[0]||null;
      };
      pick(); sy.onvoiceschanged=pick;
    }
    const saved=Platform.storage.get('rootlab.voice');
    if(saved!==null) this.enabled=saved==='1';
  },
  /* 与 tools/gen_voice.py 完全一致的 FNV-1a（对 UTF-8 bytes） */
  key(t){
    const b=new TextEncoder().encode(t);
    let h=0x811c9dc5;
    for(const c of b){ h^=c; h=Math.imul(h,0x01000193); }
    return (h>>>0).toString(16).padStart(8,'0');
  },
  speak(text){
    if(!this.enabled || !text) return;
    const src=(typeof AUDIO!=='undefined') ? AUDIO[this.key(text)] : null;
    if(src && this.el) this.playAudio(src, text);
    else this.fallback(text);
  },
  playAudio(src, text){
    try{
      const el=this.el;
      el.pause(); el.src=src; el.currentTime=0;
      const p=el.play();
      if(p && p.catch) p.catch(err=>{
        if(err && (err.name==='NotAllowedError'||err.name==='AbortError')) this.needUnlock(text);
      });
    }catch(e){ this.fallback(text); }
  },
  fallback(text){
    const sy=window.speechSynthesis;
    if(!sy || !window.SpeechSynthesisUtterance) return;
    try{
      const u=new SpeechSynthesisUtterance(text);
      u.lang='zh-CN'; u.rate=.94; u.pitch=1.15; u.volume=1;
      if(this.voice) u.voice=this.voice;
      sy.speak(u);
    }catch(e){}
  },
  needUnlock(text){
    if(this.unlocked) return;
    this.pendingText=text||this.pendingText;
    const hint=document.getElementById('voiceHint');
    if(hint) hint.classList.add('show');
  },
  unlock(evt){
    if(this.unlocked) return;
    this.unlocked=true;
    const hint=document.getElementById('voiceHint');
    if(hint) hint.classList.remove('show');
    const onControl = !evt || evt.type==='keydown' ||
      (evt.target && evt.target.closest && evt.target.closest('button,.cn,.scene,[data-root]'));
    // 首次解锁补播当前词完整解说，避免用户错过开头；点控制按钮则交给正常时间轴
    if(!onControl && this.enabled && runner.current && runner.current.group==='sist'){
      this.speak(fillNarration('full', runner.current));
    }
    this.pendingText=null;
  },
  cancel(){
    try{ if(this.el){ this.el.pause(); this.el.currentTime=0; } }catch(e){}
    try{ window.speechSynthesis && window.speechSynthesis.cancel(); }catch(e){}
  },
  setEnabled(v){
    this.enabled=v; Platform.storage.set('rootlab.voice',v?'1':'0');
    if(!v) this.cancel();
  }
};"""))

# 6. BOOT：全局解锁提示 + 事件监听
PATCHES.append((
"""Speech.init();
render();""",
"""/* 全局语音解锁提示：仅在浏览器拦截自动播放时出现，点击页面或提示即解锁 */
(function(){
  const hint=document.createElement('div');
  hint.className='voice-hint'; hint.id='voiceHint';
  hint.textContent='点击页面任意处，开启女声解说';
  document.body.appendChild(hint);
  const unlock=e=>Speech.unlock(e);
  ['pointerdown','touchstart','keydown'].forEach(ev=>
    window.addEventListener(ev, unlock, {passive:true}));
  hint.addEventListener('click', unlock);
})();
Speech.init();
render();"""))


def patch_html(html: str) -> str:
    if '.voice-hint{' in html:
        return html                       # 已改造，跳过
    for old, new in PATCHES:
        if old not in html:
            raise RuntimeError("代码改造未匹配到片段：\n" + old[:120])
        html = html.replace(old, new, 1)
    return html


# ---------------------------------------------------------------------------
# 二、从页面 CONFIG 提取待合成文本
# ---------------------------------------------------------------------------
def extract_config(html: str) -> dict:
    script = re.search(r"<script>([\s\S]*?)</script>", html).group(1)
    # 内嵌音频体积很大，先剥离再交给 node，避免命令行参数过长（重跑时尤其重要）
    script = re.sub(r"const AUDIO = \{[\s\S]*?\};/\* AUDIO_END \*/", "const AUDIO = {};", script)
    start = script.index("const ROOTS")
    end = script.index("/* ============ 2. PLATFORM")
    code = script[start:end]
    code += "\n;const {audio, ...rest}=RootLabConfig; process.stdout.write(JSON.stringify(rest));"
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("提取 CONFIG 失败：\n" + r.stderr)
    return json.loads(r.stdout)


def narration(cfg: dict, key: str, w: dict) -> str:
    tpl = cfg["narration"][key]
    roots = cfg["roots"]
    p = roots.get(w.get("pre"), {"en": "", "cn": ""})
    m = roots.get(w.get("main") or "sist", {"en": "", "cn": ""})
    d = w.get("derived") or []
    mp = {
        "preEn": p["en"], "preCn": p["cn"], "mainEn": m["en"], "mainCn": m["cn"],
        "word": w.get("word", ""), "surface": w.get("surface", ""),
        "d1": d[0] if len(d) > 0 else "", "d2": d[1] if len(d) > 1 else "",
        "meaning": w.get("meaning", ""),
    }
    return re.sub(r"\{(\w+)\}", lambda x: str(mp.get(x.group(1), "")), tpl)


def collect_texts(cfg: dict):
    texts = set()
    for w in cfg["words"]:
        for k in ("roots", "surface", "derived", "full"):
            texts.add(narration(cfg, k, w))
    cl = cfg["classic"]
    classic_words = list(cl["home"]) + [x for arr in cl["roots"].values() for x in arr]
    for w in classic_words:
        texts.add(narration(cfg, "classic", w))
    return sorted(t for t in texts if t.strip())


# ---------------------------------------------------------------------------
# 三、合成音频
# ---------------------------------------------------------------------------
def fnv1a(s: str) -> str:
    h = 0x811C9DC5
    for c in s.encode("utf-8"):
        h ^= c
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


async def synth_all(texts):
    sem = asyncio.Semaphore(CONCURRENCY)
    result = {}

    async def one(text):
        async with sem:
            for attempt in range(3):
                try:
                    comm = edge_tts.Communicate(text, VOICE, rate=RATE)
                    buf = bytearray()
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            buf.extend(chunk["data"])
                    if len(buf) > 1000:
                        return text, bytes(buf)
                except Exception as e:
                    if attempt == 2:
                        print(f"  [失败] {text[:24]}… {e}", file=sys.stderr)
                await asyncio.sleep(0.8 * (attempt + 1))
            return text, None

    pairs = await asyncio.gather(*(one(t) for t in texts))
    for text, data in pairs:
        if data:
            result[fnv1a(text)] = "data:audio/mpeg;base64," + base64.b64encode(data).decode()
    return result


# ---------------------------------------------------------------------------
# 四、主流程
# ---------------------------------------------------------------------------
def main():
    html = HTML_PATH.read_text(encoding="utf-8")
    html = patch_html(html)

    cfg = extract_config(html)
    texts = collect_texts(cfg)
    print(f"待合成解说：{len(texts)} 段（sist {len(cfg['words'])} 词 × 4 + classic 词，已去重）")

    audio = asyncio.run(synth_all(texts))
    print(f"合成成功：{len(audio)} / {len(texts)} 段")
    if len(audio) < len(texts):
        print("警告：部分音频缺失，这些文本会在页面上自动降级到浏览器 TTS", file=sys.stderr)

    audio_js = "const AUDIO = " + json.dumps(audio, ensure_ascii=False, separators=(",", ":")) + ";/* AUDIO_END */"
    pat = re.compile(r"const AUDIO = \{[\s\S]*?\};/\* AUDIO_END \*/|const AUDIO = \{\};//__AUDIO_DATA__")
    if not pat.search(html):
        raise RuntimeError("未找到 AUDIO 占位，无法写入音频数据")
    html = pat.sub(lambda m: audio_js, html, count=1)

    HTML_PATH.write_text(html, encoding="utf-8")
    size_kb = HTML_PATH.stat().st_size / 1024
    print(f"已写入 {HTML_PATH}（{size_kb:.0f} KB，音频 {len(audio)} 段全部内嵌，单文件无外部依赖）")


if __name__ == "__main__":
    main()
