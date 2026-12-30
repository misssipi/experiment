"""Finalize actual local results, preserve old artifacts, update research state."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v3'
DOCS=['lightweight_model_screening_report','capability_decoupling_report','local_vs_global_translation_report','lightweight_error_analysis','primary_model_selection','algorithm_design_evidence']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    totals=json.loads((OUT/'experiment_totals.json').read_text(encoding='utf-8'))
    screen=json.loads((OUT/'screening_summary.json').read_text(encoding='utf-8'))
    choice=json.loads((OUT/'primary_selection.json').read_text(encoding='utf-8'))
    ds=json.loads((OUT/'decoupling_summary.json').read_text(encoding='utf-8'))
    assert sum(x['n'] for x in screen.values())==216
    for m in ds.values():assert all(x['n']==12 for x in m.values())
    before=json.loads((OUT/'preservation_before.json').read_text(encoding='utf-8'))
    changed=[p for p,h in before.items() if sha(ROOT/p)!=h]
    live_logs={'results/lightweight_screening_v1/serve_elevated_stderr.log','results/lightweight_screening_v1/serve_elevated_stdout.log'}
    assert set(changed)<=live_logs,changed
    appended={}
    for name in changed:
        digest=hashlib.sha256();matched=digest.hexdigest()==before[name];size=0
        for line in (ROOT/name).read_bytes().splitlines(keepends=True):
            if matched:break
            digest.update(line);size+=len(line);matched=digest.hexdigest()==before[name]
        assert matched,'Service log was not an unchanged prefix: '+name
        appended[name]={'verified_original_prefix_bytes':size,'current_bytes':(ROOT/name).stat().st_size,'append_only':True}
    operations=json.loads((OUT/'operations_before.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT/p)==h for p,h in operations.items())
    lock=json.loads((OUT/'configuration_lock.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT/p)==h for p,h in lock.items()),'Experiment source/config changed'
    lines=['# 2026-12-16 第二阶段免费本地平衡子集采集完成（原全量未完成）','',
        '最新执行指令docs/USER_LOCAL_SCREENING_DIRECTIVE_20261215.md；本轮仅开发实验，不等于独立最终评测或完整增强算法验收。Benchmark v1.0、原正式响应和第一阶段任务4未最终完成的状态保留。所有付费模型、余额GET和旧正式队列继续关闭，原暂停/资金停止门不变。','',
        '36题清单预先固定（六游戏六任务各6题，15开发模板）；三模型×两提示216/216响应完成，全部Q4_K_M、CPU、原生Thinking关闭。同ID、payload、模型digest与配置完全一致才复用；旧24冒烟结果未混入。','']
    for k,s in screen.items():lines.append(f"- {k}：{s['correct']}/{s['n']}，SAA {100*s['accuracy']:.2f}%，核心Macro {100*s['core_macro']:.2f}%。")
    lines+=['','12开发规则状态实例的E1/E2/E3/E4/E5/E6及局部/全局最小原型完成。E4/E6明确为Oracle；E5独立进程禁止Gold/正确IR访问，12个E6与独立开发参考一致。局部全局累计输出帽相同，但调用/输入预算不同，不能把全部差异归因分解。']
    for m,v in ds.items():lines.append(m+'：'+', '.join(f"{c}={r['correct']}/12" for c,r in v.items())+'；E2是单条规则检查，非最终收益指标。')
    lines+=['',f"主要候选{choice['primary_candidate']}；{choice['qualification']}。不预定CGPR或确认创新。详见docs/primary_model_selection.md及algorithm_design_evidence.md。",'',
        f"实际本地模型调用{totals['unique_model_calls']}，推理累计{totals['inference_wall_seconds']/60:.2f}分钟，付费API0、余额GET0。全部响应、输入、权重文件哈希、评分、模板bootstrap、资源采样、日志见results/lightweight_screening_v3/；六报告见docs/lightweight_model_screening_report.md、capability_decoupling_report.md、local_vs_global_translation_report.md、lightweight_error_analysis.md、primary_model_selection.md、algorithm_design_evidence.md。",'',
        '下一步依据真实错误，在新的开发验证样本实现最小增强，与同模型Stepwise/PAL/普通NS及同预算控制比较。原正式Gold曝光边界不变；真正强模型Thinking和新封存独立最终评测未执行，不能宣称达到强模型。','',
        f"既有{len(before)-len(changed)}项文件hash未变，37公开冻结路径在其中；另有{len(changed)}份服务日志经原哈希前缀验证为仅追加，原始响应未变。执行开关及pause.requested的hash未变。",'','---','']
    prefix='\n'.join(lines)+'\n'
    for name in ['docs/PROJECT_STATE.md','docs/EXPERIMENT_LOG.md']:
        p=ROOT/name
        if not p.read_text(encoding='utf-8').startswith(lines[0]):p.write_text(prefix+p.read_text(encoding='utf-8'),encoding='utf-8')
    notes={
      'docs/DECISIONS.md':'本轮按固定36题/12实例完成本地筛选和解耦；主模型选择依据primary_selection.json及预声明门；Oracle与部署结果分列，不以最低基线选模型，不因局部观察提升直接宣布创新。',
      'docs/NOVELTY_STATUS.md':'本轮获得真实轻量模型、局部/全局与执行补偿证据，但不等于原创性或最终泛化验收。成熟精确执行/类型/依赖/分组属于基线；候选新增机制须同模型同预算击败B2/B3/B4。',
      'docs/NEXT_STEPS.md':'先读本轮六报告和primary_selection.json。依据实际规则遗漏/语义转换/执行瓶颈开发最小增强，保留同模型强基线。旧正式supervisor、付费模型和余额查询仍禁止；独立新测试集与真正强模型Thinking未执行。',
      'docs/ISSUES.md':'本轮开发面板小且模板共享，局部/全局并非输入tokens完全匹配，有限行为检查非语义证明；资源为采样进程组RSS及服务驻留，峰值VRAM/能耗未实测；主模型选择资格限制见报告。',
      'docs/CLAIMS_AND_EVIDENCE.md':'本轮主张及反面证据均绑定results/lightweight_screening_v3/的逐题/逐规则记录与原始响应。E6 Oracle成功不能代替预测IR增强，E1→E5错转对包含格式/语义转换和执行路径变化，不能全算纯算术修复。'}
    for name,note in notes.items():
        p=ROOT/name;old=p.read_text(encoding='utf-8');title='## 2026-12-15 本地筛选实测更新'
        if title not in old:p.write_text(title+'\n\n'+note+'\n\n'+old,encoding='utf-8')
    files=list((OUT/'raw').rglob('*.json'))+[ROOT/'docs'/f'{d}.md' for d in DOCS]
    files+=list((OUT/'models').glob('*.json'))
    receipt={'completed_screening_responses':216,'decoupling_instances':12,'models_decoupling':2,
       'actual_local_model_calls':totals['unique_model_calls'],'paid_api_calls':0,'balance_calls':0,
       'preserved_file_checks':len(before),'changed_old_files':changed,'verified_append_only_service_logs':appended,'nonlog_old_files_unchanged':True,'operational_gates_unchanged':True,
       'source_configuration_lock_matches':True,'hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}
    (OUT/'delivery_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print({k:v for k,v in receipt.items() if k!='hashes'})
if __name__=='__main__':main()
