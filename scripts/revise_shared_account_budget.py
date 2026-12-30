"""Authorized attribution correction; preserve old DB/records and all counters."""
from pathlib import Path
from contextlib import closing
from decimal import Decimal as D
import json,sqlite3,hashlib,sys,time,shutil
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.formal_a_tariffs import theoretical_cost,QWEN
CFG=ROOT/'configs/deepseek_priority_v1';OUT=ROOT/'results/deepseek_priority_v1';DB=ROOT/'results/formal_a_v4/calls.sqlite3'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cost(model,response,raw=None,stamp=None):
    u=response['usage']
    if model=='deepseek-v4.1-flash-1017':
        # Historical Qianwen snapshot: retain published peak/no-cache upper
        # tariff where historic cache/time billing is not independently verified.
        return (D(u['prompt_tokens'])*2+D(u['completion_tokens'])*8)/1000000,'historical_Qianwen_DS_peak_no_cache_upper'
    if model=='deepseek-flash':
        end=(raw or {}).get('timestamp',(raw or {}).get('recorded_at_epoch',stamp));start=end-(raw or {}).get('latency_seconds',0)
        c=theoretical_cost(model,'deepseek_official',u,start,end,['2026-12-14']);return D(c['theoretical_cny']),c['basis']
    c=theoretical_cost(model,'qianwen',u);return D(c['theoretical_cny']),c['basis']
