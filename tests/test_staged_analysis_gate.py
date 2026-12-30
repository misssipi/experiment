"""No real Gold/response reads: prove analysis stays behind collection gates."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import analyze_staged24 as analysis
from src.answer_protocol import score_one


class AnalysisGateTests(unittest.TestCase):
    def test_23_received_cannot_score(self):
        accesses=[]
        def read(path):
            accesses.append(path.name)
            return dict(received=23)
        with patch.object(analysis,'verify_candidate'),patch.object(analysis,'read',read):
            with self.assertRaises(AssertionError):analysis.require_complete()
        self.assertEqual(accesses,['collection_complete.json'])

    def test_worker_failure_cannot_score(self):
        accesses=[]
        def read(path):
            accesses.append(path.name)
            return dict(received=24) if path.name=='collection_complete.json' else dict(exit_code=1)
        with patch.object(analysis,'verify_candidate'),patch.object(analysis,'read',read):
            with self.assertRaises(AssertionError):analysis.require_complete()
        self.assertNotIn('gold12.jsonl',accesses)
        self.assertEqual(accesses[-1],'worker_exit.json')

    def test_active_authorization_cannot_score(self):
        inputs={'collection_complete.json':dict(received=24),'worker_exit.json':dict(exit_code=0),
                'runtime_shutdown.json':dict(stopped=True),'execution_authorization.json':dict(enabled=True)}
        accesses=[]
        def read(path):
            accesses.append(path.name)
            return inputs[path.name]
        with patch.object(analysis,'verify_candidate'),patch.object(analysis,'read',read),patch('pathlib.Path.exists',return_value=False):
            with self.assertRaises(AssertionError):analysis.require_complete()
        self.assertEqual(accesses[-1],'execution_authorization.json')

    def test_unchanged_scorer_requires_exact_all_participants_and_protocol(self):
        sample=dict(task_type='combined',participants=['A','B'])
        expected={'A':'1/3','B':'-2'}
        self.assertTrue(score_one(sample,'{"answer":{"A":"1/3","B":-2}}',expected)['end_to_end_correct'])
        self.assertFalse(score_one(sample,'{"answer":{"A":0.3333,"B":-2}}',expected)['end_to_end_correct'])
        self.assertFalse(score_one(sample,'{"answer":{"A":"1/3"}}',expected)['end_to_end_correct'])
        bare=score_one(sample,'{"A":"1/3","B":-2}',expected)
        self.assertTrue(bare['semantic_correct'])
        self.assertFalse(bare['end_to_end_correct'])


if __name__=='__main__':unittest.main()
