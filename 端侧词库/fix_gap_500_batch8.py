# -*- coding: utf-8 -*-
"""第8组 gap 处理：vivid/melody/eventual 补词元改判 ANALYZED；obscure/indulge 按 §5.6/§0.2 固化整词。幂等。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "out", "dispatch500", "result_8.json")


def M(form, typ, tf, mean, src, dic=None, entry=None, note=None):
    m = {"form": form, "type": typ, "table_form": tf, "meaning": mean, "source": src}
    if src == "权威词典词源":
        m["evidence"] = {"dictionary": dic, "entry": entry, "note": note}
    return m


FIX = {
    "vivid": dict(
        gl="生动的；鲜明的；鲜艳的", sp="viv(活着；生命) + -id(…的)",
        ms=[M("viv", "root", "viv", "活着；生命", "字根-中文含义"),
            M("id", "suffix", "-id", "处于…状态的；…的", "后缀")],
        rs="v3.4 补词元改判：Etymonline vivid ← 拉丁 vividus 'full of life' ← vivus 'alive'（PIE *gwei-）。词干 viv 已补入字根表，-id 为表内后缀；viv+-id 拼回 vivid 吻合。三重门槛全过，改判 ANALYZED。"),
    "melody": dict(
        gl="曲子；曲调；美妙音乐", sp="mel(歌曲) + -ody(歌；颂)",
        ms=[M("mel", "root", "mel", "歌曲", "字根-中文含义"),
            M("ody", "suffix", "-ody", "歌；颂", "后缀")],
        rs="v3.4 补词元改判：Etymonline melody ← 希腊 meloidia = melos 'song'+ōidē 'song'。mel（歌曲，源 melos，词源存疑如实注明）与 -ody（源 ōidē）已补入字根表；mel+-ody 拼回 melody 吻合。按 §0.2 词典写出成分、存疑如实注明即可拆，改判 ANALYZED。"),
    "eventual": dict(
        gl="最后的；终于的；最终发生的", sp="event(事件；发生) + -ual(…的)",
        ms=[M("event", "stem", "event", "事件；发生", "权威词典词源", "Etymonline", "event/eventual",
              "eventual 1610s from French éventuel, from Latin event-, stem of evenire 'to come out, happen'"),
            M("ual", "suffix", "-ual", "…的；与…有关的", "后缀")],
        rs="v3.4 补词元改判：Etymonline eventual ← 拉丁 event-（evenire 'happen' 词干）+ -ualis。event 为词典自由词干走通道②附 evidence，-ual（-al 变体）已补入字根表；event+-ual 拼回 eventual 吻合。三重门槛全过，改判 ANALYZED。"),
}

KEEP = {
    "obscure": " ｜v3.4：ob-+拉丁 -scurus'covered'经音变为 obscure，词尾 e 非独立词元、拼回牵强，按 §5.6 固化整词。",
    "indulge": " ｜v3.4：indulgere 词典明确标 'of uncertain origin'（第二成分 PIE *dlegh- 重构），成分义不可靠，按 §0.2/§5.5 固化整词。",
}


def main():
    d = json.load(open(P, encoding="utf-8"))
    n = 0
    for x in d:
        w = x["word"].lower()
        if w in FIX and "rule_gap" in x:
            f = FIX[w]
            x["status"] = "ANALYZED"; x["gloss_zh"] = f["gl"]; x["split"] = f["sp"]
            x["morphemes"] = f["ms"]; x["reason"] = f["rs"]
            del x["rule_gap"]; n += 1
            print("改判", w)
        elif w in KEEP and "rule_gap" in x:
            x.pop("rule_gap")
            x["reason"] += KEEP[w]
            n += 1
            print("固化", w)
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("共", n)


if __name__ == "__main__":
    main()
