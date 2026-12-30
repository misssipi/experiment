"""E5 clean worker: executes predicted IR with public inputs, cannot open answers."""
import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from run_lightweight_screening_thinking import guard
from src.lightweight_ir import execute,parse_rules
from src.answer_protocol import loads
OUT=ROOT/'results/lightweight_thinking_v1'
def main():
    guard(False)
    if not (OUT/'pipeline_complete.json').exists():raise SystemExit('Model collection incomplete; refuse final E5 execution table')
    samples=[json.loads(l) for l in (OUT/'instances_public.jsonl').read_text(encoding='utf-8').splitlines()]
    results=[]
    for model in ('qwen3_1.7b','qwen3_4b'):
        folder=OUT/'raw/decoupling'/model
        for s in samples:
            for mode in ('global','local'):
                paths=sorted(folder.glob(mode+'__'+s['group_id']+('*.json' if mode=='local' else '.json')))
                row={'model':model,'sample_id':s['sample_id'],'condition':mode,'source_paths':[p.relative_to(ROOT).as_posix() for p in paths],
                     'status':'failed','answer':None,'private_gold_access':False,'oracle_ir_access':False}
                start=time.perf_counter()
                try:
                    if not paths:raise ValueError('Missing model response')
                    rules=[]
                    for p in paths:
                        raw=json.loads(p.read_text(encoding='utf-8'));assert raw['status']=='received'
                        doc=loads(raw['response']['message']['content'])
                        target=json.loads(raw['payload']['messages'][1]['content'])['target_rule_ids']
                        allowed=[r for r in s['natural_language_rules'] if r['rule_id'] in target]
                        rules.extend(parse_rules(doc,allowed,s['participants']))
                    row['predicted_ir']={'rules':rules}
                    row.update(execute(row['predicted_ir'],s));row['status']='ok'
                except Exception as exc:row.update(error_type=type(exc).__name__,error=str(exc)[:200])
                row['executor_seconds']=time.perf_counter()-start;results.append(row)
    (OUT/'predicted_execution.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Predicted execution cells',len(results),'executable',sum(r['status']=='ok' for r in results))
if __name__=='__main__':main()
