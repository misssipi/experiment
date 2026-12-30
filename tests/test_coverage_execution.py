import unittest,json,subprocess,sys,copy
from pathlib import Path
from unittest.mock import patch
from scripts.coverage_analysis_stats import paired,holm_two,fingerprints
from scripts import coverage_execution_common as common
ROOT=Path(__file__).resolve().parents[1]
class ExecutionFixtures(unittest.TestCase):
    def test_paired_repairs_and_cluster_definition(self):
        rows=[]
        for g in range(6):
            for i in range(4):
                for m,c in [('G1',i<2),('G2',i in (1,2))]:rows.append(dict(sample_id=f'{g}-{i}',group_id=f'{g}-{i}',rule_template_id=f'{g}-{i}',game_type=str(g),method=m,correct=c))
        result=paired(rows,'G1','G2');self.assertEqual((result['repaired'],result['regressed'],result['both_correct'],result['both_wrong']),(6,6,6,6));self.assertEqual(result['accuracy_delta'],0);self.assertEqual(result['game_sign_flip_p'],1);self.assertEqual(result['bootstrap']['reps'],10000)
    def test_holm_two(self):
        a,b=holm_two([dict(game_sign_flip_p=.01),dict(game_sign_flip_p=.2)]);self.assertEqual(a['Holm2_game_sign_flip_p'],.02);self.assertEqual(b['Holm2_game_sign_flip_p'],.2)
    def test_fingerprints_are_noncausal_and_ignore_correct(self):
        cs=[dict(subject='A',active=True,role='initial_A',value='8')]
        self.assertEqual(fingerprints({'A':'10'},{'A':'10'},cs,{}),[])
        r=fingerprints({'A':'2'},{'A':'10'},cs,{})[0];self.assertIn('missing_initial_resource_candidate',r['hypotheses']);self.assertEqual(r['status'],'AMOUNT_FINGERPRINT_NOT_CAUSAL_ATTRIBUTION')
    def test_unfinished_collection_rejected_before_gold(self):
        with patch.object(common,'read',return_value={'received':95}):
            with self.assertRaises(AssertionError):common.require_analysis_complete_gate()
    def test_worker_guard_references_and_external_network(self):
        code="from scripts.run_coverage_pilot_worker import guard\nimport socket\nguard()\nfor p in ['data/private_gold/benchmark_v1/answers.jsonl','results/structure_retrieval_v1/offline_reference/gold.jsonl','results/coverage_fewshot_v1/new_t3_examples.jsonl']:\n try:open(p);raise AssertionError(p)\n except PermissionError:pass\nwith socket.socket() as s:\n try:s.connect(('127.0.0.1',11434));raise AssertionError('network')\n except PermissionError:pass\n"
        r=subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
    def test_no_payload_deduplication_of_96_jobs(self):
        p=ROOT/'results/coverage_fewshot_v1/pilot_jobs_frozen_disabled.jsonl';jobs=[json.loads(x) for x in p.read_text(encoding='utf8').splitlines()]
        self.assertEqual(len(jobs),96);self.assertEqual(len({j['job_id'] for j in jobs}),96);self.assertLess(len({j['payload_sha256'] for j in jobs}),96)
        strata=json.loads((p.parent/'retrieval_contrast_addendum.json').read_text(encoding='utf8'));self.assertEqual((strata['identical_payloads'],strata['set_changed'],strata['order_only']),(17,6,1))
    def test_protocol_failure_keeps_frozen_score(self):
        from src.answer_protocol import score_one
        s=dict(task_type='combined',participants=['A','B']);self.assertTrue(score_one(s,'{"answer":{"A":"1/2","B":0}}',{'A':'1/2','B':'0'})['end_to_end_correct']);self.assertFalse(score_one(s,'{"answer":{"A":"1/2","B":0},"extra":1}',{'A':'1/2','B':'0'})['end_to_end_correct'])
    def test_candidate_hashes_still_match(self):
        common.verify_candidate()
if __name__=='__main__':unittest.main()
