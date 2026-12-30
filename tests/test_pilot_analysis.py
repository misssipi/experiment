"""Handwritten engineering fixtures only; these are never model responses."""
import json
import unittest
from scripts.analyze_phase1_v04 import paired
from scripts.review_phase1_v04_errors import extract_final_answer
from scripts.score_phase1 import score
from src.phase1_protocol import parse_response
from src.phase1_protocol import answer_shape_valid

class PilotAnalysisTests(unittest.TestCase):
    def test_paired_four_cells_and_state_unit(self):
        def r(i,correct):return dict(sample_id=str(i),group_id='g'+str(i//2),rule_template_id='t'+str(i//2),task_type='condition',correct=correct)
        result=paired([r(i,v) for i,v in enumerate([True,True,False,False])],[r(i,v) for i,v in enumerate([True,False,True,False])])
        self.assertEqual([result[k] for k in ('both_correct','correct_to_incorrect','incorrect_to_correct','both_incorrect')],[1,1,1,1])
        self.assertEqual(result['accuracy_difference'],0);self.assertEqual(result['state_group_bootstrap']['unit'],'group_id')

    def test_format_recovery_is_secondary_and_strict_on_duplicate_keys(self):
        text='{"explanation":"rule "K1" is selected","answer":{"rule_ids":["K1"]}}'
        self.assertFalse(parse_response(text)['json_valid'])
        self.assertEqual(extract_final_answer(text),{'rule_ids':['K1']})
        self.assertIsNone(extract_final_answer('{"explanation":oops,"answer":{"active":true,"active":false}}'))

    def test_micro_denominators_include_missing_gold(self):
        gold=[dict(sample_id='a',group_id='g1',rule_template_id='t',game_type='test',task_type='identification',answer={'rule_ids':['A','B']}),
              dict(sample_id='b',group_id='g2',rule_template_id='t',game_type='test',task_type='identification',answer={'rule_ids':['C']})]
        actual=[dict(sample_id='a',response_text=json.dumps({'answer':{'rule_ids':['A','X']}}))]
        result=score(actual,gold)['by_task']['identification']
        self.assertEqual((result['tp'],result['fp'],result['fn']),(1,1,2))
        self.assertEqual(result['micro_precision'],.5);self.assertAlmostEqual(result['micro_recall'],1/3)
        self.assertEqual(result['total'],2);self.assertEqual(result['submitted'],1)

    def test_monitor_checks_inner_shape_without_gold(self):
        sample={'task_type':'condition','answer_format':{'active':'JSON boolean'}}
        self.assertFalse(answer_shape_valid(sample,True))
        self.assertFalse(answer_shape_valid(sample,{'active':'true'}))
        self.assertTrue(answer_shape_valid(sample,{'active':False}))
        sample={'task_type':'single','answer_format':{'value':'fraction'}}
        self.assertFalse(answer_shape_valid(sample,'3/2'))
        self.assertTrue(answer_shape_valid(sample,{'value':'3/2'}))

    def test_posthoc_adapter_does_not_guess_boolean_or_values(self):
        from scripts.pilot_content_sensitivity import normalize
        sample={'task_type':'condition'}
        value,changes=normalize(sample,'{"answer":true}')
        self.assertEqual(value,{'active':True});self.assertIn('boolean_to_active_object',changes)
        value,changes=normalize(sample,'{"answer":"true"}')
        self.assertEqual(value,'true');self.assertEqual(changes,[])

if __name__=='__main__':unittest.main()
