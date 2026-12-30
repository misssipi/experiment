"""Authorized observed-only partial analysis. All network access is forbidden."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json,csv,hashlib,sqlite3,math
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.partial_analysis_stats import aggregate,macro,bounds,paired_micro,score_observed,holm,CORE,FLAGS
OUT=ROOT/'results/phase1_partial_analysis_v1'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
def csvsave(name,rr):
    if not rr:return
    keys=list(dict.fromkeys(k for r in rr for k in r))
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=keys);w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list,tuple)) else v for k,v in r.items()} for r in rr)
def guard(event,args):
    if event in ('socket.connect','socket.getaddrinfo'):raise RuntimeError('Offline analysis: network prohibited')
    if event=='open' and isinstance(args[0],(str,bytes)) and Path(args[0]).name in ('.env','.env.deepseek'):raise RuntimeError('Offline analysis does not read credentials')

def main():
    sys.addaudithook(guard)
    snap=read(OUT/'snapshot.json');assert snap['all_dispatch_disabled'] and snap['pending']==0
    assert not read(ROOT/'configs/deepseek_priority_v1/plan.json')['enabled']
    samples=rows(OUT/'inputs/formal_selection.jsonl');sm={s['sample_id']:s for s in samples}
    predictions=rows(OUT/'inputs/predictions.jsonl');gold=rows(ROOT/'data/private_gold/benchmark_v1/answers.jsonl');gm={g['sample_id']:g for g in gold}
    signatures={m['template_id']:m for m in read(ROOT/'data/private_gold/benchmark_v1/structural_signatures.json')}
    pairs=[p for p in rows(ROOT/'data/private_gold/benchmark_v1/contrast_gold.jsonl') if p['left'] in sm and p['right'] in sm];assert len(pairs)==284
    def features(s):
        m=signatures[s['rule_template_id']]
        return dict(task_type=s['task_type'],game_type=s['game_type'],split=s['split'],rule_template_id=s['rule_template_id'],group_id=s['group_id'],
            task_family='core' if s['task_type'] in CORE else 'auxiliary',difficulty='base_low' if m['dependency_depth']<=3 and m['payoff_atom_count']<=8 else 'composed_medium' if m['dependency_depth']<=4 else 'composed_high',
            payoff_atoms=m['payoff_atom_count'],total_rules=len(s['natural_language_rules']),conditional_rules=m['conditional_rule_count'],dependency_depth=m['dependency_depth'],helpers=m['helper_rule_count'],interaction_type=m['interaction_types'])
    fm={sid:features(s) for sid,s in sm.items()}
    cells=defaultdict(list)
    for p in predictions:cells[p['provider']+'|'+p['model']+'|'+p['method']].append(p)
    scored={};audits=[];fullrows=[];predmap={}
    from src.task_answer_protocol import inspect_response
    for cell,pp in sorted(cells.items()):
        result=score_observed(samples,pp,gold);rr=[];lookup={p['sample_id']:p for p in pp}
        for r in result['rows']:
            p=lookup[r['sample_id']];predmap[cell,r['sample_id']]=p
            check={k:v for k,v in inspect_response(sm[r['sample_id']],p['response_text']).items() if k!='answer'}
            assert check==p['monitor'],('Online/offline monitor mismatch',cell,r['sample_id'])
            row=dict(**r,cell=cell,provider=p['provider'],model=p['model'],method=p['method'],source_raw_path=p['source_raw_path'])
            row.update(fm[r['sample_id']]);rr.append(row);fullrows.append(row)
        scored[cell]=rr;audits.append(dict(cell=cell,received=len(pp),scored=len(rr),online_offline_monitor_matches=len(rr),primary_core_task_macro=result['primary_core_task_macro_semantic_accuracy'],identification_F1=result.get('identification')))
    assert len(fullrows)==1783
    (OUT/'scored_rows.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in fullrows),encoding='utf-8');csvsave('scored_rows.csv',fullrows)
    save('scoring_audit.json',dict(passed=True,rows=len(fullrows),cells=audits,unexecuted_scored_as_wrong=False,old_provider_DS_excluded=True,scorer_sha256=hashlib.sha256((ROOT/'scripts/score_protocol_v4.py').read_bytes()).hexdigest(),amendment=snap['amendment']))
    dimensions=['game_type','task_type','task_family','rule_template_id','group_id','split','difficulty','payoff_atoms','total_rules','conditional_rules','dependency_depth','helpers','interaction_type']
    coverage=[];strata=[];overview={};cache={}
    def agg(rr):
        key=tuple(sorted((r['cell'],r['sample_id']) for r in rr))
        if key not in cache:cache[key]=aggregate(rr)
        return cache[key]
    def belongs(row,dim,value):return value in row[dim] if dim=='interaction_type' else row[dim]==value
    for cell,rr in scored.items():
        observed={r['sample_id'] for r in rr}
        overview[cell]=dict(overall=agg(rr),core=agg([r for r in rr if r['task_family']=='core']),auxiliary=agg([r for r in rr if r['task_family']=='auxiliary']),
            core_task_macro=macro([r for r in rr if r['task_family']=='core'],'task_type',list(CORE)),six_task_macro=macro(rr,'task_type',sorted({s['task_type'] for s in samples})),
            game_macro=macro(rr,'game_type',sorted({s['game_type'] for s in samples})),template_macro=macro(rr,'rule_template_id',sorted(signatures.keys() & {s['rule_template_id'] for s in samples})))
        for dim in dimensions:
            levels=sorted({v for m in fm.values() for v in (m[dim] if dim=='interaction_type' else [m[dim]])},key=str)
            for level in levels:
                planned=[sid for sid,m in fm.items() if belongs(m,dim,level)];got=[r for r in rr if belongs(r,dim,level)]
                coverage.append(dict(cell=cell,dimension=dim,value=level,planned=len(planned),received=len(got),coverage=len(got)/len(planned),planned_templates=len({fm[sid]['rule_template_id'] for sid in planned}),observed_templates=len({r['rule_template_id'] for r in got}),planned_groups=len({fm[sid]['group_id'] for sid in planned}),observed_groups=len({r['group_id'] for r in got})))
                if dim not in ('group_id','rule_template_id'):
                    strata.append(dict(cell=cell,dimension=dim,value=level,planned=len(planned),**agg(got)))
    save('performance.json',overview);save('coverage.json',coverage);csvsave('coverage.csv',coverage);save('strata.json',strata);csvsave('strata.csv',strata)
    print('Observed-only scoring, coverage and cluster intervals complete',flush=True)
    direct='deepseek_official|deepseek-flash|direct';steps='deepseek_official|deepseek-flash|step_by_step';a=scored[direct];b=scored[steps]
    ids_a={r['sample_id'] for r in a};ids_b={r['sample_id'] for r in b};common=ids_a&ids_b
    aa=[r for r in a if r['sample_id'] in common];bb=[r for r in b if r['sample_id'] in common]
    from scripts.analyze_formal_experiment import paired_statistics,contrast_scores
    primary=paired_statistics(aa,bb)
    paired=dict(primary_core_macro=primary,micro=paired_micro(aa,bb),strata=[])
    for dim in ['task_type','game_type','task_family','difficulty','split']:
        for value in sorted({r[dim] for r in aa}):
            x=[r for r in aa if r[dim]==value];y=[r for r in bb if r[dim]==value]
            paired['strata'].append(dict(dimension=dim,value=value,**paired_micro(x,y)))
        family={str(i):r['game_family_signflip_p'] for i,r in enumerate(paired['strata']) if r['dimension']==dim and r['n']>=20 and r['templates']>=5}
        for i,value in holm(family).items():paired['strata'][int(i)]['exploratory_Holm_within_dimension_p']=value
    paired['original_full_A_Holm8_pending']=True;save('paired_comparison.json',paired);csvsave('paired_strata.csv',paired['strata'])
    # Each contrast pair uses only two received endpoints. Linked templates are
    # clustered jointly so order-pair endpoints are not treated as independent.
    parents={tid:tid for tid in {s['rule_template_id'] for s in samples}}
    def find(x):
        while parents[x]!=x:x=parents[x]
        return x
    for p in pairs:
        x,y=find(sm[p['left']]['rule_template_id']),find(sm[p['right']]['rule_template_id']);parents[y]=x
    contrasts={};contrastrows=[];Dset={}
    for cell,rr in scored.items():
        received={r['sample_id'] for r in rr};complete=[p for p in pairs if p['left'] in received and p['right'] in received]
        value=contrast_scores([sm[s] for s in received],cells[cell],rr,complete);pp={p['pair_id']:p for p in complete};enriched=[]
        for r in value['rows']:
            p=pp[r['pair_id']];r.update(cell=cell,left=p['left'],right=p['right'],group_id=p['pair_id'],rule_template_id=find(sm[p['left']]['rule_template_id']),game_type=sm[p['left']]['game_type'],task_type=sm[p['left']]['task_type'])
            r.update(should_change_but_same=bool(r['interpretable_both'] and p['expected_relation']=='different' and not r['relation_correct']),should_stay_but_changes=bool(r['interpretable_both'] and p['expected_relation']=='equal' and not r['relation_correct']))
            enriched.append(r);contrastrows.append(r)
        flags=('pair_correct','relation_correct','interpretable_both','both_wrong_but_consistent','should_change_but_same','should_stay_but_changes')
        summaries=[]
        for kind in ['all']+sorted({p['kind'] for p in pairs}):
            subset=enriched if kind=='all' else [r for r in enriched if r['kind']==kind]
            summaries.append(dict(kind=kind,planned=284 if kind=='all' else sum(p['kind']==kind for p in pairs),**aggregate(subset,flags)))
        contrasts[cell]=summaries;Dset[cell]=[p['pair_id'] for p in complete]
    save('contrasts.json',contrasts);(OUT/'contrast_rows.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in contrastrows),encoding='utf-8');csvsave('contrast_summary.csv',[dict(cell=c,**v) for c,ss in contrasts.items() for v in ss])
    E={};cross=[];directcells=[c for c in scored if c.endswith('|direct')];fourcommon=set.intersection(*[{r['sample_id'] for r in scored[c]} for c in directcells])
    for cell in scored:
        if cell in (direct,steps):continue
        dsrows=a if cell.endswith('|direct') else b;other=scored[cell];shared={r['sample_id'] for r in dsrows}&{r['sample_id'] for r in other}
        E[cell]=sorted(shared)
        cross.append(dict(cell=cell,common_n=len(shared),DS=aggregate([r for r in dsrows if r['sample_id'] in shared]),other=aggregate([r for r in other if r['sample_id'] in shared]),games=dict(Counter(r['game_type'] for r in other if r['sample_id'] in shared)),inference='descriptive common-ID subset only; no full model ranking'))
    save('cross_model_exploratory.json',dict(pairwise=cross,four_direct_common_ids=sorted(fourcommon),four_direct_common_n=len(fourcommon),cells=[dict(cell=c,summary=aggregate([r for r in scored[c] if r['sample_id'] in fourcommon])) for c in directcells]))
    save('analysis_sets.json',dict(A=sorted(ids_a),B=sorted(ids_b),C=sorted(common),D=Dset,E=E,four_direct_common=sorted(fourcommon),selection_used_correctness=False))
    sensitivity=[]
    for cell,rr in scored.items():
        for dim in ['all','task_type','task_family','game_type','split']:
            for value in ['all'] if dim=='all' else sorted({m[dim] for m in fm.values()}):
                observed=rr if dim=='all' else [r for r in rr if r[dim]==value];planned=1049 if dim=='all' else sum(m[dim]==value for m in fm.values())
                sensitivity.append(dict(cell=cell,dimension=dim,value=value,**bounds(sum(r['semantic_correct'] for r in observed),len(observed),planned)))
    # Full-core macro bounds and prompt difference bounds are separate from C.
    def core_bounds(cell):
        parts=[x for x in sensitivity if x['cell']==cell and x['dimension']=='task_type' and x['value'] in CORE]
        return dict(lower=sum(x['worst_all_missing_wrong'] for x in parts)/3,upper=sum(x['best_all_missing_correct'] for x in parts)/3)
    cb={cell:core_bounds(cell) for cell in (direct,steps)}
    save('sensitivity.json',dict(rows=sensitivity,core_macro=cb,full_core_prompt_difference_bounds=[cb[steps]['lower']-cb[direct]['upper'],cb[steps]['upper']-cb[direct]['lower']],adjusted_MAR_estimate_produced=False));csvsave('sensitivity.csv',sensitivity)
    with sqlite3.connect((OUT/'inputs/calls.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
        requests=list(db.execute('select idx,state,k from requests where provider=? order by idx',('deepseek_official',)))
    successes=[r[0] for r in requests if r[1]=='success'];save('execution_order.json',dict(successful_queue_indices=successes,prefix=successes==list(range(len(successes))),last_success_index=max(successes),next_queued_index=min(r[0] for r in requests if r[1]!='success'),ordering='Preserved full-A queue, provider first then fixed sample-ID order and interleaved prompt; no accuracy-based selection',missing_not_MCAR=True))
    from scripts.diagnose_phase1_partial import diagnose
    diagnose(samples,scored,predmap,gm,signatures,paired)
    regression(fullrows,signatures)
    # Budget/tokens remain theory, never shared-account movement attribution.
    tokenrows=[]
    for cell,pp in cells.items():tokenrows.append(dict(cell=cell,n=len(pp),input_tokens=sum(p['usage']['prompt_tokens'] for p in pp),output_tokens=sum(p['usage']['completion_tokens'] for p in pp),cached_input_tokens=sum(p['usage'].get('prompt_cache_hit_tokens',(p['usage'].get('prompt_tokens_details') or {}).get('cached_tokens',0)) for p in pp)))
    save('tokens.json',tokenrows);csvsave('tokens.csv',tokenrows)
    save('analysis_summary.json',dict(partial=True,formal_responses=1783,official_DS=1623,direct=812,stepwise=811,paired_n=len(common),DS_remaining=475,other_platform_remaining=4036,full_A_remaining=4511,formal_experiment_complete=False,Gold_read_offline_authorized=True,network_calls=0,original_SAP_unmodified=True,primary=paired['primary_core_macro'],micro_pair=paired['micro']))
    print('Statistics, contrasts, sensitivity and error diagnostics complete',flush=True)
    if '--compute-only' in sys.argv:return
    from scripts.supplement_phase1_partial import main as supplement
    supplement()
    from scripts.render_phase1_partial import main as render
    from scripts.plot_phase1_partial import main as plot
    render();plot()
    from scripts.finalize_phase1_partial import main as finalize
    finalize()
    print(json.dumps(read(OUT/'analysis_summary.json'),ensure_ascii=False),flush=True)

def regression(rows,signatures):
    sys.path.insert(0,str(ROOT/'.research-libs'));import numpy as np
    rr=[r for r in rows if r['provider']=='deepseek_official'];games=sorted({r['game_type'] for r in rr});tasks=sorted({r['task_type'] for r in rr})
    names=['intercept','stepwise','payoff_atoms','conditional_rules','dependency_depth']+['game='+v for v in games[1:]]+['task='+v for v in tasks[1:]]
    X=np.array([[1,int(r['method']=='step_by_step'),r['payoff_atoms'],r['conditional_rules'],r['dependency_depth']]+[int(r['game_type']==v) for v in games[1:]]+[int(r['task_type']==v) for v in tasks[1:]] for r in rr],dtype=float);y=np.array([r['semantic_correct'] for r in rr],dtype=float)
    rank=int(np.linalg.matrix_rank(X));clusters=sorted({r['rule_template_id'] for r in rr})
    desc=dict(type='exploratory linear probability model',n=len(rr),template_clusters=len(clusters),columns=names,rank=rank,not_causal=True,missing_game='ultimatum',limitations='Template-cluster HC1 sandwich; asymptotic normal p approximate; policy/features confounded; model chosen before inspecting coefficients; linear predictions need not stay in [0,1]')
    if rank<len(names):desc['status']='not_estimated_rank_deficient';save('exploratory_regression.json',desc);return
    bread=np.linalg.inv(X.T@X);beta=bread@X.T@y;res=y-X@beta;meat=np.zeros((len(names),len(names)))
    for group in clusters:
        ix=np.array([r['rule_template_id']==group for r in rr]);score=X[ix].T@res[ix];meat+=np.outer(score,score)
    correction=len(clusters)/(len(clusters)-1)*(len(rr)-1)/(len(rr)-len(names));cov=correction*bread@meat@bread;se=np.sqrt(np.maximum(np.diag(cov),0));ps={name:math.erfc(abs(float(beta[i]/se[i]))/math.sqrt(2)) if se[i]>0 else 1 for i,name in enumerate(names) if name in ['payoff_atoms','conditional_rules','dependency_depth']};adj=holm(ps)
    desc.update(status='estimated_exploratory',outside_probability_range=int(np.sum((X@beta<0)|(X@beta>1))),coefficients=[dict(term=name,coefficient=float(beta[i]),cluster_se=float(se[i]),normal95=[float(beta[i]-1.96*se[i]),float(beta[i]+1.96*se[i])],raw_normal_p=ps.get(name),Holm_three_complexity_p=adj.get(name)) for i,name in enumerate(names)])
    save('exploratory_regression.json',desc);csvsave('exploratory_regression.csv',desc['coefficients'])
if __name__=='__main__':main()
