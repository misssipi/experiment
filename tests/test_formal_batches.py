import copy
import hashlib
import json
import unittest
from src.formal_batches import make_plan,authorize_batch,stop_reason,forecast_remaining

class FormalBatchTests(unittest.TestCase):
    def setUp(self):
        self.rs=[dict(stage='formal',sample_id=str(i),model='m',method='direct') for i in range(6294)]
        self.p=make_plan(self.rs,'frozen-fixture-hash')
        self.a=dict(enabled=True,authorization_status='user_approved',approval_record='TEST ONLY',authorized_batches=[1,2],attempt_cap=6924,cost_cap_cny='145',batch_plan_sha256=hashlib.sha256(json.dumps(self.p,sort_keys=True).encode()).hexdigest())
    def test_partitions_exhaust_fixed_order_and_budget(self):
        self.assertEqual([i for b in self.p['batches'] for i in b['indices']],list(range(6294)))
        self.assertEqual(sum(b['attempt_cap'] for b in self.p['batches']),6924)
        self.assertEqual(sum(float(b['cost_cap_cny']) for b in self.p['batches']),145)
        _,n,c=authorize_batch(self.p,1,self.a,None);self.assertEqual((n,float(c)),(132,5))
    def test_no_implicit_budget_or_receipt(self):
        for a in ({},dict(self.a,authorized_batches=[]),dict(self.a,batch_plan_sha256='bad')):
            with self.assertRaises(ValueError):authorize_batch(self.p,1,a,None)
        with self.assertRaises(ValueError):authorize_batch(self.p,2,self.a,None)
        r=dict(batch=1,complete=True,engineering_gate_passed=False,request_sha256=self.p['request_sha256'])
        with self.assertRaises(ValueError):authorize_batch(self.p,2,self.a,r)
    def test_caps_are_stable_on_resume_and_not_per_model(self):
        r=dict(batch=1,complete=True,engineering_gate_passed=True,request_sha256=self.p['request_sha256'],cumulative_network_attempts=21,cumulative_ledger_cny='.1')
        _,n,c=authorize_batch(self.p,2,self.a,r);self.assertEqual(n,6813);self.assertEqual(float(c),140.1)
    def test_monitor_does_not_take_semantic_accuracy(self):
        r=dict(model='m',method='direct',response_model='m',finish_reason='stop',usage=dict(prompt_tokens=10,completion_tokens=2),monitor=dict(protocol_valid=True))
        self.assertIsNone(stop_reason(1,r,[r]))
        for changed in [dict(unexpected_thinking=True),dict(response_model='other'),dict(usage={}),dict(finish_reason='length')]:
            self.assertIsNotNone(stop_reason(1,r|changed,[r|changed]))
        bare=r|dict(monitor=dict(protocol_valid=False,interpretable=True));self.assertIsNone(stop_reason(1,bare,[bare,bare]));bad=r|dict(monitor=dict(protocol_valid=False,interpretable=False));self.assertIsNone(stop_reason(1,bad,[bad]));self.assertIsNotNone(stop_reason(1,bad,[bad,bad]))
    def test_cost_checkpoint_uses_real_usage_without_semantic_scores(self):
        r=dict(stage='access_check',sample_id='dev',model='m',method='direct',messages=[dict(content='x'*100)])
        next_r=r|dict(stage='formal',sample_id='test',messages=[dict(content='x'*1000)])
        prices=[dict(model='m',reserve_input='2',reserve_output='8')]
        self.assertIsNone(forecast_remaining([r,next_r],[],prices))
        completed=r|dict(usage=dict(prompt_tokens=50,completion_tokens=10))
        estimate=forecast_remaining([r,next_r],[completed],prices)
        self.assertAlmostEqual(float(estimate),(657*2+150*8)/1000000)
