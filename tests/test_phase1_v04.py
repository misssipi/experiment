import ast
import json
import random
import unittest
from fractions import Fraction as F
from pathlib import Path
from src.phase1_games import GAMES
from src.phase1_protocol import messages
from src.shortcut_baselines import Majority,predict
from scripts.phase1_v04_templates import template,states,reference,ledger,annotate,validate,calculate

ROOT=Path(__file__).resolve().parents[1]
class RevisionTests(unittest.TestCase):
    def test_corpus_and_exact_public_text_pairs(self):
        path=ROOT/'data/phase1_development_v04/samples.jsonl'
        rows=[json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(rows),432);self.assertEqual(len({r['sample_id'] for r in rows}),432)
        for game in GAMES:
            for v in range(3):
                contexts={json.dumps(r['natural_language_rules'],sort_keys=True) for r in rows if r['rule_template_id']==f'{game}-v{v}'}
                self.assertEqual(len(contexts),1)

    def test_compound_rule_and_zero_threshold(self):
        s=states('public_goods',1)[4]
        active,_,p=annotate(template('public_goods',1),s,'A')
        self.assertNotIn('bonus_A',active);self.assertEqual(p['A'],F(55,4))
        s=states('trust',1)[4]
        active,truth,p=annotate(template('trust',1),s,'B')
        self.assertFalse(truth);self.assertNotIn('bonus_B',active);self.assertEqual(p['B'],2)
        s=states('trust',1)[5]
        self.assertTrue(annotate(template('trust',1),s,'B')[1])

    def test_override_is_exclusive_and_external(self):
        t=template('ultimatum',2)
        for offer in (0,3,4,10):
            s=dict(states('ultimatum',2)[1],offer=offer)
            roles,_,p=annotate(t,s,'B')
            self.assertEqual(p['B'],max(offer,4));self.assertEqual(p['A'],10-offer)
            self.assertEqual(sum(x in roles for x in ('accepted_B','minimum_B')),1)
        s=dict(states('ultimatum',2)[1],accept=False)
        roles,_,p=annotate(t,s,'B');self.assertEqual(roles,['rejected_B']);self.assertEqual(p,{'A':1,'B':2})

    def test_zero_amount_unconditional_not_no_rules(self):
        t=template('dictator',0);roles,_,p=annotate(t,states('dictator',0)[0],'B')
        self.assertEqual(roles,['gift_B']);self.assertEqual(p['B'],0)
        for who in ('A','B'):
            roles,_,_=annotate(template('public_goods',0),states('public_goods',0)[0],who)
            self.assertEqual(len(roles),3);self.assertNotIn('pool',roles)

    def test_seeded_1800_formula_ledger_annotation(self):
        rng=random.Random(20261214);n=0
        for game in GAMES:
            for v in range(3):
                t=template(game,v)
                for _ in range(100):
                    s={k:(x if type(x)in(str,bool) else rng.randrange(21)) for k,x in states(game,v)[1].items()}
                    if 'm'in s:s['m']=rng.randrange(1,5)
                    if game=='public_goods':
                        s.update(m_den=4,m_num=rng.randrange(5,8));s['cA']=rng.randrange(s['eA']+1);s['cB']=rng.randrange(s['eB']+1)
                    if game=='trust':s['sent']=rng.randrange(s['eA']+1);s['returned']=rng.randrange(s['m']*s['sent']+1)
                    if game=='ultimatum':
                        s['offer']=rng.randrange(s['pot']+1);s['accept']=bool(rng.randrange(2))
                        if v==2:s['minimum']=rng.randrange(s['pot']+1)
                    if game=='prisoners_dilemma':s.update(T=8,R=5,P=2,S=0,aA=rng.choice('CD'),aB=rng.choice('CD'))
                    if game=='dictator':s['gift']=rng.randrange(s['endowment']+1)
                    p=reference(game,v,s)['payoffs'];q=ledger(game,v,s)[0];atoms=annotate(t,s,t['participants'][0])[2]
                    self.assertEqual(p,q);self.assertEqual(q,atoms);n+=1
        self.assertEqual(n,1800)

    def test_scope_and_no_gold_in_public_messages(self):
        rows=[json.loads(x) for x in (ROOT/'data/phase1_development_v04/samples.jsonl').read_text(encoding='utf-8').splitlines()]
        for r in rows:
            r['gold_answer']='DO_NOT_SEND_GOLD';r['gold_dependencies']='DO_NOT_SEND_GOLD'
            text=json.dumps(messages(r),ensure_ascii=False)
            self.assertNotIn('DO_NOT_SEND_GOLD',text)
        for path in ('src/shortcut_baselines.py','scripts/run_phase1_v04_pilot.py'):
            tree=ast.parse((ROOT/path).read_text(encoding='utf-8'))
            imports=[n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
            self.assertFalse(any('oracle'in x or 'v04_templates'in x for x in imports))

    def test_majority_cannot_fit_evaluation_group(self):
        sample=dict(sample_id='x',group_id='g',task_type='identification',game_type='test',question='目标参与者为A',natural_language_rules=[dict(rule_id='K1',text='A的资源项。')])
        fitted=Majority().fit([sample],{'x':{'rule_ids':['K1']}})
        with self.assertRaises(ValueError):predict(sample,'majority',majority=fitted)
        self.assertEqual(predict(sample,'random',1),predict(sample,'random',1))

    def test_plan_pairing_and_pending_quality_gate(self):
        from scripts.run_phase1_v04_pilot import frozen,main
        from unittest.mock import patch
        plan,requests=frozen();self.assertEqual(plan['groups'],36);self.assertEqual(len(requests),144)
        # Mock gate status; test stays valid after real phase approval/completion.
        with patch('scripts.run_phase1_v04_pilot.frozen',return_value=(dict(plan,quality_gate_passed=False),requests)),patch('scripts.run_phase1_v04_pilot.Config.from_env') as env:
            with self.assertRaises(SystemExit):main(True)
            env.assert_not_called()

    def test_exact_dag_isomorphism_separates_same_degree_graphs(self):
        from scripts.audit_template_diversity import dag_isomorphic
        cycle={'data_dependency_edges':[(f'a{i}',f'final_{j}') for i in range(4) for j in (i,(i+1)%4)]}
        disconnected={'data_dependency_edges':[(f'b{i}',f'final_{j}') for i in range(4) for j in ((0,1) if i<2 else (2,3))]}
        self.assertIsNone(dag_isomorphic(cycle,disconnected))
        renamed={'data_dependency_edges':[(a.replace('a','b'),b.replace('final_','final_x')) for a,b in cycle['data_dependency_edges']]}
        self.assertIsNotNone(dag_isomorphic(cycle,renamed))

if __name__=='__main__':unittest.main()
