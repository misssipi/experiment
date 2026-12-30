"""Offline fixtures for account metadata access; never actual API evidence."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import check_deepseek_official_account as target


class AccountPreflightTests(unittest.TestCase):
    def run_case(self,currency='CNY',missing_model=False):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);plan=root/'plan.json';plan.write_text('{}',encoding='utf-8')
            approval=root/'approval.json';approval.write_text(json.dumps(dict(authorization_status='user_approved',approval_record={'source':'FIXTURE'},
                plan_sha256=hashlib.sha256(plan.read_bytes()).hexdigest())),encoding='utf-8')
            calls=[]
            class Opener:
                def open(self,request,timeout):
                    calls.append(request.full_url)
                    if request.full_url.endswith('/models'):
                        value=dict(data=[]if missing_model else [dict(id='deepseek-flash',name='FIXTURE MODEL')])
                    else:value=dict(is_available=True,balance_infos=[dict(currency=currency,total_balance='2.00')])
                    return io.StringIO(json.dumps(value))
            with patch.object(target,'ROOT',root),patch.object(target,'OUT',root/'account'),patch.object(target,'PLAN',plan),patch.object(target,'APPROVAL',approval),\
                 patch.object(target,'credentials',return_value='FIXTURE_SECRET'),patch.object(target.urllib.request,'build_opener',return_value=Opener()),redirect_stdout(io.StringIO()):
                if currency!='CNY'or missing_model:
                    with self.assertRaises(ValueError):target.main('before')
                else:
                    target.main('before');target.main('before') # Persisted results reused, no repeated GET.
                    target.main('after')
                    self.assertEqual(len(calls),3)
                    post=json.loads((root/'account/postflight.json').read_text(encoding='utf-8'))
                    self.assertEqual(post['total_http_attempts'],3)
                for path in (root/'account').glob('*.json*'):
                    self.assertNotIn('FIXTURE_SECRET',path.read_text(encoding='utf-8'))
                return calls

    def test_cny_pre_post_and_cached_reentry(self):self.run_case()
    def test_usd_requires_currency_budget_review_before_model_dispatch(self):
        calls=self.run_case(currency='USD');self.assertEqual(len(calls),1)
    def test_authorized_model_must_be_listed(self):
        calls=self.run_case(missing_model=True);self.assertEqual(len(calls),2)

if __name__=='__main__':unittest.main()
