"""Isolated 72-call run; no automatic analysis or old queue activation."""
from pathlib import Path
from scripts.coverage_execution_common import stamp,read,jl,sha,digest,atomic
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'results/atomic_rule_knowledge_v11';OUT=PLAN/'execution72'
METHODS=('B0','B1','M')
def save(n,x):atomic(OUT/n,x)
def verify_candidate():
    m=read(PLAN/'candidate_manifest.json')
    assert m['calls']==72 and m['methods']==list(METHODS) and m['sampling_seed']==20261216
    assert all(sha(ROOT/p)==h for p,h in m['files'].items()),'Candidate drift'
    return m
def progress(**kw):
    p=OUT/'execution_progress.json';d=read(p) if p.exists() else dict(received=0,model_attempts=0,target=72,status='preparing',current_job=None)
    d.update(kw,updated_at=stamp());save('execution_progress.json',d)
    (OUT/'PROGRESS.md').write_text('# 原子规则知识增强72次实时进度\n\n'+f"状态：{d['status']}\n\n已收到 {d['received']}/72；已尝试 {d['model_attempts']}/72；当前 {d.get('current_job')}\n\nUTC更新：{d['updated_at']}\n\n"+f"分组：{d.get('received_by_method',{})}；服务停止：{d.get('service_stopped',False)}\n\n"+'以raw pending/received为准。不读取Gold或中途评分，无生成warmup、重试与重放；四道弃配保留。完成后关闭服务及授权，等待用户报告指令。其他队列关闭。pause.requested在请求边界生效。\n',encoding='utf8')
    return d
