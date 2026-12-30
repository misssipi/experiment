"""Offline prospective prompt-v3.1 confirmation; original v3 scores untouched."""
from collections import Counter
from decimal import Decimal as D
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.score_protocol_v3 import score
from src.answer_protocol import inspect_response

def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]
def main():
    folder=ROOT/'configs/protocol_confirmation_v31';rawdir=ROOT/'results/protocol_confirmation_v31_raw';samples=read(folder/'samples.jsonl');oldgold={r['sample_id']:r for r in read(ROOT/'data/private_gold/phase1_development_v04.jsonl')};gold=[]
    for s in samples:
        g=dict(oldgold[s['source_sample_id']]);a=g['answer'];g.update(sample_id=s['sample_id'],answer=a['rule_ids'] if s['task_type']=='identification' else a['value'] if s['task_type']=='single' else a['active'] if s['task_type']=='condition' else a);gold.append(g)
    plan=json.loads((folder/'plan.json').read_text(encoding='utf-8'));methods={};scores={};compliant={};failures=Counter();agreement=True;truncations=0;missing=0;usage=Counter();original=D(0);complete=True
    for m in ('direct','step_by_step'):
        path=rawdir/(m+'.jsonl')
        if not path.exists():raise SystemExit('No real confirmation responses; no results invented.')
        predictions=read(path);result=score(samples,predictions,gold);scores[m]=result;methods[m]=result['summary'];compliant[m]=sum(r['protocol_valid'] for r in result['rows']);complete &= len(predictions)==6;byid={r['sample_id']:r for r in result['rows']}
        for p in predictions:
            r=byid[p['sample_id']];agreement &= r['protocol_valid']==p['monitor']['protocol_valid'];truncations+=p.get('finish_reason')=='length';u=p['usage'];usage.update(input=u['prompt_tokens'],output=u['completion_tokens']);original+=(D(u['prompt_tokens'])*D('.2')+D(u['completion_tokens'])*D('.8'))/1000000
            if not r['protocol_valid']:
                category='invalid_JSON' if not r['json_valid'] else 'missing_answer_envelope' if p['monitor'].get('normalization')==['bare_answer'] else 'other_schema';failures[category]+=1;missing+=category=='missing_answer_envelope'
    gate=plan['quality_gate'];passed=complete and sum(compliant.values())>=gate['min_compliant'] and min(compliant.values())>=gate['min_compliant_each_setting'] and missing==0 and all(n<2 for n in failures.values()) and agreement and truncations==0
    cost=json.loads((rawdir/'cost_report.json').read_text(encoding='utf-8'));report=dict(complete=bool(complete),gate_passed=bool(passed),prompt_version=plan['prompt_version'],scorer_version=plan['scorer_version'],compliant_by_method=compliant,format_failures=dict(failures),monitor_offline_agreement=bool(agreement),missing_envelopes=missing,truncations=truncations,methods=methods,tokens=dict(usage),estimated_original_price_cny=str(original),cost=cost,original_v3_gate_remains_failed=True,limitations='6 targeted development questions x2; one isolated other JSON error allowed prospectively; not a population reliability or semantic ability estimate')
    out=ROOT/'results/protocol_confirmation_v31';out.mkdir(exist_ok=True)
    for m,s in scores.items():(out/(m+'_scores.json')).write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='cost'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
