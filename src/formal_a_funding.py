"""Funding methods appended by build_formal_a_ledger.py; not imported alone."""
# APPEND_TO_LEDGER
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
