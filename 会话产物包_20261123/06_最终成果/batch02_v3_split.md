# 第二批 21–40 词 · 构词拆分（v3.2 规则，仅拆分，不含讲解）

**依据**：《拆分规则 v3.2》＋ `roots_table_v2.txt`（通道①，723/157/138/117 条）＋ 权威词典词源（通道②，Etymonline 一手词条）。
**流程**：2 名 hy4-flash 代理并行各 10 词；主理人按 v3.2 机械＋人工复核，第 1 轮打回 3 词（educated 拼写拼回、vulnerability 的 -ity 误标通道①、diner 词尾 e 脱落），原代理重做后第 2 轮 20/20 通过。
**统计**：ANALYZED 13 ｜ HISTORICAL 1 ｜ NEEDS_REVIEW 0 ｜ NOT_ANALYZABLE 6 ｜ COMPOUND 0 ｜ 合计 20（无遗漏）。

> 状态说明：ANALYZED＝三重门槛全过（含通道②词典词源词）；HISTORICAL＝词典只给来源语言、未写出可辨认构词成分的整体借词；NOT_ANALYZABLE＝单纯词/专名/词源不明单纯词/纯屈折。
> 通道②词元均带 `evidence{词典,词条,要点}`；同形异源按词典词源取义（如 precaution 的 caut 取「小心」非表中「燃烧」、align 避开表中 a-/lig）。

---

## 21. lick

**单词**：lick — 舔；少许；打（鞭打）

**拆分**：暂不拆分（NOT_ANALYZABLE）

<sub>判定依据：查证结论：Etymonline 词条 lick (v.1) 出自古英语 liccian『以舌舔』，源自原始日耳曼语 *likkon，上溯 PIE 词根 *leigh-『to lick』；lick (n.) c.1600 由该动词转化，『少许』义 1814 年、『一击』义 1670 年代均为同一单纯词的引申。词典只给来源语言与词根，未写出可辨认的复合构词成分；lick 亦不在 roots_table_v2.txt 四段内（Grep 核验无 lick 词元），无通道②自由词干证据，属单纯词，判 NOT_ANALYZABLE。</sub>

## 22. educated

**单词**：educated — 受过教育的；有教养的

**拆分**：e-(向外；导出，词典词源) + duc(引导) + -at(使…，即 -ate 接 -ed 时词尾 e 脱落) + -ed(已…的／过去分词后缀)

<sub>判定依据：Etymonline 词条 educate（15 世纪中叶）：拉丁 educatus ← educare ← educere = ex-『out』+ ducere『to lead』(PIE *deuk-)。按词典构词链拆为 e-(向外) + duc(引导) + -ate(使…) + -ed：e- 不在表内（Grep 核验前缀段只有 ex- 无 e-），走通道②并附 evidence；duc 对应表内 duce（引导，第 210 行），变体段登记 duce|duct（第 770 行），词典 ducere 证实其义；-ate、-ed 为表内后缀（第 1042、1112 行）。特别注意：此 -ed 是过去分词后缀，不是字根表『ed 吃』（第 217 行），遵同形异源禁令。按实际拼写 e+duc+at+ed 与原词 educated 完全吻合：-ate 接 -ed 时词尾 e 脱落，故 form 记为 at，table_form 保留 -ate。</sub>

<sub>词典证据：Etymonline · educate · mid-15c. educaten＜拉丁 educatus（educare 的过去分词），educare 为 educere『bring out, lead forth』的频度形式：ex-『out』+ ducere『to lead』；ex- 在该词中弱化为 e-，故实际拼写词元为 e-。</sub>

## 23. revert

**单词**：revert — 恢复；复归；回复；还原；使回复原状

**拆分**：re-(回；向后，前缀) + vert(转动，词典词源)

<sub>判定依据：Etymonline 词条 revert（约 1300 年）：源自古法语 revertir、拉丁 revertere『turn back』，词典明确写出 re-『back』+ vertere『to turn』两部分。re- 为表内前缀（第 996 行，再；回；向后），通道①；vert 不在 roots_table_v2.txt 四段内（Grep 核验：表内只有 tort/tors、ten/tain/tin 等，无 vert/vers），按第 0 条铁律以通道②词典词干入 split，附 evidence。拼写 re+vert 与原词吻合，现代义『恢复／复归』即『转回』。</sub>

