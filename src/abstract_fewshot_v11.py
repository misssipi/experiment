"""Source-instance symbolic paths, conditional on source-derived relations.

Only source states select branches. No concrete numerical substitution is
serialized; the general clauses remain, and each path states its premises.
"""
import ast,copy,json
from src.abstract_fewshot import compile_example,body as general_body,readable,normalize
from scripts.audit_abstract_fewshot import run,evaluate
VERSION='abstract-fewshot-render-v1.1-instance-branches'

def _expr(node):return ast.unparse(ast.fix_missing_locations(copy.deepcopy(node)))
def _condition(expression,truth=True):
    n=ast.parse(expression,mode='eval').body
    if not truth and isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not):return normalize(_expr(n.operand))
    return normalize(expression) if truth else normalize('not ('+expression+')')

def branch_path(ir,state):
    assert ir['query']['kind']=='combined','Limited revision supports selected T3 only'
    env,active,_=run(ir,state)
    assumptions=set();steps=[]
    for node in ir['nodes']:
        role=node['role'];on=active[role];selections=[];ifs=[]
        if node['guard']!='True':assumptions.add(_condition(node['guard'],on))
        def specialize(n):
            if isinstance(n,ast.IfExp):
                test=_expr(n.test);choice=bool(evaluate(test,env));assumptions.add(_condition(test,choice));ifs.append(dict(test=test,then_branch=choice))
                return specialize(n.body if choice else n.orelse)
            if isinstance(n,ast.Call):
                # Only extrema/tie sets that affect an explicit source selector.
                # We do not constrain arbitrary values or the order of losers.
                args=[specialize(a) for a in n.args];call=ast.Call(func=copy.deepcopy(n.func),args=args,keywords=[])
                fn=n.func.id;texts=[_expr(a) for a in args];values=[evaluate(a,env) for a in texts]
                if fn in ('min','max','winner_id'):
                    optimum=min(values) if fn=='min' else max(values)
                    tied=[i for i,v in enumerate(values) if v==optimum];leader=tied[0]
                    for j in range(len(args)):
                        if j==leader:continue
                        op='==' if j in tied else '<' if fn=='min' else '>'
                        assumptions.add(normalize('('+texts[leader]+') '+op+' ('+texts[j]+')'))
                    record=dict(function=fn,arguments=texts,selected_argument=texts[leader],tied_arguments=[texts[i] for i in tied])
                    if fn=='winner_id':record['selected_subject']='ABC'[leader]
                    selections.append(record)
                else:raise ValueError('Unsupported source selector')
                return call
            result=copy.deepcopy(n)
            for key,value in ast.iter_fields(result):
                if isinstance(value,ast.AST):setattr(result,key,specialize(value))
                elif isinstance(value,list):setattr(result,key,[specialize(v) if isinstance(v,ast.AST) else v for v in value])
            return result
        formula=_expr(specialize(ast.parse(node['expression'],mode='eval').body)) if on else None
        steps.append(dict(role=role,active=on,guard=node['guard'],path_expression=formula,conditional_choices=ifs,selector_choices=selections))
    return dict(assumptions=sorted(assumptions),steps=steps)

def compile_branch_example(example):
    ir=compile_example(example);path=branch_path(ir,example['question']['game_state'])
    return dict(version=VERSION,contract=ir,path=path)

def body(compiled):
    ir,path=compiled['contract'],compiled['path'];result=general_body(ir);nodes={n['role']:n for n in ir['nodes']};trace=[]
    result['本例条件模式']=[readable(p) for p in path['assumptions']] or ['本源契约无状态相关控制分支；保留无条件符号关系。']
    for step in path['steps']:
        n=nodes[step['role']];name='【'+n['name']+'】'
        if not step['active']:
            trace.append(name+'：本例中条件「'+readable(n['guard'])+'」不成立，不采用该分支的记账项。')
            continue
        scope='无条件条款' if n['guard']=='True' else '由本例条件模式可知'+readable(n['guard'])+'成立'
        for branch in step['conditional_choices']:
            trace.append(name+'：'+readable(branch['test'])+('成立，选条件表达式的正分支。' if branch['then_branch'] else '不成立，选条件表达式的否则分支。'))
        for sel in step['selector_choices']:
            if sel['function']=='winner_id':
                tied='、'.join(sel['tied_arguments'])
                trace.append(name+'：最高报价来自'+tied+'，按原同价优先序选'+sel['selected_subject']+'；未记录任何具体报价。')
            else:
                trace.append(name+'：'+sel['function']+'在本例关系区域选择'+sel['selected_argument']+'，达到相同极值的参数为'+ '、'.join(sel['tied_arguments'])+'。')
        expr=readable(step['path_expression'])
        if step['role']=='winner':expr='由最高报价及同价优先条件确定的主体'+next(s['selected_subject'] for s in step['selector_choices'] if s['function']=='winner_id')
        if n['subject'] is None:
            line=name+'：'+scope+'；符号定义 '+step['role']+' := '+expr+'；只作依赖量。'
            if n['snapshot_scope']:line+='固定快照仅由'+ '、'.join('【'+nodes[r]['name']+'】' for r in n['snapshot_scope'])+'构成，结算不反馈。'
        else:line=name+'：'+scope+'；记账表达式 '+expr+'，归属'+n['subject']+'。'
        if n['kind']=='override':line+='此分支替代普通接受分配项，不与被覆盖项叠加；外部补足不改变A的接受分配。'
        trace.append(line)
    result['符号推演']=trace
    result['任务']='在本例条件模式成立时，推导各评测主体的净收益符号关系。其他条件下使用所列规则的相应分支。'
    result['结果关系']={p+'净收益':(' + '.join('【'+nodes[s['role']]['name']+'】' for s in path['steps'] if s['active'] and nodes[s['role']]['subject']==p)
                                      or '本分支归属该主体的适用直接项集合为空；按该集合合成净收益。') for p in ir['participants']}
    return result

def present(compiled):return json.dumps(body(compiled),ensure_ascii=False,separators=(',',':'))

def verify_region(compiled,state):
    """Source-only check: do not apply a path outside its symbolic premises."""
    ir,path=compiled['contract'],compiled['path'];env,active,totals=run(ir,state)
    if not all(bool(evaluate(p,env)) for p in path['assumptions']):return False
    for s in path['steps']:
        assert active[s['role']]==s['active']
        if s['active']:assert evaluate(s['path_expression'],env)==env[s['role']]
    assert branch_path(ir,state)==path,'Premises failed to preserve a control branch'
    return True
