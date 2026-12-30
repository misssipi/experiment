"""Deterministic, task-specific Chinese rendering of existing verified claims.

No source claims, answers, features, or retrieval results are edited here.
Unsupported expression forms raise, so the builder can retain V1 for review.
"""
import ast
import re
from fractions import Fraction

VERSION = 'fewshot-reasoning-render-v2.0'

class Simplify(ast.NodeTransformer):
    def visit_IfExp(self, node):
        node = self.generic_visit(node)
        if isinstance(node.test, ast.Constant) and type(node.test.value) is bool:
            return node.body if node.test.value else node.orelse
        return node

    def visit_BinOp(self, node):
        node = self.generic_visit(node)
        if isinstance(node.op, ast.Add) and isinstance(node.right, ast.UnaryOp) and isinstance(node.right.op, ast.USub):
            return ast.copy_location(ast.BinOp(node.left, ast.Sub(), node.right.operand), node)
        return node

def simplified_expression(expression):
    return ast.unparse(ast.fix_missing_locations(Simplify().visit(ast.parse(expression, mode='eval'))))

def names(expression):
    return {n.id for n in ast.walk(ast.parse(expression, mode='eval')) if isinstance(n, ast.Name)}

def readable(node):
    if isinstance(node, str): node = ast.parse(node, mode='eval').body
    if isinstance(node, ast.Name): return node.id
    if isinstance(node, ast.Constant):
        if type(node.value) is bool: return '真' if node.value else '假'
        return str(node.value)
    if isinstance(node, ast.UnaryOp):
        return ('不满足' if isinstance(node.op, ast.Not) else '−')+'('+readable(node.operand)+')'
    if isinstance(node, ast.BinOp):
        op = {ast.Add: '+', ast.Sub: '−', ast.Mult: '×', ast.Div: '÷'}[type(node.op)]
        return '('+readable(node.left)+' '+op+' '+readable(node.right)+')'
    if isinstance(node, ast.Compare):
        a = readable(node.left); parts = []
        for op, b in zip(node.ops, node.comparators):
            word = {ast.Eq: '等于', ast.NotEq: '不等于', ast.Lt: '小于', ast.LtE: '不大于', ast.Gt: '大于', ast.GtE: '不少于'}[type(op)]
            parts.append(a+word+readable(b)); a = readable(b)
        return '且'.join(parts)
    if isinstance(node, ast.BoolOp): return ('且' if isinstance(node.op, ast.And) else '或').join(readable(v) for v in node.values)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ('min', 'max'):
        return '与'.join(readable(a) for a in node.args)+('的较小值' if node.func.id == 'min' else '的较大值')
    raise ValueError('Unsupported transparent expression: '+ast.dump(node))

def binding_text(c, condition_only=False):
    needed = names(c['condition']) if condition_only else set(c['bindings'])
    return '，'.join(k+'='+v for k, v in c['bindings'].items() if k in needed)

def caption(c):
    r = c['role']; p = c['subject']
    if r.startswith('initial_'): return p+'的初始资源项'
    if r.startswith('cost_'): return p+'的贡献成本项'
    if r.startswith('share_'): return p+'的公共池分配项'
    if r == 'sent_A': return 'A转出sent的成本项'
    if r == 'received_B': return 'B收到倍率转入的收益项'
    if r == 'returned_A': return 'A收到B返还的收益项'
    if r == 'returned_B': return 'B向A返还的扣款项'
    if r == 'fee_A': return 'A支付给外部机构的费用项'
    if r == 'accepted_A': return 'A的接受分配项'
    if r == 'accepted_B': return 'B的普通接受分配项'
    if r.startswith('rejected_'): return p+'的拒绝分支收益项'
    if r == 'minimum_B': return 'B的保底替代项'
    if r.startswith('base_') and p is not None: return p+'在'+r.split('_')[1]+'行动组合下的矩阵收益项'
    if r.startswith('fine_'): return p+'向外部机构支付的背叛罚款项'
    if r == 'gift_A': return 'A赠送gift的扣款项'
    if r == 'gift_B': return 'B收到gift的收益项'
    if r == 'match_B': return '外部机构给B的额外配捐项'
    if r.startswith('value_'): return p+'获得物品的自身估值项'
    if r.startswith('payment_'): return p+'的拍卖支付项'
    if r == 'settle_debit_A': return 'A结算转给B的扣款项'
    if r == 'settle_credit_B': return 'B收到A结算转移的收益项'
    raise ValueError('Unsupported semantic caption: '+r)

def condition_text(c):
    if c['condition'] == 'True': return '无条件适用'
    cond = c['condition']
    if cond == 'accept': description = 'B已接受（accept=true）'
    elif cond == 'not accept': description = 'B拒绝（accept=false）'
    else: description = readable(cond)
    b = binding_text(c, True)
    return (b+'；' if b else '')+description+('，条件成立' if c['active'] else '，条件不成立')

def numeric_sum(items):
    if not items: return '0'
    result = items[0]['value']
    for c in items[1:]:
        value = Fraction(c['value'])
        result += (' − '+str(-value)) if value < 0 else (' + '+str(value))
    return result

