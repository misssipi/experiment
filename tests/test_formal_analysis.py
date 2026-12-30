"""Handwritten statistical/representation fixtures, never model responses."""
import unittest
from scripts.analyze_formal_experiment import paired_statistics,contrast_scores

class FormalAnalysisTests(unittest.TestCase):
    def test_macro_core_difference_and_pair_metadata(self):
        tasks=['identification','identification','single','single','combined','combined']
        left=[dict(sample_id=str(i),group_id='g'+str(i),rule_template_id='t'+str(i//2),game_type='family'+str(i//2%2),task_type=task,semantic_correct=False) for i,task in enumerate(tasks)]
        right=[dict(r,semantic_correct=value) for r,value in zip(left,[True,True,False,False,True,False])]
        result=paired_statistics(left,right,repetitions=100)
        self.assertEqual(result['observed_difference'],.5);self.assertEqual(result['clusters'],3);self.assertLessEqual(result['game_family_signflip_p'],1)
        right[0]['task_type']='condition'
        with self.assertRaises(ValueError):paired_statistics(left,right,repetitions=10)
    def test_consistent_wrong_numbers_not_correct_pairs(self):
        samples=[dict(sample_id=s,task_type='single',participants=['A'],natural_language_rules=[]) for s in ('a','b')]
        predictions=[dict(sample_id='a',response_text='{"answer":2.0}'),dict(sample_id='b',response_text='{"answer":"4/2"}')]
        scored=[dict(sample_id=s,semantic_correct=False) for s in ('a','b')];pairs=[dict(pair_id='p',left='a',right='b',kind='text_invariance',expected_relation='equal')]
        row=contrast_scores(samples,predictions,scored,pairs)['rows'][0]
        self.assertTrue(row['relation_correct']);self.assertTrue(row['both_wrong_but_consistent']);self.assertFalse(row['pair_correct'])
    def test_renaming_is_equivariance_and_missing_response_fails(self):
        samples=[dict(sample_id='a',task_type='combined',participants=['A','B'],natural_language_rules=[]),dict(sample_id='b',task_type='combined',participants=['X','Y'],natural_language_rules=[])]
        predictions=[dict(sample_id='a',response_text='{"answer":{"A":2,"B":"1/2"}}'),dict(sample_id='b',response_text='{"answer":{"Y":0.5,"X":"2.00"}}')]
        scored=[dict(sample_id=s,semantic_correct=True) for s in ('a','b')];pairs=[dict(pair_id='p',left='a',right='b',kind='rename_equivariance',expected_relation='equivariant',participant_map={'A':'X','B':'Y'})]
        self.assertTrue(contrast_scores(samples,predictions,scored,pairs)['rows'][0]['relation_correct'])
        self.assertFalse(contrast_scores(samples,predictions[:1],scored,pairs)['rows'][0]['relation_correct'])

if __name__=='__main__':unittest.main()
