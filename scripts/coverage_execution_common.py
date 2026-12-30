"""Execution helpers for the explicitly authorized 96-job coverage pilot."""
import hashlib,json,threading,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'results/coverage_fewshot_v1';OUT=PLAN/'execution96'
def stamp():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def atomic(p,d):
    temp=p.with_name(p.name+'.'+str(threading.get_ident())+'.'+str(time.time_ns())+'.tmp')
    temp.write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
    for i in range(10):
        try:temp.replace(p);return
        except PermissionError:
            if i==9:raise
            time.sleep(.05)
def save(n,d):atomic(OUT/n,d)

def verify_candidate():
    seal=read(PLAN/'freeze_manifest.json');addon=read(PLAN/'contrast_addendum_manifest.json')
    assert all(sha(ROOT/p)==h for p,h in seal['files'].items()),'Candidate drift'
    assert all(sha(ROOT/p)==h for p,h in addon['files'].items()),'Contrast supplement drift'
    assert sha(PLAN/'freeze_manifest.json')==addon['parent_freeze_sha256']
    assert sha(PLAN/'pilot_jobs_frozen_disabled.jsonl')==addon['jobs_sha256']
    return seal,addon

def require_analysis_complete_gate():
    assert read(OUT/'collection_complete.json')['received']==96
    assert read(OUT/'worker_exit.json')['exit_code']==0
    assert not (OUT/'worker.lock').exists()
    assert read(OUT/'runtime_shutdown.json')['stopped'] is True
    seal=read(OUT/'execution_seal.json')
    assert all(sha(ROOT/p)==h for p,h in seal['analysis_input_hashes'].items())
    jobs=jl(OUT/'jobs_frozen.jsonl');assert len(jobs)==96
    raw=list((OUT/'raw').glob('*.json'));assert len(raw)==96
    for j in jobs:
        r=read(OUT/'raw'/(j['job_id']+'.json'))
        assert r['status']=='received' and r['payload_sha256']==j['payload_sha256'] and r['payload']==j['payload']
    return jobs
