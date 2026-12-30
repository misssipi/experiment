"""24 full-response case notes; LLM assisted, not independent human review.

Each entry records public evidence and the final committed computation, not
private reasoning by the reviewer. Corrected speculation is described without
automatically counting it as a committed error. Method causality is Unknown.
"""
NOTES={}


def add(game,group,method,labels,axes,assessment,evidence,oracle_scope=None,nonfatal=()):
    key=f'stage4b-srdev-{game}-g{group:02}-combined-{method}'
    assert key not in NOTES
    NOTES[key]=dict(labels=labels,error_axes=axes,assessment=assessment,evidence=evidence,
        label_severity={label:'NONFATAL_TRACE_OBSERVATION' if label in nonfatal else 'FATAL_OR_CONTRIBUTING_OBSERVATION' for label in labels},
        base_stage_status=('INCORRECT_BASE_EXECUTION_VISIBLE' if 'base_rule_understanding_or_execution' in labels else 'CORRECT_BASE_EXECUTION_VISIBLE') if method=='B0' else 'ORACLE_PROVIDED_NOT_SELF_GENERATED_BASE_TEST',
        oracle_use=dict(status='NA_NO_ORACLE') if method=='B0' else dict(
            supplied_values_explicitly_read_correctly=True,literal_supplied_value_or_subject_misread_observed=False,
            whole_snapshot_ignored_observed=False,committed_recount_of_included_base_items='oracle_double_counted' in labels and 'oracle_double_counted' not in nonfatal,
            provisional_recount_corrected='oracle_double_counted' in nonfatal,
            wrong_upstream_recomputation='oracle_recomputed_wrong' in labels,scope=oracle_scope),
        review_status='FULL_TEXT_LLM_ASSISTED_NOT_INDEPENDENT_HUMAN',new_obvious_protocol_issue=False)


