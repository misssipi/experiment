"""Dedicated T3-only collection state; no scoring or analysis dispatch."""
import hashlib
import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'results/qwen3_4b_rule_contribution_v1'
OUT = PLAN / 'execution_t3_24'
PORT = 11435
METHODS = ('D0', 'C1')
DIRECTIVE = ROOT / 'docs/USER_4B_RULE_CONTRIBUTION_T3_EXECUTION_DIRECTIVE_20261225.md'


def stamp():
    return datetime.now(timezone.utc).isoformat()


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def jl(p):
    return [json.loads(s) for s in Path(p).read_text(encoding='utf-8').splitlines() if s.strip()]


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def atomic(path, value):
    path = Path(path)
    tmp = path.with_name(path.name + f'.{threading.get_ident()}.{time.time_ns()}.tmp')
    with tmp.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
        stream.flush()
        import os
        os.fsync(stream.fileno())
    for index in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if index == 9:
                raise
            time.sleep(.05)


def save(name, value):
    atomic(OUT / name, value)


def verify_candidate():
    manifest = read(PLAN / 'study_freeze_manifest.json')
    assert manifest['frozen_total_calls'] == 48 and manifest['first_stage_planned_calls'] == 24
    assert manifest['paused_T2_calls'] == 24 and manifest['execution_authorized'] is False
    assert all(sha(PLAN / p) == h for p, h in manifest['files'].items()), 'Study artifact drift'
    assert all(sha(ROOT / p) == h for p, h in manifest['sources'].items()), 'Study source drift'
    jobs = jl(PLAN / 'jobs_frozen_disabled48.jsonl')
    selected = read(PLAN / 'phase1_t3_job_ids24.json')
    assert [j['job_id'] for j in jobs[:24]] == selected
    assert all(j['task'] == 'T3' for j in jobs[:24])
    assert all(j['task'] == 'T2' for j in jobs[24:])
    return manifest


def validate_jobs(jobs, config):
    assert len(jobs) == 24 and len({j['job_id'] for j in jobs}) == 24
    assert len({j['sample_id'] for j in jobs}) == 12
    assert all(j['task'] == 'T3' and j['phase'] == 'stage1_T3' for j in jobs)
    assert {j['method'] for j in jobs} == set(METHODS)
    for i, j in enumerate(jobs):
        assert j['sequence'] == i + 1 and j['position_in_pair'] == i % 2 + 1
        p = j['payload']
        assert digest(p) == j['payload_sha256']
        assert p['model'] == 'qwen3:4b' and p['think'] is True and p['stream'] is False
        assert p['options'] == config['options'] and p['keep_alive'] == '30m'
        assert j['model_digest'] == config['model_digest']
        assert [m['role'] for m in p['messages']] == ['system', 'user']
        assert set(json.loads(p['messages'][1]['content'])) == {
            'natural_language_rules', 'game_state', 'question', 'participants', 'public_constraints', 'answer_format'}
    for a, b in zip(jobs[::2], jobs[1::2]):
        assert a['sample_id'] == b['sample_id'] and a['method'] != b['method']


def close_authorization(reason):
    path = OUT / 'execution_authorization.json'
    if path.exists():
        auth = read(path)
        auth.update(enabled=False, closed_at=stamp(), close_reason=reason, analysis_authorized=False)
        save('execution_authorization.json', auth)


def progress(**kwargs):
    path = OUT / 'execution_progress.json'
    state = read(path) if path.exists() else dict(received=0, model_attempts=0, target=24, status='preparing', current_job=None)
    state.update(kwargs, updated_at=stamp(), analysis_authorized=False, T2_status='PAUSED')
    save('execution_progress.json', state)
    (OUT / 'PROGRESS.md').write_text(
        '# 4B编号贡献表 T3首阶段24次采集进度\n\n'
        f"状态：{state['status']}\n\n已收到 {state['received']}/24；已尝试 {state['model_attempts']}/24；当前 {state.get('current_job')}\n\n"
        f"分组接收：{state.get('received_by_method', {})}；服务停止：{state.get('service_stopped', False)}\n\n"
        f"UTC更新：{state['updated_at']}\n\n"
        '以raw pending/received为准。仅按冻结顺序采集T3；T2的24次继续暂停。'
        '无生成warmup、重试、历史响应重放或中途Gold评分。24次结束后关闭专属服务及执行授权。'
        '分析授权保持false，等待用户观测完成状态后另行要求分析；不因提示要求简表就认定实际使用。'
        'pause.requested在请求边界生效。\n', encoding='utf-8')
    return state
