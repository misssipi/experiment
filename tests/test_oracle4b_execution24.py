"""Mock transport only: exact4B24, no replay/retry or analysis access."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.oracle4b_execution_common import PLAN,jl,read,verify_candidate
from scripts import run_oracle4b_worker24 as worker


class ExecutionTests(unittest.TestCase):
    def test_frozen_candidate(self):
        verify_candidate()
        self.assertEqual(len(jl(PLAN/'jobs_frozen_disabled24.jsonl')),24)
        self.assertEqual(len(jl(PLAN/'public_targets12.jsonl')),12)

    def run_fixture(self,fail=False):
        jobs=jl(PLAN/'jobs_frozen_disabled24.jsonl')
        cfg=read(PLAN/'experiment_config_disabled.json');calls=[]
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            out=Path(folder)
            def save(name,value):(out/name).write_text(json.dumps(value,ensure_ascii=False),encoding='utf8')
            save('execution_authorization.json',dict(enabled=True,max_model_calls=24))
            save('execution_config.json',cfg)
            save('execution_seal.json',dict(worker_guard_hashes={}))
            for source,dest in [('jobs_frozen_disabled24.jsonl','jobs_frozen.jsonl'),('public_targets12.jsonl','public_targets.jsonl'),
                                ('input_token_measurements24.jsonl','input_token_measurements.jsonl')]:
                (out/dest).write_bytes((PLAN/source).read_bytes())
            def transport(path,data=None):
                if path=='/api/version':return dict(version='0.40.22')
                if path=='/api/tags':return dict(models=[dict(name='qwen3:4b',digest=cfg['model_digest'])])
                self.assertEqual(path,'/api/chat');self.assertEqual(data['model'],'qwen3:4b');calls.append(data)
                if fail:raise TimeoutError('mock failure')
                return dict(done=True,message=dict(content='',thinking='mock'),done_reason='length',eval_count=8192)
            with patch.multiple(worker,OUT=out,guard=lambda:None,call=transport,save=save,progress=lambda **kwargs:None),contextlib.redirect_stdout(io.StringIO()):
                if fail:
                    with self.assertRaises(RuntimeError):worker.main()
                    self.assertEqual(len(calls),1)
                    self.assertFalse((out/'collection_complete.json').exists())
                else:
                    worker.main()
                    self.assertEqual(calls,[j['payload'] for j in jobs])
                    self.assertEqual(read(out/'collection_complete.json')['received'],24)
                    records=[read(p) for p in (out/'raw').glob('*.json')]
                    self.assertTrue(all(r['response']['done_reason']=='length' and r['attempt']==1 for r in records))
                    with self.assertRaises(AssertionError):worker.main()
                    self.assertEqual(len(calls),24)
                self.assertFalse((out/'analysis').exists())

    def test_exact24_invalid_protocol_retained_and_no_replay(self):self.run_fixture()
    def test_transport_failure_no_retry(self):self.run_fixture(True)

    def test_actual_guard_denies_gold_proof_old_results_and_nonlocal(self):
        code="""from scripts.run_oracle4b_worker24 import guard
import socket
guard()
for action in [lambda:open('results/staged_reasoning_oracle_v1/offline_reference/gold12.jsonl'),lambda:open('results/staged_reasoning_oracle_v1/oracle_verification12.jsonl'),lambda:open('results/staged_reasoning_oracle_v1/execution24/analysis/scored_rows24.jsonl'),lambda:socket.socket().connect(('192.0.2.1',443))]:
 try:action()
 except PermissionError:pass
 else:raise AssertionError('guard failed')
"""
        process=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
        self.assertEqual(process.returncode,0,process.stderr)

    def test_owned_resource_sampler(self):
        from scripts.oracle4b_resources import sample
        result=sample(os.getpid())
        self.assertEqual(result['owned_root_pid'],os.getpid())
        self.assertIn(os.getpid(),result['owned_pids'])
        self.assertIsNotNone(result['owned_sum_rss_bytes'])
        self.assertGreater(result['owned_sum_rss_bytes'],0)

    def test_relocated_cache_preserves_frozen_model_identity(self):
        from scripts.oracle4b_execution_common import sha
        identity=read(PLAN/'model_identity_receipt.json')
        recovery=read(PLAN/'startup_recovery_receipt.json')
        self.assertEqual(recovery['logical_digest'],identity['logical_model_digest'])
        self.assertEqual(recovery['model_attempts_before_recovery'],0)
        for asset in identity['assets']:
            target=Path(recovery['runtime_store'])/'blobs'/Path(asset['path']).name
            self.assertEqual(sha(target),asset['sha256'])

    def test_canonical_registration_preserves_all_inference_layers(self):
        from scripts.oracle4b_execution_common import sha
        identity=read(PLAN/'model_identity_receipt.json')
        receipt=read(PLAN/'runtime_manifest_compatibility.json')
        store=Path(receipt['runtime_store'])
        tag=store/'manifests/registry.ollama.ai/library/qwen3/4b'
        self.assertEqual(sha(tag),identity['logical_model_digest'])
        original=read(Path(identity['actual_tag_manifest_path']))
        native=read(tag)
        self.assertEqual(native['config'],original['config'])
        self.assertEqual(native['layers'],[r for r in original['layers'] if r['mediaType']!='application/vnd.docker.distribution.manifest.v2+json'])


if __name__=='__main__':unittest.main()
