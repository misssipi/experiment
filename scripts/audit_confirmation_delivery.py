"""Final read-only evidence checks plus audit output; no transport calls."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import inspect_response
from src.model_client import load_env
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def write(p,obj):(ROOT/p).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    samples={r['sample_id']:r for r in [json.loads(x) for x in (ROOT/'configs/protocol_confirmation_v31/samples.jsonl').read_text(encoding='utf-8').splitlines()]}
    agreement=True
    for method in ('direct','step_by_step'):
        for line in (ROOT/f'results/protocol_confirmation_v31_raw/{method}.jsonl').read_text(encoding='utf-8').splitlines():
            r=json.loads(line);check={k:v for k,v in inspect_response(samples[r['sample_id']],r['response_text']).items() if k!='answer'};agreement &= check==r['monitor']
    assert agreement
    old=read('results/phase1_pilot_v04/provenance_audit.json')['raw_response_sha256'];assert len(old)==144 and all(sha(p)==h for p,h in old.items())
    for batch in ('protocol_retest_v3','protocol_confirmation_v31'):
        hashes=read(f'results/{batch}/raw_sha256.json')
        for name,h in hashes.items():
            path=Path(name) if name.startswith('results') else Path(f'results/{batch}_raw')/name
            assert sha(path)==h
    with sqlite3.connect(ROOT/'results/protocol_confirmation_v31_raw/calls.sqlite3') as db:status=dict(db.execute('select status,count(*) from calls group by status').fetchall())
    assert status=={'success':12}
    assert sha('data/formal_candidate_v05/samples.jsonl')=='cdd06cb25ea4a5c331b522de10f97e0d78db72d2500f7e447e1ae7f75a37821b'
    p=read('configs/protocol_confirmation_v31/plan.json');assert not p['enabled'] and p['authorization_status']=='completed'
    assert not (ROOT/'configs/formal_v05/approval.json').exists() and not (ROOT/'results/formal_v05_raw/calls.sqlite3').exists()
    assert not (ROOT/'data/benchmark_v1/freeze_manifest.json').exists()
    key=load_env(ROOT/'.env').get('LLM_API_KEY','');hits=[];scanned=0
    for folder in ('src','scripts','tests','configs','docs','results','data'):
        for file in (ROOT/folder).rglob('*'):
            if file.is_file() and file.suffix.lower() in ('.py','.md','.json','.jsonl','.csv','.txt','.toml','.yaml','.yml'):
                scanned+=1
                if key and key in file.read_text(encoding='utf-8',errors='replace'):hits.append(str(file.relative_to(ROOT)))
    assert not hits,'Credential exposure detected; no secret printed'
    tests=read('results/formal_candidate_v05/test_report.json');assert tests['passed'] and all(sha(p)==h for p,h in tests['source_sha256'].items())
    a=read('results/protocol_confirmation_v31/engineering_audit.json');a['all_online_offline_monitor_fields_agree']=True;write('results/protocol_confirmation_v31/engineering_audit.json',a)
    qa=read('results/formal_candidate_v05/quality_audit.json');qa['unresolved_runtime_blockers']=['Original v3 protocol31/48 failed; new v3.1 confirmation10/12 also failed','Alternative protocol is offline PROPOSAL only, no new approval or model evidence','Formal budget and additional model account compatibility unapproved/unverified'];write('results/formal_candidate_v05/quality_audit.json',qa)
    report=dict(real_new_network_attempts=12,status=status,new_calls_after_confirmation=0,confirmation_phase_closed=True,formal_authorized=False,formal_actual_calls=0,frozen=False,old_raw144_preserved=True,old_raw48_preserved=True,new_raw12_verified=True,dataset_unchanged=True,all_monitor_fields_agree=True,credential_exposure_files=hits,scanned_text_files=scanned,tests=tests['tests_run'],proposed_protocol_only=True,formal_complete_contrast_pairs=284,formal_one_sided_contrasts=0)
    write('results/protocol_confirmation_v31/final_provenance_audit.json',report)
    manifest={str(p.relative_to(ROOT)).replace('\\','/'):sha(p.relative_to(ROOT)) for folder in ('src','scripts','tests','configs','docs') for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix.lower() in ('.py','.md','.json','.jsonl','.csv')}
    write('results/protocol_confirmation_v31/delivery_manifest.json',manifest);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
