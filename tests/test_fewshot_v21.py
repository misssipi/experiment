"""Local condition wording fixes must not alter examples or the pilot design."""
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fewshot_reasoning_v21 import condition_text, render
from scripts.prepare_fewshot_v21 import verify

OLD=ROOT/'results/fewshot_feasibility_v2';NEW=ROOT/'results/fewshot_feasibility_v21'
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]

class FewshotV21Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=jl(OLD/'fewshot_example_bank_v2.jsonl');cls.new=jl(NEW/'fewshot_example_bank_v21.jsonl')
        cls.sources={s['sample_id']:s for s in jl(ROOT/'data/benchmark_v1/development.jsonl')}
        cls.v1={e['example_id']:e for e in jl(ROOT/'results/fewshot_feasibility_v1/fewshot_example_bank.jsonl')}

    def test_current_false_required_true(self):
        c={'condition':'accept','active':False,'bindings':{'accept':'False'}}
        self.assertEqual(condition_text(c),'当前accept=False；本规则要求accept=True，即B接受。当前状态不满足触发条件')
        c={'condition':'not accept','active':False,'bindings':{'accept':'True'}}
        self.assertEqual(condition_text(c),'当前accept=True；本规则要求accept=False，即B拒绝。当前状态不满足触发条件')

    def test_all_examples_reverified_without_protected_changes(self):
        self.assertEqual(len(self.new),108)
        self.assertEqual([e['example_id'] for e in self.old],[e['example_id'] for e in self.new])
        for a,b in zip(self.old,self.new):
            with self.subTest(example=a['example_id']):
                verify(a,b,self.sources[a['provenance']['sample_id']],self.v1[a['example_id']])

    def test_only_condition_spans_changed(self):
        from src.fewshot_reasoning_v2 import render as old_render
        for a,b in zip(self.old,self.new):
            _,original_steps=old_render(a);text,new_steps,edits=render(a)
            self.assertEqual(text,b['concise_reasoning']);changed={e['step']-1:e for e in edits}
            for i,(s,t) in enumerate(zip(original_steps,new_steps)):
                if i not in changed:self.assertEqual(s,t)
                else:
                    c=changed[i]
                    self.assertEqual(s['text'].replace(c['old_condition_span'],c['new_condition_span'],1),t['text'])

    def test_original_order_and_paired_presentations(self):
        oldjobs=jl(OLD/'pilot_jobs_frozen.jsonl');jobs=jl(NEW/'pilot_jobs_candidate.jsonl');self.assertEqual(len(jobs),108)
        grouped={}
        for a,b in zip(oldjobs,jobs):
            self.assertEqual((a['job_id'],a['example_ids']),(b['job_id'],b['example_ids']))
            if a['method']!='P2':self.assertEqual(a['payload'],b['payload'])
            grouped.setdefault(b['sample_id'],{})[b['method']]=b
            self.assertLessEqual(b['rendered_input_tokens']+8192+256,16384)
        for sid,m in grouped.items():
            p1=[json.loads(l) for l in m['P1']['payload']['messages'][1]['content'].splitlines()[1:]]
            p2=[json.loads(l) for l in m['P2']['payload']['messages'][1]['content'].splitlines()[1:]]
            self.assertEqual(len(p1),2);self.assertEqual(len(p2),2)
            for a,b in zip(p1,p2):self.assertEqual(a,{k:v for k,v in b.items() if k!='concise_reasoning'})

    def test_review_type_and_no_final_freeze(self):
        r=json.loads((NEW/'semantic_review_record.json').read_text(encoding='utf8'))
        self.assertEqual(r['type'],'LLM-assisted semantic review');self.assertFalse(r['independent_human_review_complete'])
        c=json.loads((NEW/'candidate_manifest.json').read_text(encoding='utf8'))
        self.assertFalse(c['enabled']);self.assertEqual(c['status'],'REVIEW_CANDIDATE_NOT_FINAL_FREEZE')

    def test_coverage_and_token_calibration(self):
        ids=json.loads((NEW/'pilot_selected_unique_ids.json').read_text(encoding='utf8'));self.assertEqual(len(ids),36)
        mapping={e['example_id']:e for e in self.new}
        self.assertEqual(len({mapping[e]['game_type'] for e in ids}),6)
        self.assertTrue(all(mapping[e]['source_template_id'].endswith('-v0') for e in ids))
        d=json.loads((NEW/'tokenizer_measurements_v21.json').read_text(encoding='utf8'))
        self.assertTrue(d['calibration_all_exact']);self.assertTrue(d['all_fit']);self.assertEqual(d['model_generations'],0)

if __name__=='__main__':unittest.main()
