"""Offline evaluation after inference is complete; owns private-answer access."""
import json
from pathlib import Path
from evaluate import score
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    gold=[json.loads(l) for l in (ROOT/'data/private_gold/development.jsonl').read_text(encoding='utf-8').splitlines()]
    report={}
    for mode in ['direct','ir']:
        dest=ROOT/'results/local_smoke'/mode
        preds=[json.loads(l) for l in (dest/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
        ids={r['sample_id'] for r in preds}
        summary=score(preds,[r for r in gold if r['sample_id'] in ids])
        records=[json.loads((dest/(i+'.json')).read_text(encoding='utf-8')) for i in sorted(ids)]
        summary['execution_successes']=sum(r.get('execution',{}).get('status')=='ok' for r in records) if mode=='ir' else None
        summary['wall_seconds']=sum(r['wall_seconds'] for r in records)
        summary['prompt_tokens']=sum(r.get('raw_response',{}).get('prompt_eval_count',0) for r in records)
        summary['generated_tokens']=sum(r.get('raw_response',{}).get('eval_count',0) for r in records)
        summary['api_cost']=0
        cases=[]
        for r in records:
            expected=next(g['answer'] for g in gold if g['sample_id']==r['sample_id'])
            cases.append({'sample_id':r['sample_id'],'observed':r['answer'],'expected':expected,'execution':r.get('execution')})
        report[mode]={'summary':summary,'cases':cases}
    (ROOT/'results/local_smoke/summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))
