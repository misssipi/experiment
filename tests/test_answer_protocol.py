import unittest
from src.answer_protocol import inspect_response, score_one, loads

def sample(task):
    return dict(task_type=task, participants=['A','B'], natural_language_rules=[{'rule_id':'K1'},{'rule_id':'K2'}])

class AnswerProtocolTests(unittest.TestCase):
    def test_numeric_equivalence(self):
        for text in ('{"answer":2}', '{"answer":2.0}', '{"answer":"2.00"}', '{"answer":"4/2"}'):
            self.assertTrue(score_one(sample('single'),text,'2')['end_to_end_correct'])
    def test_boolean_not_number(self):
        self.assertFalse(inspect_response(sample('single'),'{"answer":true}')['interpretable'])
    def test_list_order_and_duplicates(self):
        self.assertTrue(score_one(sample('identification'),'{"answer":["K2","K1"]}',['K1','K2'])['end_to_end_correct'])
        for text in ('{"answer":["K1","K1"]}','{"answer":["K3"]}','{"answer":"K1"}'):
            self.assertFalse(inspect_response(sample('identification'),text)['interpretable'])
    def test_map_order(self):
        self.assertTrue(score_one(sample('combined'),'{"answer":{"B":"1/2","A":2}}',dict(A=2,B='0.5'))['end_to_end_correct'])
    def test_missing_extra_participant(self):
        for text in ('{"answer":{"A":2}}','{"answer":{"A":2,"B":1,"C":0}}'):
            self.assertFalse(inspect_response(sample('combined'),text)['interpretable'])
    def test_wrong_semantics_valid_format(self):
        r=score_one(sample('single'),'{"answer":3}',2)
        self.assertTrue(r['protocol_valid']);self.assertFalse(r['semantic_correct'])
    def test_unambiguous_recovery(self):
        for text in ('2','{"answer":{"value":2}}'):
            r=score_one(sample('single'),text,2)
            self.assertTrue(r['semantic_correct']);self.assertFalse(r['protocol_valid'])
    def test_ambiguous_extra_and_broken(self):
        for text in ('{"answer":2,"other_answer":3}', '{"answer":2,"answer":3}', '{"answer":2} extra', '{"explanation":"a"b", "answer":2}', '[2,3]'):
            self.assertFalse(inspect_response(sample('single'),text)['interpretable'])
    def test_bad_numbers(self):
        for text in ('{"answer":"1/0"}','{"answer":"2 units"}','{"answer":NaN}','{"answer":1e9999}','{"answer":"1+1"}'):
            self.assertFalse(inspect_response(sample('single'),text)['interpretable'])
    def test_boolean_enum_and_subject(self):
        self.assertTrue(score_one(sample('condition'),'{"answer":false}',False)['end_to_end_correct'])
        self.assertFalse(inspect_response(sample('condition'),'{"answer":"false"}')['interpretable'])
        self.assertFalse(inspect_response(sample('subject'),'{"answer":"C"}')['interpretable'])
    def test_monitor_scorer_identity(self):
        for task,text,expected in [('single','{"answer":2}',2),('combined','{"answer":{"A":1}}',dict(A=1,B=2)),('condition','true',True)]:
            self.assertEqual(inspect_response(sample(task),text)['protocol_valid'],score_one(sample(task),text,expected)['protocol_valid'])
    def test_decimal_json_no_float_rounding(self):
        self.assertTrue(score_one(sample('single'),'{"answer":0.1}','1/10')['semantic_correct'])

if __name__=='__main__': unittest.main()
