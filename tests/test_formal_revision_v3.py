"""New amendment policy and public-only subset tests; no API calls or Gold reads."""
from copy import deepcopy
from decimal import Decimal as D
import unittest
from scripts.prepare_formal_revision_v3 import subset,units,rows,read,sha,identity,CFG,ROOT
from src.formal_revision_policy import engineering_stop,financial_floor,checkpoint_decision

class RevisionTests(unittest.TestCase):
    def row(self,valid=True):
        return dict(model='fixture',method='direct',response_model='fixture',usage=dict(prompt_tokens=1,completion_tokens=1),finish_reason='stop',monitor=dict(interpretable=valid))
    def test_two_protocol_failures_remain_scored_without_stop(self):
        r=self.row(False);self.assertIsNone(engineering_stop(r,[r,r]))
    def test_engineering_failures_still_stop(self):
        for field,value,reason in [('response_model','changed','model_identity_change'),('finish_reason','length','truncation_or_unexpected_finish'),('unexpected_thinking',True,'unexpected_thinking'),('usage',{},'missing_usage')]:
            r=self.row();r[field]=value;self.assertEqual(engineering_stop(r,[r]),reason)
    def test_large_anomaly_requires_diagnosis(self):
        r=self.row(False);self.assertEqual(engineering_stop(r,[r]*20),'large_protocol_anomaly_review')
    def test_dual_ledger_no_double_count_or_reserve_loss(self):
        self.assertEqual(financial_floor('.02','.03','.1','.2','.32'),D('.62'))
        self.assertEqual(financial_floor('.4','.03','.1','.2','.32'),D('.73'))
    def test_independent_financial_stops(self):
        base=dict(token_total='.02',debit='.32',unreconciled_reserves='.1',calls_since_checkpoint=1,cap='100',used='.32',forecast='73.44')
        self.assertIsNone(checkpoint_decision(**base))
        for change,reason in [(dict(used='101'),'provider_cap_stop'),(dict(forecast='99.01'),'forecast_review_stop'),(dict(debit='1.03'),'unattributed_drift_review_stop'),(dict(calls_since_checkpoint=5),'balance_checkpoint_required'),(dict(unreconciled_reserves='3'),'balance_checkpoint_required')]:
            self.assertEqual(checkpoint_decision(**(base|change)),reason)
    def test_public_sampling_deterministic_and_pair_complete(self):
        ss=[dict(sample_id=str(i),game_type='fixture',task_type='single',split='id_test',rule_template_id='fixture',natural_language_rules=[],participants=['A']) for i in range(8)]
        pairs=[dict(left='0',right='1'),dict(left='1',right='2')]
        a=subset(ss,pairs,5);self.assertEqual(a,subset(list(reversed(ss)),pairs,5));self.assertEqual(len(a),5)
        self.assertTrue(all((p['left'] in a)==(p['right'] in a) for p in pairs))
    def test_prepared_manifest_reuses_unchanged_prompts(self):
        original={identity(r):r for r in rows('configs/formal_v1_provider_v2/cohort_requests.jsonl')}
        selected=rows(CFG/'cohort_requests.jsonl');remaining=rows(CFG/'remaining_requests.jsonl');kept=rows(CFG/'retained_predictions.jsonl')
        self.assertEqual(len(selected),len(remaining)+len(kept))
        self.assertFalse({identity(r) for r in remaining}&{identity(r) for r in kept})
        for r in selected:self.assertEqual(r,original[identity(r)])
    def test_prepared_authorization_disabled_and_hashed(self):
        p=read(CFG/'plan.json');self.assertFalse(p['enabled']);self.assertFalse(p['readiness'])
        for path,h in p['hashes'].items():self.assertEqual(sha(path),h)
        approval=read(CFG/'approval.json');self.assertFalse(approval['enabled']);self.assertEqual(approval['plan_sha256'],sha(CFG/'plan.json'))
    def test_all_candidate_coverage(self):
        cc=read('results/formal_revision_v3_preflight/candidate_comparison.json')
        for n,c in cc.items():
            self.assertEqual(c['coverage']['one_sided_pairs'],0)
            self.assertEqual(len(c['coverage']['game_type']),6)
            self.assertEqual(len(c['coverage']['task_type']),6)

if __name__=='__main__':unittest.main()
