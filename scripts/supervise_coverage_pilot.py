"""Durable supervision of this authorized 96-job run only; closes own service."""
import os,sys,json,socket,shutil,subprocess,time,urllib.request,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.coverage_execution_common import ROOT,PLAN,OUT,read,jl,sha,save,stamp,verify_candidate
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',action='store_true');args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if not args.run:
        print(json.dumps(read(OUT/'execution_progress.json') if (OUT/'execution_progress.json').exists() else dict(status='not_started'),ensure_ascii=False));return
    assert not (OUT/'launch_receipt.json').exists(),'Existing execution; do not duplicate calls'
    verify_candidate()
    before=read(PLAN/'history_preservation_before.json');assert all(sha(ROOT/p)==h for p,h in before.items())
    for src,dst in [('pilot_jobs_frozen_disabled.jsonl','jobs_frozen.jsonl'),('pilot_public24.jsonl','public_targets.jsonl'),('experiment_config.json','execution_config.json'),('input_token_measurements96.jsonl','input_token_measurements.jsonl')]:shutil.copyfile(PLAN/src,OUT/dst)
    config=read(OUT/'execution_config.json');jobs=jl(OUT/'jobs_frozen.jsonl');assert len(jobs)==96
    assert read(OUT/'offline_fixture_checks.json')['exit_code']==0
    directive=ROOT/'docs/USER_COVERAGE_EXECUTION_DIRECTIVE_20261222.md';assert directive.exists()
    save('execution_authorization.json',dict(enabled=True,max_model_calls=96,user_confirmation='Explicit user approval to execute frozen coverage_fewshot_v1 96 calls now. No need to request again.',recorded_at=stamp(),other_384_enabled=False,four_B_enabled=False,accounting64_enabled=False,paid_enabled=False,automatic_retries=0))
    workerfiles=[OUT/'jobs_frozen.jsonl',OUT/'public_targets.jsonl',OUT/'execution_config.json',OUT/'input_token_measurements.jsonl',ROOT/'scripts/run_coverage_pilot_worker.py',ROOT/'scripts/coverage_execution_common.py',ROOT/'src/answer_protocol.py']
    analysisfiles=workerfiles+[ROOT/'scripts/analyze_coverage_pilot.py',ROOT/'scripts/coverage_analysis_stats.py',directive,PLAN/'pilot_experiment_plan.md',PLAN/'retrieval_contrast_addendum.json',PLAN/'expanded_example_bank144.jsonl',PLAN/'new_t3_examples.jsonl',PLAN/'panel_structural_support_before_after.jsonl',ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl']
    save('execution_seal.json',dict(sealed_at=stamp(),parent_candidate_sha256=sha(PLAN/'freeze_manifest.json'),parent_addendum_sha256=sha(PLAN/'contrast_addendum_manifest.json'),normal_calls=96,worker_guard_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in workerfiles},analysis_input_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in analysisfiles},user_directive_sha256=sha(directive),payloads_and_order_unchanged=sha(OUT/'jobs_frozen.jsonl')==sha(PLAN/'pilot_jobs_frozen_disabled.jsonl')))
    store=ROOT/'.local-models/enhancement_qwen17';info=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_1.7b.json')
    assert sha(store/'manifests/registry.ollama.ai/library/qwen3/1.7b')==config['model_digest']
    for f in info['files']:
        p=store/'blobs'/f['digest'].replace(':','-');assert p.exists() and sha(p)==f['digest'].split(':')[1]
    exe=ROOT/'.local-runtimes/ollama-0.40.22/ollama.exe';assert sha(exe)==read(ROOT/'results/fewshot_feasibility_v2/fewshot_pilot_frozen_manifest.json')['model']['ollama_executable_sha256']
    with socket.socket() as sock:sock.bind(('127.0.0.1',11435))
    env=os.environ.copy();env.update(OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NO_CLOUD='true',OLLAMA_MODELS=str(store),OLLAMA_CONTEXT_LENGTH='16384',OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_TMPDIR=str(OUT/'runtime_tmp'))
    (OUT/'runtime_tmp').mkdir(exist_ok=True)
    with (OUT/'supervisor.lock').open('x') as f:f.write(str(os.getpid()))
    service=None;worker=None;code=None
    try:
        with (OUT/'service_stdout.log').open('ab') as stdout,(OUT/'service_stderr.log').open('ab') as stderr:
            service=subprocess.Popen([str(exe),'serve'],cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
        save('launch_receipt.json',dict(supervisor_pid=os.getpid(),service_pid=service.pid,started_at=stamp(),scope_model_calls=96,other_queue_started=False,service_sha256=sha(exe)))
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));metadata=[]
        def local(path,data=None):
            metadata.append(dict(endpoint=path,at=stamp(),generation=False))
            req=urllib.request.Request('http://127.0.0.1:11435'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
            return json.load(opener.open(req,timeout=10))
        for _ in range(100):
            assert service.poll() is None,'Owned runtime exited'
            try:version=local('/api/version');break
            except (OSError,ValueError):time.sleep(.3)
        else:raise RuntimeError('Pinned runtime health timeout')
        assert version['version']=='0.40.22'
        tags=local('/api/tags');assert next(m['digest'] for m in tags['models'] if m['name']=='qwen3:1.7b')==config['model_digest']
        show=local('/api/show',dict(model='qwen3:1.7b'))
        assert show['template']==info['show']['template'],'Template drift'
        normalize=lambda text:sorted(' '.join(line.split()) for line in text.splitlines() if line.strip())
        assert normalize(show['parameters'])==normalize(info['show']['parameters']),'Model parameter drift'
        assert show['details']['quantization_level']=='Q4_K_M'
        save('runtime_preflight.json',dict(version=version,model_digest=config['model_digest'],quantization='Q4_K_M',template_match=True,parameters_match=True,GGUF_sha256='3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6',metadata_requests=metadata,model_generations=0))
        with (OUT/'worker_stdout.log').open('ab') as stdout,(OUT/'worker_stderr.log').open('ab') as stderr:
            worker=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/run_coverage_pilot_worker.py')],cwd=ROOT,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            save('active_worker.json',dict(pid=worker.pid,started_at=stamp()));code=worker.wait()
        save('worker_exit.json',dict(exit_code=code,pid=worker.pid,exited_at=stamp()))
        assert code==0 and (OUT/'collection_complete.json').exists(),'Worker stopped; inspect raw/pending; no replay'
    except Exception as exc:
        save('supervisor_stop.json',dict(reason=str(exc),type=type(exc).__name__,at=stamp(),no_automatic_retry=True));raise
    finally:
        if worker is not None and worker.poll() is None:
            worker.terminate();worker.wait(timeout=15);save('worker_exit.json',dict(exit_code=worker.returncode,pid=worker.pid,terminated=True,at=stamp()))
        if service is not None:
            kill=subprocess.run([str(Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/taskkill.exe'),'/PID',str(service.pid),'/T','/F'],capture_output=True)
            try:service.wait(timeout=15)
            except subprocess.TimeoutExpired:service.terminate();service.wait(timeout=15)
            save('runtime_shutdown.json',dict(stopped=service.poll() is not None,owned_service_pid=service.pid,service_returncode=service.returncode,taskkill_returncode=kill.returncode,at=stamp(),system_ollama_untouched=True))
        auth=read(OUT/'execution_authorization.json');auth.update(enabled=False,closed_at=stamp(),model_attempt_files=len(list((OUT/'raw').glob('*.json'))) if (OUT/'raw').exists() else 0);save('execution_authorization.json',auth)
        (OUT/'supervisor.lock').unlink(missing_ok=True)
    assert all(sha(ROOT/p)==h for p,h in before.items()),'Historical evidence drift'
    save('history_preservation_after.json',dict(checked=len(before),all_match=True))
    with (OUT/'analysis_stdout.log').open('ab') as stdout,(OUT/'analysis_stderr.log').open('ab') as stderr:
        result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/analyze_coverage_pilot.py')],cwd=ROOT,stdout=stdout,stderr=stderr)
    assert result.returncode==0,'Offline analysis failed; no further model calls; saved responses remain'
    save('supervisor_complete.json',dict(completed_at=stamp(),model_calls=96,analysis_complete=True,service_stopped=True,next_stage_started=False))
if __name__=='__main__':main()
