"""Execute a separately approved v3 protocol retest; no private imports."""
from dataclasses import replace
from decimal import Decimal
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import inspect_response,VERSION
from src.model_client import Config,Client,CallError,BudgetError
from src.inference_guard import install
FOLDER=ROOT/'configs/protocol_retest_v3';OUT=ROOT/'results/protocol_retest_v3_raw'

def frozen():
    plan=json.loads((FOLDER/'plan.json').read_text(encoding='utf-8'));data=(ROOT/plan['data_path']).read_bytes();raw=(FOLDER/'requests.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest()!=plan['dataset_sha256'] or hashlib.sha256(raw).hexdigest()!=plan['request_sha256']:raise ValueError('Frozen hash mismatch')
    samples={r['sample_id']:r for r in [json.loads(x) for x in data.decode().splitlines()]};requests=[json.loads(x) for x in raw.decode().splitlines()]
    if len(samples)!=24 or len(requests)!=48 or len({(r['sample_id'],r['method']) for r in requests})!=48:raise ValueError('Unexpected batch')
    for m in ('direct','step_by_step'):
        if {r['sample_id'] for r in requests if r['method']==m}!=set(samples):raise ValueError('Pair mismatch')
    if plan['attempt_cap']!=60 or Decimal(plan['cost_cap_cny'])!=2 or plan['phase']!='protocol_retest':raise ValueError('Budget scope mismatch')
    return plan,samples,requests

def main(execute=False):
    p,samples,requests=frozen()
    if not execute:print(json.dumps(dict(requests=len(requests),authorization=p['authorization_status'],enabled=p['enabled'],calls=0)));return
    if p['authorization_status']!='user_approved' or not p['enabled'] or not p.get('approval_record'):raise SystemExit('Fresh retest authorization absent; no credential read.')
    install();env=Config.from_env(ROOT/'.env')
    if env.model!=p['model']:raise SystemExit('Frozen model snapshot differs from configured model')
    c=replace(env,enabled=True,phase='protocol_retest',max_calls=60,max_cost=Decimal('2'),temperature=0,max_tokens=2048,timeout=90,retries=2,rpm=6)
    client=Client(c,OUT);snapshot=OUT/'experiment_config.json'
    if snapshot.exists() and json.loads(snapshot.read_text(encoding='utf-8'))['request_sha256']!=p['request_sha256']:raise SystemExit('Different request manifest in existing ledger')
    snapshot.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8');rows=[];bad=0
    for i,r in enumerate(requests):
        try:raw=client.complete(r['messages'],r['sample_id'],VERSION+'-'+r['method'])
        except (CallError,BudgetError) as exc:
            (OUT/'stop.json').write_text(json.dumps(dict(index=i,error_type=type(exc).__name__,sample_id=r['sample_id'],method=r['method'])),encoding='utf-8');break
        response=raw['response'];choice=response.get('choices',[{}])[0];text=choice.get('message',{}).get('content');checked=inspect_response(samples[r['sample_id']],text)
        rows.append(dict(sample_id=r['sample_id'],method=r['method'],response_text=text,response_model=response.get('model'),finish_reason=choice.get('finish_reason'),usage=response.get('usage'),cache_hit=raw['cache_hit'],monitor_version=VERSION,monitor={k:v for k,v in checked.items() if k!='answer'}))
        bad=bad+1 if not checked['protocol_valid'] or choice.get('finish_reason')=='length' else 0
        for m in ('direct','step_by_step'):
            dest=OUT/(m+'.jsonl');tmp=dest.with_suffix('.tmp');tmp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows if x['method']==m),encoding='utf-8');tmp.replace(dest)
        (OUT/'cost_report.json').write_text(json.dumps(client.report(),indent=2),encoding='utf-8')
        print(json.dumps(dict(processed=i+1,protocol_valid=checked['protocol_valid'],cache_hit=raw['cache_hit'],network_attempts=client.report()['network_attempts'])),flush=True)
        if bad>=3:
            (OUT/'stop.json').write_text(json.dumps(dict(reason='three_consecutive_inner_protocol_failures_or_truncations',index=i)),encoding='utf-8');break
    print(json.dumps(client.report()),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--execute',action='store_true');main(a.parse_args().execute)
