"""Offline deployment description and budget calibration; never a runtime import."""
from collections import Counter, defaultdict
from contextlib import closing
from decimal import Decimal as D
import json
from pathlib import Path
import sqlite3
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))

def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def rows(path):return [json.loads(x)for x in (ROOT/path).read_text(encoding='utf-8').splitlines()if x.strip()]
def size(r):return sum(len(m['content'].encode('utf-8'))for m in r['messages'])
def stats(values):
    if not values:return None
    seq=sorted(values)
    return dict(n=len(seq),mean=statistics.mean(seq),median=statistics.median(seq),p95=seq[int(.95*(len(seq)-1))],maximum=max(seq))

def main():
    target=ROOT/'results/deepseek_official_compat_v1'
    if not (target/'compatibility_receipt.json').exists():raise ValueError('Run independent frozen scorer first')
    receipt=read(target/'compatibility_receipt.json');scores=read(target/'scores.json')
    pred=rows('results/deepseek_official_compat_v1_raw/predictions.jsonl')
    official_requests=rows('configs/deepseek_official_compat_v1/requests.jsonl')
    old_requests=rows('configs/cross_model_v4/requests.jsonl');old_predictions=rows('results/cross_model_v4_raw/predictions.jsonl')
    old_scores=read('results/cross_model_v4/scores.json');old_model='deepseek-v4.1-flash-1017'
    old_lookup={(r['sample_id'],r['method']):r for r in old_requests if r['model']==old_model}
    if any(r['messages']!=old_lookup[r['sample_id'],r['method']]['messages']for r in official_requests):raise ValueError('Paired prompts are not identical')
    traces=[]
    for path in (ROOT/'results/deepseek_official_compat_v1_raw/deepseek_official').glob('attempt-*.json'):
        traces.append(json.loads(path.read_text(encoding='utf-8')))
    trace_by={(r['sample_id'],r['prompt_version'].removeprefix('payoff-answer-v4.0-terminal-')):r for r in traces}
    old_trace_by={}
    for path in (ROOT/'results/cross_model_v4_raw').glob('attempt-*.json'):
        r=json.loads(path.read_text(encoding='utf-8'))
        if r['request']['model']==old_model:
            method=r['prompt_version'].removeprefix('payoff-answer-v4.0-terminal-')
            old_trace_by[r['sample_id'],method]=r
    cells={};paired={};tokens=defaultdict(int)
    for method in ('direct','step_by_step'):
        new=[r for r in pred if r['method']==method];old=[r for r in old_predictions if r['model']==old_model and r['method']==method]
        def describe(records,scored,latencies):
            u={k:sum(r['usage'].get(k,0)for r in records)for k in ('prompt_tokens','completion_tokens','prompt_cache_hit_tokens','prompt_cache_miss_tokens')}
            return dict(received=len(records),denominator=12,metrics=scored['summary'],usage=u,
                response_models=dict(Counter(r['response_model']for r in records)),latency_seconds=stats(latencies))
        before=old_scores[old_model+'|'+method];after=scores[method]
        cells[method]=dict(qianwen=describe(old,before,[old_trace_by[r['sample_id'],method]['latency_seconds']for r in old]),
            official=describe(new,after,[trace_by[r['sample_id'],method]['latency_seconds']for r in new]))
        a={r['sample_id']:r for r in before['rows']};b={r['sample_id']:r for r in after['rows']};ids={r['sample_id']for r in new}
        paired[method]={metric:dict(observed_pairs=len(ids),both_true=sum(a[s][metric]and b[s][metric]for s in ids),
            qianwen_only_true=sum(a[s][metric]and not b[s][metric]for s in ids),official_only_true=sum(not a[s][metric]and b[s][metric]for s in ids),
            both_false=sum(not a[s][metric]and not b[s][metric]for s in ids))for metric in ('protocol_valid','interpretable','semantic_correct','end_to_end_correct')}
        for r in new:
            for k in ('prompt_tokens','completion_tokens','prompt_cache_hit_tokens','prompt_cache_miss_tokens'):tokens[k]+=r['usage'].get(k,0)
    registry=read('configs/formal_v1_provider_v2/model_registry.json')
    remaining=rows('configs/formal_v1_provider_v2/requests.jsonl')
    qianwen=read('configs/formal_v1_provider_v2/budget.json')['formal']['providers']['qianwen']
    calibration={};totals=defaultdict(D)
    for method in ('direct','step_by_step'):
        actual=[r for r in pred if r['method']==method];formal=[r for r in remaining if r['model']=='deepseek-flash'and r['method']==method]
        if len(actual)!=12:continue
        requests={r['sample_id']:r for r in official_requests if r['method']==method}
        ib=[size(requests[r['sample_id']])for r in actual];it=[r['usage']['prompt_tokens']for r in actual];ot=[r['usage']['completion_tokens']for r in actual]
        ratio=D(sum(it))/sum(ib);maxratio=max(D(x)/b for x,b in zip(it,ib));meanbytes=D(sum(ib))/len(ib);om=D(sum(ot))/len(ot);p95=D(sorted(ot)[int(.95*(len(ot)-1))])
        en=eo=cn=co=D(0)
        for r in formal:
            length=D(size(r));scale=max(D(1),length/meanbytes)
            en+=length*ratio;eo+=min(D(2048),om*scale)
            cn+=length*maxratio*D('1.25')+64;co+=min(D(2048),max(p95,om*D('1.5'))*scale*D('1.25'))
        expected=(en*2+eo*8)/1000000;conservative=(cn*2+co*8)/1000000*D('1.1')
        calibration[method]=dict(normal_calls=len(formal),expected_input_tokens=str(en),expected_output_tokens=str(eo),expected_peak_no_cache_cny=str(expected),conservative_cny=str(conservative))
        totals['expected_peak_no_cache_cny']+=expected;totals['conservative_cny']+=conservative
    recalibrated=len(calibration)==2
    if not recalibrated:
        previous=read('configs/formal_v1_provider_v2/budget.json')['formal']['providers']['deepseek_official']
        totals=dict(expected_peak_no_cache_cny=D(previous['expected_cny']),conservative_cny=D(previous['conservative_cny']))
    with closing(sqlite3.connect((ROOT/'results/deepseek_official_compat_v1_raw/deepseek_official/calls.sqlite3').resolve().as_uri()+'?mode=ro',uri=True))as db:
        ledger=db.execute('select reserved,charged,status,tokens from calls').fetchall()
    upper=sum((D(r[1]if r[1]is not None else r[0])for r in ledger),D(0))
    cache_peak=(D(tokens['prompt_cache_hit_tokens'])*D('.04')+D(tokens['prompt_cache_miss_tokens'])*2+D(tokens['completion_tokens'])*8)/1000000
    account=read('results/deepseek_official_compat_v1_account/preflight.json')
    post_path=ROOT/'results/deepseek_official_compat_v1_account/postflight.json'
    post=read(post_path)if post_path.exists()else None
    total_expected=D(qianwen['expected_cny'])+totals['expected_peak_no_cache_cny'];total_conservative=D(qianwen['conservative_cny'])+totals['conservative_cny']
    budget=dict(official_real_usage_calibrated=recalibrated,official_calibration=calibration,
        official_remaining_normal_calls=2098,qianwen_remaining_normal_calls=4058,formal_remaining_normal_calls=6156,
        official_remaining_estimates_cny={k:str(v)for k,v in totals.items()},qianwen_remaining_estimates_cny=qianwen,
        formal_total_expected_cny=str(total_expected),formal_total_conservative_cny=str(total_conservative),
        proposed_official_cap_cny='40',proposed_qianwen_cap_cny='105',proposed_formal_total_cap_cny='145',
        formal_authorized=False,formal_proposed_attempt_cap=6772,formal_attempts_started=0,
        old_formal_successful_busy_original_estimate_cny='0.4746925',old_formal_conservative_ledger_cny='0.6677639',
        official_compatibility_cache_adjusted_peak_estimate_cny=str(cache_peak),official_compatibility_conservative_ledger_cny=str(upper),
        cumulative_old_formal_plus_this_compatibility_peak_estimate_cny=str(D('0.4746925')+cache_peak),
        cumulative_old_formal_plus_this_compatibility_conservative_ledger_cny=str(D('0.6677639')+upper),
        budget_reset_or_transfer=False,old_unused_attempts_not_transferable=6715,
        historical_and_current_cost_columns_are_alternative_estimates_not_addends=True)
    report=dict(gate=receipt,cells=cells,paired_descriptive=paired,prompts_byte_identical=True,
        documented_official_version='DeepSeek-V4.1-Flash-1017',account_model_metadata=account['model'],
        actual_returned_models=dict(Counter(r['response_model']for r in pred)),
        fingerprints=dict(Counter(r.get('system_fingerprint')for r in pred)),
        usage=dict(tokens),model_network_attempts=len(ledger),pending=sum(r[2]=='pending'for r in ledger),
        overall_latency_seconds=stats([r['latency_seconds']for r in traces]),account=account,post_account=post,
        budget=budget,limitations=['Twelve correlated targeted development questions; descriptive comparison only',
            'Same advertised1017 version does not prove identical deployment/quantization/chat template',
            'API model listing may omit the1017 suffix; log actual returned IDs, never infer immutable weights',
            'Balance delta can include other activity, rounding or delayed posting; token tariff estimates are not invoices',
            'No official formal requests have been authorized or made'])
    (target/'deployment_comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    (target/'formal_budget_update.json').write_text(json.dumps(budget,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(complete=receipt['complete'],gate_passed=receipt['gate_passed'],cells=cells,usage=dict(tokens),
        latency=report['overall_latency_seconds'],model_attempts=len(ledger),formal_budget=budget),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
