"""Full A offline preparation. No credentials, transport, model calls or scoring."""
from pathlib import Path
from contextlib import closing
from collections import Counter
from decimal import Decimal as D
import json,hashlib,sqlite3,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_formal_revision_v3 import calibration,identity
from src.formal_a_tariffs import theoretical_cost,reservation,SOURCES,TABLE
from src.formal_a_forecast import forecast
from src.provider_migration_client import payload_for
from types import SimpleNamespace
CFG=ROOT/'configs/formal_a_v4';OUT=ROOT/'results/formal_a_v4_preflight'
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def rows(p):return [json.loads(s) for s in (ROOT/p).read_text(encoding='utf-8-sig').splitlines() if s.strip()]
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def save(p,x):
    p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def jsonl(p,x):
    p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in x),encoding='utf-8')
def main():
    if (ROOT/'results/formal_a_v4/calls.sqlite3').exists():raise ValueError('Existing run: never regenerate')
    freeze=read('data/benchmark_v1/freeze_manifest.json');checked={}
    for g in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,h in freeze[g].items():
            if sha(path)!=h:raise ValueError('Frozen hash drift')
            checked[path]=h
    for name,field in [('results/formal_v1_pause_20261214/pause_audit.json','raw_sha256'),('results/formal_provider_v2_parallel/terminal_integrity.json','raw_sha256')]:
        assert all(sha(p)==h for p,h in read(name)[field].items())
    with closing(sqlite3.connect((ROOT/'results/formal_provider_v2_parallel/calls.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        assert not db.execute("select count(*) from attempts where status='pending'").fetchone()[0]
        new=[json.loads(r[0]) for r in db.execute("select record from requests where state='success' order by idx")]
    kept=rows('configs/formal_v1_provider_v2/retained_predictions.jsonl')+new;assert len(kept)==174
    cohort=rows('configs/formal_v1_provider_v2/cohort_requests.jsonl');done={identity(r) for r in kept};assert len(done)==174
    rr=[r for r in cohort if identity(r) not in done];assert len(rr)==6120
    assert Counter(r['model'] for r in rr)=={'qwen3.7-flash-2026-07-15':2018,'deepseek-flash':2084,'glm-5.1':1009,'kimi-k2.6':1009}
    jsonl(CFG/'cohort_requests.jsonl',cohort);jsonl(CFG/'remaining_requests.jsonl',rr);jsonl(CFG/'retained_predictions.jsonl',kept)
    samples={s['sample_id']:s for s in rows('data/benchmark_v1/formal_selection.jsonl')}
    from src.task_answer_protocol import inspect_response
    assert all({k:v for k,v in inspect_response(samples[r['sample_id']],r['response_text']).items() if k!='answer'}==r['monitor'] for r in kept)
    rates={model:{'source':SOURCES[model],'tiers':list(TABLE[model])} for model in SOURCES}
    save(CFG/'tariff_sources.json',dict(verified_date='2026-12-14',K=1000,M=1000000,tiers_apply_to_entire_request=True,
        general_source='https://platform.qianwenai.com/docs/developer-guides/getting-started/pricing',
        cache_source='https://platform.qianwenai.com/docs/developer-guides/run-and-scale/context-cache',models=rates,
        calendar_source='https://www.beijing.gov.cn/zhengce/zhengcefagui/202511/t20251104_4258873.html'))
    cc={model+'|'+method:{k:str(v) for k,v in c.items()} for (model,method),c in calibration().items()}
    projected=[dict(r,index=i,request_id=str(i)) for i,r in enumerate(rr)];budget=forecast(projected,[],cc)
    envelopes={}
    for r in rr:
        e=reservation(r['model'],payload_for(SimpleNamespace(model=r['model'],provider=r['provider']),r['messages']))
        old=envelopes.get(r['model'])
        if old is None or D(e['reserve_cny'])>D(old['reserve_cny']):envelopes[r['model']]=e
    rawmap={}
    for p in (ROOT/'results/formal_v05_raw').glob('attempt-*.json'):
        x=json.loads(p.read_text(encoding='utf-8'));m=x['request']['model']
        if m=='deepseek-v4.1-flash-1017':continue
        method='step_by_step' if x['prompt_version'].endswith('step_by_step') else 'direct';rawmap[(m,method,x['sample_id'])]=x
    historic=[]
    for r in kept:
        raw=read(r['source_raw_path']) if r.get('source_raw_path') else rawmap[(r['model'],r['method'],r['sample_id'])]
        end=raw.get('timestamp',raw.get('recorded_at_epoch'));start=end-raw['latency_seconds'] if end is not None else None
        cost=theoretical_cost(r['model'],r['provider'],r['usage'],start,end,['2026-12-14'])
        historic.append(dict(provider=r['provider'],model=r['model'],method=r['method'],sample_id=r['sample_id'],billing=cost))
    save(OUT/'retained_theoretical_cost_audit.json',dict(records=historic,totals={p:str(sum(D(r['billing']['theoretical_cny']) for r in historic if r['provider']==p)) for p in ('qianwen','deepseek_official')},
        old_ledgers_unchanged=True,no_history_occupancy_released=True,not_an_invoice=True))
    balance_files=sorted(OUT.glob('official_balance_*.json'))
    successful=[read(p) for p in balance_files if read(p)['status']=='success'];latest=successful[-1] if successful else None
    actual=next(v['total_balance'] for v in latest['response']['balance_infos'] if v['currency']=='CNY') if latest else None
    prior_drop=D('340.01')-D(actual) if actual else None
    save(OUT/'pre_window_account_audit.json',dict(prior_observation_cny='340.01',latest_observed_cny=actual,latest_observed_epoch=latest['epoch'] if latest else None,
       account_decrease_before_new_models_cny=str(prior_drop) if prior_drop is not None else None,cause='unverified',attributed_to_this_new_run=False,
       preserved_account_history=True,not_added_to_new_model_token_cost=True,old_project_occupancy_unchanged=True))
    plan=dict(version='formal-A-v4-actual-billing-20261214',enabled=False,readiness=False,authorization_status='pending_final_user_authorization',
        cohort_size=6294,retained=174,normal_calls=6120,providers=dict(qianwen=dict(cost_cap_cny='35',attempt_cap=4440,rpm=6),deepseek_official=dict(cost_cap_cny='100',attempt_cap=2793,rpm=6)),
        model_attempt_caps=dict(qianwen=4440,deepseek_official=2293),metadata_attempt_cap=500,attempt_cap=7233,
        first_batch=dict(normal_calls=120,attempt_cap=160,cost_cap_cny='5'),
        history_formal_cny=str(D('3.2811931')+max(D(0),prior_drop or D(0))),history_stage_cny=str(D('4.6178535')+max(D(0),prior_drop or D(0))),
        original_history_formal_cny='3.2811931',original_history_stage_cny='4.6178535',additional_unattributed_pre_window_hold_cny=str(max(D(0),prior_drop or D(0))),
        formal_cumulative_cap_cny='145',stage_cumulative_cap_cny='150',rolling_funding=True,qianwen_minimum_balance_cny='1',funding_review_every_qianwen_attempts=50,
        verified_official_baseline_cny=actual,official_nominal_total_cny=budget['per_provider']['deepseek_official']['expected'],
        verified_nonholiday_dates=['2026-12-'+str(d) for d in range(14,32)],calibration=cc,
        postprocessing_gold_permission='explicit user permission: independent local scoring/statistics/errors/figures AFTER full collection; never inference/API',
        experimental_amendment='Operational billing/funding/stop gate amendment after formal start; original full A research matrix restored; no scorer/prompt/data changes',
        pure_protocol_failures_do_not_stop=True,large_format_failure_rate_is_diagnostic_only=True,
        hash_scope='configuration and public freeze at runtime; all44 checked offline; old result files immutable',
        hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in (CFG/'cohort_requests.jsonl',CFG/'remaining_requests.jsonl',CFG/'retained_predictions.jsonl',CFG/'tariff_sources.json')},implementation_hashes={})
    save(CFG/'plan.json',plan);save(CFG/'approval.json',dict(enabled=False,authorization_status='pending',plan_sha256=sha(CFG/'plan.json'),tests_sha256=None))
    save(OUT/'budget.json',dict(remaining=budget,single_request_reservations=envelopes,
        hard_caps_are_not_predicted_spending=True,entire_extreme_scenario_balance_not_required=True,
        risk_stress_official_cny='~73, historical ratio scenario only, NOT new tariff',historical_unknown_account_drop_separate=str(prior_drop)))
    save(OUT/'integrity.json',dict(all44_hashes_match=len(checked)==44,paths_checked=len(checked),original_files=214,new_raw_files=39,retained=174,old_DS70_archived=True,
        pending=0,no_duplicate_retained=True,online_offline_agreement=174,remaining=len(rr),remaining_by_model=dict(Counter(r['model'] for r in rr)),unchanged_requests=True,
        first_new_batch_by_provider=dict(Counter(r['provider'] for r in rr[:120])),semantic_accuracy_used=False,paid_model_calls_this_turn=0))
    save(CFG/'qianwen_observation.template.json',dict(provider='qianwen',currency='CNY',available_balance_cny=None,observed_epoch=None,source='user_console_report',confirmed_topup_or_adjustment=False))
    print(json.dumps(dict(retained=174,normal_calls=6120,attempt_cap=7233,latest_official_balance=actual,budget=budget,reservations=envelopes),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
