"""Distinct research reports from audited real partial-analysis artifacts."""
from pathlib import Path
from collections import Counter,defaultdict
import json,re,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/phase1_partial_analysis_v1'
DS='deepseek_official|deepseek-flash|';D=DS+'direct';S=DS+'step_by_step'
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def lines(name):return [json.loads(s) for s in (OUT/name).read_text(encoding='utf-8').splitlines() if s.strip()]
def pct(x):return '未估计' if x is None else f'{x:.2%}'
def pp(x):return '未估计' if x is None else f'{x*100:+.2f}个百分点'
def ci(x,scale=100):return '未估计（不足2模板）' if x is None else f'[{x[0]*scale:.2f}, {x[1]*scale:.2f}]'+(' %' if scale==100 else '')
def table(headers,rows):
    def clean(x):return str(x).replace('|','&#124;').replace('\n',' ')
    return '| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+''.join('| '+' | '.join(clean(x) for x in r)+' |\n' for r in rows)+'\n'
def method(cell):return 'Direct' if cell.endswith('|direct') else 'Stepwise'
def codeblock(obj,language='json'):
    text=json.dumps(obj,ensure_ascii=False,indent=2) if language=='json' else str(obj)
    fence='`'*max(3,1+max((len(x) for x in re.findall(r'`+',text)),default=0))
    return fence+language+'\n'+text+'\n'+fence+'\n\n'
def write(name,title,body):
    head=f'# {title}\n\n阶段性离线分析，快照：{read("snapshot.json")["at"]}。本报告不是完整正式实验结果；新增API调用0，Benchmark/Prompt/Gold/主评分器/SAP均未修改。结论限于已观察覆盖，原完整A方案仍未完成。\n\n'
    foot='\n机器可读依据：`../results/phase1_partial_analysis_v1/`；图表：`../figures/phase1_partial_analysis_v1/`；复现入口：`../scripts/analyze_phase1_partial.py`。原始响应不覆盖，旧服务商DeepSeek70份不进入官方DS主结果。\n'
    (ROOT/'docs'/name).write_text(head+body+foot,encoding='utf-8')

