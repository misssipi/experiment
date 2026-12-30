"""Dedicated collection-only4B24 state. Analysis waits for user feedback."""
from pathlib import Path
from scripts.coverage_execution_common import stamp,read,jl,sha,digest,atomic

ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'results/staged_reasoning_oracle_4b_v1'
OUT=PLAN/'execution24'
METHODS=('B0','O1')


def save(name,value):atomic(OUT/name,value)


def verify_candidate():
    manifest=read(PLAN/'freeze_manifest.json')
    assert manifest['planned_new4b_calls']==24 and manifest['planned_new17b_calls']==0
    assert all(sha(PLAN/p)==h for p,h in manifest['files'].items()),'Candidate drift'
    assert all(sha(ROOT/p)==h for p,h in manifest['code'].items()),'Frozen source drift'
    return manifest


def progress(**kwargs):
    path=OUT/'execution_progress.json'
    state=read(path) if path.exists() else dict(received=0,model_attempts=0,target=24,status='preparing',current_job=None)
    state.update(kwargs,updated_at=stamp());save('execution_progress.json',state)
    (OUT/'PROGRESS.md').write_text('# Qwen3-4B Oracle24实时采集进度\n\n'
        +f"状态：{state['status']}\n\n已收到 {state['received']}/24；已尝试 {state['model_attempts']}/24；当前 {state.get('current_job')}\n\n"
        +f"分组：{state.get('received_by_method',{})}；服务停止：{state.get('service_stopped',False)}\n\nUTC更新：{state['updated_at']}\n\n"
        +'以raw pending/received为准。无生成warmup、重试、重放或中途Gold评分。24次后关闭服务与授权；等待用户反馈完成后才分析/报告。启动后Codex结束本轮，不启动其他增强方法，不恢复历史队列。pause.requested在请求边界生效。\n',encoding='utf8')
    return state
