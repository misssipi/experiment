"""Call cap, no replay/retry, immutable input and transport-isolation tests."""
import contextlib,io,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from scripts.abstract_execution_common import ROOT,PLAN,METHODS,jl,read,verify_candidate
from scripts import run_abstract_top1_worker as w

class ExecutionTests(unittest.TestCase):
    def test_candidate_and_scope(self):
        verify_candidate();jobs=jl(PLAN/'jobs_top1_frozen_disabled48.jsonl')
        self.assertEqual(len(jobs),48);self.assertEqual(len({j['job_id'] for j in jobs}),48)
        self.assertEqual({j['method'] for j in jobs},set(METHODS));self.assertTrue(all(len(j['example_ids'])==1 and j['seed']==20261216 for j in jobs))
    def worker(self,fail=False):
        jobs=jl(PLAN/'jobs_top1_frozen_disabled48.jsonl');config=read(PLAN/'experiment_config_disabled.json');calls=[]
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            out=Path(folder)
            def save(n,x):(out/n).write_text(json.dumps(x,ensure_ascii=False),encoding='utf-8')
            save('execution_authorization.json',dict(enabled=True,max_model_calls=48));save('execution_config.json',config)
            save('execution_seal.json',dict(worker_guard_hashes={}))
            for name,rows in [('jobs_frozen.jsonl',jobs),('public_targets.jsonl',jl(PLAN/'public_targets24_unchanged.jsonl')),('input_token_measurements.jsonl',jl(PLAN/'static_input_tokens48.jsonl'))]:
                (out/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
            def call(path,data=None):
                if path=='/api/version':return dict(version='0.40.22')
                if path=='/api/tags':return dict(models=[dict(name='qwen3:1.7b',digest=config['model_digest'])])
                self.assertEqual(path,'/api/chat');calls.append(data)
                if fail:raise TimeoutError('mock infrastructure failure')
                return dict(done=True,message=dict(content='broken final',thinking='full mock thinking'))
            with patch.multiple(w,OUT=out,guard=lambda:None,call=call,save=save,progress=lambda **kw:None):
                with contextlib.redirect_stdout(io.StringIO()):
                    if fail:
                        with self.assertRaises(RuntimeError):w.main()
                    else:w.main()
                raw=[read(p) for p in (out/'raw').glob('*.json')]
                self.assertEqual(len(calls),1 if fail else 48);self.assertEqual(len(raw),len(calls))
                self.assertTrue(all(r['attempt']==1 for r in raw))
                if fail:self.assertEqual(raw[0]['status'],'infrastructure_error');self.assertFalse((out/'collection_complete.json').exists())
                else:
                    self.assertEqual(read(out/'collection_complete.json')['received'],48)
                    self.assertTrue(all(r['status']=='received' and not r['online_protocol']['protocol_valid'] for r in raw))
                    self.assertEqual(calls,[j['payload'] for j in jobs])
                    with self.assertRaises(AssertionError):w.main()
                    self.assertEqual(len(calls),48)
    def test_exact48_bad_protocol_retained_no_replay(self):self.worker()
    def test_infrastructure_failure_does_not_retry(self):self.worker(fail=True)
    def test_worker_guard(self):
        code="from scripts.run_abstract_top1_worker import guard; import socket; guard();\nfor f in [lambda:open('results/private_gold/no-file'),lambda:socket.create_connection(('example.com',443))]:\n try:f()\n except PermissionError:pass\n else:raise AssertionError('guard failed')"
        r=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True,encoding='utf-8');self.assertEqual(r.returncode,0,r.stderr)
if __name__=='__main__':unittest.main()
