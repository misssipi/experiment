import sys
from pathlib import Path
import tempfile
import unittest
from decimal import Decimal
import urllib.error
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from model_client import Config,Client,BudgetError,CallError
from state_validation import validate_state
from build_development import reference
from evaluate import score
from runtime import execute

class AuditTests(unittest.TestCase):
    def test_invalid_reference_inputs(self):
        for s in [dict(endowment=10,sent=11,multiplier=3,returned=0,threshold=2,bonus=1),dict(endowment=10,sent=1,multiplier=3,returned=4,threshold=2,bonus=1)]:
            with self.assertRaises(ValueError): reference('trust',s)
        with self.assertRaises(ValueError): validate_state('ultimatum',dict(pot=10,offer=True,minimum=1,threshold=1,bonus=1))
    def test_duplicate_rule_ids(self):
        with self.assertRaises(ValueError): execute({},[dict(id='r',target='a',expression='1'),dict(id='r',target='b',expression='2')])
    def test_bad_rule_id_outputs(self):
        for value in [None, ['R3','R3'],[{},'R3']]:
            result=score([dict(sample_id='a',answer={'rule_ids':value})],[dict(sample_id='a',answer={'rule_ids':['R3']})])
            self.assertEqual(result['invalid'],1)

class ClientTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.c=Config(key='test-secret-sentinel',enabled=True,max_cost=Decimal('1'),rpm=60)
        self.calls=0
    def transport(self,c,p):
        self.calls+=1
        return {'model':c.model,'choices':[{'message':{'content':'{}'}}], 'usage':{'prompt_tokens':10,'completion_tokens':2}}
    def client(self): return Client(self.c,Path(self.tmp.name),self.transport,sleeper=lambda t:None)
    def test_cache_resume_and_parameter_key(self):
        client=self.client(); args=([{'role':'user','content':'JSON'}],'s','v1')
        self.assertFalse(client.complete(*args)['cache_hit'])
        self.assertTrue(self.client().complete(*args)['cache_hit'])
        self.assertEqual(self.calls,1)
        client.complete(args[0],'s','v2'); self.assertEqual(self.calls,2)
        self.assertEqual(client.report()['network_attempts'],2)
    def test_retry_attempts_count_and_no_secret_persistence(self):
        def failure(c,p): raise urllib.error.HTTPError(c.base,429,'sensitive server detail',{},None)
        client=Client(self.c,Path(self.tmp.name),failure,sleeper=lambda t:None)
        with self.assertRaises(CallError): client.complete([], 's','v')
        self.assertEqual(client.report()['network_attempts'],3)
        self.assertNotIn(self.c.key,(Path(self.tmp.name)/'calls.sqlite3').read_bytes().decode(errors='ignore'))
    def test_no_auth_retry(self):
        def failure(c,p): raise urllib.error.HTTPError(c.base,401,'do not log body',{},None)
        client=Client(self.c,Path(self.tmp.name),failure)
        with self.assertRaises(CallError): client.complete([],'s','v')
        self.assertEqual(client.report()['network_attempts'],1)
    def test_budget_blocks_before_network(self):
        self.c.max_cost=Decimal('0')
        with self.assertRaises(BudgetError): self.client().complete([],'s','v')
        self.assertEqual(self.calls,0)
    def test_attempt_cap_durable(self):
        self.c.max_calls=1;client=self.client();client.complete([],'s','v')
        with self.assertRaises(BudgetError): self.client().complete([],'other','v')
        self.assertEqual(self.calls,1)
    def test_guard_default_off_endpoint_and_key_in_prompt(self):
        self.c.enabled=False
        with self.assertRaises(CallError): self.client().complete([],'s','v')
        self.c.enabled=True
        with self.assertRaises(ValueError): self.client().complete([{'role':'user','content':self.c.key}],'s','v')
        self.c.base='https://example.com'
        with self.assertRaises(ValueError): self.client()

if __name__=='__main__': unittest.main()
