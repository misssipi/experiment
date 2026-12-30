"""Offline only: score the frozen cross-model dev batch and engineering gate."""
from collections import Counter,defaultdict
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.score_protocol_v4 import score
from src.task_answer_protocol import inspect_response
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def rows(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def stats(xs):
    s=sorted(xs);return dict(n=len(xs),mean=statistics.mean(s),median=statistics.median(s),maximum=max(s),p95=s[int(.95*(len(s)-1))]) if s else None
def main():
    rawpath=ROOT/'results/cross_model_v4_raw/predictions.jsonl'
    if not rawpath.exists():raise SystemExit('No real responses; cannot manufacture evidence')
    samples=rows('configs/cross_model_v4/samples.jsonl');requests=rows('configs/cross_model_v4/requests.jsonl');predictions=rows('results/cross_model_v4_raw/predictions.jsonl');plan=read('configs/cross_model_v4/plan.json');registry=read('configs/cross_model_v4/model_registry.json')
    old={r['sample_id']:r for r in rows('data/private_gold/phase1_development_v04.jsonl')};current={r['sample_id']:r for r in rows('data/private_gold/formal_candidate_v05.jsonl')};gold=[]
    for s in samples:
        if s['validation_origin']=='historical_dev_v04':
            a=old[s['source_sample_id']]['answer'];answer=a['rule_ids'] if s['task_type']=='identification' else a['value'] if s['task_type']=='single' else a['active'] if s['task_type']=='condition' else a
        else:answer=current[s['sample_id']]['answer']
        gold.append(dict(sample_id=s['sample_id'],answer=answer))
    lookup={s['sample_id']:s for s in samples};agreement=True;norms=Counter();unparseable=[];cells={};scored={};token_summary={};prices={r['model']:r for r in registry};gross=D(0)
    for model,method in sorted({(r['model'],r['method']) for r in requests}):
        rs=[r for r in predictions if (r['model'],r['method'])==(model,method)];result=score(samples,rs,gold);scored[model+'|'+method]=result;sm=result['summary'];sm['valid_extraction_rate']=sm['interpretable']/12;sm['unparseable_rate']=1-sm['valid_extraction_rate'];sm['received']=len(rs);cells[model+'|'+method]=sm
        amounts=[];ratios=[]
        for p in rs:
            r=inspect_response(lookup[p['sample_id']],p['response_text']);agreement &= {k:v for k,v in r.items() if k!='answer'}==p['monitor'];norms.update(r['normalization'])
            if not r['interpretable']:unparseable.append(dict(model=model,method=method,sample_id=p['sample_id'],task_type=lookup[p['sample_id']]['task_type'],error=r.get('error')))
            u=p['usage'] or {};price=prices[model]
            if all(type(u.get(k)) is int for k in ('prompt_tokens','completion_tokens')):
                amount=(D(u['prompt_tokens'])*D(price['input_price'])+D(u['completion_tokens'])*D(price['output_price']))/1000000;amounts.append(amount);gross+=amount
                request=next(q for q in requests if (q['sample_id'],q['method'],q['model'])==(p['sample_id'],method,model));ratios.append(u['prompt_tokens']/sum(len(m['content'].encode('utf-8')) for m in request['messages']))
        token_summary[model+'|'+method]=dict(input=stats([r['usage']['prompt_tokens'] for r in rs if type((r.get('usage') or {}).get('prompt_tokens')) is int]),output=stats([r['usage']['completion_tokens'] for r in rs if type((r.get('usage') or {}).get('completion_tokens')) is int]),input_sum=sum((r.get('usage') or {}).get('prompt_tokens',0) for r in rs),output_sum=sum((r.get('usage') or {}).get('completion_tokens',0) for r in rs),estimated_original_busy_no_discount_cny=str(sum(amounts,D(0))),input_tokens_per_content_byte=stats(ratios))
    grouped=defaultdict(set)
    for u in unparseable:grouped[u['model'],u['task_type']].add(u['sample_id'])
    systematic=[dict(model=k[0],task_type=k[1],distinct_samples=sorted(v)) for k,v in grouped.items() if len(v)>=2]
    stage_a=read('results/cross_model_v4_raw/stage_a.json');completion=read('results/cross_model_v4_raw/completion.json');cost=read('results/cross_model_v4_raw/cost_report.json');interface_ok=len(stage_a)==4 and all(x['interface_valid'] for x in stage_a.values()) and not completion['model_stops']
    complete=len(predictions)==72 and len({(r['sample_id'],r['method'],r['model']) for r in predictions})==72
    gate=complete and interface_ok and agreement and not systematic and all(v['interpretable']>=11 for v in cells.values())
    tests=read('results/formal_candidate_v05/test_report.json');gate &= tests['passed']
    report=dict(complete=complete,gate_passed=bool(gate),protocol_version=plan['prompt_version'],cells=cells,stage_a=stage_a,interface_all_four_valid=bool(interface_ok),all_monitor_fields_agree=bool(agreement),normalization_triggers=dict(norms),unparseable=unparseable,systematic_unparseable=systematic,tokens_by_cell=token_summary,input_tokens=sum(x['input_sum'] for x in token_summary.values()),output_tokens=sum(x['output_sum'] for x in token_summary.values()),estimated_original_busy_no_discount_cny=str(gross),cost=cost,completion=completion,known_scoring_error=False,scoring_error_evidence='Frozen shared parser, pre-call negative/exact-numeric fixtures and v3-identical aggregation; no formal proof',semantic_accuracy_used_for_gate=False,original_experiments_preserved=True,limitations=['12 correlated targeted development questions, not a formal ranking','No guarantee of server-internal temperature or thinking implementation','Busy gross estimate excludes cache/idle discount and is not invoice'])
    out=ROOT/'results/cross_model_v4';out.mkdir(exist_ok=True)
    for name,obj in [('summary',report),('scores',scored)]: (out/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'raw_sha256.json').write_text(json.dumps({str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'results/cross_model_v4_raw').glob('attempt-*.json')},indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('tokens_by_cell','cost','stage_a')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
