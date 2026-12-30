"""Full A, actual-use billing and rolling funding. Default dry-run; no Gold."""
import argparse,hashlib,json,sys,time,urllib.request,urllib.error,subprocess,http.client
from pathlib import Path
from decimal import Decimal as D
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_parallel_formal as legacy
from src.formal_a_ledger import Ledger,Stop,dbopen
from src.parallel_formal_ledger import AlreadyDone
from src.formal_a_tariffs import theoretical_cost,reservation,engineering_stop
from src.formal_a_forecast import forecast
from src.provider_migration_client import payload_for,DEEPSEEK
from src.model_client import NoRedirect
CFG=ROOT/'configs/formal_a_v4/plan.json';OUT=ROOT/'results/formal_a_v4'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def load():
    p=read(CFG)
    for path,h in p['hashes'].items():
        if sha(ROOT/path)!=h:raise Stop('Configuration drift')
    f=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
    for g in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256'):
        for path,h in f[g].items():
            if sha(ROOT/path)!=h:raise Stop('Frozen public drift')
    rr=rows(ROOT/'configs/formal_a_v4/remaining_requests.jsonl');kept=rows(ROOT/'configs/formal_a_v4/retained_predictions.jsonl')
    for i,r in enumerate(rr):r.update(index=i,request_id=hashlib.sha256(json.dumps([p['version'],r],sort_keys=True).encode()).hexdigest())
    return p,{s['sample_id']:s for s in rows(ROOT/'data/benchmark_v1/formal_selection.jsonl')},rr,kept

