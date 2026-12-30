"""Authorized read-only account checks with durable HTTP-attempt accounting.

No keys or request headers are logged. These GETs count toward the user's
30-attempt ceiling together with the compatibility model attempts.
"""
import argparse
from contextlib import closing
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time
import urllib.request
import urllib.error
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.model_client import NoRedirect
from src.provider_migration_client import credentials, DEEPSEEK

OUT=ROOT/'results/deepseek_official_compat_v1_account'
PLAN=ROOT/'configs/deepseek_official_compat_v1/plan.json'
APPROVAL=ROOT/'configs/deepseek_official_compat_v1/approval.json'

def read(path):return json.loads(path.read_text(encoding='utf-8'))
def model_attempts():
    path=ROOT/'results/deepseek_official_compat_v1_raw/deepseek_official/calls.sqlite3'
    if not path.exists():return 0
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True))as db:
        return db.execute('select count(*)from calls').fetchone()[0]

def main(action):
    approval=read(APPROVAL)
    if approval.get('authorization_status')!='user_approved'or not approval.get('approval_record'):
        raise ValueError('Explicit compatibility authorization absent')
    if approval['plan_sha256']!=hashlib.sha256(PLAN.read_bytes()).hexdigest():raise ValueError('Approval hash mismatch')
    key=credentials(ROOT,'deepseek_official')
    if not key:raise ValueError('Local DeepSeek official key is empty; no HTTP request sent')
    OUT.mkdir(parents=True,exist_ok=True);journal=OUT/'http_attempts.jsonl'
    records=[json.loads(x)for x in journal.read_text(encoding='utf-8').splitlines()]if journal.exists()else []
    def request(name,path):
        dest=OUT/(name+'.json')
        if dest.exists():return read(dest)['response']
        if any(r['name']==name for r in records):raise ValueError('Previous metadata attempt needs review; no silent replay')
        if len(records)>=3 or len(records)+model_attempts()>=30:raise ValueError('Shared thirty-attempt ceiling reached')
        entry=dict(name=name,index=len(records)+1,method='GET',path=path,status='pending',started_epoch=time.time())
        records.append(entry)
        def persist():
            tmp=journal.with_suffix('.tmp');tmp.write_text(''.join(json.dumps(r)+'\n'for r in records),encoding='utf-8');tmp.replace(journal)
        persist()
        req=urllib.request.Request(DEEPSEEK+path,headers={'Authorization':'Bearer '+key,'Accept':'application/json'})
        try:
            start=time.perf_counter()
            with urllib.request.build_opener(NoRedirect).open(req,timeout=30)as response:
                raw=json.load(response)
            raw=json.loads(json.dumps(raw,ensure_ascii=False).replace(key,'[REDACTED]'))
            record=dict(method='GET',url=DEEPSEEK+path,response=raw,latency_seconds=time.perf_counter()-start,
                recorded_epoch=time.time(),request_headers_saved=False,counts_toward_total_attempt_cap=True)
            dest.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
            entry.update(status='success',elapsed_seconds=record['latency_seconds']);persist()
            return raw
        except Exception as exc:
            entry.update(status='error',error_type=type(exc).__name__,http_status=exc.code if isinstance(exc,urllib.error.HTTPError)else None)
            if isinstance(exc,urllib.error.HTTPError):exc.close()
            persist();raise ValueError('Official account HTTP failed; see sanitized metadata journal')from None
    if action=='before':
        balance=request('balance_before','/user/balance')
        if not balance.get('is_available'):raise ValueError('Official account reports insufficient balance/unavailable')
        infos=balance.get('balance_infos')or []
        positive=[r for r in infos if r.get('currency')in ('CNY','USD')and D(r.get('total_balance','0'))>0]
        if not positive:raise ValueError('No usable supported currency balance')
        selected=next((r for r in positive if r['currency']=='CNY'),positive[0])
        if selected['currency']!='CNY':
            (OUT/'currency_review_required.json').write_text(json.dumps(dict(currency=selected['currency'],total_balance=selected['total_balance'],
                reason='Verify current CNY exchange equivalent and adapt currency budget before paid calls; no arbitrary FX assumption'),indent=2),encoding='utf-8')
            raise ValueError('USD account: currency-equivalent hard limit must be verified before model dispatch')
        models=request('models','/models');available=models.get('data')or []
        selected_model=next((r for r in available if r.get('id')=='deepseek-flash'),None)
        if selected_model is None:raise ValueError('Authorized model ID not listed for account')
        summary=dict(account_available=True,currency=selected['currency'],total_balance=selected['total_balance'],
            proposed_effective_cost_cap_cny=str(min(D(1),D(selected['total_balance']))),
            can_cover_full_authorized_cap=D(selected['total_balance'])>=1,model=selected_model,
            model_permissions_require_chat_confirmation=True,metadata_attempts=len(records),model_attempt_cap=27,
            shared_http_cap=30,model_calls_started=0,approval_plan_sha256=approval['plan_sha256'])
        (OUT/'preflight.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(summary,ensure_ascii=False,indent=2))
    else:
        balance=request('balance_after','/user/balance')
        before=read(OUT/'balance_before.json')['response']
        old={r['currency']:D(r['total_balance'])for r in before.get('balance_infos',[])}
        changes={r['currency']:str(old[r['currency']]-D(r['total_balance']))for r in balance.get('balance_infos',[])if r['currency']in old}
        summary=dict(account_available=balance.get('is_available'),balance_infos=balance.get('balance_infos'),
            observed_balance_decrease_by_currency=changes,metadata_attempts=len(records),model_attempts=model_attempts(),
            total_http_attempts=len(records)+model_attempts(),debit_is_not_attributable_without_excluding_other_account_activity=True)
        (OUT/'postflight.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['before','after'],required=True)
    try:main(parser.parse_args().action)
    except Exception as exc:raise SystemExit(type(exc).__name__+': '+str(exc))from None
