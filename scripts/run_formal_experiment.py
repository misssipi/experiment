"""Gated multi-model execution. Dry-run is default and reads no credentials."""
import argparse
from dataclasses import dataclass,replace
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.model_client import Config,Client,CallError,BudgetError
from src.task_answer_protocol import inspect_response
from src.inference_guard import install
from src.formal_batches import authorize_batch,stop_reason,request_key,forecast_remaining
FOLDER=ROOT/'configs/formal_v05';OUT=ROOT/'results/formal_v05_raw'

@dataclass
class FormalConfig(Config):
    def validate(self):
        registry=json.loads((FOLDER/'model_registry.json').read_text(encoding='utf-8'));record=next((r for r in registry if r['model']==self.model),None)
        if record is None or self.phase!='formal_benchmark':raise ValueError('Unverified formal model/phase')
        if not 1<=self.max_calls<=10000 or not 0<=self.max_cost<=150:raise ValueError('Formal hard ceiling exceeded')
        if self.input_price<D(record['reserve_input']) or self.output_price<D(record['reserve_output']):raise ValueError('Reservation below verified tariff')
        # Reuse endpoint, parameter, finite-price and generation checks without
        # widening the legacy client's old paid-batch authorization scopes.
        probe=replace(self,model='qwen3.7-flash-2026-07-15',phase='ir_feasibility',max_calls=1,max_cost=D('0'),input_price=max(self.input_price,D('1.2')),output_price=max(self.output_price,D('4.8')))
        Config.validate(probe)

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def frozen():
    p=json.loads((FOLDER/'plan.json').read_text(encoding='utf-8'));source=ROOT/p['source_path'];requests=[json.loads(x) for x in (FOLDER/'requests.jsonl').read_text(encoding='utf-8').splitlines()]
    if digest(source)!=p['dataset_sha256'] or digest(FOLDER/'samples.jsonl')!=p['sample_sha256'] or digest(FOLDER/'requests.jsonl')!=p['request_sha256']:raise ValueError('Formal manifest hash mismatch')
    if len(requests)!=p['normal_calls'] or len({(r['stage'],r['sample_id'],r['method'],r['model']) for r in requests})!=len(requests):raise ValueError('Request cardinality')
    if p['attempt_cap']>10000 or D(p['cost_cap_cny'])>150:raise ValueError('Unreviewed budget size')
    samples={r['sample_id']:r for r in [json.loads(x) for x in source.read_text(encoding='utf-8').splitlines()]}
    return p,samples,requests

