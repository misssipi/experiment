"""Record inspected primary sources; unknown is not a negative finding."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs'
FIELDS=['name','research_goal','task_types','game_types','explicit_nl_rules','given_actions','payoff_calculation','rule_identification',
        'condition_judgment','single_component','combined_payoff','dependencies','cross_participant_propagation','program_gold',
        'automatic_evaluation','difficulty_control','ood','error_analysis','public_data','public_code','reproduction_status','read_depth','primary_source']

# Y=verified presence, P=partial/related, N=outside explicitly stated scope, U=not verified.
def entry(name,goal,tasks,games,source,depth,**flags):
    row={k:'U' for k in FIELDS};row.update(name=name,research_goal=goal,task_types=tasks,game_types=games,primary_source=source,read_depth=depth,reproduction_status='not_run')
    row.update(flags);return row

ROWS=[
entry('RuleArena','real-world rule-guided reasoning','baggage/NBA/tax calculation','not economic interaction games','https://aclanthology.org/2025.acl-long.27/','previous full text and methods; code not run',explicit_nl_rules='Y',given_actions='P',payoff_calculation='P',condition_judgment='P',combined_payoff='P',dependencies='P',program_gold='Y',automatic_evaluation='Y',difficulty_control='Y',error_analysis='Y',public_data='Y',public_code='Y'),
entry('LogicGame','rule execution and planning','string/math/state operations','synthetic logical games','https://aclanthology.org/2025.findings-acl.77/','PDF sections3.1-3.2/4.1; appendixA location checked; repo landing',explicit_nl_rules='Y',given_actions='P',payoff_calculation='N',condition_judgment='P',dependencies='P',program_gold='P',automatic_evaluation='Y',difficulty_control='Y',error_analysis='Y',public_data='Y',public_code='U'),
entry('RuleTrek','agentic rule reasoning','RI/RD/E2E multi-file scenarios','six domains including game rules','https://arxiv.org/abs/2610.19698','PDF section3/4.1; scoring appendix located, not read fully',explicit_nl_rules='Y',given_actions='P',payoff_calculation='U',rule_identification='Y',condition_judgment='P',dependencies='Y',automatic_evaluation='P',difficulty_control='P',error_analysis='Y'),
entry('RuleWeaver','rule-centered scenario QA','rubric quality/rule recall/rule precision','policy/procedure/contract/narrative','https://arxiv.org/abs/2608.26832','PDF sections3.1-3.5/4 settings; author repo landing only',explicit_nl_rules='Y',rule_identification='Y',condition_judgment='P',dependencies='Y',automatic_evaluation='P',difficulty_control='Y',ood='P',error_analysis='Y',public_data='Y',public_code='Y'),
entry('GLEE','economic behavior and outcomes','bargaining/negotiation/persuasion','three economic game families','https://arxiv.org/abs/2410.05254','PDF section2 overview/2.1 formulas; HTML appendix index; author repo landing',explicit_nl_rules='Y',given_actions='N',payoff_calculation='P',combined_payoff='P',cross_participant_propagation='P',program_gold='P',automatic_evaluation='Y',difficulty_control='P',error_analysis='P',public_data='Y',public_code='Y'),
entry('GTBench','competitive strategic reasoning','play against opponents; NRA/Elo','10 including auction/negotiation/IPD','https://papers.neurips.cc/paper_files/paper/2024/file/3191170938b6102e5c203b036b7c16dd-Paper-Conference.pdf','PDF sections2.2/3 and error-profile heading; appendix not read fully',explicit_nl_rules='Y',given_actions='N',payoff_calculation='P',program_gold='P',automatic_evaluation='Y',difficulty_control='P',error_analysis='Y',public_code='Y'),
entry('GAMEBoT','competitive reasoning with intermediate checks','play games and answer subproblems','8 including Negotiation v2 and poker','https://aclanthology.org/2025.acl-long.378/','PDF sections2.3-2.5; repo landing; no full source audit',explicit_nl_rules='Y',given_actions='P',payoff_calculation='P',rule_identification='P',condition_judgment='P',single_component='P',combined_payoff='P',program_gold='Y',automatic_evaluation='Y',difficulty_control='P',error_analysis='Y',public_code='Y'),
entry('GovSim','sustainable cooperation','harvest/discuss/regenerate','shared-resource management','https://arxiv.org/abs/2404.16698','PDF sections2.3-2.4; reproducibility paper discovered separately',explicit_nl_rules='Y',given_actions='N',payoff_calculation='P',cross_participant_propagation='P',program_gold='P',automatic_evaluation='Y',difficulty_control='P',error_analysis='P',public_code='Y'),
entry('TMGBench','strategic reasoning and ToM','classic/story 2x2 matrices','2x2 matrix games','https://huggingface.co/datasets/pinkex/TMGBench','dataset card only; submission wording not acceptance',explicit_nl_rules='P',given_actions='U',payoff_calculation='U',automatic_evaluation='P',public_data='Y',public_code='P'),
entry('CoopEval','cooperation-sustaining mechanisms','repetition/reputation/mediation/contracting','four social dilemmas','https://xiao215.github.io/CoopEval/','author project page only; paper/code not read',explicit_nl_rules='U',given_actions='N',payoff_calculation='P',cross_participant_propagation='P',automatic_evaluation='P',public_code='Y'),
entry('Game-theoretic LLM','strategic workflows','equilibria/negotiation/rational decisions','complete/incomplete information games','https://arxiv.org/abs/2411.05990','primary abstract/metadata only; v2 Nov2024',given_actions='N',payoff_calculation='P',public_code='Y'),
entry('LLM Game Rule Understanding through OOD Fine-Tuning','rule understanding and transfer','solitaire rule questions and fine-tuning','solitaire variants','https://ojs.aaai.org/index.php/AIIDE/article/download/36804/38942/40881','publisher search+HF card; PDF HTTP failure; not method-reviewed',explicit_nl_rules='P',ood='Y',public_data='Y',public_code='Y'),
entry('FinQA','financial numerical reasoning','report/table QA and program generation','financial reporting','https://aclanthology.org/2021.emnlp-main.300/','PDF section3/formulas/evaluation and4.1-4.2; code not run',given_actions='N',payoff_calculation='P',single_component='P',combined_payoff='P',dependencies='P',program_gold='P',automatic_evaluation='Y',error_analysis='Y',public_data='Y',public_code='Y'),
entry('TAT-QA','hybrid numerical QA','table+text; answer scale and sign','financial reporting','https://aclanthology.org/2021.acl-long.254/','PDF section4.2 sign/scale metrics; abstract; full method not read',given_actions='N',payoff_calculation='P',single_component='P',combined_payoff='P',automatic_evaluation='Y',public_data='Y',public_code='Y'),
entry('GSM8K','arithmetic word problems','multi-step math answers','none','https://arxiv.org/abs/2110.14168','primary search result/abstract only; no new PDF read',given_actions='N',payoff_calculation='N',automatic_evaluation='Y',public_data='Y'),
entry('Program of Thoughts','separate computation and language reasoning','generate executable computations','math and financial QA','https://arxiv.org/abs/2211.12588','primary abstract and TMLR publication metadata only this turn',payoff_calculation='P',automatic_evaluation='Y'),
entry('Phase1-dev-v0.3 (ours; not published)','given-action payoff understanding','identification/single/combined/condition','6 game families;18 template IDs','data/phase1_development/manifest.json','local code+60-state crosscheck+1800 generated-state test',explicit_nl_rules='Y',given_actions='Y',payoff_calculation='Y',rule_identification='Y',condition_judgment='Y',single_component='Y',combined_payoff='Y',dependencies='U',cross_participant_propagation='Y',program_gold='Y',automatic_evaluation='Y',difficulty_control='P',ood='N',error_analysis='U',public_data='local_only',public_code='local_only',reproduction_status='local_42_tests_passed'),
]

REPORT='''# 第一阶段Benchmark相关工作（2026-12-13）

目标是评估**给定明确规则与已经发生的行动后，是否能正确识别收益来源、计算单项及组合收益**。它与选择最优行动、达到均衡、赢得对局、促成合作有联系，但测量对象不同。不能把任务对象不同直接当成创新证明。

已新增下载并提取9份全文，下载清单和SHA256见 references/phase1_manifest.json。下载不等于通读。旧7篇核心文献与3份代码归档完整保留；本轮没有重跑其模型实验。代码公开与代码可复现运行分列，未安装或执行第三方代码。

|工作|实际核验深度|对本项目的直接影响|
|---|---|---|
|[RuleArena](https://aclanthology.org/2025.acl-long.27/)|沿用前轮全文与方法核验|复杂真实规则、数值计算和程序答案不是新提出的评测要素|
|[LogicGame](https://aclanthology.org/2025.findings-acl.77/)|全文已下载，重点读§3.1–3.2和§4.1，定位附录A；未审完数据及评测源码|已区分答案与过程准确率、使用JSON协议和难度等级；不能声称首次做规则执行过程评测|
|[RuleTrek](https://arxiv.org/abs/2610.19698)|全文已下载，重点读§3构建/三任务与§4.1；附录评分Prompt仅定位|已按规则依赖组合场景并分开识别与推导；本项目需要证明收益专门诊断带来额外信息|
|[RuleWeaver](https://arxiv.org/abs/2608.26832)|全文已下载，重点读§3.1–3.5与§4设置，作者仓库页面核实；未审源码|已有规则类型、依赖规划、例外/冲突、规则召回/精确率；这些不能作为本基准的独有贡献|
|[GLEE](https://arxiv.org/abs/2410.05254)|全文已下载，读§2总览和§2.1博弈/收益公式；其余家族及统计附录未逐式审核|参数化博弈及公平/效率评测已有；本项目固定行动，避免策略好坏与计算对错混淆|
|[GTBench](https://papers.neurips.cc/paper_files/paper/2024/file/3191170938b6102e5c203b036b7c16dd-Paper-Conference.pdf)|全文已下载，读§2.2指标和§3任务；附录及源码未审完|已有10类竞技环境、拍卖/谈判/IPD，不能仅靠更多游戏名称区分；PDF标题为Limitations，与部分网页Capabilities标题不同，引用以实际PDF为准|
|[GAMEBoT](https://aclanthology.org/2025.acl-long.378/)|全文已下载，读§2.3–2.5，作者仓库页面核实|**已用程序生成中间子问题标准答案，并报告F1/Accuracy**。不能将“收益过程分解+自动校验”本身称为首次|
|[GovSim](https://arxiv.org/abs/2404.16698)|全文已下载，读§2.3–2.4动态与指标|主要是资源可持续性/合作结果；发现复现研究2505.09289，尚未深入比较|
|[TMGBench](https://huggingface.co/datasets/pinkex/TMGBench)|仅数据卡及目录说明|卡片称NeurIPS2025投稿，不据此确认录用；2×2矩阵/叙事情境/ToM；具体任务与评分待源码核验|
|[CoopEval](https://xiao215.github.io/CoopEval/)|仅作者项目页|比较重复、声誉、调解和合约；项目页ICML2026标识尚未与会议正式记录交叉核实|
|[Game-theoretic LLM](https://arxiv.org/abs/2411.05990)|官方摘要与v2元数据|战略工作流不是本轮待研发增强；45页全文尚未审读|
|[Game Rule Understanding/OOD](https://ojs.aaai.org/index.php/AIIDE/article/download/36804/38942/40881)|官方检索及作者HF卡，PDF下载失败|名称已确认，涉及Solitaire变体、规则理解及跨分布微调，方法和划分不能凭摘要断言；列为优先补读|
|[FinQA](https://aclanthology.org/2021.emnlp-main.300/)|全文已下载，读§3与§4.1–4.2|区分执行答案与程序准确率、讨论偶然答对和程序等价；本项目最终收益答对不能单独证明规则理解正确|
|[TAT-QA](https://aclanthology.org/2021.acl-long.254/)|全文已下载，读§4.2评分|强调保留符号及尺度；当前评分以精确有理数为准，不能把负号丢弃|
|[GSM8K](https://arxiv.org/abs/2110.14168)、[PoT](https://arxiv.org/abs/2211.12588)|本轮只核实摘要/官方元数据|作为算术与工具计算背景，尚不标为全文已读|

矩阵见 benchmark_comparison.csv（23列，20个比较维度及核验信息，17行）。Y=在已读材料中明确存在；P=部分或相关功能；N=明确不属于所述任务范围；U=未核实。U不能解读为不存在。程序生成环境奖励不等于程序生成独立规则理解答案，因此相关列多为P。

第一阶段研究差异只能暂表述为：在给定行动下，以方法中立的配对任务及精确答案，联合诊断规则识别、单项数值与多项收益计算，并检查非默认经济机制和合理规则变化。是否形成充分Benchmark贡献，要由更严格的数据质量、模板/结构隔离、真实多模型结果及与上述近邻的数据/源码比较支持。当前不能声明首次或领先。

仍缺：近邻逐样本/评分源码审查、更多2024–2026数学/组合泛化基准、国内研究分类、检索去重与纳排流程、版权/许可核验。任务书第1项未完成系统综述验收。
'''

def main():
    with (DOC/'benchmark_comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader();writer.writerows(ROWS)
    (DOC/'benchmark_related_work.md').write_text(REPORT,encoding='utf-8')
    bib=DOC/'references.bib';text=bib.read_text(encoding='utf-8')
    additions=[('gui2025logicgame','LOGICGAME: Benchmarking Rule-Based Reasoning Abilities of Large Language Models','2025','https://aclanthology.org/2025.findings-acl.77/'),
               ('shapira2025glee','GLEE: A Unified Framework and Benchmark for Language-based Economic Environments','2025','https://arxiv.org/abs/2410.05254v2'),
               ('ruletrek2026','RuleTrek: Benchmarking Agentic Rule Reasoning in Complex Scenarios','2026','https://arxiv.org/abs/2610.19698'),
               ('yu2026ruleweaver','RuleWeaver: Benchmarking Rule-Centered Scenario Reasoning for Large Language Models','2026','https://arxiv.org/abs/2608.26832'),
               ('lin2025gamebot','GAMEBoT: Transparent Assessment of LLM Reasoning in Games','2025','https://aclanthology.org/2025.acl-long.378/'),
               ('duan2024gtbench','GTBench: Uncovering the Strategic Reasoning Limitations of LLMs via Game-Theoretic Evaluations','2024','https://papers.neurips.cc/paper_files/paper/2024/file/3191170938b6102e5c203b036b7c16dd-Paper-Conference.pdf'),
               ('piatti2024govsim','Cooperate or Collapse: Emergence of Sustainable Cooperation in a Society of LLM Agents','2024','https://arxiv.org/abs/2404.16698'),
               ('chen2021finqa','FinQA: A Dataset of Numerical Reasoning over Financial Data','2021','https://aclanthology.org/2021.emnlp-main.300/'),
               ('zhu2021tatqa','TAT-QA: A Question Answering Benchmark on a Hybrid of Tabular and Textual Content in Finance','2021','https://aclanthology.org/2021.acl-long.254/'),
               ('cobbe2021gsm8k','Training Verifiers to Solve Math Word Problems','2021','https://arxiv.org/abs/2110.14168'),
               ('chen2023pot','Program of Thoughts Prompting: Disentangling Computation from Reasoning for Numerical Reasoning Tasks','2023','https://arxiv.org/abs/2211.12588')]
    for key,title,year,url in additions:
        if '{'+key+',' not in text:text+='\n@misc{'+key+',\n title={'+title+'},\n year={'+year+'},\n url={'+url+'},\n note={Primary title/year/link verified; complete author and venue metadata pending}\n}\n'
    bib.write_text(text,encoding='utf-8')
    for file,addition in {
      'search_log.md':'\n## 2026-12-13 第一阶段检索补充\n检索RuleArena/LogicGame/RuleTrek/RuleWeaver/GLEE/GTBench/GAMEBoT/GovSim/CoopEval/TMGBench、LLM Game Rule Understanding、Game-theoretic LLM；补查FinQA/TAT-QA/GSM8K/PoT及四类经典博弈。渠道：ACL Anthology、arXiv、NeurIPS proceedings、作者GitHub/项目页、HF数据卡、AAAI出版页。9份新增PDF成功落盘；AIIDE PDF HTTP失败、eScholarship反机器人页面，未绕过。新下载清单references/phase1_manifest.json；阅读深度和待核实项见benchmark_related_work.md。当前是定向补检，非声称完整系统综述。\n',
      'literature_review.md':'\n## 2026-12-13 用户调整后的第一阶段综述\n当前重点已转为规则推理、数值计算、经济博弈与Benchmark。详见benchmark_related_work.md和23列比较矩阵；CGPR专项查重保留为第二阶段材料。GAMEBoT已含程序生成的中间答案；RuleWeaver/RuleTrek已有规则类型/依赖场景与识别评测，不能将这些一般要素作为独有创新。综述尚未验收完成。\n',
      'novelty_audit.md':'\n## 2026-12-13 优先级调整\n专项CGPR查重暂停扩展，保留全部已有判断。新增Benchmark近邻RuleWeaver、RuleTrek、GAMEBoT进一步说明规则类型、依赖组合和中间过程校验均有先例。暂不以算法原创成立作为第一阶段门槛；Benchmark差异仍须实证与近邻源码审查。\n'
    }.items():
        path=DOC/file;current=path.read_text(encoding='utf-8') if path.exists() else ''
        if addition not in current:path.write_text(current+addition,encoding='utf-8')
    print('Wrote benchmark comparison:',len(ROWS),'rows',len(FIELDS),'columns; literature depth recorded.')
if __name__=='__main__':main()
