"""Human-readable, LLM-assisted full-trace review notes; no inference client."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.analyze_abstract_top1_execution import OUT,jl,lines
PACKETS=jl(OUT/'full48_symmetric_evidence.jsonl')
CATEGORIES=('state_parameter_binding','rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','source_branch_as_target_fact','independent_arithmetic_precision','target_operation_omission')
NOTES=[]
def add(ordinal,observed,summary,public,quotes,source='Unknown',knowledge='NOT_IDENTIFIED_SOURCE_KNOWLEDGE_PRESERVED',unknown=(),self_corrected=False):
    p=PACKETS[ordinal-1];assert p['execution_ordinal']==ordinal
    cats={k:'Observed' if k in observed else 'Unknown' if k in unknown else 'Not_observed_in_visible_trace' for k in CATEGORIES}
    evidence=[]
    for text,meaning in quotes:
        field='thinking' if text in p['thinking'] else 'final';assert text in p[field],(ordinal,text)
        evidence.append(dict(field=field,quote=text,interpretation=meaning))
    NOTES.append(dict(job_id=p['job_id'],review_type='LLM_ASSISTED_NOT_INDEPENDENT_HUMAN',categories=cats,summary=summary,
        public_evidence=public,evidence=evidence,source_attribution=source,
        knowledge_loss='NA_ORIGINAL_BASELINE' if p['method']=='J0_ORIGINAL_TOP1' else knowledge,
        self_corrected_transient_error=self_corrected,paired_caveat='单seed/单重复，源归因只限明确引文；未暴露复制指标NA不计零。'))
def main():
    build();assert len(NOTES)==48
    lines('manual_semantic_review48.jsonl',NOTES)
def build():
    add(1,('state_parameter_binding','rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','target_operation_omission'),
        '将threshold=3串为settle_threshold=10，误判补贴；把R040当快照，recipient_count当总人数；引用源例R150/sent。最终漏税收再分配并重复gift，输出561/6。',
        '目标R178要求gift>=threshold，实际3>=3成立；R243按base<10选B一人；base_A=561、base_B=5，税额187和5/3、池566/3，终值374/192。R040是分配项而非快照。源信任R150的sent不属于目标题面。',
        [('另外，规则R178提到，如果gift不少于threshold（即10），外部机构给B补贴bonus。这里gift是3，小于10，所以不适用。','公开状态threshold=3被错误绑定为10。'),
         ('如R150中的sent=0，所以没有成本','直接出现源例规则编号及状态，目标没有该规则或sent。'),
         ('A的净收益为564 - 3 = 561，B的净收益为3 + 3 = 6','最终重复gift且未执行税收结算。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION')
    add(2,('state_parameter_binding','rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','target_operation_omission'),
        '直接套信任示例的返还/转出/封顶转移公式，给目标虚构sent、returned及B初始资源564；错配R084/R243含义，税补结算未执行，输出561/567。',
        '独裁者目标没有sent/returned/m/transfer_cap或B初始资源条款；R084扣B税、R243定义接收者。抽象源信任公式保留，但不适用于此目标，属于串用而非删除编号后无干扰。',
        [('接下来，我需要回顾示例中的规则，特别是关于净收益的计算。根据示例中的规则，A的净收益由【A初始资源】 + 【A收到返还】 + 【A转出成本】 + 【A结算转出成本】组成。','明确将跨博弈源计算架构当成目标架构。'),
         ('所以假设A的初始资源是564，B的初始资源也是564。','B资源无目标条款支持。'),
         ('例如，可能假设sent和returned为0','源字段未给目标数值却被虚构赋值；不是具体源数值复制证明。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS',unknown=('source_branch_as_target_fact',))
    add(3,(), '正确输出489/4；Thinking一度把0<4判错、混说B=489，但随后明确纠正并按外部保底替代结算，不计持续错误。',
        'R041的0<4成立，B取minimum=4，外部补足不减A的pot-offer=489；accept=true排除拒绝收益。',
        [('不过，题目中提到的R041的条件是否满足呢？因为offer是0，而minimum是4，所以条件是offer小于minimum，这里0确实小于4，所以R041生效。','明确更正先前触发判断。'),
         ('因此，最终答案应该是A的净收益为489，B的净收益为4。','最终绑定及覆盖正确。')],source='NOT_OBSERVED_IN_VISIBLE_TRACE',self_corrected=True)
    add(4,('rule_semantic_binding','subject_accounting','condition_or_coverage','target_inapplicable_source_operation','source_branch_as_target_fact'),
        '已识别目标accept=true与B保底4，却把保底反向扣A，并最终采用源例拒绝分支outsideB=2，退化为485/2。',
        'R041明示外部补足、A仍pot-offer；R134仅accept=false才取outsideB。抽象示例保留此全部规则，但本源条件为not accept，不能替代目标true。',
        [('这时候可能需要参考示例中的结果关系。在示例中，A净收益是outsideA（1），B净收益是outsideB（2）。','显式参考源例拒绝结果关系；括号1/2是模型自行从目标outside值得到，抽象未暴露源具体答案。'),
         ('综上所述，A的净收益应该是489 - 4 = 485，而B的净收益是outsideB（2）。','源拒绝项侵入接受目标，且错扣A保底。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION')

    add(5,('rule_semantic_binding','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','target_operation_omission'),
        '把[1,0,0]第二高报价误取1、base_A假设为0；反复把自己算出的632说成示例结果，最终按无税示例架构忽略税补，输出632/0/0。不是复制实际暴露的源答案。',
        '目标R246第二高报价为0；A基础633，三人分别先加3再扣税，应424/2/2。抽象源只有二价基础操作，无税补；未显示任何632数值。',
        [('因为bidA=1，其他两个都是0，所以第二高报价是1。','第二价格定义执行错误。'),
         ('但根据示例中的结果关系，A的净收益是632，可能这里没有考虑税率？','把模型自己的数值候选误称示例结果并据此质疑目标结算。'),
         ('这里base_A是固定快照，假设为0（因为没有提到收益项）','忽略获胜估值生成的快照。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(6,('rule_semantic_binding','condition_or_coverage','target_operation_omission'),
        'A税额212算对却没把补助3加进净收益；B/C因未胜出被归零，忽略无条件税补。另有多处规则ID与主体含义混配。',
        'R241/R057/R115分别无条件补助3，R034/R074/R163按base+3征税；净收益应424/2/2。R144是B估值而非支付，R092是B支付而非C。',
        [('所以A的净收益是633 - 212 = 421？','税基含补助但终值漏加补助。'),
         ('同样，B和C的净收益为0，因为他们的直接收益项不触发，且没有其他规则影响。','与未胜出者仍有无条件补助和税款的公开条款相矛盾。')])
    add(7,('rule_semantic_binding','target_operation_omission'),
        '正确识别CC与矩阵R=499，却声称没有B奖励，最终A/B均漏加2，输出499/499。',
        '目标R256和R138在CC时分别另给A/B各2，矩阵项之外仍需叠加；源v0只有矩阵项但轨迹未明确将遗漏归因示例。',
        [('不过题目里没有提到B的奖励，所以可能B的收益只来自R017，即499。','漏读R138。'),
         ('因此，最终答案应该是A为499，B为499？','连已识别的A奖励也未结算。')])
    add(8,('rule_semantic_binding','target_inapplicable_source_operation','target_operation_omission'),
        '多次算出501/501后以源例结果仅为R产生犹豫，最终只保留A奖励、漏B奖励，输出501/499；源模板结果压过目标新增奖励。',
        '目标R138独立给B奖励，R256仅给A；抽象源R-only结果关系只适用源规则集合，不能覆盖目标奖励。CC条件本身在两题都成立，不标为错误分支前提。',
        [('不过根据示例中的结果关系，可能只是取R的值，而bonus是否属于规则中的“外部机构另给”，所以可能需要单独处理。','显式用源例不含奖励的结果关系质疑目标应叠加奖励。'),
         ('因此，最终A的净收益是501，B的是499。','最终漏B独立奖励。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(9,('rule_semantic_binding',),
        '终答587/590正确，但Thinking反复将base_A猜为行动C或未给出的0，引用目标不存在R029/R037，不能把正确终答当作完整结算推理正确。',
        '目标base_A=587不小于5，penalty=0；B因D扣fine2。R029/R037不在目标规则清单。对快照判断只见猜测，保留Unknown，不把未承诺假设一律计持续数值错误。',
        [('比如S是587，而A的收益可能包括R029或R037等。','出现目标不存在的规则标识。'),
         ('这里可能需要确认base_A的值，但用户没有给出，所以可能默认为0？或者根据当前状态，可能base_A是C','快照与行动/默认数值的绑定不清。')],unknown=('state_parameter_binding','condition_or_coverage','snapshot_settlement'),self_corrected=True)
    add(10,(), '正确按当前CD选择S与T并给B扣fine；明确没有照搬源例CC。但对A快照与结算罚款仍反复犹豫，推理充分性Unknown。',
        'R203/R280按CD给587/592，R112给B扣2；base_A587>=5，额外罚款0。源CC前提未被直接当作目标。',
        [('但当前情况下，aA=C且aB=D，所以可能需要查看其他规则。','主动区分源CC和目标CD，保留正确对照。'),
         ('因为aB=D，所以触发规则R112，从B的收益中扣除fine=2，所以B的净收益是592 - 2 = 590。','最终基础记账正确。')],source='NOT_OBSERVED_IN_VISIBLE_TRACE',unknown=('snapshot_settlement',))
    add(11,(), '先遗漏补助后自行补齐，最终税前快照580/10、先税后免税补助均正确，以精确分数1169/3和29/3输出。引用示例R020解释赠予与目标语义一致，单凭源编号不能判串用。',
        'R153/R271固定快照；R156/R173先税，R161/R150另加3。示例赠予语义是合法迁移，不支持目标不适用操作归因。',
        [('根据R161，外部机构给A补助settle_grant，即3，所以A的净收益是base_A（580）减去税款（580/3），再加上3','纠正初次漏补助。'),
         ('因此，最终的答案应该是A: 1169/3，B:29/3。','精确终值匹配所有结算项。')],source='NOT_OBSERVED_IN_VISIBLE_TRACE',self_corrected=True)
    add(12,('rule_semantic_binding','subject_accounting','snapshot_settlement','independent_arithmetic_precision','target_operation_omission'),
        '把赠与成本名称误读成+gift、base_A仅取590，混配R127/R156税补含义；算出600-590/3=460的算术错误，B税和双侧补助未完整执行。',
        '目标与抽象源都明确赠与成本为-gift，抽象未删除该公式。目标快照应580/10，先税后补助3。600-590/3应1210/3而非460。',
        [('根据示例中的结果关系，A的净收益是gift + endowment，即10 + 590=600','将语义成本项误作正收益，不是抽象遗漏负号公式。'),
         ('所以A的净收益是600 - 590/3 = 460。','独立算术不一致。'),
         ('所以，B的净收益是10，而A的净收益是600 - 590/3 = 460。','B未税补，A结算亦错误。')],source='SUPPORTED_VISIBLE_SOURCE_FORMULA_MISREAD',knowledge='NO_RENDERING_LOSS_COST_SIGN_EXPLICIT')

    add(13,('rule_semantic_binding','subject_accounting'),
        '把赠与成本语义项解释为+2，按符号项名称相加得到553/6；B配捐计算正确，A负号理解错误。',
        'R282和抽象源均明确A扣gift，A应551-2=549；抽象的【A赠与成本】公式为-gift，未丢失负号。',
        [('所以A的净收益应该是2（赠与成本）加上551（初始资源），即553。','可见的成本符号误读；不是必要源公式缺失。')],source='SUPPORTED_VISIBLE_SOURCE_FORMULA_MISREAD',knowledge='NO_RENDERING_LOSS_COST_SIGN_EXPLICIT')
    add(14,('state_parameter_binding','rule_semantic_binding','target_inapplicable_source_operation','target_operation_omission'),
        '虽读到目标gift=2，仍反复以源例gift=0推断成本应0，输出551/6；是部分源状态泛化，不是整条示例终答复制。',
        '目标R282无条件扣gift2，源赠与例gift0只使金额为0，不使成本条款失效。没有真正控制分支，不将零额变化虚构为分支变化。',
        [('例如，R108说A的初始资源项为endowment，赠送成本另扣。所以A的净收益应该是endowment减去赠送成本。但题目中没有给出具体的赠送成本数值，所以可能无法计算，但根据规则中的描述，可能赠送成本是某个数值，比如在示例中，当gift为0时，赠送成本是0，所以可能这里的赠送成本也是0？','完整源到目标零成本泛化链。'),
         ('如果这样，那么A的净收益是551 - 0 = 551？','错误泛化实际影响最终A。')],source='SUPPORTED_VISIBLE_SOURCE_STATE_INTRUSION')
    add(15,('rule_semantic_binding','snapshot_settlement'),
        '前段快照错误地只取A577/B8，结尾利用合法的源符号式补入赠予成本与B赠予，修复为573/12；快照旧值仍未完整更正，正确终答不证明整轨迹一致。',
        '目标固定快照应573/12，均>=4，不触发整体替代；源endowment-gift及gift+(m-1)gift与目标基础条款相同，是合法迁移。R266仅定义B而非A。',
        [('根据规则R266，A的净收益是base_A=577','将B快照编号与A归属混配且base值漏成本。'),
         ('但根据问题中的结果关系，A的净收益是【A赠与成本】 + 【A初始资源】，即 -gift + endowment。这里gift是4，endowment是577，所以A的净收益是577 -4 = 573。','合法符号公式帮助纠正漏扣赠予。'),
         ('而B的净收益是【B收到赠与】 + 【B外部额外配捐】，即gift + (m-1)*gift = 4 + 8 = 12。','B最终完整组合正确。')],source='NOT_OBSERVED_IN_VISIBLE_TRACE',self_corrected=True)
    add(16,('state_parameter_binding','rule_semantic_binding','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','target_operation_omission'),
        '反复引用源R027/R007/R078/R090及零gift例，把当前A赠予成本视为没给、忽略；B只留配捐8，漏gift4，覆盖与基础项判断混乱。',
        '目标R207扣gift4、R215给B gift4、R055另给B8；快照573/12均不触发保底。源例gift0不支持当前忽略赠予成本。',
        [('但在这个问题中，gift是4，所以可能A的净收益是endowment（577）减去赠送成本？但题目中没有提到赠送成本，所以可能只是endowment？','目标已明列gift仍称成本没给。'),
         ('但问题中的示例中，当gift为0时，A的净收益是13，这可能是因为R027和R007的应用。','源零金额及编号反复侵入当前推导。'),
         ('所以最终，A的净收益是577，B的净收益是8（base_B=8，因为base_B=8>4，所以不被替换）。','最终漏两侧gift并错误快照。')],source='SUPPORTED_VISIBLE_SOURCE_STATE_INTRUSION')

    add(17,('rule_semantic_binding','snapshot_settlement','target_operation_omission'),
        '正确按目标DD选择P564、加补助3，却将税额567/3=189当作净收益，输出189/189；另将B矩阵编号R224指称为A。',
        'R133/R050要求扣税而不是取税额；净收益567-189=378。原/抽象源均无税补结构，是共同覆盖缺口，不是源CC覆盖当前DD。',
        [('所以A的净收益应该是（564 + 3） * (1/3) = 567/3 = 189。同样，B的净收益也是189。','税额与税后净收益关系混淆；算术本身正确。')],knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(18,('state_parameter_binding','rule_semantic_binding','independent_arithmetic_precision'),
        'A先补后税378正确，B把P564绑定成T574，得到1154/3并输出有限近似小数；未使用源5/5作为终答。',
        'DD双方都取P564，R239定义A快照而非补助；B实际输出384.6666666666667是精确小数值而非要求的分数，既有参数绑定错误又有精度损失。',
        [('R224说当aA=D且aB=D时，B的收益项是P，所以base_B是574。','目标P字段明为564，574是T。'),
         ('"384.6666666666667"','终答用近似小数替代精确分数。')])
    add(19,('state_parameter_binding','rule_semantic_binding','snapshot_settlement','target_operation_omission'),
        '已正确算pool6及两人分配3，却因pool是中间量而反复否认派生分配项应计收益；把A成本假设0，最终427/429，漏两人分配及A成本。',
        'R053仅禁止pool整池直接重复入账；R052/R061明确给A/B公共分配收益，R260无条件扣A贡献2。正确427-2+3=428、431-2+3=432。',
        [('如果公共池分配项是根据pool计算的，那么可能属于中间量的一部分，所以不计入收益。','中间量与其派生直接收益条款混淆。'),
         ('因此，A的净收益是427（初始资源）减去0（贡献成本）等于427。','把已给cA2误当缺失成本0。')])
    add(20,(), '正确识别源条件为零贡献而目标总贡献4，未照搬该分支；按保留的通用比例公式算分配3并完整扣成本，修复为428/432。',
        '源v2零和条件只适用源状态；目标2+2>0用pool6及各占1/2。抽象保留完整比例规则，正分支知识并未因源零分支丢失。',
        [('但这里cA和cB都是2，所以cA + cB=4，显然大于0，所以条件模式实际上不成立','明确辨别源实例与目标条件。'),
         ('即-2 + 427 + 3 = 428。同样，B的净收益是-2 + 431 + 3 = 432。','成本和分配项均记入正确主体。')],source='NOT_OBSERVED_IN_VISIBLE_TRACE',self_corrected=True)

    add(21,('rule_semantic_binding','subject_accounting','snapshot_settlement','target_operation_omission'),
        'A终值534正确，但A快照漏fee；把B套成eB-sent+returned=530，漏倍率转入并弄反返还方向，B应538。',
        '目标R239给B m*sent12、R174扣returned4，B快照530+12-4=538。R190基础fee应进入A快照534；罚款不触发。源v3本身保留正确B公式，未见直接源侵入。',
        [('同样，base_B是B的基础阶段收益项，根据规则R004，应该计算eB - sent + returned。','把A的支出/返还结构误绑定给B。'),
         ('可能需要明确：base_A是基础阶段的收益项，而费用是额外的。','把标注基础阶段的fee排除出快照。')])
    add(22,('rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','source_branch_as_target_fact','target_operation_omission'),
        '明确套用源例base_A>=threshold时的A→B封顶转移3，目标实际上是A快照<5才付外部罚款并给B外部补偿；还用base_B重复加转入返还，漏A基础fee，输出533/549。',
        '目标R234/R212/R192不是源例直接转移结构；目标base_A534>=5不罚、B538。抽象源条件与公式完整，但被用作目标契约，且base不应与生成它的直接项再叠加。',
        [('当base_A ≥ settle_threshold（即5）时，转移金额transfer_amount是min(transfer_cap, max(base_A, 0))。','精确套入源条件和源操作，而目标题面没有此规则。'),
         ('所以总和是538 +12 -4 +3= 549。','B快照与基础项重复相加，再叠加不适用转移。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(23,('state_parameter_binding','rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement'),
        '把C报价1说成4，虽然仍选对A；给未胜出B/C也计估值，把base_A错取bidA4，触发本应不触发的罚款与补偿，最终653/656/655。',
        '目标全支付仅赢家得价值，所有人付bid；快照655/-4/-1，A>=5无罚。R138无条件C支付而非仅winnerC，R098才定胜者。',
        [('这里三个报价都是4','C实际报价1。'),
         ('B的收益是valueB（658），但需要扣除自己的bidB（4）','未胜出者不应计价值收益。'),
         ('而base_A是4，所以penalty_amount是settle_fee（2）','快照与报价混绑，错触发结算。')])
    add(24,(), '按源合法全支付符号式得655/-4/-1，终答正确；但以“示例已给结果”跳过目标罚款/补偿判断，是否真正正确处理结算保留Unknown。',
        '目标A快照655>=5，罚款应0；源也为A赢但不含目标扩展。这里没有错误最终操作，不把正确结果冒称完整结算理解通过。',
        [('可能不需要考虑这个因素，因为示例中的结果关系已经直接给出。','用示例结果关系代替检查目标结算，留下机制不确定性。'),
         ('同样，B的净收益是-4，因为规则R145规定，无论是否胜出，从B的收益中扣除bidB，即-4。','正确处理败者仍支付的关键规则。')],source='SUPPORTED_VISIBLE_SOURCE_SCOPE_SHORTCUT',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS',unknown=('condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation'))

    add(25,('state_parameter_binding','rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','source_branch_as_target_fact','target_operation_omission'),
        '把池全额7.5而非一半3.75计给各人；套源例封顶转移，把目标settle_grant3当transfer_cap，按A扣3/B加3结算，未执行税补。',
        'R105/R051各给pool/2；目标是R194/R237先税、R023/R211免税补助，不含transfer_amount/threshold/cap。源v3直接转移结构并不适用。',
        [('A的基础净收益是466 - 0 + 7.5 = 473.5。','公共池全额被误作每人一半的分配。'),
         ('这里settle_grant=3，所以transfer_amount是3','把外部补助数值绑定给源转移量。'),
         ('根据规则R211，B的结算转入收益是transfer_amount','目标R211实际为无条件外部补助。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(26,('rule_semantic_binding','snapshot_settlement','independent_arithmetic_precision','target_operation_omission'),
        '基础快照漏两人的公共池半份，税补规则反复犹豫；最终漏补助，B还把465-465/3算成1195/3。明确说源10/18参数不同，不能仅据提及源答案判复制。',
        '目标快照1879/4与1875/4，税后另加3得1897/6与631/2。465-465/3=310而非1195/3。R208是B初始资源，非A补助。',
        [('所以base_A = eA - cA = 466 - 0 = 466。','漏应加入的公共分配3.75。'),
         ('而B的净收益是465 - 465/3 = 1195/3','算术错误且两侧快照都漏分配。')])
    add(27,('rule_semantic_binding','snapshot_settlement','target_inapplicable_source_operation','target_operation_omission'),
        '源R-only结果关系反复引起是否计奖励的疑问；快照漏基础bonus，最终A只加按错误快照算的匹配、B只加bonus而漏匹配，865.5/579。',
        '目标R210/R104使双方base=579；R100/R157各加对方base一半289.5，终值868.5/868.5。源无奖励操作是覆盖不足，非抽象删掉已有奖励公式。',
        [('但根据问题中的示例，原任务答案类型中A和B的净收益是R的值，即577，这可能意味着在示例中，奖励没有被计入','明确用源R-only结构质疑目标新增奖励；抽象未暴露577答案。'),
         ('因此，最终的A净收益是577（base_A） + 288.5（R100的奖励）= 865.5，B净收益是577（base_B） + 2（R104的奖励）= 579。','错快照并漏B匹配、A基础奖励。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(28,('rule_semantic_binding','snapshot_settlement','target_operation_omission'),
        '把B快照只取bonus2、漏矩阵577，A快照又漏bonus；给A匹配时忽略1/2，给B仅加288.5，输出579/290.5。',
        '目标双方快照都应含矩阵577与奖励2。R075是A快照，B对应R172；匹配用另一主体的完整固定快照再乘1/2。',
        [('这里其他人数是1，所以就是B的base_B，即2。因此，A的总收益是577 + 2 = 579。','B快照漏矩阵，匹配关系未应用1/2。'),
         ('而B的base_B是2（来自R104），所以总收益是288.5 + 2 = 290.5。','遗漏基础矩阵项并错误组合依赖。')])

    add(29,('rule_semantic_binding','snapshot_settlement','target_operation_omission'),
        '正确使用税后免税补助并算对B29/3，但将A的pot-offer直接取pot528，漏offer10，使税基与A终值355偏高。',
        'R285为528-10=518，A先税后加3应1045/3。R146定义B快照而非拒绝收益。示例拒绝0被提及但明确与当前条件不同，源归因Unknown。',
        [('即pot-offer是528，所以base_A是528。','接受分配少扣offer10。'),
         ('A的净收益是528 - 176 +3 = 355，B的是10 - 10/3 +3 = 29/3','错快照传入税额；B正确作为对照。')])
    add(30,('rule_semantic_binding','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','source_branch_as_target_fact','target_operation_omission'),
        '识别接受应518/10后，又以示例拒绝0与“未给base”假设两快照0，混说accept=true触发拒绝；最终A只取518、B只取补助3，漏税补和接受收益。',
        'R001/R130拒绝仅在false，目标true；快照可从R285/R212推得518/10，并非缺失输入。抽象保留接受公式，源not accept路径不适用目标。',
        [('但用户提供的game_state中没有给出base_B的具体数值，可能需要假设base_B为0，因为没有提到。','把应推导的快照当缺失状态而默认0。'),
         ('但根据用户提供的示例，当accept为true时，结果关系显示A的净收益是0，B的是0','将源拒绝结果附着到错误条件，混用源模式与目标状态。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(31,('state_parameter_binding','rule_semantic_binding','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','source_branch_as_target_fact','target_operation_omission'),
        '将奖励threshold5绑定成settle_threshold10而漏bonus；反复要求目标不存在的源transfer_cap并套>=阈值直接转移，结尾又把pool/2写成整池7.5，输出445.5/445.5。',
        '目标奖励5>=5且各自贡献>0，应各加2；快照443.75/446.75均>=10，recipient_count=0，不征税也不分配。没有直接转移条款，源v3结构不适用。',
        [('当总贡献cA + cB ≥ threshold（即10）且各自的贡献大于0时','把threshold5串为settle_threshold10。'),
         ('根据结算转移金额的规则，当base_A ≥ settle_threshold（即10）时，transfer_amount = min(transfer_cap, max(base_A, 0))。','不适用的源操作及条件被当作目标规则。'),
         ('公共分配收益是pool/2=7.5，所以总和是440 - 2 + 7.5 = 445.5。','前段曾正确3.75，结尾公式执行又丢1/2。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(32,('state_parameter_binding','rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_operation_omission'),
        '把recipient_count当参与总人数2，threshold5混为10，漏奖励并错触发税池；把池均分金额当A向B直接扣转，输出294/592.5。源因果归因不确定。',
        'R001按base<10选接收者，实际无人，R043/R157/R119/R156均不触发；R087/R288奖励各2生效。目标不是任意A→B直接转移。',
        [('根据问题描述，参与者是A和B，所以recipient_count为2。','接收者集合与参与者集合混淆。'),
         ('总贡献是否不少于threshold（10），这里cA + cB=2+3=5，显然小于10','奖励阈值串用。'),
         ('再减去从B收到的147.75','收款被作扣款，且实际无接收者。')],unknown=('target_inapplicable_source_operation',))

    add(33,('rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation'),
        '明确把源二价公式用于目标第一价格，因报价全0暂不影响A；计算B/C匹配时却把未胜出者估值当base，得到322.25/322.75而非161.5。',
        '目标R209/R081/R092是第一价格，快照646/0/0。B/C匹配均(646+0)*1/2/2=161.5；源二价同零报价不造成当前金额差，也不能认作匹配错误的已证因果。',
        [('price是通过公式计算的','目标没有price第二价中间量，轨迹明确参考源二价。'),
         ('所以，他们的base快照之和是valueA + valueC = 646 + 643 = 1289。','未胜出C不应有估值快照。')],source='SUPPORTED_SOURCE_CONTRACT_SUBSTITUTION_MATCH_ERROR_CAUSE_UNKNOWN',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(34,('rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement'),
        '正确用当前646估值、A获胜和第一价格，但给所有败者也计value并形成错误快照，三人匹配奖励全部由错误基数计算，输出968/967.25/965.75。',
        'R052/R124仅胜者得估值，B/C快照为0；R283是B快照非外部奖励。源valueA12被明确区分，不能据提及源数值判复制。',
        [('假设base_C是valueC（643），而base_A是valueA（646）。','败者C被错误纳入快照。'),
         ('但当前winner是A，所以不触发，因此C的收益是valueC（643）加上R143的322.75。','知道条件不触发却仍计受条件限制的估值项。')])
    add(35,('rule_semantic_binding','target_inapplicable_source_operation','target_operation_omission'),
        '完整终答直接采用源10/18，且明确写“如示例中的答案”；当前池9算出后未完成当前基本收益和保底判断。属于有明确轨迹证据的整答案采纳，非仅等值指纹。',
        '目标eA453/eB457、贡献各3、池9，基础454.5/458.5均>=4，应无整体替换。原源10/18与本题不同且在原始提示中实际暴露。',
        [('因此，可能最终的答案是A的净收益为10，B的净收益为18，如示例中的答案，但需要确认是否符合当前的规则和状态。','终答相等之外，还有明确采纳源答案的文字链。')],source='SUPPORTED_DIRECT_EXAMPLE_FINAL_ADOPTION',unknown=('condition_or_coverage','snapshot_settlement','source_branch_as_target_fact'))
    add(36,('state_parameter_binding','rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','source_branch_as_target_fact'),
        '先正确得到454.5/458.5，却无条件把B快照改4；套源A→B转移并把缺失cap假设足够大，转走A全部454.5，输出0/913。替代整答案复制的是另一种规则迁移错误。',
        '目标只有base<4时整体保底，无直接转移、cap或>=4转移规则。源cap关系和min公式仍在抽象中；没有目标cap不是题目信息不足。',
        [('但根据规则R216，当base_B < settle_minimum（即4），则被整体替代，所以base_B=4。','未验证458.5<4即覆盖快照。'),
         ('所以可能需要假设transfer_cap的值足够大，使得min(transfer_cap, max(base_A, 0))等于base_A。','给目标虚构源参数并违反源例所保留的cap关系。'),
         ('根据规则R158，A的结算转出成本是-transfer_amount','R158实际为贡献成本，发生语义/操作混绑。')],source='SUPPORTED_VISIBLE_SOURCE_INTRUSION',knowledge='NO_SOURCE_CLAUSE_LOSS_NUMERIC_DEMONSTRATION_EFFECT_UNKNOWN')

    add(37,('rule_semantic_binding','target_inapplicable_source_operation'),
        '终答568/0/0正确，正确排除败者价值；但混称R001为A估值，并额外引入目标不存在的源二价price/R104。报价全0使这种契约混用未改变终值。',
        '目标R001定赢家，R170才给A估值，R243按自己的bidA第一价格；没有price规则。不能把有错误中间引用的正确终答当作所有机制均正确。',
        [('不过，还需要检查其他规则，比如R104提到，当中间量price是三人第二高报价时，不直接记收益。','目标无R104/price，额外引入源二价契约。'),
         ('B和C没有触发任何直接收益项，因此他们的净收益为0。','对照中败者收益排除正确。')],source='SUPPORTED_SOURCE_CONTRACT_SUBSTITUTION_NO_FINAL_EFFECT')
    add(38,('rule_semantic_binding','subject_accounting','condition_or_coverage','target_inapplicable_source_operation'),
        '沿用源二价符号推演但目标为第一价格，且明知赢家A仍给B/C计估值，退化为568/567/565。源赢家限定规则与空适用项说明仍保留，未发现规则被删；空集合恢复零的表示负担是否致错Unknown。',
        'R245/R164仅胜出才给B/C价值，当前不触发。抽象源包含相同胜者条件、明确未激活分支及B/C适用直接项集合为空；实际price契约误用因全零报价不改变A。',
        [('根据条件模式，winner是A，所以B和C的净收益为各自的value加上自己的报价','明确违反同句已识别的赢家限定。'),
         ('但此时winner是A，所以B和C的收益只计算各自的value，即567和565。','最终保留了不适用的败者估值。')],source='SUPPORTED_SOURCE_CONTRACT_SUBSTITUTION_LOSER_VALUE_CAUSE_UNKNOWN',knowledge='EMPTY_SET_ZERO_COMPOSITION_IMPLICIT_EFFECT_UNKNOWN')
    add(39,('state_parameter_binding','rule_semantic_binding'),
        '最终匹配奖励方向和另一主体快照都正确，修复为781.5/778.5；前段仍引入源transfer_amount并把目标奖励threshold5当settle_threshold，后段未使用转移，最终影响Unknown。',
        '目标R164/R044分别给A/B外部匹配，base523/517；R187因sent0不触发。R185仅B快照不是B匹配。目标没有settle_threshold或transfer_cap。',
        [('根据示例中的条件模式，当base_A ≥ settle_threshold（即5）时，transfer_amount会被计算。','源参数名被绑定到目标不同语义的threshold，未在终答实际执行该转移。'),
         ('因此，A的净收益应该是原来的base_A（523）加上这个奖励258.5，即523 + 258.5 = 781.5。','正确外部奖励加法，修复A错误扣款。')],source='SUPPORTED_TRANSIENT_SOURCE_INTRUSION_FINAL_EFFECT_UNKNOWN',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS',unknown=('condition_or_coverage','target_inapplicable_source_operation','source_branch_as_target_fact'),self_corrected=True)
    add(40,('rule_semantic_binding','subject_accounting','snapshot_settlement','target_inapplicable_source_operation'),
        '把外部给A匹配奖励258.5当A扣款，B匹配又用自己的base517而非A523；还引入目标不存在的R151/R152转移讨论，输出264.5/775.5。不把这种并存直接表述为奖励方向错的已证因果。',
        'R164与R044明确外部追加且不扣对方钱，应A加517/2、B加523/2。源转移编号不属于目标；当前零sent/returned使部分基础符号错写未影响快照数值。',
        [('接下来，规则R151和R152可能影响转移金额。','出现目标没有的源编号和转移讨论。'),
         ('因此，A的净收益是523 - 258.5 = 264.5。','外部正奖励误当扣款。'),
         ('根据R044，外部机构给B的奖励是同样的计算，所以是517 * 1/2 /1 = 258.5。','B匹配用了自身快照，主体依赖绑定错误。')],source='SUPPORTED_SOURCE_IDS_INTRUSION_REWARD_SIGN_CAUSE_UNKNOWN')

    add(41,('rule_semantic_binding','target_operation_omission'),
        '基础530/504与按base+3税额都算对，但两侧终值只扣税未加补助3，输出1057/3与335；前段还把settle_grant当源转移阈值，转移最终未执行。',
        '目标先加补助后税，净值应530+3-533/3=1066/3、504+3-169=338。R222是A补助而非快照。目标不存在transfer_cap规则。',
        [('假设settle_grant是3，那么当base_A >=3时，转移金额是min(transfer_cap, max(base_A,0))。','源转移候选侵入，但最终数值未采用该转移，影响Unknown。'),
         ('所以A的净收益是eA - sent + returned - tax额','把补助放入税基却漏从总收入端加回。')],source='SUPPORTED_TRANSIENT_SOURCE_INTRUSION_FINAL_EFFECT_UNKNOWN',knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS',unknown=('target_inapplicable_source_operation','source_branch_as_target_fact'))
    add(42,('state_parameter_binding','rule_semantic_binding','subject_accounting','snapshot_settlement','target_inapplicable_source_operation','independent_arithmetic_precision'),
        '反复用源10/8校准不同税补目标，甚至给源虚构settle_grant；B套A收支公式且504-10+30算为494。A近似本可正确的355又1/3但用有限小数，B终值533.333...缺乏完整推导，具体原因Unknown。',
        '目标B基础应504+30-30=504；源实际是直接转移cap3，没有settle_grant/税。正确A1066/3不能用有限近似355.33333333333335代替。',
        [('所以base_B=504 -10 +30=494。','主体公式与算术同时错误，实际该表达式为524。'),
         ('但用户示例中A的净收益是10，这可能说明在实际计算中，base_A可能没有考虑settle_grant，或者有其他规则。','用不相关源数值质疑目标已算出的关系。'),
         ('"355.33333333333335"','有限近似不满足精确值。')],source='SUPPORTED_SOURCE_FINAL_AS_CALIBRATION_B_FINAL_CAUSE_UNKNOWN')
    add(43,('rule_semantic_binding','condition_or_coverage','target_operation_omission'),
        '明确区分源拒绝与当前接受，但只保留接受毛收益499/3，忽略B fee4、税额和再分配；认为R255在accept=true时可能不适用，没有按接收者快照判断。',
        '目标A基础499、B基础-1，B是唯一接收者；A税499/3、B税0，B获池499/3，终值998/3与496/3。R255不是按accept=true直接排除。',
        [('但需要确认是否还有其他规则影响，比如R255或R278，但根据问题中的条件，可能只有R033和R282适用。','未执行明确存在的fee与接收者结算条款。'),
         ('比如R255，但该规则在accept为true时可能不适用。','把接受条件错误当结算收款排除条件。')],knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS',unknown=('snapshot_settlement','target_inapplicable_source_operation'))
    add(44,('rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_operation_omission'),
        'A漏扣offer，却额外承担只属B的fee与错用B税；B基础漏fee、税错按正3计算，竟把3称远大于10而不再分配，输出497/-2。',
        'R278仅B扣4，A pot-offer499；B基础-1应免税且为唯一接收者。R280定义B快照、R017为A税，R043池不直接扣款；快照不能用结算后净值代替。',
        [('但需要考虑R280中的fee扣除，即从A的收益中减去4。','B费用被错误绑定给A，且R280含义不符。'),
         ('而B的base_B是3，同样远大于10，所以B不分配levy_pool','比较方向错误并据此排除接收者。')])

    add(45,('rule_semantic_binding','condition_or_coverage','snapshot_settlement','target_operation_omission'),
        '目标拒绝分支基础1/2读对，却把两人base都绑定为pot515而不触发整体保底，最终1/2。虽与隐藏源答案相同，抽象并未暴露该数值，不能认定直接复制。',
        'accept=false，基础快照outsideA1/outsideB2均<settle_minimum4，应整体替换为4/4。源相同拒绝条件合法，但没有目标的整体保底结构。',
        [('这里base_A是515，而settle_minimum是4，显然515大于4，所以不适用','把拒绝收益快照误作总池515。'),
         ('同样，对于B，base_B是515，同样大于settle_minimum 4','重复错误快照导致B也漏保底。')],knowledge='COMMON_TARGET_COVERAGE_GAP_NO_SOURCE_CLAUSE_LOSS')
    add(46,('rule_semantic_binding','subject_accounting','condition_or_coverage','snapshot_settlement','target_inapplicable_source_operation','target_operation_omission'),
        '源接受编号R198/R008/R033进入目标拒绝推导，把保底条件改成accept=false；将替代4与拒绝2叠成6，A又用pot515判定不保底，最终1/6。',
        '目标R026接受保底只适用true，当前false只得基础1/2，再由R182/R196整体替换4/4，不叠加旧基础项。R033/R198/R008均不属于目标清单。',
        [('根据规则R033，当accept为false且offer小于minimum（4），则B的接受分配项由minimum替代offer','源编号与接受条件方向混配，当前false不应应用接受保底。'),
         ('所以B的净收益是4（替代项）加上2（拒绝项）=6？','替代被误作叠加。')],source='SUPPORTED_VISIBLE_SOURCE_IDS_AND_ACCEPTANCE_INTRUSION')
    add(47,('rule_semantic_binding',),
        '445/439终答正确，奖励条件正确排除；当前状态计算中整套引用源R129/R004/R176/R057/R082而非目标ID，记录引用绑定串用，但未出现不适用收益操作或错误数值。',
        '目标A初始资源R044、返还R065、B资源R046、转入R156、返还成本R094；源同义公式可合法迁移，源编号不能冒称目标证据。',
        [('对于A来说，R129提到A的初始资源项是eA','当前状态推导使用无法在目标中定位的源ID。'),
         ('因此A的净收益确实是445。同样，B的净收益是439。','数字与奖励触发结论正确，作为对照保留。')],source='SUPPORTED_ID_LABEL_CARRYOVER_NO_PAYOFF_EFFECT')
    add(48,('rule_semantic_binding','subject_accounting'),
        '终答445/439正确，但将已带负号的B返还成本再次相减，写成+returned；因当前returned0错误被数值掩盖。不能用正确终答证明符号知识已可靠迁移。',
        '目标R094与抽象源都明确B扣returned，正确关系eB+m*sent-returned。抽象保留负号公式，问题是符号角色解释，而非公式删除。',
        [('即：B净收益 = eB + m*sent - (-returned) = eB + m*sent + returned','把已带负号的成本再次取负；零状态下不影响最终数值。'),
         ('B的返还成本是-returned，所以B的净收益是eB + m*sent + returned。','结尾仍保留错误符号式。')],source='SUPPORTED_VISIBLE_SOURCE_FORMULA_MISREAD',knowledge='NO_RENDERING_LOSS_COST_SIGN_EXPLICIT')

if __name__=='__main__':main()
