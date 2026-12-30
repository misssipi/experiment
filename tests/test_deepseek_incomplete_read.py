"""Incomplete transport fixtures only: no network, Key, Gold or production writes."""
import unittest,tempfile,json,http.client
from pathlib import Path
from decimal import Decimal as D
from unittest.mock import patch
from scripts import run_deepseek_priority as ds
from scripts import run_formal_a_v4 as core
from src.shared_account_ledger import Ledger

class IncompleteReadTests(unittest.TestCase):
    def test_partial_failure_is_reserved_retry_is_saved_and_success_not_replayed(self):
        p,samples,full,active,kept=ds.load();row=active[0]
        with tempfile.TemporaryDirectory(dir=ds.ROOT,prefix='.offline-transport-fixture-') as tmp:
            out=Path(tmp);r=object.__new__(ds.Runner);r.p=p;r.samples=samples;r.keys={'deepseek_official':'fixture_key'}
            r.rate=lambda provider:None;r.ledger=Ledger(out/'ledger.sqlite3',p,[row]);r.ledger.balance('deepseek_official','200')
            raw=dict(id='synthetic-fixture',model='deepseek-flash',choices=[dict(finish_reason='stop',message=dict(content='<<<ANSWER>>>\ntrue\n<<<END>>>'))],usage=dict(prompt_tokens=100,completion_tokens=10,prompt_cache_hit_tokens=0,prompt_cache_miss_tokens=100))
            responses=[http.client.IncompleteRead(b'{"partial":',5),raw]
            with patch.object(core,'OUT',out),patch.object(ds.legacy,'OUT',out),patch.object(core.time,'sleep'),patch.object(ds.legacy,'https_transport',side_effect=responses) as transport:
                r.model(row,2)
                self.assertEqual(transport.call_count,2)
                from src.parallel_formal_ledger import AlreadyDone
                with self.assertRaises(AlreadyDone):r.model(row,2)
                self.assertEqual(transport.call_count,2)
            report=r.ledger.report();self.assertEqual(report['completed'],1);self.assertEqual(report['pending'],0)
            failure=json.loads((out/'raw/deepseek_official/failure-1.json').read_text(encoding='utf-8'))
            self.assertEqual(failure['error_type'],'IncompleteRead');self.assertTrue(failure['reservation_retained'])
            self.assertEqual(failure['partial_response']['text'],'{"partial":');self.assertFalse(failure['complete_model_response_available'])
            c=report['providers']['deepseek_official'];self.assertGreater(D(c['failed_unknown_reservation_cny']),D(0))
            self.assertEqual(D(c['used']),D(c['failed_unknown_reservation_cny'])+D(c['theoretical_success_cny']))
            self.assertTrue((out/'raw/deepseek_official/attempt-2.json').exists())

if __name__=='__main__':unittest.main()
