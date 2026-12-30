import unittest,json,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
from scripts.prepare_coverage_pilot import selection_plan,select_panel
from scripts.audit_fewshot_feasibility import computations
from src.coverage_example_reasoning import render
from src.answer_protocol import score_one
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/coverage_fewshot_v1'
def jl(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
def read(p):return json.loads(p.read_text(encoding='utf8'))
class CoveragePilot(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.new=jl(OUT/'new_t3_examples.jsonl');c.pub=jl(OUT/'new_examples_public.jsonl');c.ver=jl(OUT/'new_example_verification.jsonl');c.jobs=jl(OUT/'pilot_jobs_frozen_disabled.jsonl')
    def test_01_original108_unchanged(self):
        bank=jl(OUT/'expanded_example_bank144.jsonl');old=jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl');self.assertEqual(bank[:108],old);self.assertEqual(len(bank),144)
    def test_02_new_families_and_counts(self):
        self.assertEqual(len(self.new),36);self.assertEqual(len({e['source_template_id'] for e in self.new}),20);self.assertTrue(all(e['task_type']=='combined' for e in self.new))
    def test_03_three_way_references_and_protocol(self):
        for s,e in zip(self.pub,self.new):
            _,claims,answer,_=computations(s);self.assertEqual(claims,e['verification']['claims']);self.assertEqual(answer,e['answer']);self.assertTrue(score_one(s,json.dumps({'answer':answer}),answer)['end_to_end_correct'])
    def test_04_reasoning_and_source_mapping(self):
        for e,v in zip(self.new,self.ver):
            text,steps=render(e,v['base_components']);self.assertEqual(text,e['concise_reasoning']);self.assertEqual(steps,v['steps']);rules={r['rule_id']:r['text'] for r in e['question']['natural_language_rules']};self.assertEqual({rid for step in steps for rid in step['rule_ids']},set(rules))
            for step in steps:
                for rid,t in zip(step['rule_ids'],step['source_texts']):self.assertEqual(rules[rid],t)
    def test_05_signed_totals(self):
        for e in self.new:
            for p,value in e['answer'].items():self.assertEqual(sum((F(c['value']) for c in e['verification']['claims'] if c['subject']==p and c['active']),F(0)),F(value))
    def test_06_branch_pairs(self):
        for e,v in zip(self.new,self.ver):
            variant=v['planned_variant'];on=v['planned_branch']==0;cs=e['verification']['claims']
            if variant==1 and e['game_type']!='auction':
                rs=[c for c in cs if c['role'].startswith(('bonus_','subsidy_')) or c['role']=='fee_B'];self.assertTrue(rs);self.assertTrue(all(c['active']==on for c in rs))
            if variant==4:self.assertTrue(all(c['active']==on for c in cs if c['role'].startswith('levy_') and c['subject'] is not None))
            if variant==5:self.assertEqual(any(c['active'] for c in cs if c['role'].startswith('floor_')),on)
            if variant==9:self.assertTrue(all(c['active']==on for c in cs if c['role'] in ('penalty_A','compensate_B')))
    def test_07_identical_state_tax_order(self):
        for g in ('public_goods','prisoners_dilemma'):
            a=next(e for e,v in zip(self.new,self.ver) if e['game_type']==g and v['planned_variant']==6);b=next(e for e,v in zip(self.new,self.ver) if e['game_type']==g and v['planned_variant']==7);self.assertEqual(a['question']['game_state'],b['question']['game_state'])
            for p in a['answer']:self.assertEqual(F(a['answer'][p])-F(b['answer'][p]),F(4,3))
    def test_08_floor_not_addition(self):
        for e in self.new:
            cs=e['verification']['claims']
            for c in cs:
                if c['role'].startswith('floor_') and c['active']:
                    self.assertEqual(F(e['answer'][c['subject']]),F(c['value']));self.assertFalse(any(x['active'] for x in cs if x['subject']==c['subject'] and not x['role'].startswith('floor_')))
    def test_09_compensation_external(self):
        for e in self.new:
            cs={c['role']:c for c in e['verification']['claims']}
            if 'penalty_A' in cs and cs['penalty_A']['active']:self.assertEqual(cs['penalty_A']['value'],'-4');self.assertEqual(cs['compensate_B']['value'],'3');self.assertIn('并非A直接转入B',cs['compensate_B']['source_text'])
    def test_10_generation_guard(self):
        code="from scripts.build_coverage_examples import guarded_inputs\nguarded_inputs()\nfor p in ['data/private_gold/benchmark_v1/answers.jsonl','results/structure_retrieval_v1/development_public.jsonl','results/structure_retrieval_v1/offline_reference/gold.jsonl','results/fewshot_pilot_v21/scored_rows.json']:\n try:open(p);raise AssertionError(p)\n except PermissionError:pass\n"
        r=subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
    def test_11_objective_selection_order_invariant(self):
        full=jl(ROOT/'results/structure_retrieval_v1/development_public.jsonl');a,au=select_panel(full,selection_plan());b,_=select_panel(list(reversed(full)),selection_plan());self.assertEqual(a,b);self.assertEqual(a,jl(OUT/'pilot_public24.jsonl'));self.assertEqual(len(au),48)
        for g in selection_plan():self.assertEqual(sum(s['game_type']==g for s in a),4)
    def test_12_panel_unchanged(self):
        full={s['sample_id']:s for s in jl(ROOT/'results/structure_retrieval_v1/development_public.jsonl')}
        self.assertTrue(all(s==full[s['sample_id']] and s['task_type']=='combined' for s in jl(OUT/'pilot_public24.jsonl')))
    def test_13_jobs_and_options(self):
        self.assertEqual(len(self.jobs),96);self.assertEqual(len({j['job_id'] for j in self.jobs}),96);self.assertEqual(len({json.dumps(j['payload']['options'],sort_keys=True) for j in self.jobs}),1)
        for j in self.jobs:
            self.assertEqual(len(j['example_ids']),0 if j['method']=='G0' else 2);self.assertTrue(j['payload']['think']);self.assertEqual(j['payload']['options']['seed'],20261216);self.assertEqual(j['payload']['options']['num_predict'],8192)
            self.assertEqual(set(json.loads(j['payload']['messages'][-1]['content'])),{'natural_language_rules','participants','game_state','question','answer_format','public_constraints'})
    def test_14_calibration_and_budget(self):
        c=read(OUT/'tokenizer_calibration.json');self.assertEqual(len(c['checks']),216);self.assertTrue(c['all_match']);rows=jl(OUT/'input_token_measurements96.jsonl');self.assertEqual(len(rows),96);self.assertTrue(all(r['input_tokens']+8192+256<=16384 for r in rows))
    def test_15_isolation_discloses_semantic_reuse(self):
        a=read(OUT/'data_isolation_audit.json');self.assertEqual(a['exact_state_rule_overlaps'],0);self.assertFalse(a['semantic_family_independence']);self.assertTrue(all(d['target_template_id_reuse'] for d in a['details']))
    def test_16_execution_disabled(self):
        c=read(OUT/'experiment_config.json');self.assertFalse(c['enabled']);self.assertFalse(c['inherited_384_authorization']);self.assertEqual(c['calls'],96)
    def test_17_retrieval_pool_and_ids_reproduce(self):
        from src.structure_retrieval_v11 import StructureRetriever
        from src.fewshot_retrieval import public_question
        old=jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl');expanded=jl(OUT/'expanded_example_bank144.jsonl')
        a=StructureRetriever([{k:e[k] for k in ('example_id','task_type','question')} for e in old]);b=StructureRetriever([{k:e[k] for k in ('example_id','task_type','question')} for e in expanded])
        for s in jl(OUT/'pilot_public24.jsonl'):
            for g,ret,method in [('G1',a,'F2'),('G2',b,'F2'),('G3',b,'F3')]:
                expected=[x['example_id'] for x in ret.retrieve(public_question(s),'combined',method)];job=next(j for j in self.jobs if j['sample_id']==s['sample_id'] and j['method']==g);self.assertEqual(expected,job['example_ids'])
if __name__=='__main__':unittest.main()
