# 第 ① 步数据质量报告

> 数据源：ECDICT 770,611 条（中文释义 / COCA+BNC 词频 / 柯林斯星级 / 牛津3000）
> 语素库：ECDICT `wordroot.txt` — 423 词根 / 110 前缀 / 78 后缀，多形态展开后 870 个形态

## 一、清洗漏斗

| 阶段 | 条数 | 占比 |
| --- | --- | --- |
| ECDICT 原始条目 | 770,611 | 100.0% |
| 非纯小写字母 / 长度<3 | 439,293 | 57.0% |
| 无中英释义 | 0 | 0.0% |
| 重复词 | 0 | 0.0% |
| 人名 / 地名 / 专名 | 37,151 | 4.8% |
| 缩写 | 9,151 | 1.2% |
| 纯感叹词 | 0 | 0.0% |
| **有效词条** | 285,016 | 37.0% |
| 有词频 (rank>0) | 46,204 | 6.0% |
| **入选 5 万表** | 50,000 | 6.5% |

## 二、字段完整度（5 万表内）

| 字段 | 有值 | 占比 |
| --- | --- | --- |
| 中文释义 | 49,998 | 100.0% |
| 词性 | 43,442 | 86.9% |
| 词根（已切分） | 3,590 | 7.2% |
| 词元（非屈折形式） | 43,824 | 87.6% |
| 牛津3000核心词 | 3,276 | 6.6% |
| 柯林斯星级词 | 12,217 | 24.4% |
| 带考试标签 | 13,929 | 27.9% |

## 三、词根切分可行性（决定性指标）

可拆解基数 = 5 万 − 基础词 12,573 = **37,427**

| 指标 | 数值 |
| --- | --- |
| 基础词（不切分，本身即学习起点） | 12,573 |
| 成功切出 `前缀+词根+后缀` | 3,590 |
| 切不出 | 33,837 |
| **可拆解词切分成功率** | **9.6%** |
| 覆盖到的不同词根数 | 354 |
| 平均每词根派生词 | 10.1 |

### 词根长度下限的取舍（A/B 实测）

| 方案 | 词根数 | 切出词数 | 覆盖率 | 随机抽 50 条人工目检精度 |
| --- | --- | --- | --- | --- |
| 词根 ≥3 字母（高覆盖） | 518 | 6,459 | 17.3% | ≈66%（33/50） |
| **词根 ≥4 字母（高精度，本表采用）** | 354 | 3,590 | 9.6% | **≈86%（43/50）** |

> 3 字母词根（sta / par / mon / the / tri / mar）在词源学上成立，但构词上极度泛化：
> `start→sta`、`costa→sta`、`hypothesis→the` 都是假切分。把下限提到 4 字母，
> 精度从 66% 升到 86%，代价是覆盖从 6.5k 降到 3.6k。这是纯规则方案的**天花板**。

### 切分样例（目检用）

| 单词 | 切分 |
| --- | --- |
| convinced | `con + vinc + ed` |
| psychologist | `psycho + ist` |
| linguistic | `lingu + ic` |
| provider | `prov + er` |
| adjustment | `ad + just + ment` |
| integration | `integ + ation` |
| inspection | `in + spec + tion` |
| nomination | `nomin + ation` |
| mortality | `mort + ity` |
| allocation | `allo + ation` |
| transformation | `trans + form + ation` |
| intensity | `in + tens + ity` |
| illustration | `il + lustr + ation` |
| improved | `im + prov + ed` |
| effectiveness | `ef + fect + ness` |
| required | `re + quir + ed` |
| miller | `mill + er` |
| consistently | `con + sist + ly` |
| flexibility | `flex + ibility` |
| graphics | `graph + ics` |
| speculation | `spec + ation` |
| mandate | `mand + ate` |
| liberation | `liber + ation` |
| prevention | `pre + vent + ion` |
| popularity | `popul + ity` |
| dismissal | `dis + miss + al` |
| tribal | `trib + al` |
| credibility | `cred + ibility` |
| inspiration | `in + spir + ation` |
| integrated | `integ + ed` |

### 切不出来的样例

`francis`、`completion`、`terry`、`humor`、`bombing`、`changing`、`undoubtedly`、`flavor`、`jimmy`、`earl`、`gary`、`gulf`、`kate`、`purchaser`、`ulster`、`shit`、`ethics`、`oliver`、`frustration`、`continued`

