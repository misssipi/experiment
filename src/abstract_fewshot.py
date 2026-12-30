"""State-independent rendering of the ORIGINAL source examples' verified claims.

This is an example renderer, never a target rule solver. It accepts the existing
source contract, not a target answer, and fails closed on unsupported constructs.
No active/value/bindings, state assignments or concrete answer enter compilation.
"""
import ast,copy,json,re
VERSION='abstract-fewshot-render-v1.0'
GAMES={'public_goods':'公共物品','trust':'信任','ultimatum':'最后通牒','prisoners_dilemma':'囚徒困境','dictator':'独裁者','auction':'拍卖'}
VARIABLES={
 'eA':'A初始资源','eB':'B初始资源','endowment':'A初始资源','gift':'A赠给B的金额',
 'cA':'A贡献','cB':'B贡献','m_num':'公共池倍率分子','m_den':'公共池倍率分母',
 'sent':'A已转出金额','returned':'B已返还金额','m':'转入或配捐倍率','fee':'已列明固定费用',
 'pot':'可分配总额','offer':'向B提出的分配额','accept':'B是否接受','outsideA':'A拒绝分支收益','outsideB':'B拒绝分支收益','minimum':'B接受分配保底',
 'aA':'A行动','aB':'B行动','P':'双方D时的矩阵收益参数','R':'双方C时的矩阵收益参数','S':'己方C且对方D时的矩阵收益参数','T':'己方D且对方C时的矩阵收益参数','fine':'背叛罚款',
 'bidA':'A报价','bidB':'B报价','bidC':'C报价','valueA':'A自身估值','valueB':'B自身估值','valueC':'C自身估值',
 'settle_threshold':'结算转移门槛','transfer_cap':'结算转移上限'}
FUNCTIONS={'min','max','winner_id'}

class SimplifyStatic(ast.NodeTransformer):
    def visit_IfExp(self,node):
        node=self.generic_visit(node)
        if isinstance(node.test,ast.Constant) and type(node.test.value) is bool:
            return node.body if node.test.value else node.orelse
        return node
    def visit_BinOp(self,node):
        node=self.generic_visit(node)
        if isinstance(node.op,ast.Add) and isinstance(node.right,ast.UnaryOp) and isinstance(node.right.op,ast.USub):
            return ast.copy_location(ast.BinOp(left=node.left,op=ast.Sub(),right=node.right.operand),node)
        return node

def normalize(expression):
    tree=ast.parse(expression,mode='eval')
    allowed=(ast.Expression,ast.Name,ast.Load,ast.Constant,ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.Compare,ast.IfExp,ast.Call,
             ast.Add,ast.Sub,ast.Mult,ast.Div,ast.USub,ast.Not,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE)
    if any(not isinstance(n,allowed) for n in ast.walk(tree)):raise ValueError('Unsupported source expression')
    for n in ast.walk(tree):
        if isinstance(n,ast.Call) and (not isinstance(n.func,ast.Name) or n.func.id not in FUNCTIONS or n.keywords):
            raise ValueError('Unsupported source function')
    return ast.unparse(ast.fix_missing_locations(SimplifyStatic().visit(tree)))

def names(expression):return {n.id for n in ast.walk(ast.parse(expression,mode='eval')) if isinstance(n,ast.Name)}-FUNCTIONS

def semantic_name(role):
    fixed={'pool':'公共池金额','winner':'拍卖胜者','price':'第二高报价支付额','base_A':'A基础净收益快照','base_B':'B基础净收益快照',
           'sent_A':'A转出成本','received_B':'B倍率转入收益','returned_A':'A收到返还','returned_B':'B返还成本','fee_A':'A外部固定费用',
           'accepted_A':'A接受分配收益','accepted_B':'B普通接受分配收益','minimum_B':'B接受保底替代收益',
           'gift_A':'A赠与成本','gift_B':'B收到赠与','match_B':'B外部额外配捐',
           'transfer_amount':'结算转移金额','settle_debit_A':'A结算转出成本','settle_credit_B':'B结算转入收益'}
    if role in fixed:return fixed[role]
    if re.fullmatch(r'base_(CC|CD|DC|DD)_[AB]',role):
        _,actions,who=role.split('_');return who+'在'+actions+'行动组合下的矩阵收益'
    for prefix,label in [('initial_','初始资源'),('cost_','贡献成本'),('share_','公共分配收益'),('rejected_','拒绝分支收益'),('fine_','背叛罚款'),('value_','胜出估值收益'),('payment_','拍卖支付成本')]:
        if role.startswith(prefix):return role[len(prefix):]+label
    raise ValueError('Unmapped semantic role: '+role)

