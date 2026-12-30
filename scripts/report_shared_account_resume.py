"""Persist shared-account correction and live execution status; no API/Gold calls."""
from pathlib import Path
from decimal import Decimal as D
import json,sqlite3,shutil,sys,hashlib,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_deepseek_priority import OUT,CFG,GLOBAL_DB,load
from src.shared_account_ledger import Ledger
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
    p,_,full,_,_=load();ledger=Ledger(GLOBAL_DB,p,full);report=ledger.report();records=ledger.records();official=report['providers']['deepseek_official'];funding=ledger.funding_report('deepseek_official')
    audit=read(OUT/'shared_account_revision/project_cost_reconciliation.json');job=read(OUT/'supervisor.json')
    text=f'''# 共享账户修订已实施：官方DeepSeek正式运行中

用户已确认官方账户同时供其他项目使用，明确授权取消仅由账户下降触发的停机并立即续跑。最新指令docs/USER_SHARED_ACCOUNT_DIRECTIVE_20261214.md覆盖此前账户降幅停机解释，不调查、不停止其他项目，不更换Key，不重复申请本阶段额度。

旧账本/停机记录及一致性SQLite备份完整归档在results/deepseek_priority_v1/shared_account_revision/。83.66和17.91（以及旧2.22/0.60/0.32）共享账户变化保留审计，不再直接计为本项目费用，也不声称逐笔精确归因已完成。按真实响应ID去重重算582份历史成功响应，正式244份（含已归档旧平台DS70的历史支出），5项未知失败请求预留0.1059084元仍保留。历史正式本项目Token理论/必要上界+失败预留为{audit['project_formal_recomputed_cny']}元，阶段为{audit['project_stage_recomputed_cny']}元；这是项目记账口径，不是提供商精确发票。旧平台DS历史缓存/时段未核验处明确保留峰值无缓存上界，不造精确计费。

新SharedLedger仅按成功Token理论费、未决/未知失败预留及项目可归因费用控制100/145/150帽；账户下降单独列，不进入费用上限/趋势外推。下一请求仍检查当前实际可用资金、现金缓冲和单次临时预留；不足、项目费/次数超帽、重复/未记录请求、计费/工程错误仍停。成功临时预留即时结算，其他项目余额波动不再造成停机，账户上涨也不重置项目费用/尝试。不自动充值。

共享账户7项针对性测试及4项官方独立队列检查全部通过，原46项基础测试证据保留，未重做开发兼容性。官方持久任务已实际启动，supervisor PID {job['supervisor_pid']} / runner PID {job['runner_pid']}，按6RPM仅官方DS。当前快照新增{len(records)}/2084，官方合计{14+len(records)}/2098；模型尝试{sum(1 for r in records)}份成功（精确次数以SQLite attempts为准），HTTP已用{official['attempts']}（含此前已保存的1次余额GET，没有重置）。项目当前成功理论费用{official['theoretical_success_cny']}元；共享账户最近观察{funding.get('last_observed_cny')}元，其下降不是本项目费用。

首批只检查前120新增DS请求，工程通过自动继续1964；模型协议错保留评分失败，不修复/重发。Direct/分步最终各1049，已有14复用，完整A6294/1049/284设计不变。Qwen80、GLM40、Kimi40、旧DS70全部保留，千问4036仍关闭，本轮千问调用0。44冻结路径与原始结果保持不变。

进度查询：Python绝对路径运行scripts/supervise_deepseek_priority.py（不加--run）。安全暂停：创建results/deepseek_priority_v1/pause.requested，会在请求边界停止；恢复使用同supervisor的--run，但仅在无未决/真正工程资金停止、审计确认停止理由后恢复，始终复用共享全A账本与稳定请求ID，不能重新生成数据库。原共享余额停机已按本轮明确授权审计解除，记录保留，非盲目删除。

独立离线程序将在2098份全部采集且模型worker退出后读取Gold。现在尚未跑正式成绩，不依据在途输出调整Prompt/数据/参数/评分。完整后输出任务/游戏、结构/ID-OOD、284对照、配对提示与95%模板Bootstrap、真实错误病例和PNG300dpi/PDF/SVG。DS单模型结果不称跨模型共性，不验收完整A任务4，不实施CGPR或付费分类。
'''
    for name in ['AGENTS.md','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/EXPERIMENT_LOG.md','docs/NEXT_STEPS.md','docs/DECISIONS.md','docs/ISSUES.md','docs/deepseek_formal_execution_report.md']:
        path=ROOT/name;old=path.read_text(encoding='utf-8') if path.exists() else ''
        if old.startswith(text.splitlines()[0]):continue
        archive=ROOT/'docs/archive/shared_account_resume_20261214'/name;archive.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and not archive.exists():shutil.copy2(path,archive)
        path.write_text(text+'\n---\n\n'+old,encoding='utf-8')
    (OUT/'shared_account_revision/resume_snapshot.json').write_text(json.dumps(dict(epoch=time.time(),job=job,report=report,funding=funding,history_formal=p['history_formal_cny'],history_stage=p['history_stage_cny'],account_debit_attributed=False),ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(new_responses=len(records),project_theoretical_cny=official['theoretical_success_cny'],account_balance=funding.get('last_observed_cny'),stops=report['stops']),ensure_ascii=False))
if __name__=='__main__':main()
