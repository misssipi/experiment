"""Public-only resumable runner. Dry-run default; pending plan never authorizes calls."""
import argparse
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.model_client import Client,Config,CallError,BudgetError
from src.phase1_protocol import parse_response

def validate_plan(plan,requests_bytes,data_bytes):
    if plan['request_sha256']!=hashlib.sha256(requests_bytes).hexdigest(): raise ValueError('Request manifest changed')
    if plan['dataset_sha256']!=hashlib.sha256(data_bytes).hexdigest(): raise ValueError('Dataset changed')
    requests=[json.loads(line) for line in requests_bytes.decode('utf-8').splitlines()]
    keys={(r['sample_id'],r['method']) for r in requests}
    if len(keys)!=len(requests) or len(requests)!=plan['normal_calls']:raise ValueError('Duplicate/inconsistent request list')
    if set(r['method'] for r in requests)!=set(plan['methods']):raise ValueError('Method mismatch')
    return requests

def main(execute=False):
    plan=json.loads((ROOT/'configs/phase1_pilot_plan.json').read_text(encoding='utf-8'))
    requests=validate_plan(plan,(ROOT/'configs/phase1_pilot_requests.jsonl').read_bytes(),(ROOT/'data/phase1_development/samples.jsonl').read_bytes())
    if not execute:
        print(json.dumps({'dry_run':True,'requests':len(requests),'authorization_status':plan['authorization_status'],'model_calls':0},ensure_ascii=False));return
    if plan['authorization_status']!='user_approved' or not plan['enabled'] or not plan.get('approval_record'):
        raise SystemExit('BLOCKED: separate phase authorization pending; no key read and no API contacted.')
    c=Config.from_env(ROOT/'.env')
    if (c.phase!=plan['phase'] or c.model!=plan['model'] or c.max_calls>plan['proposed_attempt_cap'] or c.max_cost!=Decimal(plan['proposed_cost_cap_cny']) or c.max_tokens!=plan['max_tokens'] or c.temperature!=plan['temperature']):
        raise SystemExit('Configuration must match the separately approved plan; no request sent.')
    client=Client(c,ROOT/'results/phase1_pilot_raw');results=[]
    for r in requests:
        try: raw=client.complete(r['messages'],r['sample_id'],r['prompt_version']+'-'+r['method'])
        except (CallError,BudgetError) as exc:
            (client.db.parent/'stop.json').write_text(json.dumps({'error_type':type(exc).__name__,'sample_id':r['sample_id'],'method':r['method']},indent=2),encoding='utf-8');break
        response=raw['response']; choices=response.get('choices') or []
        choice=choices[0] if choices else {};content=choice.get('message',{}).get('content')
        results.append({'sample_id':r['sample_id'],'method':r['method'],'response_text':content,
                        'response_model':response.get('model'),'finish_reason':choice.get('finish_reason'),
                        'usage':response.get('usage'),'cache_hit':raw['cache_hit'],'parse':parse_response(content)})
        for method in plan['methods']:
            path=client.db.parent/(method+'.jsonl');temp=path.with_suffix('.tmp')
            temp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in results if x['method']==method),encoding='utf-8');temp.replace(path)
        (client.db.parent/'cost_report.json').write_text(json.dumps(client.report(),indent=2),encoding='utf-8')
        (client.db.parent/'experiment_config.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'processed_requests':len(results),'accounting':client.report()},ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');args=p.parse_args();main(args.execute)
