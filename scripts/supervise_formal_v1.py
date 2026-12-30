"""Operational wrapper around IMMUTABLE v1 runner; never changes its gates.

Owns a Windows file lock, resumes by the frozen cache, and advances batch2 only
after the frozen batch1 receipt passes. No Gold or semantic scoring is read.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];JOB=ROOT/'results/formal_v1_job';RAW=ROOT/'results/formal_v05_raw'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def stamp():return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
def write_state(**values):
    JOB.mkdir(exist_ok=True);temp=JOB/'status.tmp';temp.write_text(json.dumps(dict(timestamp=stamp(),pid=os.getpid(),**values),ensure_ascii=False,indent=2),encoding='utf-8');temp.replace(JOB/'status.json')
def verify():
    freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
    for field in ('public_artifact_sha256','private_artifact_sha256','inference_source_hashes','scoring_source_hashes'):
        for path,h in freeze[field].items():
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=h:raise ValueError('Frozen artifact differs: '+path)
    if not (ROOT/'configs/formal_v05/approval.json').exists():raise ValueError('Approval file absent')
    return freeze
def monitor_agreement():
    # Only public input and predicted output: no standard answers.
    sys.path.insert(0,str(ROOT));from src.task_answer_protocol import inspect_response
    samples={r['sample_id']:r for r in [json.loads(x) for x in (ROOT/'configs/formal_v05/samples.jsonl').read_text(encoding='utf-8').splitlines()]}
    predictions=[json.loads(x) for x in (RAW/'predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    keys=set()
    for r in predictions:
        key=(r['sample_id'],r['model'],r['method'])
        if key in keys:raise ValueError('Duplicate response key')
        keys.add(key)
        expected={k:v for k,v in inspect_response(samples[r['sample_id']],r['response_text']).items() if k!='answer'}
        if expected!=r['monitor']:raise ValueError('Online/offline monitor mismatch')
    return len(predictions)
def run():
    JOB.mkdir(exist_ok=True)
    lock=open(JOB/'run.lock','a+b');lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
    if os.name=='nt':
        import msvcrt
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('Another supervisor owns the execution lock')
    verify();write_state(status='running',batch=1,authorization='6294/6924/CNY145')
    for batch in (1,2):
        path=RAW/f'batch-{batch}-receipt.json'
        if path.exists():
            receipt=read(path)
            if receipt['complete'] and receipt['engineering_gate_passed']:continue
            write_state(status='stopped_by_frozen_gate',batch=batch,receipt=receipt,restart='No blind replay after an engineering stop');return
        write_state(status='running',batch=batch,authorization='6294/6924/CNY145')
        with (JOB/f'batch-{batch}.stdout.log').open('a',encoding='utf-8') as out,(JOB/f'batch-{batch}.stderr.log').open('a',encoding='utf-8') as err:
            process=subprocess.Popen([sys.executable,'-X','utf8','scripts/run_formal_experiment.py','--execute','--batch',str(batch)],cwd=ROOT,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            code=process.wait()
        if not path.exists():write_state(status='runner_exited_without_receipt',batch=batch,exit_code=code);return
        receipt=read(path)
        received=monitor_agreement()
        if code or not receipt['complete'] or not receipt['engineering_gate_passed']:
            write_state(status='stopped_by_frozen_gate',batch=batch,exit_code=code,receipt=receipt,total_received=received,all_monitor_fields_agree=True);return
        write_state(status='batch_passed',batch=batch,receipt=receipt,total_received=received,all_monitor_fields_agree=True)
    write_state(status='all_model_calls_completed',total_received=monitor_agreement(),formal_task4_complete=False,reason='Offline statistics and error analysis still required')
def status():
    obj=read(JOB/'status.json') if (JOB/'status.json').exists() else dict(status='not_started')
    if (RAW/'cost_report.json').exists():
        cost=read(RAW/'cost_report.json');obj.update(network_attempts=cost['network_attempts'],successful_responses=cost['successful_responses'],conservative_cost_cny=cost['upper_estimated_cost_cny'])
    if (RAW/'predictions.jsonl').exists():obj['saved_predictions']=sum(1 for line in (RAW/'predictions.jsonl').read_text(encoding='utf-8').splitlines() if line.strip())
    print(json.dumps(obj,ensure_ascii=False,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--run',action='store_true');args=a.parse_args();run() if args.run else status()
