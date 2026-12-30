import unittest,copy,json,hashlib,ast
from pathlib import Path
from src.structure_retrieval_v11 import extract,StructureRetriever
from src.structure_retrieval import StructureRetriever as V1
from scripts.structure_v11_semantic_audit import compare,coverage
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/structure_retrieval_v11'
def q(text):return dict(natural_language_rules=[dict(rule_id='R001',text=text)],participants=['A','B'],game_state={'x':1},question='计算所有参与者最终净收益',answer_format={},public_constraints='覆盖 优先')
def e(i,text):return dict(example_id=str(i),task_type='combined',question=q(text))

class Features(unittest.TestCase):
    def test_comparator_direction(self):
        for a,b in [('大于','小于'),('不少于','不多于'),('大于','不少于')]:
            self.assertNotEqual(extract(q('仅当x'+a+'0，A获得奖励'),'combined')['features'],extract(q('仅当x'+b+'0，A获得奖励'),'combined')['features'])
    def test_boolean(self):
        self.assertNotEqual(extract(q('仅当accept为true，A获得收益'),'combined')['features'],extract(q('仅当accept为false，A获得收益'),'combined')['features'])
    def test_logic(self):
        self.assertNotEqual(extract(q('仅当x大于0且y小于0，A获得收益'),'combined')['features'],extract(q('仅当x大于0或y小于0，A获得收益'),'combined')['features'])
    def test_nested_logic_unknown(self):
        self.assertIn('nested_condition_scope',extract(q('仅当(x大于0或y大于0)且z小于0，A获得收益'),'combined')['unknown'])
    def test_order(self):
        self.assertNotEqual(extract(q('先征税，再加免税补助'),'combined')['features'],extract(q('先加补助，再按总额征税'),'combined')['features'])
    def test_combine(self):
        tags=[set(extract(q(t),'combined')['evidence']) for t in ['外部机构另给A额外奖励','二者互斥','原收益由minimum整体替代，不是再加minimum']]
        self.assertIn('combine:additive',tags[0]);self.assertIn('combine:exclusive',tags[1]);self.assertIn('combine:replacement',tags[2]);self.assertNotIn('combine:additive',tags[2])
    def test_guard_effect(self):
        self.assertNotEqual(extract(q('仅当x大于0，从A扣除fee'),'combined')['features'],extract(q('仅当x大于0，外部机构给B奖励bonus'),'combined')['features'])
    def test_negative_snapshot(self):
        self.assertNotIn('combine:replacement',extract(q('此时不应用任何结算扩展或整体保底覆盖限制。本条只定义中间量。'),'combined')['evidence'])
    def test_initial_item_is_not_separate_cost(self):
        tags=extract(q('A的初始资源项为eA，转出成本另扣。'),'single')['evidence']
        self.assertIn('operation:initial',tags);self.assertNotIn('operation:cost',tags)
    def test_value_and_variable_renaming(self):
        a=q('仅当x大于0，外部机构给A奖励bonus');b=copy.deepcopy(a);b['game_state']={'renamed':999};b['natural_language_rules'][0]['text']=b['natural_language_rules'][0]['text'].replace('x','renamed')
        self.assertEqual(extract(a,'combined')['features'],extract(b,'combined')['features'])
    def test_public_only(self):
        a=q('A获得收益');a['answer']=123
        with self.assertRaises(ValueError):extract(a,'combined')
        a=e(0,'A获得收益');a['source_template_id']='private'
        with self.assertRaises(ValueError):StructureRetriever([a])
    def test_single_focus(self):
        a=q('A的初始资源项为eA');a['natural_language_rules'].append(dict(rule_id='R002',text='仅当x大于0，从A扣除fee'))
        a['question']='仅计算编号规则R001本身';b=copy.deepcopy(a);b['question']='仅计算编号规则R002本身'
        self.assertNotEqual(extract(a,'single')['features'],extract(b,'single')['features'])
    def test_original_F1_F2_unchanged(self):
        candidates=[e(i,'A获得收益') for i in range(4)]
        for m in ('F1','F2'):
            self.assertEqual(V1(candidates).retrieve(q('A获得收益'),'combined',m),StructureRetriever(candidates).retrieve(q('A获得收益'),'combined',m))
    def test_determinism_and_shortpool(self):
        r=StructureRetriever([e(i,'A获得收益') for i in range(3)])
        self.assertEqual(r.retrieve(q('A获得收益'),'combined','F3'),r.retrieve(q('A获得收益'),'combined','F3'))
        with self.assertRaises(ValueError):StructureRetriever([e(0,'')]).retrieve(q(''),'combined','F3')
    def test_no_client_or_executor(self):
        tree=ast.parse((ROOT/'src/structure_retrieval_v11.py').read_text(encoding='utf8'))
        imports=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]+[x.name for n in ast.walk(tree) if isinstance(n,ast.Import) for x in n.names]
        self.assertFalse(any(any(x in str(m) for x in ('urllib','socket','subprocess','oracle','template','requests','gold')) for m in imports))

