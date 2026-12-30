import ast
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import probe_selection

class ProbeSelectionTests(unittest.TestCase):
    def test_public_only_and_equal_budget(self):
        s=dict(endowment=3,cA=1,cB=2,multiplier=2,threshold=2,bonus=2)
        p=[dict(id='a',target='payoff_A',expression='endowment-cA+(cA+cB)*multiplier/2'),dict(id='b',target='payoff_B',expression='endowment-cB+(cA+cB)*multiplier/2')]
        original=copy.deepcopy(p)
        r=probe_selection.select_all('public_goods',s,p,seed=7,budget=3)
        self.assertEqual(p,original)
        self.assertEqual({len(v) for v in r['orders'].values()},{3})
        self.assertTrue(all(len(set(v))==3 for v in r['orders'].values()))
        self.assertEqual(r['search_executions'],len(r['pool'])*(1+r['hypotheses']))
        self.assertEqual(r,probe_selection.select_all('public_goods',s,p,seed=7,budget=3))
    def test_selector_has_no_oracle_import(self):
        tree=ast.parse(Path(probe_selection.__file__).read_text(encoding='utf-8'))
        imports=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.ImportFrom): imports.append(n.module or '')
            elif isinstance(n,ast.Import): imports.extend(a.name for a in n.names)
        self.assertFalse(any(any(word in module for word in ['reference','oracle','build_development','analyze_ir']) for module in imports))

if __name__=='__main__': unittest.main()
