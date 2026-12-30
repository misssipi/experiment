from dataclasses import replace
from decimal import Decimal as D
import unittest
from unittest.mock import patch
from scripts.run_cross_model_validation import CrossConfig,frozen,main,interface_issue
from scripts.score_protocol_v4 import score
from src.task_answer_protocol import inspect_response

class CrossModelValidationTests(unittest.TestCase):
    def test_scope_and_uniform_cells(self):
        p,s,rs=frozen();self.assertEqual(len(s),12);self.assertEqual(len(rs),72)
        self.assertTrue(all(x['split']=='development' for x in s.values()))
        self.assertEqual(len({(r['model'],r['method']) for r in rs}),6)
        self.assertEqual(sum(r['stage']=='A' for r in rs),4)
        self.assertTrue(any('dictator-v1-s5-identification' in x for x in s))
    def test_approved_scope_config_and_shared_phase(self):
        c=CrossConfig(key='UNIT_TEST_ONLY',phase='cross_model_protocol',model='kimi-k2.6',max_calls=90,max_cost=D(5),input_price=D('6.5'),output_price=D(27));c.validate()
        for change in (dict(max_calls=91),dict(max_cost=D('5.01')),dict(model='not-approved'),dict(base='https://example.com')):
            with self.assertRaises(ValueError):replace(c,**change).validate()
    def test_no_approval_no_credential(self):
        p,s,r=frozen()
        with patch('scripts.run_cross_model_validation.frozen',return_value=(dict(p,enabled=False),s,r)),patch('scripts.run_cross_model_validation.Config.from_env',side_effect=AssertionError('No credential in fixture')):
            with self.assertRaises(SystemExit):main(True)
    def test_interface_checks_not_semantic_correctness(self):
        r=dict(model='m',choices=[dict(message=dict(content='<<<ANSWER>>>false<<<END>>>'),finish_reason='stop')],usage=dict(prompt_tokens=2,completion_tokens=3))
        self.assertIsNone(interface_issue(r,'m'))
        self.assertEqual(interface_issue(r,'other'),'response_model_mismatch')
        r['choices'][0]['message']['reasoning_content']='trace';self.assertEqual(interface_issue(r,'m'),'observable_thinking')
    def test_exact_semantics_and_recovery_separate_from_pc(self):
        s=dict(sample_id='fixture',group_id='g',rule_template_id='t',game_type='g',split='development',task_type='single',participants=['A'],natural_language_rules=[])
        g=[dict(sample_id='fixture',answer='1/3')]
        for text in ['"1/3"','<<<ANSWER>>>"1/3"<<<END>>>']:
            r=score([s],[dict(sample_id='fixture',response_text=text)],g)
            self.assertEqual(r['summary']['semantic_answer_accuracy'],1)
        r=score([s],[dict(sample_id='fixture',response_text='<<<ANSWER>>>0.333<<<END>>>')],g);self.assertEqual(r['summary']['semantic_answer_accuracy'],0)
