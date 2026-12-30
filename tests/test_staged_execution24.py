"""Mock-only tests for the newly authorized Oracle24 worker boundary."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.staged_execution_common import PLAN, jl, read, verify_candidate
from scripts import run_staged_worker24 as worker


class ExecutionTests(unittest.TestCase):
    def test_frozen_candidate(self):
        verify_candidate()
        self.assertEqual(len(jl(PLAN/'jobs_frozen_disabled24.jsonl')), 24)
        self.assertEqual(len(jl(PLAN/'public_targets12.jsonl')), 12)

    def run_fixture(self, fail=False):
        jobs = jl(PLAN/'jobs_frozen_disabled24.jsonl')
        cfg = read(PLAN/'experiment_config_disabled.json')
        calls = []
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            out = Path(folder)
            def save(name, value):
                (out/name).write_text(json.dumps(value, ensure_ascii=False), encoding='utf8')
            save('execution_authorization.json', dict(enabled=True, max_model_calls=24))
            save('execution_config.json', cfg)
            save('execution_seal.json', dict(worker_guard_hashes={}))
            for src, dest in [('jobs_frozen_disabled24.jsonl', 'jobs_frozen.jsonl'),
                              ('public_targets12.jsonl', 'public_targets.jsonl'),
                              ('input_token_measurements24.jsonl', 'input_token_measurements.jsonl')]:
                (out/dest).write_bytes((PLAN/src).read_bytes())
            def transport(path, data=None):
                if path == '/api/version':
                    return dict(version='0.40.22')
                if path == '/api/tags':
                    return dict(models=[dict(name='qwen3:1.7b', digest=cfg['model_digest'])])
                self.assertEqual(path, '/api/chat')
                calls.append(data)
                if fail:
                    raise TimeoutError('mock failure')
                return dict(done=True, message=dict(content='', thinking='mock'), done_reason='length', eval_count=8192)
            with patch.multiple(worker, OUT=out, guard=lambda: None, call=transport, save=save,
                                progress=lambda **kwargs: None), contextlib.redirect_stdout(io.StringIO()):
                if fail:
                    with self.assertRaises(RuntimeError):
                        worker.main()
                    self.assertEqual(len(calls), 1)
                    self.assertFalse((out/'collection_complete.json').exists())
                else:
                    worker.main()
                    self.assertEqual(calls, [j['payload'] for j in jobs])
                    self.assertEqual(read(out/'collection_complete.json')['received'], 24)
                    records = [read(p) for p in (out/'raw').glob('*.json')]
                    self.assertTrue(all(r['response']['done_reason'] == 'length' and r['attempt'] == 1 for r in records))
                    with self.assertRaises(AssertionError):
                        worker.main()
                    self.assertEqual(len(calls), 24)

    def test_exact24_empty_truncated_finals_retained_no_replay(self):
        self.run_fixture()

    def test_transport_failure_no_retry(self):
        self.run_fixture(True)

    def test_actual_runtime_guard_blocks_gold_proof_history_and_nonlocal(self):
        code = """from scripts.run_staged_worker24 import guard
from pathlib import Path
import socket
guard()
for action in [lambda:open('results/staged_reasoning_oracle_v1/offline_reference/gold12.jsonl'), lambda:open('results/staged_reasoning_oracle_v1/oracle_verification12.jsonl'), lambda:open('results/atomic_rule_knowledge_v11/jobs_frozen_disabled72.jsonl'), lambda:socket.socket().connect(('192.0.2.1',443))]:
 try:action()
 except PermissionError:pass
 else:raise AssertionError('guard failed')
"""
        result = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], cwd=ROOT, capture_output=True, text=True, encoding='utf8')
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