### 派生词最多的 20 个词根

| 词根 | 含义 | 来源 | 派生词数 | 例 |
| --- | --- | --- | --- | --- |
| `form` | shape, form | Latin | 57 | transformation, reformer, performing, uniformed |
| `port` | carry | Latin | 46 | supporting, reported, imported, portrayal |
| `vers` | to turn; to be occupied  | Latin | 41 | conversely, reversal, universally, adversely |
| `tract` | draw, pull | Latin | 40 | extraction, contracting, attractiveness, attracting |
| `ject` | throw; lie | Latin | 39 | rejection, projected, objectivity, subjectivity |
| `duct` | lead; draw along | Latin | 36 | abduction, seduction, deductible, induct |
| `vent` | to come | Latin | 35 | prevention, ventilation, covent, ventral |
| `miss` | send, let go | Latin | 32 | dismissal, commissioning, missed, permissive |
| `para` | defense against | Greek | 32 | paradoxical, parasitic, separating, disparage |
| `fect` | make, do | Latin | 31 | effectiveness, perfection, affected, affective |
| `medi` | middle | Latin | 31 | meditation, mediation, mediator, paramedic |
| `lect` | gather; choose; read | Latin | 29 | selected, elected, collectively, elective |
| `serv` | slave | Latin | 29 | preservation, observed, servicing, observance |
| `stat` | stand, standing, stabili | Latin and Greek | 29 | stated, upstate, misstate, metastatic |
| `struct` | build | Latin | 27 | instructional, restructuring, structured, superstructure |
| `cept` | to take, catch | Latin | 27 | interception, conceptualize, perceptual, acceptability |
| `prov` | good; test, prove | Latin | 26 | provider, improved, approved, improving |
| `plic` | fold, plait | Latin | 26 | explicitly, implicitly, multiplicity, multiplication |
| `flat` | blow, puff | Latin | 26 | flatter, flatly, inflated, flattened |
| `sens` | to feel, to perceive | Latin | 26 | sensibly, consensual, sensuality, sensing |

## 四、词频分布

| 区间 | 词数 |
| --- | --- |
| 1–3k | 3,044 |
| 3k–10k | 7,098 |
| 10k–20k | 9,884 |
| 20k–50k | 26,178 |
| 50k+ | 0 |
| 无词频 | 3,796 |

## 五、词性分布

| 词性 | 词数 |
| --- | --- |
| n. | 25,598 |
| adj. | 9,925 |
| (空) | 6,558 |
| adv. | 2,426 |
| vt. | 2,407 |
| v. | 2,119 |
| vi. | 608 |
| num. | 73 |
| pron. | 67 |
| prep. | 60 |

## 六、考试标签覆盖（学习价值信号）

| 标签 | 名称 | 词数 |
| --- | --- | --- |
| `gre` | GRE | 7,104 |
| `toefl` | 托福 | 6,829 |
| `cet6` | 六级 | 5,343 |
| `ky` | 考研 | 4,782 |
| `ielts` | 雅思 | 4,660 |
| `cet4` | 四级 | 3,794 |
| `gk` | 高考 | 3,543 |
| `zk` | 中考 | 1,528 |

## 七、抽样 40 词（等距抽取，人工目检）