def main():
    p=read('performance.json');st=read('strata.json');cov=read('coverage.json');summary=read('analysis_summary.json');pair=read('paired_comparison.json');supp=read('supplementary_analysis.json');sen=read('sensitivity.json');cont=read('contrasts.json');errors=read('error_summary.json');reg=read('exploratory_regression.json')
    snapshot=read('snapshot.json');sets=read('analysis_sets.json');cross=read('cross_model_exploratory.json');conditional=read('conditional_contrast_failures.json')
    primary=pair['primary_core_macro'];micro=pair['micro'];joint=micro['joint']
    metrics=table(['方法','响应n','模板数','总体Micro SAA','95%模板区间','核心三任务Macro SAA','核心Macro 95%区间','辅助Micro SAA'],[[method(c),p[c]['overall']['n'],p[c]['overall']['templates'],pct(p[c]['overall']['rates']['semantic_correct']),ci(p[c]['overall']['ci95']['semantic_correct']),pct(p[c]['core_task_macro']['estimate']),ci(p[c]['core_task_macro']['ci95']),pct(p[c]['auxiliary']['rates']['semantic_correct'])] for c in (D,S)])
    protocol=table(['方法','n','Strict PC','Deterministic Extractability','SAA','E2E','不可提取数','可提取但语义错'],[[method(c),p[c]['overall']['n'],*(pct(p[c]['overall']['rates'][flag]) for flag in ['protocol_valid','interpretable','semantic_correct','end_to_end_correct']),p[c]['overall']['n']-p[c]['overall']['counts']['interpretable'],supp['valid_semantic_wrong'][c]] for c in (D,S)])
    def strat_table(dim):return table(['方法',dim,'已完成/计划','模板','SAA','95%模板区间','证据范围'],[[method(x['cell']),x['value'],str(x['n'])+'/'+str(x['planned']),x['templates'],pct(x['rates']['semantic_correct']),ci(x['ci95']['semantic_correct']),x['evidence']] for x in st if x['cell'] in (D,S) and x['dimension']==dim])
    tasks=strat_table('task_type');games=strat_table('game_type');splits=strat_table('split')
    pairedstats=table(['配对估计量','实际结果'],[
        ['共同题数/模板/游戏',f'{micro["n"]}/{micro["templates"]}/{micro["games"]}'],
        ['核心等权Macro差（Stepwise−Direct）',pp(primary['observed_difference'])],
        ['核心Macro差95%模板Bootstrap区间',ci(primary['percentile_95_interval'])],
        ['总体Micro配对差',pp(micro['difference'])],['总体Micro差95%模板Bootstrap区间',ci(micro['ci95'])],
        ['共同题上的相对错误率下降',pct(micro['relative_error_reduction'])],
        ['5游戏家族符号翻转原始p',primary['game_family_signflip_p']],['McNemar精确p（仅补充，题对独立假设不满足）',f'{micro["mcnemar_exact_p_IID_supplement"]:.4g}']])
    caveat='主统计单位是模板簇，2000次percentile Bootstrap，seed20261215；同状态组相关被嵌套在模板簇中。区间条件于现有覆盖，不补偿缺失机制，也不囊括五游戏家族全部相关性。5家族双侧精确符号翻转最小分辨率为0.0625；不能把模板区间不含0写成“跨游戏家族检验p<0.05”。原完整A的8项Holm族尚未齐全，不报告完整族确认性显著结论。\n\n'
    coveragegame=table(['方法','博弈','已完成/计划','覆盖率'],[[method(x['cell']),x['value'],str(x['received'])+'/'+str(x['planned']),pct(x['coverage'])] for x in cov if x['cell'] in (D,S) and x['dimension']=='game_type'])
    overallbounds=table(['方法','观察准确率','已完成/1049','全缺失错下界','全缺失对上界'],[[method(x['cell']),pct(x['observed_accuracy']),str(x['observed'])+'/1049',pct(x['worst_all_missing_wrong']),pct(x['best_all_missing_correct'])] for x in sen['rows'] if x['cell'] in (D,S) and x['dimension']=='all'])
    taskbook=table(['任务书要求','本轮完成程度','仍未完成'],[
        ['1 相关研究','已有范围内综述及近邻记录保留，本文引用本地核验记录','不宣称全部相关工作已穷尽'],
        ['2 数据集','v1.0冻结2419题/60模板/6博弈/6任务','独立人类审核等已披露局限'],
        ['3 评测体系','冻结协议、评分和统计方案；本轮逐响应评分/monitor核验','部分分析是启动后修订，不能追溯当原验证性方案'],
        ['4 多模型实验','1783/6294份主矩阵响应已离线评分；DS1623/2098','DS475+千问4036=4511份，不能最终验收第4项'],
        ['5 增强研究','形成有证据分级的候选机会','未实现CGPR或其他增强、未额外调用'],
        ['6 论文与整理','本轮阶段报告、数据、图表及实验章节草稿','需后续完整研究和论文最终定稿']])
    core_findings=f'''观察样本中，Direct总体SAA为{pct(p[D]['overall']['rates']['semantic_correct'])}，Stepwise为{pct(p[S]['overall']['rates']['semantic_correct'])}；核心T1/T2/T3等权Macro分别为{pct(p[D]['core_task_macro']['estimate'])}和{pct(p[S]['core_task_macro']['estimate'])}。共同811题上291题由错变对、4题由对变错、473题两者正确、43题两者错误。提升涉及规则识别和组合，不只是单项算术。

分步残余47题中，24题为T1、22题为T3，另1题为主体题不可提取；不能据此把主体/变量绑定当成当前首要可见语义瓶颈。87个同状态单项/组合对中，Stepwise有8组“已测单项正确、组合错误”，Direct有46组；每状态只测一个单项，不代表所有组件均已正确。

确定性文本审查发现11份Stepwise响应含可直接复算为假的数值等式：10份最终组合答案错误、1份规则集合答案正确。这里只确认可见局部算术矛盾，不断言均为唯一或纯算术根因；其余公式、顺序、快照等内部原因大多无法可靠归因。
'''
    write('phase1_partial_experiment_report.md','第一阶段已有正式响应的阶段性实验报告',
        '## 数据与执行边界\n\n官方DS1623份（812 Direct、811 Stepwise）；Qwen80、GLM40、Kimi40，共1783份主矩阵响应。已有174份与新增1609份合并，未重复计算。全量正式计划仍为6294份响应；旧平台DS70份独立归档。离线快照44冻结路径及1783份raw一致，pending=0，匹配项目运行器进程0。\n\n最近已保存的官方余额GET显示CNY−0.12元且is_available=false，仅作为账户现金状态，不当作项目消费。本轮模型、余额GET及其他网络调用均为0。用户最新离线指令覆盖此前自动恢复安排，操作层enabled/readiness/approval已关闭并写pause标记。\n\n## 观察成绩\n\n'+metrics+'\n'+protocol+'\n## 主要发现\n\n'+core_findings+'\n## 必要限制\n\n最后通牒0/189题/方法，信任105/153与104/153，其余四博弈完全覆盖。按固定队列前缀执行，缺失明显非随机；观察成绩不等于完整1049题成绩。\n\n'+caveat+'## 缺失敏感性\n\n'+overallbounds+f'完整1049题总体Micro提示差的最坏—最好边界为{ci(supp["full_micro_prompt_difference_bounds"])}；核心Macro差边界为{ci(sen["full_core_prompt_difference_bounds"])}。在冻结评分及现有响应固定前提下，475份剩余响应即使取对Stepwise最不利的极端结果，也不能逆转当前两提示总体/核心排序；但会改变绝对准确率、博弈/OOD结论和对照覆盖，仍须明确未完成。边界不是置信区间或插补估计。\n\n## 任务书验收\n\n'+taskbook)
    coveragebody='## 快照与精确集合\n\n'+table(['集合','定义','数量'],[['A','官方Direct已获得响应',len(sets['A'])],['B','官方Stepwise已获得响应',len(sets['B'])],['C','同sample_id两提示都获得响应',len(sets['C'])],['D-Direct','两个端点均有Direct响应的完整关系',len(sets['D'][D])],['D-Stepwise','两个端点均有Stepwise响应的完整关系',len(sets['D'][S])],['E-四模型Direct','实际四模型共同题',len(sets['four_direct_common'])]])
    coveragebody+='所有集合ID位于analysis_sets.json，选择不读取正确率。响应格式错误仍是“已完成响应”，不从A/B/C剔除。\n\n## 博弈覆盖与缺失集中\n\n'+coveragegame+'\n按data/selection固定顺序、官方服务商优先、题目ID排序并交错两提示执行。新增1609成功请求正好覆盖官方队列index0—1608，下一请求index1609失败；复用14份另列。缺失是固定执行前缀与现金停机相结合的结果，不假设MCAR或MAR。最后通牒完全缺失，信任尾部缺失，模板观察44/计划56。不能据当前分布作完整六博弈平均能力结论。\n\n'
    coveragebody+='## 任务/核心与辅助/分区/结构覆盖\n\n'
    for dim in ['task_type','task_family','split','difficulty','payoff_atoms','conditional_rules','dependency_depth','interaction_type']:
        coveragebody+='### '+dim+'\n\n'+table(['方法','层','完成/计划','覆盖率','观察/计划模板'],[[method(x['cell']),x['value'],f'{x["received"]}/{x["planned"]}',pct(x['coverage']),f'{x["observed_templates"]}/{x["planned_templates"]}'] for x in cov if x['cell'] in (D,S) and x['dimension']==dim])
    coveragebody+='逐规则模板、逐group_id、所有结构层的长表保留coverage.csv/json，不将状态组数与题数混为一谈。对照计划284关系不是当前有效分母；D采用222/221完整关系。325次历史余额GET及1612次模型尝试保存在只读快照；3次失败中2次后续成功，1个失败题仍无响应。'
    write('experiment_coverage_audit.md','正式响应覆盖率与缺失机制审计',coveragebody)
    sensitivitybody='## 分母修订\n\n冻结原SAP完整实验原分母规则不改；本轮明确为启动后授权的观察样本分析，未执行不计正确或错误。已收到但不可提取仍计观察样本错误；API失败和未执行单列。没有均值填充、模拟回答或加权外推。当前475缺失=474未尝试+1已尝试失败且无响应；历史其余失败已重试成功。\n\n'+overallbounds+'\n核心等权Macro边界：\n\n'+table(['方法','下界','上界'],[[method(c),pct(v['lower']),pct(v['upper'])] for c,v in sen['core_macro'].items()])+f'\n提示差完整集合Micro边界：{ci(supp["full_micro_prompt_difference_bounds"])}；核心Macro边界：{ci(sen["full_core_prompt_difference_bounds"])}。它们保守允许两提示缺失结果相反，不依赖缺失随机性；方向不能逆转，但区间宽，不能冒充完整成绩。\n\n'
    for dim in ['game_type','task_type','split']:
        sensitivitybody+='## '+dim+'的完整集合敏感性\n\n'+table(['方法','层','完成/计划','观察SAA','全错下界','全对上界'],[[method(x['cell']),x['value'],f'{x["observed"]}/{x["planned"]}',pct(x['observed_accuracy']),pct(x['worst_all_missing_wrong']),pct(x['best_all_missing_correct'])] for x in sen['rows'] if x['cell'] in (D,S) and x['dimension']==dim])
    sensitivitybody+='最后通牒的上下界为0—100%，当前无直接能力证据。没有为缺失层提供伪造的观察准确率。未作分层加权：完全缺失博弈没有可估计层均值，MAR交换性没有依据。'
    write('missingness_sensitivity_analysis.md','未完成实验的敏感性边界',sensitivitybody)
    statbody='## 四类冻结指标\n\n'+protocol+'\nSAA分母为该cell已收到的全部正式响应，包含不可提取；E2E还要求严格PC。可提取不等于格式合规，GLM等旧响应中的整段保守恢复仍记PC失败。观察分母不同，原始Micro只能描述各自已完成集合，主要提示比较用C共同811题。\n\n'+metrics+'\n## Micro与Macro\n\n'+table(['方法','六任务等权Macro','核心三任务等权Macro','已观察游戏等权Macro','游戏覆盖','已观察模板等权Macro','模板覆盖'],[[method(c),pct(p[c]['six_task_macro']['estimate']),pct(p[c]['core_task_macro']['estimate']),pct(p[c]['game_macro']['estimate']),f'{p[c]["game_macro"]["observed_units"]}/{p[c]["game_macro"]["planned_units"]}',pct(p[c]['template_macro']['estimate']),f'{p[c]["template_macro"]["observed_units"]}/{p[c]["template_macro"]["planned_units"]}'] for c in (D,S)])
    statbody+='游戏Macro是5个观察游戏平均，不是6游戏Macro；模板Macro是44个观察模板平均，不是56个正式模板平均。核心三任务都有覆盖。\n\n## 配对与相关性\n\n'+pairedstats+'\n'+caveat+'## 多重比较与新增分析范围\n\n主核心Macro比较保留冻结统计函数；原八比较Holm未完整。任务/分区/难度的探索性符号翻转p按每个维度内可比较层分别Holm；至少20题及5模板才进入该探索族。按单游戏分层只有一个家族，符号翻转不具备跨游戏推断能力。McNemar只作独立题假设下的敏感性补充，不以极小p掩盖簇相关。\n\n## 不确定性局限\n\n少于2模板不估计聚类区间；少于20题或5模板标证据不足。即使n≥20，只有1模板的深度6层不能当20个独立结构。所有区间均未校正队列缺失偏差。'
    write('statistical_analysis_report.md','阶段性离线统计分析报告',statbody+'\n## 任务分解\n\n'+tasks+'\n## 博弈分解\n\n'+games)
    promptbody='## 主要比较集合\n\nA=812、B=811，C=811共同题；Direct额外1题不进入配对。\n\n'+pairedstats+'\n'+table(['配对结果','题数'],joint.items())+'\n'+caveat+'## 分任务、分博弈、分难度及分区效应\n\n'
    for dim in ['task_type','game_type','difficulty','split']:
        promptbody+='### '+dim+'\n\n'+table(['层','n','模板','Direct SAA','Stepwise SAA','绝对差','95%差区间','原始家族p','探索族Holm p'],[[r['value'],r['n'],r['templates'],pct(r['direct_accuracy']),pct(r['stepwise_accuracy']),pp(r['difference']),ci(r['ci95']),r['game_family_signflip_p'],r.get('exploratory_Holm_within_dimension_p','未入探索族')] for r in pair['strata'] if r['dimension']==dim])
    promptbody+=f'## 改善来自哪些可观察变化\n\n291题改善中，{supp["prompt_rescue"]["protocol_unextractable_to_correct"]}题由Direct不可提取变为分步正确，{supp["prompt_rescue"]["extractable_wrong_to_correct"]}题由Direct可提取但语义错误变为正确。因此改善不只是格式恢复。T1识别与T3组合均改善，不能归因于纯算术技巧；提示与解释/输出行为共同改变，不能证明内部思维机制。\n\n两提示均错43题，分步新引入4题（名单在supplementary_analysis.json）。这些残余错误原样保留，不按分步结果替换Direct，也不把分步引入错误隐藏。\n\n'
    promptbody+='## 同状态单项与组合\n\n'+table(['方法','同状态题对','模板','组合−单项','95%区间','已测单项正确而组合错'],[[method(c),v['pairs'],v['templates'],pp(v['combined_minus_single']),ci(v['ci95']),v['single_correct_combined_wrong']] for c,v in supp['matched_single_combined'].items()])+'每个状态只有所选单项，不是所有分项；组合还多主体输出更宽。差距说明可见组合难点，不能证明交互因素的因果效应。'
    write('paired_prompt_comparison.md','Direct与Stepwise共同题配对分析',promptbody)
    complexity='## 原子项、规则节点、条件与依赖\n\n规则数量、helper、条件数、依赖深度均来自冻结结构签名和实际公开规则，不依据模型分数重标难度。多标签交互覆盖重叠；小层与0覆盖单列。\n\n'
    for dim in ['payoff_atoms','total_rules','conditional_rules','dependency_depth','helpers','difficulty','interaction_type']:complexity+='### '+dim+'\n\n'+strat_table(dim)
    complexity+='## 探索性控制变量分析\n\n线性概率模型包含提示、原子项、条件数、依赖深度、任务和观察游戏固定效应；按44模板用HC1 sandwich，正态近似区间。未把“总规则=原子项+helper”三者同时纳入，避免精确共线性。完整交互/策略仍与模板混杂，不作因果归因。\n\n'
    if reg['status']=='estimated_exploratory':
        complexity+=table(['变量','每单位概率变化','模板簇近似95%区间','三结构系数Holm p'],[[r['term'],pp(r['coefficient']),ci(r['normal95']),r['Holm_three_complexity_p']] for r in reg['coefficients'] if r['term'] in ['payoff_atoms','conditional_rules','dependency_depth']])
        complexity+=f'设计矩阵秩{reg["rank"]}/{len(reg["columns"])}；{reg["outside_probability_range"]}/{reg["n"]}个线性预测落在[0,1]外，不能把该模型当校准概率模型或据此筛选最终增强。系数仅为补充关联敏感性，簇间仍共享5游戏主干，标准误可能偏乐观。\n\n'
    complexity+='深度6层只有一个模板；顺序敏感层的错误较多不等于已证明模型混淆先后顺序。E9/E13等在具体输出缺乏足够证据时仍归因未知；数值匹配错误路径也只是候选解释。'
    write('rule_complexity_analysis.md','规则复杂度与错误的观察关联',complexity)
    write('generalization_analysis.md','ID与OOD覆盖及表现',splits+'\n## 解释边界\n\nID共享开发模板；Compositional OOD留出游戏×结算组合；Structural OOD留出结算结构；Counterfactual Rule具体为v9罚款触发补偿；Paraphrase包含有限措辞和主体重命名。所有OOD相对项目开发分布，不代表预训练未见。\n\nCounterfactual Rule观察仅4模板，证据不足做强显著推断。Paraphrase只覆盖5游戏，且和ID锚点共享潜在状态，不当独立题族。最后通牒完全缺失会同时影响各OOD层；信任覆盖不足。当前分步Compositional OOD与Structural OOD的差距还受机制/任务/结构混杂，不能当某一种泛化原因已定位。\n\n'+games)
    sem='## 实际完整关系分母\n\nDirect222/284、Stepwise221/284；共同可比较关系221。已收响应但不可提取的端点保留在完整关系分母，关系无法判定另报；未收端点的关系不进入本轮D分母，且不冒充答错。这是新授权部分分析口径，冻结SAP完整实验原分母不改。\n\n'
    sem+=table(['方法','关系类型','完整/计划','联合模板簇','两端均正确','关系满足','两端都错但一致','联合模板95%区间（两端正确）'],[[method(c),v['kind'],f'{v["n"]}/{v["planned"]}',v['templates'],pct(v['rates']['pair_correct']),pct(v['rates']['relation_correct']),pct(v['rates']['both_wrong_but_consistent']),ci(v['ci95']['pair_correct'])] for c in (D,S) for v in cont[c]])
    sem+='## 应变、不变、主体映射\n\n'+table(['方法','预期关系','完整数','两端可提取','不可判定','可判定关系违例数','违例/可判定','违例/全部完整'],[[method(x['cell']),x['relation'],x['complete'],x['evaluable'],x['unevaluable'],x['observed_relation_violations'],pct(x['violation_rate_among_evaluable']),pct(x['violation_share_of_complete'])] for x in conditional['conditional'] if x['cell'] in (D,S)])
    sem+='different违例为应变化却给相同答案；equal违例为应不变却给不同答案；equivariant违例为按冻结主体映射后不一致。不可提取不被伪造为“无变化”。\n\n'+table(['同221关系比较','两端正确率','关系满足率'],[[method(x['cell']),pct(x['pair_accuracy']),pct(x['relation_accuracy'])] for x in conditional['shared_prompt_comparison']])+'\nDirect全部完整关系上，62对两个答案都错却仍满足预期关系，说明一致性远非正确性。Stepwise仍有该现象；输出恰好变化也不证明其理解了变因。关系会共享题和模板，Bootstrap对由对照边连通的模板聚成分联合重采样，并非把222条边当独立样本。'
    write('semantic_consistency_analysis.md','语义对照正确性与一致性分析',sem)
    taxonomy='## 标签、证据等级与计数边界\n\n可直接确认：协议/提取结果、规则集合差异、条件真假/主体/字段答案差异、组合映射是否正确。可局部确认：原始解释中的明确数字等式经有理数复算为假。仅候选：错误数值恰与某个其他记账项、最终收益或错误路径相等。内部原因未知：无法由上述证据支持的公式、依赖、顺序、转移或快照机制。\n\n'+table(['代码','含义','直接观察标签数（多标签，所有模型）','局部显式证据数','数值模式候选数'],[[code,name,errors['unknown_internal_cause_count'] if code=='E15' else errors['observed_counts'].get(code,0),errors['visible_local_error_counts'].get(code,0),errors['candidate_match_counts'].get(code,0)] for code,name in errors['taxonomy'].items()])
    taxonomy+='E12在逐样本表中首先表示“组合结果不符”，不能直接认定内部加总算法错误；E2也只确认集合不符而非心理原因。E15列表示内部原因仍未知的病例数，与其他观察标签重叠，不可加总成错误总数。E6/E8/E9/E10/E11/E13没有充分可确认计数，不表示这些原因真实出现0次。候选E14数值碰撞可能偶然，不写成127次真实查询理解根因。\n\n'
    taxonomy+='错误类型×任务图中的规则集合、单项、组合等标签按任务定义编码，因此对角分布部分由分类契约决定；不能将它再当独立发现的因果关系。协议失败和显式算术矛盾可跨任务出现。\n\n'
    taxonomy+=table(['方法','协议失败','可提取语义错误','不可提取'],[[method(c),supp['protocol_failures'][c],supp['valid_semantic_wrong'][c],p[c]['overall']['n']-p[c]['overall']['counts']['interpretable']] for c in (D,S)])
    taxonomy+='## 真实可见计算矛盾\n\n'+f'识别到11份分步响应中的明确错误等式，10份最终组合答案错误、1份T1集合答案正确。提取器排除右端仍有加减运算的链式等式，使用精确分数复算；有专门离线回归测试。该数字是受限检测器找到的证据数，不是所有算术错误的召回完备统计，更不是全部错误唯一根因。\n\n显式弃答短语命中{errors["explicit_abstention_phrase_flags"]}份；仅措辞规则，无命中不证明不存在所有隐式拒答。Direct没有中间过程时，绝不编造推理。\n\n所有病例带primary_observable、secondary_observable、internal_cause、local_evidence、candidate_explanations、参考轨迹与同组任务结果；需复核清单见human_review_candidates.jsonl。未调用LLM分类器。'
    write('error_taxonomy.md','可审计错误分类与归因边界',taxonomy)
    make_cases()
    opportunities=make_opportunities(p,errors,supp)
    write('phase2_research_opportunities.md','第二阶段候选方向优先级与独立评测方案',opportunities)
    # Only actual common sample IDs are compared, with fixed name order.
    crossbody='## 共同样本探索，不是四模型排名\n\n'+table(['模型/服务商/提示','共同题数','SAA','PC','模板数'],[[x['cell'],x['summary']['n'],pct(x['summary']['rates']['semantic_correct']),pct(x['summary']['rates']['protocol_valid']),x['summary']['templates']] for x in cross['cells']])
    crossbody+='四模型Direct共同40题均在拍卖，只有极少模板。保持provider/model/advertised_version记录；旧平台DeepSeek70份不混入官方主结果。差异只描述共同题子集，不推论六博弈总体排序。Qwen分步也只有40题，不能充当完整跨模型提示效应。\n'
    write('cross_model_partial_exploration.md','其他模型已有正式响应的共同题探索',crossbody)
    thesis='''## 论文实验章节草稿（阶段性，可据论文体例调整编号）

### 4.1 实验对象与可用数据

本研究使用冻结的Benchmark v1.0作为评测资源。完整资源含2419道题、60个规则组合模板，正式选择集固定1049道题，其中收益规则识别、单项收益计算及多项收益组合三项核心任务共580题，条件、主体与字段绑定辅助任务共469题。完整A实验预定6294份模型响应。受共享账户资金不足影响，实验在官方DeepSeek取得1623份响应后安全暂停；本文本节仅分析已有正式响应，未将未执行题计为模型错误。

已有数据经44个冻结路径哈希、原始响应、样本标识及模型身份核验。官方DeepSeek两提示分别取得812和811份响应，共同题为811道；其他三个模型保留160份响应。旧服务商DeepSeek70份独立归档。所有评分和分析在本地进行，标准答案未进入推理流程。

### 4.2 指标及统计方法

本研究分别报告严格协议合规率、确定性可提取率、语义答案准确率和端到端准确率。核心指标为T1/T2/T3任务内语义准确率的等权宏平均，避免辅助诊断高分掩盖组合推理不足。观察总体Micro按已获得响应逐题计算；主要提示效应仅在共同题上配对。采用2000次模板聚类Bootstrap，并以游戏家族符号翻转进行相关性敏感性检验。完整八比较Holm族尚未齐备，本文不把部分结果表述为完整确认性分析。

'''+metrics+'\n### 4.3 提示方法与任务差异\n\n'+pairedstats+'\n'+core_findings+'\n'+tasks+'\n### 4.4 结构复杂度与泛化\n\n'+strat_table('difficulty')+'\n'+splits+'\n规则数与依赖深度和错误率存在观察关联，但它们同时与博弈、任务及结算策略相关。深度6层仅1模板，不能把20条响应当20种独立深层机制。探索性线性概率分析控制任务/游戏/提示后仍呈现负向原子项与深度系数；模型存在越界预测且只观察5博弈，故不作概率校准或因果结论。\n\n### 4.5 对照与错误证据\n\n'+table(['方法','完整关系数','两端正确率','关系满足率'],[[method(c),cont[c][0]['n'],pct(cont[c][0]['rates']['pair_correct']),pct(cont[c][0]['rates']['relation_correct'])] for c in (D,S)])+'\nDirect62对双错仍一致，表明关系一致性不能代替正确理解。分步残余集中于规则集合及全主体组合，局部可见错误等式也表明正确形式步骤不能保证精确计算。具体案例、完整原始回答和标准轨迹见代表性病例文档；缺乏证据的原因标未知，不由最终数值推测内部过程。\n\n### 4.6 覆盖偏差与研究效度\n\n当前数据由固定队列前缀构成，最后通牒没有响应，信任只部分覆盖；不同游戏/模板/难度的缺失非随机。各层置信区间只反映观察数据重采样不确定性，不纠正选择偏差。五游戏家族检验p=0.0625，与模板区间不含0并不矛盾，而体现不同依赖假设及检验分辨率。共同样本上观察到的提示改善不能直接解释为跨模型共性。\n\n'+overallbounds+f'\n在现有已评分响应固定时，完整总体Micro提示差的极端缺失边界仍为{ci(supp["full_micro_prompt_difference_bounds"])}，核心Macro差边界为{ci(sen["full_core_prompt_difference_bounds"])}。因此剩余475份不能颠倒这两种指标的提示方法方向，但会改变完整分区、绝对成绩和方法适用范围。其余模型仅40题共同拍卖子集，不进行总体排名。\n\n### 4.7 对增强研究的启示\n\n当前最直接的机会是证据约束的生效规则选择、类型化记账表示与受限精确计算/结果核验。分步已大幅降低协议与单项错误，仍剩识别及组合问题，支持研究更可审计的免训练流程；这不等同于CGPR已证明必要或有效。后续方法须在独立新开发集比较通用符号执行等成熟基线，再在未暴露的新保留集做最终检验，不能用已检查v1.0正式Gold调优后重复声称独立测试。\n\n本阶段完成已有数据离线分析，不代表四模型正式实验或任务书第4项最终完成。\n'
    write('thesis_experiment_chapter_draft.md','本科论文实验章节阶段性草稿',thesis)
    shutil.copy2(OUT/'human_review_candidates.jsonl',ROOT/'docs/human_review_candidates.jsonl')
    acceptance='''\n## 最终验收12问\n\n'''
    acceptance+=table(['问题','阶段性回答'],[
        ['1 实际可用正式响应','1783份主矩阵：官方DS1623、Qwen80、GLM40、Kimi40；旧服务商DS70不混入'],
        ['2 两提示共同完成','811道精确sample_id配对；不剔除错误或不可提取输出'],
        ['3 覆盖偏差','明显：固定前缀，最后通牒0/189/方法；信任105/153与104/153；其他四游戏覆盖完整'],
        ['4 提示性能','观察Micro 58.87%/94.20%；核心三任务Macro37.71%/91.23%；C共同题差及区间见配对报告'],
        ['5 易错游戏/任务','Direct公共物品观察SAA最低52.94%，T3仅30/183正确；Stepwise信任观察90.38%最低但仅部分覆盖，四个完整游戏中拍卖92.15%最低；残余主要T1/T3'],
        ['6 结构关联','深度、原子项较多的层错误更多；控制任务/游戏/提示的补充LPM负向系数，非因果；最高深度层只有1模板'],
        ['7 分步能与不能解决','291题错转对（57原不可提取、234原可提取但错）；4题对转错，43题双错，仍24题T1与22题T3错'],
        ['8 三个候选瓶颈','生效规则集合边界、多规则收益组合、复杂分数/轨迹精确一致性；三者可重叠，不作为互斥根因计数'],
        ['9 最有依据的免训练方向','证据约束的规则/记账表示+受限精确符号计算与终值核验；尚不足认定CGPR优于通用基线'],
        ['10 任务书1—4程度','1范围内综述保留，2数据集冻结，3评测协议/工具具备；4仅已有部分分析完成，剩4511份主矩阵响应未采集，不最终验收'],
        ['11 剩475的实质影响','会改变绝对成绩、信任和最后通牒及OOD覆盖结论；但在所有缺失取最不利结果时，Micro差仍≥4.67个百分点，核心Macro差仍≥18.71个百分点，不能逆转该排序'],
        ['12 待补实验','完整六游戏/四模型公平比较，稀疏结构/OOD与具体根因复核；未来增强需独立新开发及封存保留评估，当前不执行']])
    acceptance+='\n## 关键图表\n\n![观察总体与核心指标](../figures/phase1_partial_analysis_v1/02_overall_performance.png)\n\n![六任务表现](../figures/phase1_partial_analysis_v1/03_task.png)\n\n![未完成结果边界](../figures/phase1_partial_analysis_v1/16_missingness_bounds.png)\n'
    path=ROOT/'docs/phase1_partial_experiment_report.md'
    with path.open('a',encoding='utf-8') as stream:stream.write(acceptance)
    print('Research reports rendered',flush=True)

