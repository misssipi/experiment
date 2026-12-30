import copy,json,sys,unittest
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.atomic_rule_adapter import retrieve,normalize
from src.atomic_rule_knowledge import render_units
from src.atomic_rule_local import operation
from src.fewshot_retrieval import public_question
from scripts.build_formal_candidate import template,state_rows,reference,base_variant,base_state
OUT=ROOT/'results/atomic_rule_knowledge_v1'
def jl(p):return [json.loads(s) for s in p.read_text(encoding='utf8').splitlines() if s.strip()]

class AtomicKnowledgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank=jl(OUT/'knowledge_bank16.jsonl');cls.contracts=jl(OUT/'public_contracts60.jsonl')
        examples=jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl')+jl(ROOT/'results/coverage_fewshot_v1/new_t3_examples.jsonl')
        cls.qs=[e['question'] for e in examples if e['task_type']=='combined']
    def test_all60_contracts_and_no_hidden_lookup(self):
        for c in self.contracts:
            q=dict(natural_language_rules=[dict(rule_id='Z'+str(i),text=t) for i,t in enumerate(c['public_rule_texts'])],participants=c['participants'],game_state={},question=c['allowed_tasks'][0],answer_format={},public_constraints=c['allowed_constraints'][0])
            self.assertEqual(retrieve(q,self.bank,self.contracts)['selected'],c['unit_ids'])
            q['natural_language_rules'].reverse();q['game_state']={'unread':object()}
            self.assertEqual(retrieve(q,self.bank,self.contracts)['selected'],c['unit_ids'])
    def test_clause_mutation_abstains(self):
        for q in self.qs:
            q=copy.deepcopy(q);q['natural_language_rules'][0]['text']+=' 本条条件另行修改。'
            self.assertEqual(retrieve(q,self.bank,self.contracts)['selected'],[])
    def test_missing_dependency_abstains(self):
        for c in self.contracts:
            dependency=c['unit_evidence'].get('snapshot') or c['unit_evidence'].get('rank')
            if not dependency:continue
            q=dict(natural_language_rules=[dict(rule_id=str(i),text=t) for i,t in enumerate(c['public_rule_texts']) if t!=dependency[0]],participants=c['participants'],game_state={},question=c['allowed_tasks'][0],answer_format={},public_constraints=c['allowed_constraints'][0])
            self.assertEqual(retrieve(q,self.bank,self.contracts)['selected'],[])
    def test_conflicting_constraints_abstain(self):
        q=copy.deepcopy(self.qs[0]);q['public_constraints']+=' 所有收益额外翻倍。'
        self.assertEqual(retrieve(q,self.bank,self.contracts)['selected'],[])
    def test_hidden_metadata_rejected(self):
        q=copy.deepcopy(self.qs[0]);q['rule_template_id']='hidden'
        with self.assertRaises(ValueError):retrieve(q,self.bank,self.contracts)
    def test_tax_order_contrast(self):
        b={'A':F(6),'B':F(-2)};s=dict(settle_grant=3,tax_num=1,tax_den=2)
        self.assertEqual(operation(6,b,s),{'A':F(0),'B':F(3)})
        self.assertEqual(operation(7,b,s),{'A':F(-3,2),'B':F(5,2)})
    def test_replacement_not_addition(self):
        self.assertEqual(operation(5,{'A':F(2),'B':F(9)},dict(settle_minimum=5)),{'A':5,'B':9})
    def test_redistribution_empty_and_conservation(self):
        s=dict(settle_threshold=0,tax_num=1,tax_den=3)
        self.assertEqual(operation(4,{'A':F(2),'B':F(3)},s),{'A':0,'B':0})
        d=operation(4,{'A':F(-1),'B':F(9)},s);self.assertEqual(d,{'A':3,'B':-3});self.assertEqual(sum(d.values()),0)
    def test_transfer_vs_external_compensation(self):
        b={'A':F(2),'B':F(0)};s=dict(settle_threshold=3,settle_fee=4,transfer_cap=2)
        d=operation(9,b,s);self.assertEqual(d,{'A':-4,'B':2});self.assertEqual(sum(d.values()),-2)
        s['settle_fee']=0;self.assertEqual(operation(9,b,s),{'A':0,'B':0})
        s['settle_threshold']=1;self.assertEqual(operation(3,b,s),{'A':-2,'B':2})
    def test_peer_snapshot_sign_and_no_debit(self):
        self.assertEqual(operation(8,{'A':F(2),'B':F(-3),'C':F(8)},dict(match_num=1,match_den=2)),{'A':2,'B':F(5,2),'C':F(1,2)})
    def test_all252_settlement_source_states_independent_projection(self):
        for g in ('public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction'):
            for v in range(3,10):
                for s in state_rows(g,v):
                    base=reference(g,base_variant(v),base_state(s));local=operation(v,base,s)
                    combined=local if v==5 else {p:base[p]+local[p] for p in base}
                    self.assertEqual(combined,reference(g,v,s))
    def test_no_instance_values_ids_answers_in_render(self):
        text=render_units([u['unit_id'] for u in self.bank],self.bank)
        self.assertNotIn('example_id',text);self.assertNotIn('answer',text)
        import re
        self.assertIsNone(re.search(r'R\d{2,}|\b\d{2,}\b',text))
    def test_price_contracts_distinct(self):
        for v,expected in ((0,'second'),(1,'first'),(2,'allpay')):
            texts=sorted(r['text'] for r in template('auction',v)['rules'])
            c=next(c for c in self.contracts if sorted(c['public_rule_texts'])==texts)
            self.assertEqual(c['unit_ids'][0],expected)
    def test_adapter_only_adjacent_duplicates(self):
        self.assertEqual(normalize('甲。 甲。乙。'),'甲。乙。')
        self.assertNotEqual(normalize('甲。乙。甲。'),normalize('甲。乙。'))
    def test_panel_fixed_and_balance(self):
        panel=jl(OUT/'pilot_public24.jsonl');prior=jl(ROOT/'results/coverage_fewshot_v1/pilot_public24.jsonl')
        self.assertFalse({p['sample_id'] for p in panel}&{p['sample_id'] for p in prior})
        jobs=jl(OUT/'pilot_jobs_frozen_disabled.jsonl');self.assertEqual(len(jobs),72)
        for i in range(0,72,3):self.assertEqual(len({j['sample_id'] for j in jobs[i:i+3]}),1)
        cfg=json.loads((OUT/'experiment_config.json').read_text(encoding='utf8'))
        self.assertFalse(cfg['enabled']);self.assertFalse(cfg['execution_authorized'])
if __name__=='__main__':unittest.main()
