"""Authorized development-only 72-request run; shared 90-attempt/CNY5 ledger."""
import argparse
from dataclasses import replace
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.model_client import Config,Client,CallError,BudgetError
from src.task_answer_protocol import VERSION,messages,inspect_response
from src.inference_guard import install
FOLDER=ROOT/'configs/cross_model_v4';OUT=ROOT/'results/cross_model_v4_raw'
class CrossConfig(Config):
    def validate(self):
        registry=json.loads((FOLDER/'model_registry.json').read_text(encoding='utf-8'))
        r=next((x for x in registry if x['model']==self.model),None)
        if r is None or self.phase!='cross_model_protocol':raise ValueError('Unapproved cross-model phase/model')
        if not 1<=self.max_calls<=90 or not 0<=self.max_cost<=5:raise ValueError('90 attempts/CNY5 scope exceeded')
        if self.input_price<D(r['reserve_input']) or self.output_price<D(r['reserve_output']):raise ValueError('Below verified reserve tariff')
        probe=replace(self,model='qwen3.7-flash-2026-07-15',phase='ir_feasibility',max_calls=1,max_cost=D(0),input_price=max(self.input_price,D('1.2')),output_price=max(self.output_price,D('4.8')))
        Config.validate(probe)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def frozen():
    p=json.loads((FOLDER/'plan.json').read_text(encoding='utf-8'))
    for file,key in [('samples.jsonl','sample_sha256'),('requests.jsonl','request_sha256'),('protocol.md','protocol_sha256'),('model_registry.json','registry_sha256')]:
        if sha(FOLDER/file)!=p[key]:raise ValueError('Frozen manifest drift')
    samples={r['sample_id']:r for r in [json.loads(x) for x in (FOLDER/'samples.jsonl').read_text(encoding='utf-8').splitlines()]}
    requests=[json.loads(x) for x in (FOLDER/'requests.jsonl').read_text(encoding='utf-8').splitlines()]
    if len(samples)!=12 or len(requests)!=72 or any(s['split']!='development' for s in samples.values()):raise ValueError('Development-only cardinality mismatch')
    if len({(r['sample_id'],r['method'],r['model']) for r in requests})!=72:raise ValueError('Duplicate request')
    if p['normal_calls']!=72 or p['attempt_cap']!=90 or D(p['cost_cap_cny'])!=5 or p['phase']!='cross_model_protocol':raise ValueError('Scope mismatch')
    if any(r['messages']!=messages(samples[r['sample_id']],r['method']) or r['prompt_version']!=VERSION for r in requests):raise ValueError('Prompt drift')
    return p,samples,requests
def interface_issue(response,model):
    if response.get('model')!=model:return 'response_model_mismatch'
    choice=(response.get('choices') or [{}])[0];msg=choice.get('message') or {};usage=response.get('usage') or {}
    if not isinstance(msg.get('content'),str):return 'missing_content'
    if any(type(usage.get(k)) is not int or usage[k]<0 for k in ('prompt_tokens','completion_tokens')):return 'missing_usage'
    if msg.get('reasoning_content') or (usage.get('completion_tokens_details') or {}).get('reasoning_tokens',0)>0 or '<think>' in msg['content']:return 'observable_thinking'
    if choice.get('finish_reason')!='stop':return 'truncation_or_unexpected_finish'
    return None
def main(execute=False):
    p,samples,requests=frozen()
    if not execute:print(json.dumps(dict(requests=72,enabled=p['enabled'],authorization=p['authorization_status'],real_calls=0)));return
    if not p['enabled'] or p['authorization_status']!='user_approved' or not p.get('approval_record'):raise SystemExit('Approval absent; no credential read')
    pre=json.loads((ROOT/'results/cross_model_v4_preflight/preflight.json').read_text(encoding='utf-8'))
    if any(sha(ROOT/path)!=h for path,h in pre['source_sha256'].items()):raise SystemExit('Source drift since preflight; no credential read')
    if pre['request_sha256']!=p['request_sha256']:raise SystemExit('Preflight scope differs')
    install();env=Config.from_env(ROOT/'.env');registry=json.loads((FOLDER/'model_registry.json').read_text(encoding='utf-8'));clients={}
    for r in registry:
        c=CrossConfig(**{**vars(env),'enabled':True,'phase':p['phase'],'model':r['model'],'max_calls':90,'max_cost':D(5),'temperature':0,'max_tokens':2048,'timeout':90,'retries':2,'rpm':6,'input_price':D(r['reserve_input']),'output_price':D(r['reserve_output'])});clients[c.model]=Client(c,OUT)
    (OUT/'experiment_config.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    stops_path=OUT/'model_stops.json';stops=json.loads(stops_path.read_text(encoding='utf-8')) if stops_path.exists() else {};rows=[];bad={};stage_a={};global_stop=None
    for i,r in enumerate(requests):
        if r['model'] in stops:continue
        try:raw=clients[r['model']].complete(r['messages'],r['sample_id'],VERSION+'-'+r['method'])
        except BudgetError:
            global_stop='global_attempt_or_cost_or_pending_gate';break
        except Exception as exc:
            stops[r['model']]=dict(reason=type(exc).__name__,stage=r['stage'],request_index=i);stops_path.write_text(json.dumps(stops,indent=2),encoding='utf-8');continue
        response=raw['response'];issue=interface_issue(response,r['model']);choice=response['choices'][0];text=choice.get('message',{}).get('content');checked=inspect_response(samples[r['sample_id']],text)
        row=dict(sample_id=r['sample_id'],model=r['model'],method=r['method'],stage=r['stage'],response_model=response.get('model'),response_text=text,finish_reason=choice.get('finish_reason'),usage=response.get('usage'),cache_hit=raw['cache_hit'],interface_issue=issue,monitor={k:v for k,v in checked.items() if k!='answer'});rows.append(row)
        if r['stage']=='A':stage_a[r['model']]=dict(interface_valid=issue is None,request_index=i,response_model=response.get('model'))
        tmp=OUT/'predictions.tmp';tmp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8');tmp.replace(OUT/'predictions.jsonl')
        report=clients[r['model']].report();(OUT/'cost_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');(OUT/'stage_a.json').write_text(json.dumps(stage_a,indent=2),encoding='utf-8')
        key=(r['model'],r['method']);bad[key]=0 if checked['interpretable'] else bad.get(key,0)+1
        if issue or bad[key]>=3:
            stops[r['model']]=dict(reason=issue or 'three_consecutive_uninterpretable',stage=r['stage'],request_index=i);stops_path.write_text(json.dumps(stops,indent=2),encoding='utf-8')
        print(json.dumps(dict(processed=i+1,responses=len(rows),stage=r['stage'],model=r['model'],method=r['method'],protocol_valid=checked['protocol_valid'],interpretable=checked['interpretable'],interface_issue=issue,network_attempts=report['network_attempts'])),flush=True)
    (OUT/'completion.json').write_text(json.dumps(dict(responses=len(rows),normal_manifest=72,global_stop=global_stop,model_stops=stops,attempts=next(iter(clients.values())).report()['network_attempts']),indent=2),encoding='utf-8')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--execute',action='store_true');main(a.parse_args().execute)
