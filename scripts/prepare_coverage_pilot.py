"""Prepare G0-G3 on an objective 24-T3 subset; no inference or target Gold.
Run only after the separate own-example builder has finished.
"""
import copy,json,hashlib,random,statistics,sys,re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fewshot_retrieval import public_question,present
from src.structure_retrieval_v11 import StructureRetriever
from src.envelope_prompt import messages,schema
from scripts.tokenize_structure_offline import VocabularyTokenizer,rendered
from scripts.structure_v11_semantic_audit import coverage
OUT=ROOT/'results/coverage_fewshot_v1';OLD=ROOT/'results/structure_retrieval_v1'
BANK=ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl'
GAMES=('public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction');SEED=2026122203
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def dump(n,x):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lines(n,rows):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')

def public_family(q):
    text=' '.join(r['text'] for r in q['natural_language_rules'])
    for name,pat in [('redistribution',r'levy_pool'),('peer_dependency',r'其他评测参与者各自正的base快照'),('tax_then_grant',r'先按正的base快照征税'),('grant_then_tax',r'先加补助，再'),('whole_replacement',r'全部基础净收益由'),('external_compensation',r'来源是外部机构，并非A直接转入B')]:
        if re.search(pat,text):return name
    return 'base_mechanism'

def selection_plan():
    # Before panel load: balanced, fixed public-family strata, with no retrieval
    # output, expected benefit, answer or model-error input.
    return {game:['base_mechanism','redistribution' if i%2==0 else 'peer_dependency','tax_then_grant' if i%2==0 else 'grant_then_tax','whole_replacement' if i%2==0 else 'external_compensation'] for i,game in enumerate(GAMES)}

def select_panel(rows,plan):
    picked=[];audit=[]
    for game in GAMES:
        candidates=[s for s in rows if s['game_type']==game and s['task_type']=='combined']
        assert len(candidates)==8
        for family in plan[game]:
            pool=[s for s in candidates if public_family(public_question(s))==family]
            if not pool:raise ValueError('Missing required stratum; no silent relaxation')
            winner=min(pool,key=lambda s:digest(dict(seed=SEED,question=public_question(s))))
            picked.append(winner)
        for s in candidates:
            text=' '.join(r['text'] for r in s['natural_language_rules'])
            audit.append(dict(sample_id=s['sample_id'],game_type=game,group_id=s['group_id'],rule_template_id=s['rule_template_id'],public_family=public_family(public_question(s)),rule_count=len(s['natural_language_rules']),conditional_rule_count=sum(bool(re.search(r'仅当|若|否则|但当',r['text'])) for r in s['natural_language_rules']),has_snapshot='固定快照' in text,selected=s in picked,objective_key=digest(dict(seed=SEED,question=public_question(s))),reason='Fixed public-family stratum and minimum seeded public-question hash; no scores used'))
    assert len(picked)==24 and len({s['sample_id'] for s in picked})==24
    return picked,audit

def state_signature(s):return digest(dict(rules=sorted(r['text'] for r in s['natural_language_rules']),state=s['game_state']))

def isolation(new,old):
    paths=[OLD/'development_public.jsonl',ROOT/'results/fewshot_pilot_v21/public_targets.jsonl',ROOT/'data/benchmark_v1/development.jsonl']
    for folder in ('enhancement_phase1_v1','lightweight_thinking_v1','lightweight_screening_v1','lightweight_screening_v2','lightweight_screening_v3'):
        paths.extend(p for p in (ROOT/'results'/folder).glob('*.jsonl') if any(x in p.name for x in ('public','instances')))
    history=[];sources=[]
    for p in paths:
        if not p.exists():continue
        rows=[r for r in jl(p) if 'natural_language_rules' in r and 'game_state' in r];history+=rows;sources.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),rows=len(rows)))
    history += [dict(e['question'],sample_id=e['example_id'],group_id=e['source_state_group_id'],rule_template_id=e['source_template_id']) for e in old]
    target=jl(OLD/'development_public.jsonl');detail=[]
    for e in new:
        q=e['question'];sig=state_signature(q);texts={r['text'] for r in q['natural_language_rules']}
        near=[]
        for s in target:
            b={r['text'] for r in s['natural_language_rules']};sim=len(texts&b)/len(texts|b)
            near.append((sim,s['sample_id']))
        maxsim=max(x[0] for x in near)
        detail.append(dict(example_id=e['example_id'],history_exact_state_rule_matches=[s.get('sample_id') for s in history if state_signature(s)==sig],target_rule_text_jaccard=maxsim,nearest_target_ids=[sid for sim,sid in near if sim==maxsim],target_template_id_reuse=e['source_template_id'] in {s['rule_template_id'] for s in target},source_state_group_collision=e['source_state_group_id'] in {s.get('group_id') for s in history},example_id_collision=e['example_id'] in {s.get('sample_id') for s in history}))
    assert not any(d['history_exact_state_rule_matches'] or d['source_state_group_collision'] or d['example_id_collision'] for d in detail)
    dump('data_isolation_audit.json',dict(sources=sources,details=detail,exact_state_rule_overlaps=0,new_example_ids_groups_unique=True,construction_process_target_access=False,target_answers_parsed=False,all_templates_from_existing_generator=True,semantic_family_independence=False,restriction='Historical public manifest audit, not a claim about every unregistered external run. Template/semantic-near duplicates retained and disclosed.'))

