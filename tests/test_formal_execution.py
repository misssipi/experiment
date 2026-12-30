from dataclasses import replace
from decimal import Decimal
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
from scripts.run_formal_experiment import FormalConfig,frozen,main
from scripts.score_protocol_v3 import score

ROOT=Path(__file__).resolve().parents[1]
class FormalExecutionTests(unittest.TestCase):
    def test_missing_outputs_remain_denominator_and_share_shape_checker(self):
        s=dict(sample_id='a',group_id='g',game_type='x',rule_template_id='t',task_type='single',participants=['A'],natural_language_rules=[])
        result=score([s],[],[dict(sample_id='a',answer='2')]);self.assertEqual(result['summary']['n'],1);self.assertEqual(result['primary_core_task_macro_semantic_accuracy'],0)
        result=score([s],[dict(sample_id='a',response_text='{"answer":{"value":2}}')],[dict(sample_id='a',answer='2')]);self.assertEqual(result['summary']['protocol_compliance'],0);self.assertEqual(result['primary_core_task_macro_semantic_accuracy'],1)
    def test_formal_guard_before_credentials(self):
        with patch('scripts.run_formal_experiment.Path.exists',return_value=False),patch('scripts.run_formal_experiment.Config.from_env',side_effect=AssertionError('No key read in this test')):
            with self.assertRaises(SystemExit):main(True)
    def test_formal_registry_and_caps(self):
        c=FormalConfig(key='unit-fixture-not-a-key',phase='formal_benchmark',model='kimi-k2.6',max_calls=1,max_cost=Decimal('0'),input_price=Decimal('6.5'),output_price=Decimal('27'));c.validate()
        for change in (dict(model='invented-model'),dict(max_cost=Decimal('151')),dict(max_calls=10001),dict(base='https://example.com')):
            with self.assertRaises(ValueError):replace(c,**change).validate()
    def test_process_guard_blocks_private_evidence(self):
        code="from src.inference_guard import install;install();open('data/private_gold/formal_candidate_v05.jsonl')"
        r=subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True);self.assertNotEqual(r.returncode,0);self.assertIn('PermissionError',r.stderr)

if __name__=='__main__':unittest.main()
