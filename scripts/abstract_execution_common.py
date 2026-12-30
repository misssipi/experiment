"""Isolated 48-call abstract-Top1 execution and post-collection analysis gates."""
import json,threading,time
from pathlib import Path
from scripts.coverage_execution_common import stamp,read,jl,sha,digest,atomic
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'results/abstract_fewshot_v11';OUT=PLAN/'execution48'
METHODS=('J0_ORIGINAL_TOP1','J1_ABSTRACT_BRANCH_TOP1')
def save(n,x):atomic(OUT/n,x)
def progress(**kw):
    p=OUT/'execution_progress.json';d=read(p) if p.exists() else dict(status='preparing',received=0,target=48,model_attempts=0,current_job=None)
    d.update(kw,updated_at=stamp());save('execution_progress.json',d)
    eta=d.get('estimated_remaining_seconds');eta_text=f'{eta/3600:.2f}小时' if eta is not None else '尚无估计'
    text=(f"# 抽象Few-shot V1.1 Top-1实时进度\n\n状态：{d['status']}\n\n"
          f"已接收：{d.get('received',0)}/48；已尝试：{d.get('model_attempts',0)}/48；自动重试0。\n\n"
          f"当前任务：{d.get('current_job') or '无'}\n\n预计剩余：{eta_text}（完成任务均值代理，非保证）。\n\n"
          f"方法接收数：{d.get('received_by_method',{})}\n\nUTC更新：{d['updated_at']}\n\n"
          f"服务已停止：{d.get('service_stopped',False)}\n\n备注：{d.get('note','采集期间不读取目标答案，不比较成绩。')}\n\n"
          "仅本轮48次，原24题、两个方法各1例、seed20261216；其他暂缓实验关闭。\n\n"
          "raw/保留pending/received与完整响应。创建本目录pause.requested可在请求边界暂停，不自动重试或恢复。\n")
    tmp=OUT/'PROGRESS.md.tmp';tmp.write_text(text,encoding='utf-8');tmp.replace(OUT/'PROGRESS.md');return d
def verify_candidate():
    m=read(PLAN/'candidate_manifest.json')
    assert all(sha(ROOT/p)==h for p,h in m['files'].items()),'Frozen candidate drift'
    assert m['calls']==48 and m['examples_per_arm']==1 and m['sampling_seed']==20261216
    assert list(METHODS)==m['methods'] and sha(ROOT/'src/answer_protocol.py')==m['scoring_sha256']
    return m
def analysis_gate():
    assert read(OUT/'collection_complete.json')['received']==48
    assert read(OUT/'worker_exit.json')['exit_code']==0 and not (OUT/'worker.lock').exists()
    assert read(OUT/'runtime_shutdown.json')['stopped'] and not read(OUT/'execution_authorization.json')['enabled']
    s=read(OUT/'execution_seal.json');assert all(sha(ROOT/p)==h for p,h in s['analysis_input_hashes'].items())
    jobs=jl(OUT/'jobs_frozen.jsonl');assert len(jobs)==48 and len(list((OUT/'raw').glob('*.json')))==48
    for j in jobs:
        r=read(OUT/'raw'/(j['job_id']+'.json'))
        assert r['status']=='received' and r['attempt']==1 and r['payload']==j['payload']
        assert digest(r['payload'])==j['payload_sha256']==r['payload_sha256']
    return jobs
