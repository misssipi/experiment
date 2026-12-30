"""Durable local worker supervision; no retries or old queues; human control gate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import enhancement_phase1_runtime as runtime
OUT=runtime.OUT
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',action='store_true');a=ap.parse_args()
    if not a.run:
      p=OUT/'execution_progress.json';print(json.dumps(read(p) if p.exists() else {'status':'not_started'},ensure_ascii=False));return
    assert read(OUT/'execution_authorization.json')['main_supplemental_enabled']
    blob=ROOT/'.local-models/enhancement_qwen17/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6'
    model_hash=hashlib.sha256()
    with blob.open('rb') as source:
      for chunk in iter(lambda:source.read(8*1024*1024),b''):model_hash.update(chunk)
    assert model_hash.hexdigest()==blob.name.removeprefix('sha256-'),'Model weight drift'
    with (OUT/'supervisor.lock').open('x') as f:f.write(str(os.getpid()))
    save('supervisor_receipt.json',{'pid':os.getpid(),'started_unix':time.time(),'paid_calls':0,'runtime':'0.40.22','scope':'760 immediately; 64 only after independent human review'})
    try:
      runtime.start()
      for _ in range(60):
        try:
          if runtime.request(11435,'/api/version')['version']=='0.40.22':break
        except Exception:pass
        time.sleep(1)
      else:raise RuntimeError('Pinned service startup failed')
      runtime.stop(True)
      for scope in ('main_supplemental','accounting'):
        if scope=='accounting':
          import run_enhancement_phase1_authorized as worker
          if not worker.review_approved(read(OUT/'execution_authorization.json'),read(OUT/'jobs.json')):
            save('accounting_gate_notice.json',{'status':'awaiting_independent_human_review','pending_calls':64,'main_supplemental_completed':True,'not_independently_validated':True});break
        if not (OUT/(scope+'_completion.json')).exists():
          with (OUT/'formal_worker_stdout.log').open('ab') as stdout,(OUT/'formal_worker_stderr.log').open('ab') as stderr:
            p=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/run_enhancement_phase1_authorized.py'),'--scope',scope],cwd=ROOT,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            save('active_worker.json',{'pid':p.pid,'scope':scope});result=p.wait()
          if result:raise RuntimeError(f'Worker stopped ({result}); inspect execution_stop_notice.json; no retry')
      # The scorer is another process after inference has exited; it is never imported by worker.
      analyzer=ROOT/'scripts/report_enhancement_phase1_authorized.py'
      if analyzer.exists():
        with (OUT/'postprocess_stdout.log').open('ab') as stdout,(OUT/'postprocess_stderr.log').open('ab') as stderr:
          result=subprocess.run([sys.executable,'-X','utf8',str(analyzer)],cwd=ROOT,stdout=stdout,stderr=stderr)
          if result.returncode:raise RuntimeError('Offline postprocessing failed; saved raw unchanged')
      save('supervisor_terminal.json',{'status':'collection_complete' if (OUT/'formal_completion.json').exists() else '760_complete_control_review_pending','ended_unix':time.time(),'auto_next_phase':False})
    except Exception as exc:
      save('supervisor_stop.json',{'status':'stopped','reason':str(exc),'timestamp_unix':time.time(),'no_retry':True});raise
    finally:
      try:runtime.request(11435,'/api/generate',{'model':'qwen3:1.7b','keep_alive':0},timeout=20)
      except Exception:pass
      try:runtime.stop()
      except Exception:pass
      (OUT/'supervisor.lock').unlink(missing_ok=True)
if __name__=='__main__':main()
