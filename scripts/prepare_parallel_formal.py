"""Offline authorization/policy snapshot, including historical budget occupancy."""
from contextlib import closing
from decimal import Decimal as D
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_provider_migration import preflight

def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def main():
    p,_,rr,kept=preflight('formal')
    if (ROOT/'results/formal_provider_v2_parallel/calls.sqlite3').exists():raise ValueError('Existing run: never reset policy or history')
    tests=json.loads((ROOT/'results/parallel_formal_preflight/tests.json').read_text(encoding='utf-8'))
    if not tests['passed']:raise ValueError('Concurrency tests not passed')
    attempts={};sources=[]
    for path in (ROOT/'results').rglob('calls.sqlite3'):
        try:
            with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True))as db:
                rows=db.execute('select id,phase,cachekey,reserved,charged,status,stamp from calls').fetchall()
        except sqlite3.Error:continue
        sources.append(str(path.relative_to(ROOT)).replace('\\','/'))
        for ident,phase,key,res,charged,status,stamp in rows:
            identity=(phase,key,stamp,ident);cost=D(charged if charged is not None else res)
            attempts[identity]=max(attempts.get(identity,D(0)),cost)
    all_history=sum(attempts.values(),D(0));stage=all_history+D('.60')-D('.046308')
    raw=[]
    for path in (ROOT/'results/deepseek_official_compat_v1_raw/deepseek_official').glob('attempt-*.json'):
        raw.append(json.loads(path.read_text(encoding='utf-8')))
    independent=sum((F(r['response']['usage']['prompt_cache_hit_tokens'])*F(4,100)+F(r['response']['usage']['prompt_cache_miss_tokens'])*2+F(r['response']['usage']['completion_tokens'])*8 for r in raw),F(0))/1000000
    audit=dict(token_calculation_independently_recomputed=str(independent),decimal_cny=str(D(independent.numerator)/independent.denominator),
        input_tokens=sum(r['response']['usage']['prompt_tokens']for r in raw),output_tokens=sum(r['response']['usage']['completion_tokens']for r in raw),
        duplicate_response_ids=len({r['response']['id']for r in raw})!=24,
        formula_error_found=False,observed_account_decrease_cny='.60',exact_billing_cause_known=False,
        complete_itemized_bill_accessible=False,user_other_activity_information='User cannot obtain detail or confirm other activity',
        historical_unique_attempts=len(attempts),history_sources=sources,history_all_ledger_upper_cny=str(all_history),
        historical_formal_upper_cny='.6677639',historical_stage_occupancy_cny=str(stage),
        extra_unattributed_compatibility_balance_hold_cny='.553692',
        no_history_occupancy_released=True,extra_paid_model_probes=0)
    (ROOT/'results/parallel_formal_preflight/billing_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    directive='docs/USER_PARALLEL_FORMAL_DIRECTIVE_20261214.md'
    policy=dict(version='formal-provider-v2-parallel-20261214',enabled=True,authorization_status='user_approved',
        approval_record=dict(source=directive,sha256=sha(directive),conditional_budget_safety=True),
        base_plan_sha256=sha('configs/formal_v1_provider_v2/plan.json'),normal_calls=6156,attempt_cap=6772,
        history_formal_cny='.6677639',history_stage_cny=str(stage),formal_cumulative_cap_cny='145',stage_cumulative_cap_cny='150',
        providers=dict(deepseek_official=dict(normal_calls=2098,attempt_cap=2308,cost_cap_cny='40',rpm=6),
                       qianwen=dict(normal_calls=4058,attempt_cap=4464,cost_cap_cny='105',rpm=6)),
        first_batch=dict(normal_calls=120,attempt_cap=132,cost_cap_cny='5',deepseek=86,qianwen=34,semantic_accuracy_used=False),
        official_nominal_total_cny='5.287439216284234847661276001',
        financial_policy=dict(unknown_prior_debit_held_in_history=True,initial_deepseek_price_reservation_multiplier=13,
            multiplier_applies_to_UTF8_byte_plus8192_input_and2048_output_upper_reservation=True,
            successful_financial_holds_cleared_only_at_actual_balance_checkpoint=True,
            failed_or_unknown_reservations_never_released=True,first_balance_checkpoint_every=9,later_every=20,
            balance_material_excess_cny='.05',stop_if_observed_ratio_projects_over_cny='39',
            metadata_counts_toward_provider_and_global_and_first_attempt_caps=True,
            never_claim_account_debit_is_itemized_batch_invoice=True),
        source_hashes={s:sha(s)for s in ('src/parallel_formal_ledger.py','scripts/run_parallel_formal.py','scripts/check_parallel_formal_batch.py','src/provider_cohort_merge.py')},
        tests_sha256=sha('results/parallel_formal_preflight/tests.json'),frozen_research_conditions_unchanged=True)
    (ROOT/'configs/formal_v1_provider_v2/parallel_overlay.json').write_text(json.dumps(policy,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(normal_calls=len(rr),retained=len(kept),tests=tests['tests'],history_formal_cny=policy['history_formal_cny'],history_stage_cny=str(stage),
        maximum_new_by_formal_cumulative_cny=str(D(145)-D(policy['history_formal_cny'])),billing_cause_verified=False,
        bounded_formal_first_batch_authorized=True,new_paid_development_calls=0),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
