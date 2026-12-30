"""Own the approved Few-shot run. Never starts old queues or extra experiments."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/fewshot_pilot_v21'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def dump(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def stamp():return datetime.now(timezone.utc).isoformat()
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'launch_receipt.json').exists():raise SystemExit('Existing launch; inspect progress, never duplicate')
    candidate=ROOT/'results/fewshot_feasibility_v21';old=ROOT/'results/fewshot_feasibility_v2'
    c=read(candidate/'candidate_manifest.json')
    for section in ('files','source_hashes'):
        assert all(sha(ROOT/p)==h for p,h in c[section].items()),'Candidate drift'
    before=read(candidate/'preservation_before.json');assert all(sha(ROOT/p)==h for p,h in before.items())
    jobs=candidate/'pilot_jobs_candidate.jsonl';shutil.copyfile(jobs,OUT/'jobs_frozen.jsonl')
    shutil.copyfile(ROOT/'results/fewshot_feasibility_v1/new_development_public.jsonl',OUT/'public_targets.jsonl')
    config=read(ROOT/'results/enhancement_phase1_v1/enhancement_phase1_prompt_config.json');dump('execution_config.json',config)
    dump('execution_authorization.json',{'enabled':True,'max_model_calls':108,'user_confirmation':'User explicitly accepted V2.1, authorized final freeze and immediate 108-call run without further confirmation.','paid_enabled':False,'training_enabled':False,'four_B_enabled':False,'next_stage_enabled':False,'automatic_retries':0,'recorded_at':stamp(),'review_type':'LLM-assisted semantic review; user accepted local revision','independent_human_review_complete':False})
    fixed=[OUT/'jobs_frozen.jsonl',OUT/'public_targets.jsonl',OUT/'execution_config.json',ROOT/'scripts/run_fewshot_pilot_worker.py',ROOT/'src/answer_protocol.py']
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in fixed}
    allhash=dict(hashes)
    for p in [candidate/'fewshot_example_bank_v21.jsonl',candidate/'pilot_selected_unique_ids.json',candidate/'tokenizer_measurements_v21.json',old/'locked_ollama_template.txt',ROOT/'src/fewshot_retrieval.py',ROOT/'src/envelope_prompt.py',ROOT/'scripts/analyze_fewshot_pilot.py',Path(__file__),ROOT/'results/fewshot_feasibility_v1/new_development_reference.jsonl']:
        allhash[p.relative_to(ROOT).as_posix()]=sha(p)
    dump('final_freeze_manifest.json',{'frozen_at':stamp(),'V21_user_confirmation':'accepted, execute now','model_digest':config['model_digest'],'options':config['options'],'review_kind':'LLM-assisted','independent_human_review_complete':False,'worker_guard_hashes':hashes,'all_artifact_hashes':allhash,'methods':['P0','P1','P2'],'targets':36,'normal_model_calls':108,'sample_order_and_payloads':'byte-identical copy of accepted V2.1 candidate jobs','coverage_limitation':'36 unique demonstrations all six-game v0 base templates; developmental evaluation; unequal P1/P2 token lengths','no_next_stage':True})
    dump('preservation_before.json',before)
    with socket.socket() as sock:sock.bind(('127.0.0.1',11435))
    store=ROOT/'.local-models/enhancement_qwen17';info=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_1.7b.json')
    manifest=store/'manifests/registry.ollama.ai/library/qwen3/1.7b';assert sha(manifest)==config['model_digest']
    for entry in info['files']:
        p=store/'blobs'/entry['digest'].replace(':','-');assert p.exists() and sha(p)==entry['digest'].split(':')[1]
    exe=ROOT/'.local-runtimes/ollama-0.40.22/ollama.exe';expected=read(old/'fewshot_pilot_frozen_manifest.json')['model']['ollama_executable_sha256'];assert sha(exe)==expected
    env=os.environ.copy();env.update(OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NO_CLOUD='true',OLLAMA_MODELS=str(store),OLLAMA_CONTEXT_LENGTH='16384',OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_TMPDIR=str(OUT/'runtime_tmp'))
    (OUT/'runtime_tmp').mkdir(exist_ok=True)
    with (OUT/'service_stdout.log').open('ab') as sout,(OUT/'service_stderr.log').open('ab') as serr:
        service=subprocess.Popen([str(exe),'serve'],cwd=ROOT,env=env,stdout=sout,stderr=serr,creationflags=subprocess.CREATE_NO_WINDOW)
        dump('launch_receipt.json',{'supervisor_pid':os.getpid(),'service_pid':service.pid,'started_at':stamp(),'model_calls_authorized':108,'service_executable_sha256':sha(exe),'no_other_queue_started':True})
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(100):
                assert service.poll() is None,'Runtime exited'
                try:
                    version=json.load(opener.open('http://127.0.0.1:11435/api/version',timeout=3));assert version['version']=='0.40.22';break
                except (OSError,ValueError):time.sleep(.3)
            else:raise RuntimeError('Runtime health timeout')
            with (OUT/'worker_stdout.log').open('ab') as wout,(OUT/'worker_stderr.log').open('ab') as werr:
                worker=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/run_fewshot_pilot_worker.py')],cwd=ROOT,stdout=wout,stderr=werr,creationflags=subprocess.CREATE_NO_WINDOW)
                dump('active_worker.json',{'pid':worker.pid,'started_at':stamp()});code=worker.wait()
                dump('worker_exit.json',{'exit_code':code,'worker_pid':worker.pid,'exited_at':stamp()})
                assert code==0 and (OUT/'collection_complete.json').exists(),'Worker stopped; inspect saved evidence'
        finally:
            subprocess.run(['taskkill','/PID',str(service.pid),'/T','/F'],capture_output=True)
            try:service.wait(timeout=10)
            except subprocess.TimeoutExpired:service.terminate();service.wait(timeout=10)
            dump('runtime_shutdown.json',{'owned_service_pid':service.pid,'stopped':True,'timestamp':stamp(),'system_ollama_untouched':True})
        assert all(sha(ROOT/p)==h for p,h in before.items()),'Historical data drift'
        dump('preservation_after.json',{'checked':len(before),'all_equal':True})
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/analyze_fewshot_pilot.py')],cwd=ROOT,check=True)
        auth=read(OUT/'execution_authorization.json');auth.update(enabled=False,completed_at=stamp(),model_calls_used=108);dump('execution_authorization.json',auth)
        dump('supervisor_complete.json',{'completed_at':stamp(),'model_calls':108,'analysis_complete':True,'next_stage_started':False})
if __name__=='__main__':main()
