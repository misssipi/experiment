"""108 sealed local requests; no Gold, reference imports, or retries."""
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import inspect_response
OUT=ROOT/'results/fewshot_pilot_v21'
def stamp():return datetime.now(timezone.utc).isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def atomic(p,d):
    tmp=p.with_name(p.name+'.'+str(threading.get_ident())+'.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');tmp.replace(p)
def call(path,data=None,timeout=3600):
    assert path in ('/api/version','/api/tags','/api/chat')
    req=urllib.request.Request('http://127.0.0.1:11435'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}));return json.load(op.open(req,timeout=timeout))
def guard():
    def audit(event,args):
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            p=str(args[0]).replace('\\','/').lower()
            if any(k in p for k in ('private_gold','offline_reference','new_development_reference','fewshot_example_bank','phase1_v04_templates','build_formal_candidate','.env')):raise PermissionError('Inference reference/secret access blocked')
        if event=='socket.connect' and args[1]!=('127.0.0.1',11435):raise PermissionError('Only pinned localhost transport allowed')
    sys.addaudithook(audit)
def main():
    guard();auth=read(OUT/'execution_authorization.json');assert auth['enabled'] and auth['max_model_calls']==108
    seal=read(OUT/'final_freeze_manifest.json')
    def check():
        for p,h in seal['worker_guard_hashes'].items():assert sha(ROOT/p)==h,'Worker/input drift: '+p
        assert read(OUT/'execution_authorization.json')['enabled']
    check();config=read(OUT/'execution_config.json');jobs=[json.loads(l) for l in (OUT/'jobs_frozen.jsonl').read_text(encoding='utf8').splitlines()]
    public={s['sample_id']:s for s in map(json.loads,(OUT/'public_targets.jsonl').read_text(encoding='utf8').splitlines())}
    assert len(jobs)==108 and len(public)==36 and len({j['job_id'] for j in jobs})==108
    assert call('/api/version')['version']=='0.40.22'
    assert next(m for m in call('/api/tags')['models'] if m['name']=='qwen3:1.7b')['digest']==config['model_digest']
    dest=OUT/'raw';dest.mkdir(exist_ok=True);prior=[]
    for p in dest.glob('*.json'):
        r=read(p);assert r['status']=='received','Unresolved attempt; never replay';prior.append(r)
    assert len(prior)<=108
    state={'status':'running','worker_pid':os.getpid(),'started_at':stamp(),'received':len(prior),'target':108,'current_job':None,'paid_API':0,'answer_retries':0,'thinking_tokens':None}
    lock=threading.RLock();end=threading.Event();durations=[r['wall_seconds'] for r in prior]
    def progress():
        with lock:
            mean=sum(durations)/len(durations) if durations else 90
            atomic(OUT/'execution_progress.json',dict(state,updated_at=stamp(),estimated_remaining_seconds=(108-state['received'])*mean,estimate_caveat='descriptive completed-cell mean; task/method mix and few-shot decode length uncertain'))
    def heartbeat():
        while not end.wait(30):progress()
    with (OUT/'worker.lock').open('x') as f:f.write(str(os.getpid()))
    t=threading.Thread(target=heartbeat,daemon=True);t.start();progress()
    try:
        for i,j in enumerate(jobs):
            path=dest/(j['job_id']+'.json')
            if path.exists():assert read(path)['payload_sha256']==j['payload_sha256'];continue
            assert not (OUT/'pause.requested').exists(),'User pause at boundary';check()
            p=j['payload'];assert p['model']=='qwen3:1.7b' and p['think'] is True and p['options']==config['options'];assert digest(p)==j['payload_sha256']
            assert len(p['messages'])==(2 if j['method']=='P0' else 3)
            assert set(json.loads(p['messages'][-1]['content']))=={'natural_language_rules','participants','game_state','question','answer_format','public_constraints'}
            assert j['rendered_input_tokens']+8192+256<=16384
            with lock:state.update(current_job=j['job_id'],current_started_at=stamp())
            record={**j,'status':'pending','attempt':1,'started_at':stamp(),'model_digest':config['model_digest'],'freeze_manifest_sha256':sha(OUT/'final_freeze_manifest.json'),'thinking_tokens':None,'paid_API':0}
            atomic(path,record);progress();started=time.perf_counter()
            try:
                response=call('/api/chat',p);assert response.get('done') is True
                record.update(status='received',response=response)
                record['online_protocol']={k:v for k,v in inspect_response(public[j['sample_id']],response.get('message',{}).get('content','')).items() if k!='answer'}
            except Exception as e:record.update(status='infrastructure_error',error_type=type(e).__name__,error_detail=str(e))
            finally:record.update(wall_seconds=time.perf_counter()-started,ended_at=stamp());atomic(path,record)
            with lock:
                state['current_job']=None
                if record['status']=='received':state['received']+=1;durations.append(record['wall_seconds'])
            progress();print(json.dumps({'index':i+1,'received':state['received'],'job':j['job_id'],'status':record['status'],'seconds':record['wall_seconds']}),flush=True)
            if record['status']!='received':raise RuntimeError('Infrastructure failure; no automatic replay')
        state['status']='collection_complete';progress();atomic(OUT/'collection_complete.json',{'received':108,'model_calls':108,'retries':0,'completed_at':stamp(),'worker_generation_finished':True})
    except Exception as e:
        state.update(status='stopped',reason=str(e));progress();atomic(OUT/'stop_notice.json',dict(state));raise
    finally:end.set();t.join();(OUT/'worker.lock').unlink(missing_ok=True)
if __name__=='__main__':main()
