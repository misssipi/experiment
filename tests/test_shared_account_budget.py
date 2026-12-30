"""Shared-account budget attribution fixtures; no network, Key or Gold access."""
import unittest,tempfile,io,json
from pathlib import Path
from decimal import Decimal as D
from unittest.mock import patch,MagicMock
from src.shared_account_ledger import Ledger,Stop
from tests.test_parallel_formal import policy,requests
from scripts import run_deepseek_priority as ds
class SharedTests(unittest.TestCase):
    def make(self,tmp):
        p=policy();p.update(shared_account=True,rolling_funding=True,shared_account_minimum_cash_cny='1');p['providers']['deepseek_official']['cost_cap_cny']='100'
        return Ledger(Path(tmp)/'db',p,requests())
    def test_other_project_debit_is_not_project_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('deepseek_official','200');a=l.reserve('deepseek_official','0','model',2,'.1');l.success(a,'.001',{},dict(request_id='0'));l.balance('deepseek_official','120')
            c=l.report()['providers']['deepseek_official'];self.assertEqual(D(c['used']),D('.001'));self.assertEqual(D(c['debit']),D(80));l.reserve('deepseek_official','2','model',2,'.1')
    def test_low_real_funds_still_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('deepseek_official','0.5')
            with self.assertRaisesRegex(Stop,'funding_insufficient_next_batch'):l.reserve('deepseek_official','0','model',2,'.1')
    def test_project_failure_reserve_never_released(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('deepseek_official','200');a=l.reserve('deepseek_official','0','model',2,'.1');l.failure(a,'unknown');l.balance('deepseek_official','120')
            self.assertEqual(D(l.report()['providers']['deepseek_official']['used']),D('.1'))
    def test_success_releases_risk_reserve_to_token_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('deepseek_official','200');a=l.reserve('deepseek_official','0','model',2,'.5');l.success(a,'.001',{},dict(request_id='0'),True)
            c=l.report()['providers']['deepseek_official'];self.assertEqual(D(c['used']),D('.001'));self.assertEqual(D(c['holds']),D(0))
    def test_account_increase_does_not_reset_project_spending(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('deepseek_official','200');a=l.reserve('deepseek_official','0','model',2,'.1');l.success(a,'.001',{},dict(request_id='0'));l.balance('deepseek_official','250')
            self.assertEqual(D(l.report()['providers']['deepseek_official']['used']),D('.001'))
    def test_global_project_cap_remains_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=policy('144.95');p['rolling_funding']=True;p['shared_account_minimum_cash_cny']='1';l=Ledger(Path(tmp)/'db',p,requests());l.balance('deepseek_official','200')
            with self.assertRaises(Stop):l.reserve('deepseek_official','0','model',2,'.1')
    def test_balance_checkpoint_accepts_large_external_drop(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('deepseek_official','200');r=object.__new__(ds.Runner);r.ledger=l;r.keys={'deepseek_official':'fixture_key'};r.p=l.p;r.rate=lambda provider:None
            raw=dict(is_available=True,balance_infos=[dict(currency='CNY',total_balance='100.00')]);ctx=MagicMock();ctx.__enter__.return_value=io.StringIO(json.dumps(raw));opener=MagicMock();opener.open.return_value=ctx
            with patch.object(ds,'OUT',Path(tmp)),patch.object(ds.legacy,'OUT',Path(tmp)),patch('urllib.request.build_opener',return_value=opener):r.check_balance(2,'fixture')
            self.assertEqual(D(l.report()['providers']['deepseek_official']['used']),D(0));self.assertEqual(l.report()['stops'],[])
if __name__=='__main__':unittest.main()
