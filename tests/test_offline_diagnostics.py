import sys
import unittest
from pathlib import Path
from fractions import Fraction
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'scripts'),str(Path(__file__).resolve().parents[1]/'src')]
from analyze_ir_feasibility import action_domain,values_match
from state_validation import validate_state
from runtime import execute
from build_development import reference

class OfflineDiagnosticsTests(unittest.TestCase):
    def test_finite_transfer_domain_all_legal(self):
        s=dict(endowment=3,sent=1,multiplier=2,returned=1,threshold=1,bonus=2)
        domain=list(action_domain('trust',s))
        self.assertEqual(len(domain),16)
        for state in domain: validate_state('trust',state)
    def test_bool_reward_is_executable_but_wrong(self):
        s=dict(endowment=20,cA=5,cB=0,multiplier=2,threshold=5,bonus=3)
        program=[dict(id='a',target='payoff_A',expression='endowment-cA+(cA+cB)*multiplier/2+(cA>=threshold)'),dict(id='b',target='payoff_B',expression='endowment-cB+(cA+cB)*multiplier/2')]
        observed=execute(s,program)
        self.assertFalse(values_match(observed,reference('public_goods',s)))
        self.assertEqual(Fraction(observed['payoff_A']),21)
    def test_rational_comparison(self):
        self.assertTrue(values_match({'payoff_A':'0.5','payoff_B':'2'},{'payoff_A':Fraction(1,2),'payoff_B':2}))
        self.assertFalse(values_match({'payoff_A':'nan','payoff_B':'2'},{'payoff_A':0,'payoff_B':2}))

if __name__=='__main__': unittest.main()
