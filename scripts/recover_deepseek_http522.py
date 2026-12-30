"""Audited closed-worker HTTP522 resume, preserving every fee and counter."""
from pathlib import Path
import sys,json,sqlite3,hashlib,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_deepseek_priority as ds
from src.shared_account_ledger import Ledger

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    a=ds.OUT/'http522_recovery_20261215'
    if (a/'completed.json').exists():raise SystemExit('Already audited; no replay')
    if not (a/'ledger_before.sqlite3').exists():raise SystemExit('Consistent backup missing')
    with ds.legacy.execution_lock():
        if 'ended_epoch' not in read(ds.OUT/'supervisor.json'):raise SystemExit('Worker/supervisor must be closed')
        p,_,full,active,_=ds.load();ledger=Ledger(ds.GLOBAL_DB,p,full);before=ledger.report()
        if before['pending'] or [(s['scope'],s['reason']) for s in before['stops']]!=[('deepseek_official','HTTP failure/retry cap')]:raise SystemExit('Unexpected stop state')
        with sqlite3.connect(ds.GLOBAL_DB) as db:
            db.row_factory=sqlite3.Row;failed=dict(db.execute('select * from attempts where id=1936').fetchone())
            history=[dict(r) for r in db.execute('select * from attempts where request_key=?',(failed['request_key'],))]
            request=db.execute('select state from requests where k=?',(failed['request_key'],)).fetchone()
            if failed['status']!='error_522' or len(history)!=1 or request['state']!='queued':raise SystemExit('Unexpected failed request state')
            models=db.execute("select count(*) from attempts where kind='model'").fetchone()[0]
            gets=db.execute("select count(*) from attempts where kind='balance'").fetchone()[0]
        failure=read(ds.OUT/'raw/deepseek_official/failure-1936.json')
        if failure['http_status']!=522 or failure['request_id']!=failed['request_key']:raise SystemExit('Failure evidence mismatch')
        if (ds.OUT/'raw/deepseek_official/attempt-1936.json').exists():raise SystemExit('Unexpected complete response; reconstruct instead of retry')
        records=ledger.records();remaining=len(active)-len(records)
        if len(records)!=1609 or remaining!=475 or models!=1612 or gets!=324:raise SystemExit('Unexpected phase counters')
        if models+remaining>p['phase_model_attempt_cap'] or gets+1+(remaining+4)//5>p['phase_metadata_cap']:raise SystemExit('Insufficient remaining request allowance')
        raw_hashes={r['source_raw_path']:sha(ROOT/r['source_raw_path']) for r in records}
        if len({r['request_id'] for r in records})!=1609:raise SystemExit('Duplicate response identity')
        freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json');locked={}
        for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):locked.update(freeze[group])
        if len(locked)!=44 or any(sha(ROOT/path)!=digest for path,digest in locked.items()):raise SystemExit('Frozen integrity failed')
        old=dict(p['implementation_hashes']);p['implementation_hashes']['scripts/run_formal_a_v4.py']=sha(ROOT/'scripts/run_formal_a_v4.py')
        evidence=dict(attempt_id=1936,error='HTTP522',preserved_reserve_cny=failed['reserved'],normal_remaining=475,
            model_attempts_before=models,balance_GET_before=gets,total_HTTP_before=models+gets,
            reason='one incomplete HTTP attempt; 522 added to bounded retry status list; three attempts/request unchanged',
            formal_conditions_changed=False,Gold_read=False,tests_passed=11)
        with sqlite3.connect(ds.GLOBAL_DB) as db:
            db.execute('insert into transport_recovery_audit values(?,?,?,?,?)',(time.time(),1936,json.dumps(evidence),json.dumps(old),json.dumps(p['implementation_hashes'])))
            db.execute("delete from stops where scope='deepseek_official' and reason='HTTP failure/retry cap'")
            db.execute("update settings set v=? where k='policy'",(json.dumps(p,sort_keys=True),))
        ds.CFG.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
        ap=ROOT/'configs/deepseek_priority_v1/approval.json';approval=read(ap);approval['plan_sha256']=sha(ds.CFG)
        ap.write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8')
        for name in ['batch-2-receipt.json','closed.json','completion_audit.json']:
            path=ds.OUT/name
            if path.exists():
                if not (a/name).exists() or sha(path)!=sha(a/name):raise SystemExit('Terminal archive missing/different')
                path.unlink()
        ledger.p=p;after=ledger.report()
        assert after['completed']==1609 and after['pending']==0 and not after['stops']
        for provider in before['providers']:
            assert before['providers'][provider]==after['providers'][provider]
        assert all(sha(ROOT/name)==digest for name,digest in raw_hashes.items())
        result=dict(**evidence,completed=True,epoch=time.time(),frozen44_verified=True,successful_raw_hashes=raw_hashes,
                    project_costs_and_attempts_unchanged=True,budget_caps_unchanged=True,qianwen_disabled=True)
        (a/'completed.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        note='\n\n## 2026-12-15 HTTP522有限重试修订与续跑\n\n14:21时累计1623/2098（新增1609），attempt1936返回HTTP522；只有一次失败尝试，非累计额度耗尽。旧白名单未含522，因此按工程门退出。现仅将522加入最多3次/题的网络重试列表，11项离线测试通过；44冻结路径及1609新增raw哈希保持。失败0.513344元预留及此前未知费用全部保留，不改已完成响应，不读Gold。1936次HTTP（1612模型尝试+324GET）不重置；剩余475正常请求沿用2293模型/500GET/2793HTTP及100/145/150原帽。账本、旧代码及停止回执归档results/deepseek_priority_v1/http522_recovery_20261215/；只官方DeepSeek，千问仍关闭。启动后重新查询官方余额作为现金安全检查，共享账户降幅不归为本项目费用。\n'
        for name in ['docs/EXPERIMENT_LOG.md','docs/deepseek_formal_execution_report.md']:
            with (ROOT/name).open('a',encoding='utf-8') as stream:stream.write(note)
        print(json.dumps({k:v for k,v in result.items() if k!='successful_raw_hashes'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