def make_cases():
    reps=read('representative_cases.json');allcases=lines('error_cases.jsonl');pred=lines('inputs/predictions.jsonl');lookup={(p['provider']+'|'+p['model']+'|'+p['method'],p['sample_id']):p for p in pred}
    chosen={};availability=[]
    for name,value in reps.items():
        candidate=value['case']
        if name=='both_prompts_wrong':candidate=next((c for c in allcases if c['provider']=='deepseek_official' and c['method']=='step_by_step' and c['both_prompts_wrong']),candidate)
        availability.append([name,value['available'],'有' if candidate else '无充分符合样本'])
        if candidate:chosen.setdefault((candidate['cell'],candidate['sample_id']),dict(case=candidate,categories=[]))['categories'].append(name)
    goodanswerbadtrace=next((c for c in allcases if c['provider']=='deepseek_official' and c['semantic_correct'] and c['internal_cause']=='E7_visible_equation_error'),None)
    if goodanswerbadtrace:chosen[goodanswerbadtrace['cell'],goodanswerbadtrace['sample_id']]=dict(case=goodanswerbadtrace,categories=['正确最终集合但解释中间计算错误'])
    for game in ['auction','dictator','prisoners_dilemma','public_goods','trust']:
        candidate=next((c for c in allcases if c['provider']=='deepseek_official' and c['game_type']==game and c['method']=='step_by_step' and not c['semantic_correct']),None)
        if candidate:chosen.setdefault((candidate['cell'],candidate['sample_id']),dict(case=candidate,categories=[]))['categories'].append('五观察游戏分层首例：'+game)
    body='## 案例选择与证据规则\n\n按预先定义现象类别、sample_id和cell字典序选首例；另取五个观察游戏的分步错误首例及最终答案正确但可见计算错误反例。重复案例合并类别，不为支持某增强方法挑选；完整病例库包含全部错误/协议失败及检测到的可见轨迹矛盾。没有足够主体/字段语义错误时不虚构该类例子。全部原始回答完整展示，未截断、未补引号、未改答案。\n\n'+table(['优先覆盖类别','命中响应数（可重叠）','是否有可展示案例'],availability)
    for i,entry in enumerate(chosen.values(),1):
        c=entry['case'];body+=f'## 案例{i}：{c["sample_id"]} / {method(c["cell"])}\n\n类别：'+', '.join(entry['categories'])+'。\n\n'
        body+='### 原规则、状态、问题\n\n'+codeblock(dict(sample_id=c['sample_id'],game=c['game_type'],template=c['rule_template_id'],rules=c['rules'],state=c['game_state'],question=c['question']))
        body+='### 标准答案与参考计算\n\n'+codeblock(c['reference_answer'])+table(['事件来源','主体','有符号金额'],[[e['source'],e['participant'],e['amount']] for e in c['reference_trace']])+codeblock(dict(final_payoffs=c['reference_payoffs'],selected_component=c['reference_component'],binding_field=c['reference_binding_field']))
        body+='### 原始模型回答\n\n'+codeblock(c['raw_response'],'text')+'完整raw来源：`'+c['source_raw_path']+'`。\n\n'
        other=D if c['method']=='step_by_step' else S
        if (other,c['sample_id']) in lookup:body+='另一提示的同题原始回答（原样）：\n\n'+codeblock(lookup[other,c['sample_id']]['response_text'],'text')
        body+='### 可观察错误、候选原因及证据\n\n'+codeblock(dict(protocol_valid=c['protocol_valid'],interpretable=c['interpretable'],semantic_correct=c['semantic_correct'],primary_observable=c['primary_observable'],secondary_observable=c['secondary_observable'],answer_difference=c['answer_difference'],internal_cause=c['internal_cause'],local_evidence=c['local_evidence'],candidate_explanations=c['candidate_explanations'],confidence=c['confidence'],same_group_evidence=c['same_group_evidence']))
        body+='内部原因判断：'+c['internal_cause_scope']+'。对后续方法的启示仅为待独立开发集检验的规则归属/精确结算/解释核验需求，不据单例选择最终增强方法。\n\n'
    write('representative_error_cases.md','真实错误案例与参考轨迹',body)

