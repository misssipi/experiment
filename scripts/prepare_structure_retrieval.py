"""OFFLINE preparation. No model clients or service startup.
Run --generate separately; selector process never reads target references.
"""
import copy, hashlib, json, random, re, statistics, sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fewshot_retrieval import public_question, present
from src.structure_retrieval import extract, StructureRetriever
from src.envelope_prompt import messages, schema
OUT=ROOT/'results/structure_retrieval_v1';PILOT=ROOT/'results/fewshot_pilot_v21'
if '--output-dir' in sys.argv:
    OUT=(ROOT/sys.argv[sys.argv.index('--output-dir')+1]).resolve()
    OUT.relative_to(ROOT)  # Reproduction output must remain in the workspace.
BANK=ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl'
GAMES=('public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction')
TASKS=('identification','single','combined');SEED=20261222
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def dump(n,x):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lines(n,rs):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs),encoding='utf8')
def md(n,s):(OUT/n).write_text(s+'\n',encoding='utf8')
def signature(s):return digest({'rules':sorted(r['text'] for r in s['natural_language_rules']),'state':s['game_state']})

def generate():
    from scripts.build_formal_candidate import template,state_rows,validate
    from scripts.audit_fewshot_feasibility import computations,expected
    proto=jl(ROOT/'data/benchmark_v1/development.jsonl')[0];rows=[];golds=[]
    for gi,game in enumerate(GAMES):
        for i,v in enumerate((1,2,4,5,6,7,8,9)):
            t=template(game,v);s=copy.deepcopy(state_rows(game,v)[i%6]);delta=401+gi*31+i*13
            if game in ('public_goods','trust'):s['eA']+=delta;s['eB']+=delta+2
            elif game=='ultimatum':s['pot']+=delta
            elif game=='dictator':s['endowment']+=delta
            elif game=='prisoners_dilemma':
                for k in ('T','R','P','S'):s[k]+=delta
            else:
                for k in ('valueA','valueB','valueC'):s[k]+=delta
            validate(game,v,s);rng=random.Random(SEED+gi*100+i)
            ids=rng.sample([f'R{j:03}' for j in range(1,300)],len(t['rules']))
            natural=[dict(rule_id=rid,text=r['text']) for rid,r in zip(ids,t['rules'])];rng.shuffle(natural)
            gid=f'srdev-{game}-g{i:02}';target=t['participants'][i%len(t['participants'])]
            atoms=[r for r in t['rules'] if r['target'] is not None];atom=atoms[i%len(atoms)]
            rid=next(x['rule_id'] for x in natural if x['text']==atom['text'])
            qs={'combined':'计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。','identification':f'目标参与者为{target}。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。','single':f'仅计算编号规则{rid}本身在当前状态下的记账金额；未触发或被覆盖时回答0，扣减项用负数。不要求该主体最终净收益。'}
            for task in (('combined','identification') if i%2==0 else ('combined','single')):
                r=dict(sample_id=gid+'-'+task,group_id=gid,game_type=game,rule_template_id=t['template_id'],task_type=task,split='development',dataset_version='structure-dev-v1',generation_seed=SEED,wording_id='canonical',natural_language_rules=natural,participants=t['participants'],game_state=s,question=qs[task],answer_format={p:'exact number or fraction string' for p in t['participants']} if task=='combined' else ('JSON array of unique rule IDs' if task=='identification' else 'exact number or fraction string'),public_constraints=t['background']+' '+proto['public_constraints'])
                _,claims,totals,events=computations(r)
                rows.append(r);golds.append(dict(sample_id=r['sample_id'],answer=expected(r,claims,totals),group_id=gid,claims=claims,event_trace=events))
    assert len(rows)==96
    lines('development_public.jsonl',rows);lines('offline_reference/gold.jsonl',golds)
    dump('deterministic_validation.json',dict(questions=96,state_groups=48,all_three_payoff_implementations_agree=True,human_review='PENDING',counts=dict(Counter(r['game_type']+'/'+r['task_type'] for r in rows))))

