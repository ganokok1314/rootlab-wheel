# -*- coding: utf-8 -*-
"""第3组 -ful gap 改判：delightful / colour -> ANALYZED。幂等。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "out", "dispatch500", "result_3.json")


def M(form, typ, tf, mean, src, dic=None, entry=None, note=None):
    m = {"form": form, "type": typ, "table_form": tf, "meaning": mean, "source": src}
    if src == "权威词典词源":
        m["evidence"] = {"dictionary": dic, "entry": entry, "note": note}
    return m


FIX = {
    "delightful": dict(
        gl="令人愉快的；可爱的", sp="delight(喜悦) + -ful(充满…的)",
        ms=[M("delight", "stem", "delight", "喜悦；高兴", "权威词典词源", "Etymonline", "delight",
              "from Old French delit/delice 'pleasure', from Latin delectare 'to allure, delight'"),
            M("ful", "suffix", "-ful", "充满…的；有…性质的", "后缀")],
        rs="v3.4 补词元改判：delightful = delight + -ful；-ful（源古英语 full）已补入字根表，delight 为词典自由词干走通道②附 evidence；delight+-ful 拼回吻合。三重门槛全过，改判 ANALYZED。"),
    "colourful": dict(
        gl="颜色丰富的；鲜艳的；多彩的", sp="colour(颜色) + -ful(充满…的)",
        ms=[M("colour", "stem", "colour", "颜色", "权威词典词源", "Etymonline", "color",
              "c.1300 from Old French colour, from Latin color 'a color, hue'"),
            M("ful", "suffix", "-ful", "充满…的；有…性质的", "后缀")],
        rs="v3.4 补词元改判：colourful = colour + -ful；-ful 已补入字根表，colour 为词典自由词干走通道②附 evidence；colour+-ful 拼回吻合。三重门槛全过，改判 ANALYZED。"),
}


def main():
    d = json.load(open(P, encoding="utf-8"))
    n = 0
    for x in d:
        w = x["word"].lower()
        if w in FIX and "rule_gap" in x:
            f = FIX[w]
            x["status"] = "ANALYZED"
            x["gloss_zh"] = f["gl"]
            x["split"] = f["sp"]
            x["morphemes"] = f["ms"]
            x["reason"] = f["rs"]
            del x["rule_gap"]
            n += 1
            print("改判", w)
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("共", n)


if __name__ == "__main__":
    main()
