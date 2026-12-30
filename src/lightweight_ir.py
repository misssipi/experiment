"""Generic bounded predicted-rule execution. No oracle/template/gold imports."""
import ast
from fractions import Fraction
from src.runtime import BIN,CMP,ALLOWED

def expression(source,env):
    """Restricted arithmetic with bounded categorical literals for action/agent IDs."""
    if type(source) is not str or len(source)>2048:raise ValueError('Expression limit')
    tree=ast.parse(source,mode='eval');nodes=list(ast.walk(tree))
    if len(nodes)>256 or any(not isinstance(n,ALLOWED) for n in nodes):raise ValueError('Unsupported expression')
    for n in nodes:
        if isinstance(n,ast.Call) and (not isinstance(n.func,ast.Name) or n.func.id not in ('min','max') or n.keywords or not 1<=len(n.args)<=8):raise ValueError('Unsupported function')
        if isinstance(n,ast.Constant) and (type(n.value) not in (str,int,bool) or (type(n.value) is str and len(n.value)>32) or (type(n.value) is int and abs(n.value)>10**9)):raise ValueError('Literal limit')
    def visit(n):
        if isinstance(n,ast.Expression):return visit(n.body)
        if isinstance(n,ast.Constant):return Fraction(n.value) if type(n.value) is int else n.value
        if isinstance(n,ast.Name):return env[n.id]
        if isinstance(n,ast.IfExp):return visit(n.body if visit(n.test) else n.orelse)
        if isinstance(n,ast.BoolOp):return all(visit(x) for x in n.values) if isinstance(n.op,ast.And) else any(visit(x) for x in n.values)
        if isinstance(n,ast.Compare):
            left=visit(n.left)
            for op,rightnode in zip(n.ops,n.comparators):
                right=visit(rightnode)
                if isinstance(left,str) or isinstance(right,str):
                    if not isinstance(op,(ast.Eq,ast.NotEq)) or type(left)!=type(right):raise ValueError('Categorical comparison')
                if not CMP[type(op)](left,right):return False
                left=right
            return True
        if isinstance(n,ast.BinOp):
            a,b=visit(n.left),visit(n.right)
            if type(a) is bool or type(b) is bool or not isinstance(a,(int,Fraction)) or not isinstance(b,(int,Fraction)):raise ValueError('Numeric operands')
            return BIN[type(n.op)](a,b)
        if isinstance(n,ast.UnaryOp):
            value=visit(n.operand)
            return not value if isinstance(n.op,ast.Not) else -value if isinstance(n.op,ast.USub) else +value
        if isinstance(n,ast.Call):return {'min':min,'max':max}[n.func.id]([visit(x) for x in n.args])
        raise ValueError('Unsupported node')
    return visit(tree)

def reads(expr):
    return {n.id for n in ast.walk(ast.parse(expr,mode='eval')) if isinstance(n,ast.Name)}-{'min','max'}

def parse_rules(doc,public_rules,participants,partial=False):
    if type(doc) is not dict or set(doc)!={'rules'} or type(doc['rules']) is not list:raise ValueError('IR envelope')
    allowed={r['rule_id'] for r in public_rules};ids=set()
    if not 1<=len(doc['rules'])<=100:raise ValueError('IR size')
    for r in doc['rules']:
        if type(r) is not dict or set(r)!={'id','subject','condition','expression'}:raise ValueError('IR fields')
        if any(type(v) is not str for v in r.values()):raise ValueError('IR types')
        if r['id'] not in allowed or r['id'] in ids:raise ValueError('Unknown/duplicate rule')
        if r['subject'] not in participants+['']:raise ValueError('Unknown subject')
        for f in ('condition','expression'):
            if len(r[f])>2048:raise ValueError('Expression limit')
            reads(r[f])
        ids.add(r['id'])
    if not partial and ids!=allowed:raise ValueError('Rule coverage incomplete')
    return doc['rules']

def execute(doc,sample):
    rules=parse_rules(doc,sample['natural_language_rules'],sample['participants'])
    env={k:Fraction(v) if type(v) is int else v for k,v in sample['game_state'].items()}
    if len(env)>100 or any(type(v) not in (bool,Fraction,str) for v in env.values()):raise ValueError('Invalid state')
    pending=list(rules);sums={p:Fraction(0) for p in sample['participants']};trace=[];edges=[]
    while pending:
        ready=[r for r in pending if (reads(r['condition'])|reads(r['expression']))<=set(env)]
        if not ready:raise ValueError('Unknown dependency or cycle')
        for r in ready:
            active=expression(r['condition'],env)
            if type(active) is not bool:raise ValueError('Non-boolean condition')
            value=expression(r['expression'],env) if active else Fraction(0)
            if type(value) is str:
                if r['subject'] or len(value)>32:raise ValueError('Categorical direct payoff')
            else:
                if type(value) is bool or not isinstance(value,(int,Fraction)):raise ValueError('Non-numeric payoff')
                value=Fraction(value)
                if max(value.numerator.bit_length(),value.denominator.bit_length())>1024:raise ValueError('Rational size')
            for name in reads(r['condition'])|reads(r['expression']):
                if name.startswith('r_R'):edges.append([name[2:],r['id']])
            env['r_'+r['id']]=value
            if r['subject']:sums[r['subject']]+=value
            trace.append({'id':r['id'],'active':active,'subject':r['subject'],'value':str(value)})
            pending.remove(r)
    return {'answer':{p:str(v) for p,v in sums.items()},'trace':trace,'edges':edges}