<sub>词典证据：Etymonline · revert · c.1300 reverten＜盎格鲁-法语 reverter／古法语 revertir＜通俗拉丁 *revertire＜拉丁 revertere = re-『back』+ vertere『to turn』（PIE *wer-『to turn, bend』）；vert 为词典明确给出的『转』词干。</sub>

## 24. align

**单词**：align — 排列；排成一行；结盟；使成一行；校正

**拆分**：a-(朝向；至，词典词源) + lign(线，词典词源)

<sub>判定依据：Etymonline 词条 align（15 世纪早期）：来自古法语 alignier『排列成线』，词典明确拆为 à『to』(ad-) + lignier『to line』，后者源自拉丁 linea『line』。因此按词典词源拆为 a-(朝向) + lign(线)：两成分均为表外成分，走通道②并各附 evidence；表内虽有 a- 与 lig，但 a- 无『朝向』义、lig 为『选择／读／绑』，与 align 真实来源（linea 线）同形异源，按第 5 条禁令不得套用。拼写 a+lign 与原词吻合。</sub>

<sub>词典证据：Etymonline · align · early 15c., from Old French alignier『set, lay in line』= à『to』(见 ad-) + lignier『to line』；此处 a- 义为 toward/to，非表中 a-『在…／加强／不』义，故不走通道①。</sub>

<sub>词典证据：Etymonline · align · lignier『to line』源自拉丁 lineare『reduce to a straight line』＜ linea『line』；词典注明法语拼写中的 -g- 为非词源性的（unetymological），词中 lign 即『线』词干，不是表中 lig『选择／读／绑』。</sub>

## 25. doing

**单词**：doing — 行为；活动

**拆分**：暂不拆分（NOT_ANALYZABLE）

<sub>判定依据：查证结论：Etymonline 词条 do (v.) 出自中古英语 do＜古英语 dōn『make, act, perform』＜西日耳曼语 *dōnan＜PIE 词根 *dhe-『to set, put』，为无复合成分的单纯词干，且不在 roots_table_v2.txt 内；doing 只是 do + -ing 的动名词／现在分词形式，-ing 虽为表内后缀（第 1091 行），但按规则第 3 条与 §5.2，纯屈折／派生变化且词干表外、无权威词典复合词源支撑时仍不拆（与 travelling、entertaining 同类）。故判 NOT_ANALYZABLE、暂不拆分。</sub>

## 26. trivial

**单词**：trivial — 琐碎的；不重要的；轻微的；平常的

**拆分**：tri-(三，前缀) + vi(道路，词典词源) + -al(与…有关的，后缀)

<sub>判定依据：Etymonline 词条 trivial（1580 年代『平常』、1590 年代『琐碎』）：源自拉丁 trivialis『属于十字路口的』，出自 trivium『三路交汇处』= tri-『three』+ via『road』。故拆为 tri-(三，表内前缀第 1011 行) + vi(道路，词典词干，通道②附 evidence) + -al(与…有关的，表内后缀第 1081 行)。关键拼写处理：词典词干 via 在 trivium/trivialis 中作结合形 vi-，若直接写 via 会使拼回多出一个 a，故按实际拼写取 vi，连接／词尾元音不计；表内『od 路』等异源词元不套用。tri+vi+al 与原词 trivial 完全吻合。</sub>

<sub>词典证据：Etymonline · trivial · 1580s『ordinary』／1590s『insignificant』，from Latin trivialis『of the crossroads』＜ trivium『place where three roads meet』= tri-『three』+ via『road』；via 在复合词中以结合形 vi- 出现，故实际拼写词元为 vi，词尾 -a 不作词元。</sub>

## 27. idiot

**单词**：idiot — 白痴；极蠢之人；痴子

**拆分**：idio(个人的；独特的，字根) + -t(抽象名词后缀)

