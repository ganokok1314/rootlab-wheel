# -*- coding: utf-8 -*-
"""统一修正 dispatch300 的 result JSON：
1) form 取实际拼写（脱 e / 双写 / 连接音），只改 form，保留 table_form/meaning/reason/split；
2) 清除已按 v3.4 §5.6 固化整词的 rule_gap（HISTORICAL 等整词，判定已定，非待办 gap）；
3) 清除空 rule_gap（代理误留）。
幂等，可重复运行。用法：python fix_300.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "out", "dispatch300")

# form 取实际拼写（按 morphemes 顺序）
FORM_FIX = {
    "treasurer": ["treasur", "er"],          # 词尾不发音 -e 脱落
    "erase": ["e", "rase"],                   # 词尾不发音 -e 保留在 ras 段
    "handicapped": ["handi", "capp", "ed"],  # 连接音 i + 双写 p
    "intriguing": ["intrigu", "ing"],        # 词尾不发音 -e 脱落
    "loosen": ["loos", "en"],                 # 词尾不发音 -e 脱落
    "forced": ["forc", "ed"],                 # 词尾不发音 -e 脱落
    "urgency": ["urg", "en", "cy"],          # urgent 的 t→cy
    "comfortably": ["com", "fort", "abl", "ly"],  # 词尾不发音 -e 脱落
    "curator": ["cur", "at", "or"],          # -ate 词尾 -e 脱落
    "excellence": ["excell", "ence"],        # 词尾辅音双写 l
    "counsellor": ["counsell", "or"],        # 英式双写 l
    "generator": ["generat", "or"],          # -ate 词尾 -e 脱落
    "disperse": ["dis", "perse"],            # spers 的 s 被 dis 吸收，词尾 -e 保留
    "sanctuary": ["sanct", "uary"],          # 连接元音 u 并入后缀
    "unexpectedly": ["un", "ex", "pect", "ed", "ly"],  # spect 的 s 被 ex 吸收
}

# §5.6 固化整词：词典有成分但经音变/缩合/专名无法按英语拼写拼回，维持整词，非待办 gap
SOLIDIFY_WHOLE = {
    "asylum", "reverend", "delete", "decay", "paid",
    "hostel", "cereal", "monastery", "circus",
    # 组8
    "plaster", "gossip", "rationale", "apprentice", "proprietor", "miniature",
    # 组2/6（截短/缩合整词）
    "brandy", "prop",
    # 组3（法语借词/拉丁格尾/商标专名/昵称专名）
    "bourgeois", "nucleus", "heroin", "stirling", "jockey",
}


def main():
    n_form = n_gap = 0
    for i in range(1, 9):
        rf = os.path.join(D, "result_%d.json" % i)
        if not os.path.exists(rf):
            continue
        rows = json.load(open(rf, encoding="utf-8"))
        changed = False
        for x in rows:
            w = str(x.get("word", "")).lower()
            ms = x.get("morphemes", [])
            if w in FORM_FIX and ms:
                fix = FORM_FIX[w]
                if len(fix) == len(ms):
                    for m, nf in zip(ms, fix):
                        if m.get("form") != nf:
                            m["form"] = nf
                            n_form += 1
                    changed = True
                else:
                    print("警告 %s FORM_FIX 长度 %d != morphemes %d" % (w, len(fix), len(ms)))
            rg = x.get("rule_gap")
            if rg is not None:
                # 固化整词 or 空 gap -> 清除字段
                if w in SOLIDIFY_WHOLE or not rg or not (rg.get("why_cannot_split") or "").strip():
                    del x["rule_gap"]
                    n_gap += 1
                    changed = True
        if changed:
            with open(rf, "w", encoding="utf-8") as f:
                json.dump(rows, f, ensure_ascii=False, indent=1)
            print("修正写回 result_%d.json" % i)
    print("form 修正 %d 处；rule_gap 清除 %d 处" % (n_form, n_gap))


if __name__ == "__main__":
    main()
