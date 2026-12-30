"""Offline-only preparation. Never reads keys or makes API requests."""
from collections import Counter, defaultdict
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.provider_migration_client import QIANWEN, DEEPSEEK

FOLDER=ROOT/'configs/formal_v1_provider_v2'
COMPAT=ROOT/'configs/deepseek_official_compat_v1'
ARCHIVE=ROOT/'results/formal_v1_pause_20261214'
OLD='deepseek-v4.1-flash-1017'

def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def rows(path):return [json.loads(x) for x in (ROOT/path).read_text(encoding='utf-8').splitlines() if x.strip()]
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def save(path,value):
    path=ROOT/path;path.parent.mkdir(parents=True,exist_ok=True)
    text=json.dumps(value,ensure_ascii=False,indent=2)+'\n'
    editable=any(path.is_relative_to(ROOT/name) for name in ('configs/formal_v1_provider_v2','configs/deepseek_official_compat_v1'))
    if path.exists() and path.read_text(encoding='utf-8')!=text and not editable:
        raise ValueError('Refusing to overwrite migration artifact: '+str(path.relative_to(ROOT)))
    path.write_text(text,encoding='utf-8')
def jsonl(path,records):
    path=ROOT/path;path.parent.mkdir(parents=True,exist_ok=True)
    text=''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in records)
    if path.exists() and path.read_text(encoding='utf-8')!=text:raise ValueError('Artifact already differs')
    path.write_text(text,encoding='utf-8')
def key(r):return r['sample_id'],r['model'],r['method']
def size(r):return sum(len(m['content'].encode('utf-8'))for m in r['messages'])

def converted(r):
    provider='deepseek_official' if r['model']==OLD else 'qianwen'
    return dict(**{**r,'model':'deepseek-flash' if provider=='deepseek_official' else r['model']},
        provider=provider,base_url=DEEPSEEK if provider=='deepseek_official' else QIANWEN,
        original_model=r['model'],cohort_id=provider+'::'+('deepseek-flash' if provider=='deepseek_official' else r['model'])+'::'+r['method'],
        advertised_version='DeepSeek-V4.1-Flash-1017' if provider=='deepseek_official' else r['model'])

def estimate(requests):
    dev=rows('configs/cross_model_v4/requests.jsonl');actual=rows('results/cross_model_v4_raw/predictions.jsonl')
    lookup={key(r):r for r in dev};prices={r['model']:r for r in read('configs/formal_v05/model_registry.json')}
    cells={};total=defaultdict(lambda:defaultdict(D))
    for model,method in sorted({(r['original_model'],r['method'])for r in requests}):
        a=[r for r in actual if (r['model'],r['method'])==(model,method)]
        rr=[r for r in requests if (r['original_model'],r['method'])==(model,method)]
        ib=[size(lookup[key(r)])for r in a];it=[r['usage']['prompt_tokens']for r in a];ot=[r['usage']['completion_tokens']for r in a]
        ratio=D(sum(it))/sum(ib);maxratio=max(D(i)/b for i,b in zip(it,ib));outmean=D(sum(ot))/len(ot)
        p95=D(sorted(ot)[int(.95*(len(ot)-1))]);meanbytes=D(sum(ib))/len(ib)
        en=eo=cn=co=D(0)
        for r in rr:
            length=D(size(r));scale=max(D(1),length/meanbytes)
            en+=length*ratio;eo+=min(D(2048),outmean*scale)
            cn+=length*maxratio*D('1.25')+64;co+=min(D(2048),max(p95,outmean*D('1.5'))*scale*D('1.25'))
        p=prices[model];provider=rr[0]['provider']
        expected=(en*D(p['input_price'])+eo*D(p['output_price']))/1000000
        conservative=(cn*D(p['reserve_input'])+co*D(p['reserve_output']))/1000000*D('1.1')
        legacy=(D(5000*len(rr))*D(p['input_price'])+D((900 if method=='step_by_step' else 150)*len(rr))*D(p['output_price']))/1000000
        cells[provider+'|'+model+'|'+method]=dict(calls=len(rr),expected_cny=str(expected),conservative_cny=str(conservative),legacy5000_cny=str(legacy),expected_input_tokens=str(en),expected_output_tokens=str(eo))
        for k,v in [('expected_cny',expected),('conservative_cny',conservative),('legacy5000_cny',legacy)]:total[provider][k]+=v
    return dict(cells=cells,providers={p:{k:str(v)for k,v in c.items()}for p,c in total.items()},
        basis='Frozen 72 dev responses, per-cell token/UTF-8-byte calibration applied to each EXACT remaining request; peak no-cache prices. Official token counts/latency not yet measured. Conservative includes 10% retry scenario, not hard bound.',
        deepseek_idle_scenario_factor='0.5',legacy5000_is_measured_average=False)

