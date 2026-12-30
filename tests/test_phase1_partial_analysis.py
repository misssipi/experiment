"""Statistical/diagnostic invariants with synthetic fixtures, no real Gold/network."""
import unittest
from scripts.partial_analysis_stats import score_observed,bounds,paired_micro,mcnemar_exact,holm,aggregate
from scripts.diagnose_phase1_partial import visible_arithmetic
class PartialTests(unittest.TestCase):
    def sample(self,sid):return dict(sample_id=sid,group_id=sid,rule_template_id='t',game_type='g',task_type='condition',split='id_test',natural_language_rules=[],participants=['A','B'])
    def test_unreceived_is_not_scored_wrong(self):
        s=[self.sample('a'),self.sample('b')];p=[dict(sample_id='a',response_text='<<<ANSWER>>>\ntrue\n<<<END>>>')]
        r=score_observed(s,p,[dict(sample_id='a',answer=True),dict(sample_id='b',answer=False)])
        self.assertEqual(r['summary']['n'],1);self.assertEqual(r['summary']['semantic_answer_accuracy'],1)
    def test_duplicate_response_rejected(self):
        with self.assertRaises(ValueError):score_observed([self.sample('a')],[dict(sample_id='a')]*2,[])
    def test_pairing_uses_id_intersection(self):
        a=[dict(self.sample('a'),semantic_correct=False),dict(self.sample('b'),semantic_correct=True)]
        b=[dict(self.sample('a'),semantic_correct=True)]
        r=paired_micro(a,b,reps=30);self.assertEqual(r['n'],1);self.assertEqual(r['difference'],1)
    def test_missing_bounds_are_not_imputation(self):
        r=bounds(6,8,10);self.assertEqual(r['observed_accuracy'],.75);self.assertEqual(r['worst_all_missing_wrong'],.6);self.assertEqual(r['best_all_missing_correct'],.8)
    def test_exact_mcnemar_and_holm(self):
        self.assertEqual(mcnemar_exact(1,3),.625);self.assertEqual(holm(dict(a=.01,b=.04)),dict(a=.02,b=.04))
    def test_one_template_does_not_fake_cluster_interval(self):
        r=aggregate([dict(self.sample('a'),protocol_valid=True,interpretable=True,semantic_correct=True,end_to_end_correct=True)])
        self.assertIsNone(r['ci95']['semantic_correct'])
    def test_visible_arithmetic_is_evidence_not_answer_repair(self):
        r=visible_arithmetic('A收益为13-4=10。<<<ANSWER>>>\n10\n<<<END>>>')
        self.assertEqual(r[0]['correct_lhs'],'9');self.assertEqual(r[0]['stated_rhs'],'10')
        self.assertEqual(visible_arithmetic('13-4=9。'),[])
    def test_chained_equation_never_truncates_rhs_expression(self):
        self.assertEqual(visible_arithmetic('59/4−59/12+3=59/6+3=77/6；63/4−21/4+3=21/2+3=27/2。'),[])
if __name__=='__main__':unittest.main()