def main(execute=False,batch=None):
    p,samples,requests=frozen()
    if not execute:
        path=ROOT/'data/formal_candidate_v05/freeze_manifest.json';is_frozen=path.exists() and json.loads(path.read_text(encoding='utf-8')).get('frozen',False)
        print(json.dumps(dict(normal_calls=len(requests),samples=p['samples'],authorization=p['authorization_status'],frozen=is_frozen,calls=0)));return
    approval_path=FOLDER/'approval.json'
    if not approval_path.exists():raise SystemExit('Formal authorization pending; no credential read.')
    approval=json.loads(approval_path.read_text(encoding='utf-8'))
    if approval.get('authorization_status')!='user_approved' or not approval.get('enabled') or not approval.get('approval_record') or approval.get('request_sha256')!=p['request_sha256']:raise SystemExit('Formal authorization does not match frozen requests; no credential read.')
    freeze=ROOT/'data/formal_candidate_v05/freeze_manifest.json'
    if not freeze.exists():raise SystemExit('Dataset has not passed freeze acceptance; no credential read.')
    accepted=json.loads(freeze.read_text(encoding='utf-8'))
    if not accepted.get('frozen') or accepted.get('dataset_sha256')!=p['dataset_sha256'] or not accepted.get('protocol_retest_passed'):raise SystemExit('Dataset/protocol freeze mismatch; no credential read.')
    for path,expected in accepted.get('inference_source_hashes',{}).items():
        if digest(ROOT/path)!=expected:raise SystemExit('Frozen inference source/config changed; no credential read.')
    batch_plan=json.loads((FOLDER/'batch_plan.json').read_text(encoding='utf-8'))
    previous_path=OUT/f'batch-{batch-1}-receipt.json' if batch==2 else None
    previous=json.loads(previous_path.read_text(encoding='utf-8')) if previous_path and previous_path.exists() else None
    item,attempt_limit,cost_limit=authorize_batch(batch_plan,batch,approval,previous)
    if batch_plan['request_sha256']!=p['request_sha256']:raise SystemExit('Batch manifest drift; no credential read.')
    install();env=Config.from_env(ROOT/'.env');clients={};allrows=[];registry=json.loads((FOLDER/'model_registry.json').read_text(encoding='utf-8'))
    for record in registry:
        c=FormalConfig(**{**vars(env),'enabled':True,'phase':'formal_benchmark','model':record['model'],'max_calls':attempt_limit,'max_cost':cost_limit,'temperature':0,'max_tokens':2048,'timeout':90,'retries':2,'rpm':6,'input_price':D(record['reserve_input']),'output_price':D(record['reserve_output'])});clients[c.model]=Client(c,OUT)
    snapshot=OUT/'experiment_config.json'
    if snapshot.exists() and json.loads(snapshot.read_text(encoding='utf-8'))['request_sha256']!=p['request_sha256']:raise SystemExit('Existing ledger belongs to another manifest')
    snapshot.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    predictions_path=OUT/'predictions.jsonl'
    if predictions_path.exists():allrows=[json.loads(x) for x in predictions_path.read_text(encoding='utf-8').splitlines() if x.strip()]
    expected={request_key(r) for r in requests}
    if len({request_key(r) for r in allrows})!=len(allrows) or any(request_key(r) not in expected for r in allrows):raise SystemExit('Unknown/duplicate persisted prediction')
    current_rows=[];reason=None
    for i in item['indices']:
        r=requests[i]
        try:raw=clients[r['model']].complete(r['messages'],r['sample_id'],r['prompt_version']+'-'+r['method'])
        except (CallError,BudgetError) as exc:
            (OUT/'stop.json').write_text(json.dumps(dict(index=i,error_type=type(exc).__name__,model=r['model'],sample_id=r['sample_id'],batch=batch)),encoding='utf-8');reason=type(exc).__name__;break
        response=raw['response'];choice=response['choices'][0];msg=choice.get('message',{});content=msg.get('content');parsed=inspect_response(samples[r['sample_id']],content);usage=response.get('usage',{})
        unexpected_thinking=bool(msg.get('reasoning_content')) or usage.get('completion_tokens_details',{}).get('reasoning_tokens',0)>0
        row=dict(sample_id=r['sample_id'],model=r['model'],response_model=response.get('model'),method=r['method'],stage=r['stage'],response_text=content,finish_reason=choice.get('finish_reason'),usage=usage,cache_hit=raw['cache_hit'],unexpected_thinking=unexpected_thinking,monitor={k:v for k,v in parsed.items() if k!='answer'});allrows=[x for x in allrows if request_key(x)!=request_key(row)];allrows.append(row);current_rows.append(row)
        # Raw full responses are already durable per attempt in the common
        # ledger; method files are atomically rebuilt from replayed cache on resume.
        dest=OUT/'predictions.jsonl';temp=dest.with_suffix('.tmp');temp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in allrows),encoding='utf-8');temp.replace(dest)
        report=clients[r['model']].report();(OUT/'cost_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        reason=stop_reason(batch,row,current_rows)
        if reason:
            (OUT/'stop.json').write_text(json.dumps(dict(index=i,reason=reason,model=r['model'],batch=batch)),encoding='utf-8');break
        print(json.dumps(dict(processed=i+1,total=len(requests),model=r['model'],protocol_valid=parsed['protocol_valid'],network_attempts=report['network_attempts'],batch=batch)),flush=True)
    report=next(iter(clients.values())).report()
    forecast=forecast_remaining(requests,allrows,registry)
    if reason is None and forecast is not None and forecast+D(report['upper_estimated_cost_cny'])>D(p['cost_cap_cny']):reason='projected_total_cost_exceeds_plan'
    receipt=dict(batch=batch,request_sha256=p['request_sha256'],normal_requests=len(item['indices']),responses=len(current_rows),complete=len(current_rows)==len(item['indices']),engineering_gate_passed=len(current_rows)==len(item['indices']) and reason is None,stop_reason=reason,cumulative_network_attempts=report['network_attempts'],cumulative_ledger_cny=report['upper_estimated_cost_cny'],projected_remaining_cost_cny=str(forecast) if forecast is not None else None,forecast_basis='Observed model input tokens/content byte maximum x1.25, output mean x1.25 with 150/900 floor, reserve tariffs; heuristic not guarantee',semantic_accuracy_used_for_gate=False)
    (OUT/f'batch-{batch}-receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps(receipt),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--execute',action='store_true');a.add_argument('--batch',type=int,choices=[1,2]);args=a.parse_args();main(args.execute,args.batch)
