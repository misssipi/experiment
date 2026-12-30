"""Prepare and detach ONLY the latest-authorized48 real calls, then exit.

The full192 proposal remains byte-identical. Remaining144 are frozen/disabled.
"""
import collections,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.anchor_execution_common import OUT,PARENT,CANDIDATE,read,jl,sha,digest,save,stamp,verify_candidate,update_progress
def lines(name,rows):(OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    assert not (OUT/'supervisor_start.json').exists() and not (OUT/'launch_receipt.json').exists(),'Run exists: do not launch again'
    assert not (OUT/'raw').exists() or not list((OUT/'raw').glob('*.json')),'Existing attempted calls; no replay'
    verify_candidate();update_progress(status='offline_preflight',note='本批48次范围校验；尚未调用模型。')
    test=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_target_anchor_execution.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (OUT/'offline_fixture_results.txt').write_text(test.stdout+test.stderr,encoding='utf-8')
    save('offline_fixture_checks.json',dict(tests=11,exit_code=test.returncode,model_calls=0,mock_transport_lifecycle_not_real_inference=True));assert test.returncode==0,test.stderr
    directive=ROOT/'docs/USER_TARGET_ANCHOR_EXECUTION_DIRECTIVE_20261223.md';assert directive.exists()
    # Exact parent jobs are preserved, including their historical disabled flags.
    shutil.copyfile(CANDIDATE/'jobs_proposed_disabled192.jsonl',OUT/'jobs_frozen.jsonl')
    shutil.copyfile(CANDIDATE/'static_input_tokens192.jsonl',OUT/'input_token_measurements.jsonl')
    shutil.copyfile(ROOT/'results/coverage_fewshot_v1/pilot_public24.jsonl',OUT/'public_targets.jsonl')
    jobs=jl(OUT/'jobs_frozen.jsonl');active=[j for j in jobs if j['seed']==20261216 and j['repetition']==1]
    rest=[j for j in jobs if not(j['seed']==20261216 and j['repetition']==1)]
    assert len(active)==48 and len(rest)==144
    lines('active_jobs_frozen.jsonl',active);lines('remaining_jobs_frozen.jsonl',rest)
    first_methods=collections.Counter(next(j['method'] for j in active if j['sample_id']==sid) for sid in sorted({j['sample_id'] for j in active}))
    config=read(ROOT/'results/coverage_fewshot_v1/execution96/execution_config.json')
    config.update(version='target-anchor-pilot-v1-seed1-rep1-pause48',enabled=True,approval='USER_EXPLICIT48_REAL_CALLS_THEN_PAUSE',readiness=True,
                  calls=48,planned_total=192,remaining_frozen=144,active_seed=20261216,active_repetition=1,common_seeds=[20261216,20261223],
                  groups=['G1_ORIGINAL','G1_ANCHORED'],cache_policy='Same30m keep_alive, serial worker, one model; no method-specific flush or response reuse',
                  dispatch='Filter original192 by seed20261216 and repetition1; retain original relative order and payloads; no new randomization',
                  first_method_in_active_pair=dict(first_methods),interim_analysis=False)
    save('execution_config.json',config)
    save('active_scope.json',dict(model_call_limit=48,paired_cells=24,seed=20261216,repetition=1,remaining_frozen=144,automatic_resume=False,
                                  full_jobs_sha256=sha(OUT/'jobs_frozen.jsonl'),active_jobs_sha256=sha(OUT/'active_jobs_frozen.jsonl'),remaining_jobs_sha256=sha(OUT/'remaining_jobs_frozen.jsonl'),
                                  first_method_in_pairs=dict(first_methods),order_note='This user-requested subset need not be order-balanced by itself. Preserve original order; no interim efficacy conclusions. Raw records distinguish actual execution_ordinal from original_frozen_ordinal.'))
    protection=read(PARENT/'source_snapshot_before.json')
    protection.update(read(PARENT/'review_manifest.json')['files'])
    protection[PARENT.relative_to(ROOT).as_posix()+'/review_manifest.json']=sha(PARENT/'review_manifest.json')
    protection.update(read(ROOT/'results/coverage_fewshot_v1/history_preservation_before.json'))
    assert all(sha(ROOT/p)==h for p,h in protection.items()),'Historical evidence drift'
    save('history_preservation_before.json',protection)
    workerfiles=[OUT/n for n in ('active_jobs_frozen.jsonl','public_targets.jsonl','execution_config.json','input_token_measurements.jsonl','active_scope.json')]
    workerfiles += [ROOT/'scripts/run_target_anchor_worker.py',ROOT/'scripts/anchor_execution_common.py',ROOT/'src/answer_protocol.py']
    analysisfiles=workerfiles+[OUT/'jobs_frozen.jsonl',OUT/'remaining_jobs_frozen.jsonl',ROOT/'scripts/supervise_target_anchor_pilot.py',
                              ROOT/'scripts/analyze_target_anchor_pilot.py',ROOT/'scripts/coverage_analysis_stats.py',ROOT/'scripts/launch_target_anchor_execution.py',
                              ROOT/'tests/test_target_anchor_execution.py',directive,CANDIDATE/'validation_protocol.json',
                              ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl',ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl']
    save('execution_seal.json',dict(sealed_at=stamp(),active_calls=48,full_plan_calls=192,remaining_disabled=144,
                                    parent_candidate_sha256=sha(CANDIDATE/'candidate_manifest.json'),parent_review_sha256=sha(PARENT/'review_manifest.json'),
                                    worker_guard_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in workerfiles},analysis_input_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in analysisfiles},
                                    directive_sha256=sha(directive),payloads_unchanged=True,Gold_parsed=False))
    save('execution_authorization.json',dict(enabled=True,max_model_calls=48,planned_total=192,remaining144_enabled=False,automatic_resume=False,
                                            directive='USER_TARGET_ANCHOR_EXECUTION_DIRECTIVE_20261223.md',recorded_at=stamp(),
                                            user_confirmation='Explicit48 real calls: seed20261216 repetition1, 24 method pairs, then stop service and pause',
                                            original384_enabled=False,fourB_enabled=False,accounting64_enabled=False,paid_enabled=False,automatic_retries=0))
    header='# target_anchor_pilot_v1 AUTHORIZED48 / PAUSE WITH144 REMAINING'
    block=header+'\n\n最新指令docs/USER_TARGET_ANCHOR_EXECUTION_DIRECTIVE_20261223.md：只运行seed20261216/重复1的24题两方法共48次真实调用，随后关闭服务和授权。原192设计、108库/F2/题面/payload参数保留；按原清单相对顺序筛选本批，剩余144单独封存且不自动恢复。实时文件results/target_anchor_pilot_v1/execution192/PROGRESS.md及execution_progress.json；以raw pending/received为准。完整192未齐全，不做中途Gold分析。启动后Codex结束工作，由持久后台执行。旧384/4B/64及付费队列关闭。\n'
    for name,prepend in [('AGENTS.md',True),('docs/PROJECT_STATE.md',True),('docs/EXPERIMENT_LOG.md',False),('docs/DECISIONS.md',False)]:
        p=ROOT/name;old=p.read_text(encoding='utf-8')
        if header not in old:p.write_text(block+'\n---\n\n'+old if prepend else old+'\n\n'+block,encoding='utf-8')
    update_progress(status='launching',note='仅本批48次；后台启动独占运行时，无额外warmup生成。')
    with (OUT/'supervisor_stdout.log').open('ab') as stdout,(OUT/'supervisor_stderr.log').open('ab') as stderr:
        process=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/supervise_target_anchor_pilot.py')],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                                 creationflags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP)
    save('supervisor_start.json',dict(pid=process.pid,started_at=stamp(),scope_real_calls=48,remaining_frozen=144,command='supervise_target_anchor_pilot.py'))
    print(json.dumps(dict(supervisor_pid=process.pid,scope_real_calls=48,remaining_frozen=144,progress=(OUT/'PROGRESS.md').as_posix())),flush=True)
if __name__=='__main__':main()
