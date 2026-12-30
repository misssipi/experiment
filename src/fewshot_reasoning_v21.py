"""V2.1: only separate observed state from required trigger conditions."""
import ast
from src import fewshot_reasoning_v2 as v2

VERSION = 'fewshot-reasoning-render-v2.1'

def requirement(node):
    if isinstance(node, str): node = ast.parse(node, mode='eval').body
    if isinstance(node, ast.Name) and node.id == 'accept': return 'accept=True，即B接受'
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) and isinstance(node.operand, ast.Name) and node.operand.id == 'accept':
        return 'accept=False，即B拒绝'
    if isinstance(node, ast.BoolOp):
        return ('且' if isinstance(node.op, ast.And) else '或').join('（'+requirement(c)+'）' for c in node.values)
    return v2.readable(node)

def condition_text(claim):
    if claim['condition'] == 'True': return v2.condition_text(claim)
    current = v2.binding_text(claim, True)
    assert current
    return ('当前'+current+'；本规则要求'+requirement(claim['condition'])+'。当前状态'
            + ('满足' if claim['active'] else '不满足')+'触发条件')

def render(example):
    original_text, steps = v2.render(example)
    claims = {c['role']: c for c in example['verification']['claims']}
    edits = []
    for index, step in enumerate(steps):
        old = step['text']
        if step['kind'] != 'rule': continue
        assert len(step['reference_roles']) == 1
        claim = claims[step['reference_roles'][0]]
        if claim['condition'] == 'True': continue
        before = v2.condition_text(claim); after = condition_text(claim)
        assert before in old
        step['text'] = old.replace(before, after, 1)
        edits.append({'step': index+1, 'rule_id': claim['rule_id'], 'condition': claim['condition'],
                      'active': claim['active'], 'bindings': {k:v for k,v in claim['bindings'].items() if k in v2.names(claim['condition'])},
                      'before': old, 'after': step['text'], 'old_condition_span': before, 'new_condition_span': after})
    text = '\n'.join(s['text'] for s in steps)
    # Every unaffected sentence must remain byte-identical.
    old_lines = original_text.splitlines(); new_lines = text.splitlines()
    assert len(old_lines) == len(new_lines)
    changed = {e['step']-1 for e in edits}
    assert all(a == b for i,(a,b) in enumerate(zip(old_lines,new_lines)) if i not in changed)
    return text, steps, edits
