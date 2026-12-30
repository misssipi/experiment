"""Persistent supervisor for the authorized two-provider operation version."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/formal_provider_v2_parallel'

def main(execute=False,policy=None):
    if not execute:
        path=OUT/'status.json';print(path.read_text(encoding='utf-8')if path.exists()else '{"status":"not_started"}');return
    OUT.mkdir(exist_ok=True)
    import msvcrt
    with (OUT/'supervisor.lock').open('a+b')as lock:
        lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('Parallel supervisor already active')
        job=dict(supervisor_pid=os.getpid(),started_epoch=time.time(),authorized_run=True)
        (OUT/'supervisor.json').write_text(json.dumps(job,indent=2),encoding='utf-8')
        with (OUT/'runner.stdout.log').open('a',encoding='utf-8')as stdout,(OUT/'runner.stderr.log').open('a',encoding='utf-8')as stderr:
            extra=['--policy',policy]if policy else []
            child=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/run_parallel_formal.py'),'--execute',*extra],cwd=ROOT,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            job.update(runner_pid=child.pid);(OUT/'supervisor.json').write_text(json.dumps(job,indent=2),encoding='utf-8')
            code=child.wait()
        job.update(runner_exit_code=code,runner_ended_epoch=time.time())
        with (OUT/'offline.log').open('a',encoding='utf-8')as stream:
            result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/finalize_parallel_formal.py'),*extra],cwd=ROOT,stdout=stream,stderr=stream,creationflags=subprocess.CREATE_NO_WINDOW)
        job.update(postprocess_exit_code=result.returncode,ended_epoch=time.time());(OUT/'supervisor.json').write_text(json.dumps(job,indent=2),encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',action='store_true');parser.add_argument('--policy');args=parser.parse_args();main(args.run,args.policy)
