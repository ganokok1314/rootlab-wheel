# -*- coding: utf-8 -*-
"""v3.4 rule_gap 改判：propaganda / trillion 补词元后改判 ANALYZED。
其余 7 词固化整词口径（去掉 rule_gap 字段，判定不变，reason 保留词源说明）。
幂等：可重复运行。
"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "out", "dispatch200")

# 改判为 ANALYZED 的词（补词元后拼回吻合）
RECLASS = {
    "propaganda": {
        "gloss_zh": "宣传；宣传活动",
        "split": "pro-(向前) + pag(捆绑；固定) + -anda(可被…的)",
        "morphemes": [
            {"form": "pro", "type": "prefix", "table_form": "pro-", "meaning": "向前；在前",
             "source": "前缀"},
            {"form": "pag", "type": "root", "table_form": "pag", "meaning": "捆绑；固定（源 pangere）",
             "source": "权威词典词源",
             "evidence": {"dictionary": "Merriam-Webster", "entry": "propaganda / propagate",
                          "note": "Latin propagatus, pp. of propagare 'to set slips, propagate', pro- 'before' + pangere 'to fasten'"}},
            {"form": "anda", "type": "suffix", "table_form": "-anda", "meaning": "可被…的；应被…的（拉丁动形容词后缀）",
             "source": "权威词典词源",
             "evidence": {"dictionary": "Dictionary.com", "entry": "propaganda",
                          "note": "from New Latin congregatio de propaganda fide; propagandus = gerundive of propagare"}},
        ],
        "reason": "v3.4 改判（补词元）：Merriam-Webster（propaganda/propagate）源自拉丁 propagare = pro-'before'+pangere'to fasten'；Dictionary.com 明确英语词形反映拉丁动形容词 propagandus。按实际拼写 pro+pag+-anda 拼回 propaganda 完全吻合。pro- 为表内前缀（通道①），pag（捆绑/固定）与 -anda（拉丁动形容词后缀）已按 v3.4 补入字根表并附词典 evidence（通道②）。三重门槛全过，改判 ANALYZED。",
    },
    "trillion": {
        "gloss_zh": "大量；兆（万亿）",
        "split": "tri-(三) + -llion(百万量级)",
        "morphemes": [
            {"form": "tri", "type": "prefix", "table_form": "tri-", "meaning": "三",
             "source": "前缀"},
            {"form": "llion", "type": "suffix", "table_form": "-llion", "meaning": "百万量级（大数后缀）",
             "source": "权威词典词源",
             "evidence": {"dictionary": "Etymonline", "entry": "trillion",
                          "note": "'from French trillion, from Italian trilione; see tri- + million'（tri- 三 + million 缩合为 -llion）"}},
        ],
        "reason": "v3.4 改判（补词元）：Etymonline trillion 源自 French trillion ← Italian trilione，即 tri- + million 缩合。按实际拼写 tri+-llion 拼回 trillion 完全吻合。-llion（百万量级大数后缀）已按 v3.4 补入字根表并附词典 evidence（通道②），tri- 为表内前缀（通道①）。三重门槛全过，改判 ANALYZED。",
    },
}

# 固化整词口径：去 rule_gap 字段，判定与 reason 不变（reason 已含词典词源与受阻说明）
WHOLE_KEEP = {"surge", "exile", "corps", "corpse", "comet", "ensemble", "canterbury"}


def main():
    changed = 0
    for f in sorted(glob.glob(os.path.join(D, "result_*.json"))):
        data = json.load(open(f, encoding="utf-8"))
        dirty = False
        for x in data:
            w = x["word"].lower()
            if w in RECLASS and "rule_gap" in x:
                rc = RECLASS[w]
                x["status"] = "ANALYZED"
                x["gloss_zh"] = rc["gloss_zh"]
                x["split"] = rc["split"]
                x["morphemes"] = rc["morphemes"]
                x["reason"] = rc["reason"]
                del x["rule_gap"]
                dirty = True
                changed += 1
                print("改判 ANALYZED:", w)
            elif w in WHOLE_KEEP and "rule_gap" in x:
                rg = x.pop("rule_gap")
                # reason 尾部补固化口径说明
                x["reason"] += " ｜v3.4：音变/缩合/截短/专名类，按 §5.6 固化整词口径，不再列 rule_gap。"
                dirty = True
                changed += 1
                print("固化整词:", w)
        if dirty:
            with open(f, "w", encoding="utf-8") as fp:
                json.dump(data, fp, ensure_ascii=False, indent=1)
    print("共改动", changed, "词")


if __name__ == "__main__":
    main()
