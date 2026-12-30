"""Persistent official-only phase and independent complete-only local analysis."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/deepseek_priority_v1'
def main(run=False):
    if not run:
        p=OUT/'status.json';print(p.read_text(encoding='utf-8') if p.exists() else '{"status":"not_started"}');return
    OUT.mkdir(parents=True,exist_ok=True)
    import msvcrt
    with (OUT/'supervisor.lock').open('a+b') as lock:
        lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('DS supervisor already active')
        job=dict(supervisor_pid=os.getpid(),started_epoch=time.time(),scope='DeepSeek_official_ONLY',qianwen_disabled=True)
        with (OUT/'runner.stdout.log').open('a',encoding='utf-8') as stdout,(OUT/'runner.stderr.log').open('a',encoding='utf-8') as stderr:
            child=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/run_deepseek_priority.py'),'--execute'],cwd=ROOT,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            job['runner_pid']=child.pid;(OUT/'supervisor.json').write_text(json.dumps(job,indent=2),encoding='utf-8');job['runner_exit_code']=child.wait()
        job['runner_ended_epoch']=time.time()
        with (OUT/'offline.log').open('a',encoding='utf-8') as stream:
            result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/analyze_deepseek_priority.py')],cwd=ROOT,stdout=stream,stderr=stream,creationflags=subprocess.CREATE_NO_WINDOW)
        job.update(offline_exit_code=result.returncode,ended_epoch=time.time());(OUT/'supervisor.json').write_text(json.dumps(job,indent=2),encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',action='store_true');main(p.parse_args().run)
