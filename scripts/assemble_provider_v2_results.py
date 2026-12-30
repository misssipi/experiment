"""Offline assembly only; preserves provider identity, rejects mixed cohorts.

Does not score partial results or replace the frozen SAP. The six resulting
model/method groups can be passed to the unchanged v4 scorer separately.
"""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_provider_migration import preflight, outdir, rows, key, atomic, sha, folder

def main():
    p,_,requests,retained=preflight('formal');source=outdir('formal')/'predictions.jsonl'
    received=rows(source)if source.exists()else []
    combined=retained+received;expected=rows(folder('formal')/'cohort_requests.jsonl')
    if len({key(r)for r in combined})!=len(combined):raise ValueError('Duplicate provider cohort prediction')
    if not {key(r)for r in combined}<={key(r)for r in expected}:raise ValueError('Unknown/mixed provider response')
    if any(r['model']=='deepseek-v4.1-flash-1017'for r in combined):raise ValueError('Old DeepSeek responses cannot enter new primary groups')
    target=ROOT/'results/formal_v1_provider_v2';target.mkdir(exist_ok=True)
    complete={key(r)for r in combined}=={key(r)for r in expected}
    status=dict(complete=complete,expected=6294,received=len(combined),retained=138,new=len(received),
        plan_sha256=sha(folder('formal')/'plan.json'),formal_ranking_permitted=complete,
        old_qianwen_deepseek_included=False,scorer_and_SAP_unchanged=True)
    if not complete:
        atomic(target/'assembly_status.json',status)
        print(json.dumps(status,indent=2));return
    # Export only after both migrated formal receipts passed; all attempts stay raw.
    for batch in (1,2):
        receipt=json.loads((outdir('formal')/f'batch-{batch}-receipt.json').read_text(encoding='utf-8'))
        if not receipt['engineering_gate_passed']or receipt['plan_sha256']!=status['plan_sha256']:raise ValueError('Formal batch gate incomplete')
    text=''.join(json.dumps(r,ensure_ascii=False)+'\n'for r in combined)
    dest=target/'primary_predictions.jsonl'
    if dest.exists()and dest.read_text(encoding='utf-8')!=text:raise ValueError('Existing completed export differs; retain it and create another version')
    dest.write_text(text,encoding='utf-8');atomic(target/'assembly_status.json',status)
    print(json.dumps(status,indent=2))

if __name__=='__main__':main()