def main():
    archive=OUT/'shared_account_revision';archive.mkdir(exist_ok=True)
    if (archive/'completed.json').exists():raise ValueError('Already revised; never reset/recompute a running budget')
    with closing(sqlite3.connect(DB)) as db,closing(sqlite3.connect(archive/'ledger_before_revision.sqlite3')) as dest:db.backup(dest)
    for name in ('plan.json','approval.json'):shutil.copy2(CFG/name,archive/name)
    for name in ('closed.json','status.json','terminal_integrity.json','startup_audit.json'):
        if (OUT/name).exists():shutil.copy2(OUT/name,archive/name)
    rawmap={};formal=set()
    for path in (ROOT/'results').rglob('attempt-*.json'):
        try:x=read(path)
        except (ValueError,OSError):continue
        if not isinstance(x.get('response'),dict) or not x.get('request',{}).get('model'):continue
        model=x['request']['model'];ident=x['response'].get('id')
        if not ident:continue
        key=(model,ident);rawmap[key]=(x,str(path.relative_to(ROOT)).replace('\\','/'))
        text=str(path.relative_to(ROOT)).replace('\\','/')
        if text.startswith('results/formal_v05_raw/') or text.startswith('results/formal_provider_v2_parallel/raw/'):formal.add(key)
    calls={};extra={}
    for path in (ROOT/'results').rglob('calls.sqlite3'):
        try:
            with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
                for ident,phase,key,res,charged,status,stamp in db.execute('select id,phase,cachekey,reserved,charged,status,stamp from calls'):
                    k=(phase,key,stamp,ident);old=calls.get(k)
                    if old is None or old['status']=='pending':calls[k]=dict(phase=phase,reserve=res,charged=charged,status=status)
                    if status=='success':
                        cached=db.execute('select response from cache where key=?',(key,)).fetchone()
                        if cached:
                            response=json.loads(cached[0]);model=response.get('model');rid=response.get('id')
                            if model and rid and (model,rid) not in rawmap:extra[model,rid]=(response,stamp)
        except sqlite3.Error:continue
    detail=[]
    for key,(raw,path) in rawmap.items():
        amount,basis=cost(key[0],raw['response'],raw)
        detail.append(dict(model=key[0],response_id=key[1],theoretical_or_upper_cny=str(amount),basis=basis,formal=key in formal,source=path))
    for key,(response,stamp) in extra.items():
        amount,basis=cost(key[0],response,stamp=stamp);detail.append(dict(model=key[0],response_id=key[1],theoretical_or_upper_cny=str(amount),basis=basis,formal=False,source='authoritative_historical_cache_row'))
    unknown=[x for x in calls.values() if x['status']!='success']
    unknown_total=sum((D(x['reserve']) for x in unknown),D(0));unknown_formal=sum((D(x['reserve']) for x in unknown if x['phase']=='formal_benchmark'),D(0))
    history_formal=sum((D(x['theoretical_or_upper_cny']) for x in detail if x['formal']),D(0))+unknown_formal
    history_stage=sum((D(x['theoretical_or_upper_cny']) for x in detail),D(0))+unknown_total
    audit=dict(user_confirmed_shared_account=True,old_formal_occupancy=read(CFG/'plan.json')['history_formal_cny'],old_stage_occupancy=read(CFG/'plan.json')['history_stage_cny'],
      project_formal_recomputed_cny=str(history_formal),project_stage_recomputed_cny=str(history_stage),unique_successful_model_responses=len(detail),formal_model_responses=sum(x['formal'] for x in detail),
      unknown_failed_request_reserves_cny=str(unknown_total),formal_unknown_reserves_cny=str(unknown_formal),historical_account_changes_audit_only=['83.66','17.91','2.22','0.60','0.32'],
      account_changes_not_claimed_exactly_attributed=True,old_ledgers_unchanged=True,requests=detail,unknown_requests=unknown)
    (archive/'project_cost_reconciliation.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    p=read(CFG/'plan.json');p.update(shared_account=True,shared_account_minimum_cash_cny='1',history_formal_cny=str(history_formal),history_stage_cny=str(history_stage),
      account_drop_history_audit_only=True,additional_unattributed_pre_window_hold_cny='0',readiness=True,authorization_status='user_approved',readiness_blockers=[],
      budget_attribution_revision='Account-wide movements separated by explicit user instruction; project token theory + unknown project request reserves only',
      historical_shared_account_changes_preserved_cny='101.57',version='full-A-DS-priority-shared-account-20261214')
    p['implementation_hashes']={path:sha(ROOT/path) for path in ['scripts/run_deepseek_priority.py','scripts/supervise_deepseek_priority.py','scripts/analyze_deepseek_priority.py','scripts/plot_deepseek_priority.py','scripts/run_formal_a_v4.py','src/shared_account_ledger.py','src/formal_a_ledger.py','src/formal_a_tariffs.py','src/formal_a_forecast.py']}
    with closing(sqlite3.connect(DB)) as db:
        assert not db.execute("select count(*) from attempts where status='pending'").fetchone()[0]
        assert not db.execute("select count(*) from attempts where kind='model'").fetchone()[0]
        stops=db.execute('select * from stops').fetchall();assert all('pre_window_balance_change' in r[1] for r in stops)
        db.execute('insert into policy_revision_audit values(?,?,?)',(time.time(),json.dumps(read(CFG/'plan.json'),sort_keys=True),'Explicit USER_SHARED_ACCOUNT_DIRECTIVE: remove account-loss attribution and corresponding stop only; preserve all counters'))
        db.execute('delete from stops');db.execute("update settings set v=? where k='policy'",(json.dumps(p,sort_keys=True),));db.commit()
    (CFG/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    a=read(CFG/'approval.json');a.update(plan_sha256=sha(CFG/'plan.json'),source='docs/USER_SHARED_ACCOUNT_DIRECTIVE_20261214.md',execution_blocked_by_financial_gate=False,authorization_still_valid=True)
    (CFG/'approval.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf-8')
    if (OUT/'closed.json').exists():(OUT/'closed.json').rename(archive/'closed_record_retained.json')
    (archive/'completed.json').write_text(json.dumps(dict(project_formal_cny=str(history_formal),project_stage_cny=str(history_stage),normal_remaining=2084,model_attempts_remaining=2293,balance_GET_remaining=499,global_counter_preserved=1),indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in audit.items() if k not in ('requests','unknown_requests')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
