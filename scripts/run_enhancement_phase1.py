"""Single local generation per sealed cell. Default only prints readiness.

Gold and generator imports are forbidden in this process. Formal stage requires
an independently recorded user approval in authorization.json. This script does
not start services, change authorization, retry answers, or run another model.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/enhancement_phase1_v1'

def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def atomic(p,d):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');tmp.replace(p)
def guard():
    def hook(event,args):
      if event=='open' and isinstance(args[0],(str,bytes,Path)):
        s=str(args[0]).replace('\\','/').lower()
        if any(x in s for x in ('private_gold','offline_reference','diagnostic_inputs','evaluation_gold','phase1_v04_templates','build_formal_candidate','.env')):
          raise PermissionError('Inference process cannot read reference/generator/secret files')
      if event=='socket.connect' and args[1]!=('127.0.0.1',11435):raise PermissionError('Only pinned local Ollama transport allowed')
    sys.addaudithook(hook)
def call(path,data=None,timeout=7200):
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}));req=urllib.request.Request('http://127.0.0.1:11435'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    return json.load(op.open(req,timeout=timeout))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['smoke','formal'],default='smoke');parser.add_argument('--run',action='store_true');args=parser.parse_args()
    auth=read(OUT/'authorization.json');seal=read(OUT/'preparation_seal.json')
    for p,h in seal['sha256'].items():
      # Offline gold is validated by preparation/scoring, never opened here.
      if 'offline_reference' not in p:assert sha(ROOT/p)==h,'Sealed code/input changed: '+p
    jobs=read(OUT/('smoke_jobs.json' if args.stage=='smoke' else 'jobs.json'))
    if not args.run:print(json.dumps({'stage':args.stage,'jobs':len(jobs),'enabled':auth['smoke_enabled'] if args.stage=='smoke' else auth['formal_enabled'],'action':'readiness only; no requests'}));return
    if args.stage=='formal':
      assert auth['formal_enabled'] is True and auth.get('user_confirmation_record'),'Formal experiment awaits user confirmation'
    else:assert auth['smoke_enabled'] is True and len(jobs)<=auth['smoke_max_calls']==8
    assert not auth['4b_enabled'] and not auth['paid_enabled'] and not auth['training_enabled']
    guard()
    assert call('/api/version')['version']=='0.40.22'
    config=read(OUT/'enhancement_phase1_prompt_config.json');tags=call('/api/tags')['models']
    assert next(r for r in tags if r['name']=='qwen3:1.7b')['digest']==config['model_digest']
    dest=OUT/'raw'/args.stage;dest.mkdir(parents=True,exist_ok=True)
    lock=OUT/'worker.lock'
    with lock.open('x',encoding='utf8') as f:f.write(str(__import__('os').getpid()))
    completed=False
    try:
      for i,j in enumerate(jobs):
        if (OUT/'pause.requested').exists():raise RuntimeError('Paused at request boundary')
        assert j['payload']['model']=='qwen3:1.7b' and j['payload']['think'] is True
        assert j['payload']['options']==config['options'];assert digest(j['payload'])==j['payload_sha256']
        p=dest/(j['job_id']+'.json')
        if p.exists():
          old=read(p);assert old['payload_sha256']==j['payload_sha256']
          if old['status']=='received':continue
          raise RuntimeError('Prior pending/failed attempt requires explicit infrastructure audit; never replay automatically')
        r={**j,'status':'pending','model_digest':config['model_digest'],'started_at':datetime.now(timezone.utc).isoformat(),'attempt':1,'thinking_tokens':None,'paid_api_calls':0}
        atomic(p,r);start=time.perf_counter()
        try:
          r['response']=call('/api/chat',j['payload']);r['status']='received'
          assert r['response'].get('done') is True
        except Exception as e:
          r.update(status='infrastructure_error',error=type(e).__name__,error_detail=str(e))
        finally:
          r['wall_seconds']=time.perf_counter()-start;r['ended_at']=datetime.now(timezone.utc).isoformat();atomic(p,r)
        print(json.dumps({'stage':args.stage,'index':i+1,'n':len(jobs),'job_id':j['job_id'],'status':r['status'],'seconds':r['wall_seconds']},ensure_ascii=False),flush=True)
        if r['status']!='received':raise RuntimeError('Infrastructure failure; stopped without retry')
      completed=True
      atomic(OUT/(args.stage+'_completion.json'),{'stage':args.stage,'received':len(jobs),'logical_cells':len(jobs),'model_attempts':len(jobs),'answer_retries':0,'completed_at':datetime.now(timezone.utc).isoformat(),'worker_generation_finished':True})
    finally:
      lock.unlink(missing_ok=True)
      if args.stage=='smoke' and completed:
        auth['smoke_enabled']=False;auth['smoke_closed_reason']='all 8 authorized cells completed; no unused budget transfer';atomic(OUT/'authorization.json',auth)

if __name__=='__main__':main()
