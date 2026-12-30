"""Separate offline scorer; never imported by the inference process."""
from collections import Counter, defaultdict
from decimal import Decimal as D
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_provider_migration import preflight, sha, rows, read, folder, outdir, atomic, key
from scripts.score_protocol_v4 import score
from src.task_answer_protocol import inspect_response

def main():
    p,samples,requests,_=preflight('compat');dest=outdir('compat')
    if not (dest/'predictions.jsonl').exists():raise ValueError('No official responses: cannot manufacture results')
    pred=rows(dest/'predictions.jsonl');completion=read(dest/'completion.json')
    if len({key(r)for r in pred})!=len(pred)or not {key(r)for r in pred}<={key(r)for r in requests}:raise ValueError('Unexpected predictions')
    old={r['sample_id']:r for r in rows('data/private_gold/phase1_development_v04.jsonl')}
    current={r['sample_id']:r for r in rows('data/private_gold/formal_candidate_v05.jsonl')};gold=[]
    for s in samples.values():
        if s['validation_origin']=='historical_dev_v04':
            a=old[s['source_sample_id']]['answer']
            answer=a['rule_ids']if s['task_type']=='identification'else a['value']if s['task_type']=='single'else a['active']if s['task_type']=='condition'else a
        else:answer=current[s['sample_id']]['answer']
        gold.append(dict(sample_id=s['sample_id'],answer=answer))
    agreement=True;norms=Counter();bad=defaultdict(set);scores={};cells={};hit=miss=output=0
    for method in ('direct','step_by_step'):
        rr=[r for r in pred if r['method']==method]
        scored=score(list(samples.values()),rr,gold);scores[method]=scored;cells[method]=scored['summary']
        for r in rr:
            checked=inspect_response(samples[r['sample_id']],r['response_text'])
            agreement &= {k:v for k,v in checked.items()if k!='answer'}==r['monitor']
            norms.update(checked['normalization'])
            if not checked['interpretable']:bad[samples[r['sample_id']]['task_type']].add(r['sample_id'])
            u=r['usage'];hit+=u.get('prompt_cache_hit_tokens',0);miss+=u.get('prompt_cache_miss_tokens',0);output+=u.get('completion_tokens',0)
    systematic={k:sorted(v)for k,v in bad.items()if len(v)>=2}
    complete=len(pred)==24 and {key(r)for r in pred}=={key(r)for r in requests}
    gate=complete and completion['engineering_gate_passed']and agreement and not systematic and all(c['interpretable']>=11 for c in cells.values())
    amount=(D(hit)*D('.04')+D(miss)*2+D(output)*8)/1000000
    report=dict(plan_sha256=sha(folder('compat')/'plan.json'),prediction_sha256=sha(dest/'predictions.jsonl'),
        complete=complete,gate_passed=bool(gate),cells=cells,all_monitor_fields_agree=bool(agreement),
        normalization_triggers=dict(norms),systematic_unparseable=systematic,semantic_accuracy_used_for_gate=False,
        usage=dict(prompt_cache_hit_tokens=hit,prompt_cache_miss_tokens=miss,completion_tokens=output),
        successful_cache_adjusted_peak_estimate_cny=str(amount),successful_cache_adjusted_idle_estimate_cny=str(amount/2),
        billing_note='Actual tariff depends on time/account currency and failures; ledger conservatively uses peak no-cache. Not invoice.',
        no_proof_of_server_internal_temperature_or_thinking=True)
    target=ROOT/'results/deepseek_official_compat_v1';target.mkdir(exist_ok=True)
    atomic(target/'scores.json',scores);atomic(target/'compatibility_receipt.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
