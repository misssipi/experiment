"""Synthetic fixtures only, without Gold/network/formal output access."""
import unittest
from scripts.diagnose_deepseek_answers import differences


class DifferenceTests(unittest.TestCase):
    def sample(self, task):
        return dict(task_type=task, participants=['A','B'], natural_language_rules=[dict(rule_id='r1'),dict(rule_id='r2')])

    def response(self, value):
        return '<<<ANSWER>>>\n'+value+'\n<<<END>>>'

    def test_missing_and_extra_rule_evidence(self):
        d=differences(self.sample('identification'),self.response('["r2"]'),['r1'])
        self.assertEqual(d['evidence'],dict(missing_rule_ids=['r1'],extra_rule_ids=['r2']))

    def test_exact_rational_payoff_difference(self):
        d=differences(self.sample('single'),self.response('"1/3"'),'1/2')
        self.assertEqual(d['evidence']['numeric_delta'],'-1/6')
        self.assertIn('cannot_reliably_attribute',d['internal_cause'])

    def test_combined_reports_only_wrong_participants(self):
        d=differences(self.sample('combined'),self.response('{"A":2,"B":3}'),dict(A=2,B=4))
        self.assertEqual(d['evidence']['mismatched_participants'],['B'])
        self.assertEqual(d['evidence']['payoff_deltas'],dict(B='-1'))

    def test_unquoted_subject_never_repaired(self):
        d=differences(self.sample('subject'),self.response('A'),'A')
        self.assertEqual(d['observable_tags'],['unparseable_abstention'])
        self.assertEqual(d['evidence'],{})

    def test_protocol_failure_does_not_create_semantic_mismatch(self):
        d=differences(self.sample('condition'),'true',True)
        self.assertEqual(d['observable_tags'],[])


if __name__=='__main__':unittest.main()