class Runner(legacy.Runner):
    def import_qianwen_balance(self):
        path=OUT/'funding/qianwen_observation.json'
        if not path.exists():raise Stop('funding_snapshot_required')
        x=read(path)
        if x.get('provider')!='qianwen' or x.get('currency')!='CNY' or not x.get('observed_epoch') or not x.get('source'):raise Stop('Invalid manual balance evidence')
        # Only newly supplied observations may clear funding pauses; old evidence is idempotent.
        with dbopen(self.ledger.path) as db:seen=db.execute('select 1 from funding_snapshots where evidence_key=?',(sha(path),)).fetchone()
        if not seen and not -60<=time.time()-x['observed_epoch']<=900:raise Stop('funding_snapshot_stale')
        self.ledger.balance('qianwen',x['available_balance_cny'],evidence=x['source'],evidence_key=sha(path),allow_increase=bool(x.get('confirmed_topup_or_adjustment')))
        if not seen:
            with dbopen(self.ledger.path) as db:
                stop=db.execute("select reason from stops where scope='qianwen'").fetchone()
                if stop and stop[0].startswith('funding_'):db.execute("delete from stops where scope='qianwen'")

    def check_balance(self,batch,label):
        provider='deepseek_official';ident=self.reserve(provider,'metadata:'+label,'balance',batch,D(0));started=time.time()
        try:
            req=urllib.request.Request(DEEPSEEK+'/user/balance',headers={'Authorization':'Bearer '+self.keys[provider],'Accept':'application/json'})
            with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as response:raw=self.scrub(json.load(response))
            legacy.rawsave(OUT/'raw'/provider/f'account-{ident}.json',dict(attempt_id=ident,kind='balance',response=raw,timestamp=time.time(),latency_seconds=time.time()-started))
            self.ledger.success(ident,D(0),{},None)
            value=next((v for v in raw.get('balance_infos',[]) if v['currency']=='CNY'),None)
            if not raw.get('is_available') or value is None:raise Stop('Account unavailable/currency changed')
            with dbopen(self.ledger.path) as db:has=db.execute('select count(*) from balances where provider=?',(provider,)).fetchone()[0]
            if not has and value['total_balance']!=self.p['verified_official_baseline_cny']:raise Stop('pre_window_balance_change_requires_review')
            self.ledger.balance(provider,D(value['total_balance']),evidence_key='official:'+str(ident));report=self.ledger.report();c=report['providers'][provider]
            token_total=D(c['theoretical_success_cny'])
            projected=D(self.p['official_nominal_total_cny'])*D(c['debit'])/token_total if token_total else D(0)
            if D(c['used'])>D(self.p['providers'][provider]['cost_cap_cny']):raise Stop('official_money_cap')
            if D(c['debit'])-token_total>1:raise Stop('official_unattributed_drift_review')
            if D(c['debit'])-token_total>D('.05'):
                if projected>D(99):raise Stop('official_forecast_review')
                remaining=forecast(self.requests,self.ledger.records(),self.p['calibration'])['per_provider']
                q_future=D(remaining.get('qianwen',{}).get('expected','0'));q_used=D(report['providers']['qianwen']['used'])
                if projected+q_used+q_future+D(self.p['history_formal_cny'])>D(self.p['formal_cumulative_cap_cny']):raise Stop('global_projection_review')
            total=sum(D(v['used']) for v in report['providers'].values())
            if total+D(self.p['history_formal_cny'])>D(self.p['formal_cumulative_cap_cny']) or total+D(self.p['history_stage_cny'])>D(self.p['stage_cumulative_cap_cny']):
                self.ledger.stop('global','global_observed_budget');self.abort.set();raise Stop('global_observed_budget')
            return raw
        except (urllib.error.URLError,TimeoutError) as exc:
            self.ledger.failure(ident,type(exc).__name__)
            legacy.rawsave(OUT/'raw'/provider/f'account-failure-{ident}.json',dict(attempt_id=ident,error_type=type(exc).__name__,timestamp=time.time()))
            if isinstance(exc,urllib.error.HTTPError):exc.close()
            raise Stop('balance_checkpoint_failed') from None

    def model(self,r,batch):
        provider=r['provider'];c=SimpleNamespace(provider=provider,model=r['model'],base=r['base_url'],key=self.keys[provider],timeout=90)
        payload=payload_for(c,r['messages']);encoded=json.dumps(payload,sort_keys=True,ensure_ascii=False)
        if any(k in encoded for k in self.keys.values()):raise Stop('Credential in prompt')
        hold=reservation(r['model'],payload);reserve=D(hold['reserve_cny'])*(13 if provider=='deepseek_official' else 1)
        with dbopen(self.ledger.path) as db:prior=db.execute("select count(*) from attempts where request_key=? and kind='model'",(r['request_id'],)).fetchone()[0]
        for retry in range(prior,3):
            ident=self.reserve(provider,r['request_id'],'model',batch,reserve);started=time.time()
            try:
                response=self.scrub(legacy.https_transport(c,payload));ended=time.time();latency=ended-started
                path=OUT/'raw'/provider/f'attempt-{ident}.json'
                legacy.rawsave(path,dict(attempt_id=ident,request_id=r['request_id'],request=payload,response=response,sample_id=r['sample_id'],
                    prompt_version=r['prompt_version']+'-'+r['method'],provider=provider,latency_seconds=latency,timestamp=ended,started_epoch=started,plan_sha256=sha(CFG)))
                usage=response.get('usage') or {};choice=(response.get('choices') or [{}])[0];msg=choice.get('message') or {};text=msg.get('content')
                checked=legacy.inspect_response(self.samples[r['sample_id']],text)
                row={k:r[k] for k in ('request_id','sample_id','provider','base_url','model','method','stage','cohort_id','advertised_version')}
                row.update(response_model=response.get('model'),response_text=text,usage=usage,finish_reason=choice.get('finish_reason'),
                    system_fingerprint=response.get('system_fingerprint'),unexpected_thinking=bool(msg.get('reasoning_content')) or (usage.get('completion_tokens_details') or {}).get('reasoning_tokens',0)>0 or '<think>' in (text or ''),
                    monitor={k:v for k,v in checked.items() if k!='answer'},cache_hit=False,attempt_id=ident,latency_seconds=latency,
                    source_raw_path=str(path.relative_to(ROOT)).replace('\\','/'))
                reason=engineering_stop(row)
                if reason:raise Stop(reason+'; raw saved; unsettled reservation retained')
                try:billing=theoretical_cost(r['model'],provider,usage,started,ended,self.p['verified_nonholiday_dates'])
                except ValueError as exc:raise Stop('tariff_or_cache_usage_invalid; reservation retained') from exc
                row.update(billing=billing,temporary_reservation=hold)
                self.ledger.success(ident,D(billing['theoretical_cny']),usage,row,risk_hold=provider=='deepseek_official')
                return
            except (urllib.error.URLError,TimeoutError,http.client.IncompleteRead) as exc:
                status=exc.code if isinstance(exc,urllib.error.HTTPError) else None
                evidence=dict(attempt_id=ident,request_id=r['request_id'],sample_id=r['sample_id'],model=r['model'],error_type=type(exc).__name__,http_status=status,elapsed=time.time()-started,reservation_retained=True)
                if isinstance(exc,http.client.IncompleteRead):
                    evidence.update(expected_remaining_bytes=exc.expected,partial_response=self.scrub(dict(text=exc.partial.decode('utf-8',errors='replace'))),complete_model_response_available=False)
                legacy.rawsave(OUT/'raw'/provider/f'failure-{ident}.json',evidence)
                self.ledger.failure(ident,str(status or type(exc).__name__))
                if isinstance(exc,urllib.error.HTTPError):exc.close()
                if status==402:raise Stop('funding_provider_insufficient') from None
                if retry==2 or status is not None and status not in (429,500,502,503,504,522):raise Stop('HTTP failure/retry cap') from None
                time.sleep(min(2**retry,8))

    def status(self,status,batch):
        super().status(status,batch)
        with self.write_lock:
            rr=self.ledger.records();report=forecast(self.requests,rr,self.p['calibration'])
            report['funding']={k:self.ledger.funding_report(k) for k in self.p['providers']};report['ledger']=self.ledger.report()
            legacy.atomic(OUT/'rolling_budget.json',report)

    def queue(self,provider,batch):
        since=0
        try:
            done={r['request_id'] for r in self.ledger.records()}
            for r in self.requests:
                if self.abort.is_set():break
                if r['provider']!=provider or (1 if r['index']<120 else 2)!=batch or r['request_id'] in done:continue
                if provider=='qianwen':self.import_qianwen_balance()
                self.model(r,batch);since+=1
                if provider=='deepseek_official':
                    cost=self.ledger.report()['providers'][provider]
                    if since>=5 or D(cost['holds'])>=3:self.check_balance(batch,'checkpoint-'+r['request_id']);since=0
                if since%25==0:self.status('running',batch)
            if provider=='deepseek_official' and since:self.check_balance(batch,'end-'+str(batch))
        except AlreadyDone:pass
        except Exception as exc:
            reason=str(exc) if isinstance(exc,Stop) else type(exc).__name__;scope='global' if reason.startswith(('global_','first_batch')) else provider
            self.ledger.stop(scope,reason)
            if scope=='global':self.abort.set()
        self.status('queue_finished',batch)

    def run(self):
        if self.ledger.report()['pending']:raise Stop('Unresolved pending')
        try:self.import_qianwen_balance()
        except Stop as exc:self.ledger.stop('qianwen',str(exc))
        self.check_balance(1 if len(self.ledger.records())<120 else 2,'before-resume')
        for batch in (1,2):
            receipt=OUT/f'batch-{batch}-receipt.json'
            if receipt.exists() and read(receipt)['engineering_gate_passed']:continue
            with ThreadPoolExecutor(max_workers=2) as pool:
                for f in [pool.submit(self.queue,k,batch) for k in self.p['providers']]:f.result()
            actual=self.ledger.records();expected={r['request_id'] for r in self.requests if (1 if r['index']<120 else 2)==batch}
            agreement=all({k:v for k,v in legacy.inspect_response(self.samples[r['sample_id']],r['response_text']).items() if k!='answer'}==r['monitor'] and (ROOT/r['source_raw_path']).exists() for r in actual)
            report=self.ledger.report();complete=expected<={r['request_id'] for r in actual};passed=complete and agreement and not report['pending'] and not report['stops']
            legacy.atomic(receipt,dict(batch=batch,complete=complete,engineering_gate_passed=bool(passed),online_offline_agreement=bool(agreement),semantic_accuracy_used=False,stops=report['stops']))
            if not passed:self.status('funding_or_engineering_pause',batch);return
        self.status('all_formal_A_requests_completed',2)

