"""Disabled-by-default adapter reusing the existing two-queue runner.
No model calls unless the exact revision is approved and readiness is true.
"""
import argparse,hashlib,json,sys,threading,time,urllib.request,urllib.error
from decimal import Decimal as D
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_parallel_formal as legacy
from src.formal_revision_ledger import Ledger,Stop,dbopen
from src.formal_revision_policy import engineering_stop,checkpoint_decision
from src.provider_migration_client import DEEPSEEK
from src.model_client import NoRedirect
CFG=ROOT/'configs/formal_revision_v3/plan.json';OUT=ROOT/'results/formal_revision_v3'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load():
    p=read(CFG)
    for path,h in p['hashes'].items():
        if sha(ROOT/path)!=h:raise Stop('Revision artifact drift')
    f=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
    for g in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256'):
        for path,h in f[g].items():
            if sha(ROOT/path)!=h:raise Stop('Frozen public artifact drift')
    def rows(path):return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()]
    requests=rows(ROOT/'configs/formal_revision_v3/remaining_requests.jsonl')
    kept=rows(ROOT/'configs/formal_revision_v3/retained_predictions.jsonl')
    samples={r['sample_id']:r for r in rows(ROOT/'data/benchmark_v1/formal_selection.jsonl')}
    for i,r in enumerate(requests):r.update(index=i,request_id=hashlib.sha256(json.dumps([p['version'],r],sort_keys=True).encode()).hexdigest())
    return p,samples,requests,kept

class Runner(legacy.Runner):
    def check_balance(self,batch,label):
        provider='deepseek_official';ident=self.reserve(provider,'metadata:'+label,'balance',batch,D(0))
        try:
            req=urllib.request.Request(DEEPSEEK+'/user/balance',headers={'Authorization':'Bearer '+self.keys[provider],'Accept':'application/json'})
            with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as response:raw=self.scrub(json.load(response))
            legacy.rawsave(OUT/'raw'/provider/f'account-{ident}.json',dict(attempt_id=ident,kind='balance',response=raw,timestamp=time.time()))
            self.ledger.success(ident,D(0),{},None)
            value=next((v for v in raw.get('balance_infos',[]) if v['currency']=='CNY'),None)
            if not raw.get('is_available') or value is None:raise Stop('Account unavailable or currency changed')
            with dbopen(self.ledger.path) as db:has=db.execute('select count(*) from balances').fetchone()[0]
            if not has and value['total_balance']!=self.p.get('verified_official_baseline_cny'):raise Stop('pre_window_balance_change_requires_review')
            self.ledger.balance(provider,D(value['total_balance']));report=self.ledger.report();c=report['providers'][provider]
            forecast=D(self.p['official_nominal_total_cny'])*D(c['debit'])/D(c['settled']) if D(c['settled']) else D(0)
            reason=checkpoint_decision(token_total=c['settled'],debit=c['debit'],unreconciled_reserves=0,calls_since_checkpoint=0,cap=self.p['providers'][provider]['cost_cap_cny'],used=c['used'],forecast=forecast)
            if reason:raise Stop(reason)
            total=sum(D(v['used']) for v in report['providers'].values())
            if total+D(self.p['history_formal_cny'])>D(self.p['formal_cumulative_cap_cny']) or total+D(self.p['history_stage_cny'])>D(self.p['stage_cumulative_cap_cny']):
                self.ledger.stop('global','global_observed_budget');self.abort.set();raise Stop('global_observed_budget')
            return raw
        except (urllib.error.URLError,TimeoutError) as exc:
            self.ledger.failure(ident,type(exc).__name__)
            if isinstance(exc,urllib.error.HTTPError):exc.close()
            raise Stop('balance_checkpoint_failed') from None

    def queue(self,provider,batch):
        selected=[r for r in self.requests if (1 if r['index']<120 else 2)==batch and r['provider']==provider]
        since=0
        try:
            done={r['request_id'] for r in self.ledger.records()}
            for r in selected:
                if self.abort.is_set():break
                if r['request_id'] in done:continue
                self.model(r,batch);since+=1
                if provider=='deepseek_official':
                    c=self.ledger.report()['providers'][provider]
                    if since>=5 or D(c['holds'])>=3:self.check_balance(batch,'checkpoint-'+r['request_id']);since=0
            if provider=='deepseek_official' and since:self.check_balance(batch,'end-'+str(batch))
        except Exception as exc:
            reason=str(exc) if isinstance(exc,Stop) else type(exc).__name__
            scope='global' if reason.startswith(('global_','first_batch')) else provider
            self.ledger.stop(scope,reason)
            if scope=='global':self.abort.set()
        self.status('queue_finished',batch)

    def run(self):
        if self.ledger.report()['pending']:raise Stop('Unresolved pending')
        self.check_balance(1,'before-first')
        for batch in (1,2):
            receipt=OUT/f'batch-{batch}-receipt.json'
            if receipt.exists():
                if read(receipt)['engineering_gate_passed']:continue
                raise Stop('Failed prior receipt; no blind replay')
            with ThreadPoolExecutor(max_workers=2) as pool:
                for future in [pool.submit(self.queue,p,batch) for p in self.p['providers']]:future.result()
            records=self.ledger.records();expected={r['request_id'] for r in self.requests if (1 if r['index']<120 else 2)==batch};actual={r['request_id'] for r in records}
            agreement=True
            for row in records:
                check=legacy.inspect_response(self.samples[row['sample_id']],row['response_text'])
                agreement &= {k:v for k,v in check.items() if k!='answer'}==row['monitor'] and (ROOT/row['source_raw_path']).exists()
            report=self.ledger.report();passed=expected<=actual and agreement and not report['pending'] and not report['stops']
            legacy.atomic(receipt,dict(batch=batch,complete=expected<=actual,engineering_gate_passed=bool(passed),online_offline_agreement=bool(agreement),semantic_accuracy_used=False))
            if not passed:self.status('stopped_by_engineering_gate',batch);return
        self.status('all_revision_requests_completed',2)

