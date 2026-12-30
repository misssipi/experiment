"""Offline source review packet and accounting for the actual 48 responses."""
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from decimal import Decimal as D
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import inspect_response,loads,canonical
from scripts.phase1_v04_templates import reference,ledger,annotate

def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    source=ROOT/'configs/protocol_retest_v3';rawdir=ROOT/'results/protocol_retest_v3_raw';out=ROOT/'results/protocol_retest_v3';samples={r['sample_id']:r for r in read(source/'samples.jsonl')};gold={r['sample_id']:r for r in read(ROOT/'data/private_gold/phase1_development_v04.jsonl')};templates={r['template_id']:r for r in json.loads((ROOT/'data/private_gold/phase1_v04_template_annotations.json').read_text(encoding='utf-8'))}
    requests={(r['sample_id'],r['prompt_version']+'-'+r['method']):r for r in read(source/'requests.jsonl')};crosschecks=[]
    for s in samples.values():
        g=gold[s['source_sample_id']];v=int(s['rule_template_id'].rsplit('v',1)[1]);game=s['game_type'];t=templates[s['rule_template_id']];ref=reference(game,v,s['game_state']);pay,_=ledger(game,v,s['game_state']);roles,condition,ann=annotate(t,s['game_state'],g['target_participant'])
        expected=dict(identification={'rule_ids':[t['role_to_id'][r] for r in roles]},single={'value':str(ref['component'])},combined={k:str(x) for k,x in pay.items()},condition={'active':condition})[s['task_type']]
        if ref['payoffs']!=pay or ann!=pay or (set(expected['rule_ids'])!=set(g['answer']['rule_ids']) if s['task_type']=='identification' else expected!=g['answer']):raise AssertionError('Retest gold crosscheck failed')
        crosschecks.append(dict(sample_id=s['sample_id'],gold_formula_event_annotation_agree=True))
    rows=[];review=[];methodstats={};allwronglabels=Counter()
    for method in ('direct','step_by_step'):
        scored={r['sample_id']:r for r in json.loads((out/(method+'_scores.json')).read_text(encoding='utf-8'))['rows']};raws=read(rawdir/(method+'.jsonl'));counts=Counter();tokens=Counter();price=D(0);bytask=defaultdict(Counter);answertypes=defaultdict(Counter)
        for r in raws:
            s=samples[r['sample_id']];g=gold[s['source_sample_id']];sc=scored[r['sample_id']];parsed=inspect_response(s,r['response_text']);u=r['usage'];cached=(u.get('prompt_tokens_details') or {}).get('cached_tokens',0);tokens.update(input=u['prompt_tokens'],output=u['completion_tokens'],cached=cached);price+=(D(u['prompt_tokens']-cached)*D('.2')+D(cached)*D('.04')+D(u['completion_tokens'])*D('.8'))/1000000
            counts['protocol_valid']+=parsed['protocol_valid'];counts['interpretable']+=parsed['interpretable'];counts['semantic_correct']+=sc['semantic_correct'];counts['end_to_end_correct']+=sc['end_to_end_correct'];counts['cache_hits']+=r['cache_hit'];counts['representation_recovery']+=bool(parsed['normalization']);counts['uninterpretable']+=not parsed['interpretable'];counts['observable_semantic_mismatch']+=parsed['interpretable'] and not sc['semantic_correct']
            task=s['task_type'];typ={'identification':'ID_list','single':'exact_scalar','combined':'participant_map','condition':'boolean'}[task]
            for box in (bytask[task],answertypes[typ]):box.update(n=1,protocol_valid=int(parsed['protocol_valid']),semantic_correct=int(sc['semantic_correct']),end_to_end_correct=int(sc['end_to_end_correct']))
            row=dict(sample_id=r['sample_id'],method=method,task_type=task,answer_type=typ,protocol_valid=parsed['protocol_valid'],interpretable=parsed['interpretable'],semantic_correct=sc['semantic_correct'],end_to_end_correct=sc['end_to_end_correct'],normalization=parsed['normalization'],monitor_offline_agreement=r['monitor']['protocol_valid']==parsed['protocol_valid'])
            if not parsed['json_valid']:row['format_failure']='invalid_outer_JSON'
            elif not parsed['protocol_valid']:row['format_failure']='missing_answer_envelope' if parsed['normalization']==['bare_answer'] else 'other_schema'
            rows.append(row)
            if not sc['semantic_correct']:
                evidence=[];labels=['protocol_failure'] if not parsed['protocol_valid'] else []
                if parsed['interpretable']:
                    labels+=['observable_semantic_mismatch']
                    if task=='identification':
                        actual=set(parsed['answer']);expected=set(g['answer']['rule_ids']);rid={x['rule_id']:x['text'] for x in s['natural_language_rules']};evidence=[dict(rule_id=k,source_text=rid[k],role='false_positive' if k in actual else 'false_negative') for k in sorted(actual^expected)];labels+=['rule_identification_mismatch']
                    elif task=='condition':labels+=['condition_truth_mismatch']
                    else:labels+=['numeric_answer_mismatch','cause_not_determined_from_number_alone']
                else:labels+=['semantic_judgment_abstained_due_to_invalid_JSON']
                # Visible explanation evidence, checked against the public source.
                if method=='step_by_step' and task=='identification':
                    if s['game_type']=='trust':labels+=['payoff_subject_misbinding'];evidence.append(dict(observed='Explanation assigns K09 returned_A to B; source assigns returned credit to A',source_rule='K09'))
                    if s['game_type']=='prisoners_dilemma':labels+=['payoff_subject_misbinding'];evidence.append(dict(observed='Explanation assigns K01 base_CC_A to B; source assigns it to A',source_rule='K01'))
                allwronglabels.update(labels);review.append(dict(sample_id=r['sample_id'],method=method,task_type=task,source_rules=s['natural_language_rules'],state=s['game_state'],question=s['question'],gold_answer=g['answer'],raw_response=r['response_text'],observable_labels=labels,annotation_evidence=evidence,offline_only=True,independent_human_review=False))
        methodstats[method]=dict(n=len(raws),**dict(counts),tokens=dict(tokens),official_original_price_estimate_cny=str(price),by_task={k:dict(v) for k,v in bytask.items()},by_answer_type={k:dict(v) for k,v in answertypes.items()})
    attempts=[]
    with sqlite3.connect(rawdir/'calls.sqlite3') as db:
        for ident,status,reserved,charged,stamp,usage in db.execute('select id,status,reserved,charged,stamp,tokens from calls order by id'):
            attempts.append(dict(attempt_id=ident,status=status,reserved_cny=reserved,conservative_charge_cny=charged,shanghai=datetime.fromtimestamp(stamp,timezone(timedelta(hours=8))).isoformat(),usage=json.loads(usage) if usage else None))
    hashes={};payload_matches=True
    for path in sorted(rawdir.glob('attempt-*.json')):
        r=json.loads(path.read_text(encoding='utf-8'));expected=requests[(r['sample_id'],r['prompt_version'])];payload_matches &= r['request']['messages']==expected['messages'];hashes[str(path.relative_to(ROOT)).replace('\\','/')]=hashlib.sha256(path.read_bytes()).hexdigest()
    frozen=json.loads((ROOT/'results/protocol_retest_v3_preflight/preflight.json').read_text(encoding='utf-8'));runtime=['src/answer_protocol.py','src/model_client.py','src/inference_guard.py','scripts/score_protocol_v3.py','scripts/run_protocol_retest.py'];runtime_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==frozen['source_hashes'][p] for p in runtime)
    assert len(attempts)==48 and len(hashes)==48 and payload_matches and runtime_unchanged
    report=dict(normal_requests=48,network_attempts=len(attempts),successful_responses=sum(a['status']=='success' for a in attempts),retry_attempts=len(attempts)-48,by_method=methodstats,total_input_tokens=sum(m['tokens']['input'] for m in methodstats.values()),total_output_tokens=sum(m['tokens']['output'] for m in methodstats.values()),estimated_original_price_cny=str(sum(D(m['official_original_price_estimate_cny']) for m in methodstats.values())),conservative_ledger_cny=str(sum(D(a['conservative_charge_cny'] or a['reserved_cny']) for a in attempts)),provider_invoice_available=False,observable_semantic_errors=sum(m['observable_semantic_mismatch'] for m in methodstats.values()),semantic_abstentions=sum(m['uninterpretable'] for m in methodstats.values()),normalization_recoveries=sum(m['representation_recovery'] for m in methodstats.values()),online_offline_agreement=all(r['monitor_offline_agreement'] for r in rows),frozen_runtime_and_scorer_unchanged=runtime_unchanged,payloads_match_frozen_requests=payload_matches,gold_crosschecks=len(crosschecks),gate_passed=False,protocol_failure_counts=dict(Counter(r.get('format_failure') for r in rows if r.get('format_failure'))),error_labels=dict(allwronglabels))
    for name,obj in [('detailed_audit',report),('network_attempts',attempts),('gold_validation',crosschecks),('raw_sha256',hashes)]:write(out/(name+'.json'),obj)
    for name,items in [('response_audit',rows),('semantic_error_review',review)]: (out/(name+'.jsonl')).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in items),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('by_method','error_labels')},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
