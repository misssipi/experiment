"""Offline provenance, contrast completeness and token planning; no API calls."""
from collections import Counter
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import loads
def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def rows(path):return [json.loads(x) for x in (ROOT/path).read_text(encoding='utf-8').splitlines() if x.strip()]
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def distribution(values):
    s=sorted(values)
    return dict(n=len(s),mean=statistics.mean(s),median=statistics.median(s),p95=s[int(.95*(len(s)-1))],minimum=s[0],maximum=s[-1])
def content_bytes(messages):return sum(len(m['content'].encode('utf-8')) for m in messages)
def main():
    pre=read('results/protocol_confirmation_v31_preflight/preflight.json');raw=[];failures=[]
    manifest=rows('configs/protocol_confirmation_v31/requests.jsonl');req={(r['sample_id'],r['method']):r for r in manifest}
    source_checks={p:sha(p)==h for p,h in pre['hashes'].items() if not p.endswith('plan.json')}
    assert all(source_checks.values()),'Execution source or frozen inputs changed'
    for method in ('direct','step_by_step'):
        for p in rows('results/protocol_confirmation_v31_raw/'+method+'.jsonl'):
            raw.append(p)
            if not p['monitor']['protocol_valid']:
                try:loads(p['response_text'])
                except (ValueError,TypeError) as exc:
                    failures.append(dict(sample_id=p['sample_id'],method=method,error_type=type(exc).__name__,detail=str(exc),
                        length=len(p['response_text']),finish_reason=p['finish_reason'],interpretation='No extraction or semantic repair applied'))
    attempts=list((ROOT/'results/protocol_confirmation_v31_raw').glob('attempt-*.json'));frozen_match=True;thinking=0
    for path in attempts:
        a=json.loads(path.read_text(encoding='utf-8'));method='step_by_step' if a['prompt_version'].endswith('step_by_step') else 'direct'
        frozen_match &= a['request']['messages']==req[a['sample_id'],method]['messages']
        c=a['response']['choices'][0]['message'];thinking+=bool(c.get('reasoning_content'))
    assert frozen_match and len(attempts)==12
    actual={m:dict(input_tokens=distribution([p['usage']['prompt_tokens'] for p in raw if p['method']==m]),
                   output_tokens=distribution([p['usage']['completion_tokens'] for p in raw if p['method']==m])) for m in ('direct','step_by_step')}
    ratios=[p['usage']['prompt_tokens']/content_bytes(req[p['sample_id'],p['method']]['messages']) for p in raw]
    formal=rows('configs/formal_v05/requests.jsonl');selected={r['sample_id'] for r in rows('configs/formal_v05/samples.jsonl')};coverage=Counter();kinds=Counter();relations=Counter();complete=[]
    public_pairs=rows('data/formal_candidate_v05/contrast_pairs.jsonl');gold_pairs={p['pair_id']:p for p in rows('data/private_gold/formal_v05_contrast_gold.jsonl')}
    for p in public_pairs:
        n=sum(s in selected for s in (p['left'],p['right']));coverage[str(n)]+=1
        if n==2:
            kinds[p['perturbation_type']]+=1;relations[gold_pairs[p['pair_id']]['expected_relation']]+=1;complete.append(p['pair_id'])
    assert coverage['1']==0 and coverage['2']==284
    formal_stats={stage:dict(content_utf8_bytes=distribution([content_bytes(r['messages']) for r in formal if r['stage']==stage]),
        content_characters=distribution([sum(len(m['content']) for m in r['messages']) for r in formal if r['stage']==stage]),
        qwen_proxy_tokens=distribution([content_bytes(r['messages'])*statistics.median(ratios) for r in formal if r['stage']==stage])) for stage in ('access_check','formal')}
    registry=read('configs/formal_v05/model_registry.json');b0=[]
    for model in registry:
        rs=[r for r in formal if r['stage']=='access_check' and r['model']==model['model']]
        amount=(D(5000*len(rs))*D(model['input_price'])+D(150*len(rs))*D(model['output_price']))/1000000
        reserves=[]
        for r in rs:
            payload=dict(model=r['model'],messages=r['messages'],temperature=0,max_tokens=2048,enable_thinking=False,stream=False)
            encoded=json.dumps(payload,sort_keys=True,ensure_ascii=False)
            reserves.append((D(len(encoded.encode())+8192)*D(model['reserve_input'])+D(2048)*D(model['reserve_output']))/1000000)
        b0.append(dict(model=model['model'],normal_calls=len(rs),input_plan_tokens=5000*len(rs),output_plan_tokens=150*len(rs),planning_cost_cny=str(amount),all_normal_at_max_reservation_cny=str(sum(reserves,D(0))),maximum_attempt_reservation_cny=str(max(reserves))))
    out=ROOT/'results/protocol_confirmation_v31';report=dict(real_responses=12,network_attempts=len(attempts),cache_hits=sum(p['cache_hit'] for p in raw),frozen_request_match=bool(frozen_match),source_hashes_match=source_checks,format_failures=failures,observable_thinking_responses=thinking,by_method_actual_tokens=actual,content_byte_to_qwen_token_ratio=distribution(ratios),formal_input_lengths=formal_stats,formal_contrast_coverage=dict(coverage),complete_contrast_types=dict(kinds),complete_contrast_expected_relation=dict(relations),complete_pair_ids=complete,batch0_cost=b0,batch0_planning_cost_cny=str(sum(D(x['planning_cost_cny']) for x in b0)),batch0_normal_max_reservation_cny=str(sum(D(x['all_normal_at_max_reservation_cny']) for x in b0)),claims=['5000 input tokens is a conservative planning assumption, NOT a measured mean or certified upper bound','Qwen proxy is empirical scaling from 12 targeted development responses, not exact tokenization or a measurement of the other three models','Native schema remains false; proposal protocol is NOT used to re-score these responses'])
    (out/'engineering_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes_match','complete_pair_ids')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
