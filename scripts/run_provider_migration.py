"""Dual-provider operation layer. Dry-run never reads credentials or opens HTTP.

Use --scope compat; then offline compatibility acceptance; formal --batch 1/2.
Both independent approvals are disabled until the user grants the new budgets.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.provider_migration_client import ProviderConfig, ProviderClient, credentials
from src.task_answer_protocol import inspect_response, messages
from src.inference_guard import install
from src.formal_batches import stop_reason

def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def rows(path):return [json.loads(x)for x in (ROOT/path).read_text(encoding='utf-8').splitlines()if x.strip()]
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def key(r):return r['provider'],r['model'],r['method'],r['sample_id']
def folder(scope):return ROOT/('configs/deepseek_official_compat_v1' if scope=='compat' else 'configs/formal_v1_provider_v2')
def outdir(scope):return ROOT/('results/deepseek_official_compat_v1_raw' if scope=='compat' else 'results/formal_v1_provider_v2_raw')
def atomic(path,value):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)

@contextmanager
def execution_lock():
    """Process-wide lock shared by compat and formal operation, serial dispatch."""
    import msvcrt
    path=ROOT/'results/provider_migration_execution.lock';path.parent.mkdir(exist_ok=True)
    with path.open('a+b') as handle:
        handle.seek(0);handle.write(b'0');handle.flush();handle.seek(0)
        try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('Another migration runner holds the execution lock')
        try:yield
        finally:handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)

def preflight(scope):
    f=folder(scope);p=read(f/'plan.json')
    if sha('configs/formal_v1_provider_v2/model_registry.json')!=p['migration_registry_sha256']:raise ValueError('Provider registry drift')
    for path,h in {**p['immutable_hashes'],**p['implementation_hashes']}.items():
        if sha(path)!=h:raise ValueError('Frozen source/config drift: '+path)
    if read('configs/formal_v05/approval.json').get('enabled'):raise ValueError('Old provider execution must stay disabled')
    if sha(f/'requests.jsonl')!=p['requests_sha256']:raise ValueError('Request manifest drift')
    rr=rows(f/'requests.jsonl')
    if len(rr)!=p['normal_calls'] or len({key(r)for r in rr})!=len(rr):raise ValueError('Duplicate/cardinality mismatch')
    if scope=='compat':
        if sha(f/'samples.jsonl')!=p['samples_sha256']:raise ValueError('Development sample drift')
        ss=rows(f/'samples.jsonl')
        if len(ss)!=12 or any(s['split']!='development'for s in ss):raise ValueError('Compatibility must be development only')
        if any(r['messages']!=messages(next(s for s in ss if s['sample_id']==r['sample_id']),r['method'])for r in rr):raise ValueError('Development prompt drift')
        kept=[]
    else:
        for file,field in [('cohort_requests.jsonl','cohort_requests_sha256'),('retained_predictions.jsonl','retained_sha256'),('model_registry.json','registry_sha256')]:
            if sha(f/file)!=p[field]:raise ValueError('Cohort artifact drift')
        ss=rows('data/benchmark_v1/samples.jsonl');kept=rows(f/'retained_predictions.jsonl')
        full=rows(f/'cohort_requests.jsonl');old=rows('configs/formal_v05/requests.jsonl')
        if len(full)!=6294 or len(kept)!=138 or any(r['provider']!='qianwen'for r in kept):raise ValueError('Retained cohort mismatch')
        if any(a['messages']!=b['messages'] or a['sample_id']!=b['sample_id'] or a['method']!=b['method']for a,b in zip(full,old)):raise ValueError('Formal prompt/sample drift')
        if set(key(r)for r in kept)&set(key(r)for r in rr) or set(key(r)for r in kept+rr)!=set(key(r)for r in full):raise ValueError('Retained/new overlap or missing request')
    return p,{s['sample_id']:s for s in ss},rr,kept

def check_approval(scope,p):
    f=folder(scope);a=read(f/'approval.json')
    if not a.get('enabled') or a.get('authorization_status')!='user_approved' or not a.get('approval_record'):
        raise ValueError('New provider/budget approval absent; no credential read')
    if a['plan_sha256']!=sha(f/'plan.json') or a['normal_calls']!=p['normal_calls']:
        raise ValueError('Approval scope/hash differs')
    if a['attempt_cap']>p['attempt_cap'] or D(a['cost_cap_cny'])>D(p['proposed_cost_cap_cny']):raise ValueError('Approval exceeds reviewed proposal')
    if scope=='formal':
        cp=folder('compat')/'plan.json';receipt=ROOT/'results/deepseek_official_compat_v1/compatibility_receipt.json'
        if not receipt.exists():raise ValueError('Official development compatibility evidence absent')
        c=read(receipt)
        if not c.get('gate_passed') or c['plan_sha256']!=p['compat_plan_sha256'] or sha(cp)!=p['compat_plan_sha256']:
            raise ValueError('Official compatibility not passed/mismatched')
        if c['prediction_sha256']!=sha(outdir('compat')/'predictions.jsonl'):raise ValueError('Compatibility evidence changed')
        if a.get('provider_limits')!=p['provider_limits']:raise ValueError('Provider budgets differ')
    return a

def main(scope='compat',execute=False,batch=None):
    p,samples,rr,kept=preflight(scope)
    if not execute:
        print(json.dumps(dict(scope=scope,normal_calls=len(rr),retained=len(kept),by_provider=dict(Counter(r['provider']for r in rr)),
            approval=read(folder(scope)/'approval.json')['authorization_status'],plan_sha256=sha(folder(scope)/'plan.json'),
            credential_read=False,network_calls=0),indent=2));return
    if scope=='formal'and batch not in (1,2):raise ValueError('Choose explicit formal --batch 1 or 2')
    a=check_approval(scope,p) # MUST precede credentials or any HTTP operation.
    dest=outdir(scope);dest.mkdir(parents=True,exist_ok=True)
    if (dest/'stop.json').exists():raise ValueError('Previous stop needs explicit engineering review; no automatic replay')
    with execution_lock():
        install()
        limits=p.get('provider_limits')or {'deepseek_official':dict(normal_calls=24,attempt_cap=a['attempt_cap'],cost_cap_cny=a['cost_cap_cny'])}
        registry=read('configs/formal_v1_provider_v2/model_registry.json');clients={}
        for provider in limits:
            for record in [r for r in registry if r['provider']==provider]:
                if scope=='compat'and provider!='deepseek_official':continue
                cap=limits[provider]
                config=ProviderConfig(key=credentials(ROOT,provider),provider=provider,base=record['base_url'],model=record['model'],
                    advertised_version=record['advertised_version'],experiment_hash=sha(folder(scope)/'plan.json'),enabled=True,
                    phase='migration_'+scope,max_calls=cap['attempt_cap'],max_cost=D(cap['cost_cap_cny']),
                    input_price=D(record['reserve_input']),output_price=D(record['reserve_output']))
                if not config.key:raise ValueError('Missing credential for '+provider)
                clients[record['model']]=ProviderClient(config,dest/provider)
        representatives={provider:next(c for c in clients.values()if c.c.provider==provider)for provider in limits}
        def reports():return {v:c.report()for v,c in representatives.items()}
        received=rows(dest/'predictions.jsonl')if (dest/'predictions.jsonl').exists()else []
        existing={key(r)for r in received}
        if len(existing)!=len(received)or not existing<=set(key(r)for r in rr):raise ValueError('Unexpected persisted response')
        primary=kept+received
        first=120 if scope=='formal'else len(rr)
        if scope=='formal'and batch==2:
            prev=read(dest/'batch-1-receipt.json')
            if not prev.get('engineering_gate_passed')or prev['plan_sha256']!=sha(folder(scope)/'plan.json'):raise ValueError('First migrated formal batch not complete/passed')
        selected=rr if scope=='compat'else rr[:first]if batch==1 else rr[first:]
        if scope=='formal'and batch==1 and any(key(r)in existing for r in rr[first:]):raise ValueError('Cannot replay batch1 after batch2')
        reason=None;last_dispatch=0
        atomic(dest/'experiment_config.json',dict(plan=p,plan_sha256=sha(folder(scope)/'plan.json'),credential_fields_saved=False))
        for r in selected:
            if key(r)in existing:continue
            client=clients[r['model']];current=reports();others=[v for k,v in current.items()if k!=r['provider']]
            total_cap=min(p['attempt_cap'],a['attempt_cap']);money_cap=min(D(p['proposed_cost_cap_cny']),D(a['cost_cap_cny']))
            if scope=='formal'and batch==1:total_cap=min(total_cap,132);money_cap=min(money_cap,D(5))
            client.c.max_calls=min(limits[r['provider']]['attempt_cap'],total_cap-sum(v['network_attempts']for v in others))
            client.c.max_cost=min(D(limits[r['provider']]['cost_cap_cny']),money_cap-sum((D(v['upper_estimated_cost_cny'])for v in others),D(0)))
            try:
                time.sleep(max(0,10-(time.monotonic()-last_dispatch)));last_dispatch=time.monotonic()
                raw=client.complete(r['messages'],r['sample_id'],r['prompt_version']+'-'+r['method'])
            except Exception as exc:
                reason=type(exc).__name__;atomic(dest/'stop.json',dict(reason=reason,scope=scope,batch=batch,
                    sample_id=r['sample_id'],provider=r['provider'],model=r['model'],manual_review_required=True));break
            response=raw['response'];choice=response['choices'][0];msg=choice.get('message')or {};usage=response.get('usage')or {}
            text=msg.get('content');parsed=inspect_response(samples[r['sample_id']],text)
            thinking=bool(msg.get('reasoning_content'))or(usage.get('completion_tokens_details')or {}).get('reasoning_tokens',0)>0 or '<think>' in (text or '')
            row={k:r[k]for k in ('sample_id','provider','base_url','model','method','stage','cohort_id','advertised_version')}
            row.update(response_model=response.get('model'),system_fingerprint=response.get('system_fingerprint'),
                response_text=text,finish_reason=choice.get('finish_reason'),usage=usage,cache_hit=raw['cache_hit'],
                unexpected_thinking=thinking,monitor={k:v for k,v in parsed.items()if k!='answer'},
                provenance='new_provider_v2',experiment_hash=sha(folder(scope)/'plan.json'))
            received.append(row);primary.append(row);existing.add(key(row))
            tmp=dest/'predictions.tmp';tmp.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in received),encoding='utf-8');tmp.replace(dest/'predictions.jsonl')
            atomic(dest/'cost_report.json',dict(providers=reports(),billing_is_estimate=True))
            reason=stop_reason(batch or 0,row,primary)
            if not isinstance(text,str):reason='missing_content'
            if r['provider']=='deepseek_official':
                hit,miss=usage.get('prompt_cache_hit_tokens'),usage.get('prompt_cache_miss_tokens')
                if not all(type(v)is int and v>=0 for v in (hit,miss))or hit+miss!=usage.get('prompt_tokens'):reason='invalid_official_cache_usage'
            print(json.dumps(dict(scope=scope,saved=len(received),provider=r['provider'],model=r['model'],method=r['method'],interpretable=parsed['interpretable'])),flush=True)
            if reason:
                atomic(dest/'stop.json',dict(reason=reason,batch=batch,manual_review_required=True));break
        complete=all(key(r)in existing for r in selected)
        receipt=dict(scope=scope,batch=batch,plan_sha256=sha(folder(scope)/'plan.json'),
            normal_requests=len(selected),responses=sum(key(r)in existing for r in selected),complete=complete,
            engineering_gate_passed=complete and reason is None,stop_reason=reason,providers=reports(),semantic_accuracy_used=False)
        atomic(dest/('completion.json'if scope=='compat'else f'batch-{batch}-receipt.json'),receipt)
        if scope=='formal':
            atomic(dest/'primary_cohort_status.json',dict(expected=6294,received=len(primary),
                retained=138,new=len(received),old_deepseek_included=False,complete=len(primary)==6294))
        print(json.dumps(receipt,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--scope',choices=['compat','formal'],default='compat')
    parser.add_argument('--execute',action='store_true');parser.add_argument('--batch',type=int,choices=[1,2]);args=parser.parse_args()
    try:main(args.scope,args.execute,args.batch)
    except Exception as exc:raise SystemExit(type(exc).__name__+': '+str(exc))from None
