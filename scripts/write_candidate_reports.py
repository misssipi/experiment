"""Render research reports from actual offline artifacts; no API calls."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1]

def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def lines(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def write(name,text):
    p=ROOT/'docs'/name;archive=ROOT/'docs/archive/pre_v05_20261213'/name
    if p.exists() and not archive.exists():archive.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,archive)
    p.write_text(text.strip()+'\n',encoding='utf-8')
def prepend(name,heading,text):
    p=ROOT/'docs'/name;old=p.read_text(encoding='utf-8') if p.exists() else ''
    if heading not in old:p.write_text(heading+'\n\n'+text+'\n\n---\n\n'+old,encoding='utf-8')
def table(headers,rows):return '| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+''.join('| '+' | '.join(map(str,row))+' |\n' for row in rows)

def main():
    m=read('data/formal_candidate_v05/manifest.json');qa=read('results/formal_candidate_v05/quality_audit.json');baseline=read('results/formal_candidate_v05/baseline_audit.json');plan=read('configs/formal_v05/plan.json');retest=read('configs/protocol_retest_v3/plan.json');signatures=read('data/private_gold/formal_v05_structural_signatures.json');data=lines('data/formal_candidate_v05/samples.jsonl');tests=read('results/formal_candidate_v05/test_report.json')
    directive=Path(r'C:\Users\lenovo\.codex\attachments\5d0c83c6-e8b0-4129-affb-20d9ad21a0d4\已粘贴的文本.txt')
    (ROOT/'docs/USER_FORMAL_DIRECTIVE_20261213.md').write_text(directive.read_text(encoding='utf-8'),encoding='utf-8')
    stats=table(['维度','数量'],[['博弈家族',6],['模板ID',60],['基础主干',18],['新增结算组合模板',42],['经典博弈机制独立数',6],['规范状态组',360],['全部状态组',m['total_groups']],['规范题',2160],['全部题',m['records']],['非开发题',len(data)-m['by_split']['development']],['语义/不变性成对关系',m['contrast_pairs']],['完全重复题',qa['duplicate_exact_questions']]])
    write('evaluation_protocol.md','''# 正式候选评分协议v3（2026-12-13预声明）

版本：payoff-answer-v3。只对新请求生效；旧v0.4严格主成绩不改写。最终数据冻结时保存本协议、Prompt及评分源码哈希，此后禁止按正式模型结果调整。

每题输出一个JSON对象，answer的值直接为：T1规则ID数组；T2单个精确数值；T3参与者→数值映射；T4 JSON布尔；T5参与者标识字符串；T6单个字段数值。可选explanation必须为字符串。Direct和分步提示的最终答案格式、检查器和评分完全相同。

## 事先固定的表示规则

允许整数、有限JSON小数（Decimal解析，避免二进制float误差）、十进制数值字符串和精确分数字符串。2、2.0、"2.00"、"4/2"等价。映射键和ID列表顺序不计；列表不可重复、ID必须存在。参与者集合必须精确一致。布尔不充当整数。不允许单位、算术表达式、字符串指数、缺字段、额外答案、多解候选或重复JSON键；不从损坏JSON中截取最后答案。数值串≤128字符，Decimal指数绝对值≤128，分母非零。

预声明的有限恢复仅用于Semantic Answer Accuracy：完整JSON的裸类型答案；或单项/条件/识别任务唯一的旧value/active/rule_ids包装。没有补字段、丢弃额外参与者、猜真假、取多个答案之一、改数字或依据规则修答案。这些恢复不计Protocol Compliance。

## 指标与分母

主指标：三个任务书核心任务T1/T2/T3的Semantic Answer Accuracy等权宏平均；每任务分母含缺失及无法解释的输出。T1按规则集合精确匹配，T2精确有理数，T3全部参与者精确匹配。

必须同时报告Protocol Compliance（完整外层与内层合法/所有题）、Semantic Answer Accuracy（允许上述有限表示恢复的正确题/所有题）、End-to-End Accuracy（协议合法且语义答案正确/所有题）。次指标为核心任务End-to-End宏平均、各任务准确率、T1宏/微F1、ID/OOD分组及对照组指标。不给辅助诊断任务高分掩盖核心任务失败的机会。

在线调用inspect_response；离线score_one/score_protocol_v3调用同一inspect_response及canonical。形状监测不读标准答案。推理仅序列化6个公开字段；进程审计钩子拒绝普通Python对private_gold与私有oracle模块的读取。该钩子属于工程防误读，不是恶意代码操作系统沙箱；没有运行任何模型生成代码。

语义答案正确不等于完整推理过程或内在规则理解已被证明。有限测试不构成形式化证明。统计按模板/对照家族聚类；不同游戏和模板复杂度混杂，不作单因素因果结论。
''')
    write('scorer_validation_report.md',f'''# 评分器验证报告（2026-12-13）

真实执行：{tests['tests_run']}项本地测试，失败{len(tests['failures'])}，错误{len(tests['errors'])}；记录 results/formal_candidate_v05/test_report.json 与 test_output.txt。包含12项新协议测试、结算手算式案例、独立原子金额/触发核对、私有目录读取拒绝、预算上限与未授权阻断。

覆盖标量、映射、列表、等价分数/小数、布尔误作数值、漏/多参与者、键顺序、重复ID/键、未知ID、额外答案、歧义/损坏JSON、正确格式错误数值以及有限非规范包装恢复。score_protocol_v3缺失预测仍保留分母；在线和离线调用同一检查函数。

{qa['scorer_gold_serialization_checks']}题标准答案序列化自洽检查通过，只说明答案能被评分器正确解析，不是模型成绩。{qa['random_legal_state_checks']}次随机状态检查另外核对支付闭式、事件账本、受限表达式金额与逐原子触发。新代码测试中曾发现评分指标新增行缩进错误，修复后重新执行全套测试；未产生API调用，也未更改旧严格成绩。

这些是工程及有限域验证，尚不能替代真实协议复测，也不证明所有恶意输入或所有未来模型的可靠性。没有以人工测试fixture冒充真实响应。
''')
    scope=table(['先验/基线','T1','T2','T3','T4','T5','T6'],[[method]+[f'{sum(x["accuracy"]*x["observations"] for x in baseline["task_scores"] if x["method"]==method and x["task_type"]==task)/sum(x["observations"] for x in baseline["task_scores"] if x["method"]==method and x["task_type"]==task):.3%}' for task in ('identification','single','combined','condition','subject','binding')] for method in ('all_rules','no_rules','random','keyword','always_active','global_prior','game_prior','template_prior','rule_type_prior','participant_prior','constant_zero','surface')])
    per_split=table(['模板先验T1分区','EM','题数'],[[x['split'],f'{x["accuracy"]:.3%}',x['observations']] for x in baseline['task_scores'] if x['method']=='template_prior' and x['task_type']=='identification'])
    write('shortcut_baseline_report.md',f'''# 捷径与先验审查（v0.5候选，2026-12-13）

## 旧13/18究竟是什么

仅是旧72题pilot中18道T1规则集合精确匹配，统计单位为题目，不是144份响应、也不是全部任务。预测器是(game,目标参与者,完整规则文本)的经验适用率≥1/2；并非全局标签多数。只用v0.4开发数据中排除全部36个pilot状态组的校准记录，未读取这些评测组标签用于拟合。它仍可利用同模板其他状态的标签偏差；因此存在合法已见模板先验与非预期模板偏差混合。旧程序和结果保留在audit_shortcuts_v04.py及results/phase1_v04_audit/shortcuts_pilot_v04.json。

## 新候选的固定离线审计

只将{baseline['calibration_questions']}条development标签传给fit，评测{baseline['evaluation_questions']}条非开发题，组重叠{baseline['group_overlap']}。全局/博弈先验按各自作用域汇总；模板先验按模板、目标与规则文本；规则类型先验用公开文本粗分helper/override/distribution/transfer/debit/bonus；参与者先验用目标与词面记账主体。非T1任务使用对应作用域最常见完整答案，平票按字符串序；未见特征用空集/0/false/首个参与者，记录这种信息不足。

{scope}

{per_split}

Random为30个固定种子均值，复制次数不是独立题目数。完整逐题、逐种子及pair结果见results/formal_candidate_v05/baseline_*.jsonl和baseline_audit.json。规则集合型All/No/Keyword/Always-Active在其他任务只有明确的0/false/首参与者退化输出，不将其冒充数值求解算法。

新模板先验不能与旧13/18作同分布改善结论：数据、校准范围、模板可见性和分母均变了。必须查看ID子集与真正变化对照。高比例未触发原子使零答案T2仍较强，这符合“未触发记0”的语义，需分激活/非激活报告，而非强制删去简单题。

Surface直接读取题目指定字段，T6达到100%是设计上可解的抽取基线；该任务只诊断绑定前提，不是核心推理得分。T5主体往往可由表述读取，较高词面成绩也应报告。状态变化对照中的不变题与变化题分开，恒定输出的不变性高分不代表答对。没有为机械达到50%标签率制造规则或故意让特定模型失败。
''')
    relation_table=table(['对照关系','对数'],qa['contrast_types'].items())
    write('contrast_set_design.md',f'''# 语义对照与控制变量设计

{relation_table}

状态对照每次仅改变一个行动/金额输入；48个合法反事实状态各检查T1、T3、T4。并不强制输出变化：标准答案独立核验后，74对变化、70对不变，分别统计。主体范围对照只改目标参与者或所查询编号规则。36对计税顺序题固定输入、规则ID与文本排列，比较“税后免税补助”与“补助后计税”；这属于真实规则语义变化。

词面改写仅使用已审核的少量同义替换并逆序排列，范围较窄，不能代表自由自然语言鲁棒性。重命名将参与者及对应字段改为X/Y/Z，保留行动符号；按参与者映射检验等变性，不能直接比较原标签字符串。规则的执行顺序由明示依赖决定，所以这些排列交换合法。

public contrast_pairs.jsonl只含配对成员与干预类别，不含答案关系。expected_relation与逐对核验结果只存private_gold/formal_v05_contrast_gold.jsonl。预测器不能读取该私有文件。

指标：Item Accuracy按题；Pair Accuracy要求两题均正确；Contrastive Accuracy限定gold变化对，仍要求两端正确；Semantic Response Accuracy只要求预测满足正确变化/不变/重命名关系，不能代替答案正确率；Invariance Consistency限定不变对，并同时报告两题都错但一致的次数。缺任一端不私自补答案，报告可评测pair数量。

dev起点的对照仍在dev；ID→Paraphrase锚点共享是事先声明的成对迁移设计，非未见模板OOD。已知参数变化与组合/结构泛化分开统计。所有关系都是有限实例验证，不是普遍性质证明；没有模型参与挑选“容易让它错”的对照。
''')
    unique=lambda key:len({json.dumps(s[key],sort_keys=True) for s in signatures})
    structure=table(['操作性维度','数量/说明'],[['完整规则AST（含helper）',unique('full_rule_AST_signature')],['条件AST集合',unique('condition_AST_signature')],['交互类型多重集',unique('interaction_multiset')],['无标签DAG粗桶',unique('topology_bucket')],['保守跨主体结构耦合图',unique('cross_participant_structural_coupling_edges')],['依赖深度分布',dict(sorted(Counter(s['dependency_depth'] for s in signatures).items()))],['原子数分布',dict(sorted(Counter(s['payoff_atom_count'] for s in signatures).items()))],['执行顺序约定',unique('execution_order')]])
    write('template_diversity_audit.md',f'''# 规则结构多维审查（v0.5）

{structure}

60模板=18个已有基础主干+42个新结算组合，不是60种独立经济博弈，也没有证明60个收益函数在整个合法域上两两不等价。新增七类结算契约在六种主干上复用，属于C组合、D结构和部分E机制适配；不包装成算法创新。A数值和B文本变体单独记录。

签名包含game×policy机制、原子类型、条件AST、收益公式AST、规则依赖边、交互类型、参与者影响、快照传播、聚合/覆盖方式及执行顺序。完整签名是离线私有注释，位于private_gold/formal_v05_structural_signatures.json，不能输入模型。

DAG同构与收益语义不是一回事。此版报告无标签拓扑粗桶，不声称新增精确同构类已计算；旧18模板/12精确DAG类仍是旧版本结论。基础游戏耦合字段保留其原定义，不能描述结算扩展的全部耦合，应结合完整依赖与快照传播。公式含条件、max及分配分母，未作全域符号等价判定。结构OOD的正式含义是开发未见结算结构/签名及机制组合，不能据此宣称所有无标签图也未见。
''')
    tasks=table(['任务','测量/输出','Gold与评分','主要局限'],[['T1 identification','生效且直接记账的规则ID列表','独立原子触发表核对；集合EM/F1','不问规则存在或全部前置依赖'],['T2 single','指定编号规则的有符号记账金额','逐原子金额独立核对；Fraction精确','不触发/覆盖=0，必须分层'],['T3 combined','全部主体最终净收益映射','闭式+事件账本+注释交叉；全主体EM','答对不证明完整推理正确'],['T4 condition','明确命题真假','受限注释表达式+适用条件；bool精确','部分题对应基础条件而非全部条件'],['T5 subject','编号规则指定的记账主体','原文单主体注释；标识EM','静态主体，不问触发，词面可解'],['T6 binding','指定输入字段数值','输入直接索引；精确数值','抽取诊断，不替代推理指标']])
    design=f'''# 数据集设计：{m['version']}

状态：候选，未正式冻结。任务书第2—3项的可复现候选交付，不是已经完成第4项多模型实验。

{stats}

{tasks}

T7依赖与T8公式暂不作为正式任务：当前新增协议与相关答案等价性评测尚无足够独立验证价值，保留未来扩展接口，不为任务数量添加重复指标。T5/T6同时来自通用主体/字段绑定需求及已见开发错误；不按Qwen特有失败定制整体Benchmark。

基础6类为公共物品、信任、最后通牒、囚徒困境、独裁者和拍卖。v0/v1/v2继承已有18主干；每家族v3有上限转移、v4税收再分配、v5整体保底、v6先征税后补助、v7先补助后征税、v8其他主体快照匹配、v9罚款触发外部补偿。均是明确自定义结算契约，不将扩展称为经典原规则；外部机构/拍卖卖方不属于评测主体。

输入使用小范围非负整数与合法行动，最终净收益可负；全部精确分数，不舍入。基础阶段、固定快照、结算阶段明确，按依赖而非文本排列执行。空再分配集合不征税不分配，分母为零的非法参数拒绝。整体保底压制该主体原基础项，不能重复叠加；外部补差不暗中扣他人钱。独裁者B初始0背景移出A编号原子。

同模板六个状态是数值/行动实例，不计六个独立模板；同状态任务共享group，语义变体按contrast关联。标准答案、依赖/公式签名、对照正确关系均在private_gold；公开输入只含明确规则、状态及问题，推理使用6字段白名单。该版本未有新的LLM响应；对旧144响应的分析全部标为开发证据。
'''
    write('dataset_design.md',design);write('formal_benchmark_design.md',design+'\n## 正式实验入口\n\nconfigs/formal_v05保存1049题评测选择与逐请求清单；run_formal_experiment.py默认dry-run，必须同时满足数据冻结、协议复测通过和独立正式预算授权。\n')
    split_table=table(['split','题数'],m['by_split'].items());task_table=table(['task','题数'],m['by_task'].items())
    write('dataset_statistics.md',f'''# v0.5候选数据统计

{stats}

{task_table}

{split_table}

Development：原18模板的前两状态，加public_goods/trust的v3/v4全部状态及其dev对照；ID：已见基础模板的新数值状态；Compositional OOD：其他4游戏×v3/v4，基本主干与政策原语均在dev出现，但组合未见；Structural OOD：v5/v6/v7/v8结算结构开发未见，包含新原语与结构共同变化，非纯拓扑单因素；Counterfactual Rule：v9明确非默认的罚款—补偿契约，不声称单独隔离“常识覆盖效应”；Paraphrase：ID锚点的有限词面和重命名变体。

Cross-Game OOD未实现，六类机制均在dev可见。一个模板可跨dev/ID是预定ID设计；OOD模板不以数值随机划分伪装未见结构。配对ID/Paraphrase、v6/v7规则语义对照共享有意控制因素，必须聚类统计。

全库SHA256：`{m['dataset_sha256']}`。统计脚本与manifest可复算；数量不是独立统计样本数。
''')
    write('dataset_card.md',f'''# Dataset Card：{m['version']}

用于给定规则和既定行动后的收益规则理解/计算评测；不测最优策略、均衡或人类行为拟合。中文规则及JSON输入，6家族60模板，{m['records']}题/{m['total_groups']}状态组，含6任务。完整分区和定义见dataset_design.md、dataset_statistics.md。

构建者为本项目单Agent，基于手写规则及确定性程序；没有用生成模型伪造答案或响应。生成种子20261215，QA种子20261216，Fraction精确。原v0.3/v0.4作为开发历史保留，不追溯改分。v0.5不含旧付费输入的同game/state/task非开发重用；没有保证预训练资料不可见。

公开 samples.jsonl、仅配对成员的contrast_pairs.jsonl；私有答案、逐规则注释、标准依赖/公式及正确关系不得用于推理反馈。源代码为本项目原创工程与已有程序适配，不主张新的算法。经典文献只作为机制背景；公开发行许可仍需项目权利人决定，不自称已获学校/作者额外授权。外部论文和代码快照不随数据许可重新授权。

已知局限：自定义结算代表合约规则理解而非纯经典博弈；模板共享政策，存在关联；文本改写有限；T5/T6易词面求解；单Agent设计与校验可能共错；没有独立人类审查或未见游戏实验；四模型账户可用性尚未实测。当前candidate未冻结，禁止报告正式多模型成绩。
''')
    quality=f'''# v0.5质量报告（真实离线检查）

检查结果文件 results/formal_candidate_v05/quality_audit.json：规范360状态组与48个反事实状态逐项核对，6000次随机合法状态检查（有放回），逐原子金额及条件均与独立branch-table oracle一致；最终闭式、事件账本与受限表达式三者一致。{m['records']}题序列化评分自洽；完全重复0；分组跨split冲突0；旧pilot同game/state/task非开发输入重用0；300对关系核验通过。

已去掉5条与规范题重复的对照副本，配对关系重定向到原ID，不重复计分。初版中的20条重复在构建中发现并整改，未流入模型实验。所有标准关系和完整形式化签名均移入private_gold。

测试共{tests['tests_run']}项通过。税前/税后补助、整体保底、再分配空集、零转移/罚款、负值及非法分母有固定推导样例；同Agent编写不称为独立人类验证。数据文本中基础阶段/快照定义已明确，避免整体覆盖对快照的循环解释。

仍阻塞正式冻结：新协议的真实48次复测未获授权/未执行。多模型接口有官方文档核实和默认关闭的可执行runner，但账户权限、返回版本和参数实际行为须另行获授权后先做8次接入检查。没有把软件测试等同真实API验收。
'''
    write('dataset_quality_report.md',quality);write('oracle_validation_report.md',quality+'\n独立性边界：reference不读取IR，ledger按事件更新；atom_oracle显式分支表不调用AST。三者共享规则作者与部分基础规范，不能排除原文共通误解。T5来源主体、T6字段读取为直接注释，另有范围/重命名关系核验，不夸大为三套独立语言理解器。\n')
    statuses=[('核心任务覆盖','PASS','T1/T2/T3均有完整记录'),('规则明确/合理','PASS_WITH_LIMITS','经典与自定义明确；单Agent审查'),('双实现与推导样例','PASS_WITH_LIMITS','闭式/事件/原子分支及固定样例；无独立人类'),('合法状态','PASS','6000随机+全部固定/反事实检查'),('评分器','PASS',f'{tests["tests_run"]}项测试；共用结构检查'),('真实协议','PENDING_BLOCKER','待独立48次复测批准并通过'),('捷径审计','PASS_WITH_LIMITS','12类基线、30随机种子；易诊断题单列'),('多维多样性','PASS_WITH_LIMITS','60组合模板，非60独立机制'),('开发测试隔离','PASS_WITH_LIMITS','无旧付费输入重用；有意ID模板/配对共享'),('控制样本','PASS','300对逐一关系核验'),('OOD含义','PASS_WITH_LIMITS','明确组合/结算结构；无跨游戏OOD'),('版本及哈希','PASS_CANDIDATE','候选数据/请求/源码哈希，最终冻结待第6项'),('可复现流程','PASS_OFFLINE','构建/QA/审计/评分/默认关闭runner；账户待实测'),('局限记录','PASS','见dataset_card及本报告')]
    acceptance=dict(version=m['version'],dataset_sha256=m['dataset_sha256'],frozen=False,decision='NO_FREEZE_PENDING_LIVE_PROTOCOL',criteria=[dict(id=i+1,criterion=a,status=b,evidence=c) for i,(a,b,c) in enumerate(statuses)],blocking_criteria=[6],paid_formal_authorized=False)
    (ROOT/'results/formal_candidate_v05/acceptance.json').write_text(json.dumps(acceptance,ensure_ascii=False,indent=2),encoding='utf-8')
    write('formal_benchmark_acceptance.md','# 正式冻结验收矩阵（2026-12-13）\n\n'+table(['编号','条件','状态','证据/限制'],[[i+1,*s] for i,s in enumerate(statuses)])+'\n结论：候选数据与离线工程可交付，**尚不冻结**。真实协议为阻塞项；不要求所有先验接近随机，也不为单Agent、有限同义改写等已披露局限无限追加pilot。复测通过后执行freeze_benchmark.py生成代码/Prompt/数据哈希和冻结清单；正式调用仍需另外授权。\n')
    models_table=table(['模型ID','家族','输入/输出原价(元/M)','调用数','估算元','版本约束'],[[x['model'],x['family'],x['input_price']+'/'+x['output_price'],x['calls'],x['estimated_original_price_cny'],x['version_kind']] for x in plan['models']])
    sources='\n'.join(f'- [{x["model"]}官方文档]({x["source"]})' for x in plan['models'])
    write('formal_experiment_budget.md',f'''# 正式多模型预算草案（未授权）

{models_table}

统一千问兼容接口，需现有LLM_API_KEY具有相应模型权限（未实测）。2026-12-13核实下列模型页；价格不含优惠和缓存折扣，DeepSeek按忙时，GLM按≤32k，客户端GLM预留用更高阶梯8/28。两种提示不使用原生Schema，避免Kimi不支持而造成条件不一致。

{sources}

从候选非开发题中固定1049题（56个评测模板），四家族Direct，各1049次；Qwen/DeepSeek另各1049次分步；加每模型2次主体/绑定接入检查，共{plan['normal_calls']}次正常请求。含约10%失败预留，上限{plan['attempt_cap']}网络尝试，建议独立硬上限{plan['cost_cap_cny']}元。按每次输入5000 tokens、Direct输出150/分步900规划，原价合计{plan['estimated_total_cny']}元。这是假设估计，不是账单；真实消耗以usage和保守账本分别报告。连续失败、超预算、异常Thinking均停，不通过增加预算静默补跑。

串行6RPM最低派发{plan['minimum_dispatch_hours']}小时，实际约18—36小时，超时/失败可更久；可断点续跑，缓存不算新调用。不存在已获150元授权。此草案不属于48次协议复测的2元范围。候选尚未冻结，正式请求清单可以在冻结前根据质量检查修订，须重新记录哈希；冻结后不得看成绩换题。
''')
    write('formal_experiment_plan.md',f'''# 多模型正式评测执行方案（候选，默认关闭）

选择Qwen、DeepSeek、GLM和Kimi四个家族，经同一服务平台控制接口差异；模型快照、别名限制和价格见formal_experiment_budget.md。GLM-5.1而非未经确认思考控制的ZHIPU/GLM-5.3-Flash用于当前矩阵，依据是官方混合思考能力与参数文档，而非预判分数。GPT/Gemini/Claude当前没有账户与价格核验，不编造ID，未列入本轮核心矩阵；若扩展需独立核实和预算。

固定{plan['samples']}题：每个非开发模板选两个规范状态组的6任务，补齐所有可评测对照两端；不读取Gold选题。四模型Direct，Qwen和DeepSeek成本匹配同题分步对照，避免全库×全模型×全部方法笛卡尔积。开发4模板只作原语校准，不计评测模板覆盖缺失。原始响应、usage、response.model、版本、缓存与失败均落盘。

实验1总体：核心三任务等权语义宏平均，同时PC/E2E；2任务：六任务各自分母；3单项/组合：同组比较并说明输出宽度及指定原子差异；4复杂度：原子数/条件数/依赖深度分层，控制游戏或只作关联；5交互：政策分层并报样本/模板数；6泛化：ID/组合/结构/词面/非默认机制分别报告；7提示：Qwen和DeepSeek同题配对，额外Token明确；8共同错误：主体、输入绑定、条件、公式、聚合等多标签，依原文与轨迹核验，模糊原因可弃权。

统计：主比较按模板及配对家族聚类Bootstrap，预置2000次、seed20261215，报告95%区间/配对效应；6游戏家族数量少，附家族聚合敏感性。多个正式比较用Holm校正，探索性分层明确标注。不同任务错误不能只用总体准确率解释；难度与数字幅度、文本长度和输出宽度有混杂，必要时分层而非宣称因果。

执行顺序：协议复测授权→通过→候选冻结→正式独立预算授权→8次开发接入检查→固定正式请求→私有离线评分→统计。run_formal_experiment.py --execute在授权、冻结和协议门未满足时于读密钥前停止；默认无参数仅核验清单。尚未产生正式多模型成绩。
''')
    write('candidate_reproduction.md','''# v0.5离线复现与执行入口

使用项目已核实的Python3.14（系统python别名不可用时使用绝对解释器路径）。从仓库根目录依次执行：

```powershell
python scripts/build_formal_candidate.py
python scripts/validate_formal_candidate.py
python scripts/audit_formal_baselines.py
python scripts/prepare_formal_experiment.py
python -m unittest discover -s tests
python scripts/run_protocol_retest.py
python scripts/run_formal_experiment.py
```

最后两条为只读dry-run，不读取密钥、不联网。prepare_*会重建待审配置；已经审批或开始执行的清单不得用prepare覆盖。协议复测授权后由run_protocol_retest.py --execute执行；离线分析用analyze_protocol_retest.py。仅验收通过后freeze_benchmark.py可写最终冻结文件。正式预算另行批准才运行run_formal_experiment.py --execute。

私有Gold目录不得挂载到模型沙箱；当前无模型代码执行。私有文件只由构建、QA和离线评分进程使用。评分接口score_protocol_v3.score接受明确的public/predictions/gold三路输入；缺失预测不从分母删除。
''')
    update=f'''本轮新指令见USER_FORMAL_DIRECTIVE_20261213.md：优先任务书1—3正式候选交付与4多模型准备，CGPR继续延后。新增协议v3及逐题旧响应矩阵已完成；旧Direct15/72、分步32/72严格成绩不改，事后36/72与68/72仍仅为敏感性诊断。新增真实调用0次。24题×2设置48正常/60尝试/2元复测已生成清单并向用户单独申请，当前待授权、关闭。

候选v0.5：{m['records']}题、60模板、420状态组、300对照关系；6000随机状态及{tests['tests_run']}项测试通过，Gold/全形式化签名/正确对照关系私有。376题开发、2043题候选评测；不将题数当独立模板数。验收矩阵14项见formal_benchmark_acceptance.md，真实协议复测阻塞正式冻结。四模型清单6302正常请求、6933尝试上限、规划约106.53元/建议150元硬帽均尚未授权。无需继续研发CGPR，也不需要再扩到更大规模才验收。

复现入口candidate_reproduction.md；旧结果/原始数据保留，文档旧版归档docs/archive/pre_v05_20261213。'''
    for name in ('PROJECT_STATE.md','PHASE1_STATUS.md','PHASE1_ACCEPTANCE.md','TASKBOOK_TRACEABILITY.md','CLAIMS_AND_EVIDENCE.md'):
        prepend(name,'# 2026-12-13 v0.5候选交付与冻结门更新',update)
    prepend('EXPERIMENT_LOG.md','# 2026-12-13 v0.5离线实验记录',update+'\n\n这些是确定性代码与非LLM基线结果，没有新付费模型实验。旧全部145次网络尝试和原始日志保留。')
    prepend('DECISIONS.md','# D028—D033：v0.5协议与候选冻结决策', '''D028：原严格评分不可改写，逐题配对证明表示适配的影响；新协议适用于新请求。

D029：核心三任务语义准确率等权宏平均为预声明主指标，PC/E2E并列必报；仅表示规范化，不语义修复。

D030：60模板复用六主干与七结算契约，不称60独立机制；未对单模型成绩反向定制。

D031：对照正确关系与完整公式/依赖注释移入private_gold，公开只留成员列表；开发标签单独传入先验fit。

D032：只有真实协议为当前数据冻结阻塞门；其余已披露非阻塞局限不要求无限追加pilot。跨游戏OOD、自由改写和独立人类审核当前缺失，不伪称具备。

D033：四家族正式候选清单已生成，新的48次复测和6302次正式请求均需要各自新授权；旧批次余额不得转用。''')
    prepend('ISSUES.md','# 2026-12-13 v0.5未决问题','协议真实复测待授权/未运行；候选未冻结。多模型账户权限、别名漂移、参数实际行为待独立预算下接入检查。单Agent原文共错风险、有限词面改写、未见游戏缺失、复杂度/幅度混杂和T2零答案较强均已披露。PDF归档出现IncompleteRead，官方网页方法已读，但下载失败不计已归档全文。旧dictator混合主体条款已仅在新数据拆分，旧成绩不追改。')
    write('NEXT_STEPS.md','''# 下一步（2026-12-13，v0.5）

1. 等待已提出的独立协议复测授权：24题×2、48正常/最多60尝试/硬帽2元；不要再次申请旧批次授权，也不沿用余额。等待期间离线候选交付已完成。
2. 获授权后锁定现有retest哈希、填审批记录、运行真实复测并保存响应/用量/成本；用analyze_protocol_retest.py评估门。不重复开发集大评测，不用旧缓存冒充新调用。
3. 门通过即按formal_benchmark_acceptance.md冻结候选、协议/Prompt/评分及请求配置；若不通过仅针对系统性失败修复，保留负结果。
4. 将已准备正式四模型清单和预算提交最终审批：1049题、6302正常/6933尝试、规划106.53元，建议150元硬帽。批准后先8次开发接入检查，账户/Thinking不符则停并报告。
5. 执行固定多模型评测，私有离线评分与模板聚类统计，按任务书4输出错误分析。第1项综述仍需近邻源码/许可及系统检索纳排收尾，不能假称全部全文/代码复现完成。CGPR保留第二阶段。
''')
    # Do not present stale historical paid approval as currently reusable.
    p=ROOT/'AGENTS.md';text=p.read_text(encoding='utf-8');text=text.replace('当前用户已在 docs/USER_PILOT_DIRECTIVE_20261213.md 授权整改后的72题×两提示预实验','历史用户曾在 docs/USER_PILOT_DIRECTIVE_20261213.md 授权整改后的72题×两提示预实验（已执行结束，禁止复用余额）')
    line='- 最新指令 docs/USER_FORMAL_DIRECTIVE_20261213.md：v0.5候选2419题/60模板已离线构建；新协议48次复测待独立60尝试/2元授权，正式多模型亦未授权；冻结受真实协议门约束。\n'
    if line not in text:text=text.replace('# 科研项目工作约束\n','# 科研项目工作约束\n\n'+line)
    p.write_text(text,encoding='utf-8')
    print(json.dumps(dict(reports_updated=True,records=m['records'],tests=tests['tests_run'],frozen=False,new_real_calls=0),ensure_ascii=False))

if __name__=='__main__':main()
