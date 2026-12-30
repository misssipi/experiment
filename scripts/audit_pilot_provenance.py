"""Post-run provenance and credential non-disclosure checks. Never prints secrets."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.model_client import load_env
from src.phase1_protocol import PUBLIC_FIELDS

def main():
    raw=ROOT/'results/phase1_pilot_v04_raw';out=ROOT/'results/phase1_pilot_v04';out.mkdir(exist_ok=True)
    plan=json.loads((raw/'experiment_config.json').read_text(encoding='utf-8'))
    request_bytes=(ROOT/'configs/phase1_pilot_v04/requests.jsonl').read_bytes()
    assert hashlib.sha256(request_bytes).hexdigest()==plan['request_sha256']
    requests=[json.loads(x) for x in request_bytes.decode('utf-8').splitlines()]
    expected={(r['sample_id'],r['prompt_version']+'-'+r['method']):r for r in requests}
    attempts=sorted(raw.glob('attempt-*.json'));seen=set();max_in=max_out=0
    for path in attempts:
        r=json.loads(path.read_text(encoding='utf-8'));key=(r['sample_id'],r['prompt_version'])
        assert key in expected and key not in seen;seen.add(key)
        payload=r['request'];assert payload['messages']==expected[key]['messages']
        assert payload['model']==plan['model'] and payload['enable_thinking'] is False
        assert 'response_format' not in payload
        assert set(json.loads(payload['messages'][1]['content']))==set(PUBLIC_FIELDS)
        u=r['response']['usage'];max_in=max(max_in,u['prompt_tokens']);max_out=max(max_out,u['completion_tokens'])
    assert len(seen)==144
    with sqlite3.connect(raw/'calls.sqlite3') as db:
        states=db.execute('SELECT status,COUNT(*) FROM calls WHERE phase=? GROUP BY status',(plan['phase'],)).fetchall()
    assert sum(n for status,n in states)<=160
    old=json.loads((ROOT/'results/baseline_raw/ir_feasibility_index.json').read_text(encoding='utf-8'))
    assert all(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'] for r in old)
    # Secret stays in local memory; only a boolean is recorded, never a prefix/hash.
    secret=load_env(ROOT/'.env').get('LLM_API_KEY','');assert secret
    scan=[]
    for base in ('src','scripts','docs','configs','results'):
        scan.extend(p for p in (ROOT/base).rglob('*') if p.is_file() and p.suffix in ('.py','.md','.json','.jsonl','.csv','.txt','.bib'))
    assert all(secret not in p.read_text(encoding='utf-8-sig',errors='replace') for p in scan)
    artifacts={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in attempts}
    report=dict(real_unique_request_response_artifacts=len(seen),request_payloads_match_frozen_manifest=True,
                status_counts=dict(states),max_prompt_tokens=max_in,max_output_tokens=max_out,old_real_IR_responses_preserved=len(old),
                no_credential_in_scanned_artifacts=True,scanned_text_files=len(scan),
                primary_input_whitelist_verified=True,raw_response_sha256=artifacts,
                selected_samples_sha256=hashlib.sha256((ROOT/'configs/phase1_pilot_v04/samples.jsonl').read_bytes()).hexdigest(),
                note='No extra model requests. Raw payload equality verifies absence of Gold fields; secret value/prefix/hash never printed.')
    (out/'provenance_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='raw_response_sha256'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
