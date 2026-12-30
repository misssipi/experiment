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

class Ledger:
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
            if pc['attempts']>=pl['attempt_cap'] or total_attempts>=self.p.get('attempt_cap',6772):raise Stop('provider_or_global_attempt_limit')
            if batch==1:
                first=self._costs(db,1)
                if sum(c['attempts']for c in first.values())>=self.p.get('first_batch',{}).get('attempt_cap',132):raise Stop('first_batch132_attempt_limit')
                limits.append((sum((c['used']for c in first.values()),D(0))+reserve,D(self.p.get('first_batch',{}).get('cost_cap_cny',5)),'first_batch5_money'))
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
