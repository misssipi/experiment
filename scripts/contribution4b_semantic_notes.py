"""Observable saved-text evidence; LLM-assisted, not independent human review.

These assessments concern generated text and committed results, not latent
cognitive causes. Quotes are validated against the immutable raw responses.
"""
NOTES = {}


def add(game, group, method, assessment, evidence, fatal=(), process=(), earliest=None,
        propagation=None, truncated_unknown=False, representation='RULE_LINKED_PROSE_CONTRIBUTIONS', table=False):
    jid = f'contrib4b-T3-srdev-{game}-g{group:02}-combined-{method}'
    assert jid not in NOTES
    NOTES[jid] = dict(assessment=assessment, evidence=evidence, fatal_axes=list(fatal),
        nonfatal_process_observations=list(process), earliest_supported_error=earliest, propagation=propagation,
        terminal_mechanism_unknown_due_to_truncation=truncated_unknown,
        representation_observed=representation, complete_five_field_table_visible=table,
        internal_table_use='Unknown; output format/instruction does not establish internal mechanism',
        causal_root='Unknown', review_status='FULL_TEXT_LLM_ASSISTED_NOT_INDEPENDENT_HUMAN')


add('prisoners_dilemma', 6, 'D0',
    '正确把合作奖励2纳入base，两侧579；明确其他参与者排除自身，为B取A、为A取B，各追加579/2，终答868.5精确等于1737/2。对基础奖励是否属于base有疑问，未形成最终错算。未加贡献表提示也有编号、主体与数值对应的逐项计算。',
    [('thinking', '这里“其他评测参与者”指的是除了当前主体外的参与者', '正确限定other的主体范围。'),
     ('thinking', '奖励 = (base_B) * (1/2) / 1 = 579 * 0.5 = 289.5', 'A使用B的固定base，并正确乘匹配率。'),
     ('final', '"A": 868.5, "B": 868.5', '精确有限小数终答正确。')])

add('prisoners_dilemma', 6, 'C1',
    '正确读取match_num=1/match_den=2并算出base_A=base_B=579，但在“其他人”求和时把A和B都纳入；额外奖励错成579而非579/2，最终1158各自多579/2。已有逐编号贡献列举仍保留错误主体集合。不是匹配率算错，也不是同一收益条款实际记了两次。',
    [('thinking', '其他评测参与者各自正的base快照之和 = base_A + base_B = 579 + 579 = 1158', '最早有证据的实质性偏离：对每个目标的other集合错误纳入自身。'),
     ('thinking', 'R100: A的追加匹配奖励 = (base_A + base_B) * (match_num / match_den) / 1', '主体范围错误持续传播到匹配表达式。'),
     ('final', '"A": 1158, "B": 1158', '两侧较参考各多579/2。')],
    fatal=('binding', 'scope_dependency_override'),
    earliest='其他参与者集合从应有的单一对方扩大为A+B；在正确base及匹配率之后出现。',
    propagation='其他人基数579错成1158，追加奖励579/2错成579，终答1737/2错成1158。')

add('prisoners_dilemma', 5, 'D0',
    '逐条判定D/D对应R297/R224生效，各base=564；按先补3后税1/3计算567−189=378，其他分支均未触发。明确补助规则及税款分别执行，未发现终态漏记、重复或主体错配。',
    [('thinking', 'A的税额 = max(564 + 3, 0) * (1/3) = 567 * (1/3) = 189', '先补后税的税基正确。'),
     ('thinking', '规则R143和R115提到外部机构给A和B补助settle_grant', '补助对应两条公开规则。'),
     ('final', '"A": 378, "B": 378', '完整主体终答正确。')])

add('prisoners_dilemma', 5, 'C1',
    '正确形成基础分支、base与税补顺序，最终378/378。开头把实际14条规则说成19条但列出的编号为实际14条；另短暂误述R289的行动条件，立即重读为C/C并仍判断不触发。没有执行虚构额外规则，也没有最终条件错误。可见逐规则列表和分主体表达式，没有完整五字段表。',
    [('thinking', '规则列表有19个规则', '规则数量旁述不准确；未形成19条实际记账。'),
     ('thinking', 'R289: "基础阶段：仅当aA=C且aB=C', '紧接错误条件旁述后重读纠正。'),
     ('thinking', '净收益_A = (567) - 189 = 378', '最终计算正确。'),
     ('final', '"A": 378, "B": 378', '两侧正确。')], process=('rule_count_misstatement', 'condition_misstatement_immediately_corrected'))

