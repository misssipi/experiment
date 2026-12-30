import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_development_v02 import build_records
from audit_benchmark import ledger
from evaluate import score

class ProtocolTests(unittest.TestCase):
    def test_counts_and_ledger_independence(self):
        rows,gold,ids=build_records()
        self.assertEqual((len(rows),len(ids)),(48,12))
        for r,g in zip(rows,gold):
            if r['task_type']=='combined':
                result=ledger(r['game_type'],r['game_state']);result.pop('component')
                self.assertEqual(g['answer'],result)
        self.assertGreater(len({tuple(g['answer']['rule_ids']) for g in gold if 'rule_ids' in g['answer']}),1)
    def test_condition_booleans_strict(self):
        gold=[dict(sample_id='s',answer={'active':True})]
        self.assertEqual(score([dict(sample_id='s',answer={'active':True})],gold)['correct'],1)
        self.assertEqual(score([dict(sample_id='s',answer={'active':1})],gold)['invalid'],1)

if __name__=='__main__': unittest.main()
