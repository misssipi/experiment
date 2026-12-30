"""Launch only the user-authorized24 frozen T3 calls, then return immediately."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.contribution4b_execution_common import OUT, PLAN, DIRECTIVE, read, jl, sha, save, stamp, progress, verify_candidate, validate_jobs


def main():
    OUT.mkdir(exist_ok=True)
    assert not any((OUT / n).exists() for n in ('execution_seal.json', 'supervisor_start.json', 'launch_receipt.json', 'worker.lock', 'supervisor.lock')), 'No relaunch/replay'
    assert not (OUT / 'raw').exists() or not list((OUT / 'raw').glob('*.json'))
    assert DIRECTIVE.is_file(), 'Explicit T3-only collection authorization required'
    manifest = verify_candidate()
    fixture = read(OUT / 'offline_fixture_checks.json')
    assert fixture['exit_code'] == 0 and fixture['tests_passed'] == 8 and fixture['real_model_calls'] == 0
    assert all(sha(ROOT / p) == h for p, h in fixture['tested_source_hashes'].items()), 'Code changed after mock tests'
    protected = read(PLAN / 'preservation_before.json')
    assert all(sha(ROOT / p) == h for p, h in protected.items()), 'Historical file drift'
    save('history_preservation_prelaunch.json', dict(protected_paths=len(protected), all_hashes_match=True, at=stamp(),
        final_reference_access='Bytes hashed for preservation only; no Gold parsing or outcome-based selection'))
    source_lines = (PLAN / 'jobs_frozen_disabled48.jsonl').read_text(encoding='utf-8').splitlines()
    jobs = [json.loads(s) for s in source_lines[:24]]
    ids = read(PLAN / 'phase1_t3_job_ids24.json')
    assert [j['job_id'] for j in jobs] == ids
    (OUT / 'jobs_frozen.jsonl').write_text('\n'.join(source_lines[:24]) + '\n', encoding='utf-8')
    for source, dest in [('public_t3_12.jsonl', 'public_targets.jsonl'),
                         ('evaluation_plan_frozen.json', 'evaluation_plan_frozen.json'),
                         ('offline_model_identity.json', 'model_identity_frozen.json')]:
        (OUT / dest).write_bytes((PLAN / source).read_bytes())
    token_lines = (PLAN / 'input_token_measurements48.jsonl').read_text(encoding='utf-8').splitlines()
    selected_tokens = [s for s in token_lines if json.loads(s)['job_id'] in set(ids)]
    assert len(selected_tokens) == 24
    (OUT / 'input_token_measurements.jsonl').write_text('\n'.join(selected_tokens) + '\n', encoding='utf-8')
    (OUT / 'model_show_frozen.json').write_bytes((ROOT / 'results/lightweight_thinking_v1/models/qwen3_4b.json').read_bytes())
    config = read(PLAN / 'experiment_config_disabled.json')
    config.update(enabled=True, readiness=True, execution_authorized=True, analysis_authorized=False,
                  T2_authorized=False, tasks=['T3'], max_model_calls=24, automatic_analysis=False,
                  await_user_completion_feedback_before_analysis=True, parent_study_sha256=sha(PLAN / 'study_freeze_manifest.json'))
    validate_jobs(jobs, config)
    save('execution_config.json', config)
    worker_paths = [OUT / n for n in ('jobs_frozen.jsonl', 'public_targets.jsonl', 'input_token_measurements.jsonl', 'execution_config.json')]
    worker_paths += [ROOT / n for n in ('scripts/run_contribution4b_t3_worker24.py',
        'scripts/contribution4b_execution_common.py', 'scripts/oracle4b_resources.py', 'src/answer_protocol.py')]
    collection_paths = worker_paths + [OUT / n for n in ('evaluation_plan_frozen.json', 'model_identity_frozen.json',
        'model_show_frozen.json', 'offline_fixture_checks.json')]
    collection_paths += [ROOT / n for n in ('scripts/supervise_contribution4b_t3_24.py',
        'scripts/launch_contribution4b_t3_24.py', 'tests/test_contribution4b_t3_collection.py')]
    collection_paths += [DIRECTIVE, PLAN / 'study_freeze_manifest.json', PLAN / 'phase1_t3_job_ids24.json', PLAN / 'paused_t2_job_ids24.json']
    save('execution_seal.json', dict(sealed_at=stamp(), active_model_calls=24, tasks=['T3'], T2_calls=0,
        parent_study_sha256=sha(PLAN / 'study_freeze_manifest.json'),
        worker_guard_hashes={p.relative_to(ROOT).as_posix(): sha(p) for p in worker_paths},
        collection_input_hashes={p.relative_to(ROOT).as_posix(): sha(p) for p in collection_paths},
        frozen_payloads_and_order_unchanged=True, scoring_and_thresholds_unchanged=True,
        gold_parsed=False, automatic_analysis=False, analysis_authorized=False,
        analysis_requires='User observes completion and subsequently requests analysis', directive_sha256=sha(DIRECTIVE)))
    save('execution_authorization.json', dict(enabled=True, max_model_calls=24, tasks=['T3'], model='qwen3:4b',
        model_digest=config['model_digest'], recorded_at=stamp(), directive=DIRECTIVE.relative_to(ROOT).as_posix(),
        T2_authorized=False, analysis_authorized=False, automatic_analysis=False,
        automatic_retry=False, automatic_replay=False, generation_warmup=False, other_queues_enabled=False,
        close_after_collection=True, await_user_completion_feedback=True))
    save('analysis_hold.json', dict(analysis_authorized=False, automatic_analysis=False, T2_authorized=False,
        await_user_completion_feedback=True, at=stamp(), focus_after_future_authorization=[
            '综合收益准确率及配对修复/退化', '规则漏记与重复记账', '主体绑定与规则作用域',
            '耗时、实际Token及截断', '逐题证据核验实际表示；不从提示要求推断使用了贡献表']))
    state = OUT / 'state_history_before_launch'
    state.mkdir()
    entry = '''# qwen3_4b_rule_contribution_v1 AUTHORIZED T3-24 / COLLECTION ONLY / T2 PAUSED

最新明确授权docs/USER_4B_RULE_CONTRIBUTION_T3_EXECUTION_DIRECTIVE_20261225.md。仅运行原冻结12道T3的D0/C1共24次4B新调用，提示/选题/model digest/采样/顺序/8192预算/评价标准不变。原48份候选禁用文件保留，独立执行results/qwen3_4b_rule_contribution_v1/execution_t3_24；实时PROGRESS.md、execution_progress.json及raw pending/received为准。无生成warmup、重试、重放或中途Gold评分，故障即停。24次后关闭专属服务与执行授权；analysis_authorized=false，必须等待用户观测结束后另行要求分析，不自动生成报告。T2对应24次继续暂停，不自动扩大或恢复历史队列。以后按逐题证据检查准确率、漏记/重复、绑定/作用域、正确题退化及成本，不因提示要求贡献表就认定实际使用。启动后Codex结束本轮。

---

'''
    for name in ('AGENTS.md', 'docs/DECISIONS.md', 'docs/EXPERIMENT_LOG.md', 'docs/PROJECT_STATE.md'):
        p = ROOT / name
        old = p.read_bytes()
        (state / p.name).write_bytes(old)
        p.write_bytes(entry.encode('utf-8') + old)
    progress(status='launching', note='T3_ONLY24; exit root turn after start; wait user feedback before analysis')
    with (OUT / 'supervisor_stdout.log').open('ab') as stdout, (OUT / 'supervisor_stderr.log').open('ab') as stderr:
        process = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', str(ROOT / 'scripts/supervise_contribution4b_t3_24.py')],
            cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
    save('supervisor_start.json', dict(pid=process.pid, started_at=stamp(), scope='T3_ONLY24', analysis_authorized=False,
                                     T2_authorized=False, stop_root_turn_after_start=True))
    print(json.dumps(dict(supervisor_pid=process.pid, planned_model_calls=24, T2_calls=0,
        analysis_authorized=False, progress=str(OUT / 'PROGRESS.md')), ensure_ascii=False))


if __name__ == '__main__':
    main()