def readable(expression):
    def walk(n):
        if isinstance(n,ast.Name):return n.id
        if isinstance(n,ast.Constant):
            if type(n.value) is bool:return '恒成立' if n.value else '恒不成立'
            if isinstance(n.value,str):return '“'+n.value+'”'
            return str(n.value)
        if isinstance(n,ast.BinOp):return '('+walk(n.left)+{ast.Add:' + ',ast.Sub:' − ',ast.Mult:' × ',ast.Div:' ÷ '}[type(n.op)]+walk(n.right)+')'
        if isinstance(n,ast.UnaryOp):return ('不满足' if isinstance(n.op,ast.Not) else '−')+'('+walk(n.operand)+')'
        if isinstance(n,ast.BoolOp):return '('+(' 且 ' if isinstance(n.op,ast.And) else ' 或 ').join(walk(v) for v in n.values)+')'
        if isinstance(n,ast.Compare):
            ops={ast.Eq:' = ',ast.NotEq:' ≠ ',ast.Lt:' < ',ast.LtE:' ≤ ',ast.Gt:' > ',ast.GtE:' ≥ '};a=walk(n.left);xs=[]
            for op,b in zip(n.ops,n.comparators):xs.append(a+ops[type(op)]+walk(b));a=walk(b)
            return '('+' 且 '.join(xs)+')'
        if isinstance(n,ast.IfExp):return '(若 '+walk(n.test)+'，则 '+walk(n.body)+'；否则 '+walk(n.orelse)+')'
        if isinstance(n,ast.Call):return n.func.id+'('+', '.join(walk(a) for a in n.args)+')'
        raise ValueError('Unrenderable AST')
    return walk(ast.parse(expression,mode='eval').body)