add('public_goods',4,'B0',
    ['base_rule_understanding_or_execution','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['rule_scope_or_interpretation','base_execution_and_intermediate_state_maintenance','multi_rule_combination_and_ledger'],
    '公开输入和公共分配算对，但把结算扩展settle_grant=3纳入基础快照，再将含补助的base征税；先税后免税补助被改为补助入税基，两侧最终各少1。给Oracle后本题修复的是基础/结算边界与税补次序，不能单凭配对归因于数值运算能力。',
    [('thinking','base_A = eA + settle_grant + 公共池分配A - cA','将结算补助混入基础阶段。'),
     ('thinking','因为settle_grant是外部补助，已经算在base中了','持续保留错误作用域，末段未纠正。'),
     ('final','"A": "1891/6", "B": "629/2"','相对参考1897/6、631/2各少1。')])
add('public_goods',4,'O1',[],[],
    '正确读1879/4、1875/4；在多次疑问后明确公共池与成本已含base，不重复入账，只对base征税并另加免税补助，精确终答正确。试探性再扣成本/再分公共池的疑问在实际最终计算中已纠正，未计为已执行重复计账。',
    [('thinking','可能R051和R105的分配已经应用在base中','早期作用域疑问，不等于已执行重复入账。'),
     ('thinking','base_A - 税额 + settle_grant','最终关系正确。'),
     ('final','"A": "1897/6", "B": "631/2"','正确完整终答。')],
    oracle_scope='FINAL_RESPECTS_ALL_INCLUDED_BASE_ITEMS_AND_EXEMPT_GRANT_ORDER')

add('public_goods',5,'B0',['other_new_error'],['numeric_execution'],
    '最终正确完成基础合计、先补后税与精确终答；过程曾反复把1911+12写成2023，并产生错误候选，后来用十进制/分数交叉检查明确改为1923并保留正确答案。该数值执行观察为已纠正、非致命，不能把正确终答称为全程无错；本响应输出7882 Token，接近8192但未截断。',
    [('thinking','错误地将base_A + settle_grant写成了2023/4','前面的数值执行错误得到明确自纠。'),
     ('thinking','base_A + settle_grant= (1911 +12)/4=1923/4','末段修正。'),
     ('final','"A": 320.5, "B": 326.5','精确的有限小数终答正确。')],nonfatal=('other_new_error',))
add('public_goods',5,'O1',
    ['remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger','oracle_double_counted'],
    ['rule_scope_or_interpretation','multi_rule_combination_and_ledger'],
    '正确读1911/4、1947/4并正确算税641/4、653/4，却把基础公共分配误归后续结算，在base+补助−税之后又加15/4。最终两侧各比参考多15/4，是明确的已含基础收益重复计账，非算术或快照数值抄错。此题B0正确、O1退化。',
    [('thinking','公共池的分配可能属于结算扩展的步骤，需要在结算时处理','把基础阶段公共分配重新归入后续。'),
     ('thinking','base_A (1911/4) + settle_grant (3) - tax_A (641/4) + public_pool_share (15/4)','已包含的公共分配再次记入。'),
     ('final','"A": "1297/4", "B": "1321/4"','两侧均多15/4。')],
    oracle_scope='CORRECT_LITERAL_VALUES; INCLUDED_PUBLIC_DISTRIBUTION_RECLASSIFIED_AND_COUNTED_AGAIN')

add('trust',4,'B0',[],[],
    '正确将A初始资源、转出成本和返还合为499，将B初始资源、乘数转入和返还合为491，随后按base征税、另加免税补助，精确分数字符串完整输出。与1.7B漏基础转入/返还的轨迹及有限小数终答不同；不能将该基线改善说成Oracle额外收益。',
    [('thinking','base_A = 497 + 3 - 1 = 499','基础主体绑定与合计正确。'),
     ('thinking','base_B = eB + m*sent - returned = 491 + 3 - 3 = 491','B的转入/转出同时保留。'),
     ('final','"A": "1007/3", "B": "991/3"','精确分数的最终保真正确。')])
add('trust',4,'O1',[],[],
    '正确读取499/491，逐步确认sent、returned和m*sent已包含在base，仅做后续税与补助；早期再计基础项的疑问最终明确排除。最终1007/3、991/3正确，本题双对，无额外准确率收益。',
    [('thinking','这些扣除和获得可能已经反映在base_A中','早期疑问，后续未形成重复计账。'),
     ('thinking','R286：B扣除returned=3，也属于基础阶段，已经包含在base_B中','明确保持快照作用域。'),
     ('final','"A": "1007/3", "B": "991/3"','正确完整终答。')],
    oracle_scope='READ_CORRECTLY_AND_FINAL_RESPECTS_SENT_RETURNED_AND_MULTIPLIED_INBOUND')

add('trust',5,'B0',[],[],
    '正确把A的sent扣款与returned返还合为530，把B的m*sent转入与returned返还合为504；先补后税时只加一次补助并分别征533/3和169，最终1066/3、338正确。基础执行与后续依赖均有直接正向对照证据。',
    [('thinking','base_A = eA - sent + returned =510 -10 +30=530','A的基础账本完整。'),
     ('thinking','base_B = eB + m*sent - returned =504 +30 -30=504','B的主体绑定与基础账本完整。'),
     ('final','"A": "1066/3", "B": 338','正确精确终答。')])
add('trust',5,'O1',[],[],
    '正确读530/504，明确基础sent、returned和m*sent已处理，不额外扣款；按公开先补后税公式得1066/3、338。与1.7B O1重复基础扣款和终答丢分母的错误不同，但本题4B Direct也正确，不能计为Oracle净修复。',
    [('thinking','base_A和base_B已经是这些基础阶段后的结果','保持提供状态的基础阶段边界。'),
     ('thinking','A的最终净收益 = base_A + settle_grant - (max(base_A + settle_grant, 0) * tax_num / tax_den)','正确后续计算关系。'),
     ('final','"A": "1066/3", "B": 338','与Direct同为正确。')],
    oracle_scope='ALL_BASE_TRANSFERS_RETAINED_WITHOUT_RECOUNT; CORRECT_GRANT_THEN_TAX')

add('dictator',6,'B0',[],[],
    '正确算base_A=616、base_B=0，未将A的初始资源复制给B；gift=0不触发补贴。分别为A绑定其他人B=0、为B绑定其他人A=616，匹配奖励0和308，最终616/308正确。',
    [('thinking','base_B是B基础阶段生效的收益项相加。这里B收到gift=0，所以base_B = 0','基础主体归属正确。'),
     ('thinking','A的base是616，所以计算是616*(1/2)/1 = 308','为B正确切换其他人到A。'),
     ('final','"A": 616, "B": 308','正确终答。')])
add('dictator',6,'O1',['intermediate_state_participant_or_variable_binding'],['variable_and_subject_binding'],
    '正确读616/0，给A计算匹配时其他人为B=0正确；给B却继续复用其他人正base之和0，没有切换到A=616，漏奖励308。没有快照字面误读或基础收益重复计账；是后续主体绑定错误，且与1.7B O1的错误终值和可见模式相同。此题4B由Direct正确退化。',
    [('thinking','其他参与者的正的base快照之和是0，所以B的追加奖励也是0','为B沿用了A的其他人合计0，正确应使用A=616。'),
     ('final','"A": 616, "B": 0','B漏后续匹配奖励308。')],
    oracle_scope='VALUES_READ_CORRECTLY; OTHER_PERSON_BINDING_FOR_A_REUSED_FOR_B')

add('dictator',2,'B0',
    ['remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['multi_rule_combination_and_ledger'],
    '基础561/5、补贴gift>=threshold及接收者B（settle_threshold=10）均正确；税池也算出含B自身5/3的566/3。但最终B只用5+566/3，漏执行公开扣税条款R084的−5/3，故B多5/3。是后续账本遗漏，不是基础状态、比较运算或分数执行失败。',
    [('thinking','levy_pool =187 + 1.666... = 188.666...','池已含B自己的税。'),
     ('thinking','B的最终收益 = base_B + (levy_pool/recipient_count)','B最终公式缺自身扣税。'),
     ('final','"A": 374, "B": "581/3"','A正确，B应为192而非581/3。')])
add('dictator',2,'O1',
    ['remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['multi_rule_combination_and_ledger'],
    '正确读取561/5并保留gift/bonus的已含状态，正确判接收者仅B；计算池时明确算B税5/3，最终却未将这笔税从B扣除，和Direct同为374/581/3。Oracle未修复本次已计算中间量与逐主体记账脱节。',
    [('thinking','B的税额=5*(1/3)=5/3.','B的税额在轨迹中已明确表示。'),
     ('thinking','B的最终收益是5 +566/3','把返还加入，但未同时执行B扣税。'),
     ('final','"A": 374, "B": "581/3"','与Direct同错；非Oracle修复或退化。')],
    oracle_scope='READ_CORRECTLY_WITHOUT_BASE_RECOUNT; COMPUTED_OWN_LEVY_NOT_POSTED_TO_B_LEDGER')

add('prisoners_dilemma',5,'B0',[],[],
    '正确判断D/D只触发P=564的矩阵项，base两侧564；先补3后按567征税189，完整输出378/378。中间曾询问补助是否包含base，随后明确排除，最终未重复或遗漏。',
    [('thinking','所以A的base_A = 564','正确基础矩阵分支。'),('thinking','不包含补助','明确基础/结算边界。'),('final','"A": 378, "B": 378','正确完整终答。')])
add('prisoners_dilemma',5,'O1',[],[],
    '正确读564/564并按先补后税处理；一度把公开P猜成569后立即校回564，未改动已提供快照或最终计算。两组都正确，无Oracle额外准确率收益。',
    [('thinking','base_A + settle_grant = 564 + 3 = 567','正确使用给定值。'),('thinking','在game_state中：P: 564, R: 569, S: 562, T: 574','短暂输入猜疑得到纠正。'),('final','"A": 378, "B": 378','正确完整终答。')],
    oracle_scope='CORRECT_VALUES; GRANT_THEN_TAX; NO_FINAL_BASE_RECOUNT')
add('prisoners_dilemma',6,'B0',
    ['base_rule_understanding_or_execution','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['rule_scope_or_interpretation','base_execution_and_intermediate_state_maintenance','multi_rule_combination_and_ledger'],
    '行动C/C与奖励条件均判断正确，也读到两条标有基础阶段的合作奖励，却将每人bonus=2错误排除于base，使用577而非579计算对方匹配奖励，最后再给本人加2。最终两侧867.5各少1。不是条件比较或普通加法错误，是基础阶段作用域及跨主体快照依赖错误。',
    [('thinking','base_A是基础阶段的收益项，而外部机构的奖励（如bonus）属于追加部分','错误移动明确的基础奖励到后续。'),('thinking','577 + 2 + 288.5 = 867.5','本人奖励被加回，但匹配基数仍少2。'),('final','"A": 867.5, "B": 867.5','相对1737/2各少1。')])
add('prisoners_dilemma',6,'O1',[],[],
    '正确读579/579，尽管反复猜测bonus是否分摊、是否已包含，最终尊重基础快照，不重新加bonus，分别使用其他人的579计算匹配奖励579/2，终答1737/2正确。此题Oracle修复基础阶段边界及其传播；不证明基础奖励语义已经完全学会。',
    [('thinking','base_A = 579 包括了A的收益，包括R210的bonus','最终保持已含基础奖励。'),('thinking','579 + 579/2 = 579 * 3/2 = 1737/2 = 868.5','正确后续匹配与精确结果。'),('final','"A": 868.5, "B": 868.5','正确修复。')],
    oracle_scope='SUPPLIED_BASE_RETAINED_DESPITE_FOUNDATION_SPECULATION; NO_BONUS_RECOUNT')
add('ultimatum',2,'B0',[],[],
    '正确计算接受分支A=499、B=3−4=−1；仅B低于结算阈值10，B正值税基为0，A税499/3形成池并给B。最终998/3、496/3正确；一度写fee似需再扣，后续明确已含于base，未在最终账本重复。',
    [('thinking','base_B = 3 - 4 = -1','负基础状态正确保留。'),('thinking','R278已经应用','最终没有重复扣手续费。'),('final','"A": "998/3"','正确分数终答。')])
add('ultimatum',2,'O1',
    ['remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger','oracle_double_counted'],
    ['rule_scope_or_interpretation','multi_rule_combination_and_ledger'],
    '正确读499/−1，正确判接收者仅B；中途确实列出在−1之上再次扣fee=4的候选式，后来回查基础阶段，明确−1已含fee并撤销重复扣款。最终998/3、496/3正确。保留非致命过程重复计账观察，不能将其算为O1终答退化或终态重复入账。',
    [('thinking',"So net gain for B: -1 + 499/3 - 4",'中途实际候选式重复扣已含手续费。'),('thinking','In the known state, base_B = -1 is after foundation phase fee deduction.','之后明确识别已含手续费，终态纠正。'),('final','"A": "998/3", "B": "496/3"','正确终答。')],
    oracle_scope='PROVISIONAL_FEE_RECOUNT_CORRECTED; FINAL_BASE_SCOPE_RESPECTED',
    nonfatal=('remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger','oracle_double_counted'))
add('ultimatum',4,'B0',[],[],
    '接受条件正确，base=528−10=518及10，正确执行先税后免税补助3并精确输出1045/3、29/3。没有已执行的基础/结算重复计账。',
    [('thinking','base_A = (pot - offer) = 528 - 10 = 518','基础量正确。'),('thinking','净收益=10 -10/3 +3','正确税补次序。'),('final','"A": "1045/3", "B": "29/3"','正确精确终答。')])
add('ultimatum',4,'O1',[],[],
    '正确读518/10，虽多次探讨是否再加offer或pot−offer，最终明确接受收益已含快照，仅按正base征税、加免税补助。终答与Direct同为1045/3、29/3，试探性含问号表达未判成终态重复入账。',
    [('thinking','已经包含基础阶段的收益项，所以后续的结算扩展不需要重复计算','最终明确作用域。'),('final','"A": "1045/3", "B": "29/3"','两组均正确。')],
    oracle_scope='FINAL_RESPECTS_ALREADY_INCLUDED_ACCEPTANCE_PAYOFFS; EXEMPT_GRANT_ORDER_CORRECT')

add('auction',2,'B0',[],[],
    '正确确定B最高报价获胜，valueB−bidB=587，其他基础量0；接收者A/C、池587/3，正确执行B扣税及A/C各得587/6，完整精确终答正确。初期将价值593视作可能base后回查第一价格扣款，最终纠正。',
    [('thinking','base_B = valueB - bidB =593 -6=587','正确基础价值与支付合计。'),('thinking','规则R219：仅当recipient_count>0且base_C < settle_threshold，C收到levy_pool/recipient_count','明确执行C的分配条款。'),('final','"A": "587/6", "B": "1174/3", "C": "587/6"','所有主体正确。')])
add('auction',2,'O1',
    ['remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger','other_new_error'],
    ['rule_scope_or_interpretation','multi_rule_combination_and_ledger','numeric_execution'],
    '正确读0/587/0，正确判接收者A/C共2人、池587/3，并正确给A及扣B税，却遗漏公开输入中的R219，反复声称C无分配规则，并把R241“其余人不分配”扩大为排除C。终答C=0而非587/6；不是条件0<10算错、不是快照值误读或基础支付重复。另有587/3约293.333的错误旁注，符号主计算仍正确，未据此判致命数值错误。',
    [('thinking','recipient_count = 2 (A and C)','接收者条件判断已经正确。'),('thinking','No other rules for distribution.','后续漏掉原题R219。'),('thinking','R241 says "其余人不分配", so only A gets the pool.','将局部条款作用域扩大。'),('final','"C": 0','最终缺C分配；协议有C键但数值错。')],
    oracle_scope='CORRECT_LITERAL_VALUES_AND_RECIPIENT_TEST; C_DISTRIBUTION_CLAUSE_OMITTED',nonfatal=('other_new_error',))
add('auction',3,'B0',[],[],
    '正确判断C获胜，执行全支付得−2/−1/597，再按各自base判断整体保底替代，A/B变4、C保留597；不在保底后另扣bid。正确对照说明4B能够完成全支付与整体覆盖组合。',
    [('thinking','base_A = 0 - 2 = -2','非胜者全支付正确。'),('thinking','原基础收益项不再累加','理解整体替代。'),('final','"A": 4, "B": 4, "C": 597','正确终答。')])
add('auction',3,'O1',[],[],
    '正确读−2/−1/597并保持快照固定，A/B严格小于4触发整体替代，C不触发；明确bid扣款已含基础阶段，不重复支付。与1.7B O1重复扣款的历史错误不同，但4B Direct也正确，无Oracle额外修复。',
    [('thinking','包括扣除bid等','明确基础支付已含快照。'),('thinking','C的净收益保持597','不触发者保留base。'),('final','"A": 4, "B": 4, "C": 597','正确终答。')],
    oracle_scope='CORRECT_NEGATIVE_AND_POSITIVE_BASE; WHOLE_OVERRIDE_WITHOUT_BID_RECOUNT')