def make_opportunities(p,errors,supp):
    return '''## 能力缺陷→证据→候选机制→验证

|优先级|能力缺陷与实际证据|候选免训练机制|证据强度与局限|后续验证|
|---|---|---|---|---|
|1|Stepwise T1仍24/168题错误；Direct T1仅43/168正确，不能把规则存在、helper或0金额与生效集合混同|原文证据约束的生效规则集合、类型化主体/规则/记账项表示|规则集合错误可直接确认；内部漏选原因并非每例可知。类型化表示本身属成熟技术/领域适配，不宣称原创|新开发集独立诊断零额项、helper、主体和覆盖；与同预算普通分步/显式整理比较|
|2|Stepwise T3仍22/183题错误；87同状态对中8组已测单项正确但组合错误；10份错误T3含明确假等式|受限有理数符号执行、逐项记账与终值一致性校验|支持组合与精确执行需求；每状态仅测一项，不能证明所有分项正确。11份局部等式矛盾中1份最终T1答案正确|新开发集先比较通用符号执行/公式化基线与仅格式约束，统一调用/Token预算；区分公式误读与执行错误|
|3|深度/原子数量与错误存在观察负关联；分步残余两提示共同错43题|条件/依赖/快照证据核对及有弃权的局部验证|结构关联不是因果；最高深度仅1模板；未证明顺序/快照是主根因|先构造独立新开发诊断，审查可执行但语义错占比，再决定反事实验证是否有额外价值|

三个瓶颈及证据有重叠，不相加成独立错误总量。当前可提取的主体/字段答案没有确定性错误标签；主体题分步1例为不可提取。暂不将变量绑定增强列为最强证据方向。Direct协议失败63/812，分步1/811，工程输出可靠性值得保留为基线控制，不包装为创新算法。

## CGPR判断与既有研究覆盖

本轮没有实施CGPR，也没有证明其优于通用规则整理、公式化和符号执行。可见错误对可审计记账/精确校验的支持，比对“必须使用反事实语义修复”的支持更直接。E9/E13等多为未能可靠归因，不能仅凭复杂结构低分认定反事实方法必要。只有新开发证据确认存在足量可执行语义错误，且通用执行/核验不能解决，才值得继续比较CGPR候选。

根据项目已核验的本地文献记录，Logic-LM、PAL/PoT、RuleArena和GAMEBoT等已覆盖符号执行、规则应用或程序Gold/子任务分解的相关思想；本轮未新增文献网络检索或代码复现，不对未核验内容新增断言。原文与核验深度见literature_review.md、novelty_audit.md、NOVELTY_STATUS.md。依赖图、类型绑定、错误反馈和反事实测试均不能单独宣称首次。

## 防止正式测试泄漏和研究者过拟合

本次读取了冻结私有答案文件并在正式观察响应上诊断错误。v1.0仍按原研究设计保留，但不能据这些正式错误/Gold开发、选Prompt、选参数或选最终增强方法后，再把相同题当未经暴露的唯一最终测试。未执行475份也不能被轻率称新保留测试：同模板结构已暴露，且程序加载了完整冻结答案文件。未入正式选择的Heldout题也不自动保证独立。

下一阶段只制定方案，本轮不构建新Benchmark：

1. 在当前分析之外定义独立新开发集，覆盖预登记的规则边界/执行诊断；模型候选和超参数只在该开发集选择。保持v1.0冻结不改。
2. 在增强实现与最终选择前，由独立维护者封存新的最终保留集及Gold，登记模板/机制组合与措辞来源。优先留出新规则组合/结构，不只给旧模板换数值；避免复用本轮病例、参考答案和被检验规则边界作为唯一测试。
3. 明确区分冻结v1.0历史复现、未来方法开发及新独立保留评估；保留曝光清单与访问日志。本次Gold完整加载范围按2419条保守登记，不承诺其余题未暴露。
4. 预登记主要估计量、样本量、簇单位和同预算对照，包括Direct、普通分步、通用符号执行/结果核验及候选方法；所有候选同一评价输入和资源帽。方法选择后才能解封保留集。
5. 为主张“跨模型共同瓶颈”补足跨家族同题证据；当前其他模型共同40题均在拍卖，不能支撑共同机制。新付费实验或外部服务均须后续授权，本轮0调用。

最终增强方向尚未选定；上表是研究优先级，不是已验证的算法有效性或创新性结论。
'''
if __name__=='__main__':main()
