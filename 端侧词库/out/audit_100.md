# 前 100 词大模型逐词审计表（v2）

判定：pass 77 / fix 10 / whole 13。讲解按背单词场景：整词只讲基本义；可分拆词「词元义＋…→合成义；引申」，每条 ≤30 字，配合词元合成动画。

| # | 词 | 原切分 | 审计后 | 判定 | 讲解 |
|---:|---|---|---|---|---|
| 1 | even | e- + -ven- | even | whole | 【整词】平的；相等的；甚至 |
| 2 | become | be- + come | be- + come | pass | 【词元】使、加强＋来→朝某状态走来→变成；变得、适合（与身份相称） |
| 3 | government | govern + -ment | govern + -ment | pass | 【词元】掌舵、统治＋行为或结果→掌舵这件事→治理；政府、政体 |
| 4 | really | re- + ally | real + -ly | fix | 【词元】真的＋以…方式→以真实的方式→真实地；实际上 |
| 5 | again | a- + gain | again | whole | 【整词】再一次；回到原处 |
| 6 | different | differ + -ent | differ + -ent | pass | 【词元】分开、不一致＋…的→走向不同→不同的；有差异的、各种的 |
| 7 | always | al- + way + -s | al- + way + -s | pass | 【词元】全部＋路＋复数→所有的路上→始终；总是、永远 |
| 8 | question | quest + -ion | quest + -ion | pass | 【词元】寻求、追问＋动作或结果→追问这件事→询问；问题、怀疑 |
| 9 | social | -soci- + -al | -soci- + -al | pass | 【词元】同伴＋与…有关的→与同伴有关的→社会的；社交的、群居的 |
| 10 | important | im- + -port- + -ant | im- + -port- + -ant | pass | 【词元】进入＋带、运＋…的→被带进来的→有分量的；重要的、显要的 |
| 11 | million | mill + -ion | million | whole | 【整词】百万；无数 |
| 12 | information | in- + formation | in- + form + -ation | fix | 【词元】使进入＋形状＋过程或结果→使成形→给心灵定形；信息、通知 |
| 13 | often | of- + ten | often | whole | 【整词】时常；常常 |
| 14 | national | nation + -al | nation + -al | pass | 【词元】国家、民族＋…的→国家的；全国性的、民族的 |
| 15 | development | develop + -ment | develop + -ment | pass | 【词元】展开＋行为或结果→展开的过程→发展；成长、显影 |
| 16 | away | a- + way | a- + way | pass | 【词元】在＋路→上路、离开原地→离去；远离、不在 |
| 17 | early | ear + -ly | early | whole | 【整词】早的；很早 |
| 18 | perhaps | per- + -hap- + -s | per- + -hap- + -s | pass | 【词元】凭借＋机会＋副词尾→凭机会→说不定；也许、大概 |
| 19 | already | al- + ready | al- + ready | pass | 【词元】完全＋准备好→全都备好了→已经；早已 |
| 20 | allow | al- + low | allow | whole | 【整词】允许；同意给予 |
| 21 | effect | ef- + -fect- | ef- + -fect- | pass | 【词元】出＋做→做出来的→结果；效果、影响 |
| 22 | report | re- + -port- | re- + -port- | pass | 【词元】回＋带、运→把消息带回来→报告；报道、成绩单 |
| 23 | political | politic + -al | politic + -al | pass | 【词元】城邦事务＋…的→管城邦事务的→政治的；党派的 |
| 24 | later | late + -er | late + -er | pass | 【词元】晚＋更…→更晚一点→以后；随后 |
| 25 | authority | author + -ity | author + -ity | pass | 【词元】发起者、作者＋性质、身份→发起者的身份→权威；权力、当局 |
| 26 | produce | pro- + -duce- | pro- + -duce- | pass | 【词元】向前＋引导→向前引出来→生产；产出、产品 |
| 27 | general | -gener- + -al | -gener- + -al | pass | 【词元】种类、全体＋…的→涵盖全类的→普遍的；总的、将军 |
| 28 | office | off- + ice | office | whole | 【整词】职责；办公室；公职 |
| 29 | person | per- + son | person | whole | 【整词】人；人身 |
| 30 | several | sever + -al | sever + -al | pass | 【词元】分开＋…的→分开的→各自的；几个、一些 |
| 31 | understand | under- + stand | under- + stand | pass | 【词元】在下面＋站→站到下面细看→懂；理解、领会 |
| 32 | society | -soci- + -ety | -soci- + -ety | pass | 【词元】同伴＋状态→结伴而居的状态→社会；社团、交往 |
| 33 | process | pro- + -cess- | pro- + -cess- | pass | 【词元】向前＋走→一路向前走→过程；程序、加工 |
| 34 | remain | re- + main | re- + main | pass | 【词元】仍然＋停留→还停在那儿→留下；保持、剩余 |
| 35 | position | posit + -ion | posit + -ion | pass | 【词元】放置＋状态→被放置之处→位置；立场、职位 |
| 36 | remember | re- + member | re- + member | pass | 【词元】再＋记忆→再放进记忆→记得；回忆、纪念 |
| 37 | education | educate + -ion | educate + -ion | pass | 【词元】引出（潜能）＋过程→把潜能引出来→教育；训练、培养 |
| 38 | actually | act + -ual + -ly | act + -ual + -ly | pass | 【词元】做＋…的＋以…方式→按做成的事实说→实际上；竟然、如今 |
| 39 | subject | sub- + -ject- | sub- + -ject- | pass | 【词元】在下面＋投、掷→被投到下面→置于其下；主题、科目、臣民 |
| 40 | teacher | teach + -er | teach + -er | pass | 【词元】教＋…的人→教书的人→教师；老师 |
| 41 | receive | re- + -ceive- | re- + -ceive- | pass | 【词元】回＋取→接回手里→收到；接待、承受 |
| 42 | decision | -deci- + -sion | -deci- + -sion | pass | 【词元】切断＋动作或结果→切断纠葛→决定；决心、决断 |
| 43 | patient | -pati- + -ent | -pati- + -ent | pass | 【词元】承受＋…的人/…的→承受的人→病人；忍耐的、有耐性的 |
| 44 | describe | de- + -scribe- | de- + -scribe- | pass | 【词元】写下来＋写→写下来讲清→描述；描绘、形容 |
| 45 | activity | act + -ive + -ity | act + -ive + -ity | pass | 【词元】做＋…的＋状态→做事的状态→活动；活力、行动 |
| 46 | building | build + -ing | build + -ing | pass | 【词元】建造＋行为或产物→建造这件事/其产物→建筑；建筑物 |
| 47 | likely | like + -ly | like + -ly | pass | 【词元】像＋有…样子的→看上去像要发生→可能的；合适的、或许 |
| 48 | return | re- + turn | re- + turn | pass | 【词元】回＋转→转回去→返回；归还、回报 |
| 49 | particular | -part- + -icul + -ar | -part- + -icul + -ar | pass | 【词元】部分＋小＋…的→小部分的→个别的；特定的、讲究的 |
| 50 | international | inter- + national | inter- + nation + -al | fix | 【词元】之间＋国家＋…的→国家之间的→国际的；世界的 |
| 51 | special | -spec- + -ial | -spec- + -ial | pass | 【词元】看、种类＋…的→单独成类的→特别的；专门的、专辑 |
| 52 | particularly | particular + -ly | part + -icul- + -ar + -ly | fix | 【词元】部分＋小＋…的＋以…方式→就那一小部分而言→尤其；特别、格外 |
| 53 | former | -form- + -er | former | whole | 【整词】从前的；前者 |
| 54 | sometimes | sometime + -s | sometime + -s | pass | 【词元】某个时候＋副词尾→在某些时候→有时；时常 |
| 55 | management | man + -age + -ment | man + -age + -ment | pass | 【词元】手＋行为＋行为或结果→用手操持→管理；经营、管理部门 |
| 56 | along | a- + long | a- + long | pass | 【词元】在＋长→顺着长的方向→沿着；向前、一起 |
| 57 | department | depart + -ment | de- + part + -ment | fix | 【词元】分开＋部分＋结果→分出来的一块→部门；系、机关 |
| 58 | committee | commit + -ee | com- + -mit- + -ee | fix | 【词元】一起＋送＋被…的人→被一起送(委派)的人→委员会 |
| 59 | product | pro- + -duct- | pro- + -duct- | pass | 【词元】向前＋引导→引出来的东西→产品；产物、乘积 |
| 60 | effort | ef- + -fort- | ef- + -fort- | pass | 【词元】使出来＋力气→把力气使出来→努力；成就 |
| 61 | letter | let + -er | letter | whole | 【整词】字母；书信 |
| 62 | meeting | meet + -ing | meet + -ing | pass | 【词元】相遇＋行为→相遇这件事→会面；会议 |
| 63 | finally | final + -ly | final + -ly | pass | 【词元】最终的＋在…时→到终点那一刻→最后；终于 |
| 64 | event | e- + -vent- | e- + -vent- | pass | 【词元】出＋来→冒出来的事→事件；结果、比赛项目 |
| 65 | according | accord + -ing | accord + -ing | pass | 【词元】心意一致＋…的→与…相合→根据…而定；相应地 |
| 66 | explain | ex- + plain | explain | whole | 【整词】解释；说明 |
| 67 | support | sup- + -port- | sup- + -port- | pass | 【词元】在下面＋带、托→从下面托住→支撑；支持、供养 |
| 68 | relationship | relation + -ship | relate + -ion + -ship | fix | 【词元】使关联＋名词＋状态→关联的状态→关系；关联 |
| 69 | accept | ac- + -cept- | ac- + -cept- | pass | 【词元】朝向＋取→伸手接过来→接受；承认、承兑 |
| 70 | difference | differ + -ence | differ + -ence | pass | 【词元】不同＋状态→不同的状态→差异；差别 |
| 71 | account | ac- + count | ac- + count | pass | 【词元】朝向＋计算→算到一起→账目；报告、解释、占比 |
| 72 | situation | situate + -ion | situate + -ion | pass | 【词元】使就位＋状态→被放置成的样子→处境；局面、位置 |
| 73 | record | re- + -cord- | re- + -cord- | pass | 【词元】回＋心、记→记在心里→记录；档案、唱片、纪录 |
| 74 | manager | -man + age + -er | man + -age + -er | fix | 【词元】手＋行为＋…的人→用手操持的人→经理；管理员、管理器 |
| 75 | project | pro- + -ject- | pro- + -ject- | pass | 【词元】向前＋投、掷→投到未来→计划；工程、放映、凸出 |
| 76 | director | direct + -or | direct + -or | pass | 【词元】指直、引导＋…的人→指方向的人→导演；主管、董事 |
| 77 | example | ex- + ample | example | whole | 【整词】例子；样本 |
| 78 | player | play + -er | play + -er | pass | 【词元】玩、演奏＋…的人→玩的人→选手；演员、交易者 |
| 79 | especially | e- + special + -ly | e- + special + -ly | pass | 【词元】特别地＋特别的＋…地→特别地挑出来→尤其；格外 |
| 80 | training | train + -ing | train + -ing | pass | 【词元】牵引、操练＋行为→牵着练→训练；培养 |
| 81 | central | centre + -al | centre + -al | pass | 【词元】中心＋…的→中心的→中央的；最重要的、中枢的 |
| 82 | apply | ap- + -ply- | ap- + -ply- | pass | 【词元】朝向＋折、贴→往上贴→应用；涂、申请、适用 |
| 83 | official | of- + -fic- + -ial | of- + -fic- + -ial | pass | 【词元】朝向＋做＋…的→履行职务的→官方的；公务的、官员 |
| 84 | usually | usual + -ly | usual + -ly | pass | 【词元】惯常的＋…地→按惯常→通常；大抵 |
| 85 | university | uni- + -vers- + -ity | uni- + -vers- + -ity | pass | 【词元】一＋转、整体＋状态→合为一体→大学；学者共同体 |
| 86 | certainly | certain + -ly | certain + -ly | pass | 【词元】确定的＋…地→确定地→无疑；当然 |
| 87 | worker | work + -er | work + -er | pass | 【词元】工作＋…的人→干活的人→工人；劳动者 |
| 88 | image | im- + age | image | whole | 【整词】影像；形象 |
| 89 | officer | office + -er | office + -er | pass | 【词元】公职＋…的人→履职的人→官员；军官、主管 |
| 90 | structure | -struct- + -ure | -struct- + -ure | pass | 【词元】建造＋结果→造出来的架构→结构；建筑物、组织 |
| 91 | picture | -pict- + -ure | -pict- + -ure | pass | 【词元】画＋结果→画出来的→图画；照片、想象 |
| 92 | movement | move + -ment | move + -ment | pass | 【词元】动＋行为或结果→动的过程→运动；动作、乐章 |
| 93 | reduce | re- + -duce- | re- + -duce- | pass | 【词元】回＋引→引回去→减少；降低、简化 |
| 94 | doctor | -doct- + -or | -doct- + -or | pass | 【词元】教＋…的人→有学问的人→博士；医生、篡改 |
| 95 | personal | person + -al | person + -al | pass | 【词元】人＋…的→与人有关的→个人的；私人的、亲自的 |
| 96 | computer | compute + -er | compute + -er | pass | 【词元】计算＋…的物→做计算的装置→计算机；电脑 |
| 97 | amount | a- + mount | a- + mount | pass | 【词元】朝向＋登、升→攀升到的量→总数；总额、等同于 |
| 98 | attention | at- + tent + -ion | at- + tent + -ion | pass | 【词元】朝向＋伸展＋状态→心伸向某处→注意；关注、注意力 |
| 99 | republican | re- + publican | re- + public + -an | fix | 【词元】公共＋公众＋…的/…人→关于公共事务的→共和的；共和党人 |
| 100 | organization | organize + -ation | organ + -ize + -ation | fix | 【词元】器官、机构＋使…化＋过程→使之成有机整体→组织；机构、体制 |
