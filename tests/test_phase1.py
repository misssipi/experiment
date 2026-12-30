import json
import random
import unittest
from fractions import Fraction as F
from src.phase1_games import GAMES,specification,states,validate
from src.phase1_protocol import messages,parse_response
from scripts.phase1_oracle import reference,ledger
from scripts.score_phase1 import score
from scripts.phase1_statistics import paired_bootstrap

class Phase1Tests(unittest.TestCase):
    def test_manual_examples(self):
        cases=[('public_goods',0,1,{'A':F(47,4),'B':F(51,4)}),
               ('public_goods',2,1,{'A':F(11),'B':F(27,2)}),
               ('trust',0,1,{'A':F(11),'B':F(9)}),
               ('ultimatum',1,1,{'A':F(7),'B':F(-1)}),
               ('prisoners_dilemma',2,2,{'A':F(-1),'B':F(-1)}),
               ('dictator',2,1,{'A':F(7),'B':F(9)}),
               ('auction',0,1,{'A':F(5),'B':F(0),'C':F(0)}),
               ('auction',2,1,{'A':F(5),'B':F(-4),'C':F(-1)})]
        for game,var,idx,want in cases:
            with self.subTest(game=game,variant=var):
                self.assertEqual(reference(game,var,states(game,var)[idx])['payoffs'],want)
                self.assertEqual(ledger(game,var,states(game,var)[idx])[0],want)

    def test_seeded_crosscheck_and_properties(self):
        rng=random.Random(20261213); checked=0
        for game in GAMES:
            for variant in range(3):
                for _ in range(100):
                    s={k:(v if type(v) is bool or type(v) is str else rng.randrange(21)) for k,v in states(game,variant)[1].items()}
                    if 'm' in s: s['m']=rng.randrange(1,5)
                    if game=='public_goods':
                        s['cA']=rng.randrange(s['eA']+1);s['cB']=rng.randrange(s['eB']+1)
                        s['m_den']=rng.randrange(2,10);s['m_num']=rng.randrange(s['m_den']+1,2*s['m_den'])
                    if game=='trust': s['sent']=rng.randrange(s['eA']+1);s['returned']=rng.randrange(s['m']*s['sent']+1)
                    if game=='ultimatum': s['offer']=rng.randrange(s['pot']+1);s['accept']=bool(rng.randrange(2))
                    if game=='prisoners_dilemma': s.update(T=5,R=3,P=1,S=0,aA=rng.choice('CD'),aB=rng.choice('CD'))
                    if game=='dictator': s['gift']=rng.randrange(s['endowment']+1)
                    ref=reference(game,variant,s)['payoffs']; other,_=ledger(game,variant,s)
                    self.assertEqual(ref,other);checked+=1
                    if game=='dictator' and variant==0:self.assertEqual(sum(ref.values()),s['endowment'])
                    if game=='trust' and variant==0:self.assertEqual(sum(ref.values()),s['eA']+s['eB']+(s['m']-1)*s['sent'])
                    if game=='public_goods' and variant in (0,2):self.assertEqual(sum(ref.values()),s['eA']+s['eB']+(F(s['m_num'],s['m_den'])-1)*(s['cA']+s['cB']))
        self.assertEqual(checked,1800)

    def test_invalid_states(self):
        for game in GAMES:
            for variant in range(3):
                s=states(game,variant)[0]
                with self.assertRaises(ValueError):validate(game,variant,dict(s,unexpected=1))
                numeric=next(k for k,v in s.items() if type(v)is int)
                for bad in (-1,True,0.5,1000001):
                    with self.assertRaises(ValueError):validate(game,variant,dict(s,**{numeric:bad}))
        for game,field in [('public_goods','cA'),('trust','returned'),('ultimatum','offer'),('dictator','gift')]:
            s=states(game,0)[0]
            with self.assertRaises(ValueError): validate(game,0,dict(s,**{field:100}))

    def test_prompt_whitelist(self):
        from src.phase1_protocol import PUBLIC_FIELDS
        row={k:'public' for k in PUBLIC_FIELDS};row['gold_answer']='PRIVATE_SENTINEL'
        self.assertNotIn('PRIVATE_SENTINEL',json.dumps(messages(row)))
        for s in ('{"answer":{},"answer":{}}','```json\n{}\n```','{"answer":NaN}'):
            self.assertFalse(parse_response(s)['protocol_valid'])

    def test_metrics_missing_invalid_and_fraction(self):
        def g(sid,task,answer):return dict(sample_id=sid,group_id='g',rule_template_id='t',game_type='test',task_type=task,answer=answer)
        gold=[g('i','identification',{'rule_ids':['K2','K7']}),g('n','single',{'value':'1/2'}),g('b','condition',{'active':True}),g('m','combined',{'A':'2'})]
        pred=[dict(sample_id='i',response_text='{"answer":{"rule_ids":["K2"]}}'),dict(sample_id='n',response_text='{"answer":{"value":"0.5"}}'),dict(sample_id='b',response_text='{"answer":{"active":1}}')]
        r=score(pred,gold)
        self.assertEqual(r['summary']['correct'],1);self.assertEqual(r['summary']['total'],4)
        self.assertEqual(r['summary']['answer_schema_valid'],2)
        self.assertAlmostEqual(r['by_task']['identification']['end_to_end_macro_f1'],2/3)
        self.assertEqual(r['by_task']['single']['mae_given_valid_numeric_answer'],'0')
        from scripts.score_phase1 import numeric
        for unsafe in ('1e999999999999',True,0.5,'NaN','1/0'):
            with self.assertRaises((ValueError,ZeroDivisionError)):numeric(unsafe)
        with self.assertRaises(ValueError):score(pred+pred,gold)

    def test_paired_bootstrap_rejects_unpaired(self):
        row=dict(sample_id='s',group_id='g',rule_template_id='t',task_type='single',correct=True)
        r=paired_bootstrap([row],[row],repetitions=100)
        self.assertEqual(r['percentile_95_interval'],[0,0])
        with self.assertRaises(ValueError):paired_bootstrap([row],[])

    def test_condition_boundary_and_applicability(self):
        for game in ('public_goods','trust','dictator'):
            expected=[False,True,True]
            self.assertEqual([reference(game,1,s)['condition'] for s in states(game,1)],expected)
        for game in GAMES:
            for variant in range(3):
                for s in states(game,variant):
                    r=reference(game,variant,s)
                    self.assertLess(max(r['active_indices']),len(specification(game,variant)['rules']))

    def test_pilot_requires_new_authorization_before_reading_key(self):
        from unittest.mock import patch
        from scripts.run_phase1_pilot import main
        with patch('scripts.run_phase1_pilot.Config.from_env') as environment:
            with self.assertRaises(SystemExit):main(execute=True)
            environment.assert_not_called()

    def test_pilot_manifest_binding(self):
        from scripts.run_phase1_pilot import validate_plan
        with self.assertRaises(ValueError):validate_plan({'request_sha256':'wrong'},b'[]',b'[]')

if __name__=='__main__':unittest.main()
