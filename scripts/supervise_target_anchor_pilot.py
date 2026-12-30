"""Own only this48-call runtime/worker; stop service and retain remaining144."""
import os,sys,json,socket,subprocess,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.anchor_execution_common import OUT,CANDIDATE,read,jl,sha,save,stamp,verify_candidate,update_progress
def main():
    assert not (OUT/'launch_receipt.json').exists(),'Existing run; no replay'
    verify_candidate();seal=read(OUT/'execution_seal.json')
    assert all(sha(ROOT/p)==h for p,h in seal['analysis_input_hashes'].items())
    assert read(OUT/'offline_fixture_checks.json')['exit_code']==0
    config=read(OUT/'execution_config.json');jobs=jl(OUT/'jobs_frozen.jsonl')
    assert len(jobs)==192 and sha(OUT/'jobs_frozen.jsonl')==sha(CANDIDATE/'jobs_proposed_disabled192.jsonl')
    auth=read(OUT/'execution_authorization.json');assert auth['enabled'] and auth['max_model_calls']==48
    active=jl(OUT/'active_jobs_frozen.jsonl');remaining=jl(OUT/'remaining_jobs_frozen.jsonl')
    assert len(active)==48 and active==[j for j in jobs if j['seed']==20261216 and j['repetition']==1]
    assert len(remaining)==144 and {j['job_id'] for j in active}.isdisjoint(j['job_id'] for j in remaining)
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
        save('launch_receipt.json',dict(supervisor_pid=os.getpid(),service_pid=service.pid,started_at=stamp(),scope_model_calls=48,planned_total=192,remaining_frozen=144,other_queue_started=False,service_sha256=sha(exe)))
        update_progress(status='runtime_starting',service_stopped=False,note='核验版本、模板和模型digest；不进行warmup生成。')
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
                                           cache_policy='Same keep_alive30m, serial requests, one loaded model; no per-method flush, response cache or old-response reuse'))
        with (OUT/'worker_stdout.log').open('ab') as stdout,(OUT/'worker_stderr.log').open('ab') as stderr:
            worker=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/run_target_anchor_worker.py')],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
            save('active_worker.json',dict(pid=worker.pid,started_at=stamp()));code=worker.wait()
        save('worker_exit.json',dict(exit_code=code,pid=worker.pid,exited_at=stamp()))
        complete=code==0 and (OUT/'phase_collection_complete.json').exists()
        assert complete,'Worker stopped; inspect raw/pending; no replay'
    except Exception as exc:
        save('supervisor_stop.json',dict(reason=str(exc),type=type(exc).__name__,at=stamp(),no_automatic_retry=True))
        update_progress(status='stopped',note=str(exc)+'；不自动重试或恢复。');raise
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
        update_progress(service_stopped=stopped,status='collected_service_stopped' if complete else 'stopped',current_job=None)
    try:
        assert all(sha(ROOT/p)==h for p,h in read(OUT/'history_preservation_before.json').items()),'Protected historical evidence drift'
        save('history_preservation_after.json',dict(checked=len(read(OUT/'history_preservation_before.json')),all_match=True))
        # Latest user instruction overrides full-run authorization: stop at48.
        # No interim Gold access or analysis, and no automatic remainder launch.
        save('pause_receipt.json',dict(status='USER_REQUESTED_PAUSE_AFTER48_REAL_CALLS',model_calls=48,paired_cells=24,seed=20261216,repetition=1,
                                       remaining_tasks=144,remaining_jobs_sha256=sha(OUT/'remaining_jobs_frozen.jsonl'),service_stopped=True,
                                       execution_enabled=False,automatic_resume=False,Gold_read=False,at=stamp()))
        save('research_decision.json',dict(decision='PAUSED_AT_USER_REQUESTED48_NO_INTERIM_SCORING',completed_calls=48,remaining_frozen=144,
                                           accuracy='NOT_SCORED_AT_INTERIM',semantic_mechanisms='Unknown; full evidence retained for later symmetric review',next_stage_started=False))
        update_progress(status='paused_after48',received=48,model_attempts=48,service_stopped=True,current_job=None,estimated_remaining_seconds=0,
                        note='本批48/48完成（seed20261216/重复1，24个方法配对），服务与授权关闭。其余144任务保留、不自动恢复；未提前读取Gold或分析成绩。')
        header='# target_anchor_pilot_v1 PAUSED48 / REMAINING144 DISABLED'
        block=header+'\n\n本批48真实调用完成：seed20261216/重复1，24题两方法；服务与执行授权关闭，剩余144冻结任务保留且不自动恢复。入口results/target_anchor_pilot_v1/execution192/PROGRESS.md及pause_receipt.json。本批无中途Gold评分或机制结论；全部raw/Thinking/终答/缓存/顺序/hash保留。旧384/4B/64和付费队列未启动。\n'
        for name,prepend in [('AGENTS.md',True),('docs/PROJECT_STATE.md',True),('docs/EXPERIMENT_LOG.md',False),('docs/DECISIONS.md',False)]:
            p=ROOT/name;old=p.read_text(encoding='utf-8')
            if header not in old:p.write_text(block+'\n---\n\n'+old if prepend else old+'\n\n'+block,encoding='utf-8')
    except Exception as exc:
        save('analysis_stop.json',dict(error=str(exc),at=stamp(),inference_complete=True,no_new_model_calls=True))
        update_progress(status='analysis_failed_service_stopped',service_stopped=True,note=str(exc));raise
    finally:
        # Stable results only: process-owned stdout can still receive exit output.
        excluded={'final_result_manifest.json','supervisor_stdout.log','supervisor_stderr.log','runtime_tmp'}
        save('final_result_manifest.json',dict(created_at=stamp(),files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and not any(x in excluded for x in p.parts) and p.suffix not in ('.tmp','.lock')},
                                               no_additional_model_calls=True,mutable_supervisor_logs_excluded=True))
if __name__=='__main__':main()