| # | 词 | 排名 | 词性 | 音节 | 中文 | 切分 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | the | 1 | art. | 1 | art. 那 | `— 基础词` |
| 2 | weekend | 1193 | n. | 2 | n. 周末, 周末休假 | `— 基础词` |
| 3 | whisper | 2446 | n. | 2 | n. 耳语, 密谈, 谣传, 沙沙声\nvi. 耳语 | `— 基础词` |
| 4 | separation | 3669 | n. | 4 | n. 分离, 分居, 缺口, 退职\n[化] 分离 | `— 基础词` |
| 5 | managerial | 4869 | adj. | 4 | a. 管理的\n[经] 管理上的, 经营上的 | `✗ 未切出` |
| 6 | improving | 6156 | adj. | 3 | a. 有启发的；有教育意义的 | `im + prov + ing` |
| 7 | paisley | 7397 |  | 2 | (苏格兰)佩斯利涡纹旋花呢(的) | `✗ 未切出` |
| 8 | unwelcome | 8638 | adj. | 3 | a. 不受欢迎的, 讨厌的\nn. 冷淡\nvt.  | `— 基础词` |
| 9 | contaminant | 9858 | n. | 4 | n. 污染物, 沾染物\n[计] 污染物 | `✗ 未切出` |
| 10 | deteriorating | 11187 | v. | 5 | v. 恶化, 变坏( deteriorate的现在分 | `✗ 未切出` |
| 11 | exec | 12420 | n. | 2 | n. 主任参谋, 副舰长\n[计] 执行, 执行程序 | `✗ 未切出` |
| 12 | implore | 13717 | vt. | 2 | vt. 恳求, 哀求 | `✗ 未切出` |
| 13 | ember | 14931 | n. | 2 | n. 灰烬, 余烬 | `✗ 未切出` |
| 14 | docker | 16182 | n. | 2 | n. 码头工人 | `✗ 未切出` |
| 15 | deathbed | 17480 | n. | 2 | n. 临死所卧之床, 临终之时 | `✗ 未切出` |
| 16 | ell | 18762 | n. | 1 | n. 厄尔(英国旧时量布的长度单位), 字母L, L | `✗ 未切出` |
| 17 | unlit | 19976 | adj. | 2 | a. 未点燃的, 无灯光的 | `✗ 未切出` |
| 18 | roadster | 21252 | n. | 2 | n. 敞篷小客车, 流浪者 | `✗ 未切出` |
| 19 | spiny | 22518 | adj. | 2 | a. 多刺的, 尽是尖刺的, 尖刺状的, 麻烦的,  | `✗ 未切出` |
| 20 | unincorporated | 23795 |  | 6 | 未组成社团的, 未被承认为自治组织的, 未包含[合并 | `✗ 未切出` |
| 21 | cartwheel | 25124 | n. | 2 | n. 车轮(货车的车轮), 侧手翻 | `✗ 未切出` |
| 22 | wilder | 26472 | v. | 2 | v. (使)迷失 | `✗ 未切出` |
| 23 | silversmith | 27834 | n. | 3 | n. 银(器)匠 | `✗ 未切出` |
| 24 | splayed | 29214 | v. | 1 | v. 张开( splay的过去式和过去分词 ); 八 | `✗ 未切出` |
| 25 | harasser | 30505 | n. | 3 | n. 骚扰者；袭扰者导弹车 | `✗ 未切出` |
| 26 | simplistically | 31793 | adv. | 5 | adv. （过分）简单化地 | `✗ 未切出` |
| 27 | unmake | 33105 | vt. | 2 | vt. 使恢复原状, 撤...的职, 毁灭, 改变 | `✗ 未切出` |
| 28 | switchgrass | 34422 | n. | 2 | n. [植]柳枝稷 | `✗ 未切出` |
| 29 | jockstrap | 35745 | n. | 2 | n. 下体弹力护身 | `✗ 未切出` |
| 30 | pronto | 37038 | adv. | 2 | adv. 很快地, 马上 | `✗ 未切出` |
| 31 | dehydrogenase | 38366 | n. | 5 | n. 脱氢酶\n[化] 脱氢酶 | `✗ 未切出` |
| 32 | smirking | 39634 | v. | 2 | v. 傻笑( smirk的现在分词 ) | `✗ 未切出` |
| 33 | glycine | 40968 |  | 2 | [化] 甘氨酸; 氨基乙酸\n[医] 甘氨酸, 氨基 | `✗ 未切出` |
| 34 | corruptly | 42312 | adv. | 3 | adv. 腐败（堕落）地, 可被收买的 | `cor + rupt + ly` |
| 35 | aquavit | 43702 | n. | 3 | n. 白兰地, 白兰地烈性酒 | `✗ 未切出` |
| 36 | ephemerality | 45053 | n. | 6 | n. 朝生暮死, 短命的事物 | `✗ 未切出` |
| 37 | penaeid | 46422 |  | 2 | 对虾 | `✗ 未切出` |
| 38 | lifesaving | - | adj. | 4 | a. 救命的, 救生用的 | `— 基础词` |
| 39 | vns | - |  | 1 | 自主神经系统 | `✗ 未切出` |
| 40 | emes | - |  | 2 | (eme 的复数) [医][=encapsulate | `✗ 未切出` |