def main(execute=False):
    p,samples,rr,kept=load();print(json.dumps(dict(normal_calls=len(rr),retained=len(kept),enabled=p['enabled'],readiness=p['readiness'],credentials_read=False)))
    if not execute:return
    approval=read(ROOT/'configs/formal_revision_v3/approval.json')
    if not p['enabled'] or not p['readiness'] or not approval['enabled'] or approval.get('authorization_status')!='user_approved' or approval['plan_sha256']!=sha(CFG):raise Stop('Exact revision authorization/readiness absent')
    if D(p.get('verified_qianwen_balance_cny','0'))<D(p['provider_new_caps_cny']['qianwen'])+1:raise Stop('Verified Qianwen balance insufficient or absent')
    if D(p.get('verified_official_baseline_cny','0'))<D(p['provider_new_caps_cny']['deepseek_official']):raise Stop('Verified official balance absent or insufficient')
    if (OUT/'closed.json').exists():raise Stop('Revision closed')
    for path,h in p['implementation_hashes'].items():
        if sha(ROOT/path)!=h:raise Stop('Implementation drift')
    tests=read(ROOT/'results/formal_revision_v3_preflight/tests.json')
    if not tests['passed']:raise Stop('Tests not passed')
    # Isolated process bindings reuse the original implementation without edits.
    legacy.CFG=CFG;legacy.OUT=OUT;legacy.Ledger=Ledger;legacy.stop_reason=lambda batch,row,history:engineering_stop(row,history)
    with legacy.execution_lock():
        legacy.install();legacy.atomic(OUT/'experiment_config.json',dict(plan=p,plan_sha256=sha(CFG)))
        runner=Runner(p,samples,rr,kept)
        try:runner.run()
        except Exception as exc:
            runner.ledger.stop('global',str(exc) if isinstance(exc,Stop) else type(exc).__name__);runner.status('stopped',0)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--execute',action='store_true');args=parser.parse_args()
    try:main(args.execute)
    except Exception as exc:raise SystemExit(type(exc).__name__+': '+str(exc)) from None
