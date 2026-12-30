"""Source-path semantics and one-example paired-request safeguards, offline."""
import copy,json,re,unittest
from scripts.abstract_fewshot_common import BANK,jl,read,digest,sha
from scripts.review_abstract_branches_v11 import OUT,OLD,differences
from src.abstract_fewshot_v11 import compile_branch_example,present,verify_region,body
from scripts.audit_abstract_fewshot import run,closed_reference
from scripts.prepare_abstract_top1_v11 import METHODS

class SourcePathTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bank={e['example_id']:e for e in jl(BANK)}
    def source(self,family,index=0):return copy.deepcopy(self.bank['fs-v05-'+family+'-s'+str(index)+'-combined'])
    def render(self,e):return present(compile_branch_example(e))
    def test_outer_trigger_and_override_not_lost(self):
        for family in ('prisoners_dilemma-v0','prisoners_dilemma-v2','ultimatum-v0','ultimatum-v2'):
            a,b=[compile_branch_example(self.source(family,i)) for i in (0,1)]
            self.assertTrue(differences(a,b)['outer_activation']);self.assertNotEqual(present(a),present(b))
        a,b=[compile_branch_example(self.source('ultimatum-v2',i)) for i in (0,1)]
        self.assertEqual(differences(a,b)['override_activation'],['minimum_B'])
    def test_nested_zero_contribution_branch(self):
        a,b=[compile_branch_example(self.source('public_goods-v2',i)) for i in (0,1)]
        self.assertFalse(differences(a,b)['outer_activation'])
        self.assertEqual(set(differences(a,b)['nested_conditions']),{'share_A','share_B'})
        self.assertNotEqual(present(a),present(b))
        self.assertFalse(verify_region(a,self.source('public_goods-v2',1)['question']['game_state']))
    def test_auction_ties_preserved_but_loser_order_not_invented(self):
        a,b=[compile_branch_example(self.source('auction-v2',i)) for i in (0,1)]
        self.assertNotEqual(present(a),present(b))
        self.assertEqual([s for s in a['path']['steps'] if s['role']=='winner'][0]['selector_choices'][0]['selected_subject'],'A')
        self.assertEqual([s for s in b['path']['steps'] if s['role']=='winner'][0]['selector_choices'][0]['selected_subject'],'A')
        x=self.source('auction-v2');x['question']['game_state'].update(bidA=11,bidB=7,bidC=3)
        y=copy.deepcopy(x);y['question']['game_state'].update(bidB=2,bidC=6)
        self.assertEqual(self.render(x),self.render(y))
    def test_unconditional_zero_amount_not_an_activation_branch(self):
        for family in ('dictator-v0','dictator-v2','trust-v0','trust-v3','public_goods-v3'):
            self.assertEqual(self.render(self.source(family,0)),self.render(self.source(family,1)))
        x=self.source('dictator-v0');x['question']['game_state']['gift']=0
        y=copy.deepcopy(x);y['question']['game_state']['gift']=3
        self.assertEqual(self.render(x),self.render(y))
    def test_region_rejects_cross_branch_and_preserves_formula(self):
        for family in ('ultimatum-v2','prisoners_dilemma-v2','public_goods-v2'):
            x=self.source(family);compiled=compile_branch_example(x)
            self.assertTrue(verify_region(compiled,x['question']['game_state']))
            self.assertFalse(verify_region(compiled,self.source(family,1)['question']['game_state']))
            self.assertEqual(run(compiled['contract'],x['question']['game_state'])[2],closed_reference(compiled['contract'],x['question']['game_state']))
    def test_cached_source_answer_and_values_not_renderer_inputs(self):
        x=self.source('ultimatum-v2',1);y=copy.deepcopy(x);y['answer']={'A':9876543,'B':1234567}
        for c in y['verification']['claims']:c.update(value=9876543,active=False,bindings={})
        y['verification']['event_trace']=[]
        self.assertEqual(self.render(x),self.render(y))
    def test_abstract_no_numeric_state_ID_or_final_payoff(self):
        for r in jl(OUT/'selected_source_renderings24.jsonl'):
            text=r['rendered_example'];self.assertIsNone(re.search(r'\bR\d+\b',text));self.assertNotIn('game_state',text)
            self.assertTrue(set(re.findall(r'(?<![A-Za-z_])\d+(?:\.\d+)?',text))<={'0','1','2'})
            self.assertTrue(all(isinstance(v,str) and not re.fullmatch(r'[+-]?\d+(?:/\d+)?',v) for v in json.loads(text)['结果关系'].values()))

