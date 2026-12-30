"""POST-HOC, offline shape-adapter sensitivity. Never replaces strict scoring.

All transformations are type/wrapper based, without consulting Gold. No paid calls,
rule repair or feedback to the model. Keep the monitoring failure visible.
"""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_protocol import parse_response
from scripts.score_phase1 import score
from scripts.analyze_phase1_v04 import paired

OUT=ROOT/'results/phase1_pilot_v04'
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]
def last_answer(text):
    if not isinstance(text,str):return None
    i=text.rfind('"answer"');colon=text.find(':',i) if i>=0 else -1
    if colon<0:return None
    suffix=text[colon+1:].lstrip()
    try:
        _,end=json.JSONDecoder().raw_decode(suffix)
        p=parse_response('{"answer":'+suffix[:end]+'}')
        return p.get('answer') if p['protocol_valid'] else None
    except ValueError:return None

def normalize(sample,text):
    p=parse_response(text);value=p.get('answer') if p['protocol_valid'] else last_answer(text);changes=[]
    if not p['protocol_valid'] and value is not None:changes.append('last_answer_recovery_from_invalid_outer_json')
    if isinstance(value,dict) and set(value)=={'answer_format'} and isinstance(value['answer_format'],dict):
        value=value['answer_format'];changes.append('unwrap_single_answer_format_object')
    task=sample['task_type']
    if task=='condition' and type(value)is bool:value={'active':value};changes.append('boolean_to_active_object')
    if task=='single' and type(value)in(str,int):value={'value':value};changes.append('scalar_to_value_object')
    if task=='identification' and isinstance(value,list) and all(type(x)is str for x in value):value={'rule_ids':value};changes.append('list_to_rule_ids_object')
    # No string-to-boolean, no guessed values, no rounding or rules-informed repair.
    return value,changes

def main():
    public=read(ROOT/'configs/phase1_pilot_v04/samples.jsonl');lookup={r['sample_id']:r for r in public}
    gold=[r for r in read(ROOT/'data/private_gold/phase1_development_v04.jsonl') if r['sample_id'] in lookup];gl={r['sample_id']:r for r in gold}
    results={};changes={};queue=[]
    for method in ('direct','step_by_step'):
        predictions=[];change_rows=[];raws=read(ROOT/f'results/phase1_pilot_v04_raw/{method}.jsonl');byid={r['sample_id']:r for r in raws}
        for row in raws:
            answer,how=normalize(lookup[row['sample_id']],row['response_text'])
            predictions.append(dict(sample_id=row['sample_id'],response_text=json.dumps({'answer':answer})))
            if how:change_rows.append(dict(sample_id=row['sample_id'],transformations=how))
        result=score(predictions,gold);results[method]=result;changes[method]=change_rows
        (OUT/(method+'_posthoc_content_scores.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        for r in result['rows']:
            if not r['correct']:
                row=byid[r['sample_id']];sample=lookup[r['sample_id']];answer,how=normalize(sample,row['response_text'])
                queue.append(dict(sample_id=r['sample_id'],method=method,task_type=r['task_type'],template=r['rule_template_id'],
                                  rules=sample['natural_language_rules'],state=sample['game_state'],question=sample['question'],
                                  expected=gl[r['sample_id']]['answer'],normalized_answer=answer,raw_response=row['response_text'],posthoc_only=True))
    summary=dict(label='POST-HOC CONTENT SENSITIVITY, NOT PRIMARY',gold_independent_adapter=True,primary_scores_unchanged=True,
                 transformations=changes,methods={m:r['summary'] for m,r in results.items()},by_task={m:r['by_task'] for m,r in results.items()},
                 paired=paired(results['direct']['rows'],results['step_by_step']['rows']),wrong_after_shape_adapter=len(queue),
                 scientific_limit='Adapters chosen after observing failures. Do not relabel this as preregistered or stable rule-understanding gain.',new_model_calls=0)
    (OUT/'posthoc_content_sensitivity.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'content_review_queue.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in queue),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('transformations','paired')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
