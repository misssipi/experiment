"""Counted startup balance/prewindow audit. No model transport is imported/called."""
import sys,json,time,urllib.request,hashlib
from pathlib import Path
from decimal import Decimal as D
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_deepseek_priority import load,CFG,OUT,GLOBAL_DB
from src.formal_a_ledger import Ledger,Stop,dbopen
from src.provider_migration_client import credentials,DEEPSEEK
from src.model_client import NoRedirect
def main():
    p,samples,full,active,kept=load();OUT.mkdir(parents=True,exist_ok=True)
    ledger=Ledger(GLOBAL_DB,p,full)
    report=ledger.report()
    if report['pending'] or report['completed'] or report['stops']:raise Stop('Existing run state requires audited resume, not startup replay')
    key=credentials(ROOT,'deepseek_official');ident=ledger.reserve('deepseek_official','startup-metadata','balance',1,D(0))
    try:
        req=urllib.request.Request(DEEPSEEK+'/user/balance',headers={'Authorization':'Bearer '+key,'Accept':'application/json'})
        with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as response:raw=json.load(response)
        if key in json.dumps(raw):raise Stop('Credential in response; suppressed')
        from scripts.run_parallel_formal import rawsave
        rawsave(OUT/'raw/deepseek_official'/f'account-{ident}.json',dict(attempt_id=ident,kind='startup_balance',response=raw,timestamp=time.time()))
        ledger.success(ident,D(0),{},None)
        info=next(v for v in raw['balance_infos'] if v['currency']=='CNY')
        if not raw['is_available']:raise Stop('Account unavailable')
        current=D(info['total_balance']);delta=D(p['verified_official_baseline_cny'])-current
        audit=dict(official_balance_cny=str(current),previous_cny=p['verified_official_baseline_cny'],prewindow_change_cny=str(delta),model_calls=0,metadata_attempt_id=ident,cause='unverified if nonzero',epoch=time.time())
        if delta>0:
            old=json.dumps(p,sort_keys=True);p['history_formal_cny']=str(D(p['history_formal_cny'])+delta);p['history_stage_cny']=str(D(p['history_stage_cny'])+delta)
            p['additional_unattributed_pre_window_hold_cny']=str(D(p['additional_unattributed_pre_window_hold_cny'])+delta)
            p['verified_official_baseline_cny']=str(current)
            with dbopen(GLOBAL_DB) as db:
                db.execute('create table if not exists policy_revision_audit(epoch real,old_policy text,reason text)')
                db.execute('insert into policy_revision_audit values(?,?,?)',(time.time(),old,'Conserve newly observed PRE-request debit; do not reset counters'))
                db.execute("update settings set v=? where k='policy'",(json.dumps(p,sort_keys=True),))
            CFG.write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');ledger.p=p
        ledger.balance('deepseek_official',current,evidence_key='startup-official-'+str(ident))
        (OUT/'startup_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
        if delta>1 or delta<0:ledger.stop('deepseek_official','material_pre_window_balance_change_review');raise Stop('Material pre-window balance change; no model started')
        if current<=0 or D(p['history_formal_cny'])>=145 or D(p['history_stage_cny'])>=150:raise Stop('No safe funding margin')
        print(json.dumps(audit,ensure_ascii=False))
    except Exception:
        with dbopen(GLOBAL_DB) as db:r=db.execute('select status from attempts where id=?',(ident,)).fetchone()
        if r and r[0]=='pending':ledger.failure(ident,'startup_failed')
        raise
if __name__=='__main__':main()
