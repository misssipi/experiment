"""Offline, public-only amendment preparation. Never reads keys or Gold files.
Private integrity is inherited from the prior receipt, not rechecked here.
Sampling has no formal outcomes as inputs; completed identities only reduce calls.
"""
from collections import Counter,defaultdict
from contextlib import closing
from decimal import Decimal as D,ROUND_CEILING
from pathlib import Path
import hashlib,json,math,random,sqlite3
ROOT=Path(__file__).resolve().parents[1]
CFG=ROOT/'configs/formal_revision_v3';OUT=ROOT/'results/formal_revision_v3_preflight';SEED=20261215
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def rows(p):return [json.loads(s) for s in (ROOT/p).read_text(encoding='utf-8-sig').splitlines() if s.strip()]
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def save(p,x):
    p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def jsonl(p,rr):
    p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rr),encoding='utf-8')
def identity(r):return r['provider'],r['model'],r['method'],r['sample_id']
def size(r):return sum(len(m['content'].encode('utf-8')) for m in r['messages'])

def units(samples,pairs):
    parent={r['sample_id']:r['sample_id'] for r in samples}
    def find(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    for p in pairs:
        if p['left'] in parent and p['right'] in parent:
            a,b=find(p['left']),find(p['right']);parent[max(a,b)]=min(a,b)
    groups=defaultdict(list)
    for sid in sorted(parent):groups[find(sid)].append(sid)
    return sorted(groups.values())

def subset(samples,pairs,n):
    def features(r):
        return [(k,str(r[k])) for k in ('game_type','task_type','split','rule_template_id')]+[('rule_count',str(len(r['natural_language_rules']))),('participants',str(len(r['participants'])))]
    fs={r['sample_id']:features(r) for r in samples};total=Counter(f for x in fs.values() for f in x);target={f:c*n/len(samples) for f,c in total.items()}
    uu=units(samples,pairs);random.Random(SEED).shuffle(uu);uu=[(u,Counter(f for sid in u for f in fs[sid])) for u in uu];selected=[];counts=Counter()
    weights={'game_type':3,'task_type':4,'split':3,'rule_template_id':2,'rule_count':1,'participants':1}
    while len(selected)<n:
        available=[(sum(weights[f[0]]*(abs(counts[f]-target[f])-abs(counts[f]+v-target[f]))/max(1,target[f]) for f,v in c.items())/len(u),i) for i,(u,c) in enumerate(uu) if len(u)<=n-len(selected)]
        if not available:raise ValueError('Exact intact-pair size infeasible')
        _,i=max(available,key=lambda z:z[0]);u,c=uu.pop(i);selected.extend(u);counts.update(c)
    return sorted(selected)

def calibration():
    dev=rows('configs/cross_model_v4/requests.jsonl')+rows('configs/deepseek_official_compat_v1/requests.jsonl')
    actual=rows('results/cross_model_v4_raw/predictions.jsonl')+rows('results/deepseek_official_compat_v1_raw/predictions.jsonl')
    lookup={(r['model'],r['method'],r['sample_id']):r for r in dev};result={}
    for model in ('qwen3.7-flash-2026-07-15','deepseek-flash','glm-5.1','kimi-k2.6'):
        for method in sorted({r['method'] for r in actual if r['model']==model}):
            aa=[r for r in actual if r['model']==model and r['method']==method];bs=[size(lookup[(model,method,r['sample_id'])]) for r in aa]
            ins=[r['usage']['prompt_tokens'] for r in aa];ots=[r['usage']['completion_tokens'] for r in aa]
            result[(model,method)]=dict(ratio=D(sum(ins))/sum(bs),maxratio=max(D(i)/b for i,b in zip(ins,bs)),outmean=D(sum(ots))/len(ots),p95=D(sorted(ots)[int(.95*(len(ots)-1))]),meanbytes=D(sum(bs))/len(bs))
    return result

def estimate(rr,cal,registry):
    cc=defaultdict(lambda:dict(calls=0,expected=D(0),conservative=D(0),max_reservation=D(0)))
    for r in rr:
        a=cal[(r['model'],r['method'])];p=registry[r['model']];b=D(size(r));scale=max(D(1),b/a['meanbytes'])
        ei=b*a['ratio'];eo=min(D(2048),a['outmean']*scale);ci=b*a['maxratio']*D('1.25')+64;co=min(D(2048),max(a['p95'],a['outmean']*D('1.5'))*scale*D('1.25'))
        c=cc[r['provider']];c['calls']+=1;c['expected']+=(ei*D(p['input_price'])+eo*D(p['output_price']))/1000000
        c['conservative']+=(ci*D(p['reserve_input'])+co*D(p['reserve_output']))/1000000*D('1.1')
        c['max_reservation']=max(c['max_reservation'],((b+1024+8192)*D(p['reserve_input'])+D(2048)*D(p['reserve_output']))/1000000)
    return {p:{k:str(v) if isinstance(v,D) else v for k,v in c.items()} for p,c in cc.items()}

def coverage(ids,samples,pairs):
    ids=set(ids);allids={r['sample_id'] for r in samples};ss=[r for r in samples if r['sample_id'] in ids]
    c={k:dict(Counter(str(r[k]) for r in ss)) for k in ('game_type','task_type','split')}
    c.update(templates=len({r['rule_template_id'] for r in ss}),groups=len({r['group_id'] for r in ss}),complete_pairs=sum(p['left'] in ids and p['right'] in ids for p in pairs),one_sided_pairs=sum((p['left'] in ids)!=(p['right'] in ids) for p in pairs if p['left'] in allids and p['right'] in allids),iid_95_halfwidth_reference=1.96*.5/math.sqrt(len(ss)),paired_80pct_mde_reference={str(q):2.8*math.sqrt(q/len(ss)) for q in (.1,.25,.5)})
    return c

def main():
    freeze=read('data/benchmark_v1/freeze_manifest.json');checked={}
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256'):
        for p,h in freeze[group].items():
            if sha(p)!=h:raise ValueError('Frozen public hash drift')
            checked[p]=h
    pause=read('results/formal_v1_pause_20261214/pause_audit.json');term=read('results/formal_provider_v2_parallel/terminal_integrity.json')
    assert all(sha(p)==h for p,h in pause['raw_sha256'].items());assert all(sha(p)==h for p,h in term['raw_sha256'].items())
    with closing(sqlite3.connect((ROOT/'results/formal_provider_v2_parallel/calls.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as db:
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok';assert db.execute("select count(*) from attempts where status='pending'").fetchone()[0]==0
        new=[json.loads(r[0]) for r in db.execute("select record from requests where state='success' order by idx")]
    completed=rows('configs/formal_v1_provider_v2/retained_predictions.jsonl')+new;done={identity(r) for r in completed};assert len(done)==174
    samples=rows('data/benchmark_v1/formal_selection.jsonl');pairs=rows('data/benchmark_v1/contrast_pairs.jsonl');cohort=rows('configs/formal_v1_provider_v2/cohort_requests.jsonl')
    registry={r['model']:r for r in read('configs/formal_v1_provider_v2/model_registry.json')};cal=calibration();candidates={};subsets={}
    for n in [150,200,250,300,350,400,450,500,600,700,800,900,1000,1049]:
        ids=subset(samples,pairs,n);subsets[n]=ids;jsonl(CFG/f'subset_{n}.jsonl',[{'sample_id':s} for s in ids])
        selected=[r for r in cohort if r['model'] in ('deepseek-flash','qwen3.7-flash-2026-07-15') or r['sample_id'] in ids]
        remaining=[r for r in selected if identity(r) not in done];est=estimate(remaining,cal,registry);q=est['qianwen'];cap=(D(q['conservative'])+D(q['max_reservation'])).quantize(D('.01'),rounding=ROUND_CEILING)
        candidates[str(n)]=dict(matrix='A' if n==1049 else 'B',total_target=len(selected),reused=len(selected)-len(remaining),remaining=len(remaining),remaining_by_model=dict(Counter(r['model'] for r in remaining)),estimates=est,proposed_qianwen_new_cap_cny=str(cap),required_qianwen_balance_with_1cny_safety=str(cap+1),estimated_topup_if_balance8=str(max(D(0),cap+1-8)),subset_sha256=sha(CFG/f'subset_{n}.jsonl'),dispatch_floor_hours=max(v['calls']/360 for v in est.values()),coverage=coverage(ids,samples,pairs))
    save(OUT/'candidate_comparison.json',candidates)
    c_options={}
    for n,ids in subsets.items():
        selected_c=[r for r in cohort if r['model']=='deepseek-flash' or (r['model']=='qwen3.7-flash-2026-07-15' and r['method']=='direct') or (r['model'] in ('glm-5.1','kimi-k2.6') and r['sample_id'] in ids)]
        rem_c=[r for r in selected_c if identity(r) not in done];est_c=estimate(rem_c,cal,registry);q=est_c['qianwen']
        cap=(D(q['conservative'])+D(q['max_reservation'])).quantize(D('.01'),rounding=ROUND_CEILING)
        c_options[str(n)]=dict(description='DS both full; Qwen direct full; GLM/Kimi subset; existing Qwen steps retained exploratory',total_target=len(selected_c),remaining=len(rem_c),reused=len(selected_c)-len(rem_c),remaining_by_model=dict(Counter(r['model'] for r in rem_c)),estimates=est_c,required_qianwen_balance_with_1cny_safety=str(cap+1))
    save(OUT/'C_options.json',c_options)
    feasible=[int(n) for n,c in candidates.items() if D(c['required_qianwen_balance_with_1cny_safety'])<=8 and int(n)>=200]
    chosen=300  # Low-recharge compromise; no achieved-power claim or model scores used.
    ids=subsets[chosen];selected=[r for r in cohort if r['model'] in ('deepseek-flash','qwen3.7-flash-2026-07-15') or r['sample_id'] in ids];selected_keys={identity(r) for r in selected};remaining=[r for r in selected if identity(r) not in done]
    jsonl(CFG/'cohort_requests.jsonl',selected);jsonl(CFG/'remaining_requests.jsonl',remaining);jsonl(CFG/'retained_predictions.jsonl',[r for r in completed if identity(r) in selected_keys]);jsonl(CFG/'common_subset.jsonl',[r for r in samples if r['sample_id'] in ids])
    save(OUT/'integrity.json',dict(public_frozen_paths_rechecked=len(checked),private_hashes_not_rechecked=True,prior_full_hash_receipt='results/formal_provider_v2_parallel/terminal_integrity.json',original_files=len(pause['raw_sha256']),new_raw_files=len(term['raw_sha256']),primary_responses=174,archived_DS70_excluded=True,pending=0,actual_by_cell=dict(Counter(r['model']+'|'+r['method'] for r in completed)),git_repository_present=(ROOT/'.git').exists()))
    c=candidates[str(chosen)];plan=dict(version='formal-revision-v3-20261214',amendment_after_formal_start=True,enabled=False,authorization_status='pending',common_subset_n=chosen,normal_calls=len(remaining),provider_new_caps_cny={'deepseek_official':'100','qianwen':c['proposed_qianwen_new_cap_cny']},history_formal_cny='3.2811931',history_stage_cny='4.6178535',formal_cumulative_cap_cny='145',stage_cumulative_cap_cny='150',rpm_per_provider=6,seed=SEED,pure_protocol_failures_scored_without_repair=True,large_anomaly_review=dict(window=20,failures=10),hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in (CFG/'remaining_requests.jsonl',CFG/'cohort_requests.jsonl',CFG/'common_subset.jsonl',CFG/'retained_predictions.jsonl')},readiness=False,blockers=['current_balances_unknown','explicit_amendment_approval_required','structural_coverage_not_verified','runtime_adapter_validation_required'])
    plan.update(attempt_cap=5649,provider_attempt_caps=dict(deepseek_official=2793,qianwen=2856),
        model_attempt_caps=dict(deepseek_official=2293,qianwen=2856),metadata_attempt_cap=500,
        first_batch=dict(normal_calls=120,attempt_cap=140,cost_cap_cny='5'),
        financial_policy=dict(checkpoint_every_models=5,unreconciled_risk_limit_cny='3',unattributed_drift_stop_cny='1',official_forecast_stop_cny='99',balance_query_failure_stops_provider=True,topup_never_resets_budget=True))
    save(CFG/'plan.json',plan);save(CFG/'approval.json',dict(enabled=False,authorization_status='pending',plan_sha256=sha(CFG/'plan.json')));save(OUT/'recommendation.json',dict(selected=chosen,maximum_screened_n_if_balance8=max(feasible) if feasible else None,exact_maximum_not_claimed=True,detail=c))
    print(json.dumps({n:{k:c[k] for k in ('remaining','required_qianwen_balance_with_1cny_safety','estimated_topup_if_balance8')} for n,c in candidates.items()},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
