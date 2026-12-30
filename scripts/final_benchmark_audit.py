"""OFFLINE final distribution, overlap, and finite semantic-witness audit.

Does not regenerate or enlarge the candidate dataset. Witness payoffs stay
private and are never runtime verification feedback.
"""
from collections import Counter,defaultdict
from itertools import combinations
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_formal_candidate import GAMES,state_rows,reference,ledger,template
from scripts.phase1_v04_templates import annotate

def read(path):return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]
def write(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def signature(r):
    return json.dumps({k:r[k] for k in ('natural_language_rules','game_state','question','participants','answer_format')},ensure_ascii=False,sort_keys=True)

def universal(game,rng):
    if game=='public_goods':
        s=dict(eA=rng.randint(8,14),eB=rng.randint(8,14),m_num=3,m_den=2);s.update(cA=rng.randint(0,s['eA']),cB=rng.randint(0,s['eB']),threshold=rng.randint(0,20),bonus=rng.randint(1,4))
    elif game=='trust':
        s=dict(eA=rng.randint(8,14),eB=rng.randint(0,6),m=rng.randint(2,3));s['sent']=rng.randint(0,s['eA']);s.update(returned=rng.randint(0,s['m']*s['sent']),threshold=rng.randint(0,30),bonus=rng.randint(1,4),fee=rng.randint(1,4))
    elif game=='ultimatum':
        pot=rng.randint(8,14);s=dict(pot=pot,offer=rng.randint(0,pot),accept=rng.choice([False,True]),outsideA=rng.randint(0,3),outsideB=rng.randint(0,3),minimum=rng.randint(0,pot),fee=rng.randint(1,4))
    elif game=='prisoners_dilemma':
        shift=rng.randint(0,4);s=dict(aA=rng.choice(['C','D']),aB=rng.choice(['C','D']),T=5+shift,R=3+shift,P=1+shift,S=shift,bonus=rng.randint(1,4),fine=rng.randint(1,4))
    elif game=='dictator':
        e=rng.randint(8,14);s=dict(endowment=e,gift=rng.randint(0,e),threshold=rng.randint(0,e),bonus=rng.randint(1,4),m=rng.randint(2,4))
    else:s={k+p:rng.randint(0,12 if k=='bid' else 15) for k in ('bid','value') for p in ('A','B','C')}
    s.update(settle_threshold=rng.randint(0,20),transfer_cap=rng.randint(1,5),tax_num=1,tax_den=rng.randint(2,4),settle_minimum=rng.randint(0,10),settle_grant=rng.randint(1,4),match_num=rng.randint(1,2),match_den=2,settle_fee=rng.randint(1,5))
    return s

def main():
    folder=ROOT/'data/formal_candidate_v05';rows=read(folder/'samples.jsonl');gold=read(ROOT/'data/private_gold/formal_candidate_v05.jsonl');gl={r['sample_id']:r for r in gold};pairs=read(ROOT/'data/private_gold/formal_v05_contrast_gold.jsonl');selected=read(ROOT/'configs/formal_v05/samples.jsonl');meta=json.loads((ROOT/'data/private_gold/formal_v05_structural_signatures.json').read_text(encoding='utf-8'));ml={r['template_id']:r for r in meta}
    groups=defaultdict(set)
    for r in rows:groups[r['group_id']].add(r['split'])
    dev=[r for r in rows if r['split']=='development'];test=[r for r in rows if r['split']!='development'];core=[r for r in test if r['task_type'] in ('identification','single','combined')];diagnostic=[r for r in test if r['task_type'] not in ('identification','single','combined')]
    pairids={p[k] for p in pairs for k in ('left','right')};lookup={r['sample_id']:r for r in rows};evalpairs=[p for p in pairs if all(lookup[p[k]]['split']!='development' for k in ('left','right'))]
    pair_overlap=Counter('same_split' if lookup[p['left']]['split']==lookup[p['right']]['split'] else lookup[p['left']]['split']+'->'+lookup[p['right']]['split'] for p in pairs)
    groupkeys={g:next(iter(s)) for g,s in groups.items() if len(s)==1}
    assert len(groupkeys)==len(groups)
    assert len({signature(r) for r in rows})==len(rows)
    assert not ({r['group_id'] for r in dev}&{r['group_id'] for r in test})
    assert all(r['sample_id'] in {x['sample_id'] for x in test} for r in selected)
    # The operational difficulty strata are fixed from template features before
    # formal results, not calibrated labels of actual model difficulty.
    def complexity(r):
        x=ml[r['rule_template_id']]
        return 'base_low' if x['dependency_depth']<=3 and x['payoff_atom_count']<=8 else 'composed_medium' if x['dependency_depth']<=4 else 'composed_high'
    rng=random.Random(20261217);witnesses=[];unresolved=[];checked=0
    for game in GAMES:
        states=[universal(game,rng) for _ in range(160)];fields={v:set(state_rows(game,v)[0]) for v in range(10)};templates={v:template(game,v) for v in range(10)}
        for va,vb in combinations(range(10),2):
            found=None
            for index,s in enumerate(states):
                a={k:s[k] for k in fields[va]};b={k:s[k] for k in fields[vb]};pa=reference(game,va,a);pb=reference(game,vb,b);checked+=2
                if pa!=pb:
                    for v,st,pay in ((va,a,pa),(vb,b,pb)):
                        event,_=ledger(game,v,st);_,_,annotation=annotate(templates[v],st,'A')
                        if pay!=event or pay!=annotation:raise AssertionError('Semantic witness crosscheck disagreement')
                    found=dict(game_type=game,left_template=f'{game}-v{va}',right_template=f'{game}-v{vb}',candidate_index=index,left_state=a,right_state=b,left_payoffs={k:str(x) for k,x in pa.items()},right_payoffs={k:str(x) for k,x in pb.items()},closed_form_event_annotation_agree=True);break
            if found:witnesses.append(found)
            else:unresolved.append([game,va,vb])
    private=ROOT/'data/private_gold/formal_v05_semantic_witnesses.json';write(private,witnesses)
    stat=dict(candidate_questions=len(rows),candidate_groups=len(groups),development_questions=len(dev),development_groups=len({r['group_id'] for r in dev}),heldout_questions=len(test),heldout_groups=len({r['group_id'] for r in test}),heldout_core_questions=len(core),heldout_auxiliary_diagnostic_questions=len(diagnostic),formal_selected_questions=len(selected),formal_selected_core_questions=sum(r['task_type'] in ('identification','single','combined') for r in selected),formal_selected_diagnostic_questions=sum(r['task_type'] not in ('identification','single','combined') for r in selected),contrast_relation_count=len(pairs),unique_contrast_member_questions=len(pairids),contrast_members_development=sum(lookup[s]['split']=='development' for s in pairids),contrast_members_heldout=sum(lookup[s]['split']!='development' for s in pairids),heldout_pair_relations=len(evalpairs),contrast_pair_split_relationships=dict(pair_overlap),by_game=dict(Counter(r['game_type'] for r in rows)),by_task=dict(Counter(r['task_type'] for r in rows)),by_split=dict(Counter(r['split'] for r in rows)),by_template=dict(Counter(r['rule_template_id'] for r in rows)),group_by_split=dict(Counter(groupkeys.values())),difficulty_by_record=dict(Counter(complexity(r) for r in rows)),depth_by_template=dict(Counter(str(r['dependency_depth']) for r in meta)),depth_by_record=dict(Counter(str(ml[r['rule_template_id']]['dependency_depth']) for r in rows)),interactions_by_template=dict(Counter(x for r in meta for x in r['interaction_types'])),interactions_by_record=dict(Counter(x for r in rows for x in ml[r['rule_template_id']]['interaction_types'])),contrast_by_kind=dict(Counter(p['kind'] for p in pairs)),contrast_by_relation=dict(Counter(p['expected_relation'] for p in pairs)),dataset_sha256=hashlib.sha256((folder/'samples.jsonl').read_bytes()).hexdigest(),exact_duplicate_questions=0,split_group_overlap=0,within_game_template_pairs=270,pairs_with_non_equivalence_witness=len(witnesses),unresolved_pairs=unresolved,witness_search_reference_executions=checked,witness_seed=20261217,semantics_limit='270 pairwise existence witnesses within six domains, not 60 independent economic mechanisms or universal NLP correctness; across-game domains are not identified as the same function',difficulty_limit='Predeclared structural strata, not empirical model difficulty ratings',partition_note='Core and auxiliary heldout categories are disjoint. Contrast membership overlaps them; relation count is not a disjoint question partition. All formal-selected questions are a subset of heldout.')
    out=ROOT/'results/benchmark_final_audit_v05';out.mkdir(exist_ok=True);write(out/'final_quality_statistics.json',stat)
    print(json.dumps({k:stat[k] for k in ('candidate_questions','development_questions','heldout_questions','heldout_core_questions','heldout_auxiliary_diagnostic_questions','formal_selected_questions','formal_selected_core_questions','formal_selected_diagnostic_questions','unique_contrast_member_questions','heldout_pair_relations','pairs_with_non_equivalence_witness','unresolved_pairs')},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
