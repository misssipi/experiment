"""Source-semantic and frozen-proposal checks, never model generation."""
import copy,json,re,subprocess,sys,unittest,collections
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.abstract_fewshot import compile_example,present,normalize
from scripts.abstract_fewshot_common import BANK,OUT,jl,read,digest
from scripts.audit_abstract_fewshot import run,closed_reference

class AbstractFewshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank=jl(BANK);cls.renderings=jl(OUT/'abstract_renderings108.jsonl');cls.jobs=jl(OUT/'jobs_frozen_disabled48.jsonl')
    def ex(self,family):return next(e for e in self.bank if e['source_template_id']==family and e['task_type']=='combined')
    def test_no_concrete_state_answer_or_activation_dependency(self):
        e=copy.deepcopy(self.ex('ultimatum-v2'));before=present(compile_example(e))
        e['question']['game_state']={'sentinel':999983};e['answer']={'A':'999979'};e['concise_reasoning']='PRIVATE_NUMERICAL_SENTINEL'
        for c in e['verification']['claims']:c.update(active=False,value='999961',bindings={'sentinel':'999959'})
        self.assertEqual(present(compile_example(e)),before);self.assertNotRegex(before,r'R\d{3}|9999|"game_state"|"answer"')
    def test_inactive_source_branch_retained_not_generalized(self):
        e=self.ex('ultimatum-v2');self.assertFalse(e['question']['game_state']['accept'])
        ir=compile_example(e);nodes={n['role']:n for n in ir['nodes']}
        self.assertIn('minimum_B',nodes);self.assertIn('offer < minimum',nodes['minimum_B']['guard'])
        s=dict(accept=True,pot=17,offer=0,minimum=4,outsideA=1,outsideB=2)
        _,_,net=run(ir,s);self.assertEqual(net,{'A':17,'B':4})
        s['accept']=False;_,_,net=run(ir,s);self.assertEqual(net,{'A':1,'B':2})
    def test_no_minimum_double_count_boundary(self):
        ir=compile_example(self.ex('ultimatum-v2'))
        _,active,net=run(ir,dict(accept=True,pot=17,offer=4,minimum=4,outsideA=1,outsideB=2))
        self.assertTrue(active['accepted_B']);self.assertFalse(active['minimum_B']);self.assertEqual(net,{'A':13,'B':4})
    def test_zero_contribution_condition_and_active_zero_amount(self):
        ir=compile_example(self.ex('public_goods-v2'));env,active,net=run(ir,dict(eA=7,eB=9,cA=0,cB=0,m_num=3,m_den=2))
        self.assertEqual(net,{'A':7,'B':9});self.assertTrue(active['share_A']);self.assertEqual(env['share_A'],0)
    def test_fixed_snapshot_transfer_scope_and_direction(self):
        ir=compile_example(self.ex('trust-v3'));s=dict(eA=13,eB=5,sent=0,returned=0,m=3,settle_threshold=13,transfer_cap=3)
        env,_,net=run(ir,s);self.assertEqual(env['base_A'],13);self.assertEqual(net,{'A':10,'B':8});self.assertEqual(env['base_A'],13)
        node=next(n for n in ir['nodes'] if n['role']=='base_A');self.assertNotIn('settle_debit_A',node['snapshot_scope'])
    def test_second_price_tie_and_allpay_loser_cost(self):
        s=dict(bidA=4,bidB=4,bidC=1,valueA=19,valueB=17,valueC=13)
        env,_,net=run(compile_example(self.ex('auction-v0')),s);self.assertEqual(env['winner'],'A');self.assertEqual(env['price'],4);self.assertEqual(net,{'A':15,'B':0,'C':0})
        _,_,net=run(compile_example(self.ex('auction-v2')),s);self.assertEqual(net,{'A':15,'B':-4,'C':-1})
    def test_rule_constants_half_and_extra_match_retained(self):
        pg=compile_example(self.ex('public_goods-v0'));self.assertEqual(next(n['expression'] for n in pg['nodes'] if n['role']=='share_A'),'pool / 2')
        d=compile_example(self.ex('dictator-v2'));self.assertIn('m - 1',next(n['expression'] for n in d['nodes'] if n['role']=='match_B'))
        self.assertEqual(d['result_type'],self.ex('dictator-v2')['question']['answer_format'])
    def test_fail_closed_unsupported_expression(self):
        with self.assertRaises(ValueError):normalize('state.secret')
        with self.assertRaises(ValueError):normalize('__import__("os")')
    def test_original_F2_baseline_exact_and_only_example_message_changes(self):
        parent={j['sample_id']:j for j in jl(ROOT/'results/coverage_fewshot_v1/execution96/jobs_frozen.jsonl') if j['method']=='G1'}
        for j in self.jobs:
            p=j['payload'];q=parent[j['sample_id']]['payload'];self.assertEqual(j['example_ids'],parent[j['sample_id']]['example_ids'])
            self.assertEqual(p['messages'][0],q['messages'][0]);self.assertEqual(p['messages'][2],q['messages'][2])
            self.assertEqual({k:v for k,v in p.items() if k!='messages'},{k:v for k,v in q.items() if k!='messages'})
            self.assertEqual(digest(p),j['payload_sha256'])
            if j['method']=='H0_ORIGINAL':self.assertEqual(p,q)
    def test_48_scope_order_balance_and_duplicate_slots_preserved(self):
        js=self.jobs;self.assertEqual(len(js),48);self.assertEqual(len({j['job_id'] for j in js}),48);self.assertTrue(all(not j['enabled'] for j in js))
        self.assertEqual({j['seed'] for j in js},{20261216});pairs=collections.defaultdict(list)
        for j in js:pairs[j['sample_id']].append(j)
        self.assertEqual(len(pairs),24)
        for ps in pairs.values():self.assertEqual(len(ps),2);self.assertEqual(abs(ps[0]['ordinal']-ps[1]['ordinal']),1)
        b=read(OUT/'order_balance.json');self.assertEqual(b['overall_original_first'],12)
        self.assertTrue(all(v=={'original_first':2,'abstract_first':2} for v in b['per_game'].values()))
        self.assertEqual(b['duplicate_abstract_pairs'],24)
        for j in js:self.assertEqual(len(j['example_ids']),2)
    def test_context_budget(self):
        r=read(OUT/'offline_token_budget_receipt.json');self.assertTrue(r['all216_calibration_match']);self.assertEqual(r['tensors_read'],0)
        self.assertTrue(all(t['input_tokens']+t['output_cap']+t['margin']<=t['context'] for t in jl(OUT/'static_input_tokens48.jsonl')))
    def test_deleted_answer_exposure_is_NA_not_zero_interference(self):
        p=read(OUT/'evaluation_protocol_frozen.json')
        self.assertEqual(p['exposure_specific_metrics']['H1_ABSTRACT']['full_concrete_example_answer_equal'],'NA_NOT_EXPOSED_NOT_ZERO')
        self.assertIn('target binding/subject/dependency/settlement error regardless of representation',p['common_mechanism_endpoints'])
    def test_source_process_blocks_targets_gold_and_network(self):
        code="from scripts.abstract_fewshot_common import source_only_guard; import socket; source_only_guard([]);\nfor action in [lambda:open('results/x/offline_reference/gold.jsonl'),lambda:open('results/x/public_targets.jsonl'),lambda:socket.socket().connect(('203.0.113.1',443))]:\n try:action()\n except PermissionError:pass\n else:raise AssertionError('Source guard failed')"
        p=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True,encoding='utf-8');self.assertEqual(p.returncode,0,p.stderr)
if __name__=='__main__':unittest.main()
