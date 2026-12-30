"""Only48 latest-authorized POSTs, then stop; no Gold, retry or replay."""
import os,sys,json,time,threading,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.anchor_execution_common import OUT,METHODS,SEEDS,read,jl,sha,digest,save,atomic,stamp,update_progress
from src.answer_protocol import inspect_response
PORT=11435
def guard():
    def hook(event,args):
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            name=str(args[0]).replace('\\','/').lower()
            if any(x in name for x in ('private_gold','offline_reference','reference.json','scored_rows','semantic_notes','full72_evidence','full96_error_evidence','expanded_example_bank','new_t3_examples','new_example_verification','build_formal_candidate','phase1_v04_templates','.env')):
                raise PermissionError('Reference, prior outcomes, secret or generator forbidden to worker')
        if event=='socket.connect' and args[1]!=('127.0.0.1',PORT):raise PermissionError('Pinned localhost transport only')
    sys.addaudithook(hook)
def call(path,data=None):
    assert path in ('/api/version','/api/tags','/api/chat')
    req=urllib.request.Request(f'http://127.0.0.1:{PORT}'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=3600))
def main():
    guard();auth=read(OUT/'execution_authorization.json');assert auth['enabled'] and auth['max_model_calls']==48
    cap=auth['max_model_calls']
    config=read(OUT/'execution_config.json');seal=read(OUT/'execution_seal.json')
    def check():
        assert read(OUT/'execution_authorization.json')['enabled']
        assert all(sha(ROOT/p)==h for p,h in seal['worker_guard_hashes'].items())
    check();jobs=jl(OUT/'active_jobs_frozen.jsonl');public={s['sample_id']:s for s in jl(OUT/'public_targets.jsonl')}
    tokens={r['job_id']:r['input_tokens'] for r in jl(OUT/'input_token_measurements.jsonl')}
    assert len(jobs)==cap and len(public)==24 and len({j['job_id'] for j in jobs})==cap
    assert {j['method'] for j in jobs}==set(METHODS) and {j['seed'] for j in jobs}=={20261216}
    assert all(j['repetition']==1 for j in jobs)
    assert call('/api/version')['version']=='0.40.22'
    assert next(m['digest'] for m in call('/api/tags')['models'] if m['name']=='qwen3:1.7b')==config['model_digest']
    dest=OUT/'raw';dest.mkdir(exist_ok=True);assert not list(dest.glob('*.json')),'Existing attempts: never replay'
    state=dict(status='running',received=0,target=cap,planned_total=192,remaining_frozen_after_batch=144,worker_pid=os.getpid(),started_at=stamp(),current_job=None,model_attempts=0,
               received_by_method={m:0 for m in METHODS},retries=0,paid_API=0,service_stopped=False)
    lock=threading.RLock();done=threading.Event();durations=[]
    def progress():
        with lock:
            avg=sum(durations)/len(durations) if durations else 90
            update_progress(**state,estimated_remaining_seconds=(cap-state['received'])*avg)
    def heartbeat():
        while not done.wait(30):
            try:progress()
            except Exception as e:save('heartbeat_notice.json',dict(error=str(e),at=stamp()))
    with (OUT/'worker.lock').open('x') as f:f.write(str(os.getpid()))
    thread=threading.Thread(target=heartbeat,daemon=True);thread.start();progress()
    try:
        for index,j in enumerate(jobs):
            assert index<cap and not (OUT/'pause.requested').exists(),'User pause at request boundary'
            check();p=j['payload'];assert digest(p)==j['payload_sha256']
            assert p['model']=='qwen3:1.7b' and p['think'] is True and len(p['messages'])==3
            assert p['options']==dict(config['options'],seed=j['seed']) and j['seed'] in SEEDS
            assert tokens[j['job_id']]+8192+256<=16384
            path=dest/(j['job_id']+'.json');assert not path.exists()
            record=dict(j,status='pending',attempt=1,execution_ordinal=index+1,original_frozen_ordinal=j['ordinal'],started_at=stamp(),model_digest=config['model_digest'],execution_seal_sha256=sha(OUT/'execution_seal.json'),thinking_tokens=None)
            atomic(path,record)
            with lock:state.update(current_job=j['job_id'],current_started_at=stamp(),model_attempts=index+1,current_ordinal=index+1)
            progress();start=time.perf_counter()
            try:
                response=call('/api/chat',p);assert response.get('done') is True,'Incomplete response'
                record.update(status='received',response=response)
                try:record['online_protocol']={k:v for k,v in inspect_response(public[j['sample_id']],response.get('message',{}).get('content','')).items() if k!='answer'}
                except Exception as exc:record['online_protocol']=dict(protocol_valid=False,monitor_error=str(exc))
            except Exception as exc:record.update(status='infrastructure_error',error_type=type(exc).__name__,error_detail=str(exc))
            finally:record.update(wall_seconds=time.perf_counter()-start,ended_at=stamp());atomic(path,record)
            with lock:
                state['current_job']=None
                if record['status']=='received':state['received']+=1;state['received_by_method'][j['method']]+=1;durations.append(record['wall_seconds'])
            progress();print(json.dumps(dict(ordinal=index+1,received=state['received'],job=j['job_id'],status=record['status'],seconds=record['wall_seconds'])),flush=True)
            if record['status']!='received':raise RuntimeError('Infrastructure failure; no automatic retry/replay')
        state['status']='phase_collection_complete';progress();save('phase_collection_complete.json',dict(received=cap,model_calls=cap,retries=0,completed_at=stamp(),remaining_frozen=192-cap))
    except Exception as exc:
        state.update(status='stopped',reason=str(exc));progress();save('stop_notice.json',dict(state));raise
    finally:done.set();thread.join();(OUT/'worker.lock').unlink(missing_ok=True)
if __name__=='__main__':main()
