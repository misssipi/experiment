"""Offline census and independent ledger cross-check. Never used by inference."""
import hashlib
import json
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from state_validation import validate_state

def ledger(game,s):
    a,b=F(0),F(0)
    if game=='public_goods':
        a+=s['endowment'];b+=s['endowment']
        a-=s['cA'];b-=s['cB']
        pool=F(0)
        for contribution in (s['cA'],s['cB']): pool+=contribution*s['multiplier']
        for name in ['A','B']:
            grant=pool/2+(s['bonus'] if s['c'+name]>=s['threshold'] else 0)
            if name=='A': a+=grant
            else: b+=grant
        component=pool/2
    elif game=='trust':
        a+=s['endowment'];a-=s['sent'];b+=s['sent']*s['multiplier']
        component=b
        for owner,delta in [('B',-s['returned']),('A',s['returned'])]:
            if owner=='A': a+=delta
            else: b+=delta
        if s['returned']>=s['threshold']: a+=s['bonus']
    else:
        if s['offer']>=s['minimum']:
            a+=s['pot'];a-=s['offer'];b+=s['offer']
            if s['offer']>=s['threshold']: b+=s['bonus']
        component=F(s['offer'] if s['offer']>=s['minimum'] else 0)
    return {'component':str(component),'payoff_A':str(a),'payoff_B':str(b)}

def main():
    public=ROOT/'data/development/samples.jsonl'
    rows=[json.loads(x) for x in public.read_text(encoding='utf-8').splitlines()]
    gold={r['sample_id']:r['answer'] for r in map(json.loads,(ROOT/'data/private_gold/development.jsonl').read_text(encoding='utf-8').splitlines())}
    unique={}
    errors=[]
    for row in rows:
        game,s=row['game_type'],row['game_state'];validate_state(game,s)
        unique[(game,json.dumps(s,sort_keys=True))]=s
        if row['task_type']=='identification': expected={'rule_ids':['R3']}
        else:
            calc=ledger(game,s)
            expected={k:v for k,v in calc.items() if (k=='component')==(row['task_type']=='single')}
        if gold[row['sample_id']]!=expected: errors.append(row['sample_id'])
    # The values below are explicit human annotation conventions, not graph predictions.
    # R1/R2/R3 are printed paragraphs, not uniformly atomic effects.
    annotations={'public_goods':{'effect_atoms':None,'depth':None,'condition_tests':2,'coupled_pairs':1},
                 'trust':{'effect_atoms':None,'depth':None,'condition_tests':1,'coupled_pairs':1},
                 'ultimatum':{'effect_atoms':None,'depth':None,'condition_tests':2,'coupled_pairs':1}}
    counts=Counter(r['game_type'] for r in rows)
    report={'kind':'offline_benchmark_audit','source_sha256':hashlib.sha256(public.read_bytes()).hexdigest(),
      'records':len(rows),'unique_ids':len({r['sample_id'] for r in rows}),
      'game_counts':dict(counts),'templates':len({r['rule_template_id'] for r in rows}),
      'distinct_rule_texts':len({tuple(r['natural_language_rules']) for r in rows}),
      'unique_game_states':len(unique),'task_counts':dict(Counter(r['task_type'] for r in rows)),
      'exact_public_duplicate_count':len(rows)-len({json.dumps(r,sort_keys=True,ensure_ascii=False) for r in rows}),
      'paragraph_count_distribution':dict(Counter(len(r['natural_language_rules']) for r in rows)),
      'semantic_problem_duplicates':len(rows)-len({(r['game_type'],r['rule_template_id'],json.dumps(r['game_state'],sort_keys=True),r['task_type']) for r in rows}),
      'structure_annotation_convention':'Manually read text predicates and coupled participant pair. Atomic effects and graph depth unknown: v0.1 has no validated atomic IR/graph annotations.',
      'structure_annotations':annotations,'ledger_mismatches':errors,'independent_validation':'ledger imports neither runtime nor reference'}
    dest=ROOT/'results/benchmark_audit';dest.mkdir(parents=True,exist_ok=True)
    (dest/'v0.1.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))
if __name__=='__main__': main()