<sub>判定依据：Etymonline 词条 idiot（14 世纪初）：经古法语 idiote、拉丁 idiota 源自希腊语 idiōtēs『private person, layman』（字面『私人』，与公职人员相对），词典明确其出自 idios『one's own, private』。idio 为表内字根（第 329 行『个人的；独特的』），通道①；词尾 t 对应希腊语名词后缀 -tēs（构成『…的人』的名词后缀），表内 -t 为抽象名词后缀（第 1103 行），通道①，此处承担名词化功能，不编造表外精确义。拼写 idio+t 与原词吻合。</sub>

## 28. resent

**单词**：resent — 愤恨；憎恶；怨恨

**拆分**：re-(再；回，前缀) + sent(感觉到，字根)

<sub>判定依据：Etymonline 词条 resent（约 1600 年『感到痛苦』，1620 年代『愤恨』）：来自法语 ressentir、古法语 resentir『feel again, feel in turn』，词典明确写为 re- + sentir『to feel』（拉丁 sentire）。re- 为表内前缀（第 996 行）；sent 为表内字根（第 668 行『感觉到』），且变体段登记 sens|sent（第 867 行），词典 sentire/sensus 印证『感觉』义。词典说明 re- 此处 perhaps an intensive prefix（或为加强义），如实保留该存疑点，不编造精确义；现代义『愤恨』由『再感／深感受伤』引申。拼写 re+sent 与原词吻合。</sub>

## 29. courthouse

**单词**：courthouse — 法院；郡政府所在地

**拆分**：court(法庭；法院，词典词干) + house(房屋；建筑物，词典词干)

<sub>判定依据：Etymonline 词条 courthouse（15 世纪晚期）：释为『举行法庭审判的建筑』，词典明确写出由 court (n.) + house (n.) 复合而成；court 与 house 均为自由整词词干，不在 roots_table_v2.txt 内（Grep 核验无这两个词元），按第 0 条铁律走通道②并各附 evidence。两个整词复合是合法构词方式，不因『太简单』拒绝拆分。拼写 court+house 与原词完全吻合。</sub>

<sub>词典证据：Etymonline · courthouse · late 15c., 'building in which courts of law are held', from court (n.) + house (n.)；court 词条 late 12c. 由『宫廷／围院』引申出『司法法庭』义（约 1300 年）。</sub>

<sub>词典证据：Etymonline · courthouse · from court (n.) + house (n.)；house 词条出自古英语 hūs『dwelling, shelter, building』，此处指容纳法庭的建筑。</sub>

## 30. precaution

**单词**：precaution — 预防；留心；警戒；预先警告

**拆分**：pre-(预先；在前，前缀) + caut(小心；警惕，词典词源) + -ion(…的动作或结果，后缀)

<sub>判定依据：Etymonline 词条 precaution（约 1600 年）：源自晚期拉丁 praecautionem，为拉丁 praecavere 的过去分词词干所构成的名词，praecavere = prae『before』+ cavere『to be on one's guard』；交叉核对同词典 caution 词条：cautio『caution, care, foresight, precaution』来自 cavere 的过去分词词干。故拆为 pre-(预先，表内前缀第 987 行) + caut(小心／警惕，词典词干，通道②附 evidence) + -ion(表内后缀第 1092 行)。重要：表中 caut 义为『燃烧』（caust 的登记变体，第 100、747 行），与本词『小心／警惕』同形异源，按第 5 条铁律与 §3.4 取词典词源义，严禁套用表中义。拼写 pre+caut+ion 与原词完全吻合。</sub>

<sub>词典证据：Etymonline · precaution · c.1600, from French précaution／Late Latin praecautionem＜拉丁 praecavere『to guard against beforehand』= prae『before』+ cavere『to be one's own guard』；caut- 为 cavere 的过去分词干，cautio 义『caution, care, foresight』，故 caut 取『小心／警惕』义。</sub>

## 31. additionally

**单词**：additionally — 另外；此外

**拆分**：ad-(至；朝向) + dit(放；置，词典词干) + -ion(…的动作或结果) + -al(…的) + -ly(以…方式)