def main():
    if (OUT/'freeze_manifest.json').exists():raise SystemExit('Sealed; do not overwrite')
    assert (OUT/'new_t3_examples.jsonl').exists()
    plan=selection_plan();dump('preselection_plan.json',dict(seed=SEED,plan=plan,stratum_rule='Four per game; alternating distribution/peer, order, replacement/propagation by fixed game order. Base chosen by minimum public-question hash.',target_answer_access=False,historical_correctness_access=False))
    rows=jl(OLD/'development_public.jsonl');picked,audit=select_panel(rows,plan)
    lines('pilot_public24.jsonl',picked);lines('panel_selection_audit48.jsonl',audit)
    old=jl(BANK);new=jl(OUT/'new_t3_examples.jsonl');expanded=old+new
    assert len(old)==108 and len(new)==36 and len({e['example_id'] for e in expanded})==144
    lines('expanded_example_bank144.jsonl',expanded)
    assert expanded[:108]==old
    isolation(new,old)
    original=StructureRetriever([{k:e[k] for k in ('example_id','task_type','question')} for e in old])
    augmented=StructureRetriever([{k:e[k] for k in ('example_id','task_type','question')} for e in expanded]);byid={e['example_id']:e for e in expanded}
    basejob=jl(OLD/'jobs_frozen_disabled.jsonl')[0];choices=[];jobs=[];cover=[]
    for s in picked:
        q=public_question(s);selections=dict(G1=original.retrieve(q,'combined','F2'),G2=augmented.retrieve(q,'combined','F2'),G3=augmented.retrieve(q,'combined','F3'))
        choices.append(dict(sample_id=s['sample_id'],public_family=public_family(q),selections=selections))
        cover.append(dict(sample_id=s['sample_id'],old=coverage(q,'combined',old,{'G1':[r['example_id'] for r in selections['G1']]}),expanded=coverage(q,'combined',expanded,{g:[r['example_id'] for r in es] for g,es in selections.items()})))
        for method in ('G0','G1','G2','G3'):
            payload=copy.deepcopy(basejob['payload']);msgs=messages(s,'direct');ids=[]
            if method!='G0':
                ids=[r['example_id'] for r in selections[method]]
                msgs=[msgs[0],dict(role='user',content='以下为两个已解示例：\n'+'\n'.join(present(byid[i],True) for i in ids)),msgs[1]]
            payload.update(messages=msgs,format=schema(s));jobs.append(dict(job_id=s['sample_id']+'__'+method,sample_id=s['sample_id'],group_id=s['group_id'],rule_template_id=s['rule_template_id'],game_type=s['game_type'],task_type='combined',method=method,example_ids=ids,payload=payload,payload_sha256=digest(payload)))
    lines('retrieval_choices24.jsonl',choices);lines('panel_structural_support_before_after.jsonl',cover)
    targetorder=list(picked);random.Random(SEED).shuffle(targetorder);lookup={(j['sample_id'],j['method']):j for j in jobs}
    orders=[('G0','G1','G3','G2'),('G1','G2','G0','G3'),('G2','G3','G1','G0'),('G3','G0','G2','G1')]
    jobs=[lookup[s['sample_id'],m] for i,s in enumerate(targetorder) for m in orders[i%4]];lines('pilot_jobs_frozen_disabled.jsonl',jobs)
    tok=VocabularyTokenizer(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6')
    cal=read(OLD/'offline_vocabulary_tokenizer_calibration.json');historical={j['job_id']:j for j in jl(ROOT/'results/fewshot_pilot_v21/jobs_frozen.jsonl')};checks=[]
    for c in cal['checks']:
        content=present(byid[c['id']],True) if c['id'] in byid else rendered(historical[c['id']]['payload'])
        n=len(tok.encode(content));checks.append(dict(id=c['id'],expected=c['expected'],actual=n,match=n==c['expected']))
    assert len(checks)==216 and all(c['match'] for c in checks)
    dump('tokenizer_calibration.json',dict(checks=checks,all_match=True,tensor_reads=0,services_started=0,model_calls=0))
    exampletokens=[dict(example_id=e['example_id'],tokens=len(tok.encode(present(e,True))),new=e['example_id'] not in {x['example_id'] for x in old}) for e in expanded];lines('example_token_lengths.jsonl',exampletokens)
    measured=[dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=len(tok.encode(rendered(j['payload'])))) for j in jobs]
    fits=all(r['input_tokens']+8192+256<=16384 for r in measured);lines('input_token_measurements96.jsonl',measured)
    if not fits:raise ValueError('Context budget exceeded; stop rather than replace examples/truncate')
    config=copy.deepcopy(read(ROOT/'results/structure_retrieval_v11/experiment_config.json'))
    config.update(version='coverage-fewshot-pilot-v1',enabled=False,readiness=False,offline_preparation_complete=True,approval='WAIT_USER_EXAMPLE_REVIEW_AND_EXECUTION_CONFIRMATION',calls=96,groups=['G0','G1','G2','G3'],retrieval_alpha=.5,pilot_seed=SEED,blockers=['user review of new reasoning examples and explicit execution confirmation pending'],inherited_384_authorization=False)
    dump('experiment_config.json',config)
    dump('preparation_summary.json',dict(old_examples=108,new_examples=36,total_examples=144,panel_size=24,counts_by_game=dict(Counter(s['game_type'] for s in picked)),jobs=96,max_input_tokens=max(r['input_tokens'] for r in measured),all_fit=fits,model_calls=0,source_public96_sha256=sha(OLD/'development_public.jsonl'),new_example_rule_families=len({e['source_template_id'] for e in new}),old_full_contract_support=dict(Counter(r['old']['status'] for r in cover)),new_full_contract_support=dict(Counter(r['expanded']['status'] for r in cover))))
    print(json.dumps(read(OUT/'preparation_summary.json'),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