def render(example):
    q = example['question']; claims = example['verification']['claims']; task = example['task_type']
    state = q['game_state']; byrole = {c['role']: c for c in claims}; steps = []
    def add(text, cs=(), kind='rule'):
        steps.append({'text': text, 'rule_ids': [c['rule_id'] for c in cs], 'kind': kind,
                      'reference_roles': [c['role'] for c in cs]})
    direct = [c for c in claims if c['subject'] is not None]
    if task == 'identification':
        who = re.search(r'目标参与者为([ABC])', q['question']).group(1)
        requested = [c for c in direct if c['subject'] == who]
        add('目标参与者是'+who+'；本题只筛选直接计入'+who+'最终收益的生效编号规则，不计算各主体总收益。', kind='scope')
    elif task == 'single':
        rid = re.search(r'编号规则(R\d+)', q['question']).group(1)
        requested = [next(c for c in claims if c['rule_id'] == rid)]
        add('只求'+rid+'：'+caption(requested[0])+'，金额记入'+requested[0]['subject']+'；不求最终总收益。', requested, 'scope')
    elif task == 'combined':
        requested = direct
        add('按题面列明的直接收益项分主体记账；中间量用于判断或计算，不再单独加进总收益。', kind='scope')
    else: raise ValueError('Unsupported task')
    # T1 computes only dependencies needed to decide activation. T2/T3 also
    # compute active amounts; inactive amount dependencies are unnecessary.
    needed = set()
    for c in requested:
        needed |= names(c['condition'])
        if task != 'identification' and c['active']: needed |= names(c['expression'])
    for _ in claims:
        for role in list(needed):
            if role in byrole and byrole[role]['subject'] is None:
                c = byrole[role]; needed |= names(c['condition']) | names(c['expression'])
    helpers = [c for c in claims if c['subject'] is None and c['role'] in needed]
    for c in helpers:
        r = c['role']; b = binding_text(c)
        if r == 'winner':
            bids = {p: state['bid'+p] for p in q['participants']}; high = max(bids.values()); tied = [p for p in q['participants'] if bids[p] == high]
            chosen = min(tied, key=lambda p: ('A','B','C').index(p)); assert chosen == c['value']
            detail = '，'.join(p+'报价'+str(v) for p,v in bids.items())+'；最高报价为'+str(high)+'。'
            detail += ('最高价并列者为'+ '、'.join(tied)+'，按A优先于B优先于C的规则，胜者为'+chosen+'。') if len(tied)>1 else ('最高报价者为'+chosen+'，不存在最高价平局；若同价则按A优先于B优先于C决胜。')
            add(c['rule_id']+'只确定胜者：'+detail+'该编号不直接记收益；自身估值用于物品价值项，支付金额另按支付条款确定。', [c], 'helper')
        elif r == 'price':
            ordered = sorted((state['bid'+p] for p in q['participants']), reverse=True)
            assert str(ordered[1]) == c['value']
            add(c['rule_id']+'只确定第二价格：报价从高到低为'+ '、'.join(map(str,ordered))+'，保留并列报价，第二个数为'+c['value']+'。因此第二高报价包含并列最高报价，不等于“第二个不同报价”；这只是支付额中间量，不是任何人的自身估值或独立收益项。', [c], 'helper')
        elif r == 'pool':
            add(c['rule_id']+'只计算公共池：总贡献cA+cB='+str(state['cA']+state['cB'])+'，按倍率'+str(state['m_num'])+'/'+str(state['m_den'])+'，pool='+readable(c['expression'])+'='+c['value']+'。定义本身适用，所得金额可以为0，不直接计入任一主体。', [c], 'helper')
        elif c['kind'] == 'snapshot':
            expr = simplified_expression(c['expression'])
            add(c['rule_id']+'固定结算前快照'+r+'：只按该主体基础阶段条款计算'+expr+'；代入'+b+'，得'+r+'='+c['value']+'。它不是额外收益项；后续转移不反馈改写该快照。', [c], 'helper')
        elif r == 'transfer_amount':
            a = Fraction(c['bindings']['base_A']); threshold = Fraction(c['bindings']['settle_threshold'])
            if a >= threshold:
                amount = min(Fraction(c['bindings']['transfer_cap']), max(a,0)); assert amount == Fraction(c['value'])
                detail = 'base_A='+str(a)+'不少于settle_threshold='+str(threshold)+'，取上限transfer_cap='+c['bindings']['transfer_cap']+'与非负快照'+str(max(a,0))+'的较小值，得到'+c['value']
            else:
                detail = 'base_A='+str(a)+'小于settle_threshold='+str(threshold)+'，按内部金额分支取0'; assert Fraction(c['value']) == 0
            add(c['rule_id']+'仅定义转移金额：'+detail+'。这是中间量金额的分支；A扣款和B收款是否生效，要分别按它们的直接记账规则判断。', [c], 'helper')
        else: raise ValueError('Unsupported helper '+r)
    if task == 'identification':
        for c in requested:
            text = c['rule_id']+'是'+caption(c)+'，直接归属'+who+'；'+condition_text(c)+'。'
            if c['active']:
                text += '保留该编号。'
                if Fraction(c['value']) == 0: text += '当前金额虽为0，仍属于生效直接项，不能因零金额删除。'
            else:
                text += '排除该编号。'
                if c['role'] == 'accepted_B' and state.get('accept') and 'minimum_B' in byrole and byrole['minimum_B']['active']:
                    text += '普通接受项被'+byrole['minimum_B']['rule_id']+'的保底整体替代，不与保底叠加。'
            add(text, [c])
        hs = [c for c in claims if c['subject'] is None]
        if hs: add('中间量规则'+ '、'.join(c['rule_id'] for c in hs)+'只定义计算或判断所需量，不是'+who+'的直接收益项，全部排除。', hs, 'exclusion')
        other = [c for c in direct if c['subject'] != who]
        if other: add('规则'+ '、'.join(c['rule_id']+'（归属'+c['subject']+'）' for c in other)+'作用于其他主体，均排除。', other, 'exclusion')
        selected = [c['rule_id'] for c in requested if c['active']]
        assert set(selected) == set(example['answer'])
        add('因此选择：'+('、'.join(selected) if selected else '空集合')+'。', [c for c in requested if c['active']], 'answer')
    else:
        inactive_matrix = []
        for c in requested:
            if not c['active']:
                if c['role'].startswith('base_') and c['subject'] is not None and task == 'combined': inactive_matrix.append(c); continue
                text = c['rule_id']+'（'+caption(c)+'）：'+condition_text(c)+'，本项不生效，记0。'
                if c['role'] == 'accepted_B' and state.get('accept') and 'minimum_B' in byrole and byrole['minimum_B']['active']:
                    text += '由'+byrole['minimum_B']['rule_id']+'整体替代，不能把offer再加一次。'
                add(text, [c]); continue
            text = c['rule_id']+'（'+caption(c)+'，记入'+c['subject']+'）：'+condition_text(c)+'；'
            expr = ast.parse(c['expression'], mode='eval').body
            if isinstance(expr, ast.IfExp):
                assert c['role'].startswith('share_') and c['condition'] == 'True'
                total = state['cA']+state['cB']
                text += '总贡献为'+str(total)+'。规则仍然适用，'
                if total == 0:
                    text += '按金额内部的零总贡献分支取0，不作除零运算；这不表示分配规则未触发。'
                else:
                    text += '用公共池乘本人贡献占比，'+binding_text(c)+'；金额为'+readable(expr.body)+'='+c['value']+'。'
            else:
                b = '，'.join(k+'='+v for k,v in c['bindings'].items() if k in names(c['expression']))
                text += ('' if isinstance(expr, ast.Name) else b+'，' if b else '')+readable(simplified_expression(c['expression']))+'='+c['value']+'。'
            if c['role'] == 'minimum_B': text += '这是替代普通接受分配项，不是另外加minimum；补足来自外部机构，A仍按pot−offer记账。'
            if c['role'] == 'match_B': text += '配捐由外部机构另付给B，只与B收到的gift叠加，不增加A的赠送扣款。'
            if c['role'].startswith('payment_') and c['condition'] == 'True': text += '这是全支付条款，无论胜负都扣自己的报价，零报价也不使条款失效。'
            if c['role'].startswith('value_'): text += '这里是自身估值，不是出价或支付额。'
            add(text, [c])
        if inactive_matrix:
            add('当前行动aA='+state['aA']+'、aB='+state['aB']+'；其余矩阵分支'+ '、'.join(c['rule_id'] for c in inactive_matrix)+'与当前行动组合不符，不生效。每名主体只取匹配当前组合的矩阵项，罚款若生效则另外扣除。' if any(c['role'].startswith('fine_') for c in claims) else '当前行动aA='+state['aA']+'、aB='+state['aB']+'；其余矩阵分支'+ '、'.join(c['rule_id'] for c in inactive_matrix)+'与当前行动组合不符，不生效；每名主体只取匹配当前组合的矩阵项。', inactive_matrix, 'exclusion')
        if task == 'single':
            assert Fraction(requested[0]['value']) == Fraction(example['answer'])
            add('指定规则的有符号金额为'+str(example['answer'])+'。', requested, 'answer')
        else:
            if any(c['kind'] == 'snapshot' for c in helpers): add('结算在基础收益项上叠加一次A扣款与B收款；base快照只用于确定条件和金额，不再把base与基础收益项重复相加。', helpers, 'aggregation_scope')
            for p in q['participants']:
                items = [c for c in direct if c['subject'] == p and c['active']]
                value = sum((Fraction(c['value']) for c in items), Fraction(0))
                assert value == Fraction(example['answer'][p])
                if not items:
                    text = p+'没有生效的直接收益项，因此最终收益为0。'
                else:
                    text = p+'合计'+ '、'.join(c['rule_id'] for c in items)+'：'+numeric_sum(items)+' = '+str(value)+'。'
                add(text, items, 'answer')
    return '\n'.join(s['text'] for s in steps), steps
