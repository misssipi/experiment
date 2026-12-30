"""Offline 760-response closeout. No network, model clients, or final-test data.

Archives prior reports, reuses frozen scorer/taxonomy/bootstrap specification,
and keeps outcome-selected semantic annotations separate from population rates.
"""
import csv
from collections import Counter,defaultdict
from datetime import datetime,timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'.research-libs'))
import numpy as np
import enhancement_phase1_closeout_notes as NOTES
from src.answer_protocol import score_one,loads
import analyze_enhancement_phase1 as FROZEN
BASE=ROOT/'results/enhancement_phase1_v1';OUT=BASE/'closeout_20261222';ARCHIVE=BASE/'execution_archive/pre_closeout_20261222'
METHODS=('B0','B1','B2','M2');CORE=('identification','single','combined');TASKS=CORE+('condition','subject','binding');PAIRS=(('B0','M2'),('B1','M2'),('B2','M2'),('B1','B2'))
FILES=('enhancement_phase1_experiment_report.md','enhancement_phase1_performance.json','enhancement_phase1_paired_comparison.json','enhancement_phase1_error_transitions.jsonl','enhancement_phase1_error_transition_report.md','enhancement_phase1_representative_cases.md','enhancement_phase1_local_global_report.md','enhancement_phase1_cost_analysis.md','enhancement_phase2_decision.md')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def dump(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
def md(n,t):(OUT/n).write_text(t+'\n',encoding='utf8')
def table(h,rs):return FROZEN.table(h,rs)
def percent(x):return 'NA' if x is None else f'{100*x:.2f}%'
def summ(rows):
    r=FROZEN.summary(rows);n=r['n'];r.update(protocol_rate=r['protocol_valid']/n if n else None,truncation_rate=r['truncated']/n if n else None,ids=[x['sample_id'] for x in rows])
    for k in ('thinking_characters','content_characters','eval_seconds','prompt_eval_seconds','engine_total_seconds'):
      vals=sorted(x[k] for x in rows);r[k]={'sum':sum(vals),'mean':statistics.mean(vals) if vals else None,'median':statistics.median(vals) if vals else None,'p95':vals[math.ceil(.95*n)-1] if n else None}
    return r
def performance(rows):
    out={}
    for m in METHODS:
      rs=[r for r in rows if r['method']==m];tasks={t:summ([r for r in rs if r['task']==t]) for t in TASKS}
      out[m]={'overall':summ(rs),'tasks':tasks,'core_macro':statistics.mean(tasks[t]['accuracy'] for t in CORE),'core_correct':sum(tasks[t]['correct'] for t in CORE),'core_n':sum(tasks[t]['n'] for t in CORE)}
    return out

WEIGHTS={}
def bootstrap(a,b,lookup,cluster,macro=False):
    ids=sorted(set(a)&set(b));keys=sorted({lookup[s][cluster] for s in ids});ki={k:i for i,k in enumerate(keys)};width=3 if macro else 1
    den=np.zeros((len(keys),width));num=np.zeros_like(den)
    for sid in ids:
      k=ki[lookup[sid][cluster]];t=CORE.index(lookup[sid]['task_type']) if macro else 0;den[k,t]+=1;num[k,t]+=int(b[sid])-int(a[sid])
    k=len(keys)
    if k not in WEIGHTS:
      rng=random.Random(20261216);w=np.zeros((5000,k))
      for j in range(5000):
        for _ in range(k):w[j,rng.randrange(k)]+=1
      WEIGHTS[k]=w
    w=WEIGHTS[k];d=w@den;n=w@num;valid=(d>0).all(axis=1);v=np.mean(n[valid]/d[valid],axis=1);v.sort()
    return {'cluster':cluster,'clusters':k,'replicates_used':len(v),'seed':20261216,'paired_difference_95ci':[float(v[int(.025*len(v))]),float(v[min(len(v)-1,int(.975*len(v)))])],'exploratory':True}

def quote(msg,anchor):
    for field in ('thinking','content'):
      source=msg.get(field,'');pos=source.lower().find(anchor.lower())
      if pos>=0:
        start=max(0,pos-130);end=min(len(source),pos+max(500,len(anchor)));return {'field':field,'start':start,'end':end,'quote':source[start:end],'anchor':anchor}
    raise AssertionError('Missing literal evidence: '+anchor)

def main():
    def deny_network(event,args):
      if event=='socket.connect':raise PermissionError('Offline analysis only')
    sys.addaudithook(deny_network)
    assert not (BASE/'worker.lock').exists() and not (BASE/'supervisor.lock').exists()
    OUT.mkdir(exist_ok=True);ARCHIVE.mkdir(parents=True,exist_ok=True)
    for n in FILES+('formal_analysis_manifest.json','enhancement_phase1_complete_suite_analysis.json','enhancement_phase1_run_manifest.json','enhancement_phase2_decision.json'):
      p=BASE/n
      if p.exists() and not (ARCHIVE/n).exists():shutil.copy2(p,ARCHIVE/n)
    sourcefiles=[p for p in (BASE/'raw/formal').glob('*.json')]+[ROOT/k for k in read(BASE/'preparation_seal.json')['sha256']]
    sourcefiles += [BASE/n for n in ('formal_scored_rows.json','closeout_review_inventory.json','formal_worker_stderr.log','enhancement_phase1_dataset_manifest.json','jobs.json','offline_reference/gold.jsonl','offline_reference/accounting_human_review_packet.md','offline_reference/accounting_human_review_packet.json','accounting_human_review_form.csv','accounting_human_review_status.json')]
    sourcefiles += [ROOT/'results/thinking_error_analysis_v1/annotation_register.json',ARCHIVE/'formal_analysis_manifest.json',ROOT/'scripts/enhancement_phase1_closeout_notes.py']
    before={rel(p):sha(p) for p in sourcefiles}
    seal=read(BASE/'preparation_seal.json');assert all(sha(ROOT/k)==v for k,v in seal['sha256'].items())
    oldmanifest=read(ARCHIVE/'formal_analysis_manifest.json');assert all(sha(ROOT/k)==v for k,v in oldmanifest['source_raw_sha256'].items())
    samples={s['sample_id']:s for n in ('main','supplemental','accounting') for s in jl(BASE/'public'/(n+'.jsonl'))}
    gold={g['sample_id']:g for g in jl(BASE/'offline_reference/gold.jsonl')}
    jobs=[j for j in read(BASE/'jobs.json') if j['stage']!='accounting'];assert len(jobs)==760
    rows=[];raws={};previous={(r['sample_id'],r['method']):r for r in read(BASE/'formal_scored_rows.json')}
    for j in jobs:
      p=BASE/'raw/formal'/(j['job_id']+'.json');raw=read(p);assert raw['status']=='received' and raw['payload_sha256']==j['payload_sha256'];s=samples[j['sample_id']];resp=raw['response'];msg=resp['message']
      score=score_one(s,msg.get('content',''),gold[s['sample_id']]['answer']);assert score['semantic_correct']==previous[s['sample_id'],j['method']]['semantic_correct']
      r={**previous[s['sample_id'],j['method']],**score,'eval_seconds':resp.get('eval_duration',0)/1e9,'prompt_eval_seconds':resp.get('prompt_eval_duration',0)/1e9,'engine_total_seconds':resp.get('total_duration',0)/1e9}
      rows.append(r);raws[s['sample_id'],j['method']]=raw
    assert len(rows)==760 and len(list((BASE/'raw/formal').glob('*.json')))==760
    idx={(r['sample_id'],r['method']):r for r in rows}
    groups=read(BASE/'enhancement_phase1_dataset_manifest.json')['strict_complete_groups']
    panels={'balanced_144':[r for r in rows if r['cohort']=='main'],'expanded_190':rows,'complete_suite_58':[r for r in rows if r['group_id'] in groups]}
    assert len(panels['balanced_144'])==576 and len(panels['complete_suite_58'])==232
    perf={k:performance(v) for k,v in panels.items()};perf['definitions']={'primary':'balanced_144 T3 n=24 per method','Core_Macro':'equal mean of T1,T2,T3 accuracy; never pooled heterogeneous task counts','expanded_T3_same_24':True,'suite_groups':2,'all_error_counts_include_unextractable':True,'scope':'development; not independent final test'}
    dump('enhancement_phase1_performance.json',perf)
    paired=[]
    for name,pr in panels.items():
      for a,b in PAIRS:
        for scope in ('overall','core',*CORE):
          rs=[r for r in pr if scope=='overall' or scope=='core' and r['task'] in CORE or r['task']==scope]
          maps={m:{r['sample_id']:r['semantic_correct'] for r in rs if r['method']==m} for m in (a,b)}
          v=FROZEN.paired(maps[a],maps[b]);v.update(panel=name,scope=scope,baseline=a,method=b,pooled_core_net_change=v['net_change'] if scope=='core' else None)
          if scope=='core':
            v['net_change']=statistics.mean(statistics.mean(int(maps[b][s])-int(maps[a][s]) for s in maps[a] if samples[s]['task_type']==t) for t in CORE)
            v['note']='four cells count pooled core responses; net_change and CI use equal-task Macro; pooled_core_net_change retained separately'
          v['bootstrap']=[bootstrap(maps[a],maps[b],samples,c,scope=='core') for c in ('group_id','rule_template_id')];paired.append(v)
    dump('enhancement_phase1_paired_comparison.json',paired)
    print('Performance and all 60 paired comparisons computed',flush=True)
    # Verify the vector implementation reproduces the frozen random-choice bootstrap.
    maps={m:{r['sample_id']:r['semantic_correct'] for r in panels['balanced_144'] if r['method']==m and r['task']=='combined'} for m in ('B1','M2')}
    exact=FROZEN.cluster_interval(maps['B1'],maps['M2'],samples,'group_id','accuracy');fast=bootstrap(maps['B1'],maps['M2'],samples,'group_id')
    assert np.allclose(exact['paired_difference_95ci'],fast['paired_difference_95ci'],atol=1e-12)
    inventory=read(BASE/'closeout_review_inventory.json')['changed_core_ids'];assert len(inventory)==32
    selected=inventory+NOTES.EXTRA_IDS;taxonomy=read(ROOT/'results/thinking_error_analysis_v1/annotation_register.json')['taxonomy'];annotations=[]
    for i,sid in enumerate(selected):
      for method in ('B1','B2','M2'):
        r=idx[sid,method];raw=raws[sid,method];msg=raw['response']['message'];note=(NOTES.NOTES.get((i,method)) if i<32 else NOTES.EXTRA_NOTES.get((i-32,method)))
        if not r['semantic_correct']:assert note is not None,(i,method)
        s=samples[sid];record={'question_id':sid,'method':method,'state_group_id':s['group_id'],'template_id':s['rule_template_id'],'task_type':s['task_type'],'correct':r['semantic_correct'],
          'review_status':'targeted_single_agent_observable_text_review','confidence':None,'primary_error':None,'secondary_errors':[],
          'source_selection':'all changed core cases M2-B1/M2-B2' if i<32 else 'three selected all-wrong core representatives',
          'gold_answer':gold[sid]['answer'],'reference_calculation':gold[sid]['rule_calculations'],'public_rules':s['natural_language_rules'],'game_state':s['game_state'],'question':s['question'],
          'raw_path':r['raw_path'],'raw_sha256':sha(ROOT/r['raw_path']),'final_content':msg['content'],'thinking_reference':r['raw_path']+'#/response/message/thinking',
          'independent_vs_propagated':'primary=earliest reliably located supported divergence; secondary may be propagated/co-observed, not independent counts',
          'internal_causal_claim':False}
        if note:
          primary,secondary,obs,anchor,confidence=note;assert primary in taxonomy and all(x in taxonomy for x in secondary)
          record.update(primary_error=primary,secondary_errors=secondary,observation=obs,confidence=confidence,evidence=quote(msg,anchor))
        else:record['observation']='Final answer correct; observable reasoning not certified globally correct'
        if (i,method) in NOTES.CORRECT_NOTES:
          label,obs,anchor=NOTES.CORRECT_NOTES[i,method];record.update(correct_answer_reasoning_counterexample={'label':label,'observation':obs,'evidence':quote(msg,anchor)})
        annotations.append(record)
    assert len(annotations)==105 and sum(not a['correct'] for a in annotations)==57
    amap={(a['question_id'],a['method']):a for a in annotations}
    (OUT/'targeted_error_attribution.jsonl').write_text(''.join(json.dumps(a,ensure_ascii=False)+'\n' for a in annotations),encoding='utf8')
    dump('taxonomy_reference.json',{'source':'results/thinking_error_analysis_v1/annotation_register.json','sha256':sha(ROOT/'results/thinking_error_analysis_v1/annotation_register.json'),'taxonomy':taxonomy,'no_categories_changed':True})
    transitions=[]
    for sid in sorted({r['sample_id'] for r in rows}):
      for a,b in PAIRS:
        ra,rb=idx[sid,a],idx[sid,b];s=samples[sid];v={'question_id':sid,'state_group_id':s['group_id'],'task_type':s['task_type'],'cohort':s['cohort'],'baseline':a,'method':b,
          'baseline_correct':ra['semantic_correct'],'method_correct':rb['semantic_correct'],'outcome':'both_correct' if ra['semantic_correct'] and rb['semantic_correct'] else 'repaired' if rb['semantic_correct'] else 'regressed' if ra['semantic_correct'] else 'both_wrong','evidence':[]}
        for m in (a,b):
          n=amap.get((sid,m));v['evidence'].append({'method':m,'raw_path':idx[sid,m]['raw_path'],'primary_error':n['primary_error'] if n else None,'secondary_errors':n['secondary_errors'] if n else [],'review_status':n['review_status'] if n else 'not_attributed; no semantic prevalence inference','observation':n.get('observation') if n else None,'quote':n.get('evidence') if n else None})
        transitions.append(v)
    (OUT/'enhancement_phase1_error_transitions.jsonl').write_text(''.join(json.dumps(v,ensure_ascii=False)+'\n' for v in transitions),encoding='utf8')
    # Strict component coverage is checked by rule ID, not by favorable correctness.
    suites=[];coverage=[]
    for gid in groups:
      ss=[s for s in samples.values() if s['group_id']==gid];combined=next(s for s in ss if s['task_type']=='combined');ref=gold[combined['sample_id']]
      direct={r['id'] for r in ref['rule_calculations'] if r['subject'] is not None}
      singles={re.search(r'编号规则(R\d+)',s['question']).group(1):s['sample_id'] for s in ss if s['task_type']=='single'}
      assert set(singles)==direct
      coverage.append({'group_id':gid,'combined_id':combined['sample_id'],'all_direct_rule_ids':sorted(direct),'single_question_by_rule_id':singles,'complete_T2':True,'direct_atoms_n':len(direct),'T1_scope':'one requested participant only','no_all_participant_T1_claim':True})
      bytask={t:[s for s in ss if s['task_type']==t] for t in TASKS}
      for method in METHODS:
        tc={t:sum(idx[s['sample_id'],method]['semantic_correct'] for s in v) for t,v in bytask.items()};t1=tc['identification']==len(bytask['identification']);t2=tc['single']==len(direct);t3=idx[combined['sample_id'],method]['semantic_correct'];basic=t1 and t2
        suites.append({'group_id':gid,'method':method,'T1_correct':t1,'all_T2_correct':t2,'T3_correct':t3,'T1_and_T2_correct':basic,'all_auxiliary_correct':all(tc[t]==len(bytask[t]) for t in TASKS if t!='combined'),'task_correct_counts':tc,'task_denominators':{t:len(v) for t,v in bytask.items()}})
    su=[]
    for m in METHODS:
      rs=[r for r in suites if r['method']==m]
      su.append({'method':m,'n_groups':2,'T1_correct_T3_wrong':sum(r['T1_correct'] and not r['T3_correct'] for r in rs),'all_T2_correct_T3_wrong':sum(r['all_T2_correct'] and not r['T3_correct'] for r in rs),
        'T1_all_T2_correct_T3_wrong':sum(r['T1_and_T2_correct'] and not r['T3_correct'] for r in rs),'basic_error_T3_wrong':sum(not r['T1_and_T2_correct'] and not r['T3_correct'] for r in rs),'basic_error_T3_correct':sum(not r['T1_and_T2_correct'] and r['T3_correct'] for r in rs),
        'all_T2_correct_conditional_denominator':sum(r['all_T2_correct'] for r in rs),'T1_T2_correct_conditional_denominator':sum(r['T1_and_T2_correct'] for r in rs)})
    dump('complete_suite_audit.json',{'coverage':coverage,'per_group_method':suites,'summary':su,'scope':'only two preselected groups; no unmatched states; full T2 not full all-participant T1'})
    # Within-targeted-panel counts are not estimates of full-population error distributions.
    subset=[]
    for m in ('B1','B2','M2'):
      rs=[a for a in annotations if a['method']==m and not a['correct']];subset.append({'method':m,'reviewed_questions':35,'wrong_responses':len(rs),'primary_counts':dict(Counter(a['primary_error'] for a in rs)),'multilabel_counts':dict(Counter(k for a in rs for k in [a['primary_error']]+a['secondary_errors'])),'selection_bias':'outcome-selected; do not extrapolate to 144/190 or all errors'})
    dump('targeted_error_summary.json',subset)
    b1core=[t for t in transitions if t['baseline']=='B1' and t['method']=='M2' and t['cohort']=='main' and t['task_type'] in CORE and t['outcome']=='repaired']
    a6fix=[t['question_id'] for t in b1core if amap[t['question_id'],'B1']['primary_error']=='A6'];assert len(b1core)==10
    notesummary={'targeted_questions':35,'reviewed_responses':105,'reviewed_wrong':57,'correct_controls':48,'all_M2_B1_changed_core_questions_reviewed':True,'all_M2_B2_changed_core_questions_reviewed':True,'known_A6_fixes_among_B1_core_errors':a6fix,'B1_core_repairs_denominator':10,'not_full_population_semantic_distribution':True}
    dump('annotation_coverage.json',notesummary)
    # Cost includes request wall-clock and separately recorded engine token-generation time.
    costs={name:{m:summ([r for r in pr if r['method']==m]) for m in METHODS} for name,pr in panels.items()};costpairs=[]
    for a,b in PAIRS:
      ids=sorted({r['sample_id'] for r in panels['balanced_144']});keys=sorted({samples[s]['group_id'] for s in ids});groupsum=np.array([sum(idx[s,b]['wall_seconds']-idx[s,a]['wall_seconds'] for s in ids if samples[s]['group_id']==k) for k in keys]);groupn=np.array([sum(samples[s]['group_id']==k for s in ids) for k in keys]);weights=WEIGHTS[len(keys)];delta=weights@groupsum/(weights@groupn);delta.sort()
      costpairs.append({'baseline':a,'method':b,'same_question_n':144,'wall_mean_difference_seconds':float(np.mean([idx[s,b]['wall_seconds']-idx[s,a]['wall_seconds'] for s in ids])),'paired_state_95ci_seconds':[float(delta[125]),float(delta[4875])],'wall_ratio':costs['balanced_144'][b]['wall_seconds']['sum']/costs['balanced_144'][a]['wall_seconds']['sum'],'descriptive_not_pure_causal_cost':True})
    costs['paired_wall_time']=costpairs;costs['B2_M2_input_tokens_equal_every_question']=all(idx[s,'B2']['input_tokens']==idx[s,'M2']['input_tokens'] for s in {r['sample_id'] for r in rows})
    errors=(BASE/'formal_worker_stderr.log').read_text(encoding='utf8');heartbeats=errors.count('PermissionError: [WinError 5]');assert all(r['protocol_valid'] and not r['truncated'] for r in rows)
    costs['engineering']={'received':760,'inference_failures':sum(raw['status']!='received' for raw in raws.values()),'answer_retries':0,'recorded_heartbeat_permission_exceptions':heartbeats,'heartbeat_note':'timer thread failed; request-boundary and final progress persisted; do not claim uninterrupted 30-second monitoring','raw_hash_verified':760,'protocol_errors':0,'truncated':0,'standalone_thinking_tokens':None}
    dump('cost_statistics.json',costs)
    # Predict CPU scenarios only from current measurements; do not execute any proposal.
    routecost={'A_two_methods_144_hours_scenario':[1.53*(1+1.5),1.53*(1+2)],'A_assumption':'baseline plus few-shot at 1.5x--2x baseline; retrieval not measured','B_two_methods_144_proxy_hours':(costs['balanced_144']['B1']['wall_seconds']['sum']+costs['balanced_144']['M2']['wall_seconds']['sum'])/3600}
    controls=[s for s in samples.values() if s['cohort']=='accounting'];c=0
    for s in controls:
      for m in ('B1','M2'):c+=statistics.mean(r['wall_seconds'] for r in rows if r['cohort']=='main' and r['method']==m and r['task']==s['task_type'])
    routecost['C_64_calls_task_matched_hours']=c/3600;routecost['C_stress_hours']=[c/3600*1.5,c/3600*2];dump('route_cost_scenarios.json',routecost)
    native=[]
    for i in (1,24):
      sid=inventory[i];raw=raws[sid,'B0'];t=raw['response']['message'].get('thinking','');native.append({'question_id':sid,'method':'B0','raw':idx[sid,'B0']['raw_path'],'thinking_start':t[:1100],'interpretation':'Direct Thinking-ON already emits rule, subject, condition and input checks; not isolated causal evidence for native Thinking versus prompt effects'})
    dump('native_thinking_check_examples.json',native)
    render(perf,paired,annotations,subset,su,coverage,costs,costpairs,routecost,notesummary,native,groups)
    # State exactly what selected-case counts establish, without a population claim.
    family_rows=[]
    for method in ('B1','B2','M2'):
      selected_errors=[a for a in annotations if a['method']==method and not a['correct']]
      family_rows.append([method,35,len(selected_errors),
        *[sum(a['primary_error'].startswith(family) for a in selected_errors) for family in ('A','B')],
        *[sum(any(label.startswith(family) for label in [a['primary_error']]+a['secondary_errors']) for a in selected_errors) for family in ('A','B')]])
    change_rows=[]
    for baseline in ('B1','B2'):
      for outcome,error_method in (('repaired',baseline),('regressed','M2')):
        changed=[t for t in transitions if t['baseline']==baseline and t['method']=='M2' and t['cohort']=='main' and t['task_type'] in CORE and t['outcome']==outcome]
        labels=Counter(amap[t['question_id'],error_method]['primary_error'] for t in changed)
        change_rows.append(['M2−'+baseline,outcome,len(changed),dict(labels)])
    extra='\n\n## 仅限已评阅35题的A/B计数\n\n'+table(['方法','共同题目分母','错误响应分母','主要A','主要B','含A的多标签响应','含B的多标签响应'],family_rows)
    extra+='\n\n在这35道结果筛选题中，M2主要A为9例、B为5例，B1分别为10例、6例；这只能描述已评阅子集，不能据此声称A类或B类总体减少，细分类别也发生变化。M2与B2同样不能作全量频率比较。多标签两列可以重叠，不能相加为错误总数。\n\n'
    extra+=table(['比较','变化','变化响应分母','出错一侧主要标签'],change_rows)
    extra+='\n\n此表完整覆盖主面板两种比较的核心正确性变化，用于解释修复与退化，不代表全部核心错误类别分布。57条错误归因及48条正确对照见closeout_20261222/targeted_error_attribution.jsonl。3道三方法均错的代表题为离线目的性选取，不是预注册随机样本。\n'
    p=OUT/'enhancement_phase1_error_transition_report.md';p.write_text(p.read_text(encoding='utf8').replace('再按预先列出的3道三方法均错核心代表题补9份','再补充离线目的性选取的3道三方法均错核心代表题、共9份')+extra,encoding='utf8')
    p=OUT/'enhancement_phase1_cost_analysis.md';extra='\n\n## 扩展及完整配套范围的实际成本\n\n'
    for scope in ('expanded_190','complete_suite_58'):
      extra+='### '+scope+'\n\n'+table(['方法','调用','输入Token','总输出Token','平均秒','中位秒','P95秒','累计请求小时','累计引擎生成小时'],[[m,v['n'],v['input_tokens']['sum'],v['output_tokens']['sum'],round(v['wall_seconds']['mean'],3),round(v['wall_seconds']['median'],3),round(v['wall_seconds']['p95'],3),round(v['wall_seconds']['sum']/3600,3),round(v['eval_seconds']['sum']/3600,3)] for m,v in costs[scope].items()])+'\n\n'
    extra+='M2−B2主面板平均耗时差的状态组95%区间为[−3.374, 6.051]秒，跨0；当前证据不足以确认耗时增加。两者实际输出Token不同，但不能将其解释为内部推理机制差异。\n'
    p.write_text(p.read_text(encoding='utf8')+extra,encoding='utf8')
    previous_run=read(ARCHIVE/'enhancement_phase1_run_manifest.json')
    previous_run.update(status='760_collected_offline_closeout_complete_64_controls_pending',semantic_attribution_status='targeted_105_completed_not_full_population',offline_closeout_calls=0,offline_closeout_manifest='closeout_20261222/closeout_manifest.json',current_instruction='offline_only_stopped_waiting_research_decision',accounting_executed=0,auto_next_phase=False)
    dump('enhancement_phase1_run_manifest.json',previous_run)
    decision=read(ARCHIVE/'enhancement_phase2_decision.json')
    decision.update(semantic_attribution_pending=False,targeted_semantic_review_completed=True,full_population_semantic_attribution_performed=False,reviewed_responses=105,reviewed_wrong_responses=57,decision_status='fixed_M2_below_frozen_gate; targeted_closeout_complete; no_new_experiments',candidate_priority='offline_task_adaptation_or_simplification_hypothesis; few_shot_unverified; accounting_control_pending_human_review')
    dump('enhancement_phase2_decision.json',decision)
    assert before=={k:sha(ROOT/k) for k in before}
    for a in annotations:
      for e in ([a['evidence']] if 'evidence' in a else [])+([a['correct_answer_reasoning_counterexample']['evidence']] if 'correct_answer_reasoning_counterexample' in a else []):
        msg=read(ROOT/a['raw_path'])['response']['message'];assert msg[e['field']][e['start']:e['end']]==e['quote']
    dump('closeout_manifest.json',{'date':'2026-12-22','offline_model_calls':0,'network_calls':0,'760_raw_rescoring_matches':True,'input_sha256':before,'frozen_bootstrap_equivalence_checked':True,'bootstrap_replicates':5000,'seed':20261216,'semantic_review':notesummary,'frozen_taxonomy_unchanged':True,'accounting_calls':0,'script_sha256':sha(Path(__file__)),'notes_sha256':sha(ROOT/'scripts/enhancement_phase1_closeout_notes.py'),'historical_reports_archive':rel(ARCHIVE),'outputs_sha256':{rel(p):sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='closeout_manifest.json'},'reproduce':'Python -X utf8 scripts/closeout_enhancement_phase1.py'})
    for n in FILES+('enhancement_phase1_run_manifest.json','enhancement_phase2_decision.json'):shutil.copy2(OUT/n,BASE/n)
    print(json.dumps({'out':str(OUT),'760_inputs_unchanged':True,'attributions':105,'wrong_attributions':57,'model_calls':0}))

def render(perf,paired,annotations,subset,su,coverage,costs,costpairs,routecost,notesummary,native,groups):
    common='本轮仅离线分析760份已保存响应，不新增模型/付费API/余额GET。760=576主面板+184补充，剩余64控制仍未执行，整个824阶段未结束。开发模板、8状态组及43题复用、历史2419条Gold曝光保留；不是最终独立测试。Thinking只作为可观察文本证据。'
    tables=[]
    for panel in ('balanced_144','expanded_190','complete_suite_58'):
      tables.append('## '+panel+'\n\n'+table(['方法','Overall正确/错/n','Overall','Core Macro','T1正确/n','T2正确/n','T3正确/n','条件正确/n','主体正确/n','绑定正确/n','协议率','截断率'],[[m,f"{p['overall']['correct']}/{p['overall']['incorrect']}/{p['overall']['n']}",percent(p['overall']['accuracy']),percent(p['core_macro']),*[f"{p['tasks'][t]['correct']}/{p['tasks'][t]['n']}" for t in TASKS],percent(p['overall']['protocol_rate']),percent(p['overall']['truncation_rate'])] for m,p in perf[panel].items()]))
    pt='\n\n'.join(tables)
    pairtable=table(['比较（后−前）','范围','n','双对','错转对','对转错','双错','修复率','退化率','净变化','状态组95%区间'],[[p['method']+'−'+p['baseline'],p['scope'],p['n'],p['both_correct'],p['wrong_to_correct'],p['correct_to_wrong'],p['both_wrong'],percent(p['repair_rate']),percent(p['degradation_rate']),percent(p['net_change']),str([round(x*100,2) for x in p['bootstrap'][0]['paired_difference_95ci']])] for p in paired if p['panel']=='balanced_144'])
    md('enhancement_phase1_experiment_report.md','# enhancement_phase1_v1离线收尾报告\n\n'+common+'\n\n'+pt+'\n\n## 口径核查\n\n初报45.83%是144平衡面板三任务等权Macro，M2与B1均33/72；T3是独立的9/24对8/24，彼此一致但不是同一指标。190面板T3仍为原24题；T2扩展至39题，因此Core必须等权平均各任务准确率，不能直接用总核心正确/总核心数代替。完整配套子集58题、2状态组，T1/T2/T3分母2/17/2，Macro同样不可用21题 pooled准确率替代。各任务错误数为n−正确数，全部字段及样本ID见JSON。\n\n## M2与同长度B2\n\n144面板M2 Core45.83%对B2 41.67%，差+4.17个百分点；T3反而9/24对11/24，差−8.33个百分点。M2 T2为20/24、B2为12/24，但T1为4/24对7/24。190面板M2 Core41.99%，B2 42.95%，方向不再相同；扩展结果不能替代主要面板。整体不支持针对性M2统一优于Generic Check。\n\n'+pairtable+'\n\n置信区间为冻结的5000次状态组配对Bootstrap；模板敏感性、四种比较与三个面板所有范围的CI及补充McNemar见paired_comparison.json。核心四格按响应计数，而扩展/配套的净变化和CI采用任务等权Macro，pooled_core_net_change另存，不能混为一谈。T3仅24题，离散且相关，区间不是机制因果证明。\n\n## 结论\n\nM2相较B1核心错转对10、对转错10，是修复和退化相抵；并非几乎没有修复。总体各14，T3修复5、退化4。预设Core提升至少5个百分点未达，不能因T3多一题降低门槛；不进入自动消融。错误原因、配套与成本见同目录专门报告。')
    st=table(['方法','已评阅题数','错误响应分母','主要错误计数'],[[x['method'],35,x['wrong_responses'],str(x['primary_counts'])] for x in subset])
    md('enhancement_phase1_error_transition_report.md','# 配对错误变化与针对性归因\n\n'+common+'\n\n'+pairtable+'\n\n## 归因覆盖与限制\n\n完整覆盖M2−B1和M2−B2正确性变化的32道核心题，三方法共96份响应；再按预先列出的3道三方法均错核心代表题补9份，总105份（57份错误、48份正确对照）。只有这些响应有单Agent文本证据评阅；B0及其余样本未做同等深度归因。冻结旧A/B/C/D/E/U类别不变，主要标签优先可靠可定位的分歧，多重复杂因果保留U2；次要标签可为传播或共现，不相加当独立错误。\n\n'+st+'\n\n以上为结果筛选子集，不能推算760份全量A/B错误分布或方法稳定属性。全量paired outcome可精确统计，但未评阅语义标签必须保留为空/未归因，不能把空标签当无错误。\n\n## 实际证据\n\nA类：M2可以修复初始资源/规则触发错误，但也会新增规则范围、条件零额与helper错误。g011识别题明确援引补充核查A，却把条件不满足当无条件零额；不能把遵循核查措辞等同语义正确。\n\nB类：public_goods-g000单项，B1将cB读15、B2读13，M2正确读2；prisoners_dilemma-g015综合，B1错取S而M2取对P。另一方面M2在ultimatum-g010识别把B的保底条款计入A，dictator-g019综合把给B配捐加给A，说明归属/绑定问题没有普遍解决。\n\n类型迁移：trust-g005综合，B1将B收到转移写为减款（B2类），M2却漏B初始资源、base置0（A6/B4）；public_goods-g003单项，B2把公共池简化成倍率，M2改用扣税池，两者都错但错误表达不同。\n\n可观察过度重议：dictator-g019 M2曾得到A77/B12，随后改为A85/B12；这支持同一文本中正确候选被错误重议覆盖的观察，不能证明引导导致过度推理。dictator-g018识别M2终答ID正确，但explanation把gift扣两遍。auction-g021单项M2终答0正确却把C规则写成B条件，正确终答不证明理解全对。\n\n原生Thinking：B0 trust-g004单项和prisoners_dilemma-g012识别已出现规则/主体、条件与输入检查，原文保存在native_thinking_check_examples.json；B0仍可能误绑定或误解，不能据此证明检查本身有效。B1基础Stepwise本来已经要求主体、条件和绑定，固定M2可能有内容重叠，这是候选解释，不是独立机制消融证据。\n\n忽略引导：未显式复述某模块不能证明内部忽略，本轮不强行赋因。A6：M2相较B1的10个核心修复中，明确原主要A6为'+str(len(notesummary['known_A6_fixes_among_B1_core_errors']))+'例（ID见annotation_coverage），不足以说修复主要来自A6；三方法均错的trust-g004识别和M2 dictator-g016识别仍有初始资源口径错误。未做控制实验，不能排除记账歧义的影响，也不能宣称控制解释已验证。')
    md('enhancement_phase1_local_global_report.md','# 完整配套的局部—整体证据\n\n'+common+'\n\n两组固定状态为'+str(groups)+'。逐条对照参考rule_calculations中subject非空的全部直接编号收益项，公共物品12项、最后通牒5项；包含当前未触发/覆盖项的0，helper不算直接T2。原144主面板选中的一条T2已计入，补充题补齐其余项，不能只检查活跃或正确的项。覆盖映射及逐项问题ID见complete_suite_audit.json。\n\n'+table(['方法','组分母','T1对T3错','全T2对T3错','T1+全T2对T3错','T1/T2有错且T3错','T1/T2有错但T3对','全T2对的条件分母'],[[r[k] for k in ('method','n_groups','T1_correct_T3_wrong','all_T2_correct_T3_wrong','T1_all_T2_correct_T3_wrong','basic_error_T3_wrong','basic_error_T3_correct','all_T2_correct_conditional_denominator')] for r in su])+'\n\n上表前五项统一以2组为分母；若条件化于“全部T2正确”，B0/B2/M2分母为0，必须NA，不可写0%失败率；B1分母1且该组T3正确。因此已有配套没有“所有单项都对但综合错”的直接反例，不能支持只缺组合的强论断。B2公共物品存在单项有错但综合正确，B1最后通牒T1/全T2正确但条件/部分字段仍错，进一步说明输出与子能力不是稳定单向包含。\n\nT1按原任务只问一个目标主体，主体辅助也只问一条规则；绑定补齐所有数值字段，未为bool/categorical另造读取协议。故这是完整直接收益项T2覆盖，不是全参与者T1及全部基础能力完备证明。只有两组且使用开发模板，不外推模型全局组合瓶颈。\n\n该58题子集的Overall、Macro及六任务准确率在performance JSON单列，不与144或190混淆；组内多个问题不当作独立能力样本。')
    ct=table(['方法','调用','输入Token','联合输出Token','均秒','中位秒','P95秒','累计请求小时','累计token生成小时'],[[m,v['n'],v['input_tokens']['sum'],v['output_tokens']['sum'],round(v['wall_seconds']['mean'],3),round(v['wall_seconds']['median'],3),round(v['wall_seconds']['p95'],3),round(v['wall_seconds']['sum']/3600,3),round(v['eval_seconds']['sum']/3600,3)] for m,v in costs['balanced_144'].items()])
    md('enhancement_phase1_cost_analysis.md','# 推理成本与工程完整性\n\n'+common+'\n\n144题同题比较：\n\n'+ct+'\n\n190题、58题完整配套的输入/输出、Thinking字符、均值/中位/P95、累计请求与引擎token生成时间均见cost_statistics.json。请求wall_seconds含HTTP和等待，eval_duration仅引擎生成，不能混称。独立Thinking Token继续NA。\n\n'+table(['比较','配对均耗时差秒','状态组95%区间秒','累计请求耗时比'],[[r['method']+'−'+r['baseline'],round(r['wall_mean_difference_seconds'],3),[round(x,3) for x in r['paired_state_95ci_seconds']],round(r['wall_ratio'],4)] for r in costpairs])+'\n\nB2/M2不仅追加均158 Token，全部190题实际prompt_eval_count逐题也相等；144题输入总数同为137500。M2平均39.58秒、B2 38.37秒，约+3.15%，输出111833对107888；不支持“成本完全相同”，也未达到预声明1.5倍工程预警。是否可称统计上清晰的成本差异以配对区间是否跨0为依据，不能由均值差直接说显著。缓存、顺序、CPU状态等仍混杂；输出长度差异不直接解释成内部推理机制。\n\n全部760响应均received，0推理请求失败、0答案重试、0协议错误、0截断，原始响应及冻结哈希核验通过。stderr有'+str(costs['engineering']['recorded_heartbeat_permission_exceptions'])+'次记录的进度线程文件替换权限异常，定时心跳线程因此可能中断；主线程请求边界及最终进度仍保存。该异常不能等同模型推理失败，也不能宣称30秒监控全程正常。完成标记、精确请求ID集合及760个raw哈希共同支持采集完整。\n\n无功率/电价实测，电费NA；本轮新增模型调用0，付费API0。后续CPU情景仅供决策，不触发执行。')
    cases=[]
    for a in annotations:
      if not a['correct'] or 'correct_answer_reasoning_counterexample' in a:
        cases.append('## '+a['question_id']+' / '+a['method']+'\n\n状态：`'+json.dumps(a['game_state'],ensure_ascii=False)+'`\n\n公开规则：`'+json.dumps(a['public_rules'],ensure_ascii=False)+'`\n\n标准答案：`'+json.dumps(a['gold_answer'],ensure_ascii=False)+'`\n\n逐项参考：`'+json.dumps(a['reference_calculation'],ensure_ascii=False)+'`\n\n模型终答：\n\n```json\n'+a['final_content']+'\n```\n\n归因/观察：'+a.get('observation','')+'；主标签='+str(a['primary_error'])+'；次要='+str(a['secondary_errors'])+'；置信度='+str(a['confidence'])+'\n\n证据：\n\n```json\n'+json.dumps(a.get('evidence',a.get('correct_answer_reasoning_counterexample')),ensure_ascii=False,indent=2)+'\n```\n\n原文：'+a['raw_path']+'；完整Thinking字段：response.message.thinking。若为正确终答对照，其中推理错误不计入错误终答分布。')
    md('enhancement_phase1_representative_cases.md','# 逐题证据与正确对照\n\n'+common+'\n\n57份错误及6份正确终答但可观察过程仍错的重点对照见下；另有48份正确对照的结构化记录在targeted_error_attribution.jsonl，不把它们的全部中间推理认证为正确。所有例子来自固定32个变化题及3个双错代表题，不能当总体频率样本。\n\n'+'\n\n'.join(cases))
    md('enhancement_phase2_decision.md','# 技术路线决策证据\n\n'+common+'\n\n决定：暂缓固定M2整体扩展，不进入消融，维持原至少5个百分点Core改善且优于B2、T3不降的门槛；当前M2−B1 Core为0，T3+1题不足以替代辅助主门。\n\n'+table(['路线','当前证据','风险/缺口','未来CPU情景（未执行）','判断'],[
      ['A 针对性Few-shot','变量绑定、规则范围及主体错配可由示例澄清，具有研究动机','本轮完全没有Few-shot对照；不能因M2失败推出Few-shot有效，存在检索错配及开发集过拟合','144题两方法约'+str([round(x,2) for x in routecost['A_two_methods_144_hours_scenario']])+'小时，假设示例方法为B1的1.5–2倍','保留候选，证据尚不支持直接宣布转向成功路线'],
      ['B 任务自适应/精简引导','固定检查可修复又可引错；T2保持20/24而T1下降，辅助主体也下降；Direct已有类似核查；有正确候选被后续重议覆盖的文本','动态选择器、精简提示均未实现或验证；不得从文本推断内部因果','若未来按144题两方法，以现B1/M2代理约'+str(round(routecost['B_two_methods_144_proxy_hours'],2))+'小时，真实新方法未知','优先形成离线最小假设；不是自动实施新实验或继续原M2消融'],
      ['C 先补记账控制','仍存在初始资源口径错误，控制能帮助区分定义清晰化影响','16题独立人工复核未完；控制不能自动解释所有绑定/条件退化，也不能挽救零Core净增','64调用同任务代理约'+str(round(routecost['C_64_calls_task_matched_hours'],2))+'小时，压力'+str([round(x,2) for x in routecost['C_stress_hours']])+'小时','仅在独立复核及后续明确执行指令下考虑；当前继续暂缓']])+'\n\n建议的研究排序是先保留固定M2负结果与题型差异，再比较B的精简/任务适配假设与A的示例假设；C作为记账机制解释补充，不将其设为重写已有负结果的前置条件。已确认核心修复中A6仅2/10，不能说M2主要靠A6，也不能据这个结果筛选子集推算全量错误占比。\n\n所有路线均需未来独立研究决策和新执行授权。不给出预测准确率提升，不把开发结果称独立测试泛化，不以少数成功例证明整体有效。本轮结束停止，64调用0、训练0、4B0、新增强实验0。')
    # Accounting packet adds reference calculations without changing the already issued review packet/hash.
    control=jl(BASE/'public/accounting.jsonl');gg={g['sample_id']:g for g in jl(BASE/'offline_reference/gold.jsonl')}
    original=[s for s in control if s['wording_id']=='original'];supp=[]
    for s in original:
      other=next(x for x in control if x['group_id']==s['group_id'] and x['task_type']==s['task_type'] and x['wording_id']=='clarified');assert gg[s['sample_id']]['answer']==gg[other['sample_id']]['answer']
      supp.append({'original_id':s['sample_id'],'clarified_id':other['sample_id'],'standard_answer_original':gg[s['sample_id']]['answer'],'standard_answer_clarified':gg[other['sample_id']]['answer'],'reference_calculations':gg[s['sample_id']]['rule_calculations'],'reference_event_trace':gg[s['sample_id']]['trace'],'independent_human_review':'PENDING'})
    dump('accounting_reference_calculations.json',supp)
    md('accounting_reference_calculations.md','# 16题记账控制参考计算补充\n\n原完整题面对照包保持不变：../offline_reference/accounting_human_review_packet.md。本文件补充逐项参考与事件轨迹，答案一致16/16仅为自动核对，不是独立人工语义验证；64次仍未运行。\n\n'+'\n\n'.join('## '+r['original_id']+'\n\n```json\n'+json.dumps(r,ensure_ascii=False,indent=2)+'\n```' for r in supp))

if __name__=='__main__':main()
