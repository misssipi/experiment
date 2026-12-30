"""Provenance/privacy/version checks after real dev run, no network calls."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.model_client import load_env
from src.task_answer_protocol import inspect_response,PUBLIC_FIELDS
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def rows(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def main():
    s=read('results/cross_model_v4/summary.json');p=read('configs/cross_model_v4/plan.json');pre=read('results/cross_model_v4_preflight/preflight.json')
    assert s['complete'] and not p['enabled'] and p['authorization_status']=='completed'
    assert all(sha(path)==h for path,h in pre['source_sha256'].items())
    assert sha('configs/cross_model_v4/requests.jsonl')==pre['request_sha256']
    requests=rows('configs/cross_model_v4/requests.jsonl');lookup={(r['sample_id'],r['model'],r['method']):r for r in requests};samples={r['sample_id']:r for r in rows('configs/cross_model_v4/samples.jsonl')}
    assert all(r['split']=='development' for r in samples.values())
    for r in requests:assert set(json.loads(r['messages'][1]['content']))==set(PUBLIC_FIELDS)
    actual=rows('results/cross_model_v4_raw/predictions.jsonl');agreement=True
    for r in actual:agreement &= {k:v for k,v in inspect_response(samples[r['sample_id']],r['response_text']).items() if k!='answer'}==r['monitor']
    assert agreement and len(actual)==72
    attempt_paths=list((ROOT/'results/cross_model_v4_raw').glob('attempt-*.json'));payloads=True
    for path in attempt_paths:
        a=json.loads(path.read_text(encoding='utf-8'));method='step_by_step' if a['prompt_version'].endswith('step_by_step') else 'direct';r=lookup[a['sample_id'],a['request']['model'],method]
        payloads &= a['request']['messages']==r['messages'] and a['request']['temperature']==0 and a['request']['max_tokens']==2048 and a['request']['enable_thinking'] is False and 'response_format' not in a['request']
    assert payloads
    assert all(sha(path)==h for path,h in read('results/cross_model_v4/raw_sha256.json').items())
    old=read('results/phase1_pilot_v04/provenance_audit.json')['raw_response_sha256'];assert len(old)==144 and all(sha(path)==h for path,h in old.items())
    for stage in ('protocol_retest_v3','protocol_confirmation_v31'):
        for name,h in read(f'results/{stage}/raw_sha256.json').items():
            path=Path(name) if name.startswith('results') else Path(f'results/{stage}_raw')/name
            assert sha(path)==h
    assert sha('data/formal_candidate_v05/samples.jsonl')=='cdd06cb25ea4a5c331b522de10f97e0d78db72d2500f7e447e1ae7f75a37821b'
    tests=read('results/formal_candidate_v05/test_report.json');assert tests['passed'] and all(sha(path)==h for path,h in tests['source_sha256'].items())
    assert not (ROOT/'configs/formal_v05/approval.json').exists() and not (ROOT/'results/formal_v05_raw/calls.sqlite3').exists()
    frozen=(ROOT/'data/benchmark_v1/freeze_manifest.json').exists();artifact_checks=0
    if frozen:
        f=read('data/benchmark_v1/freeze_manifest.json');assert s['gate_passed'] and f['frozen']
        for field in ('public_artifact_sha256','private_artifact_sha256','inference_source_hashes','scoring_source_hashes'):
            assert all(sha(path)==h for path,h in f[field].items());artifact_checks+=len(f[field])
        assert sha('docs/evaluation_protocol.md')==f['metric_definition_sha256'] and sha('docs/statistical_analysis_plan.md')==f['statistical_plan_sha256']
        original={r['sample_id']:r for r in rows('data/formal_candidate_v05/samples.jsonl')};released=rows('data/benchmark_v1/samples.jsonl')
        for r in released:
            before=original[r['sample_id']];assert r['generation_source_version']==before['dataset_version'] and r['dataset_version']=='payoff-benchmark-v1.0'
            assert {k:v for k,v in r.items() if k not in ('dataset_version','generation_source_version')}=={k:v for k,v in before.items() if k!='dataset_version'}
        selection={r['sample_id'] for r in rows('data/benchmark_v1/formal_selection.jsonl')};prior={r['sample_id'] for r in rows('configs/archive/formal_v05_pre_cross_model/samples.jsonl')}
        assert selection==prior and len(selection)==1049
        pairs=rows('data/benchmark_v1/contrast_pairs.jsonl');counts={i:sum(sum(sid in selection for sid in (r['left'],r['right']))==i for r in pairs) for i in (0,1,2)};assert counts=={0:16,1:0,2:284}
        with zipfile.ZipFile(ROOT/'data/private_gold/benchmark_v1/code_snapshot.zip') as z:
            mapping=read('data/private_gold/benchmark_v1/source_sha256.json')
            assert all(hashlib.sha256(z.read(path)).hexdigest()==h==sha(path) for path,h in mapping.items())
    key=load_env(ROOT/'.env').get('LLM_API_KEY','');scanned=0;hits=[]
    for folder in ('src','scripts','tests','configs','docs','results','data'):
        for path in (ROOT/folder).rglob('*'):
            if path.is_file() and path.suffix.lower() in ('.py','.md','.json','.jsonl','.csv','.txt','.toml','.yml','.yaml'):
                scanned+=1
                if key and key in path.read_text(encoding='utf-8',errors='replace'):hits.append(str(path.relative_to(ROOT)))
    assert not hits,'Credential exposure detected; no key printed'
    report=dict(real_development_responses=72,real_network_attempts=s['cost']['network_attempts'],manifest_payloads_match=True,all_monitor_fields_agree=True,historical_raw144_48_12_unchanged=True,current_raw72_verified=True,candidate_unchanged=True,formal_actual_calls=0,formal_authorized=False,old20_access_check_repeated=False,frozen=frozen,freeze_artifact_hashes_checked=artifact_checks,tests=tests['tests_run'],credential_exposure_files=hits,scanned_text_files=scanned)
    out=ROOT/'results/cross_model_v4';(out/'final_provenance_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest={str(path.relative_to(ROOT)).replace('\\','/'):sha(path.relative_to(ROOT)) for folder in ('src','scripts','tests','configs','docs') for path in (ROOT/folder).rglob('*') if path.is_file() and path.suffix.lower() in ('.py','.md','.json','.jsonl','.csv')}
    (out/'delivery_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
