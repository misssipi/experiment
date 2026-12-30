"""Finalize persisted stage facts from real artifacts. No network or credentials."""
import csv
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='## 2026-12-13 已授权阶段收尾'
UPDATES={
 'EXPERIMENT_LOG.md':'API-002：用户明确授权IR阶段最多40次/2元。冻结36请求已全部真实完成，36尝试/36HTTP响应，无重试；输入12159、输出14590tokens；短上下文官方原价估算0.0141038元，最高阶梯保守记账0.0846228元。没有跑其他提示词或扩大样本。\n\n+OFFLINE-003：7真实错×5种子×3探测Oracle诊断，random27/35、boundary34/35、generic_mutation31/35、typed_coverage35/35、mutation_plus_typed35/35；3模板/3重复错误家族，不能作独立创新证据。\n\n+ENG-007：33工程测试通过，独立源依赖/预算/选择器无oracle导入等有检查。测试不等于论文实验。',
 'DECISIONS.md':'D011：36请求比较没有中途改提示词。C工程基线当前优于E的当前收益得分，E提高执行但增加语义错，拒绝自动采用few-shot更优结论。\n\n+D012：新IR须支持多来源引用，当前单连续span不适合聚合，先不通过修改规则文本迎合IR。\n\n+D013：低成本Oracle诊断交互覆盖仅比边界多1/35，独立方法价值仍不足；完整CGPR继续No-Go。33测试通过。',
 'NOVELTY_STATUS.md':'36真实Qwen响应确认存在可执行错误，但只有3模板；Oracle交互诊断优势很小且无未见结构/算子验证，不能确认核心创新。C式原生Schema作为下一轮工程基线，最终算法不定型。',
 'CLAIMS_AND_EVIDENCE.md':'真实证据：C原生Schema9/12算术可执行且当前正确，E示例11/12可执行、6/12当前正确；7错误响应重复为3机制，另1常量实例特化排除。Oracle覆盖35/35不等于独立语义验证；边界34/35是强反证/限制。原始数据、负结果保留。',
 'NEXT_STEPS.md':'最新优先级：修复多source_rule_ids与自动语句ID协议；保留本轮冻结结果。结合合理结构族建立更多真实错误，先做强边界/传播变异对照，再独立测验证器与局部修正。IR36正常请求已完成，原授权剩4次是失败重试余量，不自动改跑新提示词；新阶段须另做预算方案。',
 'ISSUES.md':'初测与IR授权阶段均已实际完成，不再以缺Key阻塞。剩余障碍是IR多来源表示、只有3模板、验证器/修复器未知，以及尚未完成的近邻源码和经济基准查重。下一阶段未授权，不能沿用2元额度无限扩展。',
 'api_cost_report.md':'IR阶段用户已授权40次/2元，并完成36正常请求（无重试）。已知输入12159/输出14590tokens：短上下文估价0.0141038元，保守最高阶梯0.0846228元。加初测后，全部38次成功的原价估计0.0144804元；全部41次网络尝试含3未知失败的保守预留合计0.1473588元。未知失败不能当免费，估价不是账单。',
 'rule_ir_baseline_analysis.md':'12输入×A/C/E的36请求比较已完成，完整表见qwen_ir_results_20261213.md。C当前收益9/12、E6/12；原生Schema不保证出处/唯一ID/语义。单span协议缺陷已识别，不中途修正后重算旧实验。',
 'baseline_error_analysis.md':'Qwen新增真实错误分析见qwen_ir_results_20261213.md及method_requirements_from_errors.md。7份真实可执行错误响应有离线见证，5份当前错、2份当前碰巧正确；只涉及3重复机制。另1份常量实例特化不作已确认语义错。标签为AI证据审阅，独立人工裁决待完成。',
 'offline_probe_experiment.md':'已补跑低成本真实错误Oracle诊断，详情见offline_probe_results_20261213.md和results/offline_probe/diagnostic.json。不是完整机制实验：无独立验证器、无未见结构/算子、无九类注入错误全覆盖；不能按35次独立样本统计。',
 'semantic_verifier_analysis.md':'阶段收尾：仍未开展独立语义验证器可靠性测量。Oracle选择诊断绝不能记作验证器检测率。source_span存在检查仍只是出处，不是正确性判断。',
 'real_model_pilot_analysis.md':'已完成36真实IR可行性调用及7错误程序的离线Oracle诊断；未开展模型增强/局部修正实验，不能报告修复成功率。先修正出处协议与建立可靠部署验证关系。',
 'go_no_go_decision.md':'收尾复审：Qwen可执行错误存在（7响应/3机制），不是原先“未知是否存在”；但数量/结构代表性、独立验证器、修复与成本匹配收益未满足。完整CGPR继续No-Go，基准与基线修正Go。低成本Oracle35/35相对边界34/35不足以改变判定。',
 'method_selection.md':'收尾选择：以C原生Schema＋简化SSA/多出处/通用执行反馈作为待完善工程基线；E示例未显示收益优势。增强机制暂留带原文证据的局部关系及条件覆盖，不能将其领域适配称原创。完整方法定型等待强通用基线和未见真实错。',
 'literature_review.md':'新增补读CLOVER verify prompt176行、Logic-LM self_refinement142行及PrefRAG RAGFixer源码调用段，见reproducibility_review.md。最新两篇自动形式化方法/实验定向阅读已补，但完整源码与经济Benchmark候选仍不充分，不宣称系统查重闭环。',
 'search_log.md':'补查金融/合约：metamorphic testing financial software payoff functions；smart contracts token transfer；business rules test generation。核对IBM ICST2015作者页、Rahman/Izurieta2023方法/实验、2501.09955方法。Contrapuntal §3–6及Mechanical Verification §6案例继续定向阅读。'}

