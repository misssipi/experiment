import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from ir_tools import prepare
from runtime import expression,execute

class IRTests(unittest.TestCase):
    def test_chained_compare_short_circuit(self):
        self.assertFalse(expression('2 < 1 < 1/0',{}))
    def test_derived_dependencies_and_source(self):
        rows=[dict(id='a',target='payoff_A',expression='z+1',source_span='奖励'),dict(id='b',target='payoff_B',expression='0',source_span='奖励'),dict(id='c',target='z',expression='x*2',source_span='奖励')]
        program,info=prepare({'program':rows},{'x':3},['R1：奖励'])
        self.assertIn(['c','a'],info['dependency_edges'])
        self.assertEqual(execute({'x':3},program)['payoff_A'],'7')
        rows[0]['source_span']='不存在'
        with self.assertRaises(ValueError): prepare({'program':rows},{'x':3},['R1：奖励'])
    def test_cycles_rejected(self):
        rows=[dict(id='a',target='payoff_A',expression='payoff_B',source_span='规则'),dict(id='b',target='payoff_B',expression='payoff_A',source_span='规则')]
        with self.assertRaises(ValueError): prepare({'program':rows},{},['规则'])

if __name__=='__main__': unittest.main()
