"""Offline engineering fixtures only. No real credentials or model evidence."""
from dataclasses import replace
from contextlib import closing
from decimal import Decimal as D
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from src.model_client import CallError, BudgetError, NoRedirect
from src.provider_migration_client import ProviderClient, ProviderConfig, payload_for, cache_key, credentials, DEEPSEEK, QIANWEN
from scripts.run_provider_migration import preflight, check_approval


def config(**kwargs):
    return ProviderConfig(**{**dict(key='FIXTURE_ONLY_SECRET',provider='deepseek_official',
        base=DEEPSEEK,model='deepseek-flash',enabled=True,phase='migration_compat',
        experiment_hash='a'*64,max_calls=30,max_cost=D(1),input_price=D(2),output_price=D(8),retries=0),**kwargs})


def response():
    return dict(model='deepseek-flash',choices=[dict(message=dict(content='FIXTURE'),finish_reason='stop')],
        usage=dict(prompt_tokens=100,completion_tokens=10,prompt_cache_hit_tokens=40,prompt_cache_miss_tokens=60))


class MigrationTests(unittest.TestCase):
    def test_official_exact_wire_payload(self):
        c=config();c.validate();p=payload_for(c,[dict(role='user',content='fixture')])
        self.assertEqual(p['thinking'],{'type':'disabled'});self.assertEqual(p['temperature'],0)
        self.assertNotIn('enable_thinking',p);self.assertNotIn('response_format',p)
        self.assertEqual(p['model'],'deepseek-flash');self.assertEqual(p['max_tokens'],2048)

    def test_qianwen_payload_and_secret_are_separate(self):
        c=config(provider='qianwen',base=QIANWEN,model='glm-5.1',input_price=D(8),output_price=D(28))
        c.validate();p=payload_for(c,[])
        self.assertIs(p['enable_thinking'],False);self.assertNotIn('thinking',p)
        self.assertNotIn(c.key,repr(c));self.assertIsNone(NoRedirect().redirect_request(None,None,None,None,None,None))

    def test_reject_unverified_endpoint_model_and_tariff(self):
        for changes in [dict(base='https://api.deepseek.com.evil.test'),dict(base=DEEPSEEK+'/v1'),
                        dict(model='deepseek-v4.1-flash-1017'),dict(input_price=D(1)),dict(temperature=1)]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):config(**changes).validate()

    def test_key_routing_without_fallback(self):
        with tempfile.TemporaryDirectory()as tmp,patch.dict(os.environ,{},clear=True):
            root=Path(tmp);(root/'.env').write_text('LLM_API_KEY=Q_FIXTURE\n',encoding='utf-8')
            self.assertEqual(credentials(root,'qianwen'),'Q_FIXTURE')
            self.assertEqual(credentials(root,'deepseek_official'),'')
            (root/'.env.deepseek').write_text('DEEPSEEK_API_KEY=D_FIXTURE\n',encoding='utf-8')
            self.assertEqual(credentials(root,'deepseek_official'),'D_FIXTURE')

    def test_cache_identity_includes_version_parameters_prompt_scope_provider_input(self):
        c=config();p=payload_for(c,[dict(role='user',content='fixture')]);k=cache_key(c,p,'s','v')
        identities=[cache_key(replace(c,advertised_version='other'),p,'s','v'),
            cache_key(replace(c,experiment_hash='b'*64),p,'s','v'),cache_key(replace(c,provider='qianwen'),p,'s','v'),
            cache_key(c,{**p,'max_tokens':1024},'s','v'),cache_key(c,p,'other','v'),cache_key(c,p,'s','other')]
        self.assertTrue(all(x!=k for x in identities))

    def test_cache_hit_is_not_network_attempt_and_wire_saved(self):
        calls=[]
        with tempfile.TemporaryDirectory()as tmp:
            client=ProviderClient(config(),Path(tmp),transport=lambda c,p:(calls.append(p)or response()),sleeper=lambda _:None)
            self.assertFalse(client.complete([],'s','v')['cache_hit']);self.assertTrue(client.complete([],'s','v')['cache_hit'])
            self.assertEqual(len(calls),1);self.assertEqual(client.report()['network_attempts'],1)
            raw=json.loads((Path(tmp)/'attempt-1.json').read_text(encoding='utf-8'))
            self.assertEqual(raw['request']['thinking'],{'type':'disabled'})
            self.assertNotIn('FIXTURE_ONLY_SECRET',(Path(tmp)/'attempt-1.json').read_text(encoding='utf-8'))

    def test_attempt_cap_checked_before_network(self):
        calls=[]
        with tempfile.TemporaryDirectory()as tmp:
            client=ProviderClient(config(max_calls=1),Path(tmp),transport=lambda c,p:(calls.append(1)or response()),sleeper=lambda _:None)
            client.complete([],'s1','v')
            with self.assertRaises(BudgetError):client.complete([],'s2','v')
            self.assertEqual(len(calls),1)

    def test_cost_reservation_checked_before_network(self):
        with tempfile.TemporaryDirectory()as tmp:
            client=ProviderClient(config(max_cost=D('0.000001')),Path(tmp),transport=lambda *_:self.fail('Network forbidden'))
            with self.assertRaises(BudgetError):client.complete([],'s','v')
            self.assertEqual(client.report()['network_attempts'],0)

    def test_failed_retries_count_and_reservations_are_retained(self):
        calls=[]
        def fail(*_):calls.append(1);raise urllib.error.URLError('FIXTURE_ONLY_SECRET')
        with tempfile.TemporaryDirectory()as tmp:
            client=ProviderClient(config(retries=1),Path(tmp),transport=fail,sleeper=lambda _:None)
            with self.assertRaises(CallError):client.complete([],'s','v')
            self.assertEqual(client.report()['network_attempts'],2);self.assertEqual(len(calls),2)
            self.assertGreater(D(client.report()['upper_estimated_cost_cny']),0)
            self.assertNotIn('FIXTURE_ONLY_SECRET',''.join(p.read_text(encoding='utf-8')for p in Path(tmp).glob('failure*')))

    def test_unknown_parse_error_leaves_pending_and_blocks_replay(self):
        with tempfile.TemporaryDirectory()as tmp:
            client=ProviderClient(config(),Path(tmp),transport=lambda *_:(_ for _ in ()).throw(ValueError('fixture')),sleeper=lambda _:None)
            with self.assertRaises(CallError):client.complete([],'s','v')
            with self.assertRaises(BudgetError):client.complete([],'s','v')
            self.assertEqual(client.report()['network_attempts'],1)

    def test_missing_usage_is_saved_but_not_cached(self):
        raw=response();raw['usage']={}
        with tempfile.TemporaryDirectory()as tmp:
            client=ProviderClient(config(),Path(tmp),transport=lambda *_:raw,sleeper=lambda _:None)
            with self.assertRaises(CallError):client.complete([],'s','v')
            self.assertTrue((Path(tmp)/'attempt-1.json').exists())
            with closing(sqlite3.connect(client.db))as db:self.assertEqual(db.execute('select count(*)from cache').fetchone()[0],0)

    def test_native_schema_change_rejected(self):
        with tempfile.TemporaryDirectory()as tmp:
            client=ProviderClient(config(),Path(tmp),transport=lambda *_:self.fail('Network forbidden'))
            with self.assertRaises(ValueError):client.complete([],'s','v',response_format={'type':'json_object'})

    def test_frozen_prompts_retained_cohorts_and_counts(self):
        p,_,rr,kept=preflight('formal')
        self.assertEqual(len(rr),6156);self.assertEqual(len(kept),138)
        self.assertEqual(sum(r['provider']=='deepseek_official'for r in rr),2098)
        self.assertFalse(any(r['model']=='deepseek-v4.1-flash-1017'for r in kept+rr))
        self.assertEqual(sum(r['provider']=='qianwen'for r in rr),4058)

    def test_pending_approval_cannot_read_credentials(self):
        from scripts.run_provider_migration import main
        with patch('scripts.run_provider_migration.credentials',side_effect=AssertionError('Credential read forbidden')):
            for scope in ('compat','formal'):
                with self.subTest(scope=scope),self.assertRaisesRegex(ValueError,'approval absent'):
                    main(scope,True,1 if scope=='formal'else None)

    def test_compatibility_dev_only_both_methods(self):
        _,ss,rr,_=preflight('compat')
        self.assertEqual(len(ss),12);self.assertEqual(len(rr),24)
        self.assertEqual({r['method']for r in rr},{'direct','step_by_step'})
        self.assertTrue(all(s['split']=='development'for s in ss.values()))

if __name__=='__main__':unittest.main()
