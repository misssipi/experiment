"""OFFLINE benchmark definitions and annotations, not an inference module.

One payoff atom = one named economic ledger item for one recipient, with a
possibly conditional amount. Helper rules have one derived output, no recipient.
These hand-authored annotations never enter model requests.
"""
import ast
import operator
from fractions import Fraction as F
from src.phase1_games import GAMES, specification as old_spec, validate as old_validate
from scripts.phase1_oracle import reference as old_reference, ledger as old_ledger

VERSION='phase1-dev-v0.4'

def rule(role,text,formula,target=None,condition='True',kind='additive'):
    return dict(role=role,text=text,formula=formula,target=target,condition=condition,kind=kind)

def template(game,variant):
    rules=[];spec=old_spec(game,variant)
    if game=='public_goods':
        for who in ('A','B'):
            rules += [rule('initial_'+who,f'{who}的初始资源项计为e{who}，贡献成本另按成本规则扣除。','e'+who,who),
                      rule('cost_'+who,f'从{who}的收益中扣除其贡献c{who}；此成本项始终适用，包括贡献为0时。','-c'+who,who,kind='subtractive')]
        rules += [rule('pool','只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。','m_num*(cA+cB)/m_den',kind='intermediate')]
        for who in ('A','B'):
            expr='pool/2' if variant!=2 else f'pool*c{who}/(cA+cB) if cA+cB>0 else 0'
            text=f'{who}获得公共池的一半，作为公共分配收益项。' if variant!=2 else f'{who}获得pool乘以c{who}/(cA+cB)的公共分配项；总贡献为0时该项为0。此规则仍适用。'
            rules.append(rule('share_'+who,text,expr,who,kind='redistribution'))
            if variant==1:
                rules.append(rule('bonus_'+who,f'仅当总贡献cA+cB不少于threshold且{who}自己的贡献c{who}严格大于0，外部机构给{who}额外奖励bonus；不满足时本奖励规则不触发。','bonus',who,f'cA+cB>=threshold and c{who}>0',kind='conditional_additive'))
        condition='cA+cB>=threshold and c{target}>0' if variant==1 else 'cA+cB>0'
        statement='总贡献不少于threshold且目标参与者自己的贡献严格大于0' if variant==1 else '总贡献严格大于0'
    elif game=='trust':
        rules=[rule('initial_A','A的初始资源项为eA，转出成本另扣。','eA','A'),
               rule('sent_A','从A收益中扣除已转出的sent，包括sent为0时。','-sent','A',kind='transfer'),
               rule('initial_B','B的初始资源项为eB。','eB','B'),
               rule('received_B','B获得m*sent的转入收益项，包括sent为0时。','m*sent','B',kind='multiplicative_transfer'),
               rule('returned_B','从B收益中扣除其已返还的returned，包括returned为0时。','-returned','B',kind='transfer'),
               rule('returned_A','A获得B返还的returned，包括returned为0时。','returned','A',kind='transfer')]
        if variant==1: rules.append(rule('bonus_B','仅当returned不少于threshold且sent严格大于0，外部机构另给B奖励bonus；不满足时此奖励规则不触发。','bonus','B','returned>=threshold and sent>0','conditional_additive'))
        if variant==2: rules.append(rule('fee_A','仅当sent严格大于0，A向外部机构支付fee，从A收益中扣除；B金额不受影响。','-fee','A','sent>0','subtractive'))
        condition='returned>=threshold and sent>0' if variant==1 else 'sent>0'
        statement='returned不少于threshold且sent严格大于0' if variant==1 else 'sent严格大于0'
    elif game=='ultimatum':
        rules=[rule('accepted_A','accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。','pot-offer','A','accept','mutual_exclusion'),
               rule('accepted_B','仅当accept为true，B的接受分配项为offer。若后述保底替代规则生效，本条不再作为最终生效项，不与保底项叠加。' if variant==2 else '仅当accept为true，B获得offer的接受分配收益项。','offer','B','accept and offer>=minimum' if variant==2 else 'accept','mutual_exclusion'),
               rule('rejected_A','仅当accept为false，A的拒绝收益项为outsideA，由外部机构支付。' if variant==2 else '仅当accept为false，A的拒绝收益项为0；与A的接受收益互斥。','outsideA' if variant==2 else '0','A','not accept','mutual_exclusion'),
               rule('rejected_B','仅当accept为false，B的拒绝收益项为outsideB，由外部机构支付。' if variant==2 else '仅当accept为false，B的拒绝收益项为0；与B的接受收益互斥。','outsideB' if variant==2 else '0','B','not accept','mutual_exclusion')]
        if variant==1: rules.append(rule('fee_B','仅当accept为true，从B收益中另扣fee支付给外部机构；允许净收益为负。','-fee','B','accept','subtractive'))
        if variant==2: rules.append(rule('minimum_B','仅当accept为true且offer小于minimum，B的接受分配项由minimum替代offer；本条覆盖普通B接受分配项，不是再加minimum。外部机构承担补足差额，A仍保留pot-offer。','minimum','B','accept and offer<minimum','override'))
        condition='accept and offer<minimum' if variant==2 else 'accept'
        statement='accept为true且offer小于minimum（B的保底替代条件）' if variant==2 else 'accept为true'
        if variant==2:spec=dict(spec,fields=spec['fields']+('minimum',),component_question='B接受分配最终生效项的金额（含保底替代；拒绝时为0，不计拒绝收益）')
    elif game=='prisoners_dilemma':
        for a,b,keyA,keyB in [('C','C','R','R'),('C','D','S','T'),('D','C','T','S'),('D','D','P','P')]:
            for who,key in [('A',keyA),('B',keyB)]:
                rules.append(rule(f'base_{a}{b}_{who}',f'仅当aA={a}且aB={b}，{who}的基础矩阵收益项为{key}；其余行动组合下本条不触发。',key,who,f'aA=="{a}" and aB=="{b}"','mutual_exclusion'))
        for who in ('A','B'):
            if variant==1:rules.append(rule('bonus_'+who,f'仅当aA=C且aB=C，外部机构另给{who}合作奖励bonus。','bonus',who,'aA=="C" and aB=="C"','conditional_additive'))
            if variant==2:rules.append(rule('fine_'+who,f'仅当a{who}=D，从{who}收益中另扣fine支付给外部机构，允许负净收益。','-fine',who,f'a{who}=="D"','subtractive'))
        condition='a{target}=="D"' if variant==2 else 'aA=="C" and aB=="C"'
        statement='目标参与者选择D' if variant==2 else '双方行动均为C'
    elif game=='dictator':
        rules=[rule('initial_A','A的初始资源项为endowment；B初始资源为0且不额外记收益项，赠送成本另扣。','endowment','A'),
               rule('gift_A','A无条件赠给B金额gift，从A收益中扣除gift，包括gift为0时。','-gift','A',kind='transfer'),
               rule('gift_B','B无条件收到A赠送的gift，包括gift为0时，不需要B接受。','gift','B',kind='transfer')]
        if variant==1:rules.append(rule('subsidy_B','仅当gift不少于threshold，外部机构另给B补贴bonus。','bonus','B','gift>=threshold','conditional_additive'))
        if variant==2:rules.append(rule('match_B','外部机构给B另付(m-1)*gift的配捐项，A赠送成本不变；包括gift为0时。','(m-1)*gift','B',kind='multiplicative_transfer'))
        condition='gift>=threshold' if variant==1 else 'gift>0'
        statement='gift不少于threshold' if variant==1 else 'gift严格大于0'
    else:
        rules=[rule('winner','中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。','winner_id(bidA,bidB,bidC)',kind='intermediate')]
        if variant==0:rules.append(rule('price','中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。','bidA+bidB+bidC-max(bidA,bidB,bidC)-min(bidA,bidB,bidC)',kind='intermediate'))
        for who in ('A','B','C'):
            rules.append(rule('value_'+who,f'仅当winner为{who}，{who}的物品价值收益项记为自身估值value{who}；未胜出时本条不触发。','value'+who,who,f'winner=="{who}"','conditional_additive'))
            amount='price' if variant==0 else 'bid'+who
            text=f'仅当winner为{who}，从{who}收益中扣除'+('price作为第二价格支付。' if variant==0 else f'bid{who}作为第一价格支付。')
            if variant==2:text=f'无论是否胜出，从{who}收益中扣除自己的bid{who}作为全支付拍卖的支付项，包括报价为0时。'
            rules.append(rule('payment_'+who,text,'-'+amount,who,'True' if variant==2 else f'winner=="{who}"','subtractive'))
        condition='winner=="{target}"';statement='目标参与者获得物品（按报价及平局优先级判断）'
    return dict(game=game,variant=variant,template_id=f'{game}-v{variant}',rules=rules,fields=spec['fields'],
                participants=spec['participants'],component_question=spec['component_question'],condition=condition,statement=statement,
                mechanism_status=spec['mechanism_status'])

