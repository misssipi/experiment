"""Finalize reports from completed REAL pilot artifacts; no model calls."""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs';OUT=ROOT/'results/phase1_pilot_v04';RAW=ROOT/'results/phase1_pilot_v04_raw'
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def put(name,text):
    path=DOC/name
    if path.exists():
        archive=DOC/'archive/pre_v04_20261213'/name;archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():archive.write_bytes(path.read_bytes())
    path.write_text(text.strip()+'\n',encoding='utf-8')
def append(name,text):
    path=DOC/name;old=path.read_text(encoding='utf-8') if path.exists() else ''
    if text not in old:path.write_text(old+'\n\n'+text.strip()+'\n',encoding='utf-8')
def ratio(n,d):return f'{n}/{d} ({n/d:.2%})' if d else 'N/A'

def main():
    s=load('results/phase1_pilot_v04/summary.json')
    if not s['complete']:raise SystemExit('No completed-pilot report for partial responses.')
    scores={m:load(f'results/phase1_pilot_v04/{m}_scores.json') for m in ('direct','step_by_step')}
    cost=load('results/phase1_pilot_v04/cost_by_method.json');ledger=load('results/phase1_pilot_v04_raw/cost_report.json')
    plan=load('results/phase1_pilot_v04_raw/experiment_config.json');div=load('results/phase1_v04_audit/template_diversity.json')
    reviewed=[json.loads(x) for x in (OUT/'reviewed_errors.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    network=load('results/phase1_pilot_v04/network_attempts.json')
    pair=s['paired'];interval=pair['template_cluster_bootstrap']['percentile_95_interval']
    tab=['|设置|端到端EM|外层协议成功|答案Schema成功|有效答案条件Acc|输入/输出tokens|原价估算元|','|---|---|---|---|---|---|---|']
    for m,label in [('direct','Direct'),('step_by_step','Structured Steps')]:
        row=scores[m]['summary'];tab.append(f'|{label}|{ratio(row["correct"],72)}|{ratio(row["protocol_valid"],72)}|{ratio(row["answer_schema_valid"],72)}|{row["accuracy_given_valid_answer"]:.4f}|{cost[m]["input_tokens"]}/{cost[m]["output_tokens"]}|{cost[m]["estimated_original_price_cny"]}|')
    tasks=['identification','condition','single','combined']
    task_table=['|任务|Direct|Structured Steps|','|---|---|---|']
    for task in tasks:task_table.append('|'+task+'|'+'|'.join(ratio(scores[m]['by_task'][task]['correct'],18) for m in scores)+'|')
    game_table=['|博弈|Direct|Structured Steps|','|---|---|---|']
    for game in sorted(scores['direct']['by_game']):game_table.append('|'+game+'|'+'|'.join(ratio(scores[m]['by_game'][game]['correct'],12) for m in scores)+'|')
    id_table=['|设置|宏P|宏R|宏F1|微P|微R|微F1|','|---|---|---|---|---|---|---|']
    for m in scores:
        r=scores[m]['by_task']['identification'];id_table.append('|'+m+'|'+'|'.join(f'{r[k]:.4f}' for k in ('end_to_end_macro_precision','end_to_end_macro_recall','end_to_end_macro_f1','micro_precision','micro_recall','micro_f1'))+'|')
    numeric_table=['|设置/任务|有效数值MAE|MAE分母|有效数值字段准确率|','|---|---|---|---|']
    for m in scores:
        for task in ('single','combined'):
            r=scores[m]['by_task'][task];numeric_table.append(f'|{m}/{task}|{r.get("mae_given_valid_numeric_answer","N/A")}|{r.get("numeric_mae_denominator",0)}|{r.get("field_accuracy_given_valid_numeric_answer","N/A")}|')
    baseline=load('results/phase1_v04_audit/shortcuts_pilot_v04.json')
    maj=baseline['summaries']['majority']['mean']['end_to_end_accuracy'];uncond=baseline['summaries']['always_active']['mean']['end_to_end_accuracy']
    ceiling=[m+'/'+t for m in scores for t in tasks if scores[m]['by_task'][t]['end_to_end_accuracy']>=.95]
    floor=[m+'/'+t for m in scores for t in tasks if scores[m]['by_task'][t]['end_to_end_accuracy']<=.05]
    results=f'''# Qwen3.7-Flash开发预实验真实结果

本轮已完成，**不是正式多模型评测**。模型{plan['model']}，千问AI平台；数据phase1-dev-v0.4，72题/36状态组/18模板/6游戏；每模板4任务，两设置同题配对。temperature0，max_tokens2048，Thinking关闭，无native Schema。调用参数与原始响应见results/phase1_pilot_v04_raw/。单次输出，不作重复采样稳定性结论。

{chr(10).join(tab)}

总真实网络尝试{ledger['network_attempts']}、HTTP有效响应{ledger['successful_responses']}；无模型调用模拟。原价按官方短上下文输入0.2、输出0.8、缓存输入0.04元/百万tokens及真实usage估算，**不是供应商账单**。最高阶梯保守记账{ledger['upper_estimated_cost_cny']}元，低于已授权5元；调用低于160。两设置缓存输入tokens分别{cost['direct']['cached_input_tokens']}和{cost['step_by_step']['cached_input_tokens']}。原始客户端时间范围见network_attempts.json：{network[0]['shanghai']}至{network[-1]['shanghai']}，不手工改写时间戳。

{chr(10).join(task_table)}

{chr(10).join(game_table)}

{chr(10).join(id_table)}

{chr(10).join(numeric_table)}

MAE只对有效数值答案计算，分母单列；缺失/格式失败仍留在端到端分母。JSON、外层协议、答案Schema、内容正确分开，不能因有效输出MAE为0而忽略格式失败。识别题Majority={maj:.2%}、Always-Active={uncond:.2%}；须结合EM与宏/微指标比较，不单用高召回或F1论证理解能力。

配对四格：两者都正确{pair['both_correct']}；Direct错→Steps对{pair['incorrect_to_correct']}；Direct对→Steps错{pair['correct_to_incorrect']}；两者都错{pair['both_incorrect']}。Steps−Direct端到端差{pair['accuracy_difference']:+.4f}；模板聚类Bootstrap95%区间[{interval[0]:+.4f}, {interval[1]:+.4f}]（seed20261213，2000次）。状态组敏感性区间见paired.json。未校正相关性的逐题McNemar仅探索性记录，不能据此宣称稳定/普遍显著优势；18模板同属6机制且题目相关。

天花板候选（本轮18题/任务，阈值≥95%，不等于普遍满分）：{', '.join(ceiling) or '无'}。地板候选（≤5%）：{', '.join(floor) or '无'}。复杂度分层完整数表见complexity_groups.json，图见figures/phase1_pilot_v04/；原子项数/条件数/深度/人数与游戏和输出维度混杂，DAG仅2—3层，本轮不能筛定独立因果指标。即使单项与组合都接近满分，也不能证明复杂组合不难。

规则、目标和零额语义均已明示。最终收益或识别集正确只证明该题输出正确；没有Gold公式/依赖预测任务或反事实泛化实测，不能声称全部规则理解正确。格式恢复仅离线敏感性附录，主分数不变。阶段结论服务下一轮开发改进，未冻结正式测试集，也未进入CGPR。
'''
    put('phase1_pilot_results.md',results)
    types=sorted({t for r in reviewed for t in r['error_types']})
    counts={m:Counter(t for r in reviewed if r['method']==m for t in r['error_types']) for m in scores}
    errors=['|可观察标签|Direct|Structured Steps|','|---|---|---|']+[f'|{t}|{counts["direct"][t]}|{counts["step_by_step"][t]}|' for t in types]
    recovered=[r for r in reviewed if r.get('format_recovery_sensitivity',{}).get('correct')]
    analysis=f'''# 本轮真实错误分析

共有{len(reviewed)}份严格评分错误响应；错误不等于独立错误机制，配对问题和同模板可能重复。逐份原始规则/状态/问题/响应/Gold/受影响编号/证据保存于results/phase1_pilot_v04/reviewed_errors.jsonl及phase1_pilot_error_review_packet.md。没有额外模型调用标注，无独立人工裁决。

{chr(10).join(errors)}

上述标签可多选。A是JSON/协议/答案格式；B是规则集合选择不符；C是明确命题真假不符；D是可从原文直接核验的他人收益规则被选入目标账户。E公式、F组合、G依赖/顺序、H转移再分配、I算术、J经典记忆干扰只有可见推理提供证据时才赋予；不能因为数值错就自动给I，不能从答对猜测内在理解。

K保留不可可靠归因的底层原因。即使B/D可见，也不证明模型“没有注意目标”或某种内部机制失败。直接答案几乎没有过程证据，更应限制因果判断；结构化解释也只是可观察文本。

有{len(recovered)}份严格协议错误可在离线单独解码最后answer对象后与Gold匹配。典型现象是explanation中的引号未转义（未发生输出截断）；这类错误主分数仍计错，同时单列恢复敏感性，不能解释为数学不足，也不在运行时修复后重算主成绩。每份恢复记录not_primary_grade=true。

当前错误分布不能直接推出CGPR必要性：本轮没有生成或执行Rule IR，没有足够证据判断“可执行但语义错误程序”的比例。识别、条件、账目归属与协议的误差应分别诊断。对本轮未观察到的类型只可写未在此样本中确认，不能说模型不会犯该类错。
'''
    put('phase1_pilot_error_analysis.md',analysis)
    revision=f'''# Benchmark下一轮整改方案（基于本次真实预实验）

当前任务分数见phase1_pilot_results.md；本轮天花板候选为{', '.join(ceiling) or '无'}，严格错误{len(reviewed)}份。开发集及Prompt可继续改进，但该72题和18模板已被使用，不能重新描述为未见正式测试。

1. T1拆分可解释的范围选择与条件选择报告，保留当前明确B∩C定义；新增同文本、同目标、近邻状态且Gold集合改变的成对一致率。静态经典账目作为易例基线，不能仅因分数高就删除；不要把多数先验可解题混成深度推理证据。
2. 保留single/combined同状态配对，但增加单一参与者最终收益题与组件向量题，控制输出维度和算术操作数后再判断组合成本。暂不把多人全对率下降解释为组合因果效应。
3. 丰富当前浅DAG：费用在倍率前/后、奖励先于税/上限、跨人扣减后分配及多阶段资源余额。每项有明确经济来源/自定义标识、执行顺序、边界与独立账本；不用不合理规则制造错。
4. 规则改写、ID和参与者置换、无关但实际有用的其他收益项、阈值邻接对要作为不同诊断因子；适用时检验置换等变，不能对不对称拍卖平局规则盲目要求对称。
5. JSON主协议失败单列；后续可另设API原生Schema因素或更短解释，但不得修改本轮响应/Prompt后仍称同一次比较。固定金额/分数、bool和空集合格式继续明确。
6. 依赖深度/规则数/条件数/交互/人数不能随意赋Level；在固定机制、数字、目标、输出宽度的控制对里验证，再定义难度。当前少样本分层仅描述。
7. 标准答案与条件/适用标签需要独立人工抽检；两代码路径同Agent不是独立人员复核。不编造Kappa。保留正确但疑似偶然答对的审查样本。

不立即开展增强算法开发，不追求把所有模板做难；先确保测量目标和质量，再决定正式规模。
'''
    put('benchmark_revision_plan.md',revision)
    formal='''# 正式Benchmark候选设计（尚未冻结）

目标仍是任务书1—4：给定经济规则和已发生的行动，评估收益规则理解与计算。现6类机制可以保留为主干；本轮18模板的全规则AST签名18类、记账式签名17类、数据DAG拓扑12类、耦合图4类，不等于数学独立函数数。仅此深浅范围不足以完成结构泛化研究。

下一轮先设计24—36个候选模板做离线语义/独立答案/结构审查，不直接付费跑大规模；以最终60—120个质量合格模板为可调整目标，不作数量验收。优先候选：

|机制|候选结构变化|重点控制|
|---|---|---|
|公共分配|按有效接收者集合分母、固定公共预算、分红扣减转入另一组、分配上限|总额、接收集合、零分母、外部资金边界|
|信任/转移|费用在增值前或后、返还比例与剩余额、双层佣金/限额|源/目标账户、非交换顺序、合法返还域|
|接受/拒绝分配|外部保底与成本优先级、多阈值资格、明确互斥外部选项|行动给定、覆盖项不重复、不得推测偏好|
|收益矩阵|行动成本/公共奖励叠加、惩罚资金有限再分配|矩阵骨架重复单列，不把改参数算新结构|
|赠予/补贴|阶梯配捐、行政费上限、多接收者按资格分配|不把具有对方策略的机制冒称经典独裁者|
|拍卖|保留价、资格限制、明示多物品分配、赢家支付与全支付对照|并列规则、卖方是否评测、亏损与预算约束|

以上是候选，不是已生成/已验证的正式模板。每候选需登记简化后的公式族、条件/控制依赖、数据DAG、行动影响图、原文版本、合法域及三种以上触发状态；发现代数等价或图换名要合并/关联，而非增加独立性计数。

划分单位优先级：原型语义族→简化公式/依赖结构→具体规则组合→状态组→任务/改写。任何同状态多任务/重排/改写均同group。当前18模板全部开发使用，禁止改名为Structural OOD。

|分区|允许已见信息|必须隔离的内容|
|---|---|---|
|Development|当前所有材料及后续Prompt开发|不作为正式结论来源|
|ID test|可明确共享部分模板|新状态，标注共享程度；不能冒称模板泛化|
|Compositional OOD|开发见过原子机制|整项规则组合留出；核验单项覆盖和组合差异|
|Structural OOD|可共享词汇/单项算子|完整简化依赖/控制结构族，需图与函数审查|
|Paraphrase|已见语义族可单列|表达版本与母样例关联；不声称新语义结构|
|Counter-default rules|相同经典游戏名|明确合理替代规则；区分默认记忆与给定规则|
|Cross-game（可选）|通用规则类别|整个机制家族留出，不能混合解释为难度因素|

样本量按机制/模板/状态组规划，而非仅1000—3000条记录；先用分组误差及成本估计决定正式规模，冻结前检查模板泄漏、答案正确性、标注与所有调用预算。最终模型候选Qwen/DeepSeek/GLM/Kimi见model_candidates.md，官方目录不等于账号可调用。

下一轮多模型分阶段方案：先核实精确快照、参数、Thinking与费用和账户权限，提交小额连通性预算；后在相同冻结子集/同答案协议下做4家族开发比较，再提交正式全量调用/token/费用硬帽。原144/160/5元授权到本轮结束，不覆盖任一新模型或新问题；本文件不是付费授权。
'''
    put('formal_benchmark_design.md',formal)
    total_original=sum((Decimal(c['estimated_original_price_cny']) for c in cost.values()),Decimal(0))
    append('api_cost_report.md',f'''## 本轮v0.4真实预实验收尾

用户授权144正常请求、160含重试网络尝试、5元；实际{ledger['network_attempts']}尝试/{ledger['successful_responses']}有效HTTP响应。成功内容的严格JSON/Schema失败另计，不做额外生成重试。两设置总输入{sum(c['input_tokens'] for c in cost.values())}、输出{sum(c['output_tokens'] for c in cost.values())}、缓存输入{sum(c['cached_input_tokens'] for c in cost.values())}tokens。按短上下文官方原价估算{total_original}元；持久账本最高阶梯保守估算{ledger['upper_estimated_cost_cny']}元；无供应商账单，不称实际账单费用。按设置明细见results/phase1_pilot_v04/cost_by_method.json。原IR额度未转用，本轮未用余量也不转作新实验。
''')
    status=f'''# 第一阶段状态：本轮开发预实验已完成

当前以USER_PHASE1_DIRECTIVE_20261213.md及USER_PILOT_DIRECTIVE_20261213.md为准：先任务书1—4，CGPR保留延后。

- v0.4整改432开发题/108组/90去模板状态/18模板/6机制；旧292题、180/48题、旧响应不覆盖。单主体收益原子项粒度与旧复合块不同，不能把题数和原子数变化当独立结构增长。
- 六捷径基线已做；旧全选EM35/60，v0.4全选0，但本轮pilot多数先验13/18，仍有捷径。详细宏/微P/R/F1/EM、随机30种子和分组见shortcut_baseline_report.md。
- 结构审查：全规则AST18、未内联记账式17、条件集合10、精确数据DAG同构类12、影响图4；不作函数语义独立数证明。两个参考实现及注释核对通过，新增1800随机状态；最终测试状态见results/local_tests.json。
- 本轮72题/36状态组、同题两提示真实执行完毕：{ledger['network_attempts']}网络尝试，原价估算{total_original}元（非账单），最高阶梯保守估算{ledger['upper_estimated_cost_cny']}元，未越160/5。
- Direct端到端{scores['direct']['summary']['correct']}/72，Structured Steps {scores['step_by_step']['summary']['correct']}/72；模板聚类差值区间[{interval[0]:+.4f},{interval[1]:+.4f}]，小样本单次开发，不称稳定优势。全部结果/错误/图表入口phase1_pilot_results.md、phase1_pilot_error_analysis.md、figures/phase1_pilot_v04/。
- 正式测试集未冻结；系统综述、独立人工审核、更多控制变量/组合与结构留出、真正多模型评测及正式统计尚缺。任务书1—4仍未全部验收。
'''
    put('PHASE1_STATUS.md',status);put('PROJECT_STATE.md',status+'''

后续先读本状态、DECISIONS、NOVELTY_STATUS、RESEARCH_PROMPT和最新用户原文。不要再次调用本轮已成功请求，不用剩余预算做新Prompt/新模型。当前关闭已完成阶段的执行开关；Key只在本机.env，未改写或输出。配置/原始响应/SQLite/严格评分/配对统计/审查证据全部落盘。

环境：Python绝对路径见README，Windows默认python别名不可用。图表标准库依赖额外安装在项目.research-libs并锁定版本，不修改系统Python；figures输出SVG/PDF/300dpi PNG。单Agent工作，无第三方代码复现或独立人工标注声明。
''')
    put('NEXT_STEPS.md','''# 下一步（本轮收尾后）

1. 审查本轮T1范围/触发错误与格式失败，保留严格主分及恢复敏感性；安排独立人工抽检，不猜测内部原因。
2. 按benchmark_revision_plan.md先设计24—36候选结构，完成公式简化、同构/语义关联、控制变量对与双实现答案；不以60—120模板目标虚增同图或参数变体。
3. 按formal_benchmark_design.md拟定ID/组合/结构/改写/替代规则隔离清单，当前18模板继续归开发；不立即冻结正式集。
4. 补齐系统检索纳排、书目信息和强近邻的公开数据/评分代码核验；优先Benchmark与捷径/组合泛化，不扩CGPR专项。
5. 核实4模型家族精确版本/API/Thinking/费用/账户权限，先提交新连通性和开发比较预算，批准后再运行；旧160/5元不再用于任何新问题。
6. 正式版本开发验收后冻结，再做多模型正式实验、分组统计与真实错误分析；任务书1—4达标后再决定任务书5增强。CGPR未定型。
''')
    put('TASKBOOK_TRACEABILITY.md','''# 任务书1—6验收对应（本轮完成后）

|项|已有可验证成果|仍缺|
|---|---|---|
|1 总体现状与路线|旧核心/9篇新增全文及阅读深度；23列对比；捷径/组合/统计方法补核；RQ与路线|系统检索纳排/国内分类、完整书目、近邻数据与评分源码深审|
|2 游戏/规则/数据|6机制18模板；旧180/48/292及修订432；明确T1/T4、独立精确答案/结构审查|更广真实结构、严格控制对、真正改写/OOD、独立人工复核、正式数据|
|3 生成/标准答案/评分|两参考实现+注释、108组/新增1800随机状态、严格宏微评分、非LLM基线、配对聚类、完整版本|正式数据校验、标签独立审查、完善依赖/组合隔离和统计规划|
|4 多模型/错误/因素|本轮单Qwen72题两提示真实结果与错误/成本/图表；旧IR试验保留|代表多家族正式结果、可靠难度/泛化分析、更多独立模板/状态与标注复核|
|5 增强对照|历史CGPR候选及负证据保留|第一阶段尚未验收；当前不启动|
|6 完整统计与论文|阶段实测表/图和可复现材料|正式统计、完整论文、成果整理|

第一阶段仍未完成；144请求完成不是任务书第4项完整完成。截止2027-05-07。
''')
    put('PHASE1_ACCEPTANCE.md','''# 第一阶段验收（当前）

任务书1—4均未整体验收。已通过的阶段门：规则识别整改、六非LLM捷径诊断、18模板结构审查、双实现与注释答案校验、冻结72题/36组、已授权Qwen144请求、严格评分/配对统计/错误审查/成本/实测图。

|项目|本轮状态|整体验收仍需|
|---|---|---|
|系统调研|定向方法核验深化|系统检索、近邻代码/数据、完整参考信息|
|代表数据|可运行开发修订版|更多结构/控制对/改写/OOD、人工复核、正式数据|
|独立Benchmark|真实API至离线分析路径已执行|正式版质量与隔离、独立标签审核、样本量与统计方案|
|多模型评估|一个主要模型、两个提示的小规模开发试验|多家族真实同协议结果与泛化/因素/可靠错误结论|

不得把高F1、全选基线失效、局部高准确率、有限测试、单Qwen单次差异等同于全面理解、无捷径、稳定增强或正式Benchmark完成。所有未见模板声明需以实际隔离清单验证。
''')
    append('DECISIONS.md',f'''D023：本轮真实预实验{ledger['network_attempts']}尝试已完成；不使用未用重试额度扩展新调用。严格主成绩保留全部格式失败，最后answer恢复仅作离线敏感性。

D024：依据本轮小样本结果，继续修订方法中立Benchmark；不确认提示优势稳定、不冻结正式测试、不进入CGPR。全规则AST18与数据DAG12是不同口径。
''')
    append('EXPERIMENT_LOG.md',f'''API-P1-002：冻结v0.4 72题/36组/18模板、两提示；真实{ledger['network_attempts']}尝试、{ledger['successful_responses']}响应。Direct {scores['direct']['summary']['correct']}/72；Steps {scores['step_by_step']['summary']['correct']}/72。原价估算{total_original}元，最高阶梯{ledger['upper_estimated_cost_cny']}元，非账单。原始response+usage+配置+SQLite保留；无额外标注模型调用。

ANALYSIS-P1-001：配对正确→错{pair['correct_to_incorrect']}，错→正确{pair['incorrect_to_correct']}；模板聚类差95%区间{interval}。错误{len(reviewed)}响应，允许多标签和K未知原因，无独立人工审核。图表基于实际结果，非注入程序或模拟响应。
''')
    append('CLAIMS_AND_EVIDENCE.md',f'''## 本轮完成的实证与限制

真实144请求范围证据：configs/phase1_pilot_v04、results/phase1_pilot_v04_raw/SQLite/attempt文件；实际{ledger['network_attempts']}尝试。Direct {scores['direct']['summary']['correct']}/72、Steps {scores['step_by_step']['summary']['correct']}/72，主成绩strict，不隐去格式错误。错误证据和逐题Gold仅离线分析，不反馈模型。

两提示差{pair['accuracy_difference']:+.4f}、模板Bootstrap区间{interval}：只支持该次开发结果，不证明稳定优劣或内在能力提升。六捷径基线及先验高分保留；18模板有12数据DAG同构类，不代表18独立机制。Formal/Multi-model/因果难度/全面语义正确均未验证。
''')
    append('NOVELTY_STATUS.md','''本轮仅完成任务书1—4下的Qwen开发预实验与Benchmark整改；没有实施新CGPR模块或确认新算法。规则原子化、DAG、非LLM捷径基线、结构化分步提示和聚类Bootstrap均作为成熟评测工程，不单独宣称原创。正式贡献仍待更完整数据、隔离、多模型和近邻复核。
''')
    # Close this exact authorization after all unique normal requests complete.
    plan_path=ROOT/'configs/phase1_pilot_v04/plan.json';current=load('configs/phase1_pilot_v04/plan.json')
    current.update(enabled=False,authorization_status='completed',completion_evidence='results/phase1_pilot_v04/summary.json')
    plan_path.write_text(json.dumps(current,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(reports_written=True,authorization_closed=True,network_attempts=ledger['network_attempts'],estimated_original_cny=str(total_original)),indent=2))

if __name__=='__main__':main()
