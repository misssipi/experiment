"""Prove report scoring stays behind feedback and stopped-collection gates."""
import unittest
from unittest.mock import patch
from scripts import analyze_oracle4b24 as analysis


class Oracle4BAnalysisGate(unittest.TestCase):
    def assert_blocked(self,changes,expected_last):
        inputs={'collection_complete.json':dict(received=24),'worker_exit.json':dict(exit_code=0),
            'runtime_shutdown.json':dict(stopped=True),'execution_authorization.json':dict(enabled=False)}
        inputs.update(changes)
        accesses=[]
        def read(path):
            accesses.append(path.name)
            return inputs[path.name]
        def exists(path):return path==analysis.DIRECTIVE
        with patch.object(analysis,'verify_candidate'),patch.object(analysis,'read',read),patch('pathlib.Path.exists',exists):
            with self.assertRaises(AssertionError):analysis.require_complete()
        self.assertEqual(accesses[-1],expected_last)
        self.assertNotIn('gold12.jsonl',accesses)

    def test_incomplete_collection_blocks_reference_access(self):
        self.assert_blocked({'collection_complete.json':dict(received=23)},'collection_complete.json')

    def test_worker_failure_blocks_reference_access(self):
        self.assert_blocked({'worker_exit.json':dict(exit_code=1)},'worker_exit.json')

    def test_running_service_blocks_reference_access(self):
        self.assert_blocked({'runtime_shutdown.json':dict(stopped=False)},'runtime_shutdown.json')

    def test_active_execution_authorization_blocks_reference_access(self):
        self.assert_blocked({'execution_authorization.json':dict(enabled=True)},'execution_authorization.json')

    def test_missing_completion_feedback_blocks_reference_access(self):
        with patch('pathlib.Path.exists',return_value=False),patch.object(analysis,'read') as read:
            with self.assertRaises(AssertionError):analysis.require_complete()
            read.assert_not_called()


if __name__=='__main__':unittest.main()
