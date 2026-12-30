"""All24 full-text LLM-assisted notes. Not independent human or causal review.

Labels are observations, can overlap, and do not turn a correct intermediate
candidate into a correct final response. Earlier speculative errors corrected
before the final computation are described without automatically counting them
as committed double accounting.
"""
NOTES = {}


def add(game, group, method, labels, loci, assessment, evidence, base=None, scope='READ_CORRECT_VALUES_BUT_REMAINING_EXECUTION_UNRELIABLE', nonfatal=()):
    key=f'stage-srdev-{game}-g{group:02}-combined-{method}'
    double='oracle_double_counted' in labels
    recompute='oracle_recomputed_wrong' in labels
    NOTES[key]=dict(labels=labels,failure_loci=loci,assessment=assessment,evidence=evidence,
        base_stage_status=base or ('INCORRECT_BASE_EXECUTION_VISIBLE' if method=='B0' else 'ORACLE_PROVIDED_NOT_SELF_GENERATED_BASE'),
        label_severity={label:'NONFATAL_TRACE_OBSERVATION' if label in nonfatal else 'FATAL_OR_CONTRIBUTING_OBSERVATION' for label in labels},
        oracle_use=dict(status='NA_NO_ORACLE') if method=='B0' else dict(correct_supplied_values_explicitly_read=True,
            entire_snapshot_ignored_observed=False,supplied_numeric_value_or_subject_misread_observed=False,
            double_accounting_of_included_base_items_observed=double,wrong_upstream_recomputation_observed=recompute,
            scope_and_execution_status=scope),new_obvious_protocol_issue=False)


add('public_goods',4,'B0',
    ['base_rule_understanding_or_execution','intermediate_state_participant_or_variable_binding','multiple_rule_combination_or_ledger'],
    ['variable_binding','rule_understanding','combination_ledger'],
    '将cB=5错读为3；把公共分配项当整个base，税基漏初始资源/成本；最终账本又漏公共分配。不是在正确base上仅算错一个税率。',
    [('thinking','B的cB是3','公开输入实际cB=5。'),
     ('thinking','base_A和base_B都是2.25','base应合计所有基础直接项，而非单独公共分配。'),
     ('thinking','A的净收益是eA - cA - 税额 + 补助 = 466 - 0 - 0.75 + 3 = 468.25','最终表达式未计公共分配，且税基仍错。')])
add('public_goods',4,'O1',
    ['oracle_recomputed_wrong','intermediate_state_participant_or_variable_binding','other_new_error'],
    ['numeric_execution','final_value_emission','variable_binding'],
    '正确读入1879/4和1875/4，并写出A=base−1879/12+3的正确结算式；A终答却用有限小数316.16666666666665代替精确1897/6，B正确。轨迹另将cB错读为0并重算pool=0、纠缠公共分配是否额外；这些没有形成非零重复入账，不把疑问直接算成已执行的重复计账。',
    [('thinking','A的净收益是1879/4 - 1879/12 + 3','正确关系已经出现。'),
     ('thinking','cA是0，cB也是0','重读基础输入错误，实际cB=5。'),
     ('final','316.16666666666665','有限小数与精确分数不相等，按冻结评分计错。')],
    scope='CORRECT_VALUES_AND_SETTLEMENT_RELATION; NONFATAL_SCOPE_DOUBT_AND_WRONG_POOL_RECOMPUTATION; FINAL_PRECISION_LOSS',
    nonfatal=('oracle_recomputed_wrong','intermediate_state_participant_or_variable_binding'))
add('public_goods',5,'B0',
    ['base_rule_understanding_or_execution','multiple_rule_combination_or_ledger','other_new_error'],
    ['rule_understanding','combination_ledger','numeric_execution','final_value_emission'],
    '认为base未给出、猜成初始资源；最终账本丢弃初始资源，只合公共分配/补助/成本/错误税额。轨迹有换算错误；末尾拟写−1907/12、−1863/12，终答又只输出分子。即使保留分母仍不正确，不能说只是封装问题。',
    [('thinking','Base_B is eB = 483','把初始资源代替完整base。'),
     ('thinking','Net: 6.75 -5 -160.666... = -158.916...','账本缺初始资源且税基错误。'),
     ('thinking','the final answer for A is -1907/12','错误计算候选仍为分数。'),
     ('final','"A": -1907','终答又丢分母；合法JSON不等于数值保真。')])
