"""Render offline audit documents from measured artifacts; no inference."""
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/fewshot_feasibility_v1'
def read(n): return json.loads((OUT/n).read_text(encoding='utf8'))
def jl(n): return [json.loads(l) for l in (OUT/n).read_text(encoding='utf8').splitlines() if l.strip()]
def md(n, s): (OUT/n).write_text(s.strip()+'\n', encoding='utf8')

def main():
    m = read('offline_metrics.json'); iso = read('data_isolation_metrics.json'); tok = read('token_budget_measurements.json')
    bank = jl('fewshot_example_bank.jsonl'); conversion = jl('development_conversion_audit.jsonl')
    inv = read('source_inventory.json'); features = read('fewshot_rule_feature_schema.json')['extractor_audit_on_bank']
    matched = jl('retrieval_budget_matched.jsonl')
    common = '本轮仅离线数据/检索审计：模型生成0、付费API0、余额GET0、训练0、4B0。Tokenizer仅本地分词，无warmup或生成，已停止。M2未过原冻结门槛，固定M2及消融继续暂缓；64次记账控制仍未执行，等待独立人工复核与后续执行确认。'
    table = '| 博弈 | T1规则识别 | T2单项收益 | T3综合收益 |\n| --- | --- | --- | --- |\n'+'\n'.join('| '+g+' | '+' | '.join(str(m['game_task_counts'][g+'/'+t]) for t in ('identification', 'single', 'combined'))+' |' for g in ('public_goods', 'trust', 'ultimatum', 'prisoners_dilemma', 'dictator', 'auction'))
    md('fewshot_source_data_audit.md', f'''# Few-shot来源数据审计

{common}

本轮按用户明确许可读取当前Benchmark公开开发题、原模板/状态生成器、确定性参考程序、旧标准答案、参考账本与曝光登记。代码和输入SHA256见source_manifest.json；完整读取记录见exposure_receipt.json。未定位或读取新的独立封存最终集D。旧monolithic answers.jsonl实际加载2419条，继续按全部已曝光记账，不能因为只选开发题而改称其余答案未见。

| 来源 | 实际读取记录 | 非空事件账本 | 逐规则condition/expression/active/value | 现成自然语言推理字段 |
| --- | --- | --- | --- | --- |
| v1.0旧Gold | 2419 | 2419 | 0 | 0 |
| v0.4历史开发Gold | 432 | 432 | 0 | 0 |
| M2开发参考 | 230 | 230 | 230 | 0 |

旧v1.0的T1/T2/T3分别有444/372/415条记录；事件账本主要说明收益记账，不完整表达每条规则的真假、编号绑定、helper排除、覆盖关系和单项范围。其余condition/subject/binding任务虽也带事件账本，并非已有对应任务的完整解释。没有将这些账本等同完整自然语言推理。source_inventory.json列出真实字段，M2参考无task_type，未凭空补统计。

可行转换路径：原规则文本一一匹配手工注释→受限AST按原顺序求值→保存实际变量绑定、condition、active及value→用固定中文句式表述→按任务范围取依赖闭包与有符号合计。闭式公式、事件账本和注释计算三路核对最终收益；逐规则值与条件由受限求值器重算。三路实现共享部分定义/生成器，不称独立语义证明。

对376条公开开发题中的全部190条核心任务尝试重建参考，190条都通过当前文本匹配、求值及旧答案一致检查（development_conversion_audit.jsonl）。仅108条符合B/C模板隔离和canonical基本题准入政策，正式导入开发示例库。82条可重建但未入库，不能把排除理由写成错误参考。其他旧正式/改名/最终集未进行本轮逐条自然语言可转换性验收。

在这190条中未发现“旧答案正确但当前转换不能重建”的具体实例；这不证明所有2419条都可可靠转换。只有答案或聚合账本、文本不能唯一对应注释、跨版本规则语义不一致、缺少中间量/触发信息、答案一致但逐项推理不一致时，均应拒绝，而不能倒推编造中间步骤。本轮108条候选拒绝0；故障注入能拒绝篡改答案、金额、条件、主体、出处及推理。

不需要先生成180条才能审计检索。若未来希望六博弈各30条、T1/T2/T3各10条，可仅在B既有模板上对最后四博弈各新增6个合法开发状态组，产生72条补充，108→180；这只是数量均衡，不增加结构种类。推荐覆盖零额、条件边界、平局及正负收益后再定状态，保留seed与三路验证。若需要税前税后顺序、接收者再分配及条件传播，必须设计额外开发模板，不能从旧正式/封存D取模板迎合方法。本轮只生成C的12个新状态组，未补造72条B。
''')
    md('fewshot_example_bank_design.md', f'''# Few-shot示例库设计与实际构建

{common}

交付fewshot_example_bank.jsonl共108条，36状态组、14个模板ID。T1/T2/T3各36条。此为机器验证通过、待人工审查的开发示例库，尚未发布为已独立语义验收的最终库。

{table}

每条保留example_id、game_type、task_type、source_template_id、source_state_group_id、question、concise_reasoning、answer、rule_features、skill_tags、verification、provenance。question使用包含规则、参与者、状态、约束、问句及answer_format的完整公开对象，避免单独问句缺失上下文。额外public_rule_features保存公开抽取证据及字符偏移；与离线注释标签区分。

T1只展开目标主体相关直接项及其上游中间量，保留未触发原因与零额有效项；其他主体和helper不进入答案。T2只展开指定项及上游；不把该主体最终收益替代单项。T3展开中间量、条件及生效直接项，按主体列出有符号合计，helper不再计入。所有中文句子由可复现模板构造，公式、实际绑定和金额均来自参考求值，不添加模型式猜测。表达仍含变量名/公式，适合作为简洁的技术型中文推理；不是自由自然语言释义已经验证的声明。

同一记录由src/fewshot_retrieval.present输出Answer-only或Reasoning，问题与答案完全相同，只增加concise_reasoning；离线claims、标签及provenance不进入呈现。P1/P2使用同一示例ID及顺序，目标仍为原Direct + Thinking，不强制目标输出示例里的推理字段。

准入：开发来源、模板分区、原文唯一匹配、精确计算、旧答案匹配、任务范围和重渲染检查全部通过；任一步失败进入rejected_examples.jsonl并排除。verification.status=PASS_DETERMINISTIC表示确定性检查，human_review=PENDING明确保留。T3中被广义标签标为composition_dependency不代表已展示全部C1—C8机制。
''')
    stats = '\n'.join(f'| {k} | {v["tp"]} | {v["fp"]} | {v["fn"]} | {v["precision"]:.3f} | {v["recall"]:.3f} |' for k,v in features.items())
    md('fewshot_example_verification_report.md', f'''# 示例验证与覆盖报告

108/108条候选通过；拒绝0。全部核心开发题190/190参考可重建。自动求值通过不等于独立人工语义复核或形式化证明。原始参考没有现成自然语言推理，本轮中文由受限求值记录转换。

检查包括JSONL解析和必需字段、公开题面一致、规则原文唯一匹配、闭式/事件账本/注释终值一致、旧标准答案一致、T1集合/T2指定项/T3主体映射、逐项绑定/条件/金额重算、中文重渲染。6项unittest覆盖全部108重算、篡改拒绝、隐藏元信息不影响查询、共同任务候选池与不同状态组、P1/P2顺序固定，以及预算配对重现和无合法对时拒绝。边界样本保留，不因未激活或零金额排除。

离线结构标签计数（按示例，可重叠）：{json.dumps(m['rule_feature_coverage'], ensure_ascii=False)}。

能力标签计数（正确示范需求，可重叠）：{json.dumps(m['skill_coverage'], ensure_ascii=False)}。

九项结构标签和七项能力标签覆盖已观察的语义、条件、主体、变量绑定、记账和组合方向，并加exact_arithmetic。A/B与C/D对应关系见fewshot_skill_tag_schema.json。E协议/截断、U证据不足不硬映射为内容能力。历史错误评阅是结果筛选子集，未用频数拟合失败概率。库中追加收益仅6条、综合36条；税与补助顺序、复杂再分配和多步条件传播缺少独立示范，不能声称所有C类均覆盖。

公开词法特征与离线结构存在性标签的审计：

| 标签 | TP | FP | FN | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
{stats}

这些是108条库内记录上的描述，重复状态/模板不是独立验证样本，也不是目标模型错误标签。条件/比例漏检与覆盖/追加误报真实保留；例如m*sent只有符号乘号时“比例”词表漏检，通用阶段条款出现“覆盖/相加”会误报。矩阵是相对于当前粗粒度注释操作定义，并非人类语义Gold；accounting默认覆盖所有任务更偏规范标签。当前抽取足够做低成本可行性候选，尚不足以证明可靠的关键机制识别，不能读取目标Gold补齐它。

实际GGUF分词：单示例Answer-only 262—715，中位479.5 Token；Reasoning 310—1366，中位664。字符长度与Token分开保存。原始36目标三检索两形式输入估计1080—3420 Token，加8192输出帽均低于16384；这是明确ChatML拼接计数，尚不是Ollama实测prompt_eval_count。历史M2提示158 Token校准一致。tokenizer_receipt.json记录仅/health与/tokenize及进程停止；无生成端点、无warmup。

1815项既有配置、冻结路径及M2/Thinking证据前后hash一致；冻结清单含7项旧私有路径，本轮按明确读取许可核验，未打开新独立D。源码、原Benchmark、评分器和历史响应没有改写。
''')
    md('fewshot_data_isolation_audit.md', f'''# A/B/C/D隔离审计

| 分区 | 实际内容 | 本轮用途和边界 |
| --- | --- | --- |
| A 历史能力诊断 | 已有轻量/Thinking、M2开发响应及错误登记 | 研究动机；既有开发模板与2419条Gold曝光保留；未拟合能力失败概率 |
| B 示例库 | 108条，36组，14模板；v0/v2各六博弈，另public_goods/trust-v3 | 只取旧公开development canonical基本核心题；非最终测试来源 |
| C 新开发评价候选 | 36条，12新组，六博弈v1模板；每博弈每核心任务2题 | 原生成器状态2/3，按固定delta更改初始资源/奖池/矩阵值/估值，校验合法；新状态不是新模板 |
| D 最终独立测试 | 本轮未构建、未读取、未声称已存在可用集 | 后续独立模板、种子、语义审核及封存；禁止用于检索/权重选择 |

B/C模板ID交集0、组ID交集0、完整公开题面哈希交集0、排序规则原文+状态签名交集0。C在审计到的934行历史公开输入中规则状态签名重合0。该历史清单不是对所有未列入文件或外部训练语料的穷尽污染检查；原始响应未用于选题。详见data_isolation_metrics.json。

模板ID隔离只达到有限开发比较标准。将每条规则数字归一化、忽略编号和顺序后，以规则文本集合Jaccard检测近重复：30/36目标与库内最近题重叠至少0.5。public_goods-v1与v0为0.778，不能称语义族隔离。六游戏主干及大量文本共享；v1此前已经进入A和旧Gold曝光，C仅状态对本轮新，不能改称研究者未见或最终保留测试。

108条是隔离分区后的现有核心库存，不是源数据不可再扩展。若要求约180且均衡，四个库存12条的博弈各需18条，即6个新状态组；全库总缺72条/24组。只增加数字实例不会解决语义族近重复。为更严格隔离，应另设计开发模板族，按条件组合/覆盖/顺序/跨主体依赖的规范结构分组，再用公开文本和离线图结构同时排查，B/C整族分配。D由后续独立流程生成封存，禁止从旧已曝光正式Gold挑“难题”或为检索找权重。

36题是开发预实验候选，不是足够严格的最终独立评价。C的阈值附近与数值尺度覆盖有限，部分T2是较简单直接项，人工审查时需评估代表性；若替换问题/状态，应重新生成参考、检索和计划哈希，不能执行中变更。
''')
    md('fewshot_retrieval_design.md', f'''# 公开特征与检索机制可行性

F1/F2/F3均从B内同task_type候选中取两个不同状态组示例，不硬限制同博弈。每任务36条，均不读取目标Gold图、轨迹、答案、隐藏模板属性或错误标签。query经PUBLIC_KEYS投影，template/sample/split等字段不进入检索文本。任务类型是公开任务契约；F1种子20261222叠加公开题面hash，结果可复现。

F1为随机检索；F2为字符2/3-gram TF-IDF余弦，相邻gram保留中文和变量拼写，log TF，平滑IDF仅fit库B，L2归一化，未用C或D拟合词表。随机规则编号与数字归一化；正文使用规则、问句和状态字段名，状态值不进入文本相似度。F3固定0.5文本余弦+0.5公开结构标签集合Jaccard；空并集记0。相同分数按示例ID决定顺序。混合系数为审计前固定设计值，未按任何模型成绩选择。

示例离线rule_features来自模板注释，可用于离线覆盖；F3实际比较两侧public_rule_features，避免示例Oracle标签与目标嘈杂标签的不对称。提取器仅对规则原文跑正则、保存span，不从通用约束词触发，也不推断条件当前真假。它不构建Gold依赖图；本轮覆盖/追加标签精度很低，作为受限候选保留。轻量改进可检查明确否定/范围与符号乘除，再在新开发文本上人工标注评估；不能利用C答案修正特征。

原始Top-2同池同数量，但Token不等：P2示例块中位F1/F2/F3为1346/1039/1097，范围分别695—2553/622—1858/622—1858。原始选择只作机制直观展示，不能作为公平的正式模型比较。

补充预算配对版已经离线实现。按任务枚举同一库内所有不同状态组的示例对，固定参考预算为所有二例Token和的中位值：T1=1478，T2=1106，T3=1799。候选对须在预算±5%内（边界最多3 Token），F1从共同合法对集合随机取一对，F2/F3最大化对内平均相应分数，输出仍为两个示例。使用同一Reasoning呈现长度限制，正式比较固定同一示例形式，不能为每方法挑不同阈值。候选对长度用单例和估计筛选，再以实际GGUF分词核验所选拼接块；全部36×3结果通过。无合法对则明确弃权/停止准备，不放宽单个方法预算。

原始36题F2/F3不同集合6题；预算配对版为{tok['budget_matched']['F2_F3_set_differences']}/36，完整选择见retrieval_budget_matched.jsonl。预算筛选改变了候选空间，不能把两个差异计数直接比较为结构机制变强。都只证明示例选择差异，尚无相关性标签或准确率证据。12代表题同时提供原始与预算版对照。

F4仅设计：在共同候选池及预算门内，文本/结构项之外加入示例正确示范能力与目标公开需求的加权匹配，权重w为特定模型配置的诊断不确定性参数。目标需求只能从公开任务与规则文字提取，不能读取目标实际错误。A目前结果筛选标签不能直接估计失败概率；先用均匀权重/弃权作为设计占位，未来独立开发诊断按模板聚类并报告区间，随后冻结w。F4尚未实现/拟合，不进入108次形式预实验。现有TF-IDF/Jaccard组合属于成熟技术适配，未作新颖性实证或查重结论。
''')
    md('fewshot_pilot_experiment_plan.md', f'''# 下一阶段实验准备（未运行）

{common}

36题示例形式预实验：C六博弈×T1/T2/T3×2，12状态组；P0原Direct + Thinking，无示例；P1同题面+正确答案；P2同题面+简洁确定性推理+正确答案。36×3=108正常调用，无推理进程、无执行授权；pilot_plan.json enabled=false。两示例均来自B，固定原始F2 Top-2的ID/顺序，P1/P2完全一致。此阶段只比较形式，不能同时变更检索方法。Token较短的P1与较长P2是形式因素的一部分，必须报告实际输入Token/延迟，不能把额外计算全部归为推理质量。

建议主模型固定Qwen3-1.7B Q4_K_M，digest 8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7；原Direct system、原JSON Schema和冻结评分器；Thinking ON，temperature0.6/top_p0.95/top_k20/min_p0/seed20261216，CPU num_gpu0、num_thread8、num_ctx16384、num_predict8192，固定历史Ollama0.40.22及模板。P2展示正确推理不把基础配置改成Stepwise。仅变化示例块，目标答案仍按原协议。当前payload布局和ChatML预算已经可审阅，最终运行前需逐字封存具体payload及其哈希、确保实际模板token计数与本轮估计一致。

主要形式对比预先定为P2−P1 Core任务等权Macro，辅以P1−P0及P2−P0；T3、T1集合EM/规则P-R-F1、T2精确数值、协议/截断/资源成本单列。所有已响应但不可提取计错，不依据正确性补发。配对修复/退化和按状态组Bootstrap区间；仅12组/6模板和每游戏6题，视为开发可行性，不以显著性/小样本胜出声称泛化。顺序使用三行Latin平衡且预先封存。基础设施/模型digest/数据漂移停机；纯格式或错误答案保留。新增网络尝试和工程失败预算必须在后续执行确认中明确，当前108是正常调用计划，尚未批准重试。

96题后续检索实验暂只设计：每博弈16题，任务总量32/32/32；六博弈T1/T2/T3计数分别(6,5,5)、(5,6,5)、(5,5,6)循环两遍。可用每博弈5个完整核心状态组=90题，再每博弈另1个状态组按循环任务补1题=6，合计36组。该96须是后续另生成并封存的开发评价面板C2，不复用36形式预实验选方法的数据。规则模板需重新审查语义族近重复与B隔离，不能默认已有独立96题。B冻结，示例形式据36结果人工决定后冻结，F1/F2/F3共同候选对/二示例/预算门，三方法共288正常调用；如另加P0为384。F4待权重独立证据成立再单独计划，暂不加入。固定输入/输出帽和原评分，主要检索对比F3−F2，同时F2−F1，报告聚类区间和多重比较口径。先用新面板离线锁定预算可行性，不读取D选择α或w。

启动108的条件：完成本轮人工审查，接受108条不均衡库和C模板族共享局限，审查自然语言的简洁性/准确性与36题代表性，封存最终payload、顺序、评分/停止门及执行清单，并收到下一阶段明确执行确认。当前具备技术准备基础，尚不满足立即自动启动条件。64记账控制另受原独立人工复核门，不能挪用其额度。
''')
    md('fewshot_next_stage_decision.md', f'''# Few-shot离线阶段决策

{common}

1. **参考能否支撑构建？** 能支撑受限、可回溯的确定性中文转换；原数据没有现成完整自然语言推理。190条核心开发参考重建一致，不能据此验收全部2419条自然语言参考。
2. **实际多少？** 108条机器验证通过、36组、14模板，T1/T2/T3各36。人工语义审查仍PENDING；没有强行以数字变体凑180。
3. **标签是否覆盖错误方向？** 九类结构、七类能力覆盖主要A/B及部分组合、算术方向；追加收益只有6条，复杂顺序/再分配/条件传播覆盖不足。能力标签是正确示范，不是目标错误概率。
4. **公开特征可靠吗？** 可低成本提取带原文span的粗特征；比例召回0.545，覆盖精度0.250，追加精度0.143，尚不能称可靠关键机制识别。保留负证据。
5. **选择有差异吗？** 原始F2/F3有6/36集合不同；共同Token预算候选对版有{tok['budget_matched']['F2_F3_set_differences']}/36，都是离线选择差异，无模型收益证据。
6. **隔离够严格吗？** B/C题目、状态签名、状态组和模板ID交集0；30/36仍有规则近重复，C模板已用于历史A，不足以声称严格语义族或最终独立泛化。D本轮未构建未读取。
7. **可启动108吗？** 具备可审查的数据、参考、固定示例清单与分词预算基础；先完成用户指定人工审查、payload/顺序封存和后续明确执行确认。当前不启动；96题对照仅设计。

交付：本目录11项指定文件，附逐规则claims、实际分词、36检索结果、12案例、隔离近重复表、输入/曝光/保全清单和离线测试。复现顺序：scripts/audit_fewshot_feasibility.py → scripts/measure_fewshot_tokens.py（仅分词）→ scripts/write_fewshot_audit_reports.py；测试python -X utf8 -m unittest discover -s tests -p test_fewshot_offline.py -v，使用项目既有Python绝对路径。重跑审计会重新生成新目录产物，不覆盖原Benchmark/响应；若人工改动过新产物，请先归档版本。

下一步仅等待人工审查与执行确认，不运行模型、4B、训练、M2消融或64控制。未证明Few-shot有效，也没有新增方法创新结论。
''')
    # Keep raw cases and add matched choices for the same 12 targets.
    cases_text = (OUT/'fewshot_retrieval_case_studies.md').read_text(encoding='utf8').split('\n## 共同Token预算补充')[0]
    target_ids = {c['sample_id'] for c in jl('retrieval_cases.jsonl')}
    cases_text += '\n## 共同Token预算补充\n\n同任务候选对、相同二示例、任务固定Token预算±5%（拼接边界最多3 Token）。仅示例选择展示，无准确率含义。\n\n| 目标 | 方法 | Top-2示例ID（有序） | 实际示例块Token |\n| --- | --- | --- | --- |\n'
    for c in matched:
        if c['sample_id'] not in target_ids: continue
        for method, rows in c['selections'].items():
            cases_text += '| '+c['sample_id']+' | '+method+' | '+'<br>'.join(r['example_id'] for r in rows)+' | '+str(c['actual_reasoning_block_tokens'][method])+' |\n'
    md('fewshot_retrieval_case_studies.md', cases_text)
    m['tokenizer'] = 'COMPLETE tokenize-only; see token_budget_measurements.json'
    m['budget_matched_F2_F3_set_differences_36'] = tok['budget_matched']['F2_F3_set_differences']
    (OUT/'offline_metrics.json').write_text(json.dumps(m, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    # Final artifact checksum manifest (excluding itself and mutable process logs).
    manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file() and p.name != 'deliverable_manifest.json' and p.suffix != '.log'}
    for p in [Path(__file__), ROOT/'scripts/measure_fewshot_tokens.py', ROOT/'tests/test_fewshot_offline.py']:
        manifest[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'deliverable_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print('Reports written; final checksums:', len(manifest))

if __name__ == '__main__': main()
