"""Mock-transport tests only; no model service or real chat requests."""
import contextlib
import copy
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
from scripts import run_contribution4b_t3_worker24 as worker
from scripts import contribution4b_execution_common as common


class CollectionTests(unittest.TestCase):
    def test_frozen_scope_and_canonical_identity(self):
        common.verify_candidate()
        jobs = common.jl(common.PLAN / 'jobs_frozen_disabled48.jsonl')
        config = common.read(common.PLAN / 'experiment_config_disabled.json')
        common.validate_jobs(jobs[:24], config)
        self.assertTrue(all(j['task'] == 'T2' for j in jobs[24:]))
        tag = ROOT / '.local-models/oracle4b_24/manifests/registry.ollama.ai/library/qwen3/4b'
        self.assertEqual(common.sha(tag), config['model_digest'])

    def fixture(self, mode='success'):
        jobs = common.jl(common.PLAN / 'jobs_frozen_disabled48.jsonl')[:24]
        config = common.read(common.PLAN / 'experiment_config_disabled.json')
        if mode == 'T2':
            jobs[0]['task'] = 'T2'
        if mode == 'payload_tamper':
            jobs[0]['payload']['options']['seed'] = 0
        calls = []
        with tempfile.TemporaryDirectory(dir=ROOT / 'tests') as folder:
            out = Path(folder)
            def save(name, value):
                (out / name).write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
            save('execution_config.json', config)
            save('execution_authorization.json', dict(enabled=True, max_model_calls=24, tasks=['T3'],
                                                      analysis_authorized=False, T2_authorized=False))
            save('execution_seal.json', dict(worker_guard_hashes={}))
            (out / 'jobs_frozen.jsonl').write_text(''.join(json.dumps(j) + '\n' for j in jobs), encoding='utf-8')
            (out / 'public_targets.jsonl').write_bytes((common.PLAN / 'public_t3_12.jsonl').read_bytes())
            tokens = [j for j in common.jl(common.PLAN / 'input_token_measurements48.jsonl') if j['task'] == 'T3']
            (out / 'input_token_measurements.jsonl').write_text(''.join(json.dumps(j) + '\n' for j in tokens), encoding='utf-8')
            def transport(path, payload=None):
                if path == '/api/version':
                    return dict(version='0.40.22')
                if path == '/api/tags':
                    return dict(models=[dict(name='qwen3:4b', digest=config['model_digest'])])
                self.assertEqual(path, '/api/chat')
                calls.append(copy.deepcopy(payload))
                if mode == 'timeout':
                    raise TimeoutError('Mock transport failure')
                return dict(done=mode != 'incomplete', message=dict(thinking='mock trace', content=''),
                            done_reason='length', eval_count=8192)
            with patch.multiple(worker, OUT=out, guard=lambda: None, call=transport,
                                save=save, progress=lambda **kwargs: None), contextlib.redirect_stdout(io.StringIO()):
                if mode in ['T2', 'payload_tamper']:
                    with self.assertRaises(AssertionError):
                        worker.main()
                    self.assertEqual(calls, [])
                elif mode in ['timeout', 'incomplete']:
                    with self.assertRaises(RuntimeError):
                        worker.main()
                    self.assertEqual(len(calls), 1)
                    self.assertEqual(len(list((out / 'raw').glob('*.json'))), 1)
                    record = common.read(next((out / 'raw').glob('*.json')))
                    self.assertEqual(record['status'], 'infrastructure_error')
                    if mode == 'incomplete':
                        self.assertFalse(record['response']['done'])
                    self.assertFalse((out / 'collection_complete.json').exists())
                    with self.assertRaises(AssertionError):
                        worker.main()
                    self.assertEqual(len(calls), 1)
                else:
                    worker.main()
                    self.assertEqual(calls, [j['payload'] for j in jobs])
                    self.assertEqual(common.read(out / 'collection_complete.json')['received'], 24)
                    records = [common.read(p) for p in (out / 'raw').glob('*.json')]
                    self.assertTrue(all(r['attempt'] == 1 and r['task'] == 'T3' for r in records))
                    self.assertTrue(all(r['response']['done_reason'] == 'length' for r in records))
                    self.assertTrue(all(not r['online_protocol']['protocol_valid'] for r in records))
                    with self.assertRaises(AssertionError):
                        worker.main()
                    self.assertEqual(len(calls), 24)
                self.assertFalse((out / 'analysis').exists())
                self.assertFalse(common.read(out / 'execution_authorization.json')['T2_authorized'])

    def test_exact24_retains_empty_cap_responses_and_forbids_replay(self):
        self.fixture()

    def test_timeout_stops_without_retry(self):
        self.fixture('timeout')

    def test_incomplete_response_retained_and_stops(self):
        self.fixture('incomplete')

    def test_T2_rejected_before_any_generation(self):
        self.fixture('T2')

    def test_changed_payload_rejected_before_generation(self):
        self.fixture('payload_tamper')

    def test_closing_authority_does_not_enable_analysis_or_T2(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'tests') as folder:
            out = Path(folder)
            (out / 'execution_authorization.json').write_text(json.dumps(dict(enabled=True,
                max_model_calls=24, T2_authorized=False, analysis_authorized=False)), encoding='utf-8')
            with patch.object(common, 'OUT', out):
                common.close_authorization('test complete')
            auth = common.read(out / 'execution_authorization.json')
            self.assertFalse(auth['enabled'])
            self.assertFalse(auth['analysis_authorized'])
            self.assertFalse(auth['T2_authorized'])

    def test_real_guard_blocks_references_outside_history_and_remote(self):
        code = """from scripts.run_contribution4b_t3_worker24 import guard
import socket,subprocess
guard()
actions=[lambda:open('data/benchmark_v1/private_gold/gold.json'),
lambda:open('results/qwen3_4b_rule_contribution_v1/paused_t2_job_ids24.json'),
lambda:open('results/staged_reasoning_oracle_4b_v1/execution24/analysis/scored_rows24.jsonl'),
lambda:socket.socket().connect(('192.0.2.1',443)),lambda:subprocess.Popen(['not-a-real-program'])]
for action in actions:
 try:action()
 except PermissionError:pass
 else:raise AssertionError('Guard failed')
"""
        p = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', code], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == '__main__':
    unittest.main()
