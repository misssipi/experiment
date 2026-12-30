"""Render six evidence reports from actual sealed local outputs, no model calls."""
import json,statistics,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v3'
def read(n):return json.loads((OUT/n).read_text(encoding='utf-8'))
def pct(x):return 'NA' if x is None else f'{100*x:.2f}%'
def num(x):return 'NA' if x is None else f'{x:.2f}'
def table(head,rows):
    return '| '+' | '.join(head)+' |\n| '+' | '.join(['---']*len(head))+' |\n'+''.join('| '+' | '.join(str(x).replace('|','/').replace('\n',' ') for x in r)+' |\n' for r in rows)
def write(name,body):(ROOT/'docs'/name).write_text(body,encoding='utf-8')
def main():
    ss=read('screening_summary.json');ds=read('decoupling_summary.json');ts=read('translation_summary.json');effects=read('paired_effects.json');totals=read('experiment_totals.json')
    tr=read('translation_scores.json');rr=read('rule_conversion_scores.json');screen=read('screening_scores.json');sel=read('selection.json')
    models=['qwen3_1.7b','qwen3_4b'];names={'qwen3_0.6b':'Qwen3-0.6B','qwen3_1.7b':'Qwen3-1.7B','qwen3_4b':'Qwen3-4B'}
    basic={m:sum(r['semantic_correct'] for r in screen if r['model']==m and r['method']=='step_by_step' and r['task'] in ('condition','subject','binding'))/18 for m in models}
    eligible=[m for m in models if basic[m]>=.7 and ds[m]['E2']['accuracy']>=.8 and max(effects[m]['E1_to_global_executor']['difference'],effects[m]['E1_to_local_executor']['difference'])>0]
    if eligible:primary=eligible[0];qualification='达到本轮预设开发筛选门，仍需新开发验证及独立最终集验证'
    else:
        primary=max(models,key=lambda m:(ds[m]['E2']['accuracy'],max(ds[m]['E5_global']['accuracy'],ds[m]['E5_local']['accuracy']),ss[m+'/step_by_step']['core_macro']))
        qualification='仅为本轮相对最值得继续的候选；尚未同时达到预设可靠转换及正增益门，不能称已验收增强主模型'
    choice={'primary_candidate':primary,'qualification':qualification,'eligible_models':eligible,'basic_stepwise_accuracy':basic,'criteria_path':'model_selection_criteria.json'}
    (OUT/'primary_selection.json').write_text(json.dumps(choice,ensure_ascii=False,indent=2),encoding='utf-8')
    common='''\n\n本轮为2026-12-16的Ollama0.40.22统一平衡子集：4B每题出现13—112秒的CPU耗时，按用户缩减许可完成36题与12实例；原72题/24实例的完整4B矩阵未完成，未执行项不冒充响应。0.6B和1.7B的完整72题及1.7B完整24实例保存在v2，本报告主表仅比较三模型共同子集。所有样本来自原376开发题，抽样在新结果前固定；不是未污染最终评估。全部本机CPU、Q4_K_M、原生Thinking关闭，无付费API/余额GET，无旧队列恢复。上轮0.40.21服务中断前326份成功响应及1份无响应请求审计单独保留，未混入本轮分母；因为框架版本改变，按原样本/Prompt/预算重建统一批次。v1.0和旧正式结果不改。统计为探索性，不能作强模型同题排名或最终方法创新声明。\n'''
    configs='''\n\n配置与复现：`results/lightweight_screening_v3/selection.json`、`configuration_lock.json`、`models/*.json`保存种子、样本ID、哈希、许可证、量化、框架、模板及权重文件校验。模型仅使用公开规则/状态/问题，Non-Thinking，temperature0，seed20261216，context8192，num_gpu0，num_thread8；第一轮输出上限1024。原始响应和完整payload见`raw/`；断点续跑`scripts/run_uniform_lightweight_v3.py`，仅新本地清单，已成功完全相同payload/digest复用。不要重跑旧正式supervisor。\n\n离线顺序：`scripts/check_lightweight_engineering.py`（11项）→`scripts/execute_lightweight_predictions_v3.py`（无Gold的E5）→`scripts/analyze_lightweight_screening_v3.py`→`scripts/report_lightweight_screening_v3.py`。已有原始响应不得覆盖；准备脚本已有模型结果时拒绝重抽/重写清单。\n'''
    modeltable=table(['模型/提示','正确/n','准确率','核心Macro','协议合规','可提取','输入/输出tokens','总秒/中位秒','p95秒'],[
        [names[k.split('/')[0]]+'/'+k.split('/')[1],f"{s['correct']}/{s['n']}",pct(s['accuracy']),pct(s['core_macro']),pct(s['protocol_rate']),pct(s['extractable_rate']),f"{s['input_tokens']}/{s['output_tokens']}",f"{s['wall_seconds']:.1f}/{s['median_seconds']:.2f}",num(s['p95_seconds'])] for k,s in ss.items()])
    resource_table=table(['设置','被采样题数/n','Ollama进程组RSS采样峰值GiB'],[[k,f"{s['resource_monitored_cells']}/{s['n']}",num(s['max_sampled_ollama_group_rss_bytes']/2**30 if s['max_sampled_ollama_group_rss_bytes'] else None)] for k,s in ss.items()])
    pairs=read('paired_bootstrap.json')
    citable=table(['配对B−A','共同n/模板簇','核心Macro差95%区间','Micro差95%区间'],[
        [r['b']+' − '+r['a'],f"{r['n']}/{r['clusters']}",str(r['core_macro_difference_95ci']),str(r['micro_difference_95ci'])] for r in pairs])
    write('lightweight_model_screening_report.md','# 轻量模型统一开发筛选实测\n\n'+modeltable+common+
        '\n## 样本覆盖与协议\n\n36题，六游戏×六任务×1，每游戏/任务6题；15个开发模板，结构层以本子集实际统计为准。核心任务18题。抽样seed20261216，规则数与模板使用均衡，不读Gold或模型结果；具体ID/覆盖见selection.json。覆盖的是开发集已有交互，不包含开发集中没有的结算机制；不宣称覆盖完整v1.0所有结构。\n\n本轮共216个计划单元且全部完成，使用原src.envelope_prompt消息/Schema及src.answer_protocol冻结评分，未修改评分器。原24份0.6B协议/配置不同，不复用、不混入分母。首2个实际清单单元完成模型加载/传输检查后续跑，其余流程继续按固定清单执行。\n\n## 配对不确定性\n\n'+citable+
        '\n区间为5000次模板聚类bootstrap、seed20261216；本开发面板仅15模板及每任务6题，无正式优效确认或跨游戏泛化保证。参数规模、量化后实际张量数量及模板实现均随模型变化，不能把一切差异因果归于参数量。\n\n## 资源\n\n'+resource_table+
        '\n资源监测为0.5秒采样Ollama/llama进程组RSS，含服务及下载客户端，可能重复统计共享页；0.6B前段未覆盖，不能把其已监测最大值当完整峰值。逐响应另有系统内存峰值与Ollama驻留快照，后者不是峰值显存。本轮CPU请求，驻留VRAM记录为0；峰值VRAM没有设备级实测，记NA。冷启动/热缓存和模型顺序混杂，p95仅为部署描述。\n'+configs)
    dec_table=table(['模型','条件','正确/n','定义','输入/输出tokens','总秒'],[
        [names[m],c,f"{d['correct']}/{d['n']}",'选中单规则六项有限检查' if c=='E2' else '全部参与者收益EM',f"{d['input_tokens']}/{d['output_tokens']}",num(d['wall_seconds'])] for m in models for c,d in ds[m].items()])
    effects_table=table(['模型','E1→全局E5错转对/对转错','E1→局部E5错转对/对转错','E2对但E1错','E4错误→E6正确'],[
        [names[m],f"{effects[m]['E1_to_global_executor']['wrong_to_correct']}/{effects[m]['E1_to_global_executor']['correct_to_wrong']}",
         f"{effects[m]['E1_to_local_executor']['wrong_to_correct']}/{effects[m]['E1_to_local_executor']['correct_to_wrong']}",effects[m]['E2_correct_E1_wrong'],effects[m]['oracle_model_execution_errors']] for m in models])
    write('capability_decoupling_report.md','# 能力解耦：12开发实例实测\n\n'+dec_table+
        '\nE6正确IR＋外部执行器为12/12（两模型共用同一确定性检查，不虚报48独立实例）。E3为全局IR生成过程，本身没有最终答案；其结构/逐规则质量见转换报告，E5_global是同一份预测IR的确定性执行。E4只给正确IR、状态和执行语义，模型自行计算；它是Oracle诊断，不是部署增强成绩。\n'+effects_table+common+
        '\n## 能回答与不能回答的因果问题\n\nE4→E6在正确IR前提下测到执行/聚合的可补偿空间，但不能把所有E4错误细分为纯四则算术。E1→E5同时改变语义转换提示和执行路径，错转对是配对任务改善，不能全部归因于外部算术。E2只测预选一条规则，其正确且E1错误不证明其余规则都正确，也不独自证明组合推理是唯一瓶颈。E5的可执行错误提供语义转换/规则组合错误证据；程序正常运行并非正确性证明。\n\n## 信息隔离\n\n12实例为六游戏各4个group，含基础、奖励/罚款、转移、税收再分配；复杂扩展只在原开发允许的游戏中出现。E2输入按公开文本的helper引用闭包保留，快照还保留完整基础阶段；输出仅目标单条。离线Oracle依赖检查确认必要规则和输入未缺失，该检查只验证公开选择算法，不把隐藏依赖或正确表达式放入提示。\n\nE4/E6的正确IR由已有开发构建器离线推导，与闭式/事件账本交叉核验，置于diagnostic_inputs。普通模型worker拒绝该目录、oracle响应和标准答案文件；E5为另一个干净进程，只读公开实例及预测IR，不导入模板/oracle。Python审计钩子是工程隔离，未声称OS级安全证明。\n'+configs)
    trans_table=table(['模型/转换','结构完整','规则覆盖','条件行为','主体','输入读集合','表达式行为','依赖读集合','可执行','最终收益EM','调用','输入/输出tokens','总秒'],[
        [names[m]+'/'+mode,pct(t['structure_success']),pct(t['rule_coverage']),pct(t['condition_behavior_pass']),pct(t['subject_correct']),pct(t['variable_reads_match']),pct(t['expression_behavior_pass']),pct(t['dependency_reads_match']),pct(t['execution_success']),pct(t['semantic_correct']),str(t['calls'])+'/'+str(t['new_calls']),f"{t['input_tokens']}/{t['output_tokens']}",num(t['wall_seconds'])] for m in models for mode,t in ts[m].items()])
    local_pair=table(['模型','全局→局部错转对','对转错','双对','双错'],[[names[m],effects[m]['global_to_local']['wrong_to_correct'],effects[m]['global_to_local']['correct_to_wrong'],effects[m]['global_to_local']['both_correct'],effects[m]['global_to_local']['both_wrong']] for m in models])
    write('local_vs_global_translation_report.md','# 局部与全局转换实测\n\n'+trans_table+'\n'+local_pair+common+
        '\n## 预算与实现\n\nA一次转换全规则，输出上限2048。B按原始公开规则排列每组≤4条转换，累计输出上限严格2048；各块都给必要公开依赖上下文，固定r_R编号引用由确定性程序合并。B为受限最小原型，没有验证/反馈/重试增强。每实例的调用数、重复输入、实际输出及墙钟均完整计入；两组并非输入tokens或总计算量完全匹配，不能将增益完全归因于局部分解。表中单规则指标为先按实例宏平均，避免大规则集支配均值。\n\n条件/表达式正确性是原状态及预先生成合法单字段±1扰动上的行为检查。评分端用正确中间环境隔离评估转换；这些Oracle环境从未进入真实推理。有限通过不等于全域语义等价。输入/依赖读集合采用AST集合对照，代数等价改写可产生不同读集合，因此它们是保守结构指标，不是单独的语义错误真值。\n\n可执行率包含完整规则覆盖、无未知变量/环、类型合法、受限运算及依赖调度。输出JSON合法与IR可执行是不同指标；预算截断数见translation_summary.json。原文文本顺序已打乱，固定分组并不保证每组具有最佳语义闭包；其价值需要后续同输入预算、随机/语义分组对照进一步确认。\n'+configs)
    error_rows=[]
    for m in models:
        for mode in ('global','local'):
            rules=[r for r in rr if r['model']==m and r['condition']==mode];cells=[r for r in tr if r['model']==m and r['condition']==mode]
            for label,count,level in [
                ('无法形成完整合法IR',sum(not r['structure_success'] for r in cells),'明确：实例'),
                ('规则遗漏',sum(not r['present'] for r in rules),'明确：规则'),
                ('条件行为检查失败',sum(r['present'] and not r['condition_behavior_pass'] for r in rules),'有限探针证据：规则'),
                ('主体绑定不一致',sum(r['present'] and not r['subject_correct'] for r in rules),'明确：规则'),
                ('输入变量读集合不一致',sum(r['present'] and not r['variable_reads_match'] for r in rules),'候选解释：规则'),
                ('收益表达式行为失败',sum(r['present'] and not r['expression_behavior_pass'] for r in rules),'有限探针证据：规则'),
                ('依赖读集合不一致',sum(r['present'] and not r['dependency_reads_match'] for r in rules),'候选解释：规则'),
                ('执行失败',sum(not r['execution_success'] for r in cells),'明确：实例'),
                ('可执行但收益错误',sum(r['execution_success'] and not r['semantic_correct'] for r in cells),'明确：实例')]:error_rows.append([names[m],mode,label,count,level])
    write('lightweight_error_analysis.md','# 轻量模型错误证据与边界\n\n'+table(['模型','转换','观察','计数','证据单位'],error_rows)+common+
        '\n错误标签可重叠，规则与实例分母不同，不能相加得到错误总数。全部逐规则检查见rule_conversion_scores.csv，逐实例及真实输出路径见translation_scores.csv和predicted_execution.json。没有用模型自述思维链当作已证实内部机制。\n\n执行顺序：拓扑排序确定性执行，明确未知依赖/环可定位；但本轮没有单独已验证的“模型内部执行顺序错误”标签，不能从最终答案错误推断。数值计算与最终聚合：正确IR下E4错误显示执行/聚合困难，未逐算式独立标注，不能全部算作纯算术。对E5，受限执行器的规则执行正确性由通用fixture及E6检查支持；它不能修复错误条件、错误主体、遗漏规则或错用快照。\n\n五种现象的证据分别为：E2对且E1错（仅选中单规则理解，非整题规则全对）；E4错/E6对（正确IR执行补偿）；E2有限检查通过且全局IR失败（局部目标与全局结构不对称，需匹配更多目标验证）；E5可执行但错误（明确部署语义风险）；E6全对且预测IR仍失败（外部计算无法消除翻译错误）。整体不能粗暴二分为“只缺语义”或“只缺组合”。\n\n本阶段没有反馈修复实验，不把E1→E5配对改善叫作已验证局部修复率，也不声称误修风险已验收。后续需对真实原始规则和失败IR进行独立人工审核；当前单Agent分析，无虚构第二标注者一致性。\n'+configs)
    choice_table=table(['模型','基础三任务Stepwise','E2局部目标检查','全局/局部E5','Stepwise核心Macro','E5局部总秒'],[
        [names[m],pct(basic[m]),pct(ds[m]['E2']['accuracy']),pct(ds[m]['E5_global']['accuracy'])+'/'+pct(ds[m]['E5_local']['accuracy']),pct(ss[m+'/step_by_step']['core_macro']),num(ts[m]['local']['wall_seconds'])] for m in models])
    write('primary_model_selection.md','# 主要增强对象选择\n\n当前选择：**'+names[primary]+'**。'+qualification+'。\n\n'+choice_table+common+
        '\n选择规则已在较大模型输出前写入model_selection_criteria.json：基础条件/主体/绑定≥70%，E2选中单规则有限检查≥80%，且预测IR执行路径相对E1提供正改善证据时优先较小1.7B；否则比较4B的语义转换及部署成本。如果两者均不满足，明确标记暂定候选，不为了交付一个名称虚报可靠性。\n\n0.6B完成全部同题筛选，但未作为第二轮主要对象，不以最低基础正确率代表最好增强对象。8B本轮未下载/调用，跨家族泛化尚未验证。12个E2目标不足以保证所有规则语义转换可靠；正式方法选择需要新的开发验证，最终效果需要独立封存测试。\n'+configs)
    budget_rows=[]
    for m in models:
        for mode in ('direct','step_by_step'):
            s=ss[m+'/'+mode];budget_rows.append([names[m],mode,f"{s['wall_seconds']/s['n']:.2f}",f"{540*s['wall_seconds']/s['n']/3600:.2f}"])
        for mode in ('global','local'):
            s=ts[m][mode];budget_rows.append([names[m],'IR-'+mode,f"{s['wall_seconds']/12:.2f}",f"{540*s['wall_seconds']/12/3600:.2f}"])
    estimates={m:540*(ss[m+'/direct']['wall_seconds']/36+ss[m+'/step_by_step']['wall_seconds']/36+ts[m]['global']['wall_seconds']/12+2*ts[m]['local']['wall_seconds']/12)/3600 for m in models}
    advantage={m:ts[m]['local']['semantic_correct']>ts[m]['global']['semantic_correct'] for m in models}
    write('algorithm_design_evidence.md','# 算法设计的真实开发证据\n\n本轮共'+str(totals['unique_model_calls'])+'次实际本地模型调用，推理墙钟累计'+num(totals['inference_wall_seconds']/60)+'分钟；付费API0、余额GET0。不同条件的完全相同payload/digest已复用，逻辑响应记录不直接当传输次数。下载与准备时间另列，不能把免费API称为零设备成本。\n\n'+effects_table+common+
        '\n## 模块证据分级\n\n确定性精确有理数执行、类型校验、完整覆盖检查、依赖调度及helper/收益分离，已有11项工程检查与12个E6 Oracle实例的可复核证据。它们属于成熟基础模块，E6不代表模型增强成绩。\n\n局部转换是否优于全局：1.7B='+str(advantage['qwen3_1.7b'])+'，4B='+str(advantage['qwen3_4b'])+'（仅按本轮最终收益观察比例严格更高判断，非显著性或等计算量结论）。局部分解、变量引用约束和证据锚定可以作为后续最小候选，但本轮没有自适应调度、语义反馈或修复对照，不能据此立项完整创新框架。\n\n下一步优先实现可审计的公共语义转换接口与分阶段小规模执行链；先解决本轮明确的遗漏、主体和条件/表达式失败，再比较普通全局NS、固定分组及证据依赖分组。在同模型同预算B2/B3/B4通过前，不预定CGPR，不声称创新或强模型替代已成立。\n\n## 本机成本外推\n\n'+table(['模型','方法','观测均秒/题','540题小时情景'],budget_rows)+
        '\n若下一轮暂按540题×五方法，将Direct、Stepwise、全局IR、局部IR、局部IR+一轮完整等成本重试作为五个成本代理，则1.7B约'+num(estimates['qwen3_1.7b'])+'设备小时，4B约'+num(estimates['qwen3_4b'])+'设备小时，两模型合计'+num(sum(estimates.values()))+'小时。这里第五方法只是成本情景，不是已实现算法或性能预测；尚未单测PAL，因此全局IR不能冒充PAL成绩。\n\n该外推按开发平均时间线性缩放，正式长文本/额外修复、热降频、并发负载及更大上下文可能明显增加时间；建议额外报告×1.5和×2压力情景。模型下载通常一次性，峰值内存见筛选报告，不能跨题数线性放大。未测功率、电量、电价，人民币电费为NA；本地API费0。未来强模型Thinking对照本轮没有执行或预算授权。\n'+configs)
    print(json.dumps({'primary':choice,'540_five_method_hours_scenarios':estimates},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