def main(execute=False):
    p,samples,rr,kept=load();print(json.dumps(dict(normal_calls=len(rr),retained=len(kept),enabled=p['enabled'],credentials_read=False)))
    if not execute:return
    a=read(ROOT/'configs/formal_a_v4/approval.json')
    if not p['enabled'] or not p['readiness'] or not a['enabled'] or a.get('authorization_status')!='user_approved' or a['plan_sha256']!=sha(CFG):raise Stop('Final A authorization/readiness absent')
    if (OUT/'closed.json').exists():raise Stop('A operation closed')
    for path,h in p['implementation_hashes'].items():
        if sha(ROOT/path)!=h:raise Stop('Implementation drift')
    tests=read(ROOT/'results/formal_a_v4_preflight/tests.json')
    if not tests['passed'] or sha(ROOT/'results/formal_a_v4_preflight/tests.json')!=a['tests_sha256']:raise Stop('Tests absent/drifted')
    legacy.CFG=CFG;legacy.OUT=OUT;legacy.Ledger=Ledger
    with legacy.execution_lock():
        legacy.install();legacy.atomic(OUT/'experiment_config.json',dict(plan=p,plan_sha256=sha(CFG)))
        runner=Runner(p,samples,rr,kept)
        try:runner.run()
        except Exception as exc:
            runner.ledger.stop('global',str(exc) if isinstance(exc,Stop) else type(exc).__name__);runner.status('stopped',0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');a=p.parse_args()
    try:main(a.execute)
    except Exception as exc:raise SystemExit(type(exc).__name__+': '+str(exc)) from None
