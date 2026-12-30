"""DS order amendment fixtures; no API calls, no private Gold reads."""
from pathlib import Path
from unittest.mock import patch
import tempfile,unittest,sqlite3
from scripts import run_deepseek_priority as ds
from src.parallel_formal_ledger import Stop
class PriorityTests(unittest.TestCase):
    def test_active_scope_and_first_batch_are_only_official(self):
        p,samples,full,active,kept=ds.load()
        self.assertEqual((len(full),len(active),len(kept)),(6120,2084,174))
        self.assertTrue(all(r['provider']=='deepseek_official' for r in full[:120]))
        self.assertTrue(all(r['model']=='deepseek-flash' for r in active))
        self.assertEqual(p['attempt_cap'],7233);self.assertEqual(p['providers']['deepseek_official']['attempt_cap'],2793)
    def test_constructor_reads_only_official_credential(self):
        p,samples,full,active,kept=ds.load()
        with tempfile.TemporaryDirectory() as tmp,patch.object(ds,'GLOBAL_DB',Path(tmp)/'db'),patch.object(ds,'credentials',return_value='fixture_key') as credential:
            runner=ds.Runner(p,samples,full[:2],active[:2],kept)
            self.assertEqual(set(runner.keys),{'deepseek_official'});credential.assert_called_once_with(ds.ROOT,'deepseek_official')
    def test_forbidden_provider_never_reaches_transport(self):
        runner=object.__new__(ds.Runner)
        with patch.object(ds.core.Runner,'model') as transport:
            with self.assertRaises(Stop):runner.model(dict(provider='qianwen',model='glm-5.1'),1)
            transport.assert_not_called()
    def test_shared_global_ledger_contains_counted_startup_only(self):
        db=sqlite3.connect(ds.GLOBAL_DB.as_uri()+'?mode=ro',uri=True)
        try:
            actual=db.execute('select provider,kind,status from attempts').fetchall()
            self.assertEqual(actual,[('deepseek_official','balance','success')]);self.assertEqual(db.execute("select count(*) from attempts where status='pending'").fetchone()[0],0)
            self.assertEqual(db.execute('select count(*) from requests').fetchone()[0],6120)
        finally:db.close()
if __name__=='__main__':unittest.main()
