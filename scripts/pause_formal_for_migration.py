"""User-authorized Windows quiescent pause, preserving all paid evidence.

PIDs must first be verified by the caller. Never edits frozen runner/scorer/data.
If an in-flight request does not settle, its pending reservation stays unknown.
"""
import argparse
import ctypes
from ctypes import wintypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import time
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'results/formal_v05_raw';ARCH=ROOT/'results/formal_v1_pause_20261214'
def write(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def snapshot():
    with sqlite3.connect(RAW/'calls.sqlite3',timeout=1) as db:r=db.execute('select id,status,reserved,charged,cachekey,stamp from calls order by id').fetchall()
    pred=[json.loads(x) for x in (RAW/'predictions.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    return r,pred
def main(supervisor,runner,offline,wait_seconds=120):
    if os.name!='nt':raise SystemExit('Windows process API required')
    ARCH.mkdir(exist_ok=True)
    if (ARCH/'pause_audit.json').exists():raise SystemExit('Pause already recorded; do not overwrite')
    approval=ROOT/'configs/formal_v05/approval.json';original=approval.read_bytes();(ARCH/'approval_before_pause.json').write_bytes(original)
    a=json.loads(original);a.update(enabled=False,authorization_status='paused_by_user_for_provider_migration',pause_record=dict(date='2026-12-14',reason='User requested DeepSeek official provider migration; new calls unauthorized'))
    write(approval,a)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);nt=ctypes.WinDLL('ntdll')
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.TerminateProcess.argtypes=[wintypes.HANDLE,wintypes.UINT];kernel.TerminateProcess.restype=wintypes.BOOL
    kernel.CloseHandle.argtypes=[wintypes.HANDLE];kernel.CloseHandle.restype=wintypes.BOOL
    nt.NtSuspendProcess.argtypes=[wintypes.HANDLE];nt.NtSuspendProcess.restype=ctypes.c_long
    nt.NtResumeProcess.argtypes=[wintypes.HANDLE];nt.NtResumeProcess.restype=ctypes.c_long
    handles={}
    for name,pid in [('supervisor',supervisor),('offline_postprocessor',offline),('paid_runner',runner)]:
        h=kernel.OpenProcess(0x0800|0x1000|0x0001,False,pid)
        if not h:
            if name=='paid_runner':raise ctypes.WinError(ctypes.get_last_error())
            continue
        handles[name]=h
        if name!='paid_runner':
            if not kernel.TerminateProcess(h,0):raise ctypes.WinError(ctypes.get_last_error())
    h=handles['paid_runner'];start=time.monotonic();quiescent=False
    while time.monotonic()-start<wait_seconds:
        r,pred=snapshot();pending=[x for x in r if x[1]=='pending'];success=sum(x[1]=='success' for x in r)
        if not pending and len(pred)==success:
            if nt.NtSuspendProcess(h)<0:raise RuntimeError('Could not suspend verified runner')
            rr,pp=snapshot()
            if not any(x[1]=='pending' for x in rr) and len(pp)==sum(x[1]=='success' for x in rr):quiescent=True;break
            nt.NtResumeProcess(h)
        time.sleep(.2)
    if not quiescent:
        if nt.NtSuspendProcess(h)<0:raise RuntimeError('Could not suspend verified runner')
    if not kernel.TerminateProcess(h,0):raise ctypes.WinError(ctypes.get_last_error())
    for handle in handles.values():kernel.CloseHandle(handle)
    time.sleep(.3);r,pred=snapshot()
    # Consistent backup, never rewrite the actual ledger or statuses.
    with sqlite3.connect(RAW/'calls.sqlite3') as source,sqlite3.connect(ARCH/'calls_checkpoint.sqlite3') as dest:source.backup(dest)
    shutil.copytree(RAW,ARCH/'raw_snapshot',dirs_exist_ok=False)
    shutil.copytree(ROOT/'results/formal_v1_job',ARCH/'job_snapshot',dirs_exist_ok=False)
    status=dict(timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),status='paused_by_user_provider_migration',batch=2,previous_supervisor_pid=supervisor,previous_runner_pid=runner,new_api_calls_authorized=False,pause_audit='results/formal_v1_pause_20261214/pause_audit.json')
    write(ROOT/'results/formal_v1_job/status.json',status)
    hashes={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in RAW.iterdir() if p.is_file()}
    report=dict(**status,quiescent_pause=quiescent,wait_seconds=time.monotonic()-start,network_attempts=len(r),saved_predictions=len(pred),successful_ledger_rows=sum(x[1]=='success' for x in r),unresolved_pending_attempts=[dict(attempt_id=x[0],reservation=x[2],cachekey=x[4],timestamp=x[5]) for x in r if x[1]=='pending'],prediction_counts={model+'|'+method:sum(p['model']==model and p['method']==method for p in pred) for model,method in sorted({(p['model'],p['method']) for p in pred})},raw_sha256=hashes,ledger_statuses_preserved=True,original_results_not_deleted_or_overwritten=True)
    write(ARCH/'pause_audit.json',report);print(json.dumps({k:v for k,v in report.items() if k!='raw_sha256'},ensure_ascii=False,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--supervisor',type=int,required=True);a.add_argument('--runner',type=int,required=True);a.add_argument('--offline',type=int,required=True);args=a.parse_args();main(args.supervisor,args.runner,args.offline)
