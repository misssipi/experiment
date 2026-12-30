"""Persistent OFFLINE postprocessor; never calls a model or changes a gate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1];JOB=ROOT/'results/formal_v1_job'
TERMINAL={'all_model_calls_completed','stopped_by_frozen_gate','runner_exited_without_receipt'}
def run(wait=False):
    JOB.mkdir(exist_ok=True);lock=open(JOB/'postprocess.lock','a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
    if os.name=='nt':
        import msvcrt
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('Offline postprocessor already active')
    while True:
        path=JOB/'status.json';status=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
        if status.get('status') in TERMINAL:break
        if not wait:print('Formal execution still running; no scoring used for continuation');return
        time.sleep(30)
    if not (ROOT/'results/formal_v05_raw/predictions.jsonl').exists():raise SystemExit('No model responses to analyze; inspect runner error log')
    complete=status['status']=='all_model_calls_completed'
    commands=[['scripts/analyze_formal_experiment.py']+([] if complete else ['--allow-partial']),['scripts/analyze_formal_v1_extended.py'],['scripts/supplement_formal_statistics.py'],['scripts/plot_formal_v1.py'],['scripts/write_formal_v1_reports.py'],['scripts/audit_formal_v1_execution.py']]
    outcomes=[]
    for command in commands:
        with (JOB/'offline_analysis.log').open('a',encoding='utf-8') as out:
            result=subprocess.run([sys.executable,'-X','utf8',*command],cwd=ROOT,stdout=out,stderr=out,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        outcomes.append(dict(command=command,exit_code=result.returncode))
        if result.returncode:break
    report=dict(complete_formal_execution=complete,offline_pipeline_success=all(x['exit_code']==0 for x in outcomes) and len(outcomes)==len(commands),steps=outcomes,no_additional_model_calls=True,source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for command in commands for p in command[:1]})
    (JOB/'postprocess_complete.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--wait',action='store_true');run(a.parse_args().wait)
