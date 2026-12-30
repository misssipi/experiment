"""Operational adapter for the approved 760 cells and human-gated 64 controls.

Original sealed runner, data, payloads and analysis functions stay byte-identical.
This inference process never reads Gold. No answer/transport retries.
"""
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
import run_enhancement_phase1 as frozen
from src.answer_protocol import inspect_response
OUT=frozen.OUT

def stamp():return datetime.now(timezone.utc).isoformat()
def review_approved(auth,jobs):
    p=OUT/'accounting_human_review_status.json'
    if not p.exists():return False
    review=frozen.read(p)
    ids=set(auth['accounting_original_ids'])
    return (review.get('reviewer_kind')=='human' and review.get('independent_of_generation') is True and bool(review.get('reviewer')) and
      bool(review.get('human_confirmation_record')) and review.get('packet_sha256')==auth['accounting_packet_sha256'] and
      ids<=set(review.get('approved_original_ids',[])) and not review.get('rejected_original_ids'))

def verify_seal():
    seal=frozen.read(OUT/'preparation_seal.json')
    for p,h in seal['sha256'].items():
      if 'offline_reference' not in p:assert frozen.sha(ROOT/p)==h,'Frozen input/code drift: '+p
    lock=frozen.read(OUT/'execution_adapter_lock.json')
    assert frozen.sha(Path(__file__))==lock['worker_sha256'],'Execution adapter drift'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--scope',choices=['main_supplemental','accounting'],required=True);a=ap.parse_args()
    auth=frozen.read(OUT/'execution_authorization.json');assert auth['main_supplemental_enabled'] is True and auth['user_confirmation_record']
    assert auth['max_formal_calls']==824 and not auth['paid_enabled'] and not auth['model_4b_enabled'] and not auth['training_enabled']
    alljobs=frozen.read(OUT/'jobs.json');assert len(alljobs)==824
    jobs=[j for j in alljobs if (j['stage']!='accounting' if a.scope=='main_supplemental' else j['stage']=='accounting')]
    assert len(jobs)==(760 if a.scope=='main_supplemental' else 64)
    if a.scope=='accounting':assert review_approved(auth,jobs),'Independent human review of all 16 controls pending'
    verify_seal();frozen.guard()
    config=frozen.read(OUT/'enhancement_phase1_prompt_config.json')
    assert config['extra_tokens']=={'B2':158,'M2':158} and config['think'] is True
    public={r['sample_id']:r for name in ('main','supplemental','accounting') for r in map(json.loads,(OUT/'public'/(name+'.jsonl')).read_text(encoding='utf8').splitlines())}
    dest=OUT/'raw/formal';dest.mkdir(parents=True,exist_ok=True)
    prior=[]
    for p in dest.glob('*.json'):
      r=frozen.read(p);assert r['status']=='received','Prior pending/failed attempt requires infrastructure audit; no automatic replay';prior.append(r)
    for j in jobs:
      p=dest/(j['job_id']+'.json')
      if p.exists():assert frozen.read(p)['payload_sha256']==j['payload_sha256']
    state={'status':'starting','scope':a.scope,'worker_pid':os.getpid(),'started_at':stamp(),'current_job':None,'pending_started_unix':None,'received':len(prior),'formal_target':824,'active_scope_target':len(jobs),'accounting_review':'approved' if review_approved(auth,alljobs) else 'pending','paid_calls':0,'answer_retries':0}
    durations=defaultdict(list);counts=Counter();metrics={'protocol_errors':0,'truncated':0,'input_tokens':0,'total_output_tokens':0,'thinking_tokens':None,'infrastructure_errors':0}
    def add(r):
      key=(r['method'],public[r['sample_id']]['task_type']);durations[key].append(r['wall_seconds']);counts[r['stage']]+=1
      resp=r['response'];m=inspect_response(public[r['sample_id']],resp.get('message',{}).get('content',''))
      metrics['protocol_errors']+=not m['protocol_valid'];metrics['truncated']+=resp.get('done_reason')=='length'
      metrics['input_tokens']+=resp.get('prompt_eval_count',0);metrics['total_output_tokens']+=resp.get('eval_count',0)
    for r in prior:add(r)
    gate=threading.RLock();stop=threading.Event()
    def progress():
      with gate:
        received_ids={p.stem for p in dest.glob('*.json') if p.stem!=state.get('current_job')}
        remaining=[j for j in jobs if j['job_id'] not in received_ids]
        estimate=sum(sum(durations[k])/len(durations[k]) if durations[k] else auth['prior_seconds_per_cell'] for j in remaining for k in [(j['method'],public[j['sample_id']]['task_type'])])
        snap=dict(state,updated_at=stamp(),completed_by_stage=dict(counts),metrics=dict(metrics),remaining_in_active_scope=len(remaining),remaining_formal=824-state['received'],
          pending_elapsed_seconds=time.time()-state['pending_started_unix'] if state['pending_started_unix'] else None,estimated_remaining_active_seconds=estimate,
          ETA_caveat='descriptive mean by method/task with prior fallback; not a confidence bound; 64 controls gated separately')
        frozen.atomic(OUT/'execution_progress.json',snap)
        (OUT/'execution_progress.md').write_text('# enhancement_phase1_v1 progress\n\n'+f"Status: {snap['status']}\n\nReceived: {snap['received']}/824; active scope: {a.scope}; remaining active: {snap['remaining_in_active_scope']}.\n\nEstimated active hours: {estimate/3600:.2f}; human accounting review: {snap['accounting_review']}.\n\nUpdated: {snap['updated_at']}\n\nNo intermediate Gold scoring or method selection.\n",encoding='utf8')
    def heartbeat():
      while not stop.wait(30):progress()
    with (OUT/'worker.lock').open('x',encoding='utf8') as f:f.write(str(os.getpid()))
    t=threading.Thread(target=heartbeat,daemon=True);t.start()
    try:
      for i,j in enumerate(jobs):
        p=dest/(j['job_id']+'.json')
        if p.exists():continue
        if (OUT/'pause.requested').exists():raise RuntimeError('Paused at request boundary')
        verify_seal()
        if a.scope=='accounting':assert review_approved(frozen.read(OUT/'execution_authorization.json'),alljobs),'Human review gate changed'
        assert frozen.call('/api/version')['version']=='0.40.22','Runtime version drift'
        tags=frozen.call('/api/tags')['models'];assert next(r for r in tags if r['name']=='qwen3:1.7b')['digest']==config['model_digest'],'Model digest drift'
        assert j['payload']['model']=='qwen3:1.7b' and j['payload']['think'] is True and j['payload']['options']==config['options']
        assert frozen.digest(j['payload'])==j['payload_sha256']
        body=json.loads(j['payload']['messages'][1]['content']);assert set(body)=={'natural_language_rules','participants','game_state','question','answer_format','public_constraints'}
        r={**j,'status':'pending','model_digest':config['model_digest'],'config_sha256':frozen.sha(OUT/'enhancement_phase1_prompt_config.json'),
           'preparation_seal_sha256':frozen.sha(OUT/'preparation_seal.json'),'attempt':1,'thinking_tokens':None,'started_at':stamp(),'paid_api_calls':0}
        with gate:state.update(status='running',current_job=j['job_id'],pending_started_unix=time.time())
        frozen.atomic(p,r);progress();start=time.perf_counter()
        try:
          r['response']=frozen.call('/api/chat',j['payload']);assert r['response'].get('done') is True;r['status']='received'
          r['online_protocol']={k:v for k,v in inspect_response(public[r['sample_id']],r['response'].get('message',{}).get('content','')).items() if k!='answer'}
        except Exception as exc:r.update(status='infrastructure_error',error=type(exc).__name__,error_detail=str(exc))
        finally:
          r.update(wall_seconds=time.perf_counter()-start,ended_at=stamp());frozen.atomic(p,r)
        with gate:
          state.update(current_job=None,pending_started_unix=None)
          if r['status']=='received':state['received']+=1;add(r)
          else:metrics['infrastructure_errors']+=1
        progress();print(json.dumps({'scope':a.scope,'i':i+1,'n':len(jobs),'received':state['received'],'job_id':j['job_id'],'status':r['status'],'seconds':r['wall_seconds']}),flush=True)
        if r['status']!='received':raise RuntimeError('Infrastructure failure preserved; stopped without retry')
      state['status']='scope_complete';progress()
      frozen.atomic(OUT/(a.scope+'_completion.json'),{'scope':a.scope,'received_in_scope':len(jobs),'received_total':state['received'],'completed_at':stamp(),'no_answer_retries':True})
      if state['received']==824:frozen.atomic(OUT/'formal_completion.json',{'stage':'formal','received':824,'logical_cells':824,'model_attempts':824,'answer_retries':0,'completed_at':stamp(),'worker_generation_finished':True})
    except Exception as exc:
      state.update(status='paused_or_stopped',stop_reason=str(exc));progress();frozen.atomic(OUT/'execution_stop_notice.json',dict(state,error_type=type(exc).__name__,timestamp=stamp()));raise
    finally:
      stop.set();t.join();(OUT/'worker.lock').unlink(missing_ok=True)

if __name__=='__main__':main()
