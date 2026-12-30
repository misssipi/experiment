"""V2 integrity, scope, arithmetic simplification and pilot freeze checks."""
import copy
import json
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fewshot_reasoning_v2 import render, simplified_expression
from scripts.build_fewshot_v2 import validate_pair
from scripts.phase1_v04_templates import calculate
from src.fewshot_retrieval import present

def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
OLD=ROOT/'results/fewshot_feasibility_v1';NEW=ROOT/'results/fewshot_feasibility_v2'

class FewshotV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=jl(OLD/'fewshot_example_bank.jsonl');cls.new=jl(NEW/'fewshot_example_bank_v2.jsonl')
        cls.sources={s['sample_id']:s for s in jl(ROOT/'data/benchmark_v1/development.jsonl')}

    def test_all_108_references_and_protected_fields(self):
        self.assertEqual(len(self.new),108)
        for a,b in zip(self.old,self.new):
            with self.subTest(example=a['example_id']):
                validate_pair(a,b,self.sources[a['provenance']['sample_id']])
                self.assertEqual(present(a),present(b))
                self.assertEqual(b['verification']['human_review'],'PENDING')

    def test_semantic_or_payload_mutation_rejected(self):
        a=self.old[0]
        for kind in ('reasoning','answer','question','claims'):
            b=copy.deepcopy(self.new[0])
            if kind=='reasoning':b['concise_reasoning']+='另给A999枚。'
            elif kind=='answer':b['answer']=['INVALID']
            elif kind=='question':b['question']['game_state']['eA']=999
            else:b['verification']['claims'][0]['subject']='B'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):
                validate_pair(a,b,self.sources[a['provenance']['sample_id']])

    def test_zero_auction_and_transparent_ties(self):
        byid={e['example_id']:e for e in self.new}
        for sid in ('s0','s1'):
            t=byid['fs-v05-auction-v0-'+sid+'-combined']['concise_reasoning']
            self.assertNotIn('： =',t);self.assertIn('没有生效的直接收益项，因此最终收益为0',t)
            self.assertNotIn('winner_id',t);self.assertIn('包含并列最高报价',t)
            self.assertIn('A优先于B优先于C',t)

    def test_t1_not_full_payoff_and_t2_scoped(self):
        for e in self.new:
            text,steps=render(e)
            if e['task_type']=='identification':
                self.assertNotIn('最终收益为',text)
                if e['source_template_id']=='public_goods-v0':self.assertNotIn('只计算公共池：',text)
            if e['task_type']=='single':
                rule_steps=[s for s in steps if s['kind']=='rule']
                self.assertEqual(len(rule_steps),1)
                self.assertIn(rule_steps[0]['rule_ids'][0],e['question']['question'])

    def test_zero_amount_branch_distinct_from_activation(self):
        e=next(e for e in self.new if e['example_id']=='fs-v05-public_goods-v2-s0-combined')
        self.assertIn('规则仍然适用',e['concise_reasoning']);self.assertIn('不作除零运算',e['concise_reasoning'])
        self.assertTrue(all(c['active'] for c in e['verification']['claims'] if c['role'].startswith('share_')))

    def test_simplification_exact_and_lazy(self):
        expr='((eA) if (True) else 0)+((-cA) if (True) else 0)+((pool/2) if (True) else 0)'
        simple=simplified_expression(expr);self.assertNotIn('if',simple)
        rng=random.Random(20261222)
        for _ in range(100):
            env={k:Fraction(rng.randrange(-100,101),rng.randrange(1,10)) for k in ('eA','cA','pool')}
            self.assertEqual(calculate(expr,env),calculate(simple,env))
        self.assertEqual(calculate(simplified_expression('0 if True else 1/0'),{}),0)

    def test_frozen_f2_pairing_and_context(self):
        jobs=jl(NEW/'pilot_jobs_frozen.jsonl');self.assertEqual(len(jobs),108)
        plan=json.loads((OLD/'pilot_plan.json').read_text(encoding='utf8'));pmap={r['sample_id']:r for r in plan['items']}
        grouped={}
        for j in jobs:
            grouped.setdefault(j['sample_id'],{})[j['method']]=j
            self.assertTrue(j['payload']['think']);self.assertLessEqual(j['rendered_input_tokens']+8192+256,16384)
        for sid,methods in grouped.items():
            self.assertEqual(methods['P1']['example_ids'],pmap[sid]['P1'])
            self.assertEqual(methods['P2']['example_ids'],pmap[sid]['P2'])
            self.assertEqual(len({m['payload']['messages'][0]['content'] for m in methods.values()}),1)
            self.assertEqual(len({json.dumps(m['payload']['format'],sort_keys=True) for m in methods.values()}),1)
        manifest=json.loads((NEW/'fewshot_pilot_frozen_manifest.json').read_text(encoding='utf8'))
        self.assertFalse(manifest['enabled']);self.assertEqual(manifest['human_semantic_review'],'PENDING')

if __name__=='__main__':unittest.main()
