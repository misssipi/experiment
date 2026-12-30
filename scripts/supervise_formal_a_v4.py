"""Persistent full-A supervisor: independent funding pauses; no repeated approval."""
import argparse,json,time,subprocess,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/formal_a_v4'
def main(run=False):
    if not run:
        p=OUT/'status.json';print(p.read_text(encoding='utf-8') if p.exists() else '{"status":"not_started"}');return
    OUT.mkdir(parents=True,exist_ok=True)
    import msvcrt
    with (OUT/'supervisor.lock').open('a+b') as lock:
        lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('A supervisor already active')
        while True:
            funding=OUT/'funding/qianwen_observation.json';before=funding.read_bytes() if funding.exists() else None
            with (OUT/'runner.stdout.log').open('a',encoding='utf-8') as stdout,(OUT/'runner.stderr.log').open('a',encoding='utf-8') as stderr:
                result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/run_formal_a_v4.py'),'--execute'],cwd=ROOT,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            from scripts.finalize_formal_a_v4 import main as finalize
            if finalize():return
            status=OUT/'status.json'
            if result.returncode or not status.exists():return
            state=json.loads(status.read_text(encoding='utf-8'));stops=state.get('stops',[])
            if not stops or any(s['scope']!='qianwen' or not s['reason'].startswith('funding_') for s in stops):return
            # Wait for new balance evidence, never auto recharge or clear engineering stops.
            while not (OUT/'pause.requested').exists():
                now=funding.read_bytes() if funding.exists() else None
                if now!=before:break
                time.sleep(5)
            if (OUT/'pause.requested').exists():return
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',action='store_true');main(p.parse_args().run)
