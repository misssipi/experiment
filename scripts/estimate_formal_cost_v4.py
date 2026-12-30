"""Offline cost scenarios from REAL dev usage and public formal Prompt lengths."""
from collections import defaultdict
from decimal import Decimal as D
import json
from pathlib import Path
import statistics
ROOT=Path(__file__).resolve().parents[1]
def rows(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def size(r):return sum(len(m['content'].encode('utf-8')) for m in r['messages'])
def stats(xs):
    s=sorted(xs);return dict(n=len(s),mean=statistics.mean(s),median=statistics.median(s),p95=s[int(.95*(len(s)-1))],maximum=max(s))
def main():
    validation=read('results/cross_model_v4/summary.json')
    if not validation['complete']:raise SystemExit('Incomplete real calibration; no complete-budget estimate invented')
    requests=rows('configs/formal_v05/requests.jsonl');dev=rows('configs/cross_model_v4/requests.jsonl');raw=rows('results/cross_model_v4_raw/predictions.jsonl');lookup={(r['model'],r['method'],r['sample_id']):r for r in dev};prices={r['model']:r for r in read('configs/cross_model_v4/model_registry.json')};models=defaultdict(lambda:dict(expected=D(0),conservative=D(0),legacy=D(0),input_expected=D(0),input_conservative=D(0),output_expected=D(0),output_conservative=D(0),calls=0));cells={}
    for model,method in sorted({(r['model'],r['method']) for r in requests}):
        actual=[r for r in raw if (r['model'],r['method'])==(model,method)];formal=[r for r in requests if (r['model'],r['method'])==(model,method)]
        if len(actual)!=12:raise SystemExit('Missing actual calibration cell')
        ib=[size(lookup[model,method,r['sample_id']]) for r in actual];it=[r['usage']['prompt_tokens'] for r in actual];ot=[r['usage']['completion_tokens'] for r in actual]
        ratio=D(sum(it))/sum(ib);maxratio=max(D(x)/b for x,b in zip(it,ib));outmean=D(sum(ot))/len(ot);p95=D(stats(ot)['p95']);meanbytes=D(sum(ib))/len(ib);price=prices[model]
        en=cn=eo=co=D(0)
        for r in formal:
            length=D(size(r));width_scale=max(D(1),length/meanbytes)
            en+=length*ratio;cn+=length*maxratio*D('1.25')+64
            eo+=min(D(2048),outmean*width_scale)
            co+=min(D(2048),max(p95,outmean*D('1.5'))*width_scale*D('1.25'))
        expected=(en*D(price['input_price'])+eo*D(price['output_price']))/1000000
        conservative=(cn*D(price['reserve_input'])+co*D(price['reserve_output']))/1000000*D('1.10')
        legacy=(D(5000*len(formal))*D(price['input_price'])+D((900 if method=='step_by_step' else 150)*len(formal))*D(price['output_price']))/1000000
        cells[model+'|'+method]=dict(calls=len(formal),dev_input=stats(it),dev_output=stats(ot),dev_content_bytes=stats(ib),formal_content_bytes=stats([size(r) for r in formal]),expected_input_tokens=str(en),expected_output_tokens=str(eo),conservative_input_tokens=str(cn),conservative_output_tokens=str(co),expected_cost_cny=str(expected),conservative_cost_cny=str(conservative),legacy5000_cost_cny=str(legacy))
        m=models[model]
        for k,v in [('expected',expected),('conservative',conservative),('legacy',legacy),('input_expected',en),('input_conservative',cn),('output_expected',eo),('output_conservative',co)]:m[k]+=v
        m['calls']+=len(formal)
    total={k:str(sum((m[k] for m in models.values()),D(0))) for k in ('expected','conservative','legacy')}
    report=dict(version='cost-scenarios-v4',remaining_normal_calls=len(requests),remaining_attempt_cap=6924,batch1_normal=120,batch1_attempt_cap=132,batch2_normal=6174,batch2_attempt_cap=6792,development_real_normal=72,development_estimate_cny=validation['estimated_original_busy_no_discount_cny'],development_conservative_ledger_cny=validation['cost']['upper_estimated_cost_cny'],development_authorized_cap_cny='5',formal_recommended_hard_cap_cny='145',combined_planning_hard_cap_cny='150',formal_authorized=False,cells=cells,models={model:{k:str(v) if isinstance(v,D) else v for k,v in m.items()} for model,m in models.items()},formal_scenario_total_cny=total,expected_combined_cny=str(D(total['expected'])+D(validation['estimated_original_busy_no_discount_cny'])),conservative_combined_cny=str(D(total['conservative'])+D(validation['cost']['upper_estimated_cost_cny'])),methodology=['Expected input = public formal content bytes times observed per-cell aggregate tokens/bytes; includes framing only approximately','Expected output = observed mean scaled up only when formal content exceeds dev mean length, capped at actual 2048 output limit; input/output length correlation unverified','Conservative input = max observed tokens/bytes times1.25 plus64 framing per request; output = max(dev p95,1.5mean) times length scale times1.25, cap2048','Conservative tariffs use highest known tiers; add10% retry-cost scenario; this is NOT a strict upper bound or billing guarantee','Legacy scenario input5000 and output150/900 is retained separately; not measured averages','Busy original price, no idle/cache discounts assumed; actual provider invoice not available','Current72 stage replaces old20 access requests, NEVER charge both; current72 and future6294 share overall150 planning, prior historical batches separately reported'])
    out=ROOT/'results/cross_model_v4';(out/'formal_cost_scenarios.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('models','cells','methodology')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
