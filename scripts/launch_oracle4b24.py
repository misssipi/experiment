"""Launch frozen4B24, return after start. Never launch analysis or old queues."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.oracle4b_execution_common import OUT,PLAN,read,jl,sha,save,stamp,verify_candidate,progress


def main():
    OUT.mkdir(exist_ok=True)
    assert not any((OUT/name).exists() for name in ('supervisor_start.json','launch_receipt.json','worker.lock','supervisor.lock')),'No replay'
    assert not (OUT/'raw').exists() or not list((OUT/'raw').glob('*.json'))
    manifest=verify_candidate()
    protected=read(PLAN/'preservation_before.json')
    assert all(sha(ROOT/p)==h for p,h in protected.items() if p!='AGENTS.md'),'Historical drift'
    save('history_preservation_prelaunch.json',dict(protected_paths=len(protected)-1,all_hashes_match=True,checked_at=stamp()))
    result=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_oracle4b_execution24.py','-v'],
        cwd=ROOT,capture_output=True,text=True,encoding='utf8')
    (OUT/'offline_fixture_results.txt').write_text(result.stdout+result.stderr,encoding='utf8')
    save('offline_fixture_checks.json',dict(exit_code=result.returncode,mock_transport=True,real_model_generations=0))
    assert result.returncode==0,result.stderr
    for source,dest in [('jobs_frozen_disabled24.jsonl','jobs_frozen.jsonl'),('public_targets12.jsonl','public_targets.jsonl'),
                        ('input_token_measurements24.jsonl','input_token_measurements.jsonl'),('evaluation_plan_frozen.json','evaluation_plan_frozen.json'),
                        ('cross_model_analysis_plan_frozen.json','cross_model_analysis_plan_frozen.json')]:
        (OUT/dest).write_bytes((PLAN/source).read_bytes())
    cfg=read(PLAN/'experiment_config_disabled.json')
    cfg.update(enabled=True,readiness=True,execution_authorized=True,approval='USER_EXPLICIT_4B24_COLLECTION_ONLY_20261224',
        automatic_analysis=False,analysis_authorized=False,await_user_completion_feedback_before_analysis=True)
    if (PLAN/'startup_recovery_receipt.json').exists():
        recovery=read(PLAN/'startup_recovery_receipt.json')
        assert recovery['model_attempts_before_recovery']==recovery['chat_endpoint_calls_before_recovery']==0
        assert recovery['logical_digest']==cfg['model_digest']
        assert not recovery['payloads_changed'] and not recovery['sampling_changed'] and not recovery['model_weights_changed']
        cfg.update(source_model_store=cfg['model_store'],model_store=recovery['runtime_store'],
            model_store_relocated_for_access=True,model_store_recovery_sha256=sha(PLAN/'startup_recovery_receipt.json'))
    if (PLAN/'runtime_manifest_compatibility.json').exists():
        compatibility=read(PLAN/'runtime_manifest_compatibility.json')
        assert compatibility['prior_model_attempts']==compatibility['prior_chat_endpoint_calls']==0
        assert compatibility['model_digest']==cfg['model_digest'] and compatibility['frozen_logical_manifest_bytes_used_verbatim']
        assert compatibility['config_references_equal'] and compatibility['weight_template_parameter_license_layers_equal']
        assert compatibility['original_source_tag_unchanged'] and not compatibility['weights_changed'] and not compatibility['payloads_changed']
        cfg.update(runtime_tag_manifest_sha256=compatibility['runtime_tag_manifest_sha256'],
            runtime_manifest_compatibility_sha256=sha(PLAN/'runtime_manifest_compatibility.json'))
    save('execution_config.json',cfg)
    directive=ROOT/'docs/USER_STAGED_ORACLE_4B_EXECUTION_DIRECTIVE_20261224.md'
    worker=[OUT/name for name in ('jobs_frozen.jsonl','public_targets.jsonl','input_token_measurements.jsonl','execution_config.json')]
    worker += [ROOT/name for name in ('scripts/run_oracle4b_worker24.py','scripts/oracle4b_execution_common.py',
        'scripts/coverage_execution_common.py','scripts/oracle4b_resources.py','src/answer_protocol.py')]
    collection=worker+[OUT/'evaluation_plan_frozen.json',OUT/'cross_model_analysis_plan_frozen.json',
        ROOT/'scripts/supervise_oracle4b24.py',ROOT/'scripts/launch_oracle4b24.py',ROOT/'tests/test_oracle4b_execution24.py',directive]
    save('execution_seal.json',dict(sealed_at=stamp(),active_calls=24,new17b_calls=0,parent_candidate_sha256=sha(PLAN/'freeze_manifest.json'),
        worker_guard_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in worker},
        collection_input_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in collection},
        prior17b_analysis_binding=manifest['parent_analysis_sha256'],directive_sha256=sha(directive),
        target_gold_parsed=False,automatic_analysis=False,analysis_authorized=False,
        analysis_requires='User feedback that experiment is complete, then separate analysis turn; no automatic report generation'))
    save('execution_authorization.json',dict(enabled=True,max_model_calls=24,model='qwen3:4b',recorded_at=stamp(),
        directive=directive.relative_to(ROOT).as_posix(),automatic_retry=False,automatic_replay=False,
        automatic_analysis=False,analysis_authorized_after_shutdown=False,await_user_completion_feedback=True,new17b_calls=0,other_queues_enabled=False))
    save('analysis_hold.json',dict(analysis_authorized=False,automatic_analysis=False,await_user_completion_feedback=True,at=stamp()))
    agents=ROOT/'AGENTS.md';old=agents.read_bytes();(OUT/'AGENTS_before_launch.md').write_bytes(old)
    entry=('# staged_reasoning_oracle_4b_v1 AUTHORIZED24 / COLLECTION ONLY / WAIT USER FEEDBACK\n\n'
        '最新明确授权docs/USER_STAGED_ORACLE_4B_EXECUTION_DIRECTIVE_20261224.md。仅冻结Qwen3-4B24次新调用；原12题/快照/消息/顺序/seed/采样/评分/净增>=3门不变，1.7B不重跑。'
        '独立results/staged_reasoning_oracle_4b_v1/execution24，以PROGRESS.md及raw pending/received为准。实际版本/digest/量化/模板/参数先核验；无生成warmup、重试、重放、中途Gold评分。'
        '启动后Codex结束本轮，持久后台采集；24次后服务与授权自动关闭。必须等待用户反馈实验已完成后才分析/生成报告，analysis_authorized=false，不自动分析。'
        '两次启动核验失败均为0模型调用并独立封存；运行改用工作区同hash模型镜像及原始logical manifest注册标签，实际模型digest不放宽，权重/模板/参数/payload/采样不变。'
        '未来回答基础能力、Oracle额外增益、准确率/错误机制/CPU成本下主开发模型选择三问，保留修订/训练差异限制。所有新增强实验和历史暂停队列不启动。\n\n---\n\n')
    agents.write_bytes(entry.encode('utf8')+old)
    progress(status='launching',note='24 new4B requests only; stop turn after actual start; wait user completion feedback before analysis')
    with (OUT/'supervisor_stdout.log').open('ab') as stdout,(OUT/'supervisor_stderr.log').open('ab') as stderr:
        process=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/supervise_oracle4b24.py')],cwd=ROOT,
            stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP)
    save('supervisor_start.json',dict(pid=process.pid,started_at=stamp(),scope_calls=24,stop_root_turn_after_start=True))
    print(json.dumps(dict(supervisor_pid=process.pid,planned_calls=24,analysis_authorized=False,progress=str(OUT/'PROGRESS.md'))))


if __name__=='__main__':main()
