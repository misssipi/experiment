"""Concurrency/failure fixtures only; no network or actual model output."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from pathlib import Path
import tempfile
import unittest
from src.parallel_formal_ledger import Ledger,Stop,Pressure,AlreadyDone,dbopen

def policy(history='0'):
    return dict(history_formal_cny=history,history_stage_cny=history,providers={p:dict(cost_cap_cny='1',attempt_cap=50)for p in ('qianwen','deepseek_official')})
def requests(n=40):return [dict(request_id=str(i),provider='qianwen'if i%2 else 'deepseek_official')for i in range(n)]

class ParallelTests(unittest.TestCase):
    def test_pre_window_baseline_transfer_never_releases_cumulative_occupancy(self):
        import json
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'db';p=policy();p['providers']['deepseek_official']['cost_cap_cny']='4';ledger=Ledger(path,p,requests());ledger.balance('deepseek_official',D('342.55'));ledger.balance('deepseek_official',D('340.33'))
            ident=ledger.reserve('deepseek_official','0','model',1,D('.5'));ledger.success(ident,D('.01'),{},dict(request_id='0'))
            before=D(ledger.report()['providers']['deepseek_official']['used'])
            revised={**p,'history_formal_cny':'2.22','history_stage_cny':'2.22'}
            with dbopen(path)as db:
                db.execute("update balances set initial='340.33',debit='0'where provider='deepseek_official'")
                db.execute("update settings set v=?where k='policy'",(json.dumps(revised,sort_keys=True),))
            after=Ledger(path,revised,requests())
            self.assertGreaterEqual(D(after.report()['providers']['deepseek_official']['used'])+D(revised['history_formal_cny']),before)
            self.assertEqual(len(after.records()),1)
    def test_two_queues_share_global_atomic_history_ceiling(self):
        with tempfile.TemporaryDirectory()as tmp:
            p=policy('144.4');rr=requests();ledger=Ledger(Path(tmp)/'db',p,rr)
            def work(i):
                try:ledger.reserve(rr[i]['provider'],str(i),'model',1,D('.11'));return 1
                except (Stop,Pressure):return 0
            with ThreadPoolExecutor(max_workers=8)as pool:success=sum(pool.map(work,range(40)))
            self.assertEqual(success,5)
    def test_first_batch_http132_ceiling_includes_balance_reads(self):
        with tempfile.TemporaryDirectory()as tmp:
            p=policy();p['providers']['qianwen']['attempt_cap']=1000;ledger=Ledger(Path(tmp)/'db',p,requests())
            for i in range(132):
                a=ledger.reserve('qianwen',str(i),'balance',1,D(0));ledger.success(a,D(0),{},None)
            with self.assertRaises(Stop):ledger.reserve('qianwen','extra','balance',1,D(0))
    def test_both_provider_results_merge_then_frozen_score(self):
        from src.provider_cohort_merge import merge_cohort
        from scripts.score_protocol_v4 import score
        expected=[dict(provider=p,model=m,method='direct',sample_id='fixture')for p,m in [('qianwen','qwen3.7-flash-2026-07-15'),('deepseek_official','deepseek-flash')]]
        actual=[dict(**r,response_text='<<<ANSWER>>>\ntrue\n<<<END>>>')for r in expected]
        merged=merge_cohort(expected,actual[:1],actual[1:])
        sample=dict(sample_id='fixture',task_type='condition',group_id='fixture',rule_template_id='fixture',game_type='fixture',split='development')
        for row in merged:self.assertEqual(score([sample],[row],[dict(sample_id='fixture',answer=True)])['summary']['semantic_correct'],1)
        with self.assertRaises(ValueError):merge_cohort(expected,actual,actual[:1])
    def test_atomic_two_queues_cannot_exceed_provider_cost(self):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'db';pp=policy();rr=requests();Ledger(path,pp,rr)
            def work(i):
                ledger=Ledger(path,pp,rr);provider=rr[i]['provider']
                try:ledger.reserve(provider,str(i),'model',1,D('.11'));return 1
                except (Stop,Pressure):return 0
            with ThreadPoolExecutor(max_workers=8)as pool:results=list(pool.map(work,range(40)))
            r=Ledger(path,pp,rr).report()
            self.assertEqual(sum(results),18)
            self.assertTrue(all(D(v['used'])<=1 for v in r['providers'].values()))
    def test_history_formal_cap_is_cumulative(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy('144.99'),requests())
            with self.assertRaises(Stop):ledger.reserve('qianwen','1','model',1,D('.02'))
    def test_history_stage_cap_is_cumulative(self):
        with tempfile.TemporaryDirectory()as tmp:
            p=policy();p['history_stage_cny']='149.99';ledger=Ledger(Path(tmp)/'db',p,requests())
            with self.assertRaises(Stop):ledger.reserve('qianwen','1','model',1,D('.02'))
    def test_one_request_has_one_inflight_attempt(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy(),requests());ledger.reserve('qianwen','1','model',1,D('.1'))
            with self.assertRaisesRegex(Stop,'in-flight'):ledger.reserve('qianwen','1','model',1,D('.1'))
    def test_success_skipped_on_resume(self):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'db';p=policy();rr=requests();ledger=Ledger(path,p,rr)
            ident=ledger.reserve('qianwen','1','model',1,D('.1'));ledger.success(ident,D('.01'),{},dict(request_id='1'))
            resumed=Ledger(path,p,rr)
            with self.assertRaises(AlreadyDone):resumed.reserve('qianwen','1','model',1,D('.1'))
            self.assertEqual(len(resumed.records()),1)
    def test_failed_retry_is_counted_and_retained(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy(),requests())
            for _ in range(3):
                ident=ledger.reserve('qianwen','1','model',1,D('.1'));ledger.failure(ident,'fixture')
            with self.assertRaises(Stop):ledger.reserve('qianwen','1','model',1,D('.1'))
            self.assertEqual(D(ledger.report()['providers']['qianwen']['used']),D('.3'))
    def test_risk_hold_released_only_by_balance_checkpoint(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy(),requests());ledger.balance('deepseek_official',D(10))
            ident=ledger.reserve('deepseek_official','0','model',1,D('.5'));ledger.success(ident,D('.01'),{},dict(request_id='0'),True)
            self.assertEqual(D(ledger.report()['providers']['deepseek_official']['used']),D('.5'))
            ledger.balance('deepseek_official',D('9.8'))
            self.assertEqual(D(ledger.report()['providers']['deepseek_official']['used']),D('.2'))
    def test_balance_cannot_release_failed_reservation(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy(),requests());ledger.balance('deepseek_official',D(10))
            ident=ledger.reserve('deepseek_official','0','model',1,D('.3'));ledger.failure(ident,'fixture');ledger.balance('deepseek_official',D(10))
            self.assertEqual(D(ledger.report()['providers']['deepseek_official']['used']),D('.3'))
    def test_provider_stop_does_not_stop_other_queue(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy(),requests());ledger.stop('deepseek_official','fixture')
            with self.assertRaises(Stop):ledger.reserve('deepseek_official','0','model',1,D('.1'))
            ledger.reserve('qianwen','1','model',1,D('.1'))
    def test_global_stop_stops_both(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy(),requests());ledger.stop('global','fixture')
            for provider,k in [('qianwen','1'),('deepseek_official','0')]:
                with self.assertRaises(Stop):ledger.reserve(provider,k,'model',1,D('.1'))
    def test_metadata_counts_towards_network_attempts(self):
        with tempfile.TemporaryDirectory()as tmp:
            p=policy();p['providers']['deepseek_official']['attempt_cap']=1;ledger=Ledger(Path(tmp)/'db',p,requests())
            ident=ledger.reserve('deepseek_official','metadata','balance',1,D(0));ledger.success(ident,D(0),{},None)
            with self.assertRaises(Stop):ledger.reserve('deepseek_official','0','model',1,D('.1'))
    def test_topup_does_not_reset_budget(self):
        with tempfile.TemporaryDirectory()as tmp:
            ledger=Ledger(Path(tmp)/'db',policy(),requests());ledger.balance('deepseek_official',D(10))
            with self.assertRaises(Stop):ledger.balance('deepseek_official',D(11))
    def test_raw_provider_paths_do_not_collide(self):
        with tempfile.TemporaryDirectory()as tmp:
            from scripts.run_parallel_formal import rawsave
            a=Path(tmp)/'qianwen/attempt-1.json';b=Path(tmp)/'deepseek_official/attempt-1.json'
            rawsave(a,dict(fixture='A'));rawsave(b,dict(fixture='B'))
            self.assertNotEqual(a.read_text(),b.read_text())
            with self.assertRaises(FileExistsError):rawsave(a,{})

if __name__=='__main__':unittest.main()
