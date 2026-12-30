"""Write a reviewable preparation package, never changes the sealed experiment."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import sys
import os

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/enhancement_phase1_v1'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def md(n,s):(OUT/n).write_text(s+'\n',encoding='utf8')
def table(h,rs):return '\n'.join(['| '+' | '.join(h)+' |','| '+' | '.join(['---']*len(h))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rs])

def main():
    m=read(OUT/'enhancement_phase1_dataset_manifest.json');p=read(OUT/'enhancement_phase1_prompt_config.json');checks=read(OUT/'preflight_checks.json')
    smoke=read(OUT/'smoke_validation.json') if (OUT/'smoke_validation.json').exists() else {'status':'pending','received':0}
    jobs=read(OUT/'jobs.json');gold={r['sample_id']:r for r in map(json.loads,(OUT/'offline_reference/gold.jsonl').read_text(encoding='utf8').splitlines())}
    samples={r['sample_id']:r for name in ('main','supplemental','accounting','smoke') for r in map(json.loads,(OUT/'public'/(name+'.jsonl')).read_text(encoding='utf8').splitlines())}
    old=read(ROOT/'results/lightweight_thinking_v1/screening_scores.json');costs={}
    for method in ('B0','B1','B2','M2'):
      js=[j for j in jobs if j['method']==method];proxy=0
      for j in js:
        task=samples[j['sample_id']]['task_type'];vals=[r['wall_seconds'] for r in old if r['model']=='qwen3_1.7b' and r['method']==('direct' if method=='B0' else 'step_by_step') and r['task']==task];proxy+=statistics.mean(vals)
      costs[method]={'calls':len(js),'historical_task_matched_proxy_hours':proxy/3600,'planning_hours':proxy/3600*(1.25 if method in ('B2','M2') else 1),'new_method_overhead_assumption':1.25 if method in ('B2','M2') else 1}
    hours=sum(x['planning_hours'] for x in costs.values());smoke_ratios={};smoke_proxy=None
    if (OUT/'smoke_scored_rows.json').exists():
      smoke_rows=read(OUT/'smoke_scored_rows.json')
      for method in ('B2','M2'):
        ratios=[]
        for r in smoke_rows:
          if r['method']!=method:continue
          historical=statistics.mean(x['wall_seconds'] for x in old if x['model']=='qwen3_1.7b' and x['method']=='step_by_step' and x['task']==r['task'])
          ratios.append(r['wall_seconds']/historical)
        smoke_ratios[method]={'n':len(ratios),'ratios_vs_historical_same_task_mean':ratios,'mean':statistics.mean(ratios) if ratios else None,'unpaired_descriptive_only':True}
      if all(smoke_ratios[k]['mean'] for k in ('B2','M2')):
        smoke_proxy=costs['B0']['planning_hours']+costs['B1']['planning_hours']+sum(costs[k]['historical_task_matched_proxy_hours']*smoke_ratios[k]['mean'] for k in ('B2','M2'))
    dump('cost_forecast.json',{'methods':costs,'planning_hours':hours,'stress_1_5x_hours':1.5*hours,'stress_2x_hours':2*hours,'smoke_descriptive_ratios':smoke_ratios,'smoke_ratio_illustrative_hours':smoke_proxy,'smoke_ratio_stress_1_5x_hours':smoke_proxy*1.5 if smoke_proxy else None,'smoke_ratio_stress_2x_hours':smoke_proxy*2 if smoke_proxy else None,'paid_API_cost':0,'electricity_cost':None,'smoke_wall_seconds':smoke.get('wall_seconds'),'not_confidence_interval':True,'not_runtime_limit':True})
    status='冒烟工程检查通过，正式全量等待用户确认' if smoke.get('engineering_passed') else '冒烟未完成或工程检查未通过；正式全量保持关闭'
    common='本包是开发实验准备与冒烟检查，不含正式增强效果结果。探索性错误归因仅用于提出可检验假设，不视为已证实的内部机制。本轮不启动4B、付费API、训练、消融、Few-shot、动态引导或多轮修复。'
    scope=table(['部分','题量','调用数','统计用途'],[
      ['平衡主面板',144,576,'六游戏×六任务×4；主要T3 n=24；Core n=72'],
      ['完整配套补充',m['supplemental_n'],m['supplemental_n']*4,'两组全部直接收益项、条件、数值字段；单独统计'],
      ['记账控制',16,'64','16原题×原始/澄清×B1/M2；8状态组，独立于主面板'],
      ['冒烟',8,8,'六答案类型、四方法，永久排除效果评估'],
      ['待批准全量',m['total_main_panel_n']+32,m['planned_full_calls'],'主扩展面板190题及控制32题面']])
    md('enhancement_phase1_experiment_plan.md','# 结构化推理增强：冻结实验计划\n\n'+status+'。\n\n'+common+'\n\n'+scope+'''

主模型为固定qwen3:1.7b，历史digest 8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7，Q4_K_M，Ollama0.40.22，CPU num_gpu=0、num_thread=8、num_ctx=16384、num_predict=8192、temperature=0.6、top_p=0.95、top_k=20、min_p=0、seed=20261216，原生Thinking ON。输出上限包括Thinking与最终答案。单独Thinking Token无记录，NA，另存字符数和联合输出Token。保持历史模型模板、模型参数、量化与冻结答案协议。

B0/B1逐字复用src.envelope_prompt.messages的Direct/Stepwise；B2/M2共享完全一致的Stepwise基础，只追加各自固定的补充核查，不要求额外输出字段。B2为通用阅读、过程和结论检查，M2为用户指定的A/B/C组合。实际GGUF Tokenizer测得两组新增提示均158 Token，完整system均297 Token；词内容仍不同，等输入长度不等于实际计算量相同。完整提示与Token IDs见prompt_config及tokenizer_measurements。

面板在冒烟结果出现前冻结。按公开元信息优先选择未用于既有轻量模型响应诊断的开发组：公共物品和信任各4组；其余四博弈没有足够未用开发组，使用原生成器生成16个新开发状态组，参数在合法域内，规则语义保持。均复用已有开发模板，不声称模板OOD或完全未曝光。两组完整配套额外46题，保留原144题的平衡指标，扩展面板190题统计另列，不用重复辅助题改变主要终点权重。

主要终点为原24道T3全部参与者最终收益EM；重要辅助为原144题Core Macro、Overall，各任务/博弈、协议、截断与资源。对M2与B0/B1/B2分别同题配对，报告双对、错转对、对转错、双错；修复率分母为基线错误，退化率分母为基线正确。按状态组配对Bootstrap5000次、seed20261216；模板聚类作敏感性，McNemar仅补充，所有结论探索性。T3单题对应4.17个百分点，原平衡Core单题对应1.39个百分点；5个百分点Core门在本面板至少需要净修复4题。

用户预设工程判据原样保留：相较B1 Core提升至少5个百分点且优于B2、T3未下降才建议模块消融；2—5个百分点结合区间与错误考虑扩样；不足2个百分点暂不认实用；未优于B2不称针对性额外优势。预先解释“优于B2”为Core严格高于，同时独立报告T3与B2差异，不用总准确率代替主要终点。阈值不代表统计显著性，不自动进入下一阶段。A6主导时优先审查记账控制。成本比>1.5或截断率增加≥2个百分点作为本轮额外资源风险提示，不能替代用户成功门。

方法顺序为种子固定的题目打乱及四行平衡Latin顺序，每题四方法各一次；序列存jobs.json。输入/输出预算和调用数单列，不假定同长度消除了缓存、温度采样、热降频、时段及输出长度混杂。无答案修复式重试。基础设施失败保存pending/error、停止；不自动重放未知结果。断点续跑只跳过同payload哈希且已收到响应的单元。停止新运行只需创建本目录pause.requested，不改旧队列停止门。

冒烟的8个预定单元覆盖六答案类型及四方法。其准确率不用于效果选择、修改提示或统计成功；工程检查关注可传输、Thinking参数生效、原Schema可评分、无截断和记录完整。若出现格式或截断问题，保留失败并报告，不靠修复式重试或降低历史预算要求过门。

复现：prepare_enhancement_phase1.py准备后拒绝重抽；run_enhancement_phase1.py默认只检查；--stage formal --run仍要求authorization.json中明确用户确认记录及formal_enabled=true。当前false，脚本不会自行修改正式授权。analyze_enhancement_phase1.py只在该阶段完成且worker退出后评分。
''')
    reused=[g for g in m['groups'] if g['cohort']=='main' and g['source']=='existing_unused_development_group'];fresh=[g for g in m['groups'] if g['cohort']=='main' and g['source']!='existing_unused_development_group']
    md('enhancement_phase1_data_isolation_audit.md','# 数据隔离与使用历史审计\n\n'+common+'\n\n'+f"原development包含64个状态组，既有轻量筛选/解耦使用46组。全历史raw输入扫描{m['historical_overlap']['history_scan']['historical_raw_files_inspected']}份记录并比对公开规则文本+状态签名。最终优先复用{len(reused)}个未参与这些响应诊断的开发组，另生成{len(fresh)}组新状态；复用组清单、来源ID、模板、规则数量及原始样本映射见dataset_manifest。\n\n"+'''
旧72题及其实际规则/状态签名均排除；不仅仅更换sample_id。新生成的主、控制、冒烟状态分别检查与已知历史推理输入和彼此不重合。配套题按设计与所属主综合题共用状态，作为组内证据而非独立样本。控制的原始/澄清题面按设计同状态同答案。

历史正式阶段曾报告整份2419条Gold曝光，既有开发模板和部分开发状态并非Gold-naive。本轮“未用于方法设计”的可操作范围是未进入既有轻量响应诊断的状态组，不能擦除历史Gold曝光。新状态由原开发生成器推导，模板已知；不将本面板称最终独立测试、跨模板泛化或未污染评测。未读取正式private_gold或封存最终题面/答案来选题；仅按既有公开冻结清单核验字节哈希。

离线准备进程导入原模板、闭式参考、事件账本和受限表达式注释，38组全部交叉一致；新文件仅落在独立结果目录。离线参考在offline_reference/gold.jsonl，含答案与轨迹，仅组织/评分访问。Worker只读已冻结public/jobs/config，审计钩子拒绝private_gold、offline_reference、diagnostic_inputs、Gold及生成器模块，网络只允许固定localhost11435；这是应用层隔离，不声称OS级证明。

推理body严格白名单：natural_language_rules、participants、game_state、question、answer_format、public_constraints。题目/模板/状态组ID仅存请求外层组织元信息；模型不接收模板ID、Gold答案、参考执行轨迹、离线错误标签或规则公式注释。公开编号规则ID是题面必需内容，保留。B2/M2只追加固定公开任务检查指令，未按目标Gold或单题错误选择模块。

原37项公开冻结路径和2074项既有结果/配置/报告输入均在准备前后核验，原始响应、冻结评分器和Benchmark不改。后续新增项目日志说明本轮准备，不覆盖旧结论。上轮部分2026-12-21追加日志有问号乱码，本轮依据原始JSON与可读报告核对，保留乱码原件并新增UTF-8记录，不把乱码当缺失证据的替代解释。
'''+ '\n\n复用组：\n\n'+table(['新状态组','历史状态组','模板'],[[r['group_id'],r['source_group_id'],r['template_id']] for r in reused]))
    controls=[r for r in samples.values() if r['cohort']=='accounting'];originals=[r for r in controls if r['wording_id']=='original'];reviews=[]
    for o in originals:
      c=next(r for r in controls if r['group_id']==o['group_id'] and r['task_type']==o['task_type'] and r['wording_id']=='clarified')
      assert o['natural_language_rules']==c['natural_language_rules'] and o['game_state']==c['game_state'] and o['question']==c['question']
      assert gold[o['sample_id']]['answer']==gold[c['sample_id']]['answer']
      reviews.append({'original_id':o['sample_id'],'clarified_id':c['sample_id'],'group_id':o['group_id'],'unchanged_fields':['rules','state','question','answer_format'],'gold_unchanged':True,'reviewer':'single agent; no independent human review claimed','review':'Clarifies signed sum of numbered items; no change to original inclusion, activation or override semantics'})
    dump('accounting_semantic_review.json',reviews)
    review_sections=['# 离线答案材料：记账改写逐组复核','仅用于语义复核与评分，禁止接入模型推理或检索。逐组说明为单Agent核对，不代表独立人工复核。']
    for gid in sorted({r['group_id'] for r in originals}):
      rs=[r for r in originals if r['group_id']==gid];s=rs[0]
      review_sections.append('## '+gid+'\n\n状态：`'+json.dumps(s['game_state'],ensure_ascii=False)+'`\n\n原规则：\n\n'+'\n'.join('- '+r['rule_id']+'：'+r['text'] for r in s['natural_language_rules'])+'\n\n原约束：'+s['public_constraints']+'\n\n原题与不变标准答案：\n\n'+'\n'.join('- '+r['question']+'；参考：`'+json.dumps(gold[r['sample_id']]['answer'],ensure_ascii=False)+'`' for r in rs)+'\n\n核对：仅向public_constraints追加统一记账定义；所有规则、状态、问句、答案均保持。初始资源只在原规则已列明时计入，成本按对应条款扣除，条件、互斥与覆盖不变。')
    (OUT/'offline_reference/accounting_review_cases.md').write_text('\n\n'.join(review_sections)+'\n',encoding='utf8')
    clarification=next(r for r in controls if r['wording_id']=='clarified')['public_constraints'].split('记账定义说明：')[1]
    md('enhancement_phase1_accounting_control_report.md','# 收益记账口径控制：准备与语义复核\n\n'+f"状态：正式调用0，16原题×原始/澄清×B1/M2=64个待批准调用，独立8状态组，不混入主准确率。\n\n澄清追加文本：\n\n> 记账定义说明：{clarification}\n\n"+'''
原规则逐字保留，状态、问句、答案Schema及参考答案完全不变。单Agent逐条复核16对：原编号初始资源本就应计入，成本本就通过相应扣减编号计入，helper本就不独立入账；澄清只解释这些已有约束，不增加数值、有效规则ID、Gold结果或轨迹。各原题/改写题及核对记录见public/accounting.jsonl和accounting_semantic_review.json；未虚构独立人工审查或双人一致性。用户可在正式确认前审阅这些等价性说明。

控制包括公共物品、信任、独裁者和最后通牒各两组，每组综合与识别各一题。前三类显式初始资源和成本，最后通牒区分pot/offer和手续费；不声称四类均有相同初始资源结构。两个题面共用Gold，方法顺序仍按固定序列。预先分别报告B1/M2原题准确率、澄清后准确率、同题四格转移、每方法澄清收益及方法×题面差异；按8状态组聚类，仅探索性。若改写使B1追平M2，支持部分增益来自记账定义明确化的解释，不能直接推断模型内部机制。

尚无真实控制实验结果，不预先归因M2收益，也不修改原Benchmark。
''')
    ctable=table(['方法','调用数','历史任务匹配小时代理','含提示开销的计划小时'],[[k,v['calls'],f"{v['historical_task_matched_proxy_hours']:.2f}",f"{v['planning_hours']:.2f}"] for k,v in costs.items()])
    md('enhancement_phase1_cost_analysis.md','# 调用与CPU运行成本检查\n\n'+ctable+f'\n\n待批准正式共824次，其中平衡144题×4=576次、配套46题×4=184次、独立控制64次；冒烟另8次，不转移预算。历史同任务均值线性外推为8.39设备小时，对B2/M2额外假设25%开销后约{hours:.2f}小时；×1.5和×2压力情景为{hours*1.5:.2f}/{hours*2:.2f}小时。这些是假设情景，不是置信区间、费用上限或完成保证。\n\n'+'''
历史Direct长尾明显，均值高于Stepwise，不能因果归为提示效率。新增提示可能产生更长Thinking乃至截断；相同158 Token只控制输入长度，不控制实际联合输出Token和时长。单次8192上限，1.7B历史吞吐及负载可能变化，最坏时长可远超×2情景。8个冒烟单元非随机任务样本，既不能预测增强成绩，也不能可靠估计全量尾部。

只使用本机CPU，付费API0；未实测功率/电价，电费NA。为避免原模型目录写权限问题，新建工作区隔离模型库，复制约1.36GB权重及小型元数据；GGUF逐字节哈希一致，恢复历史8f688...不可变manifest，template/details/capabilities一致，parameters仅展示顺序不同、语义完全相同。使用固定0.40.22，不接触系统0.40.24模型服务；Tokenizer服务在冒烟前停止，不与生成竞争CPU。没有下载模型或自动升级。
'''+ '\n\n冒烟当前记录：\n\n```json\n'+json.dumps(smoke,ensure_ascii=False,indent=2)+'\n```')
    if smoke_proxy:
      with (OUT/'enhancement_phase1_cost_analysis.md').open('a',encoding='utf8') as f:
        f.write(f'\n\n冒烟成本预警：B2/M2各只有2个不同任务单元，其时长与历史同任务Stepwise均值的描述性倍率分别约{smoke_ratios["B2"]["mean"]:.2f}/{smoke_ratios["M2"]["mean"]:.2f}。用这些极小样本倍率替换25%开销假设，得到约{smoke_proxy:.2f}小时的提示性情景，×1.5/×2约{smoke_proxy*1.5:.2f}/{smoke_proxy*2:.2f}小时。题目和运行时段不同，这不是配对成本效应或可靠预测，但已提示9.17小时可能偏乐观；不因该观察更改已冻结提示或成功判据。\n')
    md('enhancement_phase1_experiment_report.md','# 可行性验证：准备阶段报告\n\n'+status+'。\n\n'+scope+'\n\n'+common+f"\n\n实际Tokenizer：B2/M2新增提示{p['extra_tokens']['B2']}/{p['extra_tokens']['M2']} Token，完整system {p['full_system_tokens']['B2']}/{p['full_system_tokens']['M2']} Token。最大主/控制消息输入估计{checks['max_rendered_input_tokens']} Token，加8192输出帽低于16384上下文。实际运行input Token以Ollama响应为准。\n\n"+'''
已完成三路参考交叉检查、原协议所有准备题的正确参考封装兼容检查、公开输入白名单、历史版本/digest/参数、状态重合、固定方法顺序及未授权正式启动阻断检查。冒烟仅测试管线，模型答错不会触发修复或筛题；最终状态与逐响应原文见smoke_validation、smoke_scored_rows和raw/smoke。

风险：24道主要T3样本导致较宽区间；模板复用及旧Gold曝光限制独立性；公共物品/信任来自剩余较复杂开发组，其他游戏使用新数值，来源与结构混杂；只匹配输入提示长度；新增引导可能加长Thinking、导致截断或误改正确结果；记账澄清尚无独立人工复核。对此如实分层报告，不通过事后删题或调阈值掩盖。

正式结果文件与四类效果图在824个预定单元完整、worker退出后才生成；当前不填充虚构的正式performance、paired、error-transitions或错误迁移图。准备图仅展示真实题量与成本情景。统计脚本已提供，正式错误转移默认Unknown待证据评阅，不能把脚本初始标签当已完成归因。

下一动作仅为用户审阅本包并确认是否启动1.7B正式全量。本次不授权自动消融或4B。授权开关仍为formal_enabled=false；此前付费队列的pause和资金停止门完全保留。
''')
    md('enhancement_phase2_decision.md','# 下一阶段决策状态\n\n尚未进行正式增强效果评估，当前不能决定进入消融，也不能宣称M2有效或创新。\n\n'+status+'。\n\n待用户确认后最多启动本包824个固定1.7B单元；正式结果需按已冻结评价方案判断。即使达到工程门，也只建议后续消融并等待新的明确指令，不自动进入动态引导、Few-shot、训练或跨模型全量。\n\n原模型选择及IR可靠性门保留。')
    run=read(OUT/'enhancement_phase1_run_manifest.json');run.update(status='preparation_complete_awaiting_confirmation' if smoke.get('engineering_passed') else 'preparation_smoke_pending_or_failed',smoke_model_calls=smoke.get('model_attempts',smoke.get('received',0)),formal_model_calls=0,smoke_validation=smoke,historical_planning_hours=hours,smoke_illustrative_hours=smoke_proxy,expected_hours=smoke_proxy or hours,formal_runtime_services_stopped=True)
    dump('enhancement_phase1_run_manifest.json',run)
    # Preparation figures use observed counts / explicitly labeled forecasts only.
    os.environ['MPLCONFIGDIR']=str(OUT/'mpl_cache')
    sys.path.insert(0,str(ROOT/'.research-libs'));import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    dest=OUT/'figures';dest.mkdir(exist_ok=True)
    fig,ax=plt.subplots(figsize=(8,4));ax.bar(['balanced main','supplement','control wordings','smoke'],[144,46,32,8]);ax.set_ylabel('Prepared question forms');ax.set_title('Prepared development panel; no effectiveness results')
    for ext in ('png','pdf','svg'):fig.savefig(dest/('preparation_panel_counts.'+ext),dpi=300,bbox_inches='tight')
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4));ax.bar(list(costs),[v['planning_hours'] for v in costs.values()]);ax.set_ylabel('CPU hours (planning scenario)');ax.set_title('Historical task-matched proxy; B2/M2 assume +25%')
    for ext in ('png','pdf','svg'):fig.savefig(dest/('preparation_cost_forecast.'+ext),dpi=300,bbox_inches='tight')
    plt.close(fig)
    dump('preparation_artifact_manifest.json',{'files_sha256':{x.relative_to(ROOT).as_posix():sha(x) for x in OUT.rglob('*') if x.is_file() and x.suffix in ('.json','.jsonl','.csv','.md','.png','.svg','.pdf') and x.name!='preparation_artifact_manifest.json'},'formal_calls':0,'smoke':smoke,'note':'live service logs excluded; every returned raw JSON included'})
    print(json.dumps({'status':status,'planned_calls':824,'planning_hours':hours,'smoke':smoke},ensure_ascii=False))

if __name__=='__main__':main()
