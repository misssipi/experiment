"""Dedicated 192-attempt target-anchor execution; never opens old queues."""
import hashlib,json,threading,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'results/coverage_mechanism_review_v1'
CANDIDATE=PARENT/'anchor_candidate'
OUT=ROOT/'results/target_anchor_pilot_v1/execution192'
METHODS=('G1_ORIGINAL','G1_ANCHORED')
SEEDS=(20261216,20261223)
def stamp():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def jl(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def atomic(p,data):
    tmp=p.with_name(p.name+'.'+str(threading.get_ident())+'.'+str(time.time_ns())+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
    for i in range(20):
        try:tmp.replace(p);return
        except PermissionError:
            if i==19:raise
            time.sleep(.05)
def save(n,data):atomic(OUT/n,data)
def progress_text(d):
    eta=d.get('estimated_remaining_seconds');eta_text=f'{eta/3600:.2f} 小时' if eta is not None else '尚无估计'
    cap=d.get('target',48)
    text=(f"# 目标状态锚定预实验实时进度\n\n状态：{d['status']}\n\n"
          f"本批已收到：{d.get('received',0)} / {cap}\n\n本批已尝试：{d.get('model_attempts',0)} / {cap}；自动重试：0\n\n"
          f"完整冻结计划：192次；本批仅seed20261216/重复1/24题两方法，共48次，到限关服务暂停。其余144次保留且不自动执行。\n\n"
          f"当前任务：{d.get('current_job') or '无'}\n\n更新时间（UTC）：{d.get('updated_at',stamp())}\n\n"
          f"预计剩余：{eta_text}（仅已完成耗时代理，解码长度可能变化）\n\n"
          f"方法接收数：{d.get('received_by_method',{})}\n\n服务已停止：{d.get('service_stopped',False)}\n\n"
          f"备注：{d.get('note','采集期间不读目标参考、不比较成绩。')}\n\n"
          "原始记录见raw/；本批结束写pause_receipt.json，不提前按部分结果分析Gold。完整192报告需后续单独确认剩余任务。\n"
          "暂停：在本目录创建pause.requested；在请求边界停止，不自动恢复或重放。\n")
    p=OUT/'PROGRESS.md';tmp=p.with_suffix('.md.tmp');tmp.write_text(text,encoding='utf-8');tmp.replace(p)
def update_progress(**updates):
    p=OUT/'execution_progress.json';d=read(p) if p.exists() else dict(status='preparing',received=0,target=48,planned_total=192,model_attempts=0,current_job=None)
    d.update(updates,updated_at=stamp());save('execution_progress.json',d);progress_text(d);return d
def verify_candidate():
    for p in (PARENT/'review_manifest.json',CANDIDATE/'candidate_manifest.json'):
        assert all(sha(ROOT/n)==h for n,h in read(p)['files'].items()),f'Frozen input drift: {p}'
    addon=read(PARENT/'candidate_review_addendum.json')
    assert sha(CANDIDATE/'candidate_manifest.json')==addon['candidate_manifest_sha256']
    assert sha(ROOT/'src/answer_protocol.py')==addon['scoring_sha256']
    assert read(CANDIDATE/'validation_protocol.json')['seeds']==list(SEEDS)
def analysis_gate():
    assert read(OUT/'collection_complete.json')['received']==192
    assert read(OUT/'worker_exit.json')['exit_code']==0 and not (OUT/'worker.lock').exists()
    assert read(OUT/'runtime_shutdown.json')['stopped'] is True
    assert not read(OUT/'execution_authorization.json')['enabled']
    seal=read(OUT/'execution_seal.json')
    assert all(sha(ROOT/p)==h for p,h in seal['analysis_input_hashes'].items())
    jobs=jl(OUT/'jobs_frozen.jsonl');assert len(jobs)==192 and len(list((OUT/'raw').glob('*.json')))==192
    for j in jobs:
        r=read(OUT/'raw'/(j['job_id']+'.json'))
        assert r['status']=='received' and r['attempt']==1 and r['payload']==j['payload']
        assert digest(r['payload'])==j['payload_sha256']==r['payload_sha256']
    return jobs