def main():
    for f in (FOLDER,COMPAT):
        if (f/'approval.json').exists()and read(f/'approval.json').get('enabled'):
            raise ValueError('Cannot regenerate an enabled experiment configuration')
    for name in ('results/deepseek_official_compat_v1_raw','results/formal_v1_provider_v2_raw'):
        if (ROOT/name).exists()and any((ROOT/name).rglob('attempt-*.json')):
            raise ValueError('New real responses already exist; create a new version instead of regenerating')
    freeze=read('data/benchmark_v1/freeze_manifest.json')
    checked={}
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,h in freeze[group].items():
            if sha(path)!=h:raise ValueError('Frozen hash drift: '+path)
            checked[path]=h
    old=rows('configs/formal_v05/requests.jsonl');done=rows('results/formal_v05_raw/predictions.jsonl')
    audit=read('results/formal_v1_pause_20261214/pause_audit.json')
    if len(done)!=208 or audit['unresolved_pending_attempts']:raise ValueError('Pause snapshot differs')
    if read('configs/formal_v05/approval.json')['enabled']:raise ValueError('Old execution still enabled')
    for path,h in audit['raw_sha256'].items():
        if sha(path)!=h:raise ValueError('Original result changed after pause')
    lookup={key(r):r for r in old}
    old_ds=[r for r in done if r['model']==OLD];keep=[r for r in done if r['model']!=OLD]
    if len(old_ds)!=70 or len(keep)!=138:raise ValueError('Unexpected cohort cardinality')
    jsonl(ARCHIVE/'deepseek_qianwen_predictions.jsonl',old_ds)
    raw_files=[]
    for path in sorted((ROOT/'results/formal_v05_raw').glob('attempt-*.json')):
        value=json.loads(path.read_text(encoding='utf-8'))
        if value['request']['model']==OLD:
            snapshot=ARCHIVE/'raw_snapshot'/path.name
            if sha(snapshot)!=sha(path):raise ValueError('Archive copy differs')
            raw_files.append(dict(path=str(snapshot.relative_to(ROOT)).replace('\\','/'),sha256=sha(path)))
    save(ARCHIVE/'deepseek_qianwen_archive_manifest.json',dict(provider='qianwen',model=OLD,
        predictions=70,by_method=dict(Counter(r['method']for r in old_ds)),raw_files=raw_files,
        excluded_from_new_primary=True,reason='User requested full official-provider rerun; no provider mixing'))
    converted_all=[converted(r)for r in old];retained=[]
    for r in keep:
        request=converted(lookup[key(r)])
        retained.append({**r,**{k:request[k]for k in ('provider','base_url','cohort_id','advertised_version')},
                         'provenance':'retained_from_qianwen_formal_v05','source_predictions_sha256':sha('results/formal_v05_raw/predictions.jsonl')})
    jsonl(FOLDER/'retained_predictions.jsonl',retained)
    jsonl(FOLDER/'cohort_requests.jsonl',converted_all)
    kept={key(r)for r in keep}
    remaining=[converted(r)for r in old if r['model']==OLD or key(r)not in kept]
    jsonl(FOLDER/'requests.jsonl',remaining)
    # Keep exactly the same 12 development samples and their existing two prompts.
    dev=[converted(r)for r in rows('configs/cross_model_v4/requests.jsonl')if r['model']==OLD]
    jsonl(COMPAT/'requests.jsonl',dev)
    jsonl(COMPAT/'samples.jsonl',rows('configs/cross_model_v4/samples.jsonl'))
    registry=[]
    for p in read('configs/formal_v05/model_registry.json'):
        if p['model']==OLD:p={**p,'model':'deepseek-flash','provider':'deepseek_official','base_url':DEEPSEEK,
            'advertised_version':'DeepSeek-V4.1-Flash-1017','source':'https://api-docs.deepseek.com/zh-cn/quick_start/pricing/',
            'price_verified_date':'2026-12-14',
            'account_access':'NOT TESTED; disabled pending new authorization', 'version_kind':'Official alias; advertised dated version, not immutable guarantee'}
        else:p={**p,'provider':'qianwen','base_url':QIANWEN,'advertised_version':p['model']}
        registry.append(p)
    save(FOLDER/'model_registry.json',registry)
    immutable={**freeze['scoring_source_hashes'],**freeze['inference_source_hashes'],**freeze['public_artifact_sha256'],
               'docs/statistical_analysis_plan.md':freeze['statistical_plan_sha256'],
               'data/benchmark_v1/freeze_manifest.json':sha('data/benchmark_v1/freeze_manifest.json')}
    common=dict(version='formal-provider-v2-20261214',enabled=False,authorization_status='pending_user_confirmation',
        benchmark_version='payoff-benchmark-v1.0',benchmark_sha256=freeze['dataset_sha256'],
        temperature=0,max_tokens=2048,stream=False,native_schema=False,thinking=False,
        prompt_version='payoff-answer-v4.0-terminal',seed=20261215,timeout=90,retries=2,rpm_global=6,
        immutable_hashes=immutable,migration_registry_sha256=sha(FOLDER/'model_registry.json'),implementation_hashes={path:sha(path)for path in (
            'src/provider_migration_client.py','scripts/run_provider_migration.py','scripts/analyze_deepseek_official_compat.py',
            'scripts/assemble_provider_v2_results.py')},
        scope_is_provider_change_only=True,old_provider_results_mixed=False,
        full_normal_cohort=6294,retained_predictions=138,archived_qianwen_deepseek=70,
        stop_rules=dict(unexpected_thinking=True,model_identity_change=True,missing_usage=True,any_truncation=True,
                        per_model_method_recent_window=20,max_unparseable_before_stop=2,semantic_accuracy_used=False),
        reason='Use existing DeepSeek official balance; full rerun of both DeepSeek methods; three other providers unchanged')
    compat={**common,'scope':'compat','normal_calls':24,'attempt_cap':30,'proposed_cost_cap_cny':'1',
        'requests_sha256':sha(COMPAT/'requests.jsonl'),'samples_sha256':sha(COMPAT/'samples.jsonl'),
        'quality_gate':dict(min_interpretable_per_method=11,denominator_per_method=12,
            no_repeat_unparseable_same_task_distinct_samples=True,online_offline_agreement=True,
            all_interface_parameters_valid=True,semantic_accuracy_used=False),
        'purpose':'Development only, 12 existing samples x Direct/Steps. No native JSON mode. Not formal data.'}
    save(COMPAT/'plan.json',compat)
    save(COMPAT/'approval.json',dict(enabled=False,authorization_status='pending',plan_sha256=sha(COMPAT/'plan.json'),
        normal_calls=24,attempt_cap=30,cost_cap_cny='1',approval_record=None))
    formal={**common,'scope':'formal','normal_calls':6156,'attempt_cap':6772,
        'requests_sha256':sha(FOLDER/'requests.jsonl'),'cohort_requests_sha256':sha(FOLDER/'cohort_requests.jsonl'),
        'retained_sha256':sha(FOLDER/'retained_predictions.jsonl'),'registry_sha256':sha(FOLDER/'model_registry.json'),
        'compat_plan_sha256':sha(COMPAT/'plan.json'),
        'proposed_cost_cap_cny':'145','provider_limits':{
            'deepseek_official':dict(normal_calls=2098,attempt_cap=2308,cost_cap_cny='40'),
            'qianwen':dict(normal_calls=4058,attempt_cap=4464,cost_cap_cny='105')},
        'batches':dict(first_new_requests=120,remaining_new_requests=6036,
            first_provider_attempt_cap=132,first_provider_cost_cap_cny='5',first_total_attempt_cap=132,
            first_total_cost_cap_cny='5',engineering_gate_only=True),
        'new_primary_direct_models':['qwen3.7-flash-2026-07-15','deepseek-flash','glm-5.1','kimi-k2.6']}
    save(FOLDER/'plan.json',formal)
    save(FOLDER/'approval.json',dict(enabled=False,authorization_status='pending',plan_sha256=sha(FOLDER/'plan.json'),
        normal_calls=6156,attempt_cap=6772,cost_cap_cny='145',provider_limits=formal['provider_limits'],approval_record=None))
    budget=estimate(remaining)
    compat_estimate=estimate(dev)
    save(FOLDER/'budget.json',dict(formal=budget,compatibility=compat_estimate,
        proposed_caps=dict(formal_deepseek_cny='40',formal_qianwen_cny='105',compat_deepseek_cny='1',total_new_cny='146'),
        current_authorization=False,old_paid_attempts=209,old_saved_responses=208,
        old_upper_ledger_cny='0.6677639',old_ledger_not_transferred=True,
        dispatch_floor_hours=dict(deepseek=2098/360,qianwen=4058/360,total=6156/360,compatibility=24/360),
        runtime_note='Serial global6RPM; successful observed mean latencies below10s. Official latency unmeasured. 17.1h floor, about18-25h planning only, no finite completion guarantee; previous timeout lasted3075s. Retries/failures can extend this.',
        token_note='5000 input tokens is an old planning scenario, NOT measured average; official tokenizer/usage still unverified. No cache/idle discount assumed.'))
    summary=dict(status='paused_pending_new_approval',saved_by_cell=dict(Counter(r['model']+'|'+r['method']for r in done)),
        retained=len(retained),archived_old_deepseek=len(old_ds),new_formal_requests=len(remaining),
        new_by_provider=dict(Counter(r['provider']for r in remaining)),benchmark_frozen_paths_checked=len(checked),
        old_api_raw_unchanged=True,formal_plan_sha256=sha(FOLDER/'plan.json'),compat_plan_sha256=sha(COMPAT/'plan.json'),
        new_calls=0)
    save(FOLDER/'preparation_receipt.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
