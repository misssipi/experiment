"""Offline fixtures for collection/analysis engineering, no live inference."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.analyze_fewshot_pilot import paired,macro
from src.answer_protocol import score_one
OUT=ROOT/'results/fewshot_pilot_v21'

class FewshotPilotEngineering(unittest.TestCase):
    def test_frozen_job_count_and_pair_equivalence(self):
        jobs=[json.loads(l) for l in (OUT/'jobs_frozen.jsonl').read_text(encoding='utf8').splitlines()];groups={}
        self.assertEqual(len(jobs),108);self.assertEqual(len({j['job_id'] for j in jobs}),108)
        for j in jobs:groups.setdefault(j['sample_id'],{})[j['method']]=j
        self.assertEqual(len(groups),36)
        for m in groups.values():
            self.assertEqual(m['P1']['example_ids'],m['P2']['example_ids']);self.assertEqual(len(m['P1']['example_ids']),2)
            for a,b in zip(m['P1']['payload']['messages'][1]['content'].splitlines()[1:],m['P2']['payload']['messages'][1]['content'].splitlines()[1:]):
                x,y=json.loads(a),json.loads(b);self.assertEqual(x,{k:v for k,v in y.items() if k!='concise_reasoning'})
            self.assertEqual(len({json.dumps(j['payload']['options'],sort_keys=True) for j in m.values()}),1)

    def test_protocol_failure_remains_wrong(self):
        s={'task_type':'single'}
        self.assertFalse(score_one(s,'{"answer": "1/2", "extra": 1}','1/2')['end_to_end_correct'])
        self.assertTrue(score_one(s,'{"answer": "1/2"}','1/2')['end_to_end_correct'])
        self.assertFalse(score_one(s,'{"answer": "0.5"}','2/3')['end_to_end_correct'])

    def test_paired_repairs_and_regressions_fixture(self):
        rows=[]
        for i,t in enumerate(('identification','single','combined')):
            for m,c in [('P0',i!=0),('P1',i!=1)]:rows.append({'sample_id':str(i),'group_id':str(i),'rule_template_id':'fixture','task_type':t,'game_type':'fixture','method':m,'correct':c})
        r=paired(rows,'P0','P1');self.assertEqual((r['repaired'],r['regressed'],r['both_correct'],r['both_incorrect']),(1,1,1,0));self.assertEqual(r['accuracy_delta'],0)
        self.assertEqual(macro([r for r in rows if r['method']=='P0']),2/3)

    def test_inference_guard_denies_gold_and_nonpinned_network(self):
        code="""import sys,socket
sys.path.insert(0,'.')
from scripts.run_fewshot_pilot_worker import guard
guard()
blocked=0
for path in ['data/private_gold/benchmark_v1/answers.jsonl','results/fewshot_feasibility_v1/new_development_reference.jsonl']:
 try:open(path)
 except PermissionError:blocked+=1
with socket.socket() as s:
 try:s.connect(('127.0.0.1',11434))
 except PermissionError:blocked+=1
assert blocked==3,blocked
"""
        p=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)

if __name__=='__main__':unittest.main()
