"""Offline finalization only after the paid worker exits; no model calls."""
import json
from pathlib import Path
import sys
import subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.parallel_formal_ledger import Ledger
from src.provider_cohort_merge import merge_cohort
from scripts.run_provider_migration import preflight
from scripts.run_parallel_formal import CFG,OUT

def main(policy_path=None):
    policy=json.loads((ROOT/policy_path if policy_path else CFG).read_text(encoding='utf-8'));_,_,requests,retained=preflight('formal')
    import hashlib
    for i,r in enumerate(requests):r.update(index=i,request_id=hashlib.sha256(json.dumps([policy['base_plan_sha256'],r],sort_keys=True).encode()).hexdigest())
    ledger=Ledger(OUT/'calls.sqlite3',policy,requests);report=ledger.report();new=ledger.records()
    expected=[json.loads(x)for x in (ROOT/'configs/formal_v1_provider_v2/cohort_requests.jsonl').read_text(encoding='utf-8').splitlines()]
    complete=len(new)==6156 and not report['pending']and not report['stops']
    merged=merge_cohort(expected,retained,new,require_complete=complete)
    (OUT/'primary_predictions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n'for r in merged),encoding='utf-8')
    info=dict(complete=complete,received=len(merged),new=len(new),retained=len(retained),expected=6294,
        old_deepseek_excluded=True,ledger=report,formal_task4_accepted=False,phase1_finished=False)
    (OUT/'completion_audit.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'closed.json').write_text(json.dumps(dict(complete=complete,scope='formal-provider-v2-parallel',no_unused_allowance_transfer=True)),encoding='utf-8')
    if complete:
        result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/analyze_parallel_formal.py')],cwd=ROOT)
        if result.returncode:raise SystemExit(result.returncode)
    else:
        title='# 正式实验未完成：预定工程或费用门停止\n\n'
        detail=f"新响应{len(new)}/6156，主实验已覆盖{len(merged)}/6294；其他138保留、旧DS70不进入新组。\n\n停止证据：{json.dumps(report['stops'],ensure_ascii=False)}。\n\n没有执行未完成数据的总体排名、确认性统计或任务4验收。未继续任何付费调用。详细账本与原始响应在results/formal_provider_v2_parallel。\n"
        for name in ('formal_experiment_execution_report.md','PHASE1_STATUS.md'):
            path=ROOT/'docs'/name;old=path.read_text(encoding='utf-8')if path.exists()else '';path.write_text(title+detail+'\n---\n\n'+old,encoding='utf-8')
    print(json.dumps(info,ensure_ascii=False,indent=2))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--policy');main(parser.parse_args().policy)
