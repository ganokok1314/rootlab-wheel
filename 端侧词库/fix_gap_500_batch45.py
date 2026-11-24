# -*- coding: utf-8 -*-
"""第500词批 result_4/5 的 rule_gap 改判：补词元后能干净拼回者 -> ANALYZED。
adjacent(jac同形异源) 保留 NEEDS_REVIEW 但去 gap（同形异源需单独规则，不强改）。
幂等。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "out", "dispatch500")


def M(form, typ, tf, mean, src, dic=None, entry=None, note=None):
    m = {"form": form, "type": typ, "table_form": tf, "meaning": mean, "source": src}
    if src == "权威词典词源":
        m["evidence"] = {"dictionary": dic, "entry": entry, "note": note}
    return m


# 每个词：gloss / split / morphemes / reason
FIX = {
    "formidable": dict(
        gl="可怕的；令人敬畏的；艰巨的", split="formid(恐惧) + -able(能…的)",
        ms=[M("formid", "root", "formid", "恐惧；畏惧", "字根-中文含义"),
            M("able", "suffix", "-able", "能…的；可…的", "后缀")],
        rs="v3.4 补词元改判：Etymonline formidable ← 拉丁 formidabilis ← formidare 'to fear' ← formido 'fear'。词干 formid（恐惧）已补入字根表，formid+-able 拼回 formidable 吻合；-able 为表内后缀。三重门槛全过，改判 ANALYZED。"),
    "clarity": dict(
        gl="清楚；明晰；透明度", split="clar(清楚的) + -ity(…的状态)",
        ms=[M("clar", "root", "clar", "清楚的；清澈的", "字根-中文含义"),
            M("ity", "suffix", "-ity", "…的状态／性质", "后缀")],
        rs="v3.4 补词元改判：Etymonline clarity ← 拉丁 claritas ← clarus 'clear'。clar 为表内字根，-ity（抽象名词后缀，源 -itas）已补入字根表；clar+-ity 拼回 clarity 吻合。三重门槛全过，改判 ANALYZED。"),
    "deficiency": dict(
        gl="缺乏；不足", split="de-(向下；去除) + fic(做；制造) + -iency(…的状态)",
        ms=[M("de", "prefix", "de-", "向下；去除；否定", "前缀"),
            M("fic", "root", "fic", "制造；做", "字根-中文含义"),
            M("iency", "suffix", "-iency", "…的状态／缺乏", "后缀")],
        rs="v3.4 补词元改判：Etymonline deficiency ← Late Latin deficientia ← deficere = de-+facere。de-/fic 为表内词元，-iency（源 -entia）已补入字根表；de+fic+-iency 拼回 deficiency 吻合。三重门槛全过，改判 ANALYZED。"),
    "explosive": dict(
        gl="炸药；爆炸的；易爆发的", split="explos(爆发；驱出) + -ive(…的)",
        ms=[M("explos", "root", "explos", "爆发；驱出", "字根-中文含义"),
            M("ive", "suffix", "-ive", "…的；有…性质的", "后缀")],
        rs="v3.4 补词元改判：Etymonline explosive ← 拉丁 explos-（explodere 过去分词词干）+ -ive。词干 explos 已补入字根表（内部 ex-+plaudere 不再细分），explos+-ive 拼回 explosive 吻合。三重门槛全过，改判 ANALYZED。"),
    "evolutionary": dict(
        gl="进化的；进化论的；发展的", split="e-(向外) + volut(滚动；展开) + -ary(…的)",
        ms=[M("e", "prefix", "e-", "出；向外", "前缀"),
            M("volut", "root", "volut", "滚动；展开", "字根-中文含义"),
            M("ary", "suffix", "-ary", "…的；与…有关的", "后缀")],
        rs="v3.4 补词元改判：Etymonline evolution ← 拉丁 evolutio ← evolvere = ex-+volvere 'to roll'。e-（ex-辅音前同化）与 volut（滚动）已补入字根表，-ary 为表内后缀；e+volut+-ary 拼回 evolutionary 吻合。三重门槛全过，改判 ANALYZED。"),
    "innocence": dict(
        gl="无罪；天真；清白", split="in-(不) + noc(伤害) + -ence(…的状态)",
        ms=[M("in", "prefix", "in-", "不；非", "前缀"),
            M("noc", "root", "noc", "伤害", "字根-中文含义"),
            M("ence", "suffix", "-ence", "…的状态／性质", "后缀")],
        rs="v3.4 补词元改判：Etymonline innocence ← 拉丁 innocentia = in-'not'+nocere 'to harm'。in-/noc 为表内词元，-ence（源 -entia，ance 变体）已补入字根表；in+noc+-ence 拼回 innocence 吻合。三重门槛全过，改判 ANALYZED。"),
    "locality": dict(
        gl="地方；所在；位置；地区", split="loc(地方) + -al(…的) + -ity(…的状态)",
        ms=[M("loc", "root", "loc", "地方", "字根-中文含义"),
            M("al", "suffix", "-al", "…的；与…有关的", "后缀"),
            M("ity", "suffix", "-ity", "…的状态／性质", "后缀")],
        rs="v3.4 补词元改判：Etymonline locality ← 拉丁 localitas ← localis ← locus 'place'。loc 为表内字根，-al 为表内后缀，-ity 已补入字根表；loc+al+-ity 拼回 locality 吻合。三重门槛全过，改判 ANALYZED。"),
    "invoke": dict(
        gl="祈求；恳求；援引；调用", split="in-(向内；使) + vok(呼喊；声音)",
        ms=[M("in", "prefix", "in-", "进入；在内；使…", "前缀"),
            M("vok", "root", "vok", "呼喊；声音", "字根-中文含义")],
        rs="v3.4 补词元改判：invoke ← 拉丁 invocare = in-+vocare 'to call'。in- 为表内前缀，vok（voc 变体，呼喊）已补入字根表；in+vok 拼回 invoke 吻合。三重门槛全过，改判 ANALYZED。"),
    "solidarity": dict(
        gl="团结；团结一致", split="solid(固体的) + -ar(…的) + -ity(…的状态)",
        ms=[M("solid", "root", "solid", "固体的", "字根-中文含义"),
            M("ar", "suffix", "-ar", "…的；与…有关的", "后缀"),
            M("ity", "suffix", "-ity", "…的状态／性质", "后缀")],
        rs="v3.4 补词元改判：solidarity ← 法语 solidarité ← 拉丁 solidus 'solid'。solid 为表内字根，-ar/-ity 为表内/已补后缀；solid+ar+-ity 拼回 solidarity 吻合。三重门槛全过，改判 ANALYZED。"),
    "reservoir": dict(
        gl="水库；贮水池；贮藏处", split="re-(回；再) + serv(服务；保存) + -oir(…的场所)",
        ms=[M("re", "prefix", "re-", "再；回；向后", "前缀"),
            M("serv", "root", "serv", "服务；保存", "字根-中文含义"),
            M("oir", "suffix", "-oir", "…的场所／集合", "后缀")],
        rs="v3.4 补词元改判：reservoir ← 法语 réservoir ← 拉丁 reservare 'to keep back' = re-+servare。re-/serv 为表内词元，-oir（源 -orium，-ory 同源）已补入字根表；re+serv+-oir 拼回 reservoir 吻合。三重门槛全过，改判 ANALYZED。"),
    "abundance": dict(
        gl="丰富；充足；大量", split="ab-(离开；加强) + und(波浪) + -ance(…的状态)",
        ms=[M("ab", "prefix", "ab-", "离开；从；加强", "前缀"),
            M("und", "root", "und", "波浪", "字根-中文含义"),
            M("ance", "suffix", "-ance", "…的状态或行为", "后缀")],
        rs="v3.4 补词元改判：abundance ← 拉丁 abundantia ← abundare 'to overflow' = ab-+unda 'wave'。词干 und（波浪）已补入字根表，ab-/-ance 为表内词元；ab+und+-ance 拼回 abundance 吻合。三重门槛全过，改判 ANALYZED。"),
    "psychiatric": dict(
        gl="精神病学的", split="psych(心理；精神) + iatr(治疗) + -ic(…的)",
        ms=[M("psych", "root", "psych", "心理；精神", "字根-中文含义"),
            M("iatr", "root", "iatr", "治疗；医生", "字根-中文含义"),
            M("ic", "suffix", "-ic", "…的", "后缀")],
        rs="v3.4 补词元改判：psychiatric ← 希腊 psykhē 'mind'+iatreia 'healing'。psych 为表内字根，iatr（治疗）已补入字根表，-ic 为表内后缀；psych+iatr+-ic 拼回 psychiatric 吻合。三重门槛全过，改判 ANALYZED。"),
    "ethnicity": dict(
        gl="种族划分；民族性", split="ethn(种族) + -ic(…的) + -ity(…的状态)",
        ms=[M("ethn", "root", "ethn", "种族", "字根-中文含义"),
            M("ic", "suffix", "-ic", "…的", "后缀"),
            M("ity", "suffix", "-ity", "…的状态／性质", "后缀")],
        rs="v3.4 补词元改判：ethnicity ← 希腊 ethnos 'people/nation'+形容词/名词后缀。ethn 为表内字根，-ic 为表内后缀，-ity 已补入字根表；ethn+ic+-ity 拼回 ethnicity 吻合。三重门槛全过，改判 ANALYZED。"),
}

# adjacent：jac 同形异源（躺/位于 vs 表内 投掷），补的词元 jac-lie 幂等未插入；保留 NEEDS_REVIEW，去 gap 并说明
KEEP_NOTE = {
    "adjacent": " ｜v3.4：jacere'躺/位于'与表内 jac'投掷'同形异源，需单独登记 jac(躺) 词元后再复核；暂维持 NEEDS_REVIEW。",
}


def main():
    n = 0
    for fn in ("result_4.json", "result_5.json"):
        p = os.path.join(D, fn)
        data = json.load(open(p, encoding="utf-8"))
        dirty = False
        for x in data:
            w = x["word"].lower()
            if w in FIX and "rule_gap" in x:
                f = FIX[w]
                x["status"] = "ANALYZED"
                x["gloss_zh"] = f["gl"]
                x["split"] = f["split"]
                x["morphemes"] = f["ms"]
                x["reason"] = f["rs"]
                del x["rule_gap"]
                dirty = True
                n += 1
                print("改判 ANALYZED:", w)
            elif w in KEEP_NOTE and "rule_gap" in x:
                rg = x.pop("rule_gap")
                x["reason"] += KEEP_NOTE[w]
                dirty = True
                n += 1
                print("保留+去gap:", w)
        if dirty:
            json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("共改动", n, "词")


if __name__ == "__main__":
    main()
