"""Separate prompt-only regression, disabled until a NEW explicit approval."""
import argparse
from dataclasses import replace
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import inspect_response
from src.envelope_prompt import VERSION,messages
from src.model_client import Config,Client,CallError,BudgetError
from src.inference_guard import install
FOLDER=ROOT/'configs/protocol_confirmation_v31';OUT=ROOT/'results/protocol_confirmation_v31_raw'

def frozen():
    p=json.loads((FOLDER/'plan.json').read_text(encoding='utf-8'));data=(FOLDER/'samples.jsonl').read_bytes();raw=(FOLDER/'requests.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest()!=p['sample_sha256'] or hashlib.sha256(raw).hexdigest()!=p['request_sha256']:raise ValueError('Manifest hash mismatch')
    samples={r['sample_id']:r for r in [json.loads(x) for x in data.decode().splitlines()]};requests=[json.loads(x) for x in raw.decode().splitlines()]
    if len(samples)!=6 or len(requests)!=12 or len({(r['sample_id'],r['method']) for r in requests})!=12:raise ValueError('Unapproved cardinality')
    if p['attempt_cap']!=16 or Decimal(p['cost_cap_cny'])!=1 or p['phase']!='protocol_confirmation':raise ValueError('Scope mismatch')
    if any(r['messages']!=messages(samples[r['sample_id']],r['method']) for r in requests):raise ValueError('Prompt drift')
    return p,samples,requests

def main(execute=False):
    p,samples,requests=frozen()
    if not execute:print(json.dumps(dict(normal_calls=12,authorization=p['authorization_status'],enabled=p['enabled'],new_calls=0)));return
    if p['authorization_status']!='user_approved' or not p['enabled'] or not p.get('approval_record'):raise SystemExit('NEW confirmation approval absent; no credential read.')
    install();env=Config.from_env(ROOT/'.env')
    if env.model!=p['model']:raise SystemExit('Model differs from approved snapshot')
    c=replace(env,enabled=True,phase='protocol_confirmation',max_calls=16,max_cost=Decimal('1'),temperature=0,max_tokens=2048,timeout=90,retries=2,rpm=6)
    client=Client(c,OUT);snapshot=OUT/'experiment_config.json'
    if snapshot.exists() and json.loads(snapshot.read_text(encoding='utf-8'))['request_sha256']!=p['request_sha256']:raise SystemExit('Ledger scope differs')
    snapshot.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8');rows=[];bad=0
    for i,r in enumerate(requests):
        try:raw=client.complete(r['messages'],r['sample_id'],VERSION+'-'+r['method'])
        except (CallError,BudgetError) as exc:
            (OUT/'stop.json').write_text(json.dumps(dict(index=i,error_type=type(exc).__name__)),encoding='utf-8');break
        response=raw['response'];choice=response['choices'][0];text=choice.get('message',{}).get('content');checked=inspect_response(samples[r['sample_id']],text)
        rows.append(dict(sample_id=r['sample_id'],method=r['method'],response_text=text,response_model=response.get('model'),finish_reason=choice.get('finish_reason'),usage=response.get('usage'),cache_hit=raw['cache_hit'],monitor={k:v for k,v in checked.items() if k!='answer'}))
        for method in ('direct','step_by_step'):
            dest=OUT/(method+'.jsonl');tmp=dest.with_suffix('.tmp');tmp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows if x['method']==method),encoding='utf-8');tmp.replace(dest)
        (OUT/'cost_report.json').write_text(json.dumps(client.report(),indent=2),encoding='utf-8')
        bad=bad+1 if not checked['protocol_valid'] or choice.get('finish_reason')=='length' else 0
        print(json.dumps(dict(processed=i+1,protocol_valid=checked['protocol_valid'],attempts=client.report()['network_attempts'])),flush=True)
        if bad>=3:break

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--execute',action='store_true');main(a.parse_args().execute)
