"""Execute ONLY the frozen, approved pilot; no oracle/scorer/private imports."""
import argparse
from dataclasses import replace
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.model_client import Config,Client,CallError,BudgetError
from src.phase1_protocol import parse_response,answer_shape_valid

FOLDER=ROOT/'configs/phase1_pilot_v04'
RESULTS=ROOT/'results/phase1_pilot_v04_raw'
def frozen():
    plan=json.loads((FOLDER/'plan.json').read_text(encoding='utf-8'))
    data=(ROOT/plan['data_path']).read_bytes(); raw=(FOLDER/'requests.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest()!=plan['dataset_sha256'] or hashlib.sha256(raw).hexdigest()!=plan['request_sha256']:raise ValueError('Frozen hash mismatch')
    requests=[json.loads(x) for x in raw.decode('utf-8').splitlines()]
    a={r['sample_id'] for r in requests if r['method']=='direct'};b={r['sample_id'] for r in requests if r['method']=='step_by_step'}
    if a!=b or len(a)!=72 or len(requests)!=144 or len({(r['sample_id'],r['method']) for r in requests})!=144:raise ValueError('Unapproved batch size or pairing')
    if plan['proposed_attempt_cap']!=160 or Decimal(plan['proposed_cost_cap_cny'])!=5:raise ValueError('Authorization ceiling mismatch')
    return plan,requests

def main(execute=False):
    plan,requests=frozen()
    if not execute:
        print(json.dumps(dict(requests=len(requests),quality_gate=plan['quality_gate_passed'],authorization=plan['authorization_status'],calls=0)));return
    if plan['authorization_status']!='user_approved' or not plan['enabled'] or not plan['quality_gate_passed'] or not plan.get('quality_gate_evidence'):
        raise SystemExit('Pre-call quality/authorization gate not complete; no credential read.')
    if (RESULTS/'experiment_config.json').exists():
        prior=json.loads((RESULTS/'experiment_config.json').read_text(encoding='utf-8'))
        if prior['request_sha256']!=plan['request_sha256']:raise SystemExit('Do not reuse this authorized ledger for another request manifest.')
    env=Config.from_env(ROOT/'.env')
    if env.model!=plan['model']:raise SystemExit('Model snapshot differs from frozen plan')
    # Approved public plan overrides old phase settings; .env supplies credentials/endpoint.
    c=replace(env,enabled=True,phase=plan['phase'],max_calls=160,max_cost=Decimal('5'),temperature=0,max_tokens=2048,
              timeout=plan['timeout_seconds'],retries=plan['max_retries'],rpm=plan['serial_rpm'])
    client=Client(c,RESULTS);rows=[];bad=0
    public_samples={r['sample_id']:r for r in [json.loads(x) for x in (ROOT/plan['data_path']).read_text(encoding='utf-8').splitlines()]}
    (RESULTS/'experiment_config.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    for index,r in enumerate(requests):
        try:raw=client.complete(r['messages'],r['sample_id'],r['prompt_version']+'-'+r['method'])
        except (CallError,BudgetError) as exc:
            (RESULTS/'stop.json').write_text(json.dumps(dict(error_type=type(exc).__name__,index=index,sample_id=r['sample_id'],method=r['method']),indent=2),encoding='utf-8')
            print(json.dumps(dict(stopped=True,error_type=type(exc).__name__,processed=len(rows))),flush=True);break
        response=raw['response'];choice=(response.get('choices') or [{}])[0];content=choice.get('message',{}).get('content');parsed=parse_response(content)
        row=dict(sample_id=r['sample_id'],group_id=r['group_id'],method=r['method'],response_text=content,
                 response_model=response.get('model'),finish_reason=choice.get('finish_reason'),usage=response.get('usage'),cache_hit=raw['cache_hit'],parse=parsed)
        shape_ok=parsed['protocol_valid'] and answer_shape_valid(public_samples[r['sample_id']],parsed.get('answer'))
        row.update(answer_shape_monitor_version='v2_added_after_first_pilot',answer_schema_valid=shape_ok)
        rows.append(row);bad=bad+1 if not shape_ok or choice.get('finish_reason')=='length' else 0
        for method in plan['methods']:
            dest=RESULTS/(method+'.jsonl');temp=dest.with_suffix('.tmp')
            temp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows if x['method']==method),encoding='utf-8');temp.replace(dest)
        report=client.report();(RESULTS/'cost_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(dict(processed=index+1,total=144,method=r['method'],sample_id=r['sample_id'],cache_hit=raw['cache_hit'],protocol_valid=parsed['protocol_valid'],network_attempts=report['network_attempts'],conservative_cost_cny=report['upper_estimated_cost_cny'])),flush=True)
        if bad>=plan['stop_on_consecutive_invalid_protocol']:
            (RESULTS/'stop.json').write_text(json.dumps(dict(reason='consecutive_invalid_protocol_or_truncation',processed=index+1),indent=2),encoding='utf-8');break
    print(json.dumps(dict(processed=len(rows),accounting=client.report())),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');a=p.parse_args();main(a.execute)
