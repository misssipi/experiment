"""Own only the authorized abstract-Top1 24-call runtime; stop on completion or failure."""
import os,sys,json,socket,subprocess,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.staged_execution_common import OUT,PLAN,read,jl,sha,save,stamp,verify_candidate,progress
def main():
    assert not (OUT/'launch_receipt.json').exists(),'Existing run; no replay'
    verify_candidate();seal=read(OUT/'execution_seal.json')
    assert all(sha(ROOT/p)==h for p,h in seal['analysis_input_hashes'].items())
    assert read(OUT/'offline_fixture_checks.json')['exit_code']==0
    config=read(OUT/'execution_config.json');jobs=jl(OUT/'jobs_frozen.jsonl')
    assert len(jobs)==24 and sha(OUT/'jobs_frozen.jsonl')==sha(PLAN/'jobs_frozen_disabled24.jsonl')
    auth=read(OUT/'execution_authorization.json');assert auth['enabled'] and auth['max_model_calls']==24
    store=ROOT/'.local-models/enhancement_qwen17';info=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_1.7b.json')
    assert sha(store/'manifests/registry.ollama.ai/library/qwen3/1.7b')==config['model_digest']
    for f in info['files']:
        p=store/'blobs'/f['digest'].replace(':','-');assert p.exists() and sha(p)==f['digest'].split(':')[1]
    exe=ROOT/'.local-runtimes/ollama-0.40.22/ollama.exe'
    assert sha(exe)==read(ROOT/'results/fewshot_feasibility_v2/fewshot_pilot_frozen_manifest.json')['model']['ollama_executable_sha256']
    with socket.socket() as sock:sock.bind(('127.0.0.1',11435))
    env=os.environ.copy();env.update(OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NO_CLOUD='true',OLLAMA_MODELS=str(store),OLLAMA_CONTEXT_LENGTH='16384',OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_TMPDIR=str(OUT/'runtime_tmp'))
    (OUT/'runtime_tmp').mkdir(exist_ok=True)
    with (OUT/'supervisor.lock').open('x') as f:f.write(str(os.getpid()))
    service=worker=None;complete=False
    try:
        with (OUT/'service_stdout.log').open('ab') as stdout,(OUT/'service_stderr.log').open('ab') as stderr:
            service=subprocess.Popen([str(exe),'serve'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
        save('launch_receipt.json',dict(supervisor_pid=os.getpid(),service_pid=service.pid,started_at=stamp(),scope_model_calls=24,other_queue_started=False,service_sha256=sha(exe)))
        progress(status='runtime_starting',service_stopped=False,note='核验版本、模板和模型digest；不进行warmup生成。')
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));metadata=[]
        def local(path,data=None):
            assert path in ('/api/version','/api/tags','/api/show')
            metadata.append(dict(endpoint=path,at=stamp(),generation=False))
            req=urllib.request.Request('http://127.0.0.1:11435'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
            return json.load(opener.open(req,timeout=10))
        for _ in range(100):
            assert service.poll() is None,'Owned runtime exited'
            try:version=local('/api/version');break
            except (OSError,ValueError):time.sleep(.3)
        else:raise RuntimeError('Runtime health timeout')
        assert version['version']=='0.40.22'
        tags=local('/api/tags');assert next(m['digest'] for m in tags['models'] if m['name']=='qwen3:1.7b')==config['model_digest']
        show=local('/api/show',dict(model='qwen3:1.7b'))
        normalize=lambda text:sorted(' '.join(line.split()) for line in text.splitlines() if line.strip())
        assert show['template']==info['show']['template'] and normalize(show['parameters'])==normalize(info['show']['parameters'])
        assert show['details']['quantization_level']=='Q4_K_M'
        save('runtime_preflight.json',dict(version=version,model_digest=config['model_digest'],quantization='Q4_K_M',template_match=True,parameters_match=True,metadata_requests=metadata,model_generations=0,
                                           cache_policy='Frozen payloads omit keep_alive; same server default, serial requests, one loaded model. Record actual cache/load; no per-method flush or old-response reuse'))
        with (OUT/'worker_stdout.log').open('ab') as stdout,(OUT/'worker_stderr.log').open('ab') as stderr:
            worker=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/run_staged_worker24.py')],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            save('active_worker.json',dict(pid=worker.pid,started_at=stamp()));code=worker.wait()
        save('worker_exit.json',dict(exit_code=code,pid=worker.pid,exited_at=stamp()))
        complete=code==0 and (OUT/'collection_complete.json').exists()
        assert complete,'Worker stopped; inspect raw/pending; no replay'
    except Exception as exc:
        save('supervisor_stop.json',dict(reason=str(exc),type=type(exc).__name__,at=stamp(),no_automatic_retry=True))
        progress(status='stopped',note=str(exc)+'；不自动重试或恢复。');raise
    finally:
        if worker is not None and worker.poll() is None:
            worker.terminate();worker.wait(timeout=15);save('worker_exit.json',dict(exit_code=worker.returncode,pid=worker.pid,terminated=True,at=stamp()))
        stopped=True
        if service is not None:
            kill=subprocess.run([str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/taskkill.exe'),'/PID',str(service.pid),'/T','/F'],capture_output=True)
            try:service.wait(timeout=15)
            except subprocess.TimeoutExpired:service.terminate();service.wait(timeout=15)
            stopped=service.poll() is not None
            save('runtime_shutdown.json',dict(stopped=stopped,owned_service_pid=service.pid,service_returncode=service.returncode,taskkill_returncode=kill.returncode,at=stamp(),other_ollama_untouched=True))
        auth=read(OUT/'execution_authorization.json');auth.update(enabled=False,closed_at=stamp(),model_attempt_files=len(list((OUT/'raw').glob('*.json'))) if (OUT/'raw').exists() else 0);save('execution_authorization.json',auth)
        (OUT/'supervisor.lock').unlink(missing_ok=True)
        progress(service_stopped=stopped,status='collected_service_stopped' if complete else 'stopped',current_job=None)

if __name__=='__main__':
    try:main()
    except BaseException as exc:
        if (OUT/'execution_authorization.json').exists():
            auth=read(OUT/'execution_authorization.json');auth.update(enabled=False,closed_at=stamp(),failure=str(exc));save('execution_authorization.json',auth)
        save('supervisor_failure.json',dict(error=str(exc),at=stamp(),automatic_retry=False))
        raise
