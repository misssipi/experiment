"""Run-boundary fixtures with mock transport only."""
import contextlib,io,json,sys,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.atomic_execution_common import PLAN,jl,read,verify_candidate
from scripts import run_atomic_worker72 as w
class ExecutionTests(unittest.TestCase):
    def test_revision_scope_and_fallback(self):
        verify_candidate();old=jl(ROOT/'results/atomic_rule_knowledge_v1/pilot_jobs_frozen_disabled.jsonl');new=jl(PLAN/'jobs_frozen_disabled72.jsonl')
        self.assertEqual(len(new),72);self.assertEqual([j['job_id'] for j in new],[j['job_id'] for j in old])
        self.assertEqual(sum(a['payload']!=b['payload'] for a,b in zip(old,new)),2)
        for a,b in zip(old,new):
            self.assertEqual(a['payload']['options'],b['payload']['options']);self.assertEqual(a['example_ids'],b['example_ids']);self.assertEqual(a['knowledge_ids'],b['knowledge_ids'])
            if a['payload']!=b['payload']:
                self.assertEqual(a['method'],'M');self.assertIn('exclusive',a['knowledge_ids']);self.assertNotIn('offer',b['payload']['messages'][1]['content']);self.assertNotIn('minimum',b['payload']['messages'][1]['content'])
        by={(j['sample_id'],j['method']):j for j in new};strata=read(PLAN/'analysis_strata_frozen.json')['assignment']
        self.assertEqual(sum(s=='abstain4' for s in strata.values()),4)
        for sid,s in strata.items():
            if s=='abstain4':self.assertEqual(by[sid,'M']['payload'],by[sid,'B0']['payload'])
    def worker(self,fail=False):
        jobs=jl(PLAN/'jobs_frozen_disabled72.jsonl');cfg=read(PLAN/'experiment_config_disabled.json');calls=[]
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            out=Path(folder)
            def save(n,x):(out/n).write_text(json.dumps(x,ensure_ascii=False),encoding='utf8')
            save('execution_authorization.json',dict(enabled=True,max_model_calls=72));save('execution_config.json',cfg);save('execution_seal.json',dict(worker_guard_hashes={}))
            for src,dest in [('jobs_frozen_disabled72.jsonl','jobs_frozen.jsonl'),('public_targets.jsonl','public_targets.jsonl'),('input_token_measurements72.jsonl','input_token_measurements.jsonl')]: (out/dest).write_bytes((PLAN/src).read_bytes())
            def call(path,data=None):
                if path=='/api/version':return dict(version='0.40.22')
                if path=='/api/tags':return dict(models=[dict(name='qwen3:1.7b',digest=cfg['model_digest'])])
                self.assertEqual(path,'/api/chat');calls.append(data)
                if fail:raise TimeoutError('mock')
                return dict(done=True,message=dict(content='invalid protocol',thinking='mock'))
            with patch.multiple(w,OUT=out,guard=lambda:None,call=call,save=save,progress=lambda **kw:None),contextlib.redirect_stdout(io.StringIO()):
                if fail:
                    with self.assertRaises(RuntimeError):w.main()
                else:w.main()
                self.assertEqual(len(calls),1 if fail else 72)
                if not fail:
                    self.assertEqual(calls,[j['payload'] for j in jobs]);self.assertEqual(read(out/'collection_complete.json')['received'],72)
                    with self.assertRaises(AssertionError):w.main()
                    self.assertEqual(len(calls),72)
                else:self.assertFalse((out/'collection_complete.json').exists())
                self.assertTrue(all(read(p)['attempt']==1 for p in (out/'raw').glob('*.json')))
    def test_exact72_invalid_protocol_retained_no_replay(self):self.worker()
    def test_infrastructure_error_no_retry(self):self.worker(True)
    def test_guard(self):
        code="from scripts.run_atomic_worker72 import guard; import socket; guard();\nfor f in [lambda:open('data/private_gold/no-file'),lambda:socket.create_connection(('example.com',443))]:\n try:f()\n except PermissionError:pass\n else:raise AssertionError('guard failed')"
        r=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True,encoding='utf8');self.assertEqual(r.returncode,0,r.stderr)
if __name__=='__main__':unittest.main()
