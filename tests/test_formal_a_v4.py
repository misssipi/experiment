"""Pricing/funding/adapter fixtures only. No network, private Gold or paid calls."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import tempfile,unittest,json,threading
from src.formal_a_tariffs import QWEN,tier,theoretical_cost,reservation,engineering_stop
from src.formal_a_ledger import Ledger,Stop,AlreadyDone
from scripts import run_formal_a_v4 as run
from scripts.finalize_formal_a_v4 import readiness
from tests.test_parallel_formal import ParallelTests,policy,requests

class ExistingConcurrencyOnALedger(ParallelTests):
    def setUp(self):self.binding=patch('tests.test_parallel_formal.Ledger',Ledger);self.binding.start()
    def tearDown(self):self.binding.stop()

def usage(inp=1000,out=10,hit=0):return dict(prompt_tokens=inp,completion_tokens=out,prompt_tokens_details=dict(cached_tokens=hit))
class PriceTests(unittest.TestCase):
    def test_qwen_decimal_K_boundaries(self):
        for n,expected in [(32000,'.2'),(32001,'.6'),(256000,'.6'),(256001,'1.2')]:self.assertEqual(tier(QWEN,n)['input'],D(expected))
    def test_glm_boundary_prices_entire_request(self):
        self.assertEqual(tier('glm-5.1',32000)['input'],6);self.assertEqual(tier('glm-5.1',32001)['input'],8)
        c=theoretical_cost('glm-5.1','qianwen',usage(32001,10));self.assertEqual(D(c['theoretical_cny']),(D(32001)*8+280)/1000000)
    def test_qwen_low_tier_and_cache_discount(self):
        c=theoretical_cost(QWEN,'qianwen',usage(1000,10,500));self.assertEqual(D(c['theoretical_cny']),D('.000128'))
    def test_kimi_cache_and_glm_cache(self):
        for model,ip,op,cp in [('kimi-k2.6',D('6.5'),D(27),D('1.3')),('glm-5.1',D(6),D(24),D('1.2'))]:
            c=theoretical_cost(model,'qianwen',usage(1000,10,500));self.assertEqual(D(c['theoretical_cny']),(500*ip+500*cp+10*op)/1000000)
    def test_invalid_or_conflicting_cache_does_not_settle(self):
        for u in [usage(1,1,2),dict(usage(),prompt_cache_hit_tokens=100),dict(usage(),prompt_tokens_details=dict(cached_tokens=0,cache_creation_input_tokens=10))]:
            with self.assertRaises(ValueError):theoretical_cost(QWEN,'qianwen',u)
    def test_missing_cache_is_explicit_upper_estimate(self):
        c=theoretical_cost(QWEN,'qianwen',dict(prompt_tokens=1000,completion_tokens=10));self.assertFalse(c['cache_usage_known']);self.assertIn('upper',c['basis'])
    def test_unknown_model_or_provider_is_rejected(self):
        for m,p in [('other','qianwen'),(QWEN,'deepseek_official')]:
            with self.assertRaises(ValueError):theoretical_cost(m,p,usage())
    def test_bad_usage_types(self):
        for n in [True,-1,'10']:
            with self.assertRaises(ValueError):theoretical_cost(QWEN,'qianwen',usage(n,1))
    def test_official_peak_idle_and_cache_sum(self):
        u=dict(usage(1000,10,500),prompt_cache_hit_tokens=500,prompt_cache_miss_tokens=500)
        def epoch(h):return datetime(2026,12,14,h,tzinfo=timezone(timedelta(hours=8))).timestamp()
        peak=theoretical_cost('deepseek-flash','deepseek_official',u,epoch(10),epoch(10)+1,['2026-12-14'])
        idle=theoretical_cost('deepseek-flash','deepseek_official',u,epoch(20),epoch(20)+1,['2026-12-14'])
        self.assertEqual(D(peak['theoretical_cny']),2*D(idle['theoretical_cny']))
        self.assertEqual(peak['time_basis'],'verified_peak')
    def test_single_reserve_does_not_use_untriggered_tier(self):
        r=reservation(QWEN,dict(model=QWEN,messages=[dict(role='user',content='fixture')]))
        self.assertEqual(r['tier_input_max'],32000);self.assertLess(D(r['reserve_cny']),D('.01'))
    def test_all_format_failures_remain_score_failures(self):
        row=dict(model=QWEN,response_model=QWEN,usage=usage(),finish_reason='stop',response_text='<<<ANSWER>>>\nC\n<<<END>>>',monitor=dict(interpretable=False))
        for _ in range(25):self.assertIsNone(engineering_stop(row))
    def test_engineering_missing_content_still_stops(self):
        r=dict(model=QWEN,response_model=QWEN,usage=usage(),finish_reason='stop',response_text='')
        self.assertEqual(engineering_stop(r),'missing_response_content')

class FundingTests(unittest.TestCase):
    def make(self,tmp):
        p=policy();p.update(rolling_funding=True,funding_review_every_qianwen_attempts=50,qianwen_minimum_balance_cny='1');return Ledger(Path(tmp)/'db',p,requests())
    def test_small_balance_can_start_below_full_run_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','1.15');a=l.reserve('qianwen','1','model',2,'.1');l.success(a,'.001',{},dict(request_id='1'))
            self.assertEqual(D(l.report()['providers']['qianwen']['settled']),D('.001'));self.assertEqual(D(l.funding_report('qianwen')['estimated_available_lower_cny']),D('1.149'))
    def test_balance_safety_floor_prevents_next_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','1.05')
            with self.assertRaisesRegex(Stop,'funding_insufficient_next_request'):l.reserve('qianwen','1','model',2,'.1')
    def test_reservation_released_on_actual_usage_settlement(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','1.20');a=l.reserve('qianwen','1','model',2,'.15');l.success(a,'.001',{},dict(request_id='1'))
            l.reserve('qianwen','3','model',2,'.15')
    def test_failed_unknown_reserve_never_released_by_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','2');a=l.reserve('qianwen','1','model',2,'.1');l.failure(a,'unknown');l.balance('qianwen','2')
            self.assertEqual(D(l.report()['providers']['qianwen']['settled']),D('.1'));self.assertEqual(D(l.funding_report('qianwen')['estimated_available_lower_cny']),D('1.9'))
    def test_topup_preserves_cumulative_debit_and_hard_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','2');l.balance('qianwen','1.8')
            with self.assertRaises(Stop):l.balance('qianwen','3')
            l.balance('qianwen','3',allow_increase=True);l.balance('qianwen','2.9')
            self.assertEqual(D(l.report()['providers']['qianwen']['debit']),D('.3'))
    def test_concurrent_admission_preserves_funding_floor(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','1.25')
            def f(i):
                try:l.reserve('qianwen',str(i),'model',2,'.1');return 1
                except Stop:return 0
            with ThreadPoolExecutor(max_workers=8) as pool:n=sum(pool.map(f,range(1,20,2)))
            self.assertEqual(n,2)
    def test_snapshot_cannot_be_replayed_to_release_risk(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','2',evidence_key='same');a=l.reserve('qianwen','1','model',2,'.1');l.success(a,'.01',{},dict(request_id='1'));l.balance('qianwen','2',evidence_key='same')
            self.assertEqual(D(l.funding_report('qianwen')['estimated_available_lower_cny']),D('1.99'))
    def test_success_cannot_be_reclassified_as_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','2');a=l.reserve('qianwen','1','model',2,'.1');l.success(a,'.01',{},dict(request_id='1'))
            with self.assertRaises(Stop):l.failure(a,'late_exception')
            c=l.report()['providers']['qianwen'];self.assertEqual(D(c['theoretical_success_cny']),D('.01'));self.assertEqual(D(c['failed_unknown_reservation_cny']),D(0))
    def test_unknown_fee_and_success_theory_are_separate_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','2');a=l.reserve('qianwen','1','model',2,'.1');l.failure(a,'unknown');b=l.reserve('qianwen','3','model',2,'.1');l.success(b,'.001',{},dict(request_id='3'))
            c=l.report()['providers']['qianwen'];self.assertEqual(D(c['theoretical_success_cny']),D('.001'));self.assertEqual(D(c['failed_unknown_reservation_cny']),D('.1'))
    def test_fresh_unchanged_balance_keeps_unbilled_theoretical_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            l=self.make(tmp);l.balance('qianwen','2',evidence_key='first');a=l.reserve('qianwen','1','model',2,'.1');l.success(a,'.01',{},dict(request_id='1'));l.balance('qianwen','2',evidence_key='fresh')
            self.assertEqual(D(l.funding_report('qianwen')['estimated_available_lower_cny']),D('1.99'))

class AdapterTests(unittest.TestCase):
    def test_full_A_manifest(self):
        from src.provider_cohort_merge import identity
        p,ss,rr,kept=run.load();self.assertEqual((len(rr),len(kept)),(6120,174));self.assertEqual(len(ss),1049)
        self.assertFalse({identity(r) for r in rr}&{identity(r) for r in kept});self.assertEqual(p['attempt_cap'],7233)
    def test_no_authorization_no_keys_or_calls(self):
        with patch.object(run,'Runner') as runner:
            with self.assertRaises(Stop):run.main(True)
            runner.assert_not_called()
    def test_partial_prevents_gold_pipeline(self):
        self.assertFalse(readiness([],[],[],0,[]));self.assertFalse(readiness([{}],[],[],1,[]))
    def test_actual_incomplete_finalizer_reads_no_gold(self):
        import sqlite3
        from scripts import finalize_formal_a_v4 as finalize
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            db=sqlite3.connect(root/'calls.sqlite3');db.executescript('create table attempts(status text);create table requests(state text,record text,idx integer);create table stops(scope text,reason text,stamp real);');db.close()
            original=Path.read_text
            def guarded(path,*args,**kwargs):
                if 'private_gold' in str(path):raise AssertionError('Premature private read')
                return original(path,*args,**kwargs)
            with patch.object(finalize,'OUT',root),patch.object(Path,'read_text',guarded):self.assertFalse(finalize.main())
            self.assertFalse(json.loads((root/'incomplete_audit.json').read_text())['gold_read'])
    def test_manifest_rows_and_original_matrix_unchanged(self):
        original=run.rows(run.ROOT/'configs/formal_v1_provider_v2/cohort_requests.jsonl');current=run.rows(run.ROOT/'configs/formal_a_v4/cohort_requests.jsonl')
        self.assertEqual(original,current)
        cells={}
        for r in current:cells.setdefault((r['model'],r['method']),set()).add(r['sample_id'])
        self.assertEqual(len(cells),6);self.assertTrue(all(len(v)==1049 for v in cells.values()));self.assertTrue(all(v==next(iter(cells.values())) for v in cells.values()))
    def test_actual_first_batch_cap160_includes_metadata(self):
        p=run.read(run.CFG)
        with tempfile.TemporaryDirectory() as tmp:
            l=Ledger(Path(tmp)/'db',p,[])
            for i in range(160):
                a=l.reserve('deepseek_official',str(i),'balance',1,D(0));l.success(a,D(0),{},None)
            with self.assertRaisesRegex(Stop,'first_batch_attempt_limit'):l.reserve('deepseek_official','extra','balance',1,D(0))
    def test_model_fixture_settles_low_tariff_and_never_replays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=policy();p['providers']={'qianwen':dict(cost_cap_cny='1',attempt_cap=10)};p['verified_nonholiday_dates']=[]
            r=dict(request_id='fixture',provider='qianwen',model=QWEN,method='direct',sample_id='fixture',messages=[dict(role='user',content='fixture')],base_url='https://maas.qianwenaiapi.com/compatible-mode/v1',prompt_version='fixture',stage='formal',cohort_id='fixture',advertised_version=QWEN)
            runner=object.__new__(run.Runner);runner.ledger=Ledger(root/'db',p,[r]);runner.p=p;runner.keys={'qianwen':'fixture_key'};runner.samples={'fixture':dict(sample_id='fixture',task_type='subject',participants=['C','Z'])};runner.rate=lambda provider:None
            response=dict(model=QWEN,usage=usage(),choices=[dict(finish_reason='stop',message=dict(content='<<<ANSWER>>>\nC\n<<<END>>>'))])
            with patch.object(run,'ROOT',root),patch.object(run,'OUT',root/'raw_fixture'),patch.object(run.legacy,'https_transport',return_value=response) as transport:
                runner.model(r,2)
                with self.assertRaises(AlreadyDone):runner.model(r,2)
                self.assertEqual(transport.call_count,1)
            row=runner.ledger.records()[0];self.assertFalse(row['monitor']['interpretable']);self.assertEqual(D(row['billing']['theoretical_cny']),D('.000208'))
            self.assertEqual(D(runner.ledger.report()['providers']['qianwen']['settled']),D('.000208'))

if __name__=='__main__':unittest.main()
