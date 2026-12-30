"""Meaningful offline gates; no model service or generation."""
import copy,json,unittest,collections,sys,subprocess,tempfile,io,contextlib
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.anchor_execution_common import CANDIDATE,METHODS,SEEDS,jl,read,digest,verify_candidate
from scripts.analyze_target_anchor_pilot import paired_statistics,mechanism_evidence
from src.answer_protocol import score_one

class AnchorExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.jobs=jl(CANDIDATE/'jobs_proposed_disabled192.jsonl')
    def test_frozen_parent_integrity(self):verify_candidate()
    def test_exact_scope_and_balanced_cells(self):
        js=self.jobs;self.assertEqual(len(js),192);self.assertEqual(len({j['job_id'] for j in js}),192)
        self.assertEqual({j['method'] for j in js},set(METHODS));self.assertEqual({j['seed'] for j in js},set(SEEDS))
        counts=collections.Counter((j['sample_id'],j['method'],j['seed']) for j in js)
        self.assertEqual(len(counts),96);self.assertEqual(set(counts.values()),{2})
        pos=collections.Counter((j['seed'],j['repetition'],j['method'],j['position']) for j in js);self.assertEqual(set(pos.values()),{3})
    def test_original_F2_and_only_prompt_organization_changes(self):
        old={j['sample_id']:j for j in jl(ROOT/'results/coverage_fewshot_v1/execution96/jobs_frozen.jsonl') if j['method']=='G1'}
        from scripts.prepare_target_anchor_candidate import anchored_payload
        for j in self.jobs:
            parent=old[j['sample_id']];p=copy.deepcopy(parent['payload']);p['options']['seed']=j['seed']
            expected=p if j['method']=='G1_ORIGINAL' else anchored_payload(p)
            self.assertEqual(j['example_ids'],parent['example_ids']);self.assertEqual(j['payload'],expected);self.assertEqual(digest(expected),j['payload_sha256'])
    def test_identical_payload_for_within_seed_repeats(self):
        cells=collections.defaultdict(list)
        for j in self.jobs:cells[j['sample_id'],j['method'],j['seed']].append(j['payload'])
        for ps in cells.values():self.assertEqual(ps[0],ps[1])
    def test_latest_user_pause48_scope_preserves_all_other_tasks(self):
        active=[j for j in self.jobs if j['seed']==20261216 and j['repetition']==1]
        rest=[j for j in self.jobs if not(j['seed']==20261216 and j['repetition']==1)]
        self.assertEqual(len(active),48);self.assertEqual(len(rest),144)
        self.assertEqual(len({j['sample_id'] for j in active}),24)
        self.assertEqual(set(collections.Counter(j['sample_id'] for j in active).values()),{2})
        self.assertTrue({j['job_id'] for j in active}.isdisjoint(j['job_id'] for j in rest))
        self.assertEqual([j['ordinal'] for j in active],sorted(j['ordinal'] for j in active))
    def test_worker_stops_at48_with_mock_transport_no_generation(self):
        from scripts import run_target_anchor_worker as w
        active=[j for j in self.jobs if j['seed']==20261216 and j['repetition']==1]
        config=read(ROOT/'results/coverage_fewshot_v1/execution96/execution_config.json');calls=[]
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            out=Path(folder)
            def save(n,x):(out/n).write_text(json.dumps(x,ensure_ascii=False),encoding='utf-8')
            save('execution_authorization.json',dict(enabled=True,max_model_calls=48));save('execution_config.json',config)
            save('execution_seal.json',dict(worker_guard_hashes={}))
            for n,xs in [('active_jobs_frozen.jsonl',active),('public_targets.jsonl',jl(ROOT/'results/coverage_fewshot_v1/pilot_public24.jsonl')),('input_token_measurements.jsonl',jl(CANDIDATE/'static_input_tokens192.jsonl'))]:
                (out/n).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in xs),encoding='utf-8')
            def fake_call(path,data=None):
                if path=='/api/version':return dict(version='0.40.22')
                if path=='/api/tags':return dict(models=[dict(name='qwen3:1.7b',digest=config['model_digest'])])
                self.assertEqual(path,'/api/chat');calls.append(data)
                return dict(done=True,message=dict(content='{"answer":{"A":0,"B":0}}',thinking=''))
            with patch.multiple(w,OUT=out,guard=lambda:None,call=fake_call,save=save,update_progress=lambda **kw:None):
                with contextlib.redirect_stdout(io.StringIO()):w.main()
            self.assertEqual(len(calls),48);self.assertEqual(len(list((out/'raw').glob('*.json'))),48)
            self.assertEqual(read(out/'phase_collection_complete.json')['remaining_frozen'],144)
            self.assertFalse((out/'collection_complete.json').exists())
            self.assertEqual(sorted(read(p)['execution_ordinal'] for p in (out/'raw').glob('*.json')),list(range(1,49)))
    def test_static_context_budget(self):
        ts=jl(CANDIDATE/'static_input_tokens192.jsonl');self.assertEqual(len(ts),192)
        self.assertTrue(all(t['input_tokens']+8192+256<=16384 for t in ts))
    def test_question_level_averaging_not_independent_cells(self):
        rows=[]
        for g in range(6):
            for q in range(4):
                for seed in SEEDS:
                    for rep in (1,2):
                        for m in METHODS:
                            yes=g==q==0 and seed==SEEDS[0] and rep==1 and m==METHODS[1]
                            rows.append(dict(sample_id=f'{g}-{q}',game_type=str(g),seed=seed,repetition=rep,method=m,correct=yes,job_id=f'{g}-{q}-{seed}-{rep}-{m}'))
        d=paired_statistics(rows);self.assertEqual(d['n_questions'],24);self.assertEqual(d['all_cells']['repaired'],1)
        self.assertAlmostEqual(d['primary_question_mean_delta'],1/96);self.assertEqual(d['question_mean_repairs'],1)
    def test_protocol_failure_retained_incorrect(self):
        s=dict(task_type='combined',participants=['A','B'])
        self.assertFalse(score_one(s,'{"A":1,"B":2}',{'A':1,'B':2})['end_to_end_correct'])
        self.assertFalse(score_one(s,'broken',{'A':1,'B':2})['end_to_end_correct'])
    def test_final_equality_not_a_copy_verdict_and_symmetric_unknown(self):
        t=dict(task_type='combined',participants=['A','B'],natural_language_rules=[dict(rule_id='R001',text='x')],game_state={'pot':100})
        ex=[dict(example_id='e',answer={'A':1,'B':2},question=dict(game_state={'pot':13},natural_language_rules=[dict(rule_id='R002',text='y')]))]
        ev=mechanism_evidence(t,ex,'',{'A':1,'B':2},{'A':100,'B':2},False)
        self.assertTrue(ev['wrong_final_answer_equal']);self.assertFalse(ev['wrong_equal_plus_explicit_deference'])
        self.assertEqual(set(ev['categories'].values()),{'Unknown'})
    def test_worker_guard_blocks_gold_and_external_transport(self):
        code="from scripts.run_target_anchor_worker import guard; import socket; guard();\nfor action in [lambda:open('data/private_gold/no-file'),lambda:socket.create_connection(('example.com',443))]:\n try:action()\n except PermissionError:pass\n else:raise AssertionError('guard failed')"
        r=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True,encoding='utf-8');self.assertEqual(r.returncode,0,r.stderr)
if __name__=='__main__':unittest.main()
