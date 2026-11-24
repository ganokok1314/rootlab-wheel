# -*- coding: utf-8 -*-
"""第7组 gap：amnesty/sediment/lexical/conceptual/demolish 补词元改判 ANALYZED。幂等。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "out", "dispatch500", "result_7.json")


def M(form, typ, tf, mean, src, dic=None, entry=None, note=None):
    m = {"form": form, "type": typ, "table_form": tf, "meaning": mean, "source": src}
    if src == "权威词典词源":
        m["evidence"] = {"dictionary": dic, "entry": entry, "note": note}
    return m


FIX = {
    "amnesty": dict(gl="大赦；赦免", sp="a-(不；无) + mnest(记忆；回想) + -y(…的状态)",
        ms=[M("a", "prefix", "a-", "不；无", "前缀"),
            M("mnest", "root", "mnest", "记忆；回想", "字根-中文含义"),
            M("y", "suffix", "-y", "…的状态／性质", "后缀")],
        rs="v3.4 补词元改判：Etymonline amnesty ← 希腊 amnestia 'forgetfulness' = a-'not'+mnestis 'remembrance'。词干 mnest 已补入字根表，a-/-y 为表内词元；a+mnest+-y 拼回 amnesty 吻合。三重门槛全过，改判 ANALYZED。"),
    "sediment": dict(gl="沉淀物；沉积", sp="sed(坐；沉降) + -iment(…的行为／结果)",
        ms=[M("sed", "root", "sed", "坐；沉降", "字根-中文含义"),
            M("iment", "suffix", "-iment", "…的行为／结果", "后缀")],
        rs="v3.4 补词元改判：Etymonline sediment ← 拉丁 sedimentum ← sedere 'to settle, sit'。sed 为表内字根，-iment（源 -imentum）已补入字根表；sed+-iment 拼回 sediment 吻合。三重门槛全过，改判 ANALYZED。"),
    "lexical": dict(gl="字典的；词汇的", sp="lexic(词汇；词语) + -al(…的)",
        ms=[M("lexic", "root", "lexic", "词汇；词语", "字根-中文含义"),
            M("al", "suffix", "-al", "…的；与…有关的", "后缀")],
        rs="v3.4 补词元改判：Etymonline lexical ← 希腊 lexikos 'pertaining to words' ← lexis 'word'。词干 lexic 已补入字根表，-al 为表内后缀；lexic+-al 拼回 lexical 吻合。三重门槛全过，改判 ANALYZED。"),
    "conceptual": dict(gl="概念的", sp="con-(共同；完全) + cept(拿；捉住) + -ual(…的)",
        ms=[M("con", "prefix", "con-", "一起；共同；完全", "前缀"),
            M("cept", "root", "cept", "拿；捉住", "字根-中文含义"),
            M("ual", "suffix", "-ual", "…的；与…有关的", "后缀")],
        rs="v3.4 补词元改判：Etymonline conceptual ← 拉丁 conceptualis ← conceptus ← concipere。con-/cept 为表内词元，-ual（-al 变体）已补入字根表；con+cept+-ual 拼回 conceptual 吻合。三重门槛全过，改判 ANALYZED。"),
    "demolish": dict(gl="毁坏；破坏；粉碎", sp="de-(向下；去除) + mol(建造；大块) + -ish(做…；…的)",
        ms=[M("de", "prefix", "de-", "向下；去除；完全", "前缀"),
            M("mol", "root", "mol", "建造；堆；大块", "字根-中文含义"),
            M("ish", "suffix", "-ish", "做…（动词）；略…的", "后缀")],
        rs="v3.4 补词元改判：Etymonline demolish ← 拉丁 demoliri = de-'down'+moliri 'build' ← moles 'mass'。词干 mol 已补入字根表，de-/-ish 为表内词元；de+mol+-ish 拼回 demolish 吻合。三重门槛全过，改判 ANALYZED。"),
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
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("共", n)


if __name__ == "__main__":
    main()
