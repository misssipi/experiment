"""Synthetic software checks, no model or historical prompts."""
import json
import unittest
from fractions import Fraction as F
from postings import prepare_base, base_from_final, model_input, Invalid, Unsupported

def prepare(lines, state, who='AB'):
    return prepare_base(participants=list(who),game_state=state,
        natural_language_rules=[dict(rule_id='R'+str(8*i+3),text=x) for i,x in enumerate(lines)])

def answer(plan,tags):
    return base_from_final(plan,json.dumps({'answer':{'s'+str(i+1):v for i,v in enumerate(tags)}}))

PG=['只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。',
    'A获得公共池的一半，作为公共分配收益项。',
    'B获得公共池的一半，作为公共分配收益项。']
PG_STATE=dict(m_num=5,m_den=3,cA=1,cB=4)
UG=['accept是B已作出的接受行动。仅当accept为true，A获得pot-offer的接受收益项。',
    '仅当accept为true，B获得offer的接受分配收益项。',
    '仅当accept为false，A的拒绝收益项为0；与A的接受收益互斥。',
    '仅当accept为false，B的拒绝收益项为0；与B的接受收益互斥。']
UG_STATE=dict(pot=48,offer=7,accept=True)
AUCTION=['中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，同价按A优先于B优先于C决胜。本条只定胜者，不直接记收益。',
         '中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。']
for actor in 'ABC':
    AUCTION += [f'仅当winner为{actor}，{actor}的物品价值收益项记为自身估值value{actor}；未胜出时本条不触发。',
                f'仅当winner为{actor}，从{actor}收益中扣除price作为第二价格支付。']
BIDS=dict(bidA=6,bidB=1,bidC=6,valueA=19,valueB=27,valueC=20)

class TestPostings(unittest.TestCase):
    def test_subtraction(self):
        p=prepare(UG,UG_STATE)
        self.assertEqual(answer(p,['+A','+B','X','X'])[0],dict(A=41,B=7))

    def test_deactivated_vs_active_zero(self):
        p=prepare(UG,dict(UG_STATE,accept=False))
        b,t=answer(p,['X','X','+A','+B'])
        self.assertEqual(b,dict(A=0,B=0))
        self.assertEqual(t[-1]['label'],'+B')
        self.assertEqual(t[0]['label'],'X')

    def test_local_override(self):
        lines=UG[:]
        lines[1]='仅当accept为true，B的接受分配项为offer。若后述保底替代规则生效，本条不再作为最终生效项，不与保底项叠加。'
        lines+=['仅当accept为true且offer小于minimum，B的接受分配项由minimum替代offer；本条覆盖普通B接受分配项，不是再加minimum。外部机构承担补足差额，A仍保留pot-offer。']
        p=prepare(lines,dict(UG_STATE,minimum=10))
        self.assertEqual(answer(p,['+A','X','X','X','+B'])[0],dict(A=41,B=10))
        # A mistaken double-posting by the model must remain observable.
        self.assertEqual(answer(p,['+A','+B','X','X','+B'])[0]['B'],17)

    def test_pool_is_not_a_posting(self):
        p=prepare(PG,PG_STATE)
        self.assertEqual(len(p.items),2)
        self.assertEqual(answer(p,['+A','+B'])[0],dict(A=F(25,6),B=F(25,6)))

    def test_second_price_with_tie(self):
        p=prepare(AUCTION,BIDS,'ABC')
        self.assertEqual(answer(p,['+A','-A','X','X','X','X'])[0],dict(A=13,B=0,C=0))
        # A different legally formatted decision produces a different result.
        self.assertEqual(answer(p,['X','X','X','X','+C','-C'])[0],dict(A=0,B=0,C=14))

    def test_all_pay(self):
        p=prepare(AUCTION[:1]+[f'仅当winner为{x}，{x}的物品价值收益项记为自身估值value{x}；未胜出时本条不触发。' for x in 'ABC']+
          [f'无论是否胜出，从{x}收益中扣除自己的bid{x}作为全支付拍卖的支付项，包括报价为0时。' for x in 'ABC'],BIDS,'ABC')
        self.assertEqual(answer(p,['+A','X','X','-A','-B','-C'])[0],dict(A=13,B=-1,C=-6))

    def test_no_answer_in_choices(self):
        a,sch=model_input(prepare(UG,UG_STATE))
        b,sh2=model_input(prepare(UG,dict(UG_STATE,accept=False)))
        self.assertEqual(sch,sh2)
        self.assertEqual(a['rules'],b['rules'])
        self.assertNotIn('R3',str(a))
        self.assertEqual(sch['properties']['answer']['required'],['s1','s2','s3','s4'])

    def test_no_correction_of_model_errors(self):
        p=prepare(UG,UG_STATE)
        self.assertEqual(answer(p,['-B','+A','X','X'])[0],dict(A=7,B=-41))

    def test_trust_transfer_and_own_cost(self):
        p=prepare(['A的初始资源项为eA，转出成本另扣。','从A收益中扣除已转出的sent，包括sent为0时。',
           'A获得B返还的returned，包括returned为0时。','B的初始资源项为eB。',
           'B获得m*sent的转入收益项，包括sent为0时。','从B收益中扣除其已返还的returned，包括returned为0时。'],
           dict(eA=9,eB=7,sent=4,returned=5,m=3))
        self.assertEqual(answer(p,['+A','-A','+A','+B','+B','-B'])[0],dict(A=10,B=14))

    def test_duplicate_unknown_and_unsafe_inputs(self):
        for lines, state in [(UG+UG[:1],UG_STATE),(UG,dict(UG_STATE,gold=10)),
            (['从B收益中扣除所有收入。'],{}),(PG,dict(PG_STATE,m_den=0)),
            (PG[1:],PG_STATE),(UG,dict(pot=48,accept=True))]:
            with self.assertRaises(Unsupported):prepare(lines,state)

    def test_missing_price_or_wrong_tie(self):
        for lines in [AUCTION[:1]+AUCTION[2:], AUCTION[1:],
                      [x.replace('包含并列','不包含并列') for x in AUCTION]]:
            with self.assertRaises(Unsupported):prepare(lines,BIDS,'ABC')

    def test_protocol(self):
        p=prepare(PG,PG_STATE)
        for raw in ['', '{}', '{"answer":{"s1":"+A"}}','{"answer":{"s1":"+C","s2":"X"}}',
                    '{"answer":{"s1":"X","s1":"+B","s2":"+B"}}',
                    '{"answer":{"s1":"+A","s2":"X","s3":"X"}}','{"answer":{"s1":2,"s2":"X"}}']:
            with self.assertRaises(Invalid):base_from_final(p,raw)

if __name__=='__main__': unittest.main()