class FrozenTop1Test(unittest.TestCase):
    def test_all24_branch_decisions_accounted_for(self):
        rows=jl(OUT/'pair_branch_audit24.jsonl');self.assertEqual(len(rows),24)
        self.assertEqual(sum(r['abstract_identical'] for r in rows),11)
        self.assertEqual(sum(bool(r['differences']['outer_activation']) for r in rows),8)
        self.assertEqual(sum(bool(r['differences']['nested_conditions']) for r in rows),1)
        self.assertEqual(sum(bool(r['differences']['selector_or_tie']) for r in rows),4)
        self.assertTrue(all(r['abstract_identical']==(not any(r['differences'].values())) for r in rows))
    def test_same_top1_same_settings_and_balanced_order(self):
        jobs=jl(OUT/'jobs_top1_frozen_disabled48.jsonl');parents=jl(OLD/'jobs_frozen_disabled48.jsonl')
        choices={c['sample_id']:c for c in jl(OLD/'retrieval_choices24_unchanged.jsonl')}
        self.assertEqual(len(jobs),48)
        self.assertEqual(len({j['job_id'] for j in jobs}),48)
        for j,p in zip(jobs,parents):
            self.assertEqual(j['sample_id'],p['sample_id']);self.assertEqual(j['ordinal'],p['ordinal'])
            self.assertFalse(j['enabled']);self.assertEqual(j['payload_sha256'],digest(j['payload']))
            self.assertEqual(j['example_ids'],choices[j['sample_id']]['example_ids'][:1])
            self.assertEqual(j['payload']['options'],p['payload']['options'])
            self.assertEqual(j['payload']['messages'][0],p['payload']['messages'][0])
            self.assertEqual(j['payload']['messages'][2:],p['payload']['messages'][2:])
        for a,b in zip(jobs[::2],jobs[1::2]):
            self.assertEqual(a['sample_id'],b['sample_id']);self.assertEqual(a['example_ids'],b['example_ids'])
            self.assertEqual({a['method'],b['method']},set(METHODS))
            for j in (a,b):
                content=j['payload']['messages'][1]['content'];model=json.loads(content.split('\n',1)[1])
                self.assertIsInstance(model,dict)
                self.assertTrue(content.startswith('以下为一个已解示例：\n'))
        balance=read(OUT/'order_balance.json')
        self.assertEqual(balance['overall_original_first'],12)
        self.assertTrue(all(v==dict(original_first=2,abstract_first=2) for v in balance['per_game'].values()))
    def test_disabled_and_budget_and_exposure_NA(self):
        cfg=read(OUT/'experiment_config_disabled.json');self.assertFalse(cfg['enabled']);self.assertFalse(cfg['execution_authorized'])
        self.assertEqual(cfg['fixed_examples'],1);self.assertEqual(cfg['calls'],48)
        token=read(OUT/'offline_token_budget_receipt.json');self.assertTrue(token['all216_calibration_match'] and token['all_fit'])
        self.assertLessEqual(token['max_input']+8192+256,16384)
        protocol=read(OUT/'evaluation_protocol_frozen.json')
        self.assertEqual(protocol['exposure_specific_metrics'][METHODS[1]]['full_concrete_example_answer_equal'],'NA_NOT_EXPOSED_NOT_ZERO')
        self.assertIn('source instance symbolic branch premise incorrectly adopted as a target fact',protocol['symmetric_review']['labels'])

if __name__=='__main__':unittest.main()