<sub>判定依据：Etymonline：additional (adj.) 1640s, from addition + -al (1)；addition late 14c. from Latin additionem, noun of action from past-participle stem of addere 'add to' = ad 'to' + -dere 'to put, place' (PIE *dhe-)；Additionally 为 additional + -ly。ad-/ion/al/ly 走通道①（表内前缀／后缀）；dit 为词典明确给出的 addere 过去分词词干（addit-），走通道②并附 evidence。拼写 ad+dit+ion+al+ly 与原词完全吻合。dit 取词典义「放；置」；表中 dat/don「给予」属同形异源，不套用（addere 之 -dere 为 put/place 而非 give）。</sub>

<sub>词典证据：Etymonline · addition · addition (n.) late 14c., from Latin additionem, noun of action from past-participle stem of addere 'add to' = ad 'to' + -dere, combining form meaning 'to put, place' (PIE root *dhe- 'to put, set'); -dit- 即 addere 的过去分词词干，义为放、置</sub>

## 32. freezing

**单词**：freezing — 冰冻的；严寒的；冻结（作用）

**拆分**：暂不拆分（NOT_ANALYZABLE）

<sub>判定依据：Etymonline：freeze 源自中古英语 fresen ← 古英语 freosan ← 原始日耳曼语 *freusan（PIE 词根 *preus- 'to freeze, also to burn'），为单一词根的单纯词，词典未写出可辨认的 A+B 构词成分；freez 不在 roots_table_v2.txt 四段内，-ing 在此为屈折／形容词后缀。按规则单纯词＋屈折后缀不拆（同 travelling 处理），暂不拆分。</sub>

## 33. sitting

**单词**：sitting — 入席；就座；开庭；坐着的

**拆分**：暂不拆分（NOT_ANALYZABLE）

<sub>判定依据：Etymonline：sit ← 中古英语 sitten ← 古英语 sittan ← 原始日耳曼语 *setjan ← PIE 词根 *sed- 'to sit'，为单一词根的单纯词，无复合构词成分；表中 sed/sid/sess「坐」为拉丁同源词，并非 sitting 的现代构词成分（历史同源不等于现代构词），不可套用。sitting 为 sit 加 -ing 并双写词尾 t 的屈折形式（双写 t 属拼写规则，非词元）。按规则单纯词＋屈折后缀不拆，暂不拆分。</sub>

## 34. vulnerability

**单词**：vulnerability — 易受伤（性）；易损性

**拆分**：vulner(创伤，词典词干) + -abil(能…的，即 -able 接 -ity 时的拼写形态) + -ity(…的性质，词典词源)

<sub>判定依据：Etymonline：vulnerable c. 1600 from Late Latin vulnerabilis ← Latin vulnerare 'to wound' ← vulnus/vulneris 'wound'；vulnerability 为 vulnerable + -ity。vulner 为表外词典词干，走通道②并附 evidence；-able 接 -ity 时按英语构词规律拼写为 -abil（对应拉丁 -abilis 结合形式），-able 为表内后缀走通道①；-ity 不在 roots_table_v2.txt 后缀段，走通道②并附 evidence（Etymonline -ity 词条：源自拉丁 -itas/-itatem，表「性质／状态」的抽象名词后缀）。按实际拼写切为 vulner+abil+ity，逐段拼回与原词完全吻合（若写 vulner+able+ity 则成 vulnerableity，与原词不符）。</sub>

<sub>词典证据：Etymonline · vulnerable · vulnerable (adj.) c. 1600, from Late Latin vulnerabilis 'wounding', from Latin vulnerare 'to wound, hurt', from vulnus (genitive vulneris) 'wound'; vulner- 为词典给出的词干，义为创伤、伤口</sub>

<sub>词典证据：Etymonline · -ity · -ity, word-forming element making abstract nouns from adjectives and meaning 'condition or quality of being ___,' from Middle English -ite, from Old French -ete (Modern French -ité) and directly from Latin -itatem (nominative -itas), suffix denoting state or condition</sub>

## 35. fairness

**单词**：fairness — 公正；晴朗；美丽

**拆分**：fair(美丽；公正，词典自由词干) + -ness(…的性质或状态)

