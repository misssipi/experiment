import json
import subprocess
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'scripts')]
from runtime import execute, expression
from build_development import reference, states, SEED
from evaluate import score
import random

# Hand-authored DSL fixtures for engineering checks, never model predictions.
FORMULAS = {
 'public_goods': [('component','multiplier*(cA+cB)/2'),
                  ('payoff_A','endowment-cA+component+(bonus if cA>=threshold else 0)'),
                  ('payoff_B','endowment-cB+component+(bonus if cB>=threshold else 0)')],
 'trust': [('component','multiplier*sent'),
           ('payoff_A','endowment-sent+returned+(bonus if returned>=threshold else 0)'),
           ('payoff_B','component-returned')],
 'ultimatum': [('component','offer if offer>=minimum else 0'),
               ('payoff_A','pot-offer if offer>=minimum else 0'),
               ('payoff_B','component+(bonus if offer>=minimum and offer>=threshold else 0)')]
}
def program(game):
    return [dict(id=f'fixture_{i}', target=k, expression=v) for i,(k,v) in enumerate(FORMULAS[game])]

class BenchmarkTests(unittest.TestCase):
    def test_hand_public_goods_fraction(self):
        result = reference('public_goods', dict(endowment=20,cA=5,cB=2,multiplier=3,threshold=5,bonus=3))
        self.assertEqual(result, dict(component=F(21,2),payoff_A=F(57,2),payoff_B=F(57,2)))

    def test_hand_trust_recipient_and_equality(self):
        s = dict(endowment=20,sent=5,multiplier=3,returned=7,threshold=7,bonus=3)
        self.assertEqual(reference('trust',s),dict(component=15,payoff_A=25,payoff_B=8))
        s['returned']=6
        self.assertEqual(reference('trust',s)['payoff_A'],21)

    def test_hand_ultimatum_rejection_blocks_bonus(self):
        s=dict(pot=20,offer=5,minimum=6,threshold=5,bonus=4)
        self.assertEqual(reference('ultimatum',s),dict(component=0,payoff_A=0,payoff_B=0))
        s['minimum']=5
        self.assertEqual(reference('ultimatum',s),dict(component=5,payoff_A=15,payoff_B=9))

    def test_independent_dsl_and_reference(self):
        rng=random.Random(SEED)
        for game in FORMULAS:
            for s in states(game,rng):
                with self.subTest(game=game,state=s):
                    self.assertEqual(execute(s,program(game)),{k:str(v) for k,v in reference(game,s).items()})

    def test_transfer_property_with_external_reward(self):
        for returned in range(16):
            s=dict(endowment=20,sent=5,multiplier=3,returned=returned,threshold=7,bonus=3)
            r=reference('trust',s)
            self.assertEqual(r['payoff_A']+r['payoff_B'],30+(3 if returned>=7 else 0))

    def test_public_permutation(self):
        s=dict(endowment=20,cA=5,cB=2,multiplier=3,threshold=5,bonus=3)
        r=reference('public_goods',s)
        s['cA'],s['cB']=s['cB'],s['cA']
        swapped=reference('public_goods',s)
        self.assertEqual((r['payoff_A'],r['payoff_B']),(swapped['payoff_B'],swapped['payoff_A']))

    def test_exact_arithmetic(self): self.assertEqual(expression('1/3+1/6',{}),F(1,2))

    def test_rejects_unsafe_and_unbounded_expressions(self):
        for text in ['__import__("os")', 'x.__class__', '[x for x in y]', '2**999', 'open(1)', 'min(x=1)', '1.5', '"x"', '9'*2100]:
            with self.subTest(text=text[:30]):
                with self.assertRaises((ValueError,SyntaxError)): expression(text,{})

    def test_missing_dependency_and_duplicate(self):
        with self.assertRaises(KeyError): execute({},[dict(id='r',target='a',expression='b+1')])
        with self.assertRaises(ValueError): execute({'a':1},[dict(id='r',target='a',expression='2')])

    def test_worker_does_not_accept_gold_fields(self):
        req=dict(state={},program=[],gold_answer=3)
        p=subprocess.run([sys.executable,'-B',str(ROOT/'src/worker.py')],input=json.dumps(req),text=True,capture_output=True,timeout=5)
        self.assertEqual(p.returncode,1)
        self.assertEqual(json.loads(p.stdout)['status'],'error')

    def test_worker_public_payload(self):
        req=dict(state={'x':3},program=[dict(id='r',target='y',expression='x/2')])
        p=subprocess.run([sys.executable,'-B',str(ROOT/'src/worker.py')],input=json.dumps(req),text=True,capture_output=True,timeout=5)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)['values'],{'y':'3/2'})

    def test_audit_denies_private_gold_file_read(self):
        code='from worker import deny_io; import sys; sys.addaudithook(deny_io); open(sys.argv[1]).read()'
        p=subprocess.run([sys.executable,'-B','-c',code,str(ROOT/'data/private_gold/development.jsonl')],cwd=ROOT/'src',capture_output=True,text=True,timeout=5)
        self.assertNotEqual(p.returncode,0)
        self.assertIn('Runtime I/O prohibited',p.stderr)

    def test_public_dataset_no_private_keys(self):
        rows=[json.loads(l) for l in (ROOT/'data/development/samples.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(rows),180)
        self.assertEqual(len({r['sample_id'] for r in rows}),180)
        for row in rows:
            self.assertFalse(any('gold' in k or k=='answer' for k in row))
            self.assertEqual(row['split'],'development')

    def test_scorer_counts_missing_and_exact_rationals(self):
        gold=[dict(sample_id='a-single',answer={'component':'1/2'}),dict(sample_id='b-single',answer={'component':'3'})]
        self.assertEqual(score([dict(sample_id='a-single',answer={'component':'0.5'})],gold)['exact_match'],0.5)
        with self.assertRaises(ValueError): score([dict(sample_id='x',answer={})],gold)
        self.assertEqual(score([dict(sample_id='a-single',answer={'component':True})],gold)['invalid'],1)

if __name__=='__main__': unittest.main()
