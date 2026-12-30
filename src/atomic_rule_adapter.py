"""Collapse duplicated adjacent background sentences; no semantic relaxation."""
import copy
from src.atomic_rule_knowledge import retrieve as strict_retrieve

def normalize(text):
    sentences=text.split('。');out=[]
    for s in sentences:
        s=s.strip()
        if not out or s!=out[-1]:out.append(s)
    return '。'.join(out)

def retrieve(question,bank,contracts):
    q=copy.deepcopy(question)
    q['public_constraints']=normalize(q['public_constraints'])
    cc=[dict(c,allowed_constraints=[normalize(s) for s in c['allowed_constraints']]) for c in contracts]
    return strict_retrieve(q,bank,cc)