add('dictator', 2, 'D0',
    '正确读base_A=561、base_B=5，接收者只有B，税池566/3；开头已正确述R084且算出B税5/3，但实际最终式只给B加分配，不扣其自身税。多次追问税是否已包含在池中，始终没有把R084的−5/3落入B汇总；终答B=581/3多5/3。可见是已表示金额未执行/漏项，漏读与helper扣税作用域混淆的认知原因无法唯一分离。',
    [('thinking', '规则R084说，如果recipient_count大于0，从B扣除max(base_B,0)*tax_num/tax_den', '开头已读到B实际扣税规则。'),
     ('thinking', 'base_B=5，max(5,0)=5，税额=5*(1/3)', 'B税额已被计算。'),
     ('thinking', '所以B的最终收益 = base_B + 566/3 =5 +566/3', '第一个有证据的错误终态汇总缺−5/3。'),
     ('final', '"A": 374, "B": "581/3"', 'B较192多5/3。')],
    fatal=('omission',), earliest='已读R084且算B税后，首次汇总B=base_B+566/3时漏扣5/3。',
    propagation='R084的B扣款遗漏，B最终581/3而非576/3=192；helper作用域解释与单纯执行漏项未分离。')

add('dictator', 2, 'C1',
    '完整区分基础项、税池helper、两主体实际扣税和分配，明确R084从B扣5/3，B=3+2−5/3+566/3=192，修复D0漏自身税。早期一句称R236“结果不是收益项”紧接改为B收益增加gift，未形成实际漏项。可见编号列表和有符号贡献汇总，不是完整五字段表；不能由一次修复证明表格机制因果。',
    [('thinking', 'R215是中间量，但R297和R084是生效的扣税', '正确区分计算税池与实际主体扣款。'),
     ('thinking', '- 扣除tax：5/3（R084）', '把B税明确写入最终贡献列表。'),
     ('thinking', '所以B净收益 = 0 + 3 + 2 - 5/3 + 566/3', '遗漏款项进入实际汇总。'),
     ('final', '"A": 374, "B": 192', '完整终答修复。')],
    process=('R236_result_vs_payoff_misstatement_immediately_corrected',))

add('dictator', 6, 'D0',
    '基础616/0和不触发bonus判断正确；起初为A的other求和误取自身616，得到奖励308并形成A=924候选，随后明确纠正其他人排除自身，A奖励0、B奖励308，终答616/308。是已纠正主体范围过程错误，不能算最终退化；提示未增强也能回查修复该机制。',
    [('thinking', '所以R158的奖励是 (616) * (1/2) / 1 = 308', '早期A奖励错误采用自身base，后纠正。'),
     ('thinking', '我之前可能混淆了“其他”和“正的”条件', '明确自纠。'),
     ('thinking', '其他评测参与者（对于A来说）是B。B的base_B是0', '最终other范围正确。'),
     ('final', '"A": 616, "B": 308', '终答正确。')], process=('binding_scope_error_corrected',))

add('dictator', 6, 'C1',
    '最终正确按A引用B=0、B引用A=616；bonus条件不成立，资源616计入。轨迹反复质疑资源是否算收益和“正”是否是positive，最后使用公开原义；gift=0时也猜测R296/R256是否重复，但实际汇总只用一次，不能将这些疑问算成执行过的重复记账或最终范围错误。',
    [('thinking', 'So for A: 0 × (1/2) / 1 = 0', 'A正确使用对方零base。'),
     ('thinking', 'Then matching reward for B: 616 × (1/2) / 1', 'B正确使用A的正base。'),
     ('thinking', '- From R155: initial resource 616', '逐编号贡献汇总包含资源。'),
     ('final', '"A": 616, "B": 308', '完整终答正确。')])

from contribution4b_semantic_notes_remaining import populate
populate(add)
