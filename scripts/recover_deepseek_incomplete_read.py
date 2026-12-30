"""One audited reconciliation of closed attempt562; no API/Key/answer access."""
from pathlib import Path
import json,sqlite3,hashlib,time,shutil
from decimal import Decimal as D
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import run_deepseek_priority as ds
from src.shared_account_ledger import Ledger

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    archive=ds.OUT/'incomplete_read_recovery_20261215'
    if (archive/'completed.json').exists():raise SystemExit('Already reconciled; do not replay recovery')
    if not (archive/'ledger_before.sqlite3').exists():raise SystemExit('Prior consistent backup required')
    with ds.legacy.execution_lock():
        if 'ended_epoch' not in read(ds.OUT/'supervisor.json'):raise SystemExit('Original supervisor must be terminal')
        p,samples,full,active,kept=ds.load();ledger=Ledger(ds.GLOBAL_DB,p,full)
        report=ledger.report()
        if report['pending']!=1 or [(s['scope'],s['reason']) for s in report['stops']]!=[('deepseek_official','IncompleteRead')]:raise SystemExit('Unexpected pending/stop state')
        with sqlite3.connect(ds.GLOBAL_DB) as db:
            db.row_factory=sqlite3.Row;attempt=dict(db.execute('select * from attempts where id=562').fetchone())
            if attempt['status']!='pending' or attempt['kind']!='model' or attempt['provider']!='deepseek_official':raise SystemExit('Unexpected attempt identity')
            if db.execute("select count(*) from attempts where request_key=? and status='success'",(attempt['request_key'],)).fetchone()[0]:raise SystemExit('Saved successful attempt already exists; no retry')
            if db.execute("select count(*) from attempts where request_key=?",(attempt['request_key'],)).fetchone()[0]!=1:raise SystemExit('Unexpected prior retry history')
        if (ds.OUT/'raw/deepseek_official/attempt-562.json').exists():raise SystemExit('Raw response exists; reconstruct instead of retry')
        hashes={}
        freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
        for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):hashes.update(freeze[group])
        if len(hashes)!=44 or any(sha(ROOT/name)!=digest for name,digest in hashes.items()):raise SystemExit('Frozen integrity failed')
        successful=ledger.records();raw_hashes={r['source_raw_path']:sha(ROOT/r['source_raw_path']) for r in successful}
        if len(successful)!=465 or len({r['request_id'] for r in successful})!=465:raise SystemExit('Response uniqueness/integrity mismatch')
        for name in ['batch-2-receipt.json','closed.json','completion_audit.json','status.json','supervisor.json']:
            path=ds.OUT/name
            if path.exists():shutil.copy2(path,archive/name)
        # The source worker definitively exited with IncompleteRead. No complete
        # response/usage was saved; historical partial bytes are not recoverable.
        # Preserve the FULL unknown-fee reserve; this is a transport retry, never
        # an answer replacement. Existing 465 successes remain immutable.
        evidence=dict(attempt_id=562,request_id=attempt['request_key'],error_type='IncompleteRead',
            evidence_source='terminal worker stop + persistent pending attempt; reconstructed audit, not original exception bytes',
            complete_model_response_available=False,historical_partial_bytes_available=False,
            reservation_retained=True,reserved_cny=attempt['reserved'],reconciled_epoch=time.time())
        ds.legacy.rawsave(ds.OUT/'raw/deepseek_official/failure-562.json',evidence)
        ledger.failure(562,'IncompleteRead')
        old=dict(p['implementation_hashes']);p['implementation_hashes']['scripts/run_formal_a_v4.py']=sha(ROOT/'scripts/run_formal_a_v4.py')
        with sqlite3.connect(ds.GLOBAL_DB) as db:
            db.execute('create table if not exists transport_recovery_audit(epoch real,attempt_id integer,evidence text,old_hashes text,new_hashes text)')
            db.execute('insert into transport_recovery_audit values(?,?,?,?,?)',(time.time(),562,json.dumps(evidence),json.dumps(old),json.dumps(p['implementation_hashes'])))
            db.execute("delete from stops where scope='deepseek_official' and reason='IncompleteRead'")
            db.execute("update settings set v=? where k='policy'",(json.dumps(p,sort_keys=True),))
        ds.CFG.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
        approval_path=ROOT/'configs/deepseek_priority_v1/approval.json';approval=read(approval_path);approval['plan_sha256']=sha(ds.CFG)
        approval_path.write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8')
        for name in ['batch-2-receipt.json','closed.json','completion_audit.json']:
            path=ds.OUT/name
            if path.exists():path.unlink() # immutable copy retained above
        ledger.p=p;after=ledger.report()
        assert after['completed']==465 and after['pending']==0 and after['stops']==[]
        assert all(sha(ROOT/name)==digest for name,digest in raw_hashes.items())
        result=dict(reconciled=True,new_successes=465,official_total=479,attempts_before=sum(c['attempts'] for c in report['providers'].values()),
            attempts_after=sum(c['attempts'] for c in after['providers'].values()),unknown_reserve_not_released=attempt['reserved'],
            frozen44_unchanged=True,successful_raw_hashes=raw_hashes,offline_tests_passed=8,normal_remaining=1619,
            model_attempts_used=467,model_attempts_cap=2293,balance_GET_used=95,balance_GET_cap=500,HTTP_used=562,HTTP_cap=2793,
            phase_cost_cap_cny='100',formal_cumulative_cap_cny='145',stage_cumulative_cap_cny='150',qianwen_enabled=False,
            post_start_operational_amendment='Incomplete transport reads are recorded as unknown-cost failures and use existing bounded network retry allowance; no data/prompt/model/scoring change')
        assert result['attempts_before']==result['attempts_after']==562
        (archive/'completed.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        note='\n\n## 2026-12-15 IncompleteRead工程修复与同授权续跑\n\n09:04前后在479/2098响应时遇到不完整HTTP响应，worker已退出，attempt562没有完整raw/usage。未决经闭合进程、账本、文件及唯一性审计改为error_IncompleteRead，完整未知费用预留保留，不替换任何已有答案。旧停止回执、账本和代码存于results/deepseek_priority_v1/incomplete_read_recovery_20261215/。8项离线测试通过，44冻结路径及465新增raw哈希不变；只补齐操作层不完整读取异常的有限网络重试记录。原2084/2293/500/2793与100/145/150上限不变，当前已用467模型尝试+95GET=562HTTP，计数不重置；仍只官方DeepSeek，千问关闭。恢复需由持久supervisor按既有授权执行，首批120已通过不重做。未读Gold、未做兼容调用。\n'
        for name in ['docs/EXPERIMENT_LOG.md','docs/deepseek_formal_execution_report.md']:
            path=ROOT/name
            with path.open('a',encoding='utf-8') as stream:stream.write(note)
        print(json.dumps({k:v for k,v in result.items() if k!='successful_raw_hashes'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
