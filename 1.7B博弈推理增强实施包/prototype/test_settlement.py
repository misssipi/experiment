"""Synthetic checks. No historical answers or private dataset required."""
import copy
import json
import unittest
from fractions import Fraction as F
from settlement import (Plan, Unsupported, InvalidPrediction, parse_base, prepare,
                        settle, PUBLIC, T3, BACKGROUND)


def custom(mode, b, **params):
    plan = Plan(tuple(b),mode,tuple(params.items()),())
    return settle(plan,b)


def fixture():
    rules = ['基础阶段：A获得初始资源eA。','基础阶段：B获得初始资源eB。']
    for p in 'AB':
        rules.extend([
            f'先只按标有“基础阶段”的条款计算{p}的结算前净收益base_{p}：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。',
            f'{p}结算顺序：先按正的base快照征税，再另加免税补助。税额为max(base_{p},0)*tax_num/tax_den，从{p}扣除，支付给外部机构。',
            f'外部机构无条件给{p}补助settle_grant；适用前述明确的计税顺序。'])
    return dict(participants=['A','B'],game_state=dict(eA=9,eB=2,tax_num=1,tax_den=3,settle_grant=3),
                public_constraints='。'.join(sorted(PUBLIC))+'。',question=T3,answer_format={},
                natural_language_rules=[dict(rule_id='R'+str(i),text=t) for i,t in enumerate(rules)])


class TestSettlement(unittest.TestCase):
    def test_two_orders_same_state(self):
        q=fixture()
        sub,p=prepare(q)
        self.assertEqual(set(sub['game_state']),{'eA','eB'})
        self.assertEqual(len(sub['natural_language_rules']),2)
        self.assertEqual(settle(p,{'A':9,'B':2})[0]['answer'],{'A':'9','B':'13/3'})
        for r in q['natural_language_rules']:
            r['text']=r['text'].replace('先按正的base快照征税，再另加免税补助','先加补助，再按base与补助之和的正值征税').replace(',0)*tax_num','+settle_grant,0)*tax_num')
        sub2,p2=prepare(q)
        self.assertEqual(sub,sub2)
        self.assertEqual(settle(p2,{'A':9,'B':2})[0]['answer'],{'A':'8','B':'10/3'})

    def test_negative_base(self):
        b={'A':-2,'B':-6}
        self.assertEqual(custom('grant_then_tax',b,tax_num=1,tax_den=3,settle_grant=3)[0]['answer'],{'A':'2/3','B':'-3'})

    def test_recipient_also_pays(self):
        out,trace=custom('redistribute',{'A':30,'B':6},tax_num=1,tax_den=3,settle_threshold=10)
        self.assertEqual(out['answer'],{'A':'20','B':'16'})
        self.assertEqual(trace['B']['tax'],'2')

    def test_no_recipient_boundary(self):
        out,t=custom('redistribute',{'A':10,'B':20},tax_num=1,tax_den=2,settle_threshold=10)
        self.assertEqual(out['answer'],{'A':'10','B':'20'})
        self.assertFalse(t['A']['recipient'])
        self.assertEqual(t['B']['tax'],'0')

    def test_multi_recipient(self):
        out,_=custom('redistribute',{'A':-2,'B':12,'C':0},tax_num=1,tax_den=2,settle_threshold=1)
        self.assertEqual(out['answer'],{'A':'1','B':'6','C':'3'})

    def test_peer_switch(self):
        b={'X':6,'Y':-3,'Z':2}
        out,_=custom('peer',b,match_num=1,match_den=2)
        self.assertEqual(out['answer'],{'X':'13/2','Y':'-1','Z':'7/2'})
        self.assertEqual(b,{'X':6,'Y':-3,'Z':2})

    def test_replacement(self):
        out,t=custom('floor',{'A':-2,'B':4,'C':9},settle_minimum=4)
        self.assertEqual(out['answer'],{'A':'4','B':'4','C':'9'})
        self.assertFalse(t['B']['replaced'])

    def test_floor_clause_scope(self):
        q=fixture()
        q['game_state']=dict(eA=2,eB=3,settle_minimum=4)
        rules=q['natural_language_rules']
        q['natural_language_rules']=[rules[2],rules[5]]
        for i,p in enumerate('AB'):
            q['natural_language_rules'].append(dict(rule_id='b'+p,text=f'基础阶段：{p}的初始资源项为e{p}。 但当base_{p}小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。'))
            q['natural_language_rules'].append(dict(rule_id='f'+p,text=f'仅当base_{p}严格小于settle_minimum，{p}的全部基础净收益由settle_minimum整体替代；原基础收益项不再累加，差额由外部机构补足。'))
        sub,plan=prepare(q)
        self.assertEqual(plan.mode,'floor')
        self.assertNotIn('settle_minimum',json.dumps(sub))
        q['natural_language_rules'][2]['text']=q['natural_language_rules'][2]['text'].replace('base_A','base_B')
        with self.assertRaises(Unsupported):prepare(q)

    def test_background_is_preserved(self):
        q=fixture()
        q['natural_language_rules'][1]['text']='基础阶段：B获得转入项eB。'
        q['public_constraints']+=BACKGROUND+'。'
        self.assertIn(BACKGROUND,prepare(q)[0]['public_constraints'])

    def test_renumber_and_shuffle(self):
        q=fixture()
        old=copy.deepcopy(q)
        _,p=prepare(q)
        self.assertEqual(q,old)
        q['natural_language_rules'].reverse()
        for i,r in enumerate(q['natural_language_rules']):r['rule_id']='Z'+str(i)
        _,p2=prepare(q)
        self.assertEqual((p.mode,p.params),(p2.mode,p2.params))

    def test_reject(self):
        for error in ('denominator','unknown','duplicate','missing','foreign','hidden','new_scope','orphantax','leak','missing_base','duplicate_base'):
            q=fixture()
            r=q['natural_language_rules']
            if error=='missing_base':del q['game_state']['eA']
            if error=='duplicate_base':r.append(dict(rule_id='base_copy',text=r[0]['text']))
            if error=='denominator':q['game_state']['tax_den']=0
            if error=='unknown':r[-1]['text']+='且对B例外。'
            if error=='duplicate':r.append(dict(rule_id='new',text=r[-1]['text']))
            if error=='missing':r.pop()
            if error=='foreign':r[3]['text']=r[3]['text'].replace('base_A','base_B')
            if error=='hidden':q['sample_id']='unavailable'
            if error=='new_scope':q['public_constraints']+='改用负数征税。'
            if error=='orphantax':q['game_state']['tax_fee']=5
            if error=='leak':q['game_state']['base_A']=9
            with self.subTest(error=error),self.assertRaises(Unsupported):prepare(q)

    def test_exact_parse(self):
        self.assertEqual(parse_base('{"answer":{"A":0.125,"B":"-3/7"}}',('A','B')),{'A':F(1,8),'B':F(-3,7)})

    def test_bad_predictions(self):
        for raw in ('','{}','{"answer":{"A":true,"B":1}}','{"answer":{"A":"5/0","B":1}}',
                    '{"answer":{"A":1,"A":1,"B":1}}','{"answer":{"A":1}}',
                    '{"answer":{"A":1,"B":2,"C":0}}','{"answer":{"A":"1+1","B":2}}'):
            with self.subTest(raw=raw),self.assertRaises(InvalidPrediction):parse_base(raw,('A','B'))


if __name__=='__main__':
    unittest.main()
