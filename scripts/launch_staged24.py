"""Launch only the explicitly authorized frozen24; analysis after shutdown."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.staged_execution_common import OUT, PLAN, read, jl, sha, save, stamp, verify_candidate, progress


def main():
    OUT.mkdir(exist_ok=True)
    assert not any((OUT/n).exists() for n in ('supervisor_start.json', 'launch_receipt.json', 'worker.lock', 'supervisor.lock')), 'No replay'
    assert not (OUT/'raw').exists() or not list((OUT/'raw').glob('*.json'))
    verify_candidate()
    protected = read(PLAN/'preservation_before.json')
    assert all(sha(ROOT/p) == h for p,h in protected.items() if p != 'AGENTS.md'), 'Historical drift before launch'
    save('history_preservation_prelaunch.json', dict(protected_paths=len(protected)-1, all_hashes_match=True, checked_at=stamp()))
    result = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_staged_execution24.py', '-v'],
                            cwd=ROOT, capture_output=True, text=True, encoding='utf8')
    (OUT/'offline_fixture_results.txt').write_text(result.stdout+result.stderr, encoding='utf8')
    save('offline_fixture_checks.json', dict(exit_code=result.returncode, mock_transport=True, model_calls=0))
    assert result.returncode == 0, result.stderr
    for source, dest in [('jobs_frozen_disabled24.jsonl', 'jobs_frozen.jsonl'), ('public_targets12.jsonl', 'public_targets.jsonl'),
                         ('input_token_measurements24.jsonl', 'input_token_measurements.jsonl'), ('evaluation_plan_frozen.json', 'evaluation_plan_frozen.json')]:
        (OUT/dest).write_bytes((PLAN/source).read_bytes())
    cfg = read(PLAN/'experiment_config_disabled.json')
    cfg.update(enabled=True, readiness=True, execution_authorized=True, approval='USER_EXPLICIT_ORACLE24_EXECUTION_AND_ANALYSIS_20261224')
    save('execution_config.json', cfg)
    directive = ROOT/'docs/USER_STAGED_ORACLE_EXECUTION_DIRECTIVE_20261224.md'
    worker = [OUT/n for n in ('jobs_frozen.jsonl', 'public_targets.jsonl', 'input_token_measurements.jsonl', 'execution_config.json')]
    worker += [ROOT/n for n in ('scripts/run_staged_worker24.py', 'scripts/staged_execution_common.py', 'scripts/coverage_execution_common.py', 'src/answer_protocol.py')]
    analysis = worker + [OUT/'evaluation_plan_frozen.json', ROOT/'scripts/supervise_staged24.py', ROOT/'scripts/launch_staged24.py',
                         ROOT/'tests/test_staged_execution24.py', directive, PLAN/'offline_reference/gold12.jsonl']
    save('execution_seal.json', dict(sealed_at=stamp(), active_calls=24, parent_candidate_sha256=sha(PLAN/'freeze_manifest.json'),
        worker_guard_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in worker},
        analysis_input_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in analysis},
        target_gold_parsed=False, directive_sha256=sha(directive), automatic_analysis=False))
    save('execution_authorization.json', dict(enabled=True, max_model_calls=24, recorded_at=stamp(), directive=str(directive.relative_to(ROOT)),
        automatic_retry=False, automatic_replay=False, analysis_authorized_after_shutdown=True, other_queues_enabled=False))
    agents = ROOT/'AGENTS.md'
    before = agents.read_bytes()
    (OUT/'AGENTS_before_launch.md').write_bytes(before)
    header = ('# staged_reasoning_oracle_v1 AUTHORIZED24 / COLLECT THEN ANALYZE\n\n'
        '用户已审12对提示并明确授权冻结24次执行和完成后分析，最新指令docs/USER_STAGED_ORACLE_EXECUTION_DIRECTIVE_20261224.md。'
        '候选原件/hash保持，独立execution24执行；选题/快照/payload/digest/采样/seed20261216/顺序/净增>=3及协议门不变。'
        '无生成warmup、重试、重放和中途Gold评分。以execution24/PROGRESS.md及raw pending/received为准。'
        '采集结束关闭服务与授权，再全部24份对称全文审查及配对分析。完成即停，真实两阶段及历史暂停队列不启动。\n\n---\n\n')
    agents.write_bytes(header.encode('utf8')+before)
    progress(status='launching', note='24 fresh frozen requests; post-shutdown analysis explicitly authorized')
    with (OUT/'supervisor_stdout.log').open('ab') as stdout, (OUT/'supervisor_stderr.log').open('ab') as stderr:
        process = subprocess.Popen([sys.executable, '-X', 'utf8', str(ROOT/'scripts/supervise_staged24.py')], cwd=ROOT,
            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
    save('supervisor_start.json', dict(pid=process.pid, started_at=stamp(), scope_calls=24))
    print(json.dumps(dict(supervisor_pid=process.pid, planned_calls=24, progress=str(OUT/'PROGRESS.md'))))


if __name__ == '__main__':
    main()
