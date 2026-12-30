from fractions import Fraction as F
import unittest
from scripts.build_formal_candidate import reference,ledger,state_rows,template,validate
from scripts.validate_formal_candidate import check
from src.benchmark_baselines import Prior
from scripts.run_protocol_retest import frozen

class FormalCandidateTests(unittest.TestCase):
    def test_hand_capped_transfer(self):
        s=state_rows('dictator',3)[2] # base=(10,3), threshold10, cap3
        self.assertEqual(reference('dictator',3,s),dict(A=F(7),B=F(6)))
    def test_hand_redistribution(self):
        s=state_rows('dictator',4)[2] # base=(10,5) due to subsidy2; both below10? A=10 excluded
        self.assertEqual(reference('dictator',4,s),dict(A=F(20,3),B=F(25,3)))
    def test_hand_floor(self):
        s=state_rows('dictator',5)[0] # base=(13,0), floor4
        self.assertEqual(reference('dictator',5,s),dict(A=F(13),B=F(4)))
    def test_hand_tax_order(self):
        a=state_rows('dictator',6)[2];b=state_rows('dictator',7)[2]
        self.assertEqual(reference('dictator',6,a),dict(A=F(29,3),B=F(5)))
        self.assertEqual(reference('dictator',7,b),dict(A=F(26,3),B=F(4)))
    def test_hand_external_match(self):
        s=state_rows('dictator',8)[2] # base=(10,5)
        self.assertEqual(reference('dictator',8,s),dict(A=F(25,2),B=F(10)))
    def test_hand_conditional_compensation(self):
        s=state_rows('dictator',9)[3] # base=(9,12), threshold5 => no penalty
        self.assertEqual(reference('dictator',9,s),dict(A=F(9),B=F(12)))
        s['settle_threshold']=10
        self.assertEqual(reference('dictator',9,s),dict(A=F(7),B=F(14)))
    def test_empty_recipient_no_tax(self):
        s=state_rows('dictator',4)[2];s['settle_threshold']=0
        self.assertEqual(reference('dictator',4,s),dict(A=F(10),B=F(5)))
    def test_zero_transfer_and_zero_penalty(self):
        s=state_rows('dictator',3)[2];s['transfer_cap']=0;check('dictator',3,s)
        s=state_rows('dictator',9)[2];s['settle_threshold']=20;s['settle_fee']=0;check('dictator',9,s)
    def test_illegal_denominator_and_boolean_parameter(self):
        s=state_rows('dictator',4)[0]
        for k,value in [('tax_den',0),('tax_num',True),('settle_threshold',-1)]:
            q=dict(s);q[k]=value
            with self.assertRaises(ValueError):validate('dictator',4,q)
    def test_floor_activates_without_double_count(self):
        s=state_rows('auction',5)[2];check('auction',5,s)
        for value in reference('auction',5,s).values():self.assertGreaterEqual(value,4)
    def test_calibration_rejects_eval_group(self):
        r=dict(sample_id='x',group_id='g',task_type='single',game_type='a',rule_template_id='t',participants=['A'],question='')
        p=Prior('global_prior').fit([r],{'x':'2'})
        with self.assertRaises(ValueError):p.predict(r)
    def test_retest_separate_pending_scope(self):
        p,s,requests=frozen();self.assertEqual((len(s),len(requests)),(24,48));self.assertEqual(p['attempt_cap'],60)

if __name__=='__main__':unittest.main()
