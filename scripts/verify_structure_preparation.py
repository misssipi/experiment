"""Read-only end-of-round artifact checks. No network or inference."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/structure_retrieval_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def main():
    seal=read(OUT/'freeze_manifest.json')
    assert not seal['enabled'] and not read(OUT/'experiment_config.json')['enabled']
    assert all(sha(ROOT/p)==h for p,h in seal['files'].items())
    before=read(OUT/'preservation_before.json')
    assert all(sha(ROOT/p)==h for p,h in before.items())
    jobs=[json.loads(x) for x in (OUT/'jobs_frozen_disabled.jsonl').read_text(encoding='utf8').splitlines()]
    assert len(jobs)==384 and len({x['job_id'] for x in jobs})==384
    print(json.dumps(dict(frozen_files=len(seal['files']),historical_files_unchanged=len(before),jobs=384,execution_enabled=False,model_calls_this_round=0,all_checks_pass=True)))
if __name__=='__main__':main()
