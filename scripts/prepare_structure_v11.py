"""Limited V1.1 preparation; no target reference parser or network client."""
import copy,json,hashlib,sys,statistics,re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.structure_retrieval_v11 import StructureRetriever,extract
from src.fewshot_retrieval import public_question,present
from scripts.structure_v11_semantic_audit import compare,coverage,focus
from scripts.tokenize_structure_offline import VocabularyTokenizer,rendered
V1=ROOT/'results/structure_retrieval_v1';OUT=ROOT/'results/structure_retrieval_v11'
BANK=ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl'
def jl(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def dump(n,x):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lines(n,x):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x),encoding='utf8')

def main():
    if (OUT/'freeze_manifest.json').exists():raise SystemExit('V1.1 sealed; do not overwrite')
    OUT.mkdir(parents=True,exist_ok=True)
    before={p.relative_to(ROOT).as_posix():sha(p) for p in V1.rglob('*') if p.is_file()}
    for p,h in read(V1/'freeze_manifest.json')['files'].items():
        assert sha(ROOT/p)==h;before[p]=h
    dump('preservation_before.json',before)
    bank=jl(BANK);byid={e['example_id']:e for e in bank}
    # The selector cannot see this renderer's answers/verification or source IDs.
    candidates=[{k:e[k] for k in ('example_id','task_type','question')} for e in bank]
    retriever=StructureRetriever(candidates)
    newbank=[]
    for e in bank:
        n=copy.deepcopy(e);n['retrieval_metadata_v11']=extract(e['question'],e['task_type']);newbank.append(n)
    lines('example_bank_structure_v11.jsonl',newbank)
    targets=jl(ROOT/'results/fewshot_pilot_v21/public_targets.jsonl')+jl(V1/'development_public.jsonl')
    old={r['sample_id']:r for r in jl(V1/'retrieval_all132.jsonl')}
    qmap={s['sample_id']:s for s in targets};selections=[];audits=[];blind=[];mapping=[]
    for s in targets:
        sid=s['sample_id'];q=public_question(s);task=s['task_type']
        choices={m:retriever.retrieve(q,task,m) for m in ('F1','F2','F3')}
        assert choices['F1']==old[sid]['selections']['F1'] and choices['F2']==old[sid]['selections']['F2']
        ids=lambda rows:[x['example_id'] for x in rows]
        baseline=ids(choices['F2']);prior=ids(old[sid]['selections']['F3']);revised=ids(choices['F3'])
        selected=dict(F2=baseline,F3_V1=prior,F3_V11=revised)
        selections.append(dict(sample_id=sid,panel=old[sid]['panel'],task_type=task,selections=choices,previous_F3_ids=prior,previous_set_changed=old[sid]['set_changed'],V11_F2_set_changed=set(baseline)!=set(revised),V11_V1_set_changed=set(prior)!=set(revised)))
        left=[byid[i] for i in baseline];right=[byid[i] for i in revised];prev=[byid[i] for i in prior]
        cv=coverage(q,task,bank,selected)
        # Audit all 132 existing questions, hence all 53 priority cases, all 60
        # T3 cases, and all unchanged controls/order cases are covered.
        a=dict(sample_id=sid,panel=old[sid]['panel'],task_type=task,priority_original_changed53=old[sid]['set_changed'],target_public=q,selected=selected,
            V1_vs_F2=compare(q,task,left,prev),V11_vs_F2=compare(q,task,left,right),V11_vs_V1=compare(q,task,prev,right),coverage=cv,
            candidate_public_evidence={i:byid[i]['question'] for i in sorted(set(baseline+prior+revised))},
            feature_issue='Observed requested-clause mismatch despite an exact candidate' if task=='single' and cv['exact_candidates'] and cv['retrieval_miss']['F3_V1'] else 'Not uniquely attributed; library/retrieval/encoding can coexist',
            historical_model_correctness_used=False,target_reference_used=False)
        audits.append(a)
        import random
        order=['F2','F3_V1','F3_V11'];random.Random(20261222+int(digest(sid)[:8],16)).shuffle(order)
        pid=digest(sid)[:12];blind.append(dict(packet_id=pid,target=q,candidates={str(i+1):[dict(question=byid[x]['question']) for x in selected[m]] for i,m in enumerate(order)},scores_hidden=True,algorithm_names_hidden=True,review_status='PENDING_INDEPENDENT_HUMAN'))
        mapping.append(dict(packet_id=pid,sample_id=sid,mapping={str(i+1):m for i,m in enumerate(order)}))
    lines('retrieval_all132.jsonl',selections);lines('semantic_review_all132.jsonl',audits)
    lines('priority53_review.jsonl',[a for a in audits if a['priority_original_changed53']])
    lines('blind_public_review_packets.jsonl',blind);lines('blind_mapping_separate.jsonl',mapping)
    (OUT/'development_public.jsonl').write_bytes((V1/'development_public.jsonl').read_bytes())
    jobs=copy.deepcopy(jl(V1/'jobs_frozen_disabled.jsonl'));newchoices={r['sample_id']:r['selections'] for r in selections}
    for j in jobs:
        if j['method']!='F3':continue
        ids=[x['example_id'] for x in newchoices[j['sample_id']]['F3']]
        j['example_ids']=ids
        j['payload']['messages'][1]['content']='以下为两个已解示例：\n'+'\n'.join(present(byid[i],True) for i in ids)
        j['payload_sha256']=digest(j['payload'])
    lines('jobs_frozen_disabled.jsonl',jobs)
    changed=[a['job_id'] for a,b in zip(jobs,jl(V1/'jobs_frozen_disabled.jsonl')) if a['payload']!=b['payload']]
    assert all(j['method']=='F3' for j in jobs if j['job_id'] in changed)
    # Metadata-only GGUF tokenizer, unchanged pinned implementation.
    path=Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6'
    tok=VocabularyTokenizer(path);cache=read(V1/'offline_vocabulary_tokenizer_calibration.json');checks=[]
    originaljobs={j['job_id']:j for j in jl(ROOT/'results/fewshot_pilot_v21/jobs_frozen.jsonl')}
    for c in cache['checks']:
        text=present(byid[c['id']],True) if c['id'] in byid else rendered(originaljobs[c['id']]['payload'])
        n=len(tok.encode(text));checks.append(dict(id=c['id'],expected=c['expected'],actual=n,match=n==c['expected']))
    assert len(checks)==216 and all(c['match'] for c in checks)
    dump('tokenizer_calibration.json',dict(checks=checks,all_match=True,tensors_read=0,services_started=0,model_generations=0))
    measured=[dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=len(tok.encode(rendered(j['payload'])))) for j in jobs]
    assert all(x['input_tokens']+8192+256<=16384 for x in measured)
    lines('exact_input_token_measurements.jsonl',measured)
    c=copy.deepcopy(read(V1/'experiment_config.json'));c.update(version='structure-retrieval-v1.1',enabled=False,readiness=False,approval='WAIT_USER_CONFIRMATION',blockers=['limited public-clause audit is not independent human validation','substantial missing structural coverage','nested condition/dependency scope remains Unknown'])
    dump('experiment_config.json',c)
    (OUT/'inherited_experiment_plan.md').write_bytes((V1/'f0_f3_frozen_experiment_plan.md').read_bytes())
    dump('data_and_payload_audit.json',dict(development_public_sha256=sha(OUT/'development_public.jsonl'),V1_public_sha256=sha(V1/'development_public.jsonl'),panel_identical=True,original_reference_path='results/structure_retrieval_v1/offline_reference/gold.jsonl',reference_content_parsed=False,bank_size=108,new_bank_examples=0,F0_F1_F2_payloads_byte_semantics_unchanged=True,F3_changed_payload_ids=changed,job_order_unchanged=True,model_and_options_unchanged=True,alpha=.5,formal_calls=0))
    summary={}
    for label,subset in [('all132',audits),('original_changed53',[a for a in audits if a['priority_original_changed53']]),('unchanged79',[a for a in audits if not a['priority_original_changed53']]),('T3_all60',[a for a in audits if a['task_type']=='combined'])]:
        summary[label]=dict(n=len(subset),V1_vs_F2=dict(Counter(a['V1_vs_F2']['verdict'] for a in subset)),V11_vs_F2=dict(Counter(a['V11_vs_F2']['verdict'] for a in subset)),V11_vs_V1=dict(Counter(a['V11_vs_V1']['verdict'] for a in subset)),coverage=dict(Counter(a['coverage']['status'] for a in subset)))
    summary.update(changed_payloads=len(changed),max_input_tokens=max(r['input_tokens'] for r in measured),new_F2_F3_set_differences=sum(s['V11_F2_set_changed'] for s in selections),V1_F3_V11_F3_set_differences=sum(s['V11_V1_set_changed'] for s in selections),new_model_calls=0)
    dump('review_summary.json',summary)
    assert all(sha(ROOT/p)==h for p,h in before.items())
    dump('preservation_after.json',dict(checked=len(before),all_match=True,V1_directory_unchanged=True))
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