def states(game,variant):
    if game=='public_goods':
        rows=[dict(eA=10,eB=12,cA=a,cB=b,m_num=3,m_den=2) for a,b in [(0,0),(2,2),(2,3),(3,3),(0,5),(5,0)]]
        if variant==1:rows=[dict(s,threshold=5,bonus=2) for s in rows]
    elif game=='trust':
        pairs=[(0,0),(4,4),(4,5),(4,6),(1,3),(10,30)]
        if variant==1:pairs=[(0,0),(4,4),(4,5),(4,6),(0,0),(1,0)]
        rows=[dict(eA=10,eB=2,sent=a,m=3,returned=b) for a,b in pairs]
        if variant==1:rows=[dict(s,threshold=5 if i<4 else 0,bonus=2) for i,s in enumerate(rows)]
        if variant==2:rows=[dict(s,fee=2) for s in rows]
    elif game=='ultimatum':
        rows=[dict(pot=10,offer=o,accept=a) for o,a in [(0,False),(0,True),(3,True),(3,False),(10,True),(10,False)]]
        if variant==1:rows=[dict(s,fee=4) for s in rows]
        if variant==2:rows=[dict(s,outsideA=1,outsideB=2,minimum=4) for s in rows]
    elif game=='prisoners_dilemma':
        rows=[dict(aA=a,aB=b,T=5,R=3,P=1,S=0) for a,b in [('C','C'),('C','D'),('D','C'),('D','D')]]
        rows += [dict(aA='C',aB='C',T=13,R=8,P=3,S=1),dict(aA='D',aB='D',T=13,R=8,P=3,S=1)]
        if variant==1:rows=[dict(s,bonus=2) for s in rows]
        if variant==2:rows=[dict(s,fine=2) for s in rows]
    elif game=='dictator':
        rows=[dict(endowment=10,gift=x) for x in (0,2,3,4,10,1)]
        if variant==1:rows=[dict(s,threshold=3,bonus=2) for s in rows]
        if variant==2:rows=[dict(s,m=3) for s in rows]
    else:
        rows=[dict(bidA=a,bidB=b,bidC=c,valueA=9,valueB=8,valueC=6) for a,b,c in [(0,0,0),(4,4,1),(1,6,3),(2,1,7),(7,4,7),(1,0,0)]]
    return rows