def compile_example(example):
    """Whitelist only contract information; concrete data are intentionally unused."""
    q=example['question'];claims=example['verification']['claims'];rmap={r['rule_id']:r['text'] for r in q['natural_language_rules']}
    assert len(rmap)==len(claims)==len({c['role'] for c in claims})
    assert {c['rule_id']:c['source_text'] for c in claims}==rmap
    role_set={c['role'] for c in claims};idmap={c['rule_id']:semantic_name(c['role']) for c in claims}
    nodes=[]
    for c in claims:
        role=c['role'];guard=normalize(c['condition']);expr=normalize(c['expression'])
        text=c['source_text']
        for rid,name in idmap.items():text=text.replace(rid,'【'+name+'】')
        if re.search(r'R\d{3}',text):raise ValueError('Unresolved rule ID')
        deps=sorted((names(guard)|names(expr))&role_set)
        snapshot=[]
        if c['kind']=='snapshot':
            who=role.removeprefix('base_')
            snapshot=sorted(x['role'] for x in claims if x['subject']==who and x['source_text'].startswith('基础阶段：'))
            assert snapshot
            deps=sorted(set(deps)|set(snapshot))
        nodes.append(dict(role=role,name=semantic_name(role),subject=c['subject'],kind=c['kind'],source_rule_text=text,
                          guard=guard,expression=expr,dependencies=deps,snapshot_scope=snapshot))
    assert len({n['name'] for n in nodes})==len(nodes)
    allnames=set().union(*(names(n['guard'])|names(n['expression']) for n in nodes))
    inputs=sorted(allnames-role_set)
    assert set(inputs)<=set(VARIABLES),('Unknown symbolic variable',set(inputs)-set(VARIABLES))
    # Definition order: direct basic terms -> fixed snapshots -> settlement.
    ordered=[];pending={n['role']:n for n in nodes};done=set()
    while pending:
        ready=sorted(k for k,n in pending.items() if set(n['dependencies'])<=done)
        if not ready:raise ValueError('Cyclic source dependence')
        for k in ready:ordered.append(pending.pop(k));done.add(k)
    task=example['task_type'];query={}
    if task=='identification':
        m=re.search(r'目标参与者为([ABC])',q['question']);assert m
        query=dict(kind=task,target=m.group(1))
    elif task=='single':
        matches=re.findall(r'R\d{3}',q['question']);assert len(matches)==1 and matches[0] in idmap
        role=next(c['role'] for c in claims if c['rule_id']==matches[0]);query=dict(kind=task,target=role)
    elif task=='combined':query=dict(kind=task)
    else:raise ValueError('Unsupported source task')
    constraints=q['public_constraints'].replace('编号规则','语义规则').replace('编号项','语义条款')
    assert not re.search(r'R\d{3}',constraints)
    result_type=copy.deepcopy(q['answer_format'])
    if task=='identification':result_type='JSON array of unique semantic rule names'
    assert not re.search(r'R\d{3}',json.dumps(result_type,ensure_ascii=False))
    return dict(version=VERSION,game=example['game_type'],participants=list(q['participants']),
                inputs={k:VARIABLES[k] for k in inputs},constraints=constraints,nodes=ordered,query=query,result_type=result_type)

def body(ir):
    mapping={n['role']:n for n in ir['nodes']};rules=[];derivation=[]
    for n in ir['nodes']:
        rules.append(dict(名称=n['name'],含义=n['source_rule_text']))
        condition=readable(n['guard']);formula=readable(n['expression'])
        if n['role']=='winner':formula='winner_id(bidA, bidB, bidC)：取最高报价者，同价按A优先于B优先于C'
        value=formula if n['guard']=='True' else '若 '+condition+'，则 '+formula+'；否则为0'
        if n['subject'] is None:
            line=n['role']+'（'+n['name']+'） := '+value+'；仅定义中间量，不直接记收益。'
            if n['kind']=='snapshot':
                line+='快照范围仅含'+ '、'.join('【'+mapping[r]['name']+'】' for r in n['snapshot_scope'])+'；后续结算不反馈。'
        else:line='【'+n['name']+'】（计入'+n['subject']+'） := '+value+'。'
        derivation.append(line)
    relations={p:' + '.join('【'+n['name']+'】' for n in ir['nodes'] if n['subject']==p) for p in ir['participants']}
    assert all(relations.values())
    query=ir['query']
    if query['kind']=='combined':question='推导每个评测主体的最终净收益关系。';result={p+'净收益':v for p,v in relations.items()}
    elif query['kind']=='single':
        n=mapping[query['target']];question='推导【'+n['name']+'】本身的有符号记账表达式，未触发或被覆盖时为0；不求主体总收益。'
        result={'该条款金额':readable(n['expression']) if n['guard']=='True' else '若 '+readable(n['guard'])+'，则 '+readable(n['expression'])+'；否则为0'}
    else:
        who=query['target'];question='推导直接计入'+who+'最终收益的语义规则选择条件，排除中间量和其他主体。'
        result={'选择关系':[{n['name']:readable(n['guard'])} for n in ir['nodes'] if n['subject']==who],
                '零金额分支':'按适用条件选择，金额为0不取消无条件条款；条件含覆盖限制。'}
    return dict(机制=GAMES[ir['game']],符号输入=ir['inputs'],公共约束=ir['constraints'],语义规则=rules,符号推演=derivation,任务=question,原任务答案类型=ir['result_type'],结果关系=result)

def present(ir):return json.dumps(body(ir),ensure_ascii=False,separators=(',',':'))
