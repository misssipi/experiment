"""Engineering fixtures ONLY; not model responses or reliability evidence."""
import json
import unittest
from src.task_answer_protocol import BEGIN, END, inspect_response, messages, score_one
from src.answer_protocol import PUBLIC_FIELDS, inspect_response as old_inspect

def sample(task):
    return dict(task_type=task,participants=['A','B'],natural_language_rules=[{'rule_id':'R1'}],
                game_state={},question='fixture',answer_format={},public_constraints={})

def response(value, prefix=''):
    return prefix + BEGIN+'\n'+json.dumps(value)+'\n'+END

class TerminalProtocolTests(unittest.TestCase):
    def test_all_types_use_existing_exact_semantics(self):
        for task,value in [('identification',['R1']),('single','1/3'),('combined',{'A':'1/3','B':0}),
                           ('condition',True),('subject','B'),('binding',2)]:
            with self.subTest(task=task):
                self.assertTrue(score_one(sample(task),response(value),value)['semantic_correct'])
    def test_unescaped_quotes_in_explanation_do_not_touch_answer(self):
        r=inspect_response(sample('identification'),response(['R1'],'解释可以包含 "B"、换行\n'))
        self.assertTrue(r['protocol_valid'])
    def test_reject_missing_duplicate_nested_trailing_and_broken_json(self):
        s=sample('single')
        for text in ['2',response(2)+response(3),response(2)+'trailing',response({'answer':2}),
                     BEGIN+'\n{"answer":2\n'+END,END+BEGIN,BEGIN+END]:
            with self.subTest(text=text):self.assertFalse(inspect_response(s,text)['protocol_valid'])
    def test_does_not_repair_semantics_or_invent_fields(self):
        self.assertFalse(score_one(sample('single'),response(3),2)['semantic_correct'])
        self.assertFalse(inspect_response(sample('combined'),response({'A':2}))['protocol_valid'])
        self.assertFalse(inspect_response(sample('identification'),response(['unknown']))['protocol_valid'])
        self.assertFalse(inspect_response(sample('single'),BEGIN+'NaN'+END)['protocol_valid'])
        self.assertFalse(inspect_response(sample('single'),response(True))['protocol_valid'])
    def test_prompt_only_public_and_proposal_not_old_scoring(self):
        s=sample('single');s['gold_payoff']='SECRET_FIXTURE'
        p=messages(s,'step_by_step');public=json.loads(p[1]['content'])
        self.assertEqual(set(public),set(PUBLIC_FIELDS));self.assertNotIn('SECRET_FIXTURE',str(p))
        self.assertFalse(old_inspect(s,response(2))['protocol_valid'])

    def test_conservative_recovery_is_complete_and_never_strict(self):
        s=sample('single')
        for text in ['2','```json\n2\n```','{"answer":2,"explanation":"explicit"}']:
            r=inspect_response(s,text);self.assertTrue(r['interpretable']);self.assertFalse(r['protocol_valid'])
            self.assertTrue(score_one(s,text,2)['semantic_correct'])
        for text in ['explain\n2','2\n3','{"answer":2,"value":3}','```json\n2\n``` trailing',BEGIN+'2']:
            self.assertFalse(inspect_response(s,text)['interpretable'])

if __name__=='__main__':unittest.main()