def isolation(rows,bank):
    historical=[];sources=[]
    paths=[ROOT/'data/benchmark_v1/development.jsonl',PILOT/'public_targets.jsonl']
    for folder in ('enhancement_phase1_v1','lightweight_thinking_v1','lightweight_screening_v1','lightweight_screening_v2','lightweight_screening_v3'):
        paths.extend(p for p in (ROOT/'results'/folder).glob('*.jsonl') if any(w in p.name for w in ('public','instances')))
    for p in sorted(set(paths)):
        rs=[r for r in jl(p) if 'natural_language_rules' in r and 'game_state' in r]
        historical+=rs;sources.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),rows=len(rs)))
    historical += [dict(e['question'],sample_id=e['example_id'],group_id=e['source_state_group_id'],rule_template_id=e['source_template_id']) for e in bank]
    overlap={}
    for key in ('sample_id','group_id','rule_template_id'):
        used={r.get(key) for r in historical};overlap[key]=sum(r.get(key) in used for r in rows)
    overlap['rules_state_signature']=sum(signature(r) in {signature(h) for h in historical} for r in rows)
    usedq={digest(public_question(r)) for r in historical};overlap['full_public_question']=sum(digest(public_question(r)) in usedq for r in rows)
    textsets=[{r['text'] for r in s['natural_language_rules']} for s in historical];details=[]
    for s in rows:
        a={r['text'] for r in s['natural_language_rules']}
        details.append(dict(sample_id=s['sample_id'],max_rule_text_jaccard=max(len(a&b)/len(a|b) for b in textsets),group_id=s['group_id'],template=s['rule_template_id']))
    dump('data_isolation_audit.json',dict(sources=sources,overlap=overlap,details=details,templates_all_reused_from_original_generator=True,not_final_test=True,historical_gold_exposure_2419_retained=True,private_gold_opened_this_round=False,limitation='Public manifest audit; no unseen semantic-family claim.'))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'freeze_manifest.json').exists():
        raise SystemExit('Sealed output: use --output-dir results/<new-reproduction-directory>')
    if '--generate' in sys.argv:generate();return
    before={}
    for folder in ('fewshot_pilot_v21','fewshot_feasibility_v1','fewshot_feasibility_v2','fewshot_feasibility_v21','enhancement_phase1_v1'):
        for p in (ROOT/'results'/folder).rglob('*'):
            if p.is_file():before[p.relative_to(ROOT).as_posix()]=sha(p)
    dump('preservation_before.json',before);bank=jl(BANK);newbank=[];changes=[]
    for e in bank:
        f=extract(e['question'],e['task_type']);n=copy.deepcopy(e)
        n.update(rule_features=f['present'],skill_tags=f['skills'],public_rule_features=f['evidence'],retrieval_metadata=f)
        exempt=('rule_features','skill_tags','public_rule_features','retrieval_metadata')
        assert {k:v for k,v in n.items() if k not in exempt}=={k:v for k,v in e.items() if k not in exempt}
        newbank.append(n);changes.append(dict(example_id=e['example_id'],old_rule_features=e['rule_features'],new_rule_features=f['present'],old_skills=e['skill_tags'],new_skills=f['skills'],required=f['required'],unknown=f['unknown'],evidence=f['evidence']))
    lines('example_bank_structure_v1.jsonl',newbank);lines('label_change_audit.jsonl',changes)
    cached={x['example_id']:x['V21_present_tokens'] for x in read(ROOT/'results/fewshot_feasibility_v21/tokenizer_measurements_v21.json')['examples']}
    assert all(cached[e['example_id']]<=1400 for e in bank)
    dump('shared_candidate_budget.json',dict(candidates=108,max_single_example=max(cached.values()),max_two_examples_with_boundary_allowance=2832,max_input_tokens=7936,target_tokens='NA',same_pool_all_methods=True,no_length_matching_claim=True,source='cached V2.1 exact GGUF tokenizer; immutable rendering'))
    candidates=[{k:e[k] for k in ('example_id','task_type','question')} for e in bank]
    retriever=StructureRetriever(candidates);byid={e['example_id']:e for e in bank}
    old=jl(PILOT/'public_targets.jsonl');new=jl(OUT/'development_public.jsonl');isolation(new,bank)
    selections=[];packets=[];key=[];jobs=[];tokenrows=[]
    freeze=read(PILOT/'final_freeze_manifest.json');frozenjob=jl(PILOT/'jobs_frozen.jsonl')[0]
    for panel,rows in [('pilot36',old),('development96',new)]:
        for s in rows:
            choices={m:retriever.retrieve(public_question(s),s['task_type'],m) for m in ('F1','F2','F3')}
            changed={x['example_id'] for x in choices['F2']}!={x['example_id'] for x in choices['F3']}
            selections.append(dict(panel=panel,sample_id=s['sample_id'],task_type=s['task_type'],features=extract(public_question(s),s['task_type']),selections=choices,set_changed=changed))
            order=['F2','F3'];random.Random(SEED+int(digest(s['sample_id'])[:8],16)).shuffle(order);pid=digest(s['sample_id'])[:12]
            packets.append(dict(packet_id=pid,target=public_question(s),pairs={side:[dict(example_id=x['example_id'],question=byid[x['example_id']]['question']) for x in choices[m]] for side,m in zip(('A','B'),order)},review_status='PENDING',rubric=['condition semantics','accounting scope','override vs addition','precedence scope','dataflow and composition'],verdict='Unknown'))
            key.append(dict(packet_id=pid,sample_id=s['sample_id'],mapping=dict(zip(('A','B'),order))))
            if panel=='pilot36':continue
            for m in ('F0','F1','F2','F3'):
                base=messages(s,'direct');ids=[]
                if m!='F0':
                    ids=[x['example_id'] for x in choices[m]];block='以下为两个已解示例：\n'+'\n'.join(present(byid[i],True) for i in ids)
                    base=[base[0],dict(role='user',content=block),base[1]]
                payload=copy.deepcopy(frozenjob['payload']);payload.update(messages=base,format=schema(s))
                rendered=''.join('<|im_start|>'+x['role']+'\n'+x['content']+'<|im_end|>\n' for x in base)+'<|im_start|>assistant\n<think>\n';bound=len(rendered.encode('utf8'))
                tokenrows.append(dict(sample_id=s['sample_id'],method=m,utf8_bytes=bound,actual_input_tokens=None,conservative_byte_upper_bound=bound,context_fit_certified=bound+8192+256<=16384))
                jobs.append(dict(job_id=s['sample_id']+'__'+m,sample_id=s['sample_id'],group_id=s['group_id'],rule_template_id=s['rule_template_id'],task_type=s['task_type'],method=m,example_ids=ids,payload=payload,payload_sha256=digest(payload)))
    lines('retrieval_all132.jsonl',selections);lines('blind_review_packets.jsonl',packets);lines('review_mapping_separate.jsonl',key)
    targetorder=list(new);random.Random(SEED).shuffle(targetorder);lookup={(j['sample_id'],j['method']):j for j in jobs}
    orders=[('F0','F1','F3','F2'),('F1','F2','F0','F3'),('F2','F3','F1','F0'),('F3','F0','F2','F1')]
    jobs=[lookup[s['sample_id'],m] for i,s in enumerate(targetorder) for m in orders[i%4]]
    lines('jobs_frozen_disabled.jsonl',jobs);lines('input_length_audit.jsonl',tokenrows)
    stats={p:dict(total=sum(x['panel']==p for x in selections),changed=sum(x['panel']==p and x['set_changed'] for x in selections)) for p in ('pilot36','development96')};dump('retrieval_comparison_summary.json',stats)
    costs=read(PILOT/'scored_rows.json');timing={}
    for m in ('F0','F1','F2','F3'):
        source='P0' if m=='F0' else 'P2'
        timing[m]=sum(statistics.mean(r['wall_seconds'] for r in costs if r['method']==source and r['task_type']==task)*sum(s['task_type']==task for s in new) for task in TASKS)
    dump('budget_and_time.json',dict(actual_tokens_available=False,reason='No tokenizer service starts; byte counts are not actual tokens',total_seconds_proxy=timing,total_hours=sum(timing.values())/3600,stress_hours=[sum(timing.values())/3600*x for x in (1.5,2)],paid_api_cost_cny=0,electricity_cost='Unknown; no power/tariff measurements',calls_planned=384,calls_executed=0,output_cap=8192,thinking_tokens='NA',certified_by_byte_bound=sum(r['context_fit_certified'] for r in tokenrows)))
    dump('experiment_config.json',dict(enabled=False,approval='WAIT_USER_EXPLICIT_CONFIRMATION',readiness=False,seed=SEED,alpha=.5,model_digest=freeze['model_digest'],options=freeze['options'],thinking=True,groups=['F0','F1','F2','F3'],calls=384,common_context=16384,max_input_tokens=7936,fixed_examples=2,retry_answer_repair=False,blockers=['semantic review pending','exact token counts pending; no service launched','public extractor coverage limited']))
    assert all(sha(ROOT/p)==h for p,h in before.items())
    dump('preservation_after.json',dict(checked=len(before),all_match=True,original_bank_sha256=sha(BANK),new_model_calls=0,network_calls=0,services_started=0))
    print(json.dumps(dict(comparison=stats,jobs=len(jobs),preserved=len(before)),ensure_ascii=False))

if __name__=='__main__':main()
