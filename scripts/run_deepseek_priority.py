"""Authorized DS-first phase; shared full-A counters, absolutely no Qianwen IO."""
import sys,json,time,hashlib,threading,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_formal_a_v4 as core
from scripts import run_parallel_formal as legacy
from src.shared_account_ledger import Ledger,Stop,dbopen
from src.provider_migration_client import credentials
CFG=ROOT/'configs/deepseek_priority_v1/plan.json';OUT=ROOT/'results/deepseek_priority_v1'
GLOBAL_DB=ROOT/'results/formal_a_v4/calls.sqlite3'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def load():
    p=read(CFG)
    for path,h in p['hashes'].items():
        if sha(ROOT/path)!=h:raise Stop('DS phase configuration drift')
    freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256'):
        for path,h in freeze[group].items():
            if sha(ROOT/path)!=h:raise Stop('Frozen public artifact drift')
    full=rows(ROOT/'configs/deepseek_priority_v1/global_remaining_requests.jsonl')
    for i,r in enumerate(full):r.update(index=i,request_id=hashlib.sha256(json.dumps(['full-A-stable-provider-identity-v1',r],sort_keys=True).encode()).hexdigest())
    active=[r for r in full if r['provider']=='deepseek_official']
    return p,{s['sample_id']:s for s in rows(ROOT/'data/benchmark_v1/formal_selection.jsonl')},full,active,rows(ROOT/'configs/formal_a_v4/retained_predictions.jsonl')

class Runner(core.Runner):
    def __init__(self,p,samples,full,active,kept):
        self.p=p;self.samples=samples;self.requests=active;self.kept=kept
        self.ledger=Ledger(GLOBAL_DB,p,full)
        self.keys={'deepseek_official':credentials(ROOT,'deepseek_official')}
        if not self.keys['deepseek_official']:raise Stop('Official credential missing')
        self.write_lock=threading.Lock();self.abort=threading.Event()
    def model(self,r,batch):
        if r.get('provider')!='deepseek_official' or r.get('model')!='deepseek-flash':raise Stop('Qianwen and all other models are prohibited in this phase')
        return super().model(r,batch)
    def import_qianwen_balance(self):raise Stop('Qianwen disabled; no balance query or credential read allowed')
    def check_balance(self,batch,label):
        import urllib.request,urllib.error
        from decimal import Decimal as D
        from src.provider_migration_client import DEEPSEEK
        from src.model_client import NoRedirect
        ident=self.reserve('deepseek_official','metadata:'+label,'balance',batch,D(0));start=time.time()
        try:
            req=urllib.request.Request(DEEPSEEK+'/user/balance',headers={'Authorization':'Bearer '+self.keys['deepseek_official'],'Accept':'application/json'})
            with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as response:raw=self.scrub(json.load(response))
            legacy.rawsave(OUT/'raw/deepseek_official'/f'account-{ident}.json',dict(attempt_id=ident,kind='shared_balance',response=raw,timestamp=time.time(),latency_seconds=time.time()-start))
            self.ledger.success(ident,D(0),{},None)
            value=next((v for v in raw.get('balance_infos',[]) if v['currency']=='CNY'),None)
            if not raw.get('is_available') or value is None:raise Stop('Account unavailable/currency changed')
            self.ledger.balance('deepseek_official',value['total_balance'],evidence_key='shared-official:'+str(ident))
            if D(value['total_balance'])<D(self.p.get('shared_account_minimum_cash_cny','1')):raise Stop('funding_insufficient_next_batch')
            # No account-debit/Token ratio, trend forecast, or pre-window
            # balance-equality gate: this is explicitly a shared account.
            return raw
        except (urllib.error.URLError,TimeoutError) as exc:
            self.ledger.failure(ident,type(exc).__name__)
            legacy.rawsave(OUT/'raw/deepseek_official'/f'account-failure-{ident}.json',dict(attempt_id=ident,error_type=type(exc).__name__,timestamp=time.time()))
            if isinstance(exc,urllib.error.HTTPError):exc.close()
            raise Stop('balance_checkpoint_failed') from None
    def run(self):
        if self.ledger.report()['pending']:raise Stop('Unresolved pending request; no replay')
        report=self.ledger.report()
        if report['stops']:raise Stop('Existing engineering/financial stop; no blind restart')
        current_batch=1 if not (OUT/'batch-1-receipt.json').exists() else 2
        self.check_balance(current_batch,'before-resume')
        for batch in (1,2):
            receipt=OUT/f'batch-{batch}-receipt.json'
            if receipt.exists():
                if read(receipt)['engineering_gate_passed']:continue
                raise Stop('Failed previous receipt; no blind restart')
            self.queue('deepseek_official',batch)
            actual=self.ledger.records();expected={r['request_id'] for r in self.requests if (1 if r['index']<120 else 2)==batch}
            agreement=all({k:v for k,v in legacy.inspect_response(self.samples[r['sample_id']],r['response_text']).items() if k!='answer'}==r['monitor'] and (ROOT/r['source_raw_path']).exists() for r in actual)
            report=self.ledger.report();complete=expected<={r['request_id'] for r in actual};passed=complete and agreement and not report['pending'] and not report['stops']
            legacy.atomic(receipt,dict(batch=batch,scope='DS-only',complete=complete,engineering_gate_passed=bool(passed),online_offline_agreement=bool(agreement),semantic_accuracy_used=False,stops=report['stops']))
            if not passed:self.status('stopped_by_DS_engineering_or_funds_gate',batch);return
        self.status('all_deepseek_formal_requests_completed',2)

def main(execute=False):
    p,samples,full,active,kept=load()
    print(json.dumps(dict(scope='official_DeepSeek_ONLY',new_normal=len(active),official_retained=sum(r['provider']=='deepseek_official' for r in kept),qianwen_enabled=False,credentials_read=False)))
    if not execute:return
    a=read(ROOT/'configs/deepseek_priority_v1/approval.json')
    if not p['enabled'] or not a['enabled'] or a['authorization_status']!='user_approved' or a['plan_sha256']!=sha(CFG):raise Stop('DS authorization absent/drifted')
    if not p['readiness']:raise Stop('DS authorization remains valid; financial/engineering stop unresolved')
    if (OUT/'closed.json').exists():raise Stop('DS phase terminal; no blind replay')
    for path,h in p['implementation_hashes'].items():
        if sha(ROOT/path)!=h:raise Stop('Implementation drift')
    if not read(ROOT/'results/deepseek_priority_preflight/tests.json')['passed'] or sha(ROOT/'results/deepseek_priority_preflight/tests.json')!=a['tests_sha256']:raise Stop('Phase-specific offline checks failed/drifted')
    core.CFG=CFG;core.OUT=OUT;legacy.CFG=CFG;legacy.OUT=OUT
    with legacy.execution_lock():
        legacy.install();legacy.atomic(OUT/'experiment_config.json',dict(plan=p,plan_sha256=sha(CFG)))
        runner=Runner(p,samples,full,active,kept)
        try:runner.run()
        except Exception as exc:
            runner.ledger.stop('global',str(exc) if isinstance(exc,Stop) else type(exc).__name__);runner.status('stopped',0)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--execute',action='store_true');args=ap.parse_args()
    try:main(args.execute)
    except Exception as exc:raise SystemExit(type(exc).__name__+': '+str(exc)) from None
