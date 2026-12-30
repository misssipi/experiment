"""Write honest full/partial research reports from saved real formal data."""
from collections import Counter
import datetime
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs';OUT=ROOT/'results/formal_v1_analysis'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def table(head,rs):return '| '+' | '.join(head)+' |\n| '+' | '.join('---' for _ in head)+' |\n'+''.join('| '+' | '.join(str(x) for x in r)+' |\n' for r in rs)
def percent(x):return '不可估计' if x is None else f'{x:.2%}'
def write(name,text):
    p=DOC/name;a=DOC/'archive/pre_formal_execution_20261214'/name
    if p.exists() and not a.exists():a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes(p.read_bytes())
    p.write_text(text.strip()+'\n',encoding='utf-8')
def prepend(name,title,text):
    p=DOC/name;old=p.read_text(encoding='utf-8') if p.exists() else ''
    if old.startswith(title):old=old.split('\n\n---\n\n',1)[-1]
    write(name,title+'\n\n'+text+'\n\n---\n\n'+old)
def main():
    if not (OUT/'integrity.json').exists():raise SystemExit('No scored actual formal data; no research results invented')
    integrity=read(OUT/'integrity.json');ext=read(OUT/'extended_analysis.json');primary=read(ROOT/'results/formal_v05/summary.json');joint=ext['prompt_joint'];complete=integrity['complete'];status=read(ROOT/'results/formal_v1_job/status.json');keys=sorted(ext['by_cell']);cells=ext['by_cell']
    generated_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
    heading='完整正式实验分析' if complete else '未完成正式实验：工程停止后的局部诊断'
    limitation='' if complete else '**不能以本批固定前缀推断1049题总体表现、四模型排名、复杂度/OOD效应或第二阶段方法价值。未请求/未完成不是模型认知错误。**'
    overview=table(['模型/提示','实际响应/1049','PC','合法提取','SAA','E2E'],[[k,str(cells[k]['received'])+'/1049',*[percent(cells[k]['observed_only'][m]) for m in ('protocol_compliance','valid_extraction','semantic_accuracy','end_to_end_accuracy')]] for k in keys])
    base=f'''# {heading}（本次实验启动于2026-12-14）

报告生成时间（UTC+8）：{generated_at}。

{limitation}

计划6294，实际收到{integrity['received']}（{integrity['completion_fraction']:.2%}），网络尝试{integrity['network_attempts']}，成功响应{integrity['success_responses']}，网络失败尝试{integrity['network_failure_attempts']}，重试{integrity['retry_attempts']}，缺失{integrity['missing_requests']}。停止/运行状态：{status['status']}，原因见results/formal_v1_job/status.json及各批receipt。严格执行既定门，不放宽协议、不改正式条件。

输入{integrity['input_tokens']}、输出{integrity['output_tokens']} tokens；忙时无折扣原价估算{integrity['estimated_original_busy_no_discount_cny']}元，保守账本{integrity['conservative_ledger']}元，非服务商账单。最多6924尝试/145元正式帽仍有效，本轮授权不含开发/增强重跑。

{overview}

表中只在已收到的响应内描述，不删除其中格式失败；所有计划样本的冻结评分另存formal_v05/scored_rows.json（缺失按0）。{'完整结果可用于冻结SAP的验证性比较。' if complete else '该全分母文件仅为缺失处理复算证据，未完成时不能把其数值当总体能力成绩。'} 原始响应、实际参数、延迟、规范化、评分、原价估计、版本和唯一请求键见formal_v1_analysis/response_records.jsonl。解析/语义标准和数据/SAP保持冻结。
'''
    write('formal_experiment_execution_report.md',base+'''
持久运行：scripts/supervise_formal_v1.py --run；只在Batch1完整且工程通过时自动Batch2。已出现失败receipt则拒绝盲目重放，不通过换Prompt/参数继续。查询：同脚本不加参数；日志results/formal_v1_job/batch-1.stdout.log、batch-2.stdout.log，持久预算与缓存results/formal_v05_raw/calls.sqlite3。持有Windows独占文件锁防止双进程付费。

分析与推理为独立进程；所有Gold仅在终止后的离线统计中读取，不产生运行反馈。运行包装与新增分析脚本为独立操作层，不修改v1冻结源码或主统计。首批工程门/所有正式失败保留，未重新调用72开发验证。
''')
    write('formal_experiment_integrity_report.md',base+'\n\n完整性明细：\n\n'+table(['检查','实际值'],integrity.items())+'\n\n原始SHA见results/formal_v1_analysis/raw_sha256.json。API成功、协议成功、可提取、答案正确是四个不同概念。未收到的请求不进入“真实错误案例”库，所有已收到失败仍保留在准确率分母。\n')
    write('formal_experiment_results.md',base)
    comparisons=primary['paired_comparisons'] if complete else []
    cmp=table(['配对比较','核心宏差值','模板Bootstrap95%CI','家族p','Holm p'],[[r['left']+' -> '+r['right'],r['observed_difference'],r['percentile_95_interval'],r['game_family_signflip_p'],r['holm_adjusted_family_signflip_p']] for r in comparisons]) if complete else '正式尚未完成，不解释8项验证性比较；不根据选择性前缀计算有意义的总体置信区间或p值。'
    confidence=read(OUT/'supplementary_confidence_intervals.json')
    ci_table=table(['设置','核心宏SAA','模板聚类95%区间','模板数'],[[k,v['estimate'],v['interval95'],v['clusters']] for k,v in confidence.get('cells',{}).items()]) if complete else ''
    write('statistical_analysis_report.md',base+'\n\n'+cmp+'\n\n'+ci_table+'''\n\n冻结SAP主指标为核心识别/单项/组合SAA等权宏平均；辅助条件/主体/字段绑定独立报告，总体微平均仅次指标。相同题配对，模板级Bootstrap2000次/seed20261215、95%区间，六游戏家族符号翻转敏感性与8项Holm保留；六家族p分辨率粗，模板共享主干可使CI低估依赖。新增描述性置信区间在supplementary_confidence_intervals.json，标为补充分析，不替换原验证性检验。不能将数值实例全当独立样本或将复杂度关联当因果。
''')
    core=table(['设置','已收到核心题数','已收到核心微平均SAA','冻结核心等权宏平均'],[[k,cells[k]['core']['n'],percent(cells[k]['core']['semantic_accuracy']),percent(primary['methods'][k]['primary_core_task_macro_semantic_accuracy']) if complete else '总体不可估计'] for k in keys])
    write('model_comparison_report.md',base+'\n\n'+core+'\n\n四模型Direct同1049题，Qwen/DeepSeek额外同题分步；不能把单次命名快照/平台别名的结果推广为家族一般能力。实际API响应身份、共同参数及服务默认差异按冻结记录披露。\n')
    tasks=table(['设置','任务','n','SAA','E2E'],[[k,t,v['n'],percent(v['semantic_accuracy']),percent(v['end_to_end_accuracy'])] for k in keys for t,v in cells[k]['by_task'].items()])
    matched=table(['设置','同状态单项/组合组数','单项正确','组合正确'],[[k,v['matched_state_groups'],v['single_correct'],v['combined_correct']] for k,v in ext['single_combined_matched'].items()])
    gap_table=table(['设置','配对状态','模板数','组合减单项差值','探索性95%CI'],[[k,v['paired_states'],v['templates'],v['combined_minus_single'],v['percentile95']] for k,v in confidence.get('single_combined_matched_gap',{}).items()]) if complete else ''
    write('task_performance_report.md',base+'\n\n'+tasks+'\n\n'+matched+'\n\n'+gap_table+'\n\n单项与组合既有运算量也有输出宽度/目标项差异，匹配同canonical状态只控制部分因素，不作因果解释；非配对任务均值不能直接称复杂度效应。\n')
    strata=read(ROOT/'results/formal_v05/complexity_interaction_strata.json')
    complexity='\n\n'.join('## '+k+'\n\n'+table(['特征','值','n','模板数','SAA'],[[feature,value,v['n'],v['template_count'],percent(v['semantic_answer_accuracy'])] for feature,c in strata[k].items() for value,v in c.items()]) for k in keys) if complete else '当前前缀不足以分析原子数、条件数、深度、交互、主体耦合或算术复杂度关联。'
    write('complexity_analysis.md',base+'\n\n'+complexity+'\n\n复杂度标签是预先定义的结构标签，非已证明认知难度；数字位数并不等于全部算术复杂度。所有新增分层关联均为描述/探索，控制不足，不宣称单因素因果。\n')
    splits=table(['设置','分区','n','SAA'],[[k,split,v['n'],percent(v['semantic_accuracy'])] for k in keys for split,v in cells[k]['by_split'].items()])
    write('generalization_analysis.md',base+'\n\n'+splits+'\n\n'+('可比较各分区描述值，但新机制/结构/数值/输出宽度混杂。' if complete else '尚不能评价ID/OOD差距。')+' OOD只相对开发分布，不能证明预训练未见；无跨博弈家族OOD。\n')
    contrasts=read(ROOT/'results/formal_v05/contrasts.json');contrast_table=table(['设置','关系类别','固定组数','两端正确率','关系正确率','两端皆错但一致'],[[k,kind,v['n'],percent(v.get('pair_accuracy',v.get('contrastive_accuracy'))),percent(v.get('relation_accuracy',v.get('semantic_change_response_accuracy'))),v.get('both_wrong_but_consistent','—')] for k,obj in contrasts.items() for kind,v in obj['summary'].items()]) if complete else '284组完整关系全部保留，但本次尚未获得全部两端响应；不以缺失形成的0值声称模型语义敏感性失败。'
    write('contrastive_evaluation_report.md',base+'\n\n'+contrast_table+'\n\n正式284组：different149、equal99、equivariant36；16开发组不入正式统计。不同关系要求实际变化、不变或主体映射后等变；两端正确率与“同样错误但一致”分开。\n')
    prompt_table=table(['模型','实际配对题','两者正确','Direct正确/分步错','Direct错/分步正确','两者皆错'],[[k,*[v[x] for x in ('observed_paired','both_correct','direct_only','steps_only','both_wrong')]] for k,v in joint.items()])
    write('prompt_comparison_report.md',base+'\n\n'+prompt_table+'\n\n'+('主效应与CI见冻结配对比较；逐任务改善/退化见extended_analysis.prompt_joint。' if complete else '仅是收到双方响应的固定前缀描述，不能作为完整提示效果。')+' 只适用于Qwen/DeepSeek，不推广至GLM/Kimi；额外步骤与Token、成本共同报告。\n')
    cases=[json.loads(x) for x in (OUT/'real_error_cases.jsonl').read_text(encoding='utf-8').splitlines()];phenomena=table(['可观察标签','计数（可重叠）'],ext['observed_error_label_counts'].items())
    write('real_error_analysis.md',base+'\n\n'+phenomena+'''\n\n这些标签记录规则集合多选/漏选、条件/主体/绑定答案差异、单项/组合数值差异及协议异常，不能凭最终数值错误推断内部算术、公式、顺序或转移原因。Direct尤其如此。未得到可靠源文本推理证据时内部归因unknown；不为支持CGPR强行归为交互错误。全部真实案例在real_error_cases.jsonl，包含原规则/状态/问题/模型/答案/参考/可观察证据/涉及ID/置信度；仅离线使用Gold。
''')
    chosen=[];seen=set()
    for case in cases:
        key=(case['model'],case['method'],case['task_type'],tuple(case['error_labels']))
        if key not in seen:chosen.append(case);seen.add(key)
        if len(chosen)>=24:break
    case_text='\n\n'.join('## '+c['sample_id']+' / '+c['model']+' / '+c['method']+'\n\n'+json.dumps({k:c[k] for k in ('task_type','game_state','question','extracted_answer','reference_answer','error_labels','observable_evidence','involved_rule_ids','internal_cause_confidence')},ensure_ascii=False,indent=2)+'\n\n原始响应：\n\n```text\n'+c['response_text']+'\n```\n\n原规则：\n\n'+json.dumps(c['source_rules'],ensure_ascii=False,indent=2) for c in chosen)
    write('real_error_casebook.md',base+'\n\n代表案例按模型/提示/任务/观察标签去重顺序选取，不按是否支持增强假设筛选。完整案例JSONL不截断；如下最多24例。\n\n'+case_text)
    common=ext['cross_model_shared_errors'];common_table=table(['样本','涉及模型数','真实错误/弃权设置'],[[r['sample_id'],r['model_count'],', '.join(x['cell'] for x in r['cells'])] for r in common[:60]])
    write('empirical_bottlenecks.md',base+'\n\n'+common_table+'\n\n'+('共同错误反映观察到的任务瓶颈，具体因果仍需原文证据及控制实验。' if complete else '本次未完成，尚不足以确定跨模型共同能力瓶颈或最主要五类原因。')+' 同题多设置关联，不当独立病例。\n')
    opportunities='''当前不实施增强。候选应由正式错误证据决定：原文字段/主体绑定校验、明确条件与覆盖的局部审查、精确算术执行、输出合法性与弃权处理等均是已有技术或适配，不宣称创新。CGPR只在真实交互/依赖/跨主体错误构成瓶颈且能击败同成本通用验证时值得保留；不能从最终收益错或本次协议问题直接确认。未来对照需同初始输出、同样本/模型/调用/Token预算，包含普通分步、执行反馈、通用测试及正确程序误报/改错。创新性仍须专项查重与未见结构/真实错误验证。'''
    for name in ('phase2_research_opportunities.md','enhancement_requirements.md'):write(name,base+'\n\n'+opportunities+'\n\n'+('本报告只列待验证研究机会，不确定最终方法。' if complete else '证据不足：需先完成正式实验，暂不选择最终增强路线。'))
    acceptance='任务书第1—3项继续保持已验收；第4项'+('正式结果、比较、观察错误及影响因素描述已生成，需结合局限逐项复核后确认验收' if complete else '未完成，正式实验及必要分析尚不足；第一阶段不能验收结束')+'。第5项增强保持延后。'
    write('PHASE1_FINAL_REPORT.md',base+'\n\n'+core+'\n\n'+tasks+'\n\n'+cmp+'\n\n'+phenomena+'\n\n'+opportunities+'\n\n'+acceptance+'''\n\n研究背景及国内外现状：phase1_literature_synthesis.md、literature_review.md；规则体系/数据构建：dataset_card.md、rule_semantics_specification.md；答案及质量：oracle_validation_report.md、dataset_quality_report.md、shortcut_baseline_report.md；原文方法/附录/源码阅读深度和局限依文献记录，不新增未经检索引用。模型选择/设置与冻结版本见formal_experiment_plan.md、BENCHMARK_FREEZE_REPORT.md。统计、任务、复杂度、泛化、对照、提示、错误、成本及图表分别见同名专项报告及figures/formal_v1。v1.0全部冻结内容和历史负结果保持原样。
''')
    current=base+'\n\n'+acceptance+'\n\n最新授权原文USER_FORMAL_EXECUTION_DIRECTIVE_20261214.md；6294/6924/145已获批准，不重复申请，但实际工程停机不能直接绕过。状态查询supervise_formal_v1.py；停止后不要盲目重跑失败receipt。正式题/Prompt/解析/SAP未改变。'
    for name in ('PROJECT_STATE.md','PHASE1_STATUS.md','EXPERIMENT_LOG.md','CLAIMS_AND_EVIDENCE.md','TASKBOOK_TRACEABILITY.md'):prepend(name,'# 2026-12-14 正式实验实际执行与诊断',current)
    prepend('PHASE1_ACCEPTANCE.md','# 任务书第4项当前验收',acceptance+'\n\n'+current)
    write('NEXT_STEPS.md','# 下一步\n\n'+acceptance+'\n\n'+('复核完整统计、源文错误证据及论文材料；不将候选增强视为原创结论。' if complete else '保留首批全部响应，审查冻结停止原因与影响范围；当前不得把剩余6174自动视为获准绕过工程门。最小处理方案见execution报告，不改v1.0。')+'\n\n禁止重复开发72次、额外采样或开展增强。\n')
    approval_path=ROOT/'configs/formal_v05/approval.json'
    approval=read(approval_path);approval['enabled']=False;approval['authorization_status']='completed' if complete else 'suspended_by_frozen_engineering_gate';approval['execution_record']=dict(received=integrity['received'],network_attempts=integrity['network_attempts'],complete=complete,stop_state=status['status'],no_budget_transfer=True);approval_path.write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(complete=complete,reports_written=True,observed_error_cases=len(cases),task4_accepted=False if not complete else 'requires_final_evidence_review'),ensure_ascii=False))
if __name__=='__main__':main()
