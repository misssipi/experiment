import copy
import unittest
from src.structure_retrieval import extract, StructureRetriever

def q(text):
    return dict(natural_language_rules=[dict(rule_id='R001',text=text)], participants=['A','B'], game_state={'x':3}, question='计算所有主体净收益', answer_format={}, public_constraints='覆盖 优先 扣除')

class StructureTests(unittest.TestCase):
    def test_public_only(self):
        for secret in ('answer','verification','rule_template_id','correct','trace'):
            p=q('A获得一半收益');p[secret]='secret'
            with self.assertRaises(ValueError): extract(p,'combined')
    def test_values_and_names(self):
        a=q('若甲获得初始资金，则给甲追加奖励。'); b=copy.deepcopy(a)
        b['game_state']={'renamed':999}; b['participants']=['乙','丙'];b['natural_language_rules'][0]['text']='若乙获得初始资金，则给乙追加奖励。'
        self.assertEqual(extract(a,'combined')['features'],extract(b,'combined')['features'])
    def test_paraphrase(self):
        self.assertEqual(extract(q('仅当x大于0，给A额外奖励。'),'combined')['present'],extract(q('如果y大于0，给A追加奖励。'),'combined')['present'])
    def test_composition(self):
        for text,tag in [('给A追加奖励','additive'),('二者互斥分支','exclusive'),('原收益由4整体替代','override')]:
            self.assertIn(tag,extract(q(text),'combined')['present'])
    def test_negation(self):
        self.assertNotIn('override',extract(q('此时不应用任何结算扩展或整体保底覆盖限制。'),'combined')['present'])
        self.assertNotIn('additive',extract(q('不与保底项叠加。'),'combined')['present'])
    def test_condition_changes(self):
        self.assertNotEqual(extract(q('A获得奖励'),'combined')['present'],extract(q('仅当x大于0，A获得奖励'),'combined')['present'])
    def test_order(self):
        self.assertIn('stage_order',extract(q('先加补助，再按总额征税'),'combined')['present'])
    def test_cross_game(self):
        self.assertEqual(extract(q('仅当贡献大于0，给A额外奖励'),'combined')['features'],extract(q('仅当返还大于0，给A额外奖励'),'combined')['features'])
    def test_missing_and_short_pool(self):
        e=[dict(example_id=str(i),task_type='combined',question=q('未识别术语')) for i in range(2)]
        r=StructureRetriever(e)
        self.assertTrue(all(x['fallback'] for x in r.retrieve(q('未识别术语'),'combined','F3')))
        with self.assertRaises(ValueError): StructureRetriever(e[:1]).retrieve(q(''),'combined','F2')
    def test_ties_random_and_hidden(self):
        e=[dict(example_id=str(i),task_type='combined',question=q('A获得奖励')) for i in range(4)]
        r=StructureRetriever(e)
        self.assertEqual([x['example_id'] for x in r.retrieve(q('A获得奖励'),'combined','F2')],['0','1'])
        self.assertEqual(r.retrieve(q('A获得奖励'),'combined','F1'),r.retrieve(q('A获得奖励'),'combined','F1'))
        e[0]['answer']='secret'
        with self.assertRaises(ValueError):StructureRetriever(e)
    def test_scope(self):
        p=q('仅当x大于0，给A额外奖励');p['question']='仅计算编号规则R001本身'
        self.assertNotIn('numerical_execution',extract(p,'identification')['skills'])
        self.assertNotIn('multi_subject_total',extract(p,'single')['required'])

    def test_known_fine_order_blind_spot(self):
        # Record a genuine failed discrimination boundary, not a success claim.
        self.assertEqual(extract(q('外部机构另加补助；结算顺序先征税再补助'),'combined')['features'],extract(q('外部机构另加补助；结算顺序先补助再征税'),'combined')['features'])

    def test_known_condition_direction_blind_spot(self):
        self.assertEqual(extract(q('仅当x大于0，给A奖励'),'combined')['features'],extract(q('仅当x小于0，给A奖励'),'combined')['features'])

    def test_frozen_artifacts_and_reference_protocol(self):
        import json
        from pathlib import Path
        from src.answer_protocol import score_one
        root=Path(__file__).resolve().parents[1];out=root/'results/structure_retrieval_v1'
        load=lambda p:[json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
        rows=load(out/'development_public.jsonl');gold={g['sample_id']:g for g in load(out/'offline_reference/gold.jsonl')}
        self.assertEqual(len(rows),96)
        for s in rows:
            answer=gold[s['sample_id']]['answer']
            self.assertTrue(score_one(s,json.dumps({'answer':answer}),answer)['end_to_end_correct'])
        jobs=load(out/'jobs_frozen_disabled.jsonl');self.assertEqual(len(jobs),384)
        self.assertEqual(len({j['job_id'] for j in jobs}),384)
        self.assertFalse(json.loads((out/'experiment_config.json').read_text(encoding='utf8'))['enabled'])
        for j in jobs:
            self.assertEqual(len(j['example_ids']),0 if j['method']=='F0' else 2)
            target=json.loads(j['payload']['messages'][-1]['content'])
            self.assertEqual(set(target),{'natural_language_rules','participants','game_state','question','answer_format','public_constraints'})
            self.assertEqual(j['payload']['options']['num_predict'],8192)

    def test_bank_content_and_historical_F2(self):
        import json
        from pathlib import Path
        from src.fewshot_retrieval import Retriever
        root=Path(__file__).resolve().parents[1];out=root/'results/structure_retrieval_v1'
        load=lambda p:[json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
        old=load(root/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl');new=load(out/'example_bank_structure_v1.jsonl')
        for a,b in zip(old,new):
            for key in ('question','concise_reasoning','answer','verification','example_id'):
                self.assertEqual(a[key],b[key])
        original=Retriever(old)
        choice={r['sample_id']:r for r in load(out/'retrieval_all132.jsonl')}
        for s in load(root/'results/fewshot_pilot_v21/public_targets.jsonl'):
            from src.fewshot_retrieval import public_question
            self.assertEqual([r['example_id'] for r in original.retrieve(public_question(s),s['task_type'],'F2')],[r['example_id'] for r in choice[s['sample_id']]['selections']['F2']])

    def test_offline_token_calibration_and_budget(self):
        import json
        from pathlib import Path
        out=Path(__file__).resolve().parents[1]/'results/structure_retrieval_v1'
        calibration=json.loads((out/'offline_vocabulary_tokenizer_calibration.json').read_text(encoding='utf8'))
        self.assertEqual(len(calibration['checks']),216)
        self.assertTrue(calibration['all_match'])
        self.assertEqual(calibration['tensors_read'],0)
        rows=[json.loads(x) for x in (out/'exact_input_token_measurements.jsonl').read_text(encoding='utf8').splitlines()]
        self.assertEqual(len(rows),384)
        self.assertTrue(all(r['input_tokens']+8192+256<=16384 for r in rows))

if __name__=='__main__':unittest.main()
