"""Render complete-only DS research reports from local frozen-score artifacts."""
from pathlib import Path
from collections import Counter,defaultdict
from decimal import Decimal as D
import json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/deepseek_priority_v1'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def pct(v):return 'NA' if v is None else f'{v:.2%}'
def table(headers,rows):return '| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+''.join('| '+' | '.join(map(str,r))+' |\n' for r in rows)
def write(name,title,body):
    prefix=f'# {title}\n\n官方DeepSeek单模型全量研究；Direct/分步各1049题，284组完整对照。完整A四模型尚未完成，任务书第4项不作最终验收。\n\n'
    (ROOT/'docs'/name).write_text(prefix+body+'\n\n本报告只使用本地真实输出与冻结评分。无外部付费标注，无CGPR开发；未对其他实验组调参。\n',encoding='utf-8')
def main():
    primary=read(OUT/'scored/summary.json');extra=read(OUT/'analysis/single_model_analysis.json')
    if not primary['complete'] or not extra['complete']:raise ValueError('Complete DS evidence required')
    methods=primary['methods'];comp=primary['paired_comparisons'][0];cis=read(OUT/'analysis/supplementary_confidence_intervals.json')
    contrasts=read(OUT/'scored/contrasts.json');strata=read(OUT/'scored/complexity_interaction_strata.json')
    cases=[json.loads(s) for s in (OUT/'analysis/real_error_cases.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
    metrics=table(['提示','核心三任务等权SAA','总体微平均SAA','PC','合法提取','E2E'],[[k.split('|')[1],pct(v['primary_core_task_macro_semantic_accuracy']),pct(v['summary']['semantic_answer_accuracy']),pct(v['summary']['protocol_compliance']),str(v['summary']['interpretable'])+'/1049',pct(v['summary']['end_to_end_accuracy'])] for k,v in sorted(methods.items())])
    taskrows=[]
    for k,v in sorted(methods.items()):
        for t,a in v['by_task'].items():taskrows.append([k.split('|')[1],t,a['n'],pct(a['semantic_answer_accuracy']),pct(a['protocol_compliance']),pct(a['end_to_end_accuracy'])])
    source='统计原数据：results/deepseek_priority_v1/scored/；补充区间与错误病例：analysis/；图表：figures/deepseek_priority_v1/。'
    write('deepseek_formal_results.md','DeepSeek正式全量结果',metrics+'\n核心三任务为identification/single/combined，任务内SAA后等权宏平均；三辅助任务独立报告，不能用辅助高分替代核心指标。所有预定题保留分母，缺失/不可提取计错误，协议和语义不混为同一指标。\n\n'+table(['提示','任务','n','SAA','PC','E2E'],taskrows)+'\n'+source)
    stats=table(['估计量','值'],[['核心宏差（分步−Direct）',comp['observed_difference']],['模板聚类95%区间',comp['percentile_95_interval']],['模板数',comp['clusters']],['Bootstrap重复/seed',str(comp['repetitions'])+'/'+str(comp['seed'])],['六游戏符号翻转原始p',comp['game_family_signflip_p']]])
    cellcis=table(['提示','核心宏SAA','95%区间','模板数'],[[k.split('|')[1],pct(v['estimate']),v['interval95'],v['clusters']] for k,v in cis['cells'].items()])
    write('deepseek_statistical_analysis.md','DeepSeek统计分析',stats+'\n'+cellcis+'\n'+table(['提示','同状态单项/组合配对数','组合−单项','95%区间'],[[k.split('|')[1],v['paired_states'],v['combined_minus_single'],v['percentile95']] for k,v in cis['single_combined_matched_gap'].items()])+'\n同题、同状态、同模板相关，未将1049题当1049个独立模板。当前只呈现DS提示比较原始p和效应；原完整A的8项Holm族尚未齐全，不把单模型结果称完整8族确认性分析。六游戏符号翻转分辨率粗且假设交换性；区间和p不证明因果或任意游戏泛化。')
    sections=[]
    for feature in ('payoff_atom_count','conditional_rule_count','dependency_depth','participants','structural_coupling_edges','interaction_type'):
        rr=[]
        for k,v in strata.items():
            for value,a in v[feature].items():rr.append([k.split('|')[1],value,a['n'],a['template_count'],pct(a['semantic_answer_accuracy'])])
        sections.append('## '+feature+'\n\n'+table(['提示','层','题数','模板数','SAA'],rr))
    write('deepseek_complexity_analysis.md','DeepSeek结构复杂度与交互分析','\n\n'.join(sections)+'\n结构标签来自冻结结构元信息，条件数量不同于实际激活数量。游戏、结算机制、规则数、输出宽度及OOD可能混杂，均按关联解释；细小层不作事后显著性筛选，不能从错误答案反推出依赖或算术原因。')
    sections=[]
    for field in ('by_game','by_split'):
        rr=[[k.split('|')[1],name,a['n'],pct(a['semantic_answer_accuracy']),pct(a['protocol_compliance'])] for k,v in methods.items() for name,a in v[field].items()]
        sections.append('## '+field+'\n\n'+table(['提示','分层','n','SAA','PC'],rr))
    write('deepseek_generalization_analysis.md','DeepSeek游戏与ID/OOD表现','\n\n'.join(sections)+'\nOOD仅相对本项目开发/校准分布，不证明模型预训练未见；结构OOD同时包含机制、结构与复杂度变化，不称单一结构干预因果效应。')
    rr=[]
    for k,v in contrasts.items():
        for kind,a in v['summary'].items():
            if kind=='all_semantic_change_pairs':rr.append([k.split('|')[1],kind,a['n'],pct(a['contrastive_accuracy']),pct(a['semantic_change_response_accuracy']),'NA'])
            else:rr.append([k.split('|')[1],kind,a['n'],pct(a['pair_accuracy']),pct(a['relation_accuracy']),a['both_wrong_but_consistent']])
    write('deepseek_contrastive_analysis.md','DeepSeek284组语义对照',table(['提示','关系','n','两端正确率','关系响应率','两端均错但一致'],rr)+'\n变化、不变、等变关系均来自冻结离线Gold；主体重命名先映射再比较。相同错误也可能一致，因此一致率不替代答案正确率。不同关系共享题目与模板，不能当284个独立机制。')
    joint=extra['prompt_joint']
    write('deepseek_prompt_comparison.md','Direct与分步提示配对比较',metrics+'\n'+stats+'\n'+table(['配对结果','题数'],list(joint.items()))+'\n联合表覆盖1049同题；核心宏差覆盖核心三任务估计量，两种分母不混用。改善包含提示与输出格式等共同变化，不能等同于内部思维机制已被证明。两提示都错的题见analysis/single_model_analysis.json的unresolved_by_both列表。')
    counts=Counter(t for c in cases for t in c['error_labels'])
    write('deepseek_error_analysis.md','DeepSeek真实错误现象与协议失败',table(['可观察标签','响应数（可多标签）'],sorted(counts.items()))+'\n'+table(['提示','严格PC失败','不可提取','可提取但语义错'],[[k.split('|')[1],1049-v['summary']['interpretable']+(v['summary']['interpretable']-round(v['summary']['protocol_compliance']*1049)),1049-v['summary']['interpretable'],v['summary']['interpretable']-v['summary']['semantic_correct']] for k,v in methods.items()])+'\n分类区分协议、规则集合、条件、主体、字段、单项和组合答案不符。仅最终数值错不能判算术/公式/顺序/依赖/转移内部原因；此类原因标无法可靠归因。原始文本、标准答案、输出与置信度在完整JSONL病例库，未用LLM辅助分类。')
    chosen={}
    for c in cases:chosen.setdefault((c['game_type'],c['task_type'],c['method']),c)
    chunks=[]
    for _,c in sorted(chosen.items()):
        chunks.append('### '+c['sample_id']+' / '+c['method']+'\n\n模板：'+c['rule_template_id']+'；游戏：'+c['game_type']+'；标签：'+','.join(c['error_labels'])+'。可观察差异置信度高，内部原因未知。\n\n问题：'+c['question']+'\n\n标准答案：`'+json.dumps(c['reference_answer'],ensure_ascii=False)+'`\n\n原始响应完整来源：'+c['source_raw_path']+'；本地完整病例含规则原文和状态。\n\n```text\n'+c['raw_response'][:1500]+'\n```\n')
    write('deepseek_error_casebook.md','DeepSeek错误案例库','全部'+str(len(cases))+'份错误/协议失败响应记录在results/deepseek_priority_v1/analysis/real_error_cases.jsonl。以下按游戏×任务×提示固定顺序选首例，不根据支持某增强方法挑选。原始响应展示最多1500字符，完整内容以JSONL/raw为准。\n\n'+'\n'.join(chunks))
    core=[]
    for k,v in methods.items():
        for task,a in v['by_task'].items():
            if task in ('identification','single','combined'):core.append([k.split('|')[1],task,a['n'],pct(1-a['semantic_answer_accuracy'])])
    write('deepseek_empirical_bottlenecks.md','DeepSeek初步能力瓶颈',table(['提示','核心任务','n','端到端语义错误率（含弃权）'],core)+'\n分步仍未解决题数：'+str(joint['both_wrong'])+'。这仅说明DS两提示下的残余问题，不是跨模型共同瓶颈。规则识别漏选/多选、条件及主体/字段答案差异可作为现象；可执行但语义错误的程序比例无法从本次答案实验估计。比较单项/组合差距须同时看同状态配对、输出宽度与规则组合混杂，不直接认定交互是因果瓶颈。')
    write('phase2_preliminary_opportunities.md','第二阶段初步研究机会','本次只建立DS单模型证据，尚不开发或选择最终增强方法。\n\n候选研究问题按本次可观察问题在新开发集另行验证：规则集合问题可考察原文证据整理；主体/字段问题可考察显式变量映射；组合残余可考察分项公式与受限符号执行；结果一致性可考察Gold独立校验。只有后续开发证据支持可执行语义错误与交互瓶颈时，再将CGPR与同预算通用验证比较。若瓶颈主要是协议或绑定，优先考察更小的候选方法。\n\n不得在这1049正式题上开发、调优或按结果选择最终增强方法；不将上述条件性候选写成已验证有效。需要未来跨模型证据检验共性，任何新增付费实验另受授权约束。')
if __name__=='__main__':main()
