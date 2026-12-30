"""Pure restricted arithmetic IR interpreter. No filesystem or model access."""
import ast
import operator
from fractions import Fraction

BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
CMP = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
       ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
ALLOWED = (ast.Expression, ast.Constant, ast.Name, ast.Load, ast.BinOp, ast.UnaryOp,
           ast.USub, ast.UAdd, ast.Not, ast.Compare, ast.BoolOp, ast.And, ast.Or,
           ast.IfExp, ast.Call, *BIN, *CMP)

def expression(source: str, env: dict):
    if not isinstance(source, str) or len(source) > 2048:
        raise ValueError('Expression too long')
    tree = ast.parse(source, mode='eval')
    nodes = list(ast.walk(tree))
    if len(nodes) > 256 or any(not isinstance(n, ALLOWED) for n in nodes):
        raise ValueError('Unsupported expression')
    for node in nodes:
        if isinstance(node, ast.Call) and (not isinstance(node.func, ast.Name)
                or node.func.id not in ('min', 'max') or node.keywords
                or not 1 <= len(node.args) <= 8):
            raise ValueError('Unsupported function')
        if isinstance(node, ast.Constant) and (type(node.value) not in (int, bool)
                or abs(node.value) > 10**9):
            raise ValueError('Only bounded integer and boolean literals allowed')
    def visit(n):
        if isinstance(n, ast.Expression): return visit(n.body)
        if isinstance(n, ast.Constant): return n.value if type(n.value) is bool else Fraction(n.value)
        if isinstance(n, ast.Name): return env[n.id]
        if isinstance(n, ast.BinOp): return BIN[type(n.op)](visit(n.left), visit(n.right))
        if isinstance(n, ast.UnaryOp):
            v = visit(n.operand)
            return not v if isinstance(n.op, ast.Not) else -v if isinstance(n.op, ast.USub) else +v
        if isinstance(n, ast.Compare):
            left=visit(n.left)
            for op,right_node in zip(n.ops,n.comparators):
                right=visit(right_node)
                if not CMP[type(op)](left,right): return False
                left=right
            return True
        if isinstance(n, ast.BoolOp):
            return all(visit(x) for x in n.values) if isinstance(n.op, ast.And) else any(visit(x) for x in n.values)
        if isinstance(n, ast.IfExp): return visit(n.body if visit(n.test) else n.orelse)
        if isinstance(n, ast.Call): return {'min': min, 'max': max}[n.func.id]([visit(x) for x in n.args])
        raise ValueError('Unsupported node')
    return visit(tree)

def execute(state: dict, program: list[dict]) -> dict[str, str]:
    if not isinstance(state, dict) or len(state) > 100 or not isinstance(program, list) or len(program) > 100:
        raise ValueError('Invalid IR size')
    env = {}
    for key, value in state.items():
        if not key.isidentifier() or key.startswith('_') or key in ('min', 'max') or type(value) not in (int, bool):
            raise ValueError('Invalid state')
        if abs(value) > 10**9: raise ValueError('State out of range')
        env[key] = value if type(value) is bool else Fraction(value)
    outputs = {}
    identifiers = set()
    for rule in program:
        if not isinstance(rule,dict): raise ValueError('Rule must be object')
        if set(rule) != {'id', 'target', 'expression'}:
            raise ValueError('Invalid rule fields')
        ident=rule['id']
        if not isinstance(ident,str) or not ident or ident in identifiers: raise ValueError('Invalid or duplicate rule ID')
        identifiers.add(ident)
        target = rule['target']
        if not isinstance(target, str) or not target.isidentifier() or target.startswith('_') or target in env or target in ('min', 'max'):
            raise ValueError('Invalid or duplicate target')
        env[target] = expression(rule['expression'], env)
        outputs[target] = str(env[target])
    return outputs