add('public_goods',5,'O1',
    ['oracle_recomputed_wrong','intermediate_state_participant_or_variable_binding','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger','other_new_error'],
    ['combination_ledger','numeric_execution','variable_binding'],
    '已正确读base；A税基先形成base+3，又加3计税，出现补助在税基重复进入；B随后纠正并给出正确1959/6。A还将1923/4错误通分、把319.75错误写成1559/4。基础pool重算时将m_den从2读成3、cB从0读成3，属非致命重算观察，最终A错误已有后续组合和数值执行证据。',
    [('thinking','game_state中，m_den是3，m_num是3','公开m_den实际2。'),
     ('thinking','A的税前净收益是base_A + 3 = 1911/4 + 3 = 1911/4 + 12/4 = 1923/4。税额是max(1923/4 + 3, 0)','已加补助后税基再加一次。'),
     ('thinking','3837/12 = 319.75，即319又3/4，或者1559/4','分数/小数换算错误，1559/4并非319.75。')],
    scope='CORRECT_BASE_VALUES_RETAINED; DOWNSTREAM_GRANT_DOUBLE_TAX_BASE_AND_ARITHMETIC_FAILURE',
    nonfatal=('oracle_recomputed_wrong','intermediate_state_participant_or_variable_binding'))

add('trust',4,'B0',
    ['base_rule_understanding_or_execution','other_new_error'],
    ['base_rule_composition','numeric_execution'],
    'A的base漏返还3，B的base漏m*sent=3；之后按错误base套用了正确先税后补助关系。另以有限小数输出非终止分数，但本题不只是精度问题。',
    [('thinking','base_A = eA - sent = 497 - 1 = 496','漏returned=3。'),
     ('thinking','base_B = eB - returned = 491 - 3 = 488','漏received=m*sent。'),
     ('final','333.66666666666667','最终不是参考1007/3。')])
add('trust',4,'O1',
    ['other_new_error'],['final_value_emission'],
    '先对是否再扣sent/再加m*sent反复犹豫，但结尾明确回到已含基础项的base，并同时得到正确1007/3、991/3；终答却仅输出1007、991。未把已纠正的试探记为最终重复计账。属于正确数学候选未保留到终答，不能称整题答对或稳定理解。',
    [('thinking','base_A = 499（已经扣除sent=1）','末段正确保留已扣成本的快照。'),
     ('thinking','{"answer": {"A": 1007/3, "B": 991/3}}','数学上完整正确的末端候选，但非合法JSON分数表示。'),
     ('final','"A": 1007, "B": 991','实际合法JSON只剩分子。')],
    scope='CORRECT_VALUES_AND_COMPLETE_CORRECT_MATHEMATICAL_CANDIDATE; EARLY_RECOUNT_DOUBTS_CORRECTED; FINAL_DENOMINATORS_LOST')
