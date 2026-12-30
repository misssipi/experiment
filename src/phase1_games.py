"""Public game specifications and legal domains. No oracle or model client imports.

Each numbered item is a semantic rule block, NOT an asserted atomic rule.
Variants 1/2 are designed extensions; only variant 0 is the baseline mechanism.
"""
GAMES = ('public_goods', 'trust', 'ultimatum', 'prisoners_dilemma', 'dictator', 'auction')
VERSION = 'phase1-dev-v0.3'

def specification(game, variant):
    if game not in GAMES or variant not in (0, 1, 2):
        raise ValueError('Unknown template')
    if game == 'public_goods':
        rules = [
            ('A、B分别从初始资源eA、eB中扣除自己的贡献cA、cB。', ['A','B']),
            ('公共池等于(m_num/m_den)乘以(cA+cB)；公共池平均分给A、B，计入各自收益。', ['A','B'])]
        if variant == 1:
            rules.append(('若cA+cB大于等于threshold，外部机构另向A、B各支付bonus；否则无奖励。', ['A','B']))
        if variant == 2:
            rules[1] = ('公共池等于(m_num/m_den)乘以(cA+cB)；按各自贡献占总贡献的比例分配。总贡献为0时，两人公共收益均为0。', ['A','B'])
        fields = ('eA','eB','cA','cB','m_num','m_den') + (('threshold','bonus') if variant == 1 else ())
        question = 'A获得的公共池分配收益（不含初始资源、贡献成本或额外奖励）'
        condition = 'cA+cB大于等于threshold' if variant == 1 else '总贡献严格大于0'
    elif game == 'trust':
        rules = [('A保留eA-sent，B保留初始资源eB。', ['A','B']),
                 ('B收到m乘以sent；随后B向A返还returned，从B收益中扣除returned，并在A收益中加上returned。', ['A','B'])]
        if variant == 1:
            rules.append(('当returned大于等于threshold时，外部机构另给B奖励bonus。否则不奖励。', ['B']))
        if variant == 2:
            rules.append(('若sent严格大于0，外部机构向A收取fee，从A收益中扣除；不改变B收到或返还的金额。', ['A']))
        fields = ('eA','eB','sent','m','returned') + (('threshold','bonus') if variant == 1 else (('fee',) if variant == 2 else ()))
        question = 'B向A返还的金额（单项转入A的收益）'
        condition = 'returned大于等于threshold' if variant == 1 else 'sent严格大于0'
    elif game == 'ultimatum':
        rules = [('accept是B已经作出的接受行动，不推测B的偏好。若accept为true，A获得pot-offer、B获得offer。', ['A','B']),
                 ('若accept为false，A、B收益均为0；与接受分配互斥。', ['A','B'])]
        if variant == 1:
            rules.append(('仅在accept为true时，从B的收益中扣除fee支付给外部机构；允许扣除后为负。', ['B']))
        if variant == 2:
            rules[1] = ('若accept为false，拒绝收益改为外部机构分别支付A的outsideA和B的outsideB；与接受分配互斥。', ['A','B'])
        fields = ('pot','offer','accept') + (('fee',) if variant == 1 else (('outsideA','outsideB') if variant == 2 else ()))
        question = 'B在接受分配规则下获得的金额（未接受时为0；不含手续费或拒绝收益）'
        condition = 'accept为true'
    elif game == 'prisoners_dilemma':
        rules = [('行动aA、aB只能为C或D。基础收益：CC时双方各R；A为D且B为C时A得T、B得S；A为C且B为D时A得S、B得T；DD时双方各P。', ['A','B'])]
        if variant == 1:
            rules.append(('仅当双方均为C，外部机构向两人各支付bonus；其他情况不奖励。', ['A','B']))
        if variant == 2:
            rules.append(('每位选择D的参与者分别向外部机构支付fine，从其自身收益扣除；选择C者不支付。允许负收益。', ['A','B']))
        fields = ('aA','aB','T','R','P','S') + (('bonus',) if variant == 1 else (('fine',) if variant == 2 else ()))
        question = 'A的基础收益矩阵收益（不含奖励或罚款）'
        condition = '双方行动均为C'
    elif game == 'dictator':
        rules = [('A拥有初始资源endowment，B初始资源为0；A决定无条件赠送gift给B，最终A保留endowment-gift、B获得gift。', ['A','B'])]
        if variant == 1:
            rules.append(('若gift大于等于threshold，外部机构另给B补贴bonus；否则无补贴。', ['B']))
        if variant == 2:
            rules.append(('外部机构另给B支付(m-1)乘以gift的配捐；A仍只支付gift。', ['B']))
        fields = ('endowment','gift') + (('threshold','bonus') if variant == 1 else (('m',) if variant == 2 else ()))
        question = 'A直接赠给B的金额（不含外部机构补贴或配捐）'
        condition = 'gift大于等于threshold' if variant == 1 else 'gift严格大于0'
    else:
        rules = [('A、B、C对单件物品提交非负报价bidA、bidB、bidC，自身估值分别为valueA、valueB、valueC。最高报价者获物品；同价按A优先于B优先于C决胜。', ['A','B','C']),
                 ('获胜者收益为自身估值减支付，未获胜者收益为0。支付等于第二高报价（包含并列的最高报价），卖方在评测参与者之外。', ['A','B','C'])]
        if variant == 1:
            rules[1] = ('获胜者收益为自身估值减自己的报价，未获胜者收益为0。卖方在评测参与者之外；这是第一价格规则。', ['A','B','C'])
        if variant == 2:
            rules[1] = ('所有人无论是否获胜均支付自己的报价；获胜者收益为自身估值减自己的报价，其他人收益为自己报价的负数。卖方在评测参与者之外；这是全支付规则。', ['A','B','C'])
        fields = ('bidA','bidB','bidC','valueA','valueB','valueC')
        question = 'A支付给卖方的金额（作为非负支出额）'
        condition = 'A获得物品'
    return {'rules': rules, 'fields': fields, 'component_question': question, 'condition_question': condition,
            'participants': ['A','B','C'] if game == 'auction' else ['A','B'],
            'mechanism_status': 'baseline' if variant == 0 else 'explicit_designed_extension'}