<sub>判定依据：Etymonline：fair (adj.) 源自古英语 fæger（Proto-Germanic *fagraz，或许 PIE *pek- 'to make pretty'），中古英语起有「公正、晴朗」义，是明确的英语自由词干；fairness = fair + -ness。fair 表外，作自由整词词干走通道②并附 evidence；-ness 为表内派生后缀走通道①。拼写 fair+ness 与原词完全吻合。与 travelling 类 -ing 屈折不同，-ness 为能产派生后缀，故可拆。</sub>

<sub>词典证据：Etymonline · fair · fair (adj.) Old English fæger 'beautiful, pleasing; (of weather) bright, clear', from Proto-Germanic *fagraz；英语自由形容词词干，mid-14c. 起有 'equitable, just, impartial' 义</sub>

## 36. skeleton

**单词**：skeleton — 骨骼；骨架；梗概

**拆分**：暂不拆分（HISTORICAL）

<sub>判定依据：Etymonline：skeleton 1570s from Modern Latin sceleton ← Greek skeletos 'dried-up'（中性形式） ← skellein 'dry up, parch'（PIE 词根 *skele-）。词典仅给出来源语言与希腊语词源，未写出可辨认的英语构词成分（非 A+B 复合，skelet- 为不可再分的表外词干），属整体借词。按 v3.2 HISTORICAL 定义（词典只给来源语言、未写出可辨认构词成分的整体借词）暂不拆分。</sub>

## 37. slash

**单词**：slash — 猛砍；乱砍；斜线

**拆分**：暂不拆分（NOT_ANALYZABLE）

<sub>判定依据：Etymonline：slash (v.) 1540s, perhaps from French esclachier 'to break'（esclater 的变体），词源存疑且未给出可辨认的构词成分，属词源不明的单纯词／拟声借词；roots_table_v2.txt 中无对应词元。按规则暂不拆分。</sub>

## 38. swap

**单词**：swap — 交换；交易；以货易货

**拆分**：暂不拆分（NOT_ANALYZABLE）

<sub>判定依据：Etymonline：swap (v.) c. 1200 swappen, a word of uncertain origin, possibly imitative of a hitting or slapping sound；表「交换、以货易货」义（1590s）系由「击掌成交」引申。词典未给出任何可辨认构词成分，为词源不确定的单纯词（或拟声词），表中无对应词元。按规则暂不拆分。</sub>

## 39. diner

**单词**：diner — 用餐者

**拆分**：din(用餐，词典词干 dine 接 -er 时词尾 e 脱落) + -er(…的人)

<sub>判定依据：Etymonline：dine (v.) c. 1300 from Old French disner ← Vulgar Latin *disjejunare 'break one's fast' = dis- 'undo' + Late Latin jejunare 'to fast'；diner 为 dine + -er（表内后缀「…的人」）。dine 为词典明确词干（非 din），走通道②并附 evidence；-er 走通道①。按实际拼写切为 din+er，与原词 diner 完全吻合：词干 dine 接 -er 时词尾不发音 e 脱落，故 form 记为 din、table_form 保留 dine。</sub>

<sub>词典证据：Etymonline · dine · dine (v.) c. 1300, from Old French disner ← Gallo-Roman *desjunare ← Vulgar Latin *disjejunare 'to break one's fast' = dis- 'undo' + Late Latin jejunare 'to fast'; 英语词干为 dine（非 din）</sub>

## 40. exceptionally

**单词**：exceptionally — 特殊地；异常地；例外地

**拆分**：ex-(出；向外) + cept(拿；捉住) + -ion(…的动作或结果) + -al(…的) + -ly(以…方式)

<sub>判定依据：Etymonline：exception late 14c. from Latin exceptionem, noun of action from past-participle stem of excipere 'to take out' = ex 'out' + capere 'to take' (PIE root *kap- 'to grasp')；except 词条明确 ex- + capere；exceptionally = exception + -al + -ly。ex-/cept/ion/al/ly 全部走通道①：ex- 表内前缀，cept 为表内字根「拿；捉住」（cap 的登记变体，见字根-变体表 cap | cept），ion/al/ly 为表内后缀。cept 取「拿；捉住」正合 excipere（ex+capere）本义，非同形异源。拼写 ex+cept+ion+al+ly 逐段拼回与原词完全吻合。</sub>
