"""Independent public-only engineering gate; never reads accuracy or Gold."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.parallel_formal_ledger import Ledger
from src.task_answer_protocol import inspect_response
from scripts.run_provider_migration import preflight

def main(batch,policy_path=None):
    p,samples,requests,_=preflight('formal')
    policy=json.loads((ROOT/(policy_path or 'configs/formal_v1_provider_v2/parallel_overlay.json')).read_text(encoding='utf-8'))
    for i,r in enumerate(requests):r.update(index=i,request_id=hashlib.sha256(json.dumps([policy['base_plan_sha256'],r],sort_keys=True).encode()).hexdigest())
    out=ROOT/'results/formal_provider_v2_parallel';ledger=Ledger(out/'calls.sqlite3',policy,requests)
    records=ledger.records();lookup={r['request_id']:r for r in records};selected=requests[:120]if batch==1 else requests[120:]
    expected={r['request_id']for r in selected};received=expected&set(lookup);agreement=True;missing_raw=[]
    for ident in received:
        row=lookup[ident];checked=inspect_response(samples[row['sample_id']],row['response_text'])
        agreement &= {k:v for k,v in checked.items()if k!='answer'}==row['monitor']
        if not (ROOT/row['source_raw_path']).exists():missing_raw.append(ident)
    report=ledger.report();complete=received==expected
    receipt=dict(batch=batch,expected=len(expected),received=len(received),complete=complete,
        engineering_gate_passed=complete and agreement and not missing_raw and not report['pending']and not report['stops'],
        online_offline_agreement=bool(agreement),raw_missing=missing_raw,pending=report['pending'],stops=report['stops'],
        provider_costs=report['providers'],semantic_accuracy_used=False,base_plan_sha256=policy['base_plan_sha256'])
    (out/f'batch-{batch}-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
    if not receipt['engineering_gate_passed']:raise SystemExit(1)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--batch',type=int,choices=[1,2],required=True);parser.add_argument('--policy');args=parser.parse_args();main(args.batch,args.policy)
