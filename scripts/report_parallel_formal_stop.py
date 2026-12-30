"""Terminal engineering/budget report only. No semantic scoring of partial data."""
from contextlib import closing
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_provider_migration import preflight
OUT=ROOT/'results/formal_provider_v2_parallel'

def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def save(path,value):
    path=ROOT/path;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def prepend(path,text):
    p=ROOT/path;old=p.read_text(encoding='utf-8')if p.exists()else '';marker='# 2026-12-14 正式双队列已授权执行，首批因预定门停止'
    if old.startswith(marker):return
    if p.exists():
        archive=ROOT/'docs/archive/parallel_formal_terminal_20261214'/path;archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():shutil.copy2(p,archive)
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(marker+'\n\n'+text.strip()+'\n\n---\n\n'+old,encoding='utf-8')

def main():
    summary=read(OUT/'terminal_execution_report.json');policy=read('configs/formal_v1_provider_v2/parallel_overlay_r2.json');status=read(OUT/'status.json')
    if status['pending']:raise ValueError('Cannot declare safe terminal while pending')
    preflight('formal');freeze=read('data/benchmark_v1/freeze_manifest.json');checked={}
    for key in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,h in freeze[key].items():
            if sha(path)!=h:raise ValueError('Benchmark changed')
            checked[path]=h
    pause=read('results/formal_v1_pause_20261214/pause_audit.json')
    if any(sha(path)!=h for path,h in pause['raw_sha256'].items()):raise ValueError('Original formal evidence changed')
    with closing(sqlite3.connect((OUT/'calls.sqlite3').resolve().as_uri()+'?mode=ro',uri=True))as db:
        db.row_factory=sqlite3.Row
        pred=[json.loads(r[0])for r in db.execute("select record from requests where state='success'order by idx")]
        attempts=[dict(r)for r in db.execute('select *from attempts')]
        if db.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Ledger corrupt')
    hashes={};all_monitor=True;samples={s['sample_id']:s for s in [json.loads(x)for x in (ROOT/'configs/formal_v05/samples.jsonl').read_text(encoding='utf-8').splitlines()]}
    from src.task_answer_protocol import inspect_response
    for r in pred:
        path=ROOT/r['source_raw_path'];hashes[str(path.relative_to(ROOT)).replace('\\','/')]=sha(path)
        parsed=inspect_response(samples[r['sample_id']],r['response_text']);all_monitor &= {k:v for k,v in parsed.items()if k!='answer'}==r['monitor']
    for path in (OUT/'raw/deepseek_official').glob('account-*.json'):hashes[str(path.relative_to(ROOT)).replace('\\','/')]=sha(path)
    if len(hashes)!=39 or len({r['request_id']for r in pred})!=36 or not all_monitor:raise ValueError('Missing/duplicate evidence or monitor mismatch')
    controls=read(OUT/'closed.json')
    if controls['complete']:raise ValueError('Unexpected full completion flag')
    # No keys stored in evidence; compare configured values privately in memory.
    secrets=[]
    for name in ('.env','.env.deepseek'):
        for line in (ROOT/name).read_text(encoding='utf-8-sig').splitlines():
            k,sep,v=line.strip().partition('=')
            if sep and k in ('LLM_API_KEY','DEEPSEEK_API_KEY'):
                value=v.strip().strip('"').strip("'")
                if value:secrets.append(value)
    for path in OUT.rglob('*'):
        if path.is_file()and path.suffix in ('.json','.jsonl','.log'):
            if any(secret in path.read_text(encoding='utf-8')for secret in secrets):raise ValueError('Credential found; do not print')
    integrity=dict(status='stopped_by_prespecified_gates',pending=0,new_model_responses=36,new_model_attempts=36,metadata_attempts=3,total_http_attempts=39,
        network_failures=0,retries=0,online_offline_agreement=all_monitor,raw_artifacts=39,raw_sha256=hashes,
        benchmark_frozen_unique_paths_checked=len(checked),original_formal_artifacts_unchanged=len(pause['raw_sha256']),
        historical_138_retained=True,old_deepseek70_excluded=True,duplicate_new_predictions=0,secret_detected=False,
        no_budget_limit_exceeded=True,stop_forecast_threshold_reached=True,
        semantic_accuracy_used_for_stopping=False,full_formal_scoring_run=False,closed_guard_blocks_replay=True)
    save(OUT/'terminal_integrity.json',integrity)
    readiness=read('configs/formal_v1_provider_v2/restore_readiness.json')
    readiness.update(formal_explicitly_authorized=True,all_resume_conditions_met=False,first_formal_batch_passed=False,
        frozen_output_protocol_failure_observed=True,billing_reconciled=False,conditional_gates_failed=True,
        remaining_formal_normal_calls=6120,formal_approval_does_not_need_repetition=True,
        observed_official_balance='340.01',new_api_calls_blocked_by_closed_record=True)
    save('configs/formal_v1_provider_v2/restore_readiness.json',readiness)
    proposal=dict(status='OFFLINE_PROPOSAL_ONLY_DISABLED',enabled=False,no_paid_calls_authorized_by_this_file=True,
        benchmark_or_scorer_change=False,option_keep_original_gate='Remain stopped; acquire itemized billing and preserve current results',
        option_separate_operation_version=dict(change='Treat known pure output-protocol errors as scored failures rather than automatic paid-operation stops',
            still_stop=['unexplained cost trend threatens40','145/150 cumulative limits','model identity mismatch','unexpected Thinking','missing usage','network/retry caps'],
            do_not_change=['Prompt','parser','normalization','scorer','Gold','datasets','statistics'],
            requires_explicit_engineering_gate_amendment=True,not_repeated_budget_request=True),
        monetary_blocker='Itemized billing/account activity still unknown. No unproven tariff replacement or increased budget.')
    save('configs/formal_v1_provider_v2/engineering_amendment_proposal.json',proposal)
    common='''本轮6156正常/6772尝试及双服务商并行**已经获得授权**，不再要求重复批准同一额度；当前因预定停止门未通过而暂停，不能盲目重启。实际并行各6RPM，17项最终离线工程测试通过。

新增36响应（Qwen10、官方DS14、GLM6、Kimi6），0网络失败/重试/未决，3次官方余额GET，总39正式API尝试。原138保留、旧DS70归档，主矩阵目前174/6294；剩Qwen2018、DS2084、GLM1009、Kimi1009，共6120。没有重复调用已保存题。

Kimi两个subject题在终止标记内返回未加JSON引号的C/Z，触发固定“同设置最近20个两份不可提取”；不改解析/评分或把其语义猜成正确。DS正式新窗口余额340.33→340.01下降0.32，Token最高价账本0.023038、缓存调整0.02103096，保守压力外推约73.44元可能超40元，故停。账单归因仍未查明，官网直连HTML价格与原计算一致。

首个新请求前另有342.55→340.33的2.22下降，不能归于新增请求；已转入历史保守占款并保留全量审计，不释放预算。当前累计正式占款3.2811931元、阶段4.6178535元（不是精确账单）。新增占款0.3934292，剩余预算有数值空间但不代表停止门解除。

本轮窗口11:19:55–11:34:49，约14分53秒，含安全暂停/修正；不是完整实验运行时间。44冻结路径和214原文件哈希通过，36模型raw+3账户raw齐全，在线离线一致。未跑部分数据的确认性评分/排名，不验收任务4，第一阶段未结束，CGPR不做。详细文件docs/parallel_formal_stop_report.md、results/formal_provider_v2_parallel/terminal_execution_report.json及terminal_integrity.json。'''
    rows=[]
    for model,m in summary['models'].items():rows.append(f"|{model}|{m['responses']}|{m['input_tokens']}|{m['output_tokens']}|{m['public_busy_no_cache_estimate_cny']}|")
    report='''# 双服务商正式首批停机报告

2026-12-14。正式恢复已授权、并行安全测试通过；固定首批未过门，遵循授权条件停止，没有继续6036余批，也未重复开发验证。

'''+common+'''

## 实际新增模型调用

|模型|响应/模型尝试|输入tokens|输出tokens|公开高峰无缓存估算元|
|---|---:|---:|---:|---:|
'''+ '\n'.join(rows)+'''

总输入22658、输出1762；36次模型HTTP均成功，但其中两份Kimi输出不可提取。官方14模型+3账户GET=17，千问22模型；39/6772新增尝试。历史正式千问209尝试仍单列，原DS70档案不进新官方组。未进行模型错误语义重试。

## 计费核查与边界

24开发兼容性按Fraction独立复算0.04555536元，未发现缓存、Token、币种或公式错误。直接HTTPS下载的官方中英价格HTML仍列Flash高峰未命中输入2、输出8元/百万tokens、命中0.04；原文及SHA在references/api_verification_20261214/。已核实API仅余额/模型元数据，无法取得逐请求账单，用户也暂不能确认其他活动；不得把其他程序、延迟结算或收费异常任一假说当事实。

新正式前已340.33，说明前窗2.22明确早于任何新增正式模型请求；其原因未查明。运行器起初以旧余额342.55监测，造成错误的新价差预测，已安全暂停并在r2修正窗口，同时把2.22完整转入历史正式/阶段保守占款，所有响应/尝试保留。该修正没有改变实验或放宽预算。之后独立正式窗口又下降0.32，风险门确实触发；不能据此精确推导实际模型费率，但不得无视可能超过40的趋势。

新增预算占款：DS按max(Token账本0.023038,账户下降0.32)=0.32；千问最高价账本0.0734292；合计0.3934292。累计正式3.2811931/145、阶段4.6178535/150，均包含历史与未归因保守占款，不声称是逐请求实际账单。剩余名义资金141.7188069/145.3821465元；DS新增帽剩39.68、千问104.9265708。新增尝试余6733（DS2291、千问4442），仅可用于本授权正式范围，不能转开发。当前有停止标记，数值剩余额度不能用于盲目重启。

## 协议停止证据

Kimi的v05-auction-v1-s4-subject返回 `<<<ANSWER>>>` 内裸 `C`；重命名对照题返回裸 `Z`。两者都不是JSON字符串，冻结提取器JSONDecodeError。两题是同一状态的主体重命名关系，不是独立经济机制，但满足既定不同sample_id、近20计数门。未使用Gold修正、未增加引号回评、未修改原始输出。

## 工程版本与负结果保留

r1旧余额起点误归因停止、r2更正及全部配置/一致性SQLite备份在baseline_revision_r1/。补充回归用例初次因为测试帽1元小于人为注入2.22历史下降而失败；代理在检查补充结果前短暂启动了r2，随后暂停复核。改正fixture后17项通过，该段6份新响应全部保留，未发生预算越界；失败日志与验证暂停审计在parallel_formal_preflight/及validation_hold_r2/。生产预算和冻结研究条件未因该测试改变。

实际继续后两个真实停止门均触发，当前closed.json禁止再播放。无pending、无丢失raw、无网络重试。自动完整离线分析脚本已准备，但未对不完整矩阵生成四模型排名或8项确认性结论。完整性检查不是语义成绩，也不能用36题前缀推断1049题总体能力。

## 最小后续方案（未执行）

先取得控制台同期同Key明细或可隔离的账单证据，核对缓存与历史结算；不追加付费探测，也不擅自增加40元帽。现有17项并发测试已过，无证据要求回退串行；串行也不能解决计费或JSON字符串问题。

若用户希望继续采集原完整矩阵，需明确是否另立操作版本，将已确认的纯协议错误保留为计分失败而不作为自动停机条件；这是预定工程门变更，当前不能自行实施。该提案不改变Prompt、数据、Gold、parser、评分或SAP，也不要求重新批准同一预算；旧停止结果全部保留。账户费用门、模型身份/Thinking/usage、总预算和尝试帽仍必须保留。精确提案在engineering_amendment_proposal.json，disabled，当前没有应用。

任务书1—3原验收保持；第4项未完成，第一阶段未结束。第二阶段研究机会尚无完整正式证据，不能从本前缀选择有利于CGPR的错误或开展增强。
'''
    (ROOT/'docs/parallel_formal_stop_report.md').write_text(report,encoding='utf-8')
    for path in ('AGENTS.md','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/formal_experiment_execution_report.md','docs/EXPERIMENT_LOG.md','docs/formal_experiment_plan.md','docs/formal_experiment_budget.md','docs/provider_migration_budget.md','docs/provider_migration_resume.md','docs/DECISIONS.md','docs/ISSUES.md','docs/CLAIMS_AND_EVIDENCE.md','docs/TASKBOOK_TRACEABILITY.md','docs/PHASE1_ACCEPTANCE.md','docs/PHASE1_FINAL_REPORT.md'):
        prepend(path,common)
    prepend('docs/NEXT_STEPS.md','''正式授权已有效，不重复申请6156/6772/145或150同一预算。当前closed/gates停机；先核对控制台账单及当前窗口费用，再决定是否明确修订独立操作版本的纯协议错误停机策略。保持当前所有成绩与解析规则；不能把裸C/Z事后改成正确答案。存在6120未完成正式请求，未做整体排名/任务4验收；不要重跑36已保存请求、旧138或归档DS70。CGPR不开展。''')
    prepend('docs/PHASE2_RESEARCH_OPPORTUNITIES.md','''当前正式矩阵只有174/6294响应、分布不均，不足以确定跨模型规则理解瓶颈或增强方向。只确认了Kimi输出协议失败和财务归因阻塞，不把它们包装为CGPR或其他算法创新。完整矩阵与真实错误分析前不做机会排序、不开展增强。''')
    save(OUT/'terminal_decision.json',dict(formal_authorization_present=True,stop_required=True,may_blindly_resume=False,needs_repeat_budget_approval=False,
        billing_detail_missing=True,protocol_engineering_gate_failed=True,task4_accepted=False,phase1_finished=False))
    print(json.dumps({k:v for k,v in integrity.items()if k!='raw_sha256'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