if __name__=='__main__':
    for name,text in UPDATES.items():
        p=ROOT/'docs'/name;old=p.read_text(encoding='utf-8')
        if MARK not in old: p.write_text(old+'\n\n'+MARK+'\n\n'+text.replace('\n+','\n')+'\n',encoding='utf-8')
    p=ROOT/'docs/PROJECT_STATE.md'
    state='''# 项目状态（2026-12-13阶段收尾）

任务书截止2027-05-07。已恢复长期指令/任务书/历史证据；本轮用户改用千问平台Qwen3.7-Flash，密钥只在本机.env，未输出或写入日志。

当前阶段：基准质量修订与真实IR可行性已推进；查重补充、错误分析与轻量Oracle诊断已做，但系统查重/可靠基线/完整核心预实验仍未闭环。完整CGPR No-Go，非证伪，不定型最终算法。

已完成事实：

- 先前7核心PDF/3代码归档保留；新增NIST组合覆盖、Fraser/Zeller传播变异、银行/众筹MR与业务规则测试一手证据，补读关键源码。19维矩阵现16行，全文/源码阅读缺口记录清楚。
- 旧180条开发记录全量审查：3模板、57种不同博弈状态、9去ID问题重复。独立ledger零不一致；原数据/旧本地12次模型响应不覆盖。
- 新增48条v0.2协议切片，12状态/3模板，条件判断、变化编号、清晰单项题与公开合法域。不当作结构泛化或正式测试集。
- 新增合法域、重复ID/评分输入校验、链式比较短路修复、SSA读写/拓扑/出处工具、安全API预算/缓存/原始响应与限流。33工程测试通过，results/local_tests.json exit0。
- 云API初测5尝试（3沙箱连接失败、2成功），然后用户另授权IR阶段40次/2元，实际36/36HTTP成功，无重试。原生Schema9/12算术可执行且当前收益正确；Schema+格式例11/12可执行、6/12当前收益正确；全流程含出处仅3/12与4/12。详见qwen_ir_results_20261213.md。
- 7份真实可执行错误响应、3重复机制，含2份原始状态答对而合法反事实失败。1份纯常量特化单列，不强判语义错。12份程序仅有限行动域通过，不称普遍语义正确。AI标签未独立人工裁决。
- 7错×5种子Oracle探测诊断：随机27/35、边界34/35、通用变异31/35、条件交互覆盖35/35、变异+交互35/35。选择器不读Gold，Gold仅离线评分；模板类型手工给定、搜索固定表记账，非端到端效率/独立语义验证。无未见算子/结构证据，创新性未成立。

费用与授权：41次云网络尝试、38次成功，成功请求已知原价估计0.0144804元（非账单）；含未知失败的保守预留0.1473588元。两个阶段各未突破0.1元/5次和2元/40次。IR剩4次仅作原失败重试余量，不自动新增提示词/实验；下一阶段须单独方案和授权。不读取或打印.env内容。

关键文件：api_setup.md、api_cost_report.md、benchmark_quality_audit.md、benchmark_statistics.md、rule_semantics_specification.md、oracle_validation_report.md、qwen_ir_results_20261213.md、offline_probe_results_20261213.md、method_requirements_from_errors.md、go_no_go_decision.md。原始响应和账本在results/qwen_connectivity与results/qwen_ir_feasibility；Gold/离线见证禁止进入运行时反馈。

最可行阶段路线：C原生Schema＋简化SSA、多来源引用/自动语句ID和通用执行反馈作为工程基线；增强候选先研究源文本局部关系及条件覆盖。单连续source_span不适合聚合，不能通过改规则迎合错误IR。E的执行优势没有转化为收益优势，不选E为最优推理机制。

未完成：经济基准候选/近邻源码查重；更多合理结构族及隔离划分；稳定多出处IR基线；30–60样本基础方法比较；独立语义验证器可靠性；九类受控注入与未见错误测试；真实增强、局部修复、统计泛化、最终算法及论文。H1–H5均无充分确认。

环境：Python绝对路径见README，默认python别名失效；git不在PATH，pdftotext可用，硬件CIM拒绝。云网络需已授权沙箱外调用；无需重新索取密钥。后续先读本状态、DECISIONS、NOVELTY_STATUS和RESEARCH_PROMPT，不重复已冻结调用。
'''
    p.write_text(state,encoding='utf-8')
    # Preserve manually reviewed labels when enriching the automatic taxonomy.
    annotations=[json.loads(l) for l in (ROOT/'results/qwen_ir_feasibility/reviewed_annotations.jsonl').read_text(encoding='utf-8').splitlines()]
    with (ROOT/'results/error_taxonomy.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    lookup={(a['sample_id'],a['mode']):a for a in annotations}
    for row in rows:
        a=lookup.get((row['sample_id'],row['mode']))
        if a: row['automatic_category']=';'.join(a['error_type']);row['manual_status']='AI_evidence_review_human_pending'
    with (ROOT/'results/error_taxonomy.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('Finalized research state and evidence. No API calls.')
