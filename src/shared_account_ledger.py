"""Project-only budget attribution for an explicitly shared provider account."""
from decimal import Decimal as D
from src.formal_a_ledger import Ledger as PreviousLedger,dbopen,Stop
class Ledger(PreviousLedger):
    def _costs(self,db,batch=None):
        result=super()._costs(db,batch)
        for c in result.values():
            # Account-wide debit is AUDIT ONLY. Unknown failed project requests
            # retain their reserves in settled; pending requests stay reserved.
            c['shared_account_debit_audit_only']=c['debit']
            c['holds']=D(0)
            c['used']=c['settled']+c['pending']
        return result
    def success(self,ident,cost,usage,record,risk_hold=False):
        # Settle the temporary reservation to actual token tariff immediately.
        return super().success(ident,cost,usage,record,risk_hold=False)
    def balance(self,provider,value,evidence='shared_account_GET',evidence_key=None,allow_increase=False):
        # Increases/decreases may be other projects or operator funding. Neither
        # changes this project's cumulative cost/attempt counts.
        return super().balance(provider,value,evidence,evidence_key,allow_increase=True)
    def _funding_check(self,db,provider,cost,reserve):
        if provider!='deepseek_official':raise Stop('Only official DeepSeek is authorized')
        s=db.execute('select * from funding_snapshots where provider=? order by id desc limit 1',(provider,)).fetchone()
        if not s:raise Stop('Current account funding snapshot required')
        success=sum((D(r[0]) for r in db.execute("select charged from attempts where provider=? and status='success' and charged is not null",(provider,))),D(0))
        failures=sum((D(r[0]) for r in db.execute("select reserved from attempts where provider=? and status like 'error_%'",(provider,))),D(0))
        available=D(s['amount'])-max(D(0),success-D(s['success_base']))-failures-cost['pending']
        if available-reserve<D(self.p.get('shared_account_minimum_cash_cny','1')):raise Stop('funding_insufficient_next_batch')
    def funding_report(self,provider):
        with dbopen(self.path) as db:
            s=db.execute('select * from funding_snapshots where provider=? order by id desc limit 1',(provider,)).fetchone()
            if not s:return dict(balance_status='unknown')
            cost=self._costs(db)[provider]
            success=sum((D(r[0]) for r in db.execute("select charged from attempts where provider=? and status='success' and charged is not null",(provider,))),D(0))
            failures=sum((D(r[0]) for r in db.execute("select reserved from attempts where provider=? and status like 'error_%'",(provider,))),D(0))
            available=D(s['amount'])-max(D(0),success-D(s['success_base']))-failures-cost['pending']
            return dict(last_observed_cny=s['amount'],observed_epoch=s['stamp'],estimated_available_lower_cny=str(available),
                shared_account_debit_audit_only=str(cost['debit']),account_debit_is_project_cost=False,real_time_balance_known=False)
