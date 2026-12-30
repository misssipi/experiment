"""Changed adapter tests and original ledger fixtures against the new ledger."""
import unittest,tempfile,json
from unittest.mock import patch
from pathlib import Path
from decimal import Decimal as D
from src.formal_revision_ledger import Ledger,Stop
from tests.test_parallel_formal import ParallelTests,policy,requests
from scripts import run_formal_revision_v3 as adapter

class RevisedLedgerRegression(ParallelTests):
    def setUp(self):
        self.binding=patch('tests.test_parallel_formal.Ledger',Ledger);self.binding.start()
    def tearDown(self):self.binding.stop()

class AdapterTests(unittest.TestCase):
    def test_disabled_revision_rejected_before_keys_or_transport(self):
        with patch.object(adapter,'Runner') as runner:
            with self.assertRaises(Stop):adapter.main(True)
            runner.assert_not_called()
    def test_manifest_counts_and_no_duplicate_completed_identity(self):
        from scripts.prepare_formal_revision_v3 import identity
        p,ss,rr,kept=adapter.load();self.assertEqual(len(rr),4680);self.assertEqual(len(kept),116)
        self.assertFalse({identity(r) for r in rr}&{identity(r) for r in kept})
        self.assertEqual(len({r['request_id'] for r in rr}),len(rr))
    def test_configurable_metadata_and_model_caps(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=policy();p.update(model_attempt_caps=dict(deepseek_official=1),metadata_attempt_cap=1)
            l=Ledger(Path(tmp)/'db',p,requests());a=l.reserve('deepseek_official','0','model',2,D('.01'));l.success(a,D('.01'),{},dict(request_id='0'))
            with self.assertRaisesRegex(Stop,'model_attempt_cap'):l.reserve('deepseek_official','2','model',2,D('.01'))
            a=l.reserve('deepseek_official','balance','balance',2,D(0));l.success(a,D(0),{},None)
            with self.assertRaisesRegex(Stop,'metadata_attempt_cap'):l.reserve('deepseek_official','balance2','balance',2,D(0))
    def test_configurable_total_attempt_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=policy();p['attempt_cap']=1;l=Ledger(Path(tmp)/'db',p,requests())
            a=l.reserve('qianwen','1','model',2,D('.01'));l.success(a,D('.01'),{},dict(request_id='1'))
            with self.assertRaises(Stop):l.reserve('deepseek_official','0','model',2,D('.01'))
    def test_structural_whitelist_and_all_bins(self):
        from scripts.prepare_formal_revision_v3 import read
        r=read('results/formal_revision_v3_preflight/structural_coverage.json');self.assertTrue(r['all_structural_bins_present']);self.assertEqual(r['frozen_paths_rechecked'],44)
        m=read('configs/formal_revision_v3/structural_metadata.json')
        for v in m.values():self.assertEqual(set(v),{'dependency_depth','payoff_atom_count','conditional_rule_count','interaction_types','cross_participant_dependency_edge_count'})
if __name__=='__main__':unittest.main()
