"""Public clause allowlist retrieval only. No oracle, numeric evaluation or I/O."""
import json
from collections import Counter

MAX_UNITS = 3
VERSION = 'atomic-rule-v1'

def retrieve(question, bank, contracts):
    required = {'natural_language_rules','participants','game_state','question','answer_format','public_constraints'}
    if set(question) != required:
        raise ValueError('Only the six public question keys are accepted')
    rules = question['natural_language_rules']
    texts = Counter(r['text'] for r in rules)
    matches = [c for c in contracts if Counter(c['public_rule_texts']) == texts
               and c['participants'] == question['participants']
               and question['public_constraints'] in c['allowed_constraints']
               and question['question'] in c['allowed_tasks']]
    if not matches:
        return dict(selected=[],status='ABSTAIN_UNKNOWN_CONTRACT',evidence=[])
    selections = {tuple(c['unit_ids']) for c in matches}
    if len(selections) != 1:
        return dict(selected=[],status='ABSTAIN_AMBIGUOUS',evidence=[])
    ids = list(next(iter(selections)))[:MAX_UNITS]
    known = {u['unit_id'] for u in bank}
    assert set(ids) <= known
    return dict(selected=ids,status='EXACT_PUBLIC_CONTRACT',evidence=[
        dict(unit_id=uid,matched_rule_texts=sorted({t for c in matches for t in c['unit_evidence'][uid]})) for uid in ids])

def render_units(ids, bank):
    byid = {u['unit_id']:u for u in bank}
    fields = ('operation','applicability','inputs','steps','relations','pitfalls')
    return ('以下是局部规则推理知识。仅在目标题面满足所述条件时使用；变量绑定到目标，'
            '这些知识不判断目标条件是否成立，也不提供目标计算结果。\n' + '\n'.join(
        json.dumps({k:byid[i][k] for k in fields},ensure_ascii=False,separators=(',',':')) for i in ids))