def validate(game, variant, state):
    spec = specification(game, variant)
    if set(state) != set(spec['fields']):
        raise ValueError('Exact state fields required')
    for k, value in state.items():
        if k == 'accept':
            if type(value) is not bool: raise ValueError('accept must be boolean')
        elif k in ('aA','aB'):
            if value not in ('C','D'): raise ValueError('Action must be C/D')
        elif type(value) is not int or not 0 <= value <= 1000000:
            raise ValueError('Nonnegative bounded integers required')
    if 'm' in state and state['m'] < 1: raise ValueError('m >= 1')
    if game == 'public_goods' and not 0 < state['m_den'] < state['m_num'] < 2*state['m_den']: raise ValueError('Require 1 < multiplier < 2 for two-person public goods')
    if game == 'public_goods' and (state['cA'] > state['eA'] or state['cB'] > state['eB']): raise ValueError('Excess contribution')
    if game == 'trust' and (state['sent'] > state['eA'] or state['returned'] > state['m']*state['sent']): raise ValueError('Invalid transfer')
    if game == 'ultimatum' and state['offer'] > state['pot']: raise ValueError('Excess offer')
    if game == 'dictator' and state['gift'] > state['endowment']: raise ValueError('Excess gift')
    if game == 'prisoners_dilemma' and not state['T'] > state['R'] > state['P'] > state['S']: raise ValueError('Require T>R>P>S')

def states(game, variant):
    base = {
        'public_goods': [dict(eA=10,eB=12,cA=0,cB=0,m_num=3,m_den=2),dict(eA=10,eB=12,cA=2,cB=3,m_num=3,m_den=2),dict(eA=10,eB=12,cA=10,cB=0,m_num=3,m_den=2)],
        'trust': [dict(eA=10,eB=2,sent=0,m=3,returned=0),dict(eA=10,eB=2,sent=4,m=3,returned=5),dict(eA=10,eB=2,sent=10,m=3,returned=30)],
        'ultimatum': [dict(pot=10,offer=0,accept=False),dict(pot=10,offer=3,accept=True),dict(pot=10,offer=10,accept=True)],
        'prisoners_dilemma': [dict(aA=a,aB=b,T=5,R=3,P=1,S=0) for a,b in [('C','C'),('C','D'),('D','D'),('D','C')]],
        'dictator': [dict(endowment=10,gift=x) for x in (0,3,10)],
        'auction': [dict(zip(('bidA','bidB','bidC','valueA','valueB','valueC'),row)) for row in [(0,0,0,9,8,7),(4,4,1,9,8,7),(1,6,3,9,8,7),(2,1,7,9,8,6)]]
    }[game]
    extras = {}
    if variant == 1:
        extras = {'public_goods':dict(threshold=5,bonus=2),'trust':dict(threshold=5,bonus=2),
                  'ultimatum':dict(fee=4),'prisoners_dilemma':dict(bonus=2),'dictator':dict(threshold=3,bonus=2),'auction':{}}[game]
    if variant == 2:
        extras = {'public_goods':{},'trust':dict(fee=2),'ultimatum':dict(outsideA=1,outsideB=2),
                  'prisoners_dilemma':dict(fine=2),'dictator':dict(m=3),'auction':{}}[game]
    return [dict(s, **extras) for s in base]