def validate(game,variant,s):
    base=dict(s)
    if game=='ultimatum' and variant==2:
        x=base.pop('minimum',None)
        if type(x)is not int or not 0<=x<=s['pot']:raise ValueError('Invalid acceptance minimum')
    old_validate(game,variant,base)

def reference(game,variant,s):
    validate(game,variant,s);base={k:v for k,v in s.items() if k!='minimum'}
    result=old_reference(game,variant,base)
    if game=='public_goods' and variant==1 and s['cA']+s['cB']>=s['threshold']:
        for who in ('A','B'):
            if s['c'+who]==0:result['payoffs'][who]-=s['bonus']
    if game=='trust' and variant==1 and s['returned']>=s['threshold'] and s['sent']==0:result['payoffs']['B']-=s['bonus']
    if game=='ultimatum' and variant==2 and s['accept']:
        result['payoffs']['B']=F(max(s['offer'],s['minimum']));result['component']=result['payoffs']['B']
    return result

def ledger(game,variant,s):
    validate(game,variant,s);base={k:v for k,v in s.items() if k!='minimum'}
    accounts,events=old_ledger(game,variant,base)
    def change(who,amount,label):
        accounts[who]+=F(amount);events.append(dict(participant=who,amount=str(amount),source=label))
    if game=='public_goods' and variant==1:
        for who in ('A','B'):
            if s['c'+who]==0 and not s['cA']+s['cB']<s['threshold']:change(who,-s['bonus'],'remove_ineligible_bonus')
    if game=='trust' and variant==1 and not s['returned']<s['threshold'] and not s['sent']:change('B',-s['bonus'],'remove_no_transfer_bonus')
    if game=='ultimatum' and variant==2 and s['accept'] and s['minimum']>s['offer']:change('B',s['minimum']-s['offer'],'external_minimum_topup')
    return accounts,events

def calculate(expression,values):
    """Restricted offline annotation checker. Does not execute generated model code."""
    def walk(n):
        if isinstance(n,ast.Constant):return F(n.value) if type(n.value)is int else n.value
        if isinstance(n,ast.Name):return values[n.id]
        if isinstance(n,ast.BinOp):return {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}[type(n.op)](walk(n.left),walk(n.right))
        if isinstance(n,ast.UnaryOp):return (not walk(n.operand)) if isinstance(n.op,ast.Not) else -walk(n.operand)
        if isinstance(n,ast.BoolOp):
            return all(walk(v) for v in n.values) if isinstance(n.op,ast.And) else any(walk(v) for v in n.values)
        if isinstance(n,ast.Compare):
            a=walk(n.left)
            for op,right in zip(n.ops,n.comparators):
                b=walk(right)
                if not {ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Gt:operator.gt,ast.GtE:operator.ge,ast.Lt:operator.lt,ast.LtE:operator.le}[type(op)](a,b):return False
                a=b
            return True
        if isinstance(n,ast.IfExp):return walk(n.body if walk(n.test) else n.orelse)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
            args=[walk(v) for v in n.args]
            if n.func.id=='max':return max(args)
            if n.func.id=='min':return min(args)
            if n.func.id=='winner_id':return ('A','B','C')[max(range(3),key=lambda i:(args[i],-i))]
        raise ValueError('Unsupported offline annotation node')
    return walk(ast.parse(expression,mode='eval').body)

def annotate(t,s,target):
    env={k:F(v) if type(v)is int else v for k,v in s.items()};active=[];sums={who:F(0) for who in t['participants']}
    for r in t['rules']:
        enabled=bool(calculate(r['condition'],env));value=calculate(r['formula'],env) if enabled else F(0)
        env[r['role']]=value
        if r['target'] is not None:
            sums[r['target']]+=value
            if enabled and r['target']==target:active.append(r['role'])
    condition=bool(calculate(t['condition'].format(target=target),env))
    return active,condition,sums
