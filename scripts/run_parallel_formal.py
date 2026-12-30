"""Two provider queues, fixed inputs, shared atomic budgets, no runtime Gold.

Dry-run is default. The new operation overlay references formal-provider-v2;
neither the old operation files nor Benchmark v1.0 are rewritten.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.parallel_formal_ledger import Ledger,dbopen,Stop,Pressure,AlreadyDone
from src.provider_migration_client import credentials,payload_for,QIANWEN,DEEPSEEK
from src.model_client import https_transport,NoRedirect
from src.task_answer_protocol import inspect_response
from src.formal_batches import stop_reason
from src.inference_guard import install
from scripts.run_provider_migration import preflight,execution_lock
CFG=ROOT/'configs/formal_v1_provider_v2/parallel_overlay.json'
OUT=ROOT/'results/formal_provider_v2_parallel'

def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def atomic(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
def rawsave(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8')as stream:json.dump(obj,stream,ensure_ascii=False,indent=2);stream.flush();os.fsync(stream.fileno())

class Runner:
    def __init__(self,policy,samples,requests,retained):
        self.p=policy;self.samples=samples;self.requests=requests;self.kept=retained
        self.ledger=Ledger(OUT/'calls.sqlite3',policy,requests);self.registry={r['model']:r for r in read(ROOT/'configs/formal_v1_provider_v2/model_registry.json')}
        self.keys={provider:credentials(ROOT,provider)for provider in policy['providers']}
        if not all(self.keys.values()):raise Stop('Missing provider credential')
        self.write_lock=threading.Lock();self.abort=threading.Event()
    def scrub(self,obj):
        text=json.dumps(obj,ensure_ascii=False)
        for key in self.keys.values():text=text.replace(key,'[REDACTED]')
        return json.loads(text)
    def rate(self,provider):
        with dbopen(self.ledger.path)as db:
            row=db.execute('select max(stamp)from attempts where provider=?',(provider,)).fetchone()
        if row[0]:time.sleep(max(0,10-(time.time()-row[0])))
    def reserve(self,provider,rid,kind,batch,amount):
        for _ in range(180):
            try:
                if (OUT/'pause.requested').exists():
                    self.ledger.stop('global','user_requested_pause');raise Stop('global_user_requested_pause')
                self.rate(provider)
                return self.ledger.reserve(provider,rid,kind,batch,amount)
            except Pressure:
                if provider=='deepseek_official'and kind=='model':
                    self.check_balance(batch,'reservation_pressure')
                else:time.sleep(1)
        raise Stop('Unresolved shared reservation pressure')
    def check_balance(self,batch,label):
        provider='deepseek_official';ident=self.reserve(provider,'metadata:'+label,'balance',batch,D(0));started=time.perf_counter()
        try:
            req=urllib.request.Request(DEEPSEEK+'/user/balance',headers={'Authorization':'Bearer '+self.keys[provider],'Accept':'application/json'})
            with urllib.request.build_opener(NoRedirect).open(req,timeout=30)as response:raw=self.scrub(json.load(response))
            rawsave(OUT/'raw'/provider/f'account-{ident}.json',dict(attempt_id=ident,kind='balance',response=raw,
                timestamp=time.time(),latency_seconds=time.perf_counter()-started,headers_saved=False))
            self.ledger.success(ident,D(0),{},None)
            currency=next((r for r in raw.get('balance_infos',[])if r['currency']=='CNY'),None)
            if not raw.get('is_available')or not currency:raise Stop('Account unavailable/currency changed')
            self.ledger.balance(provider,D(currency['total_balance']))
            report=self.ledger.report();cost=report['providers'][provider]
            observed=D(cost['debit']);nominal=D(cost['settled'])
            # Conservative account-wide floor; never assert all debit is ours.
            # Explicit materiality/forecast gate frozen before paid first batch.
            if observed-nominal>D('.05')and nominal>0:
                forecast=D(self.p['official_nominal_total_cny'])*observed/nominal
                if forecast>D(39):raise Stop('persistent_balance_bias_forecast_exceeds_DS40_with_margin')
            total=sum((D(v['used'])for v in report['providers'].values()),D(0))
            if total+D(self.p['history_formal_cny'])>145 or total+D(self.p['history_stage_cny'])>150:
                self.ledger.stop('global','observed_global_budget_limit');self.abort.set();raise Stop('observed_global_budget_limit')
            if D(cost['used'])>40:raise Stop('observed_provider40_budget_limit')
            return raw
        except (urllib.error.URLError,TimeoutError)as exc:
            self.ledger.failure(ident,type(exc).__name__)
            rawsave(OUT/'raw'/provider/f'account-failure-{ident}.json',dict(attempt_id=ident,error_type=type(exc).__name__))
            if isinstance(exc,urllib.error.HTTPError):exc.close()
            raise Stop('balance_checkpoint_failed')from None
    def model(self,r,batch):
        provider=r['provider'];record=self.registry[r['model']]
        c=SimpleNamespace(provider=provider,model=r['model'],base=r['base_url'],key=self.keys[provider],timeout=90)
        payload=payload_for(c,r['messages']);encoded=json.dumps(payload,sort_keys=True,ensure_ascii=False)
        if any(key in encoded for key in self.keys.values()):raise Stop('Credential in prompt')
        if len(encoded.encode())>24000:raise Stop('Unreviewed request byte size')
        unit=(D(len(encoded.encode())+8192)*D(record['reserve_input'])+D(2048)*D(record['reserve_output']))/1000000
        reserve=unit*(13 if provider=='deepseek_official'else 1)
        with dbopen(self.ledger.path)as db:prior=db.execute("select count(*)from attempts where request_key=?and kind='model'",(r['request_id'],)).fetchone()[0]
        for retry in range(prior,3):
            ident=self.reserve(provider,r['request_id'],'model',batch,reserve);start=time.perf_counter()
            try:
                response=self.scrub(https_transport(c,payload));latency=time.perf_counter()-start
                rawsave(OUT/'raw'/provider/f'attempt-{ident}.json',dict(attempt_id=ident,request_id=r['request_id'],
                    request=payload,response=response,sample_id=r['sample_id'],prompt_version=r['prompt_version']+'-'+r['method'],
                    provider=provider,latency_seconds=latency,timestamp=time.time(),overlay_sha256=sha(CFG)))
                usage=response.get('usage')or {};inp,out=usage.get('prompt_tokens'),usage.get('completion_tokens')
                if not all(type(v)is int and v>=0 for v in (inp,out)):raise Stop('missing_usage; reservation retained')
                choice=(response.get('choices')or [{}])[0];msg=choice.get('message')or {};text=msg.get('content')
                checked=inspect_response(self.samples[r['sample_id']],text)
                row={k:r[k]for k in ('request_id','sample_id','provider','base_url','model','method','stage','cohort_id','advertised_version')}
                row.update(response_model=response.get('model'),response_text=text,usage=usage,finish_reason=choice.get('finish_reason'),
                    system_fingerprint=response.get('system_fingerprint'),unexpected_thinking=bool(msg.get('reasoning_content'))or(usage.get('completion_tokens_details')or {}).get('reasoning_tokens',0)>0 or '<think>'in(text or ''),
                    monitor={k:v for k,v in checked.items()if k!='answer'},cache_hit=False,attempt_id=ident,latency_seconds=latency,
                    source_raw_path=str((OUT/'raw'/provider/f'attempt-{ident}.json').relative_to(ROOT)).replace('\\','/'))
                amount=(D(inp)*D(record['reserve_input'])+D(out)*D(record['reserve_output']))/1000000
                self.ledger.success(ident,amount,usage,row,risk_hold=provider=='deepseek_official')
                history=self.kept+self.ledger.records();reason=stop_reason(batch,row,history)
                if provider=='deepseek_official':
                    hit,miss=usage.get('prompt_cache_hit_tokens'),usage.get('prompt_cache_miss_tokens')
                    if not all(type(v)is int and v>=0 for v in (hit,miss))or hit+miss!=inp:reason='invalid_cache_usage'
                if reason:raise Stop(reason)
                return
            except (urllib.error.URLError,TimeoutError)as exc:
                status=exc.code if isinstance(exc,urllib.error.HTTPError)else None
                rawsave(OUT/'raw'/provider/f'failure-{ident}.json',dict(attempt_id=ident,request_id=r['request_id'],
                    sample_id=r['sample_id'],model=r['model'],error_type=type(exc).__name__,http_status=status,elapsed=time.perf_counter()-start,reservation_retained=True))
                self.ledger.failure(ident,str(status or type(exc).__name__))
                if isinstance(exc,urllib.error.HTTPError):exc.close()
                if retry==2 or status is not None and status not in (429,500,502,503,504):raise Stop('HTTP failure/retry cap')from None
                time.sleep(min(2**retry,8))
    def queue(self,provider,batch):
        selected=[r for r in self.requests if r['provider']==provider and(1 if r['index']<120 else 2)==batch]
        try:
            done={r['request_id']for r in self.ledger.records()};since=0
            for r in selected:
                if self.abort.is_set():break
                if r['request_id']in done:continue
                self.model(r,batch);since+=1
                if provider=='deepseek_official'and since>=(9 if batch==1 else 20):
                    self.check_balance(batch,'checkpoint-'+r['request_id']);since=0
                if since%5==0:self.status('running',batch)
            if provider=='deepseek_official'and since:self.check_balance(batch,'end-batch-'+str(batch))
        except AlreadyDone:pass
        except Exception as exc:
            reason=str(exc)if isinstance(exc,Stop)else type(exc).__name__
            self.ledger.stop('global'if reason.startswith(('global_','first_batch'))else provider,reason)
            if reason.startswith(('global_','first_batch')):self.abort.set()
        self.status('queue_finished',batch)
    def status(self,status,batch):
        with self.write_lock:
            report=self.ledger.report();atomic(OUT/'status.json',dict(status=status,batch=batch,epoch=time.time(),pid=os.getpid(),**report))
            atomic(OUT/'checkpoint.json',dict(completed_request_ids=[r['request_id']for r in self.ledger.records()],epoch=time.time()))
            print(json.dumps(dict(status=status,batch=batch,completed=report['completed'],pending=report['pending'],stops=report['stops'])),flush=True)
    def run(self):
        # User's last confirmed post-compatibility balance; a current lower value
        # consumes new allocation conservatively instead of silently disappearing.
        with dbopen(self.ledger.path)as db:has_balance=db.execute('select count(*)from balances').fetchone()[0]
        if not has_balance:self.ledger.balance('deepseek_official',D('342.55'))
        if self.ledger.report()['pending']:raise Stop('Unresolved in-flight attempt blocks automatic restart')
        initial=OUT/'initial_balance_done.json'
        if not initial.exists():self.check_balance(1,'before-first');atomic(initial,dict(done=True))
        for batch in (1,2):
            receipt=OUT/f'batch-{batch}-receipt.json'
            if receipt.exists()and read(receipt)['engineering_gate_passed']:continue
            with ThreadPoolExecutor(max_workers=2)as pool:
                futures=[pool.submit(self.queue,provider,batch)for provider in self.p['providers']]
                for f in futures:f.result()
            self.status('batch_finished',batch)
            result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/check_parallel_formal_batch.py'),'--batch',str(batch),'--policy',str(CFG)],cwd=ROOT,capture_output=True,text=True)
            with (OUT/'engineering_checks.log').open('a',encoding='utf-8')as stream:stream.write(result.stdout+result.stderr)
            if result.returncode or not receipt.exists()or not read(receipt)['engineering_gate_passed']:
                self.status('stopped_by_prespecified_gate',batch);return
        self.status('all_formal_requests_completed',2)

def main(execute=False):
    base,samples,requests,retained=preflight('formal');policy=read(CFG)
    if sha(ROOT/'configs/formal_v1_provider_v2/plan.json')!=policy['base_plan_sha256']:raise Stop('Base operation plan drift')
    for path,h in policy['source_hashes'].items():
        if sha(ROOT/path)!=h:raise Stop('Parallel implementation drift: '+path)
    for i,r in enumerate(requests):r.update(index=i,request_id=hashlib.sha256(json.dumps([policy['base_plan_sha256'],r],sort_keys=True).encode()).hexdigest())
    if not execute:print(json.dumps(dict(normal_calls=len(requests),providers=policy['providers'],enabled=policy['enabled'],credentials_read=False)));return
    if (OUT/'closed.json').exists():raise Stop('Operation terminal/closed; no blind replay')
    if not policy['enabled']or policy['authorization_status']!='user_approved':raise Stop('Parallel formal authorization absent')
    test=read(ROOT/'results/parallel_formal_preflight/tests.json')
    if not test['passed']or sha(ROOT/'results/parallel_formal_preflight/tests.json')!=policy['tests_sha256']:raise Stop('Offline concurrency tests absent/changed')
    compat=read(ROOT/'results/deepseek_official_compat_v1/compatibility_receipt.json')
    if not compat['gate_passed']:raise Stop('Official compatibility gate absent')
    OUT.mkdir(parents=True,exist_ok=True)
    with execution_lock():
        install();atomic(OUT/'experiment_config.json',dict(overlay=policy,overlay_sha256=sha(CFG),base_plan=base))
        runner=Runner(policy,samples,requests,retained)
        try:runner.run()
        except Exception as exc:
            runner.ledger.stop('global',str(exc)if isinstance(exc,Stop)else type(exc).__name__);runner.status('stopped_by_prespecified_gate',0)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--execute',action='store_true');parser.add_argument('--policy')
    args=parser.parse_args()
    if args.policy:CFG=ROOT/args.policy
    try:main(args.execute)
    except Exception as exc:raise SystemExit(type(exc).__name__+': '+str(exc))from None
