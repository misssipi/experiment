"""Helpers for the explicitly authorized 24-call Oracle diagnosis only."""
from pathlib import Path
from scripts.coverage_execution_common import stamp, read, jl, sha, digest, atomic

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'results/staged_reasoning_oracle_v1'
OUT = PLAN/'execution24'
METHODS = ('B0', 'O1')


def save(name, obj):
    atomic(OUT/name, obj)


def verify_candidate():
    manifest = read(PLAN/'freeze_manifest.json')
    assert manifest['planned_calls'] == 24
    assert all(sha(PLAN/p) == h for p, h in manifest['files'].items()), 'Frozen candidate drift'
    assert all(sha(ROOT/p) == h for p, h in manifest['code'].items()), 'Frozen code drift'
    return manifest


def progress(**kwargs):
    path = OUT/'execution_progress.json'
    state = read(path) if path.exists() else dict(received=0, model_attempts=0, target=24, status='preparing', current_job=None)
    state.update(kwargs, updated_at=stamp())
    save('execution_progress.json', state)
    (OUT/'PROGRESS.md').write_text('# Oracle诊断24次实时进度\n\n'
        +f"状态：{state['status']}\n\n已收到 {state['received']}/24；已尝试 {state['model_attempts']}/24；当前 {state.get('current_job')}\n\n"
        +f"分组：{state.get('received_by_method', {})}；服务停止：{state.get('service_stopped', False)}\n\nUTC更新：{state['updated_at']}\n\n"
        +'以raw pending/received为准。无生成warmup、重试、重放及中途Gold评分。采集结束关闭服务与授权，再独立分析；本轮分析完成即停，不启动真正两阶段实验，不恢复旧队列。pause.requested在请求边界生效。\n', encoding='utf8')
    return state