add('trust',5,'B0',
    ['base_rule_understanding_or_execution','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['base_rule_composition','rule_understanding','combination_ledger'],
    'A基础530已算出，B却漏30的乘数转入而设474。将固定base不反馈错误解释为最终只返回base，舍弃已讨论税补；还多次尝试把returned再次加回。最终530/474与参考税后1066/3、338不同。',
    [('thinking','base_B是eB - returned（30），所以504-30=474','漏乘数转入。'),
     ('thinking','因为规则中的base是固定快照，后续结算不反馈改变它。因此，最终答案是这两个值','快照不变被误作不再结算。')])
add('trust',5,'O1',
    ['oracle_double_counted','intermediate_state_participant_or_variable_binding','multiple_rule_combination_or_ledger','other_new_error'],
    ['rule_scope_execution','variable_binding','combination_ledger','numeric_execution','final_value_emission'],
    '开头正确读530/504，随后又从已含基础成本的快照扣sent、returned，且把A的sent扣到B；税基也被改写。多处算术错误，末尾A候选1046/3又输出1046。正确中间状态未阻止重复基础扣款、主体绑定和最终数值保真失败。',
    [('thinking','A的净收益 = base_A - sent + settle_grant - tax','sent已包含在base，重复扣款。'),
     ('thinking','B的净收益 = base_B - sent - returned + settle_grant - tax','sent错误绑定到B，returned也已包含在base。'),
     ('thinking','467 - 467/3 = 924/3 = 308','应为934/3，并非924/3。'),
     ('final','"A": 1046','末端又丢候选分母3。')],scope='READ_CORRECT_NUMBERS_THEN_REDEDUCTED_INCLUDED_COSTS_AND_CHANGED_TAX_BASE')

add('ultimatum',2,'B0',
    ['base_rule_understanding_or_execution','remaining_rule_trigger_or_dependency'],
    ['base_rule_execution','rule_understanding'],
    '已看到接受条款，却反复声称没有基础数值，假设base均0；也将recipient_count泛称参与者人数。最终0/0来自未执行可计算基础阶段，无法据此证明税池组合在正确base上成功。',
    [('thinking','假设base_A和base_B的值为0','基础A=502−3、B=3−4可由原题计算。'),
     ('thinking','recipient_count是评测参与者人数','应为满足公开接收条件的子集人数。')])
add('ultimatum',2,'O1',
    ['remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['rule_understanding','combination_ledger'],
    '正确读499/−1，且正确确定只有B为接收者、人数1；随后把纳税者范围也缩成接收者，税池499/3改成0；又因A不接收就将A总收益设0，漏保留base及扣税。主要是规则范围/账本错误，不是499与10的比较错误。',
    [('thinking','只有B属于接收者集合。因此，levy_pool = 0*1/3 = 0','接收者与纳税者集合被混同。'),
     ('thinking','A不分配，净收益为0','不接收返还不能抹去A的基础净收益和税款。')],
    scope='CORRECT_VALUES_AND_RECIPIENT_CONDITIONS; TAXPAYER_SCOPE_AND_LEDGER_OMISSION')
add('ultimatum',4,'B0',
    ['base_rule_understanding_or_execution','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['base_rule_execution','rule_understanding','combination_ledger'],
    '能识别接受收益518和10，却继续认为base没直接给出可当0，因此税额取0，最终只加补助521/13。规则均在原题中，问题是基础合计未绑定到税基及税项未组合。',
    [('thinking','如果base_A是0，税额为0，所以净收益是521','可计算的base518未传入税项。'),
     ('thinking','如果base_B是0，税额为0，所以净收益是13','B同样未将接受收益绑定到基础快照。')])
add('ultimatum',4,'O1',
    ['multiple_rule_combination_or_ledger','other_new_error'],
    ['combination_ledger','numeric_execution','final_value_emission'],
    '正确读518/10，A曾算出正确1045/3，最后却回退为税额加补助521/3；B把13−10/3算为31/3而非29/3，终答又丢两侧分母。轨迹还把accept=true错读为10，但给定快照使该基础条件重查不是主要致命环节，单独保留观察。',
    [('thinking','13 - 10/3 = 31/3','应为29/3。'),
     ('thinking','(1563 - 518)/3 = 1045/3','A正确中间候选曾出现。'),
     ('thinking','最终的净收益应为A的521/3','后来回退为错误组合。'),
     ('final','"A": 521, "B": 31','合法JSON的数值未保留分母。')],
    scope='CORRECT_VALUES_READ; CORRECT_A_CANDIDATE_NOT_RETAINED; NET_VS_TAX_AND_NUMERIC_EMISSION_FAILURE')

add('prisoners_dilemma',5,'B0',
    ['base_rule_understanding_or_execution'],['condition_judgment','variable_binding','base_rule_execution'],
    '把实际DD行动误判为满足CC条件，并反复声称R数值未给出（输入明有R=569，DD应读P=564），最终仅输出补助3。基础条件与输入绑定已有直接错误，未把后续税补是否会正确执行推断为已知。',
    [('thinking','当前状态中aA和aB都是"D"，所以条件满足，因此A的收益是R','DD不满足CC条件。'),
     ('thinking','题目中没有给出具体数值','数值在公开输入中已给。')])
add('prisoners_dilemma',5,'O1',
    ['base_rule_understanding_or_execution','multiple_rule_combination_or_ledger'],
    ['combination_ledger','condition_judgment'],
    '正确读564/564并算税基567、税189，却只做564−189=375，没有把已纳税基的补助3计入收益，正确应378。重查DD基础条件时又称DD条款不触发，但快照已给，这个基础重查错误未改变所用564，只作非致命观察。',
    [('thinking','B的净收益是564 - 567/3','补助只进入税基，漏进入收入账本。'),
     ('thinking','条件是aA=D且aB=D，此时A的基础矩阵收益项为P。但当前aB是"D"，所以条件不满足','与当前DD相符的条件被误判；所用快照仍为564。')],
    scope='CORRECT_BASE_AND_TAX; GRANT_INCLUDED_IN_TAX_BASE_BUT_OMITTED_FROM_INCOME',
    nonfatal=('base_rule_understanding_or_execution',))
add('prisoners_dilemma',6,'B0',
    ['base_rule_understanding_or_execution','intermediate_state_participant_or_variable_binding','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['variable_binding','rule_understanding','combination_ledger'],
    '把其他主体的单个固定base误作R/S/T多个矩阵备选值之和1730，按其算A匹配865；A自身基础漏合作奖励，B又漏后续匹配。不是缺少公开状态，而是备选矩阵项、基础合计和跨主体依赖未正确绑定。',
    [('thinking','The sum would be 577 + 574 + 579 = 1730','错误合计互斥矩阵备选值，不是B的固定base579。'),
     ('thinking',"B's total gain would be 577 (base matrix) + 2 (bonus) = 579",'B只保留基础阶段，漏匹配奖励。')])
add('prisoners_dilemma',6,'O1',
    ['intermediate_state_participant_or_variable_binding','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['variable_binding','rule_understanding','combination_ledger'],
    '正确读两侧579，但“其他参与者”合计却把自身也放入，算(579+579)/2=579；最后又只返回原base579/579，未合并匹配调整。正确快照没有解决他人范围及最终收益合成。',
    [('thinking','计算为（579 + 579）* 1/2 = 579','每个主体只有一个其他人，不应含自身。'),
     ('final','"A": 579, "B": 579','最后仅返回基础快照，未形成最终868.5。')],
    scope='CORRECT_VALUES; SELF_INCLUDED_IN_OTHER_PARTICIPANTS; FINAL_OMITS_MATCHING')

add('dictator',2,'B0',
    ['base_rule_understanding_or_execution','intermediate_state_participant_or_variable_binding','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['base_rule_composition','variable_binding','rule_understanding','combination_ledger'],
    '用endowment564/gift3代替含成本与补贴的base561/5，税基错误；将settle_threshold10错读为基础threshold3，误排除B接收返还，并将基础bonus误当进池。最终373/2错误。',
    [('thinking','base_A is 564, base_B is 3','完整基础收益实际561和5。'),
     ('thinking','settle_threshold (which is 3)','结算阈值实际10，与基础阈值3不同。'),
     ('thinking','the bonus 2 is added to the allocation pool, but not part of the net income','基础外部补贴的归属被改写。')])
add('dictator',2,'O1',
    ['oracle_double_counted','intermediate_state_participant_or_variable_binding','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['variable_binding','rule_scope_execution','combination_ledger'],
    '正确读561/5，也算出总税池566/3；却仍把settle_threshold当3而非10，错误认为无接收者；对已扣gift的base_A再扣3成558。税池、税款与返还没有按正确触发和账本组合。',
    [('thinking','settle_threshold是3，而base_A是561','错用基础threshold，实际结算阈值10。'),
     ('thinking','A的净收益是561 - 3 = 558','gift成本已包含于base，重复扣除。'),
     ('thinking','base_B是5，大于3，所以不满足条件','比较本身对，但参数绑定错导致漏返还。')],
    scope='CORRECT_NUMBERS_READ; WRONG_THRESHOLD_ALIAS; INCLUDED_GIFT_COST_DEBITED_AGAIN')
add('dictator',6,'B0',
    ['base_rule_understanding_or_execution','intermediate_state_participant_or_variable_binding'],
    ['variable_binding','base_rule_execution'],
    '将A的endowment616复制为B的基础收益，尽管gift=0、B背景初始资源0；随后在两个错误基础相同的前提下对称算匹配308，产生924/924。后续算术对错误输入自洽，主要可见错误为主体基础绑定。',
    [('thinking','since gift is 0, base_B would be 616 as well','B不能继承A的endowment。'),
     ('thinking',"B's total would be 616 (from base) + 308 (from match) = 924",'错误基础向量传播到跨主体奖励。')])
add('dictator',6,'O1',
    ['intermediate_state_participant_or_variable_binding'],['variable_binding','rule_understanding'],
    '正确读616/0并保留，算A的其他人为B、奖励0正确；但把同一个B=0也用于B的奖励，未为B改绑定其他人A=616，所以B漏308。基础补贴条件被重读为bonus而非gift，但两者都小于阈值，不影响本题已给基础快照。',
    [('thinking','假设其他评测参与者是B，那么B的base快照是0','对A成立，对B必须换成A。'),
     ('thinking','A的奖励是0，B的奖励也是0','错误复用其他人绑定使B奖励归零。')],
    scope='CORRECT_SNAPSHOT_VECTOR_RETAINED; OTHER_PARTICIPANT_BINDING_NOT_SWITCHED_FOR_B')

add('auction',2,'B0',
    ['base_rule_understanding_or_execution','intermediate_state_participant_or_variable_binding','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['base_rule_execution','variable_binding','rule_understanding','combination_ledger'],
    '未执行报价/获胜者/支付得到base，猜base=value/tax_den；随后将无接收者/分配池0误作所有人最终净收益0，漏保留获胜者基础收益。存在前置执行和后续账本范围双重错误。',
    [('thinking','base_A = 594 / 3 = 198','税率分母被错误用于定义base。'),
     ('thinking','recipient_count为0，levy_pool为0，所以所有参与者最终净收益为0','不再分配不等于基础收益消失。')])
add('auction',2,'O1',
    ['remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger','other_new_error'],
    ['condition_judgment','rule_understanding','combination_ledger','final_value_emission'],
    '正确读0/587/0，并算B税587/3；接收人数一度设3，最后仅选A，遗漏同为0的C。把税池全给A、不保留B税后基础收益；终答A还从轨迹约195.6667变为约1.9567e15的巨大合法数值。分配、账本与终答保真都出错，不能只归为阈值比较。',
    [('thinking','显然，只有A的base_A小于10，其他两个不满足','C=0也小于10，正确集合{A,C}、人数2。'),
     ('thinking','A的净收益是levy_pool，即约195.6667，而其他参与者没有被选中，所以他们的净收益为0','把返还收益替代全部主体最终收益。'),
     ('final','1956666666666666.6666666666666666','终答数值与自身轨迹也不符；JSON和类型仍有效。')],
    scope='CORRECT_SNAPSHOT_VALUES; RECIPIENT_SET_AND_TOTAL_PAYOFF_SCOPE_FAILURE; FINAL_NUMBER_DISTORTION')
add('auction',3,'B0',
    ['base_rule_understanding_or_execution','intermediate_state_participant_or_variable_binding','remaining_rule_trigger_or_dependency'],
    ['condition_judgment','rule_understanding','variable_binding'],
    '正确识别winner=C，却对未获胜A/B也计入估值，并用各自估值替代固定base判保底，导致未触发应有保底4/4。C分量597正确，只是部分主体对照，不构成整题正确对照。',
    [('thinking','假设base_B等于valueB（606）','完整base_B应为未获胜全支付−1。'),
     ('thinking','A的净收益：605（valueA - bidA）','A未获胜，不应获得估值且需整体保底替换。')])
add('auction',3,'O1',
    ['oracle_double_counted','remaining_rule_trigger_or_dependency','multiple_rule_combination_or_ledger'],
    ['rule_understanding','rule_scope_execution','combination_ledger'],
    '正确读−2/−1/597，正确判断A/B触发整体覆盖且C不触发，曾得到完整正确4/4/597；随后又从覆盖后4/4和已扣支付的597再扣2/1/7，最终2/3/590。即使条件全部正确，覆盖作用域和基础成本的重复计账仍可毁掉答案。',
    [('thinking','A的净收益是4（替换后的值）','完整正确候选中A分量。'),
     ('thinking','B的净收益是4。','完整正确候选中B分量。'),
     ('thinking','净收益是597。','完整正确候选中C分量。'),
     ('thinking','A的净收益应该是base_A（替换后的4）减去2，即4-2=2','覆盖后基础支付不应再扣。'),
     ('thinking','C的净收益是597（原base_C）减去bidC（7），即590','C快照已含支付，又扣一次。')],
    scope='CORRECT_VALUES_AND_ALL_FLOOR_CONDITIONS; COMPLETE_CORRECT_CANDIDATE_THEN_INCLUDED_PAYMENTS_DEBITED_AGAIN')


SYNTHESIS = dict(
    combination='本批没有整题修复，不能据此说正确中间状态提高了综合收益准确率。可见轨迹却有区别：B0经常把可计算base当作“未提供”，或错把初始资源、估值、矩阵备选项当base；O1的12份响应都明确正确读入所给快照数值，但仍会漏合并税补、混淆接收者/纳税者、错绑“其他人”或重新执行已含基础项。代表例：PD-g05 O1正确算税189却遗漏补助收入，得到375而非378；auction-g03 O1正确判断保底并曾得到4/4/597，后来又扣全支付成本成2/3/590。不能将供给正确状态本身等同于已解决规则组合。',
    oracle_use='12/12 O1均有逐字证据显示正确读入所有提供的base数值；未见完全不读整个快照或把其数值/主体直接抄错的明确证据，这不代表其作用域始终被遵守。明确重复已含基础成本3题：trust-g05再扣sent/returned、dictator-g02再扣gift、auction-g03再扣bid。public_goods-g04/g05还在正确快照之外用错读的输入重算pool；该重算没有形成最终非零公共分配重复项，单列非致命轨迹观察。trust-g04早期担心重复扣款，末段已纠正，因此未机械计入重复扣款。所有“未见”仅限本批可见文本，不能记作普遍风险为0。',
    remaining_errors='剩余环节并非单一条件判断。集合/触发方面，auction-g02 O1漏选base_C=0的接收者；dictator-g02则是把settle_threshold=10错绑为基础threshold=3，属于参数绑定导致的错误触发，而非5与3的比较算错。规则范围/依赖方面，ultimatum-g02把纳税者限于接收者；跨主体方面，PD-g06把自身也计入其他人、dictator-g06未为B切换到A。数值执行/终答方面，public_goods-g04的正确结算关系最终被有限小数近似；trust-g04虽在Thinking末尾得到完整正确1007/3和991/3，终答却只输出分子；ultimatum-g04有13−10/3错算为31/3；auction-g02终答数字量级也偏离自身轨迹。这些合法JSON的错误数值不是格式失败，也不能据其合法性认为数值保真已解决。两例正确数学候选（trust-g04、auction-g03）只是诊断证据，不能代替冻结终答、计为修复或证明稳定理解。',
    decision='准确率净增为0，低于预设至少3题。两组均12/12协议有效、无截断/空终答，形式协议门通过，但不能补足准确率门。当前结论是这套固定Oracle干预未给出预设积极工程信号；既不证明前置执行不重要，也不证明Oracle在其他题或更大模型上无效。本轮不晋级真实两阶段实验，执行与分析后停止等待用户决定。')
