"""Gateway failure fixtures: no network, Gold, credentials or live writes."""
import unittest,tempfile,urllib.error,json
from pathlib import Path
from decimal import Decimal as D
from unittest.mock import patch
from scripts import run_deepseek_priority as ds
from scripts import run_formal_a_v4 as core
from src.shared_account_ledger import Ledger,Stop

class HTTP522Tests(unittest.TestCase):
    def exercise(self,statuses,success):
        p,samples,_,active,_=ds.load();row=active[0]
        errors=[urllib.error.HTTPError('https://fixture.invalid',status,'fixture',{},None) for status in statuses]
        raw=dict(id='synthetic-fixture',model='deepseek-flash',choices=[dict(finish_reason='stop',message=dict(content='<<<ANSWER>>>\ntrue\n<<<END>>>'))],usage=dict(prompt_tokens=100,completion_tokens=10,prompt_cache_hit_tokens=0,prompt_cache_miss_tokens=100))
        with tempfile.TemporaryDirectory(dir=ds.ROOT,prefix='.offline-522-fixture-') as tmp:
            out=Path(tmp);r=object.__new__(ds.Runner);r.p=p;r.samples=samples;r.keys={'deepseek_official':'fixture_key'}
            r.rate=lambda provider:None;r.ledger=Ledger(out/'ledger.sqlite3',p,[row]);r.ledger.balance('deepseek_official','200')
            with patch.object(core,'OUT',out),patch.object(ds.legacy,'OUT',out),patch.object(core.time,'sleep'),patch.object(ds.legacy,'https_transport',side_effect=errors+[raw]) as transport:
                if success:r.model(row,2)
                else:
                    with self.assertRaises(Stop):r.model(row,2)
                self.assertEqual(transport.call_count,len(statuses)+int(success))
            report=r.ledger.report();self.assertEqual(report['completed'],int(success));self.assertEqual(report['pending'],0)
            c=report['providers']['deepseek_official']
            self.assertGreater(D(c['failed_unknown_reservation_cny']),D(0))
            self.assertEqual(D(c['used']),D(c['failed_unknown_reservation_cny'])+D(c['theoretical_success_cny']))
            for i,status in enumerate(statuses,1):
                failure=json.loads((out/'raw/deepseek_official'/f'failure-{i}.json').read_text(encoding='utf-8'))
                self.assertEqual(failure['http_status'],status);self.assertTrue(failure['reservation_retained'])

    def test_522_then_success_preserves_unknown_reserve(self):self.exercise([522],True)
    def test_three_522_failures_still_stop(self):self.exercise([522,522,522],False)
    def test_401_is_never_retried(self):self.exercise([401],False)

if __name__=='__main__':unittest.main()
