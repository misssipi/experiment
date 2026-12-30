"""Exactly 24 frozen local chat attempts. No scoring, Gold, retries or replays."""
import os,sys,json,time,threading,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.oracle4b_execution_common import OUT,read,jl,sha,digest,save,atomic,stamp,progress
from src.answer_protocol import inspect_response
from scripts.oracle4b_resources import sample as sample_resources
PORT=11435
def guard():
    def hook(event,args):
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            path=Path(args[0]).resolve(); name=path.as_posix().lower()
            if any(x in name for x in ('private_gold','offline_reference','oracle_verification','answer_boundary','reference_access','scored_rows','semantic_reviews','build_formal_candidate','phase1_v04_templates','phase1_oracle','.env')):
                raise PermissionError('Reference, Oracle proof, generator, history or secret access denied')
            if path.is_relative_to(ROOT/'results') or path.is_relative_to(ROOT/'data'):
                if not path.is_relative_to(OUT):
                    raise PermissionError('Worker cannot read historical/candidate data outside execution24')
        if event=='socket.connect' and args[1]!=('127.0.0.1',PORT):
            raise PermissionError('Only pinned localhost transport is authorized')
    sys.addaudithook(hook)

def call(path,data=None):
    assert path in ('/api/version','/api/tags','/api/chat')
    req=urllib.request.Request(f'http://127.0.0.1:{PORT}'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=3600))
def main():
    guard();auth=read(OUT/'execution_authorization.json');assert auth['enabled'] and auth['max_model_calls']==24
    config=read(OUT/'execution_config.json');seal=read(OUT/'execution_seal.json')
    def check():
        assert read(OUT/'execution_authorization.json')['enabled']
        assert all(sha(ROOT/p)==h for p,h in seal['worker_guard_hashes'].items())
    check();jobs=jl(OUT/'jobs_frozen.jsonl');public={s['sample_id']:s for s in jl(OUT/'public_targets.jsonl')};tokens={r['job_id']:r['input_tokens'] for r in jl(OUT/'input_token_measurements.jsonl')}
    assert len(jobs)==24 and len(public)==12 and len({j['job_id'] for j in jobs})==24
    assert set(j['method'] for j in jobs)=={'B0','O1'}
    assert call('/api/version')['version']=='0.40.22'
    assert next(m['digest'] for m in call('/api/tags')['models'] if m['name']=='qwen3:4b')==config['model_digest']
    dest=OUT/'raw';dest.mkdir(exist_ok=True);assert not list(dest.glob('*.json')),'Existing attempts: do not replay or redraw'
    state=dict(status='running',received=0,target=24,worker_pid=os.getpid(),started_at=stamp(),current_job=None,model_attempts=0,answer_retries=0,paid_API=0,received_by_method={m:0 for m in ('B0','O1')})
    lock=threading.RLock();done=threading.Event();durations=[]
    def heartbeat_progress():
        with lock:
            avg=sum(durations)/len(durations) if durations else 341
            progress(**dict(state,updated_at=stamp(),estimated_remaining_seconds=(24-state['received'])*avg,estimate_caveat='Completed-cell mean only; prompt lengths/task mixture and decode uncertain'))
    def heartbeat():
        while not done.wait(30):
            try:heartbeat_progress()
            except Exception as e:save('heartbeat_notice.json',dict(error=str(e),at=stamp()))
    with (OUT/'worker.lock').open('x') as f:f.write(str(os.getpid()))
    thread=threading.Thread(target=heartbeat,daemon=True);thread.start();heartbeat_progress()
    def resource_loop():
        receipt=OUT/'launch_receipt.json'
        if not receipt.exists():return
        service_pid=read(receipt)['service_pid']
        with (OUT/'resource_samples.jsonl').open('a',encoding='utf8') as stream:
            while not done.is_set():
                try:
                    observation=sample_resources(service_pid)
                    with lock:observation.update(at=stamp(),job_id=state.get('current_job'))
                    stream.write(json.dumps(observation,ensure_ascii=False)+'\n');stream.flush()
                except Exception as exc:save('resource_sampling_notice.json',dict(at=stamp(),error=str(exc),sampling_only=True))
                if done.wait(5):break
    resource_thread=threading.Thread(target=resource_loop,daemon=True);resource_thread.start()
    try:
        for index,j in enumerate(jobs):
            assert not (OUT/'pause.requested').exists(),'User pause at request boundary'
            check();p=j['payload'];assert digest(p)==j['payload_sha256']
            assert p['model']=='qwen3:4b' and p['think'] is True and p['options']==config['options']
            assert j['method'] in ('B0','O1') and p['options']['seed']==20261216
            assert len(p['messages'])==2
            user=p['messages'][-1]['content']; original=user.split('\n\n',1)[0]
            assert set(json.loads(original))=={'natural_language_rules','participants','game_state','question','answer_format','public_constraints'}
            if j['method']=='B0':assert user==original
            else:
                suffix=json.loads(user.rsplit('\n',1)[1])
                assert set(suffix)=={'base_'+who for who in public[j['sample_id']]['participants']}
            assert tokens[j['job_id']]+8192+256<=16384
            path=dest/(j['job_id']+'.json');assert not path.exists()
            record=dict(j,status='pending',attempt=1,execution_ordinal=index+1,started_at=stamp(),model_digest=config['model_digest'],execution_seal_sha256=sha(OUT/'execution_seal.json'),thinking_tokens=None)
            atomic(path,record)
            with lock:state.update(current_job=j['job_id'],current_started_at=stamp(),model_attempts=index+1)
            heartbeat_progress();start=time.perf_counter()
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
            heartbeat_progress();print(json.dumps(dict(index=index+1,received=state['received'],job=j['job_id'],status=record['status'],seconds=record['wall_seconds'])),flush=True)
            if record['status']!='received':raise RuntimeError('Infrastructure failure; no automatic retry/replay')
        state['status']='collection_complete';heartbeat_progress();save('collection_complete.json',dict(received=24,model_calls=24,retries=0,completed_at=stamp()))
    except Exception as exc:
        state.update(status='stopped',reason=str(exc));heartbeat_progress();save('stop_notice.json',dict(state));raise
    finally:
        done.set();thread.join();resource_thread.join();(OUT/'worker.lock').unlink(missing_ok=True)
if __name__=='__main__':main()
