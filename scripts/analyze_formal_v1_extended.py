"""Supplementary OFFLINE analysis. Does not alter frozen scorer or SAP.

Incomplete execution yields observed-response diagnostics, never a full ranking.
New descriptive strata and case annotations are explicitly supplementary.
"""
from collections import Counter,defaultdict
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.task_answer_protocol import inspect_response
CORE=('identification','single','combined')
OUT=ROOT/'results/formal_v1_analysis'
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def rows(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def safe(v):
    if isinstance(v,(Fraction,Decimal)):return str(v)
    if isinstance(v,dict):return {k:safe(x) for k,x in v.items()}
    if isinstance(v,list):return [safe(x) for x in v]
    return v
def write(p,obj):p.write_text(json.dumps(safe(obj),ensure_ascii=False,indent=2),encoding='utf-8')
def aggregate(rs):
    n=len(rs)
    return dict(n=n,protocol_compliance=sum(r['protocol_valid'] for r in rs)/n if n else None,valid_extraction=sum(r['interpretable'] for r in rs)/n if n else None,semantic_accuracy=sum(r['semantic_correct'] for r in rs)/n if n else None,end_to_end_accuracy=sum(r['end_to_end_correct'] for r in rs)/n if n else None,core_n=sum(r['task_type'] in CORE for r in rs),templates=len({r['rule_template_id'] for r in rs}))
def main():
    rawpath=ROOT/'results/formal_v05_raw/predictions.jsonl'
    if not rawpath.exists():raise SystemExit('No actual formal responses')
    OUT.mkdir(exist_ok=True);pred=rows('results/formal_v05_raw/predictions.jsonl');requests=rows('configs/formal_v05/requests.jsonl');samples={r['sample_id']:r for r in rows('configs/formal_v05/samples.jsonl')};gold={r['sample_id']:r for r in rows('data/private_gold/benchmark_v1/answers.jsonl')};scored=read('results/formal_v05/scored_rows.json');summary=read('results/formal_v05/summary.json');complete=summary['complete'];registry={r['model']:r for r in read('configs/formal_v05/model_registry.json')}
    request_ids={(r['sample_id'],r['model'],r['method']):r for r in rows('results/formal_v1_preflight/request_index.jsonl')}
    expected={(r['sample_id'],r['model'],r['method']) for r in requests};actual={(r['sample_id'],r['model'],r['method']) for r in pred};assert actual<=expected and len(actual)==len(pred)
    bycell={};observed={};allrecords=[];cases=[];tags=Counter();cost=Decimal(0);rawmap={};rawhash={}
    for p in (ROOT/'results/formal_v05_raw').glob('attempt-*.json'):
        a=json.loads(p.read_text(encoding='utf-8'));method='step_by_step' if a['prompt_version'].endswith('step_by_step') else 'direct';rawmap[a['sample_id'],a['request']['model'],method]=(str(p.relative_to(ROOT)).replace('\\','/'),a);rawhash[str(p.relative_to(ROOT)).replace('\\','/')]=hashlib.sha256(p.read_bytes()).hexdigest()
    with sqlite3.connect(ROOT/'results/formal_v05_raw/calls.sqlite3') as db:
        attempts=db.execute('select id,status,stamp,cachekey from calls order by id').fetchall()
    agreement=True
    attempt_time={r[0]:r[2] for r in attempts}
    for key,result in scored.items():
        model,method=key.split('|');received={r['sample_id']:r for r in pred if r['model']==model and r['method']==method};rs=[r for r in result['rows'] if r['sample_id'] in received];observed[key]=rs;bycell[key]=dict(planned=1049,received=len(rs),observed_only=aggregate(rs),core=aggregate([r for r in rs if r['task_type'] in CORE]),auxiliary=aggregate([r for r in rs if r['task_type'] not in CORE]),by_task={t:aggregate([r for r in rs if r['task_type']==t]) for t in sorted({r['task_type'] for r in rs})},by_game={g:aggregate([r for r in rs if r['game_type']==g]) for g in sorted({r['game_type'] for r in rs})},by_split={g:aggregate([r for r in rs if r['split']==g]) for g in sorted({r['split'] for r in rs})})
        for r in rs:
            p=received[r['sample_id']];sample=samples[r['sample_id']];parsed=inspect_response(sample,p['response_text']);agreement &= {k:v for k,v in parsed.items() if k!='answer'}==p['monitor'];rawref,a=rawmap[r['sample_id'],model,method];u=p.get('usage') or {};price=registry[model];known_usage=all(type(u.get(k)) is int for k in ('prompt_tokens','completion_tokens'));estimate=(Decimal(u['prompt_tokens'])*Decimal(price['input_price'])+Decimal(u['completion_tokens'])*Decimal(price['output_price']))/1000000 if known_usage else None;cost+=estimate if estimate is not None else Decimal(0)
            rec=dict(sample_id=r['sample_id'],model=model,method=method,request_id=request_ids[r['sample_id'],model,method]['request_id'],request_ordinal=request_ids[r['sample_id'],model,method]['ordinal'],request_key=hashlib.sha256(json.dumps([summary['request_sha256'],r['sample_id'],model,method]).encode()).hexdigest(),attempt_id=a.get('attempt_id'),request_time_unix=attempt_time.get(a.get('attempt_id')),server_created=a['response'].get('created'),request_parameters={k:v for k,v in a['request'].items() if k!='messages'},response_text=p['response_text'],extracted_answer=parsed.get('answer'),normalization=parsed['normalization'],protocol_valid=r['protocol_valid'],interpretable=r['interpretable'],semantic_correct=r['semantic_correct'],end_to_end_correct=r['end_to_end_correct'],error_or_abstention=parsed.get('error'),usage=u,latency_seconds=a['latency_seconds'],estimated_original_busy_no_discount_cny=str(estimate) if estimate is not None else None,raw_response_file=rawref,dataset_sha256=summary['dataset_sha256'],request_sha256=summary['request_sha256']);allrecords.append(rec)
            if not r['semantic_correct'] or not r['protocol_valid']:
                labels=[];evidence=[];added=[];omitted=[]
                if not r['protocol_valid']:labels.append('protocol_nonconformance');evidence.append('Fails frozen strict output protocol')
                if not r['interpretable']:labels.append('unparseable_abstention');evidence.append('Frozen deterministic extraction abstained; no semantic cause inferred')
                elif not r['semantic_correct']:
                    labels.append(dict(identification='rule_identification_mismatch',single='single_payoff_mismatch',combined='combined_payoff_mismatch',condition='condition_truth_mismatch',subject='payoff_subject_mismatch',binding='input_binding_answer_mismatch')[r['task_type']]);evidence.append('Explicit extracted answer differs from independently validated reference')
                    if r['task_type']=='identification':added=sorted(set(parsed['answer'])-set(gold[r['sample_id']]['answer']));omitted=sorted(set(gold[r['sample_id']]['answer'])-set(parsed['answer']));evidence.append(dict(unsupported_selected_ids=added,omitted_reference_ids=omitted))
                tags.update(labels);cases.append(dict(**rec,game_type=r['game_type'],task_type=r['task_type'],rule_template_id=r['rule_template_id'],source_rules=sample['natural_language_rules'],game_state=sample['game_state'],question=sample['question'],reference_answer=gold[r['sample_id']]['answer'],error_labels=labels,observable_evidence=evidence,involved_rule_ids=sorted(set(added+omitted)),evidence_level='observable_output_difference_or_protocol',phenomenon_confidence='high',internal_cause_confidence='unknown',annotation_status='conservative_automatic_observation; causal source review required',offline_gold_only=True))
    assert agreement
    prompt_pairs={};single_combined={};common=defaultdict(list)
    for key,rs in observed.items():
        for r in rs:
            if not r['semantic_correct']:common[r['sample_id']].append(dict(cell=key,interpretable=r['interpretable']))
        groups=defaultdict(dict)
        for r in rs:
            sample=samples[r['sample_id']]
            if sample.get('wording_id')=='canonical' and '-contrast' not in r['sample_id'] and r['task_type'] in ('single','combined'):groups[r['group_id']][r['task_type']]=r
        paired=[g for g in groups.values() if set(g)=={'single','combined'}]
        single_combined[key]=dict(matched_state_groups=len(paired),single_correct=sum(g['single']['semantic_correct'] for g in paired),combined_correct=sum(g['combined']['semantic_correct'] for g in paired),scope='same canonical state only; output width, selected item and computation differ; not causal')
    for model in ('qwen3.7-flash-2026-07-15','deepseek-v4.1-flash-1017'):
        direct={r['sample_id']:r for r in observed[model+'|direct']};steps={r['sample_id']:r for r in observed[model+'|step_by_step']};ids=set(direct)&set(steps);joint=Counter((direct[s]['semantic_correct'],steps[s]['semantic_correct']) for s in ids)
        prompt_pairs[model]=dict(observed_paired=len(ids),both_correct=joint[True,True],direct_only=joint[True,False],steps_only=joint[False,True],both_wrong=joint[False,False],by_task={t:dict(n=sum(direct[s]['task_type']==t for s in ids),improved=sum(direct[s]['task_type']==t and not direct[s]['semantic_correct'] and steps[s]['semantic_correct'] for s in ids),regressed=sum(direct[s]['task_type']==t and direct[s]['semantic_correct'] and not steps[s]['semantic_correct'] for s in ids)) for t in sorted({direct[s]['task_type'] for s in ids})})
    shared=[dict(sample_id=s,cells=xs,model_count=len({x['cell'].split('|')[0] for x in xs})) for s,xs in common.items() if len({x['cell'].split('|')[0] for x in xs})>=2]
    status_counts=Counter(a[1] for a in attempts);unique_attempt_keys=Counter(a[3] for a in attempts);integrity=dict(planned=6294,received=len(pred),completion_fraction=len(pred)/6294,complete=complete,network_attempts=len(attempts),unique_requests_attempted=len(unique_attempt_keys),success_responses=status_counts['success'],network_failure_attempts=sum(n for s,n in status_counts.items() if s.startswith('error')),retry_attempts=sum(n-1 for n in unique_attempt_keys.values()),missing_requests=len(expected-actual),duplicate_predictions=len(pred)-len(actual),truncations=sum(r['finish_reason']=='length' for r in pred),strict_protocol_failures=sum(not r['monitor']['protocol_valid'] for r in pred),unparseable=sum(not r['monitor']['interpretable'] for r in pred),cached_replays=sum(r['cache_hit'] for r in pred),status_counts=dict(status_counts),all_monitor_fields_agree=agreement,input_tokens=sum((r.get('usage') or {}).get('prompt_tokens',0) for r in pred),output_tokens=sum((r.get('usage') or {}).get('completion_tokens',0) for r in pred),estimated_original_busy_no_discount_cny=str(cost),conservative_ledger=read('results/formal_v05_raw/cost_report.json')['upper_estimated_cost_cny'],billing='estimate only, not provider invoice',scope='Complete formal result' if complete else 'Engineering-stopped/incomplete fixed-prefix diagnostics; NO full-benchmark ranking or RQ claims')
    report=dict(complete=complete,analysis_status='full_formal' if complete else 'partial_diagnostic',by_cell=bycell,prompt_joint=prompt_pairs,single_combined_matched=single_combined,observed_error_label_counts=dict(tags),cross_model_shared_errors=shared,causal_annotation='Output phenomena only; no invented arithmetic/ordering/transfer causes',new_analysis_status='Supplementary descriptive/exploratory; original frozen statistics retained separately')
    for name,obj in [('integrity',integrity),('extended_analysis',report),('raw_sha256',rawhash)]:write(OUT/(name+'.json'),obj)
    for name,rs in [('response_records',allrecords),('real_error_cases',cases)]: (OUT/(name+'.jsonl')).write_text(''.join(json.dumps(safe(r),ensure_ascii=False)+'\n' for r in rs),encoding='utf-8')
    print(json.dumps(integrity,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
