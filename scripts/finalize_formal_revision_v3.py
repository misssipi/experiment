"""Finalize offline preparation records after explicit limited-metadata permission."""
from pathlib import Path
import json,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def save(p,x):(ROOT/p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    structural=read('results/formal_revision_v3_preflight/structural_coverage.json');assert structural['all_hashes_match'] and structural['all_structural_bins_present']
    test=read('results/formal_revision_v3_preflight/tests.json');assert test['passed']
    p=read('configs/formal_revision_v3/plan.json');p['implementation_hashes']={k:sha(k) for k in p['implementation_hashes']}
    p['structural_coverage_verified']=True;p['all44_hashes_verified']=True;p['adapter_offline_tests_passed']=True
    p['blockers']=['current_balances_unknown','explicit_matrix_budget_gate_approval_required','post_completion_gold_scoring_permission_required']
    save('configs/formal_revision_v3/plan.json',p)
    a=read('configs/formal_revision_v3/approval.json');a['plan_sha256']=sha('configs/formal_revision_v3/plan.json');save('configs/formal_revision_v3/approval.json',a)
    latest='''# 2026-12-14 有限结构核验与恢复适配器检查完成（执行仍关闭）

用户已明确批准有限离线私有文件哈希核验及非答案结构标签导出。此前两次auto-review拒绝已因该明确许可解决；本轮44冻结路径全通过，214历史文件/39新raw匹配，174主矩阵及旧DS70完整保留、pending0。B300清单未变，56/56正式模板及深度、规则/条件数、跨主体依赖边数、交互类型各已有层均覆盖。未读取答案内容做选题，不导出公式/图/执行轨迹；实际每题条件激活值没有另行导出或检验。

独立恢复适配器scripts/run_formal_revision_v3.py复用旧双队列Runner，src/formal_revision_ledger.py仅将原硬编码帽改为明确配置并共享原异常类型；原源码/配置/closed不改。31项离线检查通过（9政策/公开清单、5适配器/结构覆盖、17原并发账本fixture在新账本回归）；不含真实API或付费验证。新执行默认dry-run，批准/readiness/当前余额未明确时在读Key前拒绝；源代码与计划SHA绑定。不存在新真实模型响应。

推荐B300目标4796、已可复用116、剩4680：Qwen2018/官方DS2084/GLM289/Kimi289。子集外58份仍保留，仅探索性。千问预期5.35、保守28.87；候选新增帽29.04，余额目标30.04含1元安全额；若充值前仍8元需22.04。最低本次比较C200目标18.85，牺牲Qwen全量分步。官方预期5.26、Token保守9.34、未归因压力约73元；100元是待批新帽，不是预计费用或充值需求。最后保存余额340.01非实时；本轮一次只读GET连接失败，千问实时余额亦未知。

拟议剩余HTTP5649（官方最多2293模型+500元数据=2793，千问最多2856模型）；首批120正常/140尝试/5元为总帽内部。各6RPM，首批过工程门自动继续，无逐批授权；新增窗口最多5模型或约3元待对账预留即余额检查，未归因差额>1元或压力外推>99元停止官方队列；正式145/阶段150与历史占款3.2811931/4.6178535不变。纯协议失败计入主分，不猜补；20份≥10份异常触发诊断，真实工程故障照停。旧两裸主体失败不回写为过门。

仍需一次最终矩阵/新帽/停止门明确批准及实时余额核验，当前enabled=false/readiness=false。后处理适配器草案另被auto-review拒绝：有限元信息许可不包括私有Gold答案及正确对照关系读取，草案未落盘、未执行。未来完成后冻结主评分/错误分析需要独立离线答案访问许可；不能绕过，不能把当前元信息许可扩大解释。当前既有评分工具保留，未对不完整数据做排名或验收任务4。CGPR不开展。详细报告正文中早先“结构尚未核验”“适配器未验证”的描述是本轮早期状态，由本段覆盖。
'''
    names=['docs/context_recovery_report.md','docs/budget_optimization_report.md','docs/deepseek_billing_risk_report.md','docs/protocol_stop_gate_revision.md','docs/formal_experiment_matrix_revision.md','docs/common_subset_design.md','docs/statistical_analysis_plan_revision.md','docs/formal_experiment_resume_plan.md','docs/provider_migration_budget.md','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/DECISIONS.md','docs/NEXT_STEPS.md','docs/ISSUES.md','docs/EXPERIMENT_LOG.md','docs/CLAIMS_AND_EVIDENCE.md','AGENTS.md']
    for name in names:
        file=ROOT/name;s=file.read_text(encoding='utf-8');marker=latest.splitlines()[0]
        if s.startswith(marker):continue
        archive=ROOT/'docs/archive/formal_revision_v3_pre_structure'/name;archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():shutil.copy2(file,archive)
        file.write_text(latest+'\n---\n\n'+s,encoding='utf-8')
    commands='''# 禁用的恢复配置检查

本轮只执行不读Key的dry-run：

```powershell
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/run_formal_revision_v3.py
```

当前--execute会拒绝。不得手改enabled/readiness绕过批准、余额字段、代码哈希或旧closed记录。新运行器输出results/formal_revision_v3，与旧results/formal_provider_v2_parallel分开；复用清单包含116条已保存响应，4680待执行清单不重发这些题。当前计划与审批SHA见configs/formal_revision_v3/plan.json和approval.json。

新账本暂仅离线fixture检验，不称真实网络端到端已验收。初次试跑首批仍受140尝试/5元子门约束。余额检查的官方新窗口起点必须与批准计划verified_official_baseline_cny精确一致；若变动则停并核对，不吞掉预窗下降。千问需事先登记verified_qianwen_balance_cny≥30.04，否则拒绝。余额上涨不重置预算。
'''
    (ROOT/'docs/formal_revision_v3_commands.md').write_text(commands,encoding='utf-8')
    inventory=read('results/formal_revision_v3_preflight/context_inventory.json')
    for path in inventory:inventory[path]=sha(path)
    save('results/formal_revision_v3_preflight/context_inventory.json',inventory)
    files=[p for name in ('configs/formal_revision_v3','results/formal_revision_v3_preflight') for p in (ROOT/name).glob('*') if p.is_file() and p.name!='delivery_manifest.json']
    files += [ROOT/n for n in names]+[ROOT/'docs/formal_revision_v3_commands.md']
    for base in ('src','scripts','tests'):
        files += [p for p in (ROOT/base).glob('*revision*.py') if p.is_file()]
    save('results/formal_revision_v3_preflight/delivery_manifest.json',{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in files})
    print(json.dumps(dict(all44_hashes_match=True,all_structural_bins_present=True,tests=test['tests'],enabled=p['enabled'],readiness=p['readiness'],model_calls=0),ensure_ascii=False))
if __name__=='__main__':main()
