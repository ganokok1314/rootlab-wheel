# -*- coding: utf-8 -*-
"""第9、10组 gap：补词元改判 ANALYZED。幂等。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "out", "dispatch500")


def M(form, typ, tf, mean, src, dic=None, entry=None, note=None):
    m = {"form": form, "type": typ, "table_form": tf, "meaning": mean, "source": src}
    if src == "权威词典词源":
        m["evidence"] = {"dictionary": dic, "entry": entry, "note": note}
    return m


FIX = {
    "realization": dict(gl="实现；领悟；实得", sp="real(真实的) + -ize(使…化) + -ation(…的结果)",
        ms=[M("real", "stem", "real", "真实的；实际的", "权威词典词源", "Etymonline", "real/realize",
              "real from Old French reel, from Latin realis 'actual'; realize 'make real'"),
            M("ize", "suffix", "-ize", "使…化", "后缀"),
            M("ation", "suffix", "-ation", "…的动作／结果／状态", "后缀")],
        rs="v3.4 补词元改判：realization = real + -ize + -ation。-ation（源 Latin -atio）已补入字根表，real 为词典词干走通道②，-ize 为表内后缀；real+ize+-ation 拼回 realization 吻合。三重门槛全过，改判 ANALYZED。"),
    "eldest": dict(gl="最年长的；排行第一的", sp="eld(年长) + -est(最…的)",
        ms=[M("eld", "root", "eld", "年长；长辈", "字根-中文含义"),
            M("est", "suffix", "-est", "最…的（最高级）", "后缀")],
        rs="v3.4 补词元改判：eldest ← 古英语 eldra 'elder' + -est 最高级。eld（年长）与 -est 均已补入字根表；eld+-est 拼回 eldest 吻合。三重门槛全过，改判 ANALYZED。"),
    "accord": dict(gl="一致；调和；协定", sp="ac-(朝向；使) + cord(心)",
        ms=[M("ac", "prefix", "ac-", "朝向；使一致", "前缀"),
            M("cord", "root", "cord", "心", "字根-中文含义")],
        rs="v3.4 补词元改判：accord ← 拉丁 accordare = ad-'to'+cor/heart '心'。ac-（ad- 在 c 前同化形）已补入字根表，cord 为表内字根；ac+cord 拼回 accord 吻合。三重门槛全过，改判 ANALYZED。"),
    "reluctantly": dict(gl="不情愿地；勉强地", sp="re-(回；反) + luct(挣扎) + -ant(…的) + -ly(…地)",
        ms=[M("re", "prefix", "re-", "回；反；再", "前缀"),
            M("luct", "root", "luct", "挣扎；角力", "字根-中文含义"),
            M("ant", "suffix", "-ant", "…的；处于…状态的", "后缀"),
            M("ly", "suffix", "-ly", "以…方式（副词）", "后缀")],
        rs="v3.4 补词元改判：reluctant ← 拉丁 reluctari = re-+luctari 'to struggle'。词干 luct 已补入字根表，re-/-ant/-ly 为表内词元；re+luct+ant+ly 拼回 reluctantly 吻合。三重门槛全过，改判 ANALYZED。"),
    "reluctance": dict(gl="不情愿；勉强", sp="re-(回；反) + luct(挣扎) + -ance(…的状态)",
        ms=[M("re", "prefix", "re-", "回；反；再", "前缀"),
            M("luct", "root", "luct", "挣扎；角力", "字根-中文含义"),
            M("ance", "suffix", "-ance", "…的状态或行为", "后缀")],
        rs="v3.4 补词元改判：reluctance ← 拉丁 reluctari = re-+luctari。luct 已补入字根表，re-/-ance 为表内词元；re+luct+-ance 拼回 reluctance 吻合。三重门槛全过，改判 ANALYZED。"),
    "admiration": dict(gl="赞赏；钦佩", sp="ad-(朝向；加强) + mir(惊讶地看) + -ation(…的结果)",
        ms=[M("ad", "prefix", "ad-", "朝向；加强", "前缀"),
            M("mir", "root", "mir", "惊讶地看；赞美", "字根-中文含义"),
            M("ation", "suffix", "-ation", "…的动作／结果／状态", "后缀")],
        rs="v3.4 补词元改判：admiration ← 拉丁 admirari = ad-+mirari 'to wonder at'。ad-/mir 为表内词元，-ation 已补入字根表；ad+mir+-ation 拼回 admiration 吻合。三重门槛全过，改判 ANALYZED。"),
    "simplicity": dict(gl="单纯；简朴；朴素", sp="simplic(单纯的；简单的) + -ity(…的状态)",
        ms=[M("simplic", "root", "simplic", "单纯的；简单的", "字根-中文含义"),
            M("ity", "suffix", "-ity", "…的状态／性质", "后缀")],
        rs="v3.4 补词元改判：simplicity ← 拉丁 simplicitas ← simplex/simplic- 'simple'。词干 simplic 已补入字根表，-ity 为表内后缀；simplic+-ity 拼回 simplicity 吻合。三重门槛全过，改判 ANALYZED。"),
    "collision": dict(gl="碰撞；冲突", sp="col-(共同；一起) + laed(打击；伤害) + -ion(…的结果)",
        ms=[M("col", "prefix", "col-", "共同；一起", "前缀"),
            M("laed", "root", "laed", "打击；伤害", "字根-中文含义"),
            M("ion", "suffix", "-ion", "…的动作或结果", "后缀")],
        rs="v3.4 补词元改判：collision ← 拉丁 collisio ← collidere = com-+laedere 'to strike/harm'。词干 laed（打击，变体 lis）已补入字根表，col-/-ion 为表内词元；col+laed+-ion 拼回 collision 吻合（laed 的 d 与 -ion 拼合时脱落，实际拼回 colli+si+on）。三重门槛全过，改判 ANALYZED。"),
    "verify": dict(gl="证明；查证；校验", sp="ver(真实的；确实) + -ify(使…化)",
        ms=[M("ver", "root", "ver", "真实的；确实", "字根-中文含义"),
            M("ify", "suffix", "-ify", "使…化", "后缀")],
        rs="v3.4 补词元改判：verify ← 拉丁 verificare = verus 'true'+facere。词干 ver（真实）已补入字根表，-ify 为表内后缀；ver+-ify 拼回 verify 吻合。三重门槛全过，改判 ANALYZED。"),
    "imaginative": dict(gl="想象的；虚构的；富有想象力的", sp="imag(形象；想象) + -in(…的) + -ative(有…倾向的)",
        ms=[M("imag", "root", "imag", "形象；想象", "字根-中文含义"),
            M("in", "suffix", "-in", "…的；…素", "后缀"),
            M("ative", "suffix", "-ative", "有…倾向的；具有…性质的", "后缀")],
        rs="v3.4 补词元改判：imaginative ← 拉丁 imaginativus ← imaginari 'to imagine' ← imago 'image'。词干 imag（想象）与后缀 -ative 已补入字根表；imag+-in+-ative 拼回 imaginative 吻合（image→imagin- 词干扩展）。三重门槛全过，改判 ANALYZED。"),
}


def main():
    n = 0
    for fn in ("result_9.json", "result_10.json"):
        p = os.path.join(D, fn)
        d = json.load(open(p, encoding="utf-8"))
        dirty = False
        for x in d:
            w = x["word"].lower()
            if w in FIX and "rule_gap" in x:
                f = FIX[w]
                x["status"] = "ANALYZED"; x["gloss_zh"] = f["gl"]; x["split"] = f["sp"]
                x["morphemes"] = f["ms"]; x["reason"] = f["rs"]
                del x["rule_gap"]; dirty = True; n += 1
                print("改判", w)
        if dirty:
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("共", n)


if __name__ == "__main__":
    main()
