"""Offline reuse, native-tokenizer, isolation and cost-proxy regression checks."""
import copy
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.prepare_staged_oracle_4b import OUT,PARENT,MODEL,read,jl,direct_cost_rows
from src.staged_4b_offline import Native4BTokenizer,render_native4b


class Oracle4BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.identity=read(OUT/'model_identity_receipt.json')
        blob=next(x['path'] for x in cls.identity['assets'] if x['media_type']=='application/vnd.ollama.image.model')
        cls.tokenizer=Native4BTokenizer(blob)

    def test_only_model_payload_changes(self):
        old=jl(PARENT/'jobs_frozen_disabled24.jsonl');new=jl(OUT/'jobs_frozen_disabled24.jsonl')
        self.assertEqual(len(new),24)
        for a,b in zip(old,new):
            restored=copy.deepcopy(b['payload']);restored['model']=a['payload']['model']
            self.assertEqual(restored,a['payload'])
            self.assertEqual(b['source_job_id'],a['job_id'])
            self.assertEqual(b['sequence'],a['sequence'])
            self.assertEqual(b['sample_id'],a['sample_id'])
            self.assertEqual(b['method'],a['method'])
            self.assertEqual(b['payload']['model'],MODEL)

    def test_all_frozen_data_and_order_reused_as_bytes(self):
        for name in ('public_targets12.jsonl','oracle_states12.jsonl','oracle_freeze.json','selection_freeze.json',
                     'execution_order_balance.json','evaluation_plan_frozen.json'):
            self.assertEqual((OUT/name).read_bytes(),(PARENT/name).read_bytes())
        self.assertEqual(read(OUT/'execution_order_balance.json')['first_counts'],{'B0':6,'O1':6})

    def test_native_think_is_atomic_gguf_user_defined_token(self):
        self.assertEqual(self.tokenizer.encode('<think>\n'),[151667,198])
        self.assertEqual(self.tokenizer.encode('</think>'),[151668])
        self.assertEqual(self.tokenizer.pre,'qwen2')

    def test_archived_actual4b_prompt_calibrates_without_generation(self):
        sample=read(ROOT/'results/lightweight_thinking_v1/raw/screening/qwen3_4b/direct__v05-auction-v0-s0-condition.json')
        self.assertEqual(len(self.tokenizer.encode(render_native4b(sample['payload']))),sample['response']['prompt_eval_count'])
        checks=read(OUT/'tokenizer_calibration_historical4b.json')
        self.assertEqual(checks['total'],292)
        self.assertEqual(checks['matches'],292)
        self.assertEqual(checks['generation_calls'],0)

    def test_native_template_rejects_extra_message_and_thinking_off(self):
        payload=copy.deepcopy(jl(OUT/'jobs_frozen_disabled24.jsonl')[0]['payload'])
        payload['messages'].append(dict(role='user',content='forbidden extra example'))
        with self.assertRaises(AssertionError):render_native4b(payload)
        payload=copy.deepcopy(jl(OUT/'jobs_frozen_disabled24.jsonl')[0]['payload']);payload['think']=False
        with self.assertRaises(AssertionError):render_native4b(payload)

    def test_actual4b_budget_and_disabled24_only(self):
        cfg=read(OUT/'experiment_config_disabled.json')
        self.assertEqual(cfg['options'],read(PARENT/'experiment_config_disabled.json')['options'])
        self.assertFalse(cfg['enabled']);self.assertFalse(cfg['readiness']);self.assertFalse(cfg['execution_authorized'])
        self.assertEqual(cfg['planned_new4b_calls'],24);self.assertEqual(cfg['new17b_calls'],0)
        counts={r['job_id']:r['input_tokens'] for r in jl(OUT/'input_token_measurements24.jsonl')}
        for job in jl(OUT/'jobs_frozen_disabled24.jsonl'):
            actual=len(self.tokenizer.encode(render_native4b(job['payload'])))
            self.assertEqual(actual,counts[job['job_id']])
            self.assertLessEqual(actual+cfg['options']['num_predict']+256,cfg['options']['num_ctx'])

    def test_direct_filter_precedes_cross_condition_dedup(self):
        common=dict(payload_sha256='same',created_at='same',options_match=True,combined=True)
        alias=dict(common,screening=False,condition='E1')
        original=dict(common,screening=True,condition='direct')
        self.assertEqual(direct_cost_rows([alias,original]),[original])
        self.assertEqual(direct_cost_rows([original,copy.deepcopy(original)]),[original])

    def test_offline_guard_blocks_gold_network_and_process_launch(self):
        code="""from src.staged_4b_offline import install_preparation_guard
import socket,subprocess
install_preparation_guard()
for action in [lambda:open('results/staged_reasoning_oracle_v1/offline_reference/gold12.jsonl'),lambda:socket.socket(),lambda:subprocess.Popen(['never-run-an-executable'])]:
 try:action()
 except PermissionError:pass
 else:raise AssertionError('offline guard failed')
"""
        process=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
        self.assertEqual(process.returncode,0,process.stderr)


if __name__=='__main__':unittest.main()
