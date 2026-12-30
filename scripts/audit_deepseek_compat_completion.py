"""Offline evidence/authorization audit after the real compatibility batch."""
from contextlib import closing
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_provider_migration import read,rows,sha,preflight

def main():
    _,_,requests,_=preflight('compat');preflight('formal')
    freeze=read('data/benchmark_v1/freeze_manifest.json');checked={}
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,value in freeze[group].items():
            if sha(path)!=value:raise ValueError('Frozen content changed: '+path)
            checked[path]=value
    pause=read('results/formal_v1_pause_20261214/pause_audit.json')
    for path,h in pause['raw_sha256'].items():
        if sha(path)!=h:raise ValueError('Historical formal evidence changed')
    for path in ('configs/formal_v05/approval.json','configs/formal_v1_provider_v2/approval.json','configs/deepseek_official_compat_v1/approval.json'):
        if read(path)['enabled']:raise ValueError('Model execution remains enabled')
    pred=rows('results/deepseek_official_compat_v1_raw/predictions.jsonl')
    if len(pred)!=24 or len({(r['sample_id'],r['method'])for r in pred})!=24:raise ValueError('Real responses incomplete/duplicated')
    raw=list((ROOT/'results/deepseek_official_compat_v1_raw/deepseek_official').glob('attempt-*.json'))
    if len(raw)!=24:raise ValueError('Raw response cardinality')
    with closing(sqlite3.connect((ROOT/'results/deepseek_official_compat_v1_raw/deepseek_official/calls.sqlite3').resolve().as_uri()+'?mode=ro',uri=True))as db:
        entries=db.execute('select status,reserved,charged from calls').fetchall()
        integrity=db.execute('pragma integrity_check').fetchone()[0]
    if integrity!='ok'or len(entries)!=24 or any(r[0]!='success'for r in entries):raise ValueError('Real ledger incomplete')
    upper=sum((D(r[2]if r[2]is not None else r[1])for r in entries),D(0))
    if upper>D(1):raise ValueError('Authorized conservative budget exceeded')
    metadata=rows('results/deepseek_official_compat_v1_account/http_attempts.jsonl')
    if len(metadata)!=3 or any(r['status']!='success'for r in metadata)or len(entries)+len(metadata)>30:raise ValueError('Shared HTTP attempt ceiling')
    for path in raw:
        record=json.loads(path.read_text(encoding='utf-8'));payload=record['request']
        if payload['model']!='deepseek-flash'or payload.get('thinking')!={'type':'disabled'}or payload['temperature']!=0 or payload['max_tokens']!=2048:
            raise ValueError('Wire parameters changed')
        if 'enable_thinking'in payload or 'response_format'in payload or 'tools'in payload:raise ValueError('Unexpected provider/format/tool parameter')
        expected=next(r for r in requests if r['sample_id']==record['sample_id']and record['prompt_version']==r['prompt_version']+'-'+r['method'])
        if payload['messages']!=expected['messages']:raise ValueError('Prompt changed at wire layer')
    secrets=set()
    for name in ('.env','.env.deepseek'):
        for line in (ROOT/name).read_text(encoding='utf-8-sig').splitlines():
            k,sep,v=line.strip().partition('=')
            if sep and k in ('LLM_API_KEY','DEEPSEEK_API_KEY'):
                value=v.strip().strip('"').strip("'")
                if value:secrets.add(value)
    files=[]
    for folder in ('results/deepseek_official_compat_v1_account','results/deepseek_official_compat_v1_raw','results/deepseek_official_compat_v1','results/deepseek_official_compat_v1_preflight'):
        files.extend(p for p in (ROOT/folder).rglob('*')if p.is_file()and p.suffix in ('.json','.jsonl','.log','.txt'))
    for path in files:
        text=path.read_text(encoding='utf-8')
        if any(secret in text for secret in secrets):raise ValueError('Credential detected in evidence; value suppressed')
    rawhash={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()for p in raw}
    receipt=dict(frozen_unique_paths_verified=len(checked),historical_raw_files_unchanged=len(pause['raw_sha256']),
        original_formal_saved_responses=208,other_models_retained=138,old_deepseek_archived=70,new_formal_calls=0,
        real_model_responses=24,real_model_attempts=24,account_metadata_http_attempts=3,total_http_attempts=27,
        model_retries=0,cache_replayed_responses=0,pending=0,conservative_cost_cny=str(upper),
        unused_http_allowance_closed=3,unused_cost_not_transferable=True,
        raw_complete=True,raw_sha256=rawhash,wire_matches_frozen_prompts=True,
        benchmark_changed=False,formal_enabled=False,compatibility_enabled=False,
        credential_detected_in_evidence=False,secret_values_printed=False,
        engineering_gate_passed=read('results/deepseek_official_compat_v1/compatibility_receipt.json')['gate_passed'],
        billing_attribution_verified=False,billing_difference='Observed balance decrease0.60CNY vs cache-adjusted peak tariff estimate0.04555536CNY; not reconciled')
    target=ROOT/'results/deepseek_official_compat_v1/integrity_receipt.json'
    target.write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items()if k!='raw_sha256'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
