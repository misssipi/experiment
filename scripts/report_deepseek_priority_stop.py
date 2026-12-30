"""Close and document a real pre-request financial stop, preserving authorization."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone,timedelta
from contextlib import closing
import hashlib,json,sqlite3,sys,shutil,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'results/deepseek_priority_v1';CFG=ROOT/'configs/deepseek_priority_v1'
DB=ROOT/'results/formal_a_v4/calls.sqlite3'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    a=read(OUT/'startup_audit.json');p=read(CFG/'plan.json');test=read(ROOT/'results/deepseek_priority_preflight/tests.json')
    assert a['prewindow_change_cny']=='17.91' and a['official_balance_cny']=='238.44' and test['passed']
    with closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)) as db:
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        assert db.execute("select count(*) from attempts where kind='model'").fetchone()[0]==0
        assert db.execute("select count(*) from attempts where status='pending'").fetchone()[0]==0
        attempts=[dict(id=r[0],provider=r[1],kind=r[2],status=r[3]) for r in db.execute('select id,provider,kind,status from attempts')]
    from scripts.run_provider_migration import execution_lock
    with execution_lock():lock_available=True
    checked={};f=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,h in f[group].items():assert sha(ROOT/path)==h;checked[path]=h
    p['readiness']=False;p['readiness_blockers']=['material_pre_window_unattributed_debit_17.91'];p['authorization_status']='user_approved_safely_stopped'
    p['implementation_hashes']={path:sha(ROOT/path) for path in ['scripts/run_deepseek_priority.py','scripts/supervise_deepseek_priority.py','scripts/analyze_deepseek_priority.py','scripts/plot_deepseek_priority.py','scripts/run_formal_a_v4.py','src/formal_a_ledger.py','src/formal_a_tariffs.py','src/formal_a_forecast.py']}
    with closing(sqlite3.connect(DB)) as db:
        db.execute('create table if not exists policy_revision_audit(epoch real,old_policy text,reason text)');db.execute('insert into policy_revision_audit values(?,?,?)',(time.time(),json.dumps(read(CFG/'plan.json'),sort_keys=True),'Record financial gate failure, keep authorization and all counters, release no funds'))
        db.execute("update settings set v=? where k='policy'",(json.dumps(p,sort_keys=True),));db.commit()
    save(CFG/'plan.json',p);approval=read(CFG/'approval.json');approval.update(plan_sha256=sha(CFG/'plan.json'),authorization_still_valid=True,execution_blocked_by_financial_gate=True,tests_sha256=sha(ROOT/'results/deepseek_priority_preflight/tests.json'));save(CFG/'approval.json',approval)
    margin=min(D(145)-D(p['history_formal_cny']),D(150)-D(p['history_stage_cny']))
    when=datetime.fromtimestamp(a['epoch'],timezone(timedelta(hours=8))).isoformat()
    status=dict(status='safely_stopped_before_first_model',authorization_valid=True,first_engineering_batch_not_started=True,official_retained=14,by_method=dict(direct=7,step_by_step=7),new_model_responses=0,model_attempts=0,metadata_GET_attempts=1,total_HTTP_attempts=1,pending=0,qianwen_calls=0,input_tokens_this_phase=0,output_tokens_this_phase=0,theoretical_model_fee_cny='0',latest_official_balance_cny='238.44',balance_observed_beijing=when,previous_official_balance_cny='256.35',prewindow_unattributed_decrease_cny='17.91',old_unattributed_hold_cny='83.66',combined_pre_window_unattributed_hold_cny='101.57',formal_occupancy_cny=p['history_formal_cny'],stage_occupancy_cny=p['history_stage_cny'],global_remaining_occupancy_room_cny=str(margin),phase_remaining_model_attempts=2293,phase_remaining_balance_GET=499,phase_remaining_HTTP=2792,global_HTTP_consumed=1,global_HTTP_remaining=7232,DS_normal_remaining=2084,qianwen_normal_remaining=4036,all44_hashes_match=True,execution_lock_available=lock_available,unregistered_current_phase_raw=0,external_account_activity_unverified=True,Gold_scoring_run=False,full_A_complete=False,task4_accepted=False)
    save(OUT/'status.json',status);save(OUT/'closed.json',dict(complete=False,reason='material_pre_window_balance_change_review',authorization_retained=True,no_blind_replay=True));save(OUT/'terminal_integrity.json',dict(**status,raw_sha256={str(x.relative_to(ROOT)).replace('\\','/'):sha(x) for x in (OUT/'raw').rglob('*.json')},attempts=attempts))
    intro=f'''# 官方DeepSeek优先执行：启动前资金门停止

用户已明确授权本阶段，无需重复申请同一2084/2293/500/2793额度。执行顺序修订已记录：完整A最终设计不变，千问全部关闭，首批仅检查新增前120个DS请求，通过后本应自动继续1964。当前资金门未通过，首批未开始，不能将剩余授权视为停止门解除。

启动前于{when}通过一次计入额度的官方余额GET核实238.44元；对比先前256.35元又下降17.91元。下降发生在本轮任何模型请求前，原因未核实，不归因于本轮模型消费。原83.66保守占款保留，另增加17.91，不重复计原金额；未归因预窗占款合计101.57。累计正式/阶段占款现为{p['history_formal_cny']}/{p['history_stage_cny']}，不是已核实发票；共同新增空间现{margin:.8f}元，100子帽依然受共同帽更紧约束。当前余额238.44不再次扣除同一历史费用。

本轮新增模型响应/模型尝试0；余额GET1；HTTP总1；输入/输出tokens0/0；模型理论费用0。余额变化17.91是上次观测至启动前的账户级变化，不能当作本批实际账单。已有DS14=Direct7/分步7全部保留，仍剩2084；Qwen80/GLM40/Kimi40及旧DS70全部保留，千问4036剩余且本轮调用0。

44冻结路径与历史214文件、39原新raw均通过；原双队列46测试保持，新增4项DS阶段离线检查通过（只读官方Key、拒绝千问路径、DS首批范围与共享全局计数）。未重复开发模型验证。原正式/并行/全局新账本integrity_check=ok，pending0；当前唯一raw与唯一attempt均为account-1，无未登记当前阶段请求。启动前系统进程查询未返回Python进程，共享执行锁可获得；不能据此排除账户其他外部程序/Key/控制台活动，未猜测原因。

本次遵守资金风险门而停止，没有付费模型请求，没有绕过停止标记。授权记录和全局SQLite不重置。当前本阶段还剩模型尝试2293、余额GET499、HTTP2792；完整A新执行窗口全局HTTP已用1/7233。后续只允许核对账户活动/账单、保留新差额并审计解除资金门，不能删stop或改余额起点盲目重放。

官方全量2098尚未采集，所以没有执行Gold评分、排名、假设统计、错误原因诊断或论文成绩图。独立DS分析程序已准备完整性门，只有2098真响应/零pending/worker结束才读Gold。Direct与分步完整结果、95%区间、284组分析和初步瓶颈均暂不可报告。单模型完成后也不意味着完整A或任务4验收完成；CGPR不做。
'''
    (ROOT/'docs/deepseek_formal_execution_report.md').write_text(intro,encoding='utf-8')
    commands='''# DS优先阶段进度、停止、断点命令

```powershell
# 查询（只读，不读Key，不发API）
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/supervise_deepseek_priority.py
# 请求在当前在途边界停止；当前本来就已停止
New-Item -ItemType File -Path 'results/deepseek_priority_v1/pause.requested' -Force
# 原授权范围内的持久恢复入口：仅可在金融停止证据完成审计解除后使用
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/supervise_deepseek_priority.py --run
```

当前第三条会被readiness/closed/共享账本资金stop阻止，不能删文件绕过。无需重新批准整套预算，但必须先核对新增17.91下降及账户活动并审核解除本次资金门。运行时共享原执行锁、全A全局SQLite及稳定请求身份；新的余额GET也必须计入剩余499，不能使用未计数的探测。未来启用千问也须保留本数据库和消耗记录，不得重置全局7233计数。
'''
    (ROOT/'docs/deepseek_priority_commands.md').write_text(commands,encoding='utf-8')
    for name in ['AGENTS.md','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/EXPERIMENT_LOG.md','docs/NEXT_STEPS.md','docs/DECISIONS.md','docs/ISSUES.md','docs/CLAIMS_AND_EVIDENCE.md']:
        path=ROOT/name;old=path.read_text(encoding='utf-8') if path.exists() else ''
        if old.startswith(intro.splitlines()[0]):continue
        archive=ROOT/'docs/archive/DS_priority_start_stop'/name;archive.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and not archive.exists():shutil.copy2(path,archive)
        path.write_text(intro+'\n---\n\n'+old,encoding='utf-8')
    save(OUT/'delivery_manifest.json',{str(x.relative_to(ROOT)).replace('\\','/'):sha(x) for folder in (OUT,CFG,ROOT/'results/deepseek_priority_preflight') for x in folder.rglob('*') if x.is_file() and x.name!='delivery_manifest.json' and x.suffix in ('.json','.jsonl','.log')})
    print(json.dumps(status,ensure_ascii=False))
if __name__=='__main__':main()
