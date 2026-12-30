"""Offline descriptive scoring against previously published development derivations."""
import hashlib
import json
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import canonical, loads
OUT=ROOT/'results/lightweight_phase2_20261215'
def main():
    examples=json.loads((ROOT/'results/benchmark_documentation_v1/development_examples.json').read_text(encoding='utf-8'))
    expected={x['sample']['sample_id']:x for x in examples}
    records=[]
    for p in sorted((OUT/'dev_smoke').glob('*__*.json')):
        r=json.loads(p.read_text(encoding='utf-8')); e=expected[r['sample_id']]
        resp=r.get('response',{});row={k:r[k] for k in ('sample_id','mode','status','wall_seconds')}
        row.update(task=e['sample']['task_type'],json_valid=False,typed_answer=False,correct=False,
                   input_tokens=resp.get('prompt_eval_count',0),output_tokens=resp.get('eval_count',0),
                   truncated=resp.get('done_reason')=='length',load_seconds=resp.get('load_duration',0)/1e9,
                   decode_tokens_per_second=resp.get('eval_count',0)/(resp.get('eval_duration',1)/1e9))
        try:
            obj=loads(resp['message']['content']);row['json_valid']=True
            if not isinstance(obj,dict) or not set(obj)<= {'answer','reasoning'}:raise ValueError('Invalid envelope')
            a=canonical(e['sample'],obj['answer']);row['typed_answer']=True
            row['correct']=a==canonical(e['sample'],e['derivation']['answer'])
        except (KeyError,ValueError,TypeError,ZeroDivisionError):pass
        records.append(row)
    report={'scope':'12 convenience development examples x 2 prompts; not independent final evaluation; different protocol from frozen v4',
            'private_gold_read':False,'gold_source':'existing documented development derivations, offline only',
            'rows':records,'by_mode':{}}
    for mode in ('direct','stepwise'):
        rs=[r for r in records if r['mode']==mode]
        report['by_mode'][mode]={'n':len(rs),'correct':sum(r['correct'] for r in rs),
            'json_valid':sum(r['json_valid'] for r in rs),'typed_answer':sum(r['typed_answer'] for r in rs),
            'truncated':sum(r['truncated'] for r in rs),'wall_seconds_total':sum(r['wall_seconds'] for r in rs),
            'wall_seconds_median':statistics.median(r['wall_seconds'] for r in rs),
            'input_tokens':sum(r['input_tokens'] for r in rs),'output_tokens':sum(r['output_tokens'] for r in rs),
            'decode_tokens_per_second_median':statistics.median(r['decode_tokens_per_second'] for r in rs)}
    (OUT/'dev_smoke_summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    before=json.loads((OUT/'preservation_before.json').read_text(encoding='utf-8'))
    changed=[p for p,v in before['preserved_hashes'].items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=v]
    (OUT/'preservation_after.json').write_text(json.dumps({'checked':len(before['preserved_hashes']),'changed':changed,'public_freeze_matches':before['all_match']},indent=2),encoding='utf-8')
    print(json.dumps(report['by_mode'],indent=2));print('preserved changed',changed)
if __name__=='__main__':main()
