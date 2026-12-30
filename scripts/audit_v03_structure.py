"""Recover v0.3 structural annotations without changing its records or answers."""
import copy
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_games import GAMES,states as old_states
from scripts.phase1_oracle import reference as old_reference
from scripts.phase1_v04_templates import template,annotate
from scripts.audit_template_diversity import metadata,dag_isomorphic

def main():
    rows=[];checks=0
    for game in GAMES:
        for v in range(3):
            t=copy.deepcopy(template(game,v))
            if game=='public_goods' and v==1:
                for r in t['rules']:
                    if r['role'].startswith('bonus_'):r['condition']='cA+cB>=threshold'
            if game=='trust' and v==1:
                for r in t['rules']:
                    if r['role']=='bonus_B':r['condition']='returned>=threshold'
            if game=='ultimatum' and v==2:
                t['rules']=[r for r in t['rules'] if r['role']!='minimum_B'];t['condition']='accept'
                for r in t['rules']:
                    if r['role']=='accepted_B':r['condition']='accept'
            for s in old_states(game,v):
                assert annotate(t,s,'A')[2]==old_reference(game,v,s)['payoffs'];checks+=1
            rows.append(metadata(t))
    groups=[]
    for row in rows:
        for g in groups:
            if dag_isomorphic(row,g[0]) is not None:g.append(row);break
        else:groups.append([row])
    unique=lambda key:len({json.dumps(r[key],sort_keys=True) for r in rows})
    result=dict(version='v0.3 semantic reconstruction using v0.4 single-recipient granularity for comparison ONLY',
                unchanged_old_state_checks=checks,template_ids=18,full_rule_AST_sets_including_helpers=unique('full_rule_AST_signature'),
                ledger_expression_AST_sets=unique('formula_AST_signature'),condition_AST_sets=unique('condition_AST_signature'),
                exact_data_DAG_classes=len(groups),action_influence_graphs=unique('cross_participant_action_influence_edges'),
                groups=[[r['template_id'] for r in g] for g in groups],templates=rows,
                warning='These reconstructed annotations are not original v0.3 numbered blocks; semantic function independence is not proven.')
    (ROOT/'results/phase1_v04_audit/v03_structure_reconstruction.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('templates','groups')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
