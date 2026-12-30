"""Render final-stage reports from real experiments and deterministic audits."""
from collections import Counter
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def table(head,rows):return '| '+' | '.join(head)+' |\n| '+' | '.join('---' for _ in head)+' |\n'+''.join('| '+' | '.join(str(x) for x in row)+' |\n' for row in rows)
def write(name,text):
    p=ROOT/'docs'/name;a=ROOT/'docs/archive/pre_freeze_review_20261213'/name
    if p.exists() and not a.exists():a.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,a)
    p.write_text(text.strip()+'\n',encoding='utf-8')
def latest(name,header,text):
    p=ROOT/'docs'/name;old=p.read_text(encoding='utf-8') if p.exists() else ''
    if header in old:old=old.split('\n\n---\n\n',1)[-1]
    p.write_text(header+'\n\n'+text+'\n\n---\n\n'+old,encoding='utf-8')

def main():
    r=read('results/protocol_retest_v3/detailed_audit.json');s=read('results/benchmark_final_audit_v05/final_quality_statistics.json');qa=read('results/formal_candidate_v05/quality_audit.json');tests=read('results/formal_candidate_v05/test_report.json');p=read('configs/formal_v05/plan.json');baseline=read('results/formal_candidate_v05/baseline_audit.json');oldplan=read('configs/protocol_retest_v3/plan.json')
    confirmation_path=ROOT/'results/protocol_confirmation_v31/summary.json';confirmation=json.loads(confirmation_path.read_text(encoding='utf-8')) if confirmation_path.exists() else None
    frozen=(ROOT/'data/benchmark_v1/freeze_manifest.json').exists();confirmation_state='已执行，通过' if confirmation and confirmation['gate_passed'] else '已执行，未通过' if confirmation else '未执行，等待新的独立授权'
    protocol_rows=[[m,x['n'],f"{x['protocol_valid']}/{x['n']}",f"{x['semantic_correct']}/{x['n']}",f"{x['end_to_end_correct']}/{x['n']}",x['representation_recovery'],x['observable_semantic_mismatch'],x['uninterpretable']] for m,x in r['by_method'].items()]
    result_table=table(['设置','响应','Protocol Compliance','Semantic Answer Accuracy','End-to-End Accuracy','表示恢复','可判语义错','弃权'],protocol_rows)
    bytask=table(['设置','任务/答案类型','合规/题数'],[[m,t,f"{x['protocol_valid']}/{x['n']}"] for m,v in r['by_method'].items() for t,x in v['by_task'].items()])
    write('protocol_retest_results.md',f'''# 48次真实协议复测结果（2026-12-13）

结论：原预注册v3门**未通过**。调用前固定的≥46/48、各设置≥23/24及无系统性任务失败条件保持不变；实际31/48。旧144响应及其严格成绩也未覆盖。

{result_table}

{bytask}

所有{r['network_attempts']}次网络尝试均成功，无重试、无截断；模型返回快照均为qwen3.7-flash-2026-07-15。输入{r['total_input_tokens']}、输出{r['total_output_tokens']} tokens。按官方原价估算{r['estimated_original_price_cny']}元，最高阶梯保守账本{r['conservative_ledger_cny']}元；未取得服务商账单，不称为已知实扣金额。

16份裸答案缺answer外层、1份分步解释含未转义双引号；17份格式异常全部在线识别，与离线一致。16次表示恢复只在预声明Semantic指标使用，原JSON损坏不做最后答案抽取。24题Gold重算与独立闭式/账本/原子注释交叉一致；17份可解释的语义错、1份因JSON损坏而弃权，不能把18份主指标不正确全部叫作规则理解错误。

详细逐题/错误证据/成本/原始哈希：results/protocol_retest_v3/response_audit.jsonl、semantic_error_review.jsonl、detailed_audit.json、raw_sha256.json；原始响应48份在results/protocol_retest_v3_raw。调用时Prompt/评分源码与冻结内容一致。新独立phase权限声明在原批次结束后才加入，不追改原实验。

新Prompt-v3.1只明确整个回复Schema与解释字符串引用，不改变v3评分器。其独立12请求确认状态：{confirmation_state}。原31/48失败不会因新试验通过而改写。新旧样本/Prompt不同，分数变化不能全归因于格式修复或解释步骤。
''')
    failure=ROOT/'docs/protocol_failure_analysis.md';old=failure.read_text(encoding='utf-8');marker='## 本轮48响应前瞻复测'
    if marker not in old:failure.write_text(old+'\n\n'+marker+'\n\n'+result_table+'\n系统性缺少answer外层共16份，另1份非法JSON；全部正确监测。不是原先只检查外层、漏查内层的同一实现错误；现在检查完整形状，但模型仍未遵循已声明输出。既不掩盖失败，也不把裸答案所有错误算作认知错误。详情protocol_retest_results.md。\n',encoding='utf-8')
    criteria=[('核心任务完整','PASS','三核心+三诊断'),('规则明确','PASS_WITH_LIMITS','税池helper记账歧义已在发布前澄清，未改数值答案'),('独立答案及推导','PASS_WITH_LIMITS','三路金额/原子触发与推导样例；同Agent共错风险仍在'),('合法输入','PASS','6000随机、全部360规范组及48反事实状态'),('自动评分','PASS',f'{tests["tests_run"]}项测试与24复测Gold再验证；未发现已知误接受/误拒绝'),('真实协议','PASS_WITH_RECORDED_V3_FAILURE' if frozen else 'FAIL_BLOCKER','原v3=31/48未过；Prompt-v3.1 '+confirmation_state),('捷径','PASS_WITH_LIMITS','12类已测基线，ID先验与零金额先验单列'),('语义多样性','PASS_WITH_LIMITS','270对同域模板全部有非等价见证，非60独立机制'),('划分隔离','PASS_WITH_LIMITS','Dev/Test状态组不重叠；ID模板与配对共享按预定设计'),('对照设计','PASS','300关系核验；532唯一题成员，284关系两端皆heldout'),('OOD定义','PASS_WITH_LIMITS','相对开发分布；无跨游戏、无预训练未见保证'),('版本和哈希','PASS' if frozen else 'READY_NOT_FROZEN',s['dataset_sha256']),('可复现','PASS_OFFLINE','固定清单、预算/缓存、评分/统计与拒绝无真实结果；账户待独立审批'),('局限披露','PASS','见dataset_card与本报告')]
    acceptance=dict(dataset_sha256=s['dataset_sha256'],frozen=frozen,decision='FROZEN_V1' if frozen else 'NO_FREEZE_REAL_PROTOCOL_FAILED',blocking_criteria=[] if frozen else [6],criteria=[dict(id=i+1,criterion=a,status=b,evidence=c) for i,(a,b,c) in enumerate(criteria)])
    (ROOT/'results/formal_candidate_v05/acceptance.json').write_text(json.dumps(acceptance,ensure_ascii=False,indent=2),encoding='utf-8')
    write('formal_benchmark_acceptance.md','# 最终质量验收矩阵\n\n'+table(['项','要求','状态','证据/限制'],[[i+1,*x] for i,x in enumerate(criteria)])+'\n原48调用失败结论保留。没有因为低费用沿用余量或按结果调评分。若新的前瞻确认获批且通过才可发布v1.0；否则不冻结。\n')
    partitions=table(['层次','题数','关系'],[['全候选',2419,'集合总数'],['Development',376,'与heldout按题和状态组不交叉'],['Heldout候选总池',2043,'含核心和诊断两个不交叉子集'],['Heldout核心T1/T2/T3',1041,'heldout子集'],['Heldout辅助T4/T5/T6',1002,'heldout子集'],['正式实验固定选择',1049,'heldout子集：核心580+辅助469'],['对照关系成员',532,'覆盖Dev和heldout；与核心/诊断重叠，不能再相加'],['对照关系',300,'关系数不是新增300题']])
    distributions='\n\n'.join('## '+label+'\n\n'+table(['类别','数量'],s[key].items()) for label,key in [('经济博弈','by_game'),('任务','by_task'),('状态组/分区','group_by_split'),('ID/OOD题数','by_split'),('结构难度题数','difficulty_by_record'),('模板依赖深度','depth_by_template'),('收益交互模板覆盖','interactions_by_template'),('语义对照类别','contrast_by_kind')])
    quality=f'''# 最终候选数据质量报告

{partitions}

2419题均保留，没有为了规模或模型失败增删题。376开发题/64组与2043heldout题/356组分开；532对照成员中开发{ s['contrast_members_development'] }、heldout{ s['contrast_members_heldout'] }，300关系中284关系可在heldout完整评价。ID→Paraphrase为明示成对共享，非随机泄漏。

270个同游戏模板对全部存在合法状态收益差异，闭式/事件/注释一致；私有见证formal_v05_semantic_witnesses.json。它证明这些模板在其同域投影下不是纯数值重复，不证明60种完全独立机制或跨游戏函数可比较。6000有放回随机状态与所有固定/反事实状态通过；完全重复0，未预设的组跨分区重叠0，已知旧模型同输入非开发重用0。

发布前发现税池规则的“征收并汇总”措辞可能让helper被误读为再次扣税，已澄清仅计算中间量；候选原文归档data/archive/formal_candidate_v05_pre_final_quality。只修改该条文字，Gold字节哈希、ID、状态、任务及划分均保持不变；更正证据results/benchmark_final_audit_v05/clarification_delta.json。当前候选SHA256为{s['dataset_sha256']}。

剩余阻塞是协议，不是以上离线答案一致性：原48份严格合规31份，系统性Direct封装失败；新Prompt需独立授权确认。不能将91项工程测试当作真实协议已过。独立人类审核、自由自然语言改写、跨游戏OOD、预训练污染不可验证是披露局限，不单独无限推迟合理发布。

{distributions}

结构难度是预先确定的操作性分层，不是已经由模型分数验证的难度。规则类型可重叠，覆盖数不能相加当总模板数。完整60模板逐项分布与签名见final_quality_statistics.json及私有structural_signatures。
'''
    write('dataset_quality_report.md',quality);write('dataset_statistics.md',quality)
    prior=table(['先验/弱基线','T1','T2','T3','T4','T5','T6'],[[method]+[f"{sum(x['accuracy']*x['observations'] for x in baseline['task_scores'] if x['method']==method and x['task_type']==t)/sum(x['observations'] for x in baseline['task_scores'] if x['method']==method and x['task_type']==t):.3%}" for t in ('identification','single','combined','condition','subject','binding')] for method in ('global_prior','game_prior','template_prior','rule_type_prior','participant_prior','always_active','constant_zero','surface')])
    latest('shortcut_baseline_report.md','# 最终捷径判断（原报告保留）',prior+'\n旧13/18仅18道T1、同模板排除评测组校准的规则文本先验，不是全局多数。整改后模板先验总T1为14.815%，但ID仍46/84=54.762%；不能用无覆盖OOD稀释平均分声称捷径消失。已测基线未显示能够破坏全部核心任务的严重捷径：固定先验无法正确响应需改变答案的状态对照。T2零金额38.141%与T5主体词面/T6读取高分符合任务结构；分别报告，不靠强制平衡或丢简单题解决。结论限定已测12类，不证明不存在任何捷径。')
    write('dataset_card.md',f'''# Dataset Card：{'Benchmark v1.0' if frozen else 'v0.5最终候选，v1.0尚未冻结'}

用途：固定规则与行动后的收益识别、单项及组合计算，附条件/主体/字段绑定诊断；不测策略优化、均衡或人类经济行为拟合。中文自然语言与JSON状态，六家族、60规则组合模板；经典主干和自定义结算清楚区分。

{partitions}

核心任务T1识别最终生效直接记账规则，T2计算指定编号收益项，T3计算全部主体收益；三诊断不计入核心主指标。按群组/模板关联，不把题数当独立任务数。公开数据只有规则/状态/问题与成员配对，Gold、完整公式/依赖和正确关系在private_gold。

生成seed20261215，QA seed20261216，语义见证seed20261217；Fraction精确，不舍入；非法参数拒绝，空分配集合不征税，外部资金不默认守恒。source data/formal_candidate_v05/samples.jsonl，SHA256 {s['dataset_sha256']}。税池helper文字澄清已归档，答案未变。

局限：单Agent编写与交叉校验可能共错；没有独立人类审核；政策复用而非60独立机制；有限词面改写、无跨游戏OOD；OOD只相对项目开发/校准分布；不能确认预训练不可见。模板先验ID较高、零金额和简单诊断高分均分层披露。发布许可待权利人决定，不把外部论文/代码快照重新授权。

原48响应真实协议试验失败31/48，新Prompt确认：{confirmation_state}。冻结状态见BENCHMARK_FREEZE_REPORT.md；不能把候选构建当正式模型成绩。正式结果出现后不修改测试、答案、Prompt或评分；真实缺陷通过新版本和独立更正报告处理。
''')
    status='已正式冻结v1.0' if frozen else '未正式冻结v1.0（原协议门未过）'
    write('BENCHMARK_FREEZE_REPORT.md',f'''# Benchmark最终冻结审查（2026-12-13）

**结论：{status}。**

原48次授权已完整执行并关闭；实际31/48合规，未达预注册46/48。不能回溯修改评分或放宽旧门。新增Prompt-v3.1确认状态：{confirmation_state}，其新增预算不占用旧失败重试余量。

数据离线必要质量已通过：三核心/三诊断、精确独立答案、合法状态、300关系、270对语义差异见证、重复与组隔离、捷径分层和可复现执行。税池原文潜在记账歧义已在发布前澄清，Gold未改。剩余单Agent、有限改写、无跨游戏OOD等为已披露非阻塞局限。

{partitions}

正式实验选择1049题，不是全部2419；它包含580核心题和469辅助题。题目对照成员532与这些集合重叠，不能再相加。完整分区见dataset_statistics.md。

发布程序freeze_benchmark.py默认拒绝没有真实前瞻确认的冻结。通过后生成data/benchmark_v1的Development、heldout、各ID/OOD、核心/诊断与固定选择文件；对应私有答案、注释、见证及源代码快照在private_gold/benchmark_v1。记录候选/发布哈希、生成器与模板版本、Prompt与评分、指标、正式配置、随机种子、Python/SQLite/依赖环境、冻结日期、代码SHA256及局限。没有伪造Git commit。

如果本报告仍为未冻结状态，就没有把预备发布代码当成已发布v1.0。正式多模型未授权，不能立即开始；接入检查亦计入未来正式预算。
''')
    models=table(['准确ID/家族','服务商','依据','Thinking请求','输入/输出估计tokens','官方输入/输出元/M','正常调用','估算元'],[[x['model']+' / '+x['family'],'千问AI平台','四家族同接口对照；成本/代际差异','enable_thinking=false',f"{x['estimated_input_tokens']}/{x['estimated_output_tokens']}",x['input_price']+'/'+x['output_price'],x['calls'],x['estimated_original_price_cny']] for x in p['models']])
    citations='\n'.join(f"- [{x['model']}官方模型页]({x['source']})" for x in p['models'])
    write('formal_experiment_budget.md',f'''# 最终正式预算草案（未授权）

{models}

{citations}

所有价格为每百万tokens原价，不假设缓存优惠；Qwen/GLM取≤32k阶梯，DeepSeek取忙时，Kimi按固定价。2026-12-13已核实；本轮DeepSeek页面工具重取失败，保留同日此前官方快照证据，正式调用前必须再确认。Qwen/DeepSeek为指定快照；GLM/Kimi是服务商别名，不能保证权重不可变。

核心四模型Direct同1049题=4196次；专项Qwen/DeepSeek各1049分步=2098次；兼容性每模型5道开发题覆盖ID列表、数值、主体映射、布尔和主体字符串=20次。正常共{p['normal_calls']}次，其中正式6294、接入20；含重试最多{p['attempt_cap']}尝试。输入按5000 tokens/次、Direct输出150/分步900规划，合计估算{p['estimated_total_cny']}元，建议硬上限150元。调用数和金额同时封顶；未知失败保留完整保守预留，缓存不重复计真实调用。

所需Key：优先复用本机千问LLM_API_KEY，无需先索取另外三家Key，但账户是否已开通这三模型尚未实测。未配置GPT/Gemini/Claude，不编造其ID/价格/可用性。独立20次接入检查获未来正式预算授权才执行；遇权限/Thinking/协议不符立即停，不静默换模型或参数。

串行6RPM最低派发{p['minimum_dispatch_hours']}小时，规划18—36小时，含网络失败可更长；断点恢复使用相同清单/缓存。This is a proposal, not a charge:不存在本轮150元正式授权。原48次2元授权已经结束，另12次Prompt确认也不包含正式测试或其他模型。
''')
    write('formal_experiment_plan.md',f'''# 最终四家族实验方案（执行仍受协议/冻结/授权门约束）

四家族：Qwen3.7-Flash（qwen3.7-flash-2026-07-15）、DeepSeek V4.1 Flash-1017（deepseek-v4.1-flash-1017）、GLM-5.1（glm-5.1）、Kimi K2.6（kimi-k2.6），均通过千问兼容接口。依据是不同家族/能力与成本层次下同题测量，并控制平台差异；不是基于预先猜测排名。选择同平台牺牲服务商多样性，明确局限。

共同核心：四模型Direct同1049题；专项：Qwen/DeepSeek同1049题分步，共6实验单元，不牺牲主比较可比性。所有任务、游戏、复杂度、交互和ID/OOD均可分层。1049题含580核心、469辅助；主指标只对三核心任务等权。主体/字段简单诊断不抬高核心排名。

Prompt-v3原48次31/48协议失败；预备v3.1只澄清整个回复Schema和解释引用，仍用原v3评分器，不用原生API Schema保证跨家族接口一致。其状态：{confirmation_state}；没有通过前不用于正式调用。统一temperature0、关闭Thinking、max_tokens2048；接入只能检验参数被接受与响应可观测行为，不能证明服务器内部没有钳制温度或变更权重。

正式前20次开发接入检查覆盖5答案类型，原计划8次仅标量检查已补足；这些检查计费用、不计正式准确率。原价估算{p['estimated_total_cny']}元，{p['normal_calls']}正常/{p['attempt_cap']}最多尝试/150元建议硬帽，均待授权。

预声明统计见statistical_analysis_plan.md。自动离线脚本输出模型/任务/游戏/分区、复杂度和交互分层、同题提示差值、对照正确性、模板Bootstrap及家族敏感性，附错误复核队列。单项0金额分层不能直接当未触发；复杂度/数字位数/输出宽度有混杂，不作因果解释。

状态门：新Prompt确认→最终验收→v1.0发布→正式独立授权→20次接入→6294正式请求→离线统计。run_formal_experiment --execute在授权或冻结缺失时不读密钥；每模型/每提示分别计连续异常，避免另一设置的成功掩盖系统失败。当前不具备立即付费启动条件。
''')
    tasks=table(['任务书项','交付/实现','证据','状态','局限'],[['1综述/目标/路线','phase1_literature_synthesis；相关工作矩阵/来源；文献与代码阅读记录','方法/实验位置、机构首页及实际源码核验','完成（定向综述范围）','非穷尽系统综述；部分源码/附录/许可待完善'],['2数据构建','build_formal_candidate、独立reference/ledger、私有Gold、数据卡','6000状态、270模板对见证、300关系、Gold不变更正','完成（数据构建交付），发布门仍受协议约束','非60独立机制；同Agent验证'],['3评测体系','共享解析/评分、真实复测、预算/缓存、复现/统计','原48真实响应31/48，91工程测试','完成' if frozen else '未验收：协议整改待真实确认','不能以测试通过数代替协议验收'],['4多模型','固定1049题×四家族主组+两专项；默认关闭runner','请求/预算哈希；无正式模型成绩','准备已交付，未授权/未执行','账户兼容性待正式预算下检查']])
    write('phase1_taskbook_delivery_v05.md','# 任务书1—4最终验收对应\n\n'+tasks+'\n第1—3项整体'+('达到发布验收' if frozen else '尚未全部验收：第3项协议门未过')+'。第5项CGPR继续第二阶段，不用其假设筛题；第6项可整理已有结果，但不虚称完整正式实验已做。\n')
    write('reproducibility_guide.md',f'''# 可复现运行指南（2026-12-13）

Python解释器：C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe；核心构建、HTTP、评分、统计仅用标准库，制图可选依赖锁在requirements-figures.lock。无可用Git commit时使用source_sha256与快照，不伪造提交。已执行{tests['tests_run']}项工程测试。

离线检查：scripts/validate_formal_candidate.py；scripts/final_benchmark_audit.py；scripts/audit_formal_baselines.py；scripts/record_candidate_tests.py。它们可用私有答案，不能导入模型推理进程。当前数据SHA256 {s['dataset_sha256']}。

48次原协议已完成并关闭，勿再次--execute；离线可运行analyze_protocol_retest.py与audit_retest_results.py复算，但后者关于当前源代码的比较应对照调用时source_snapshot。新确认默认只运行run_protocol_confirmation.py dry-run；只有新明确授权后才加--execute，结果用analyze_protocol_confirmation.py。未授权时不得沿用旧剩余重试额度。

新确认通过后，freeze_benchmark.py生成真正v1.0发布和私有源代码快照；未通过或不存在证据则拒绝，不造freeze文件。发布后不要重新运行prepare或build覆盖实验配置。

正式多模型另批：独立approval.json绑定请求哈希与金额/尝试帽；默认run_formal_experiment.py只校验清单。--execute还需发布清单及协议门通过；用共享检查器记录每份输出，独立进程拒绝Gold读取。完成后analyze_formal_experiment.py离线评分，缺真实响应不会生成假成绩；部分结果必须显式标诊断。

冻结后发现缺陷用新版本+更正报告，禁止看正式结果更改题目、答案、Prompt或评分。2419是总库，不是正式运行题数；正式固定选择1049，具体分区见冻结报告。
''')
    write('PHASE1_ACCEPTANCE.md','# 第一阶段验收状态\n\n'+tasks+'\n\n'+status+'。原48次已执行，新增Prompt确认'+confirmation_state+'。正式多模型未授权，CGPR继续第二阶段。')
    current=f'''原48次真实Qwen协议复测已完成：48次网络尝试/48成功/0重试，Direct PC8/24、SAA9/24、E2E6/24；Steps PC23/24、SAA21/24、E2E21/24。总体PC31/48未过原门；17可判语义错、1非法JSON弃权，16裸答案恢复仅用于预声明语义指标。输入27440/输出7577 tokens，原价估算0.0115496元，保守记账0.0692976元，非服务商账单。调用与费用均在60/2帽内，原授权已completed/disabled，不可沿用余额。

最终候选仍2419题/60组合模板/420组/300关系；376开发、2043heldout（1041核心+1002辅助），正式固定选择1049（580核心+469辅助）。270对同域模板有差异见证；税池helper仅文字澄清，Gold/ID/划分不变，当前候选hash {s['dataset_sha256']}。{tests['tests_run']}测试及6000状态通过；原协议失败不因工程测试改变。

{status}。最小Prompt-v3.1（原评分器不变）独立6题×2=12正常/最多16尝试/1元申请，状态{confirmation_state}，见protocol_confirmation_budget.md与configs/protocol_confirmation_v31。必须收到新的明确授权才可调用，不能把12个新Prompt请求算成旧失败重试。四家族正式计划1049题、6314正常含20接入、6946尝试、估计106.77046元、建议150元，仍未授权。任务1定向综述、任务2数据构建交付可验收；任务3{'已验收' if frozen else '协议门未验收'}，第1—3整体{'已完成' if frozen else '未全部完成'}。CGPR继续延后。

读取USER_FREEZE_DIRECTIVE_20261213.md、BENCHMARK_FREEZE_REPORT、protocol_retest_results、phase1_taskbook_delivery_v05、statistical_analysis_plan及NEXT_STEPS恢复上下文。'''
    for name in ('PROJECT_STATE.md','PHASE1_STATUS.md','TASKBOOK_TRACEABILITY.md','CLAIMS_AND_EVIDENCE.md'):latest(name,'# 2026-12-13 真实协议复测与最终验收',current)
    latest('EXPERIMENT_LOG.md','# 2026-12-13 48次真实复测实录',current+'\n没有正式多模型调用，新增工程fixture没有充作真实响应；48份原始响应与调用前协议快照完整保存。')
    latest('DECISIONS.md','# D034—D040：真实复测与发布门', '''D034：用户最新附件明确授权48正常/60尝试/2元；已按原清单执行，不再申请这一授权。

D035：31/48未达46/48，原协议失败保留。在线形状监测已覆盖全部异常；模型格式遵循仍失败，不归因于监测遗漏。

D036：税池helper措辞发布前澄清；Gold与划分不变，并补270对同域语义见证，非60独立经济机制。

D037：按任务书实际要求验收定向综述与数据构建，不要求穷尽源码复现；协议问题单独阻塞评测发布。

D038：只改Prompt整对象Schema与解释引用，不改原v3评分器；另申请12正常/16尝试/1元确认。新小批门前瞻11/12、缺封装0、无重复故障类别，不回溯改旧门。

D039：正式接入从每模型2题扩为5答案类型，正常6314/尝试6946/估算106.77046元；正式预算仍未授权。

D040：无新真实确认通过不得发布v1.0；通过后结束开发并用源代码/环境/数据/Prompt/评分哈希冻结，正式结果之后只允许独立新版本更正。''')
    latest('ISSUES.md','# 2026-12-13 当前阻塞证据','原48次系统性Direct缺封装16份，分步1份非法JSON；原协议门失败。新Prompt确认'+confirmation_state+'；未获新授权不能调用。税池文字潜在重复记账已修正，Gold未变。正式预算、三新增模型账户权限/兼容性仍待；并不把这些费用或本轮失败藏起来。')
    write('NEXT_STEPS.md',f'''# 下一步（原48次已完成）

1. 不再调用原48清单。其31/48门失败、预算已关闭，保存负结果与17语义错/1弃权。
2. 等待新的12正常/16尝试/1元Prompt-v3.1确认授权；当前{confirmation_state}。获授权后才写approval_record/启用独立plan，运行run_protocol_confirmation并用analyze_protocol_confirmation复算；不沿用旧余量。
3. 新确认通过则按最终14项矩阵发布真正Benchmark v1.0，记录原v3失败，不扩数据、不重做大开发pilot。冻结程序已准备；不通过则只针对实际阻塞给最小方案，不追求完美局限。
4. 另行审批四模型正式6314正常/6946尝试/建议150元。先20次开发接口兼容检查，成功再按1049同题主组+两提示专项执行6294正式请求；不静默换模型。
5. 按SAP-v1离线评分、关系控制、配对与家族敏感性/多重比较，整理真实错误。CGPR继续第二阶段。
''')
    latest('api_cost_report.md','# 2026-12-13 原48次协议复测费用',f'已执行48次/无重试，输入27440、输出7577 tokens；原价估算0.0115496元，保守0.0692976元，非实际账单。新12次确认{confirmation_state}；正式多模型未授权未消费。')
    latest('phase1_pilot_budget.md','# 当前实际授权边界','原144请求旧pilot结束；原48请求本轮授权也已结束。新Prompt12次独立确认待审批；正式6314次计划另批。没有可转用的旧余额。')
    ag=ROOT/'AGENTS.md';text=ag.read_text(encoding='utf-8');text=text.replace('- 最新指令 docs/USER_FORMAL_DIRECTIVE_20261213.md：v0.5候选2419题/60模板已离线构建；新协议48次复测待独立60尝试/2元授权，正式多模型亦未授权；冻结受真实协议门约束。','- 最新指令 docs/USER_FREEZE_DIRECTIVE_20261213.md：原48次复测已授权执行结束，31/48未通过原门，禁止重用余量；新Prompt12次确认需独立16尝试/1元授权；正式多模型未授权。v1.0冻结需新的真实确认通过。')
    ag.write_text(text,encoding='utf-8')
    print(json.dumps(dict(real_network_attempts=r['network_attempts'],original_protocol_gate=False,confirmation=confirmation_state,frozen=frozen,tests=tests['tests_run'],formal_calls=p['normal_calls'],formal_cost_estimate=p['estimated_total_cny']),ensure_ascii=False))

if __name__=='__main__':main()
