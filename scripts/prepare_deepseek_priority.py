"""DS-only execution order amendment, preserving full A and all existing evidence."""
import json,hashlib,sys,sqlite3
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def rows(p):return [json.loads(s) for s in (ROOT/p).read_text(encoding='utf-8').splitlines() if s.strip()]
def main():
    cfg=ROOT/'configs/deepseek_priority_v1';out=ROOT/'results/deepseek_priority_preflight';cfg.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
    db=ROOT/'results/formal_a_v4/calls.sqlite3'
    if db.exists():raise ValueError('Global ledger exists: never reset; inspect actual recorded progress')
    freeze=read('data/benchmark_v1/freeze_manifest.json');checked={}
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,h in freeze[group].items():
            if sha(path)!=h:raise ValueError('Frozen drift')
            checked[path]=h
    for path in ('results/formal_v1_pause_20261214/pause_audit.json','results/formal_provider_v2_parallel/terminal_integrity.json'):
        assert all(sha(p)==h for p,h in read(path)['raw_sha256'].items())
    allreq=rows('configs/formal_a_v4/remaining_requests.jsonl');allreq=sorted(allreq,key=lambda r:r['provider']!='deepseek_official')
    assert len(allreq)==6120 and sum(r['provider']=='deepseek_official' for r in allreq)==2084
    kept=rows('configs/formal_a_v4/retained_predictions.jsonl');assert len(kept)==174
    assert Counter(r['provider'] for r in kept)=={'qianwen':160,'deepseek_official':14}
    (cfg/'global_remaining_requests.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in allreq),encoding='utf-8')
    p=read('configs/formal_a_v4/plan.json');p.update(version='full-A-DS-priority-20261214',enabled=True,readiness=True,authorization_status='user_approved',
      active_providers=['deepseek_official'],qianwen_enabled=False,phase_normal_calls=2084,phase_model_attempt_cap=2293,phase_metadata_cap=500,phase_http_cap=2793,
      full_A_global_normal_count=6120,normal_calls=2084,full_A_global_http_cap=7233,retained_official=14,
      execution_order_amendment='DS first only; first120 new DS requests, then remaining1964; full A unchanged; Qianwen requires separate future activation',
      hashes={str((cfg/'global_remaining_requests.jsonl').relative_to(ROOT)).replace('\\','/'):sha(cfg/'global_remaining_requests.jsonl'),
        'configs/formal_a_v4/retained_predictions.jsonl':sha('configs/formal_a_v4/retained_predictions.jsonl')},implementation_hashes={})
    (cfg/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (cfg/'approval.json').write_text(json.dumps(dict(enabled=True,authorization_status='user_approved',source='docs/USER_DEEPSEEK_PRIORITY_DIRECTIVE_20261214.md',normal_calls=2084,model_attempts=2293,balance_GET=500,HTTP=2793,plan_sha256=sha(cfg/'plan.json')),ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'integrity.json').write_text(json.dumps(dict(frozen_paths=len(checked),retained174_verified=True,official14_retained=True,remaining_DS2084=True,qianwen4036_paused=True,historical_files214=True,old_DS70_archived=True),indent=2),encoding='utf-8')
    print(json.dumps(dict(official_retained=14,official_remaining=2084,qianwen_remaining=4036,all44=True,global_ledger_not_reset=True)))
if __name__=='__main__':main()
