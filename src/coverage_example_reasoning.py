"""Offline explanation renderer for newly generated, verified examples only.
Never imported by retrieval/runtime. No model call; no target references.
"""
import ast
import re
from fractions import Fraction
from src.fewshot_reasoning_v2 import numeric_sum,binding_text
from src.fewshot_reasoning_v21 import condition_text

def words(n):
    if isinstance(n,str):n=ast.parse(n,mode='eval').body
    if isinstance(n,ast.Name):return n.id
    if isinstance(n,ast.Constant):return ('真' if n.value else '假') if type(n.value)is bool else str(n.value)
    if isinstance(n,ast.BinOp):return '('+words(n.left)+{ast.Add:'＋',ast.Sub:'－',ast.Mult:'×',ast.Div:'÷'}[type(n.op)]+words(n.right)+')'
    if isinstance(n,ast.UnaryOp):return ('非' if isinstance(n.op,ast.Not) else '－')+'('+words(n.operand)+')'
    if isinstance(n,ast.BoolOp):return ('且' if isinstance(n.op,ast.And) else '或').join('('+words(v)+')' for v in n.values)
    if isinstance(n,ast.Compare):
        a=words(n.left);out=[]
        for op,right in zip(n.ops,n.comparators):
            b=words(right);out.append(a+{ast.Eq:'等于',ast.NotEq:'不等于',ast.Gt:'大于',ast.GtE:'不少于',ast.Lt:'小于',ast.LtE:'不大于'}[type(op)]+b);a=b
        return '且'.join(out)
    if isinstance(n,ast.Call) and n.func.id in ('min','max'):
        return ('取较小值' if n.func.id=='min' else '取较大值')+'('+ '、'.join(words(x) for x in n.args)+')'
    if isinstance(n,ast.IfExp):return '若'+words(n.test)+'则取'+words(n.body)+'，否则取'+words(n.orelse)
    raise ValueError('Unsupported explanation expression: '+ast.dump(n))

def render(example,base_components):
    claims=example['verification']['claims'];q=example['question'];state=q['game_state'];steps=[];inactive_matrix=[]
    def add(text,cs,kind='rule'):
        steps.append(dict(text=text,rule_ids=[c['rule_id'] for c in cs],roles=[c['role'] for c in cs],kind=kind,source_texts=[c['source_text'] for c in cs]))
    for c in claims:
        role=c['role'];value=c['value'];rid=c['rule_id']
        if role=='winner':
            bids={p:state['bid'+p] for p in q['participants']};high=max(bids.values());tied=[p for p in q['participants'] if bids[p]==high]
            text='最高报价为'+str(high)+'，并列最高者为'+ '、'.join(tied)+'；按题面同价优先次序确定winner='+value+'。' if len(tied)>1 else '报价'+str(bids)+'；唯一最高报价者为'+value+'，同价优先规则不在当前状态触发。'
            add(rid+'：'+text+'只确定胜者，不记收益。',[c],'helper');continue
        if c['kind']=='snapshot':
            p=role.removeprefix('base_');items=base_components[p]
            assert sum((Fraction(x['value']) for x in items),Fraction(0))==Fraction(value)
            add(rid+'：先按基础条款计算'+role+'='+numeric_sum(items)+'='+value+'；忽略结算扩展及其覆盖限制。这是固定快照，后续不反馈改写，也不再加进最终收益。',[c],'helper');continue
        if c['subject'] is None:
            if role=='recipient_count':
                ps=[p for p in q['participants'] if Fraction(next(x['value'] for x in claims if x['role']=='base_'+p))<state['settle_threshold']]
                detail='用各主体固定base与settle_threshold='+str(state['settle_threshold'])+'比较，严格小于者为'+('、'.join(ps) if ps else '空集合')+'，故recipient_count='+value
            else:detail='代入'+binding_text(c)+'，'+words(c['expression'])+'，所得'+role+'='+value
            add(rid+'仅定义中间量：'+detail+'；本条不直接记账，相关直接收益项按各自编号条款处理。',[c],'helper');continue
        if not c['active'] and role.startswith('base_') and c['kind']=='mutual_exclusion':
            inactive_matrix.append(c);continue
        display=dict(c,condition=re.sub(r'^\(True\) and ', '', c['condition']))
        cond=condition_text(display)
        if c['active']:
            detail=words(c['expression'])+'='+value
            add(rid+'（记入'+c['subject']+'）：'+cond+'；代入'+binding_text(c)+'，有符号金额'+detail+'。',[c])
        else:add(rid+'（指定主体'+c['subject']+'）：'+cond+'；本条未触发或被覆盖，记0，不作为生效项合计。',[c])
    if inactive_matrix:
        add('当前行动为aA='+str(state['aA'])+'、aB='+str(state['aB'])+'；编号'+ '、'.join(c['rule_id'] for c in inactive_matrix)+'对应其他行动组合，均未触发，记0。',inactive_matrix,'inactive_matrix_group')
    for p,answer in example['answer'].items():
        items=[c for c in claims if c['subject']==p and c['active']]
        assert sum((Fraction(c['value']) for c in items),Fraction(0))==Fraction(answer)
        add(p+'只合计最终生效直接项：'+numeric_sum(items)+'='+answer+'；初始资源按列明条款计入，扣减只扣一次，中间量不重复计入。',items,'total')
    if any(c['kind']=='override' and c['role'].startswith('floor_') for c in claims):
        add('整体保底是替代，不是另加保底金额；被覆盖的原基础项已排除。', [c for c in claims if c['kind']=='override'],'scope')
    if any(c['role']=='compensate_B' for c in claims):
        add('A罚款支付给外部机构，B补偿来自外部机构；两项按各自条件记账，不解释成A直接转给B。',[c for c in claims if c['role'] in ('penalty_A','compensate_B')],'scope')
    return '\n'.join(s['text'] for s in steps),steps
