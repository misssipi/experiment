# Independent operation revision; original source retained.
"""Durable two-provider dispatch ledger. All ceilings reserve under BEGIN IMMEDIATE.

No oracle, scoring, or model transport imports. Unknown attempts retain reserves;
successful DeepSeek calls retain a risk hold until a balance checkpoint settles it.
"""
from contextlib import contextmanager
from decimal import Decimal as D
import json
from pathlib import Path
import sqlite3
import time

from src.parallel_formal_ledger import Stop,Pressure,AlreadyDone

@contextmanager
def dbopen(path):
    db=sqlite3.connect(path,timeout=30);db.row_factory=sqlite3.Row
    try:
        with db:yield db
    finally:db.close()

class CoreLedger:
    def __init__(self,path,policy,requests):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.p=policy
        with dbopen(self.path)as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
            CREATE TABLE IF NOT EXISTS requests(k TEXT PRIMARY KEY,provider TEXT,idx INTEGER,batch INTEGER,state TEXT,record TEXT);
            CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY,request_key TEXT,provider TEXT,kind TEXT,batch INTEGER,reserved TEXT,charged TEXT,hold TEXT,status TEXT,stamp REAL,usage TEXT);
            CREATE TABLE IF NOT EXISTS balances(provider TEXT PRIMARY KEY,initial TEXT,last TEXT,debit TEXT);
            CREATE TABLE IF NOT EXISTS stops(scope TEXT PRIMARY KEY,reason TEXT,stamp REAL);''')
            encoded=json.dumps(policy,sort_keys=True)
            old=db.execute("select v from settings where k='policy'").fetchone()
            if old and old[0]!=encoded:raise Stop('Existing ledger belongs to a different policy')
            db.execute("insert or ignore into settings values('policy',?)",(encoded,))
            for i,r in enumerate(requests):
                db.execute('insert or ignore into requests values(?,?,?,?,?,NULL)',(r['request_id'],r['provider'],i,1 if i<120 else 2,'queued'))

    def _costs(self,db,batch=None):
        out={}
        for provider in self.p['providers']:
            rr=db.execute('select *from attempts where provider=?'+(' and batch=1'if batch==1 else ''),(provider,)).fetchall()
            settled=sum((D(r['charged']if r['charged']is not None else r['reserved'])for r in rr if r['status']!='pending'),D(0))
            pending=sum((D(r['reserved'])for r in rr if r['status']=='pending'),D(0))
            holds=sum((D(r['hold'])for r in rr if r['status']=='success'),D(0))
            bal=db.execute('select debit from balances where provider=?',(provider,)).fetchone()
            debit=D(bal[0])if bal else D(0)
            # Balance first-batch checks stop before batch2, so this floor is safe
            # for either the first-batch or full-run scope.
            out[provider]=dict(settled=settled,pending=pending,holds=holds,debit=debit,
                used=max(settled,debit)+pending+holds,attempts=len(rr))
        return out

    def stop(self,scope,reason):
        with dbopen(self.path)as db:db.execute('insert or ignore into stops values(?,?,?)',(scope,reason,time.time()))

    def reserve(self,provider,request_key,kind,batch,reserve):
        reserve=D(reserve)
        with dbopen(self.path)as db:
            db.execute('begin immediate')
            stop=db.execute('select *from stops where scope in (?,?)',('global',provider)).fetchone()
            if stop:raise Stop(stop['reason'])
            if kind=='model':
                row=db.execute('select state from requests where k=?',(request_key,)).fetchone()
                if not row:raise Stop('Unknown request')
                if row[0]=='success':raise AlreadyDone(request_key)
                if row[0]=='pending':raise Stop('Unresolved in-flight request; no silent replay')
                prior=db.execute("select count(*)from attempts where request_key=?and kind='model'",(request_key,)).fetchone()[0]
                if prior>=3:raise Stop('Per-request three-attempt limit')
            costs=self._costs(db);pc=costs[provider];total=sum((c['used']for c in costs.values()),D(0))
            pl=self.p['providers'][provider]
            total_attempts=sum(c['attempts']for c in costs.values())
            if kind=='model' and provider in self.p.get('model_attempt_caps',{}):
                count=db.execute("select count(*) from attempts where provider=? and kind='model'",(provider,)).fetchone()[0]
                if count>=self.p['model_attempt_caps'][provider]:raise Stop('model_attempt_cap')
            if kind!='model' and 'metadata_attempt_cap' in self.p:
                count=db.execute("select count(*) from attempts where kind!='model'").fetchone()[0]
                if count>=self.p['metadata_attempt_cap']:raise Stop('metadata_attempt_cap')
            limits=[(pc['used']+reserve,D(pl['cost_cap_cny']),'provider_money'),
                (total+reserve+D(self.p['history_formal_cny']),D(self.p.get('formal_cumulative_cap_cny',145)),'global_formal_money'),
                (total+reserve+D(self.p['history_stage_cny']),D(self.p.get('stage_cumulative_cap_cny',150)),'global_stage_money')]
            if kind=='model' and self.p.get('rolling_funding'):
                self._funding_check(db,provider,pc,reserve)
            if pc['attempts']>=pl['attempt_cap'] or total_attempts>=self.p.get('attempt_cap',6772):raise Stop('provider_or_global_attempt_limit')
            if batch==1:
                first=self._costs(db,1)
                if sum(c['attempts']for c in first.values())>=self.p.get('first_batch',{}).get('attempt_cap',132):raise Stop('first_batch_attempt_limit')
                limits.append((sum((c['used']for c in first.values()),D(0))+reserve,D(self.p.get('first_batch',{}).get('cost_cap_cny',5)),'first_batch_money_limit'))
            for value,cap,reason in limits:
                if value>cap:
                    if any(c['holds']or c['pending']for c in costs.values()):raise Pressure(reason)
                    raise Stop(reason)
            ident=db.execute('insert into attempts(request_key,provider,kind,batch,reserved,hold,status,stamp)values(?,?,?,?,?,?,?,?)',
                (request_key,provider,kind,batch,str(reserve),'0','pending',time.time())).lastrowid
            if kind=='model':db.execute("update requests set state='pending'where k=?",(request_key,))
            return ident

    def success(self,ident,cost,usage,record,risk_hold=False):
        cost=D(cost)
        with dbopen(self.path)as db:
            db.execute('begin immediate');r=db.execute('select *from attempts where id=?',(ident,)).fetchone()
            if not r or r['status']!='pending':raise Stop('Attempt already settled')
            if cost>D(r['reserved']):raise Stop('Usage exceeds prepaid reservation; retain pending')
            hold=max(D(0),D(r['reserved'])-cost)if risk_hold else D(0)
            db.execute("update attempts set charged=?,hold=?,status='success',usage=?where id=?",(str(cost),str(hold),json.dumps(usage),ident))
            if r['kind']=='model':db.execute("update requests set state='success',record=?where k=?",(json.dumps(record,ensure_ascii=False),r['request_key']))

    def failure(self,ident,error):
        with dbopen(self.path)as db:
            r=db.execute('select *from attempts where id=?',(ident,)).fetchone()
            if not r or r['status']!='pending':raise Stop('Unknown failed attempt')
            db.execute("update attempts set status=?where id=?",('error_'+error,ident))
            if r['kind']=='model':db.execute("update requests set state='queued'where k=?",(r['request_key'],))

    def balance(self,provider,value):
        value=D(value)
        with dbopen(self.path)as db:
            db.execute('begin immediate')
            old=db.execute('select *from balances where provider=?',(provider,)).fetchone()
            if old:
                if value>D(old['last']):raise Stop('Balance increased; topup/activity needs review, no budget reset')
                debit=max(D(old['debit']),D(old['initial'])-value)
                db.execute('update balances set last=?,debit=?where provider=?',(str(value),str(debit),provider))
            else:db.execute('insert into balances values(?,?,?,?)',(provider,str(value),str(value),'0'))
            # Reconcile current financial holds, NEVER old failed/unknown reserves.
            db.execute("update attempts set hold='0'where provider=?and status='success'",(provider,))

    def records(self):
        with dbopen(self.path)as db:return [json.loads(r[0])for r in db.execute("select record from requests where state='success'order by idx")]

    def report(self):
        with dbopen(self.path)as db:
            costs=self._costs(db)
            return dict(providers={k:{n:str(v)if isinstance(v,D)else v for n,v in c.items()}for k,c in costs.items()},
                completed=db.execute("select count(*)from requests where state='success'").fetchone()[0],
                pending=db.execute("select count(*)from attempts where status='pending'").fetchone()[0],
                stops=[dict(r)for r in db.execute('select *from stops')])


class Ledger(CoreLedger):
    def __init__(self,path,policy,requests):
        super().__init__(path,policy,requests)
        with dbopen(self.path) as db:
            db.execute('''create table if not exists funding_snapshots(
              id integer primary key,provider text,amount text,success_base text,
              attempts_base integer,stamp real,evidence text,evidence_key text unique)''')

    def failure(self,ident,error):
        with dbopen(self.path) as db:
            db.execute('begin immediate');r=db.execute('select * from attempts where id=?',(ident,)).fetchone()
            if not r or r['status']!='pending':raise Stop('Attempt already settled or unknown')
            db.execute('update attempts set status=? where id=?',('error_'+error,ident))
            if r['kind']=='model':db.execute("update requests set state='queued' where k=?",(r['request_key'],))

    def report(self):
        report=super().report()
        with dbopen(self.path) as db:
            for provider,c in report['providers'].items():
                success=sum((D(r[0]) for r in db.execute("select charged from attempts where provider=? and status='success' and charged is not null",(provider,))),D(0))
                unknown=sum((D(r[0]) for r in db.execute("select reserved from attempts where provider=? and status like 'error_%'",(provider,))),D(0))
                c.update(theoretical_success_cny=str(success),failed_unknown_reservation_cny=str(unknown),
                    pending_reservation_cny=c['pending'],successful_risk_hold_cny=c['holds'],actual_account_debit_cny=c['debit'],
                    conservative_occupancy_cny=c['used'],legacy_settled_field_note='successful theoretical + unresolved failure reserve, NOT an actual invoice')
        return report

    def _funding_check(self,db,provider,cost,reserve):
        s=db.execute('select * from funding_snapshots where provider=? order by id desc limit 1',(provider,)).fetchone()
        if not s:raise Stop('funding_snapshot_required')
        if provider=='qianwen' and cost['attempts']-s['attempts_base']>=self.p['funding_review_every_qianwen_attempts']:
            raise Stop('funding_snapshot_refresh_required')
        # A fresh unchanged balance can reflect delayed billing. Never forget
        # successful theoretical costs merely because a new snapshot arrived.
        available=D(s['amount'])+cost['debit']-cost['used']
        minimum=D(self.p.get('qianwen_minimum_balance_cny','1')) if provider=='qianwen' else D(0)
        if available-reserve<minimum:raise Stop('funding_insufficient_next_request')

    def balance(self,provider,value,evidence='actual_provider_GET',evidence_key=None,allow_increase=False):
        value=D(value)
        if not value.is_finite() or value<0:raise Stop('Invalid balance observation')
        evidence_key=evidence_key or str(time.time_ns())
        with dbopen(self.path) as db:
            db.execute('begin immediate')
            if db.execute('select 1 from funding_snapshots where evidence_key=?',(evidence_key,)).fetchone():return
            old=db.execute('select * from balances where provider=?',(provider,)).fetchone()
            if old:
                if value>D(old['last']) and not allow_increase:raise Stop('funding_balance_increase_review_required')
                # Sum positive debit segments; a reviewed topup NEVER resets debit.
                debit=D(old['debit'])+max(D(0),D(old['last'])-value)
                db.execute('update balances set last=?,debit=? where provider=?',(str(value),str(debit),provider))
            else:db.execute('insert into balances values(?,?,?,?)',(provider,str(value),str(value),'0'))
            success=sum((D(r[0]) for r in db.execute("select charged from attempts where provider=? and status='success' and charged is not null",(provider,))),D(0))
            n=db.execute('select count(*) from attempts where provider=?',(provider,)).fetchone()[0]
            db.execute('insert into funding_snapshots(provider,amount,success_base,attempts_base,stamp,evidence,evidence_key) values(?,?,?,?,?,?,?)',(provider,str(value),str(success),n,time.time(),evidence,evidence_key))
            db.execute("update attempts set hold='0' where provider=? and status='success'",(provider,))

    def funding_report(self,provider):
        with dbopen(self.path) as db:
            s=db.execute('select * from funding_snapshots where provider=? order by id desc limit 1',(provider,)).fetchone()
            if not s:return dict(balance_status='unknown')
            cost=self._costs(db)[provider]
            lower=D(s['amount'])+cost['debit']-cost['used']
            return dict(last_observed_cny=s['amount'],observed_epoch=s['stamp'],evidence=s['evidence'],estimated_available_lower_cny=str(lower),
                attempts_since_observation=cost['attempts']-s['attempts_base'],real_time_balance_known=False)