class ReviewAndArtifacts(unittest.TestCase):
    def test_T1_other_subject_not_missing(self):
        a=q('A的初始资源项为eA');a['question']='目标参与者为A。选择生效规则'
        a['natural_language_rules'].append(dict(rule_id='R002',text='仅当gift不少于threshold，外部机构另给B补贴bonus。'))
        b=copy.deepcopy(a);b['natural_language_rules']=b['natural_language_rules'][:1]
        result=coverage(a,'identification',[dict(example_id='x',task_type='identification',question=b)],{'F2':['x']})
        self.assertEqual(result['status'],'SUITABLE_EXACT_PUBLIC_PROCEDURE_EXISTS')
    def test_rubric_no_score_and_mixed_unknown(self):
        q1=q('A的初始资源项为eA');r=compare(q1,'single',[e(1,'B获得收益')],[e(2,'A的初始资源项为eA')])
        # No explicit asked rule -> no manufactured exact match.
        self.assertEqual(r['verdict'],'Unknown')
    def test_all53_and60T3_reviewed(self):
        rows=[json.loads(x) for x in (OUT/'semantic_review_all132.jsonl').read_text(encoding='utf8').splitlines()]
        self.assertEqual(len(rows),132);self.assertEqual(sum(x['priority_original_changed53'] for x in rows),53);self.assertEqual(sum(x['task_type']=='combined' for x in rows),60)
        self.assertTrue(all(x['V11_vs_F2']['verdict'] in ('improved','tie','regressed','Unknown') for x in rows))
    def test_panel_and_nonF3_payloads(self):
        old=ROOT/'results/structure_retrieval_v1'
        self.assertEqual((old/'development_public.jsonl').read_bytes(),(OUT/'development_public.jsonl').read_bytes())
        load=lambda p:[json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
        a=load(old/'jobs_frozen_disabled.jsonl');b=load(OUT/'jobs_frozen_disabled.jsonl')
        self.assertEqual(len(b),384)
        for x,y in zip(a,b):
            self.assertEqual(x['job_id'],y['job_id']);self.assertEqual(x['payload']['options'],y['payload']['options'])
            if x['method']!='F3':self.assertEqual(x,y)
    def test_token_and_disabled(self):
        rows=[json.loads(x) for x in (OUT/'exact_input_token_measurements.jsonl').read_text(encoding='utf8').splitlines()]
        self.assertEqual(len(rows),384);self.assertTrue(all(x['input_tokens']+8192+256<=16384 for x in rows))
        c=json.loads((OUT/'experiment_config.json').read_text(encoding='utf8'));self.assertFalse(c['enabled']);self.assertFalse(c['readiness']);self.assertEqual(c['alpha'],.5)

if __name__=='__main__':unittest.main()
