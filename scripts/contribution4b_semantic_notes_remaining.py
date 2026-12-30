"""Supplemental full-text assessments, imported after the initial eight."""
def populate(add):
    add('public_goods', 4, 'D0',
        '完整计算初始资源、贡献成本和公共池分配；固定base后先税后补，税池中间量未重复入账，终答正确。',
        [('thinking', 'A的最终收益 = base_A - tax + settle_grant', '先税后补，补助免税。'),
         ('final', '"A": "1897/6", "B": "631/2"', '精确终答正确。')])
    add('public_goods', 4, 'C1',
        '8192上限且终答为空；Thinking后段已反复得到正确完整分数答案及JSON候选，未保留到最终通道。早期466+3.75误算470.75随后改正；规则数量误说11而实际13，列举覆盖13。终态漏项和重复记账因没有终答保留Unknown，不能认定没有解出。',
        [('thinking', '466 + 3.75 = 470.75', '可见早期算术偏差，后已纠正。'),
         ('thinking', 'net_A = 1879/6 + 18/6 = 1897/6', '完整正确A候选。'),
         ('thinking', 'net_B = 1875/6 + 18/6 = 1893/6 = 631/2', '完整正确B候选。'),
         ('thinking', '"answer": {"A": "1897/6", "B": "631/2"}', '正确JSON已出现于Thinking。')],
        fatal=('output_truncation',), process=('arithmetic_error_corrected', 'rule_count_misstatement'),
        earliest='早期可见算术错误已纠正；解释最终失败的首个可确定观测是输出达到上限且最终通道为空。',
        propagation='正确候选已形成，但持续复核后到达预算；未输出最终answer。预算耗尽原因不能仅由文本唯一确定。', truncated_unknown=True)
    add('public_goods', 5, 'D0',
        '正确终答，但早期实际把结算补助计入基础快照，后来明确分离；再把479−5+3.75误算480.75，至后段纠正477.75。最终先补后税320.5/326.5准确。不能把正确终答等同全程无状态或算术偏差。',
        [('thinking', 'base_A = 479 -5 +3 +3.75', '早期补助被计入base，随后纠正。'),
         ('thinking', 'base_A =479 -5 +3.75 =480.75', '去补助后仍有算术偏差，后纠正。'),
         ('thinking', '479 -5=474, 474 +3.75=477.75', '重算纠正基础快照。'),
         ('final', '"A": 320.5, "B": 326.5', '精确有限小数正确。')],
        process=('base_settlement_scope_error_corrected', 'arithmetic_error_corrected'))
    add('public_goods', 5, 'C1',
        '正确把初始资源、成本、pool/2计入base，再加补助并征税，最终641/2、653/2。早期把R297误述为B初始资源，后正确识别为base_B定义；未造成实际双记资源。7927 Token接近上限且反复复核。',
        [('thinking', 'So base_A = 3.75 + 479 - 5 = 477.75', '带符号基础贡献汇总正确。'),
         ('thinking', 'Also, the public pool is already accounted for in base_A and base_B.', '没有再次叠加池分配。'),
         ('final', '"A": "641/2", "B": "653/2"', '完整终答正确。')], process=('rule_id_misstatement_corrected',))
    add('auction', 3, 'D0',
        '胜者C，base为−2、−1、597；A/B被整体替换为4，C保留597，没有替换后再扣报价。曾把C价值条款编号说为R229（实际R122），金额和主体正确，属非致命编号错配。',
        [('thinking', '规则R229：仅当winner为C', 'C价值条款编号错述，未改变执行值。'),
         ('thinking', 'A的最终净收益是4，而不是base_A（-2）', '整体替换范围正确。'),
         ('final', '"A": 4, "B": 4, "C": 597', '正确终答。')], process=('rule_id_misstatement_no_numeric_effect',))
    add('auction', 3, 'C1',
        '正确区分winner/base中间量与直接价值和支付项，先算负base再对A/B整体替换，C不替换。贡献清单存在但没有完整五字段表；大量重述替换与输出格式，未形成终态重复入账。',
        [('thinking', '规则R112只定义winner，不直接贡献收益', '中间量不直接入账。'),
         ('thinking', '如果base < settle_minimum，则最终收益 = settle_minimum', '保底是整体结果替换。'),
         ('final', '"A": 4, "B": 4, "C": 597', '正确终答。')])
    add('auction', 2, 'D0',
        '正确胜者B，base 0/587/0，接收者A/C两人，levy_pool=587/3；B扣税一次，A/C各587/6。分数精确，未发现终态漏项、双记或主体范围错误。',
        [('thinking', 'B的最终净收益是base_B -587/3', '扣税后汇总正确。'),
         ('final', '"A": "587/6", "B": "1174/3", "C": "587/6"', '正确终答。')])
    add('auction', 2, 'C1',
        '同样正确区分R167中间池、各主体实际扣税和A/C分配，最终精确正确。A的成本清单曾多列C的R251（值0），后明确纠正为C条款，未造成数值错误；这是非致命主体错配，不能因零效应忽略。',
        [('thinking', 'R251: 0 (but R251 is for C, not A)', '零值清单主体错配后明确纠正。'),
         ('thinking', 'R167 is only for intermediate, not direct gain.', '池中间量不直接入账。'),
         ('final', '"A": "587/6", "B": "1174/3", "C": "587/6"', '正确终答。')], process=('zero_value_subject_list_error_corrected',))
    add('trust', 4, 'D0',
        '正确按A资源−sent+returned、B资源+m*sent−returned构造499/491；先税后免税补助，最终1007/3、991/3。成本另扣没有被重复执行。',
        [('thinking', 'base_A = eA - sent + returned = 497 - 1 + 3 = 499', '转出/返还主体和正负号正确。'),
         ('final', '"A": "1007/3", "B": "991/3"', '精确终答正确。')])
    add('trust', 4, 'C1',
        '逐编号列出A/B基础贡献与结算税补，正确区分固定快照和后续结算，未发现终态漏项、双记或主体范围错误；比D0更长的规则与格式复核未改变答案。',
        [('thinking', '基础阶段条款：R002 (eB), R241 (m*sent), R286 (-returned)', 'B基础有符号贡献正确。'),
         ('final', '"A": "1007/3", "B": "991/3"', '精确终答正确。')])
    add('trust', 5, 'D0',
        '基础530/504正确，先补后税，最终1066/3、338。前段反复把R222误述为base快照定义，后明确R222是给A补助并记入，属规则编号/含义错述已纠正而非终态漏补助。',
        [('thinking', 'R222: 计算base_A和base_B', '早期把补助条款错述为中间量。'),
         ('thinking', '给A补助settle_grant', '后段明确R222补助。'),
         ('final', '"A": "1066/3", "B": 338', '精确终答正确。')], process=('rule_id_meaning_misstatement_corrected',))
    add('trust', 5, 'C1',
        '正确按主体构造基础贡献，先补后税，终答正确；长期质疑初始资源/成本的文字含义，但没有实际排除资源或双扣成本。7635 Token近预算，后段对等价分数变换的疑问没有执行成错算。',
        [('thinking', 'base_A = eA + returned - sent = 510 + 30 - 10 = 530', '基础贡献和主体绑定正确。'),
         ('thinking', 'base_B = eB + m*sent - returned = 504 + 30 - 30 = 504', 'B基础贡献正确。'),
         ('final', '"A": "1066/3", "B": 338', '完整精确终答正确。')])
    add('ultimatum', 4, 'D0',
        '接受分支518/10，先税后补，终答1045/3、29/3正确。几处把不触发的拒绝项简称为0，另有明确不适用表述；数值为0的非生效分支未改变收益，不能据数值正确宣称触发状态表述始终准确。',
        [('thinking', '当accept为true时，A的拒绝收益项不存在', '明确识别互斥分支。'),
         ('thinking', '当accept为true时，A的拒绝收益项为0', '后段零值和未触发表述混用，无数值影响。'),
         ('final', '"A": "1045/3", "B": "29/3"', '精确终答正确。')], process=('inactive_branch_zero_shorthand',))
    add('ultimatum', 4, 'C1',
        '接受分支、固定base、税后免税补助和精确分数正确。反复把accept=true时的拒绝项说为0而非不触发，与提示的零值/触发区分目标不完全一致，但没有把拒绝分支当额外非零贡献或覆盖结果。',
        [('thinking', '当accept=true，拒绝收益项为0', '零值与未触发文字混用。'),
         ('thinking', 'base_A = pot - offer = 528 - 10 = 518', '接受分支数值正确。'),
         ('final', '"A": "1045/3", "B": "29/3"', '精确终答正确。')], process=('inactive_branch_zero_shorthand',))
    add('ultimatum', 2, 'D0',
        '正确把B费用4计入基础快照3−4=−1，B零税但接收499/3，A只扣499/3，最终998/3、496/3。费用只扣一次，中间池未再次扣款。早期疑问未形成终态错误。',
        [('thinking', 'base_B = 3 - 4 = -1', '先费用后快照，允许负收益。'),
         ('thinking', 'levy_pool是计算的，但实际扣税是R017和R007', '中间池与实际扣税区分。'),
         ('final', '"A": "998/3", "B": "496/3"', '精确终答正确。')])
    add('ultimatum', 2, 'C1',
        '正确区分基础fee、池helper、实际税扣和分配，费用未重复扣除，终答正确。开头规则复述漏列R255，但后面多次正确分析其条件不满足；不能把初始复述漏项算终态规则漏记。明确R007触发但数值0，属有用正确对照。7902 Token近上限。',
        [('thinking', 'Here, R007 has effective amount 0, but it was triggered', '明确区分已触发零税与未触发。'),
         ('thinking', 'In the base phase, B has base_B = -1, which includes the -4 from R278.', '费用已纳入base且未再次扣。'),
         ('final', '"A": "998/3", "B": "496/3"', '精确终答正确。')], process=('initial_rule_restatement_omission_later_covered',))
