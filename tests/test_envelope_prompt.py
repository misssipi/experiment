import json
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch
import tempfile
from src.envelope_prompt import messages,schema
from src.answer_protocol import inspect_response,PUBLIC_FIELDS
from src.model_client import Config
from scripts.run_protocol_confirmation import frozen,main
ROOT=Path(__file__).resolve().parents[1]
class EnvelopePromptTests(unittest.TestCase):
    def test_public_schema_describes_entire_reply(self):
        _,samples,requests=frozen()
        for r in requests:
            public=json.loads(r['messages'][1]['content']);self.assertEqual(set(public),set(PUBLIC_FIELDS));self.assertEqual(public['answer_format']['required'],['answer']);self.assertEqual(public['answer_format']['type'],'object')
    def test_parser_is_unchanged_and_rejects_bare_answer(self):
        _,samples,_=frozen();s=next(r for r in samples.values() if r['task_type']=='single');self.assertFalse(inspect_response(s,'2')['protocol_valid']);self.assertTrue(inspect_response(s,'{"answer":2}')['protocol_valid'])
    def test_new_phase_and_approval_gate(self):
        c=Config(key='',phase='protocol_confirmation',max_calls=16,max_cost=Decimal('1'));c.validate()
        c.max_calls=17
        with self.assertRaises(ValueError):c.validate()
        p,s,r=frozen()
        with patch('scripts.run_protocol_confirmation.frozen',return_value=(dict(p,enabled=False,authorization_status='pending'),s,r)),patch('scripts.run_protocol_confirmation.Config.from_env',side_effect=AssertionError('No key read in this test')):
            with self.assertRaises(SystemExit):main(True)
    def test_release_refuses_without_live_confirmation(self):
        import scripts.release_benchmark_v1 as release
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);folder=root/'results/protocol_retest_v3';folder.mkdir(parents=True);(folder/'summary.json').write_text('{"gate_passed":false}')
            with patch.object(release,'ROOT',root):
                with self.assertRaises(SystemExit):release.protocol_evidence()

if __name__=='__main__':unittest.main()
