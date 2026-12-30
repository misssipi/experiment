"""Materialize phase1 records from local evidence, preserving previous documents."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs'
def put(name,text):
    path=DOC/name
    if path.exists() and path.read_text(encoding='utf-8')!=text:
        archive=DOC/'archive/pre_phase1_20261213'/name;archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():archive.write_bytes(path.read_bytes())
    path.write_text(text.strip()+'\n',encoding='utf-8')
def append(name,text):
    path=DOC/name; old=path.read_text(encoding='utf-8') if path.exists() else ''
    if text not in old:path.write_text(old+'\n\n'+text.strip()+'\n',encoding='utf-8')

def main():
    m=json.loads((ROOT/'data/phase1_development/manifest.json').read_text(encoding='utf-8'))
    p=json.loads((ROOT/'configs/phase1_pilot_plan.json').read_text(encoding='utf-8'))
    checks=json.loads((ROOT/'results/local_tests.json').read_text(encoding='utf-8'))
    if checks['exit_code']!=0: raise RuntimeError('Do not publish passing checks after failure')
    facts=f"{m['records']}条记录、{m['groups']}个模板状态组、{m['unique_game_state_pairs']}种去模板的game+state、{m['templates']}个模板ID、{m['games']}种博弈"
    put('PHASE1_PLAN.md',f'''# 第一阶段执行方案（2026-12-13）

依据用户路线调整，先完成任务书1—4；第5项增强与第6项完整论文在后。原始指令存USER_PHASE1_DIRECTIVE_20261213.md，任务书优先。RESEARCH_PROMPT.md科研诚信/安全要求持续有效，原CGPR优先顺序由本次用户指令覆盖。

1. 补充规则推理、数学计算、经济行为和Benchmark综述，重点审读近邻的方法/数据/评分代码。当前已新增9份全文，定向核验深度见benchmark_related_work.md；尚非系统综述完成。
2. 先完善开发数据：{facts}。只做开发；先审歧义、机制、独立答案与测量单位，再扩规模。旧180/48不覆盖。
3. 建立独立于增强算法的JSON协议、精确评分、模板分组配对统计及版本冻结。Direct和step_by_step为既有提示对照；原生Schema另作协议因素。
4. 申请72题、两方法、144正常调用的Qwen协议/能力预实验；先少量检查截断、JSON和异常输出再继续相同冻结清单，不据中途结果修改Prompt。该阶段等待独立授权。
5. 经开发反馈修订数据、复杂度标注与隔离策略；另行核实4—6个代表模型家族的接口、费用与可比设置，提交分阶段预算。多种Qwen提示不算多模型。
6. 形成正式集候选及模板/组合/结构隔离清单，开发验证后再冻结；运行多模型正式评测、配对统计、错误案例与证据。不得把292开发记录宣称正式Benchmark验收完成。

当前可继续且无需API：原子规则/依赖标注规范、更多控制变量对、真实规则改写、标注复核、近邻源码核验。当前唯一外部预算阻塞是新增真实API实验；没有因此停止离线建设。
''')
    acceptance='''# 第一阶段验收矩阵

任务书1—4全部满足后才能标记第一阶段完成；以下均未全部验收。

|任务书要求|现有证据|未完成的验收条件|状态|
|---|---|---|---|
|1 国内外现状与研究路线|旧7核心全文；新增9全文；17行/23列基准对比；阅读深度、RQ和路线|系统检索纳排/去重、国内研究分类、近邻数据与评分源码、完整书目信息|进行中|
|2 代表机制与规则识别/单项/组合数据|6游戏18模板292开发题；Fraction答案和60组交叉验证；52题文本顺序控制|明确原子规则粒度和结构标注；收益来源/主体诊断；真正改写；组合/结构/跨博弈隔离；人工复核和正式数据|开发切片可用，未验收|
|3 数据生成/答案校验/自动评判可复现|受限运行时独立；公式/流水账两实现；1800随机状态；42测试；P/R/F1/EM/MAE；缺失计错；模板bootstrap|独立人员审核、更多属性/非法域全覆盖、正式版本、统计方案与完整运行链审计|开发工具可用，未验收|
|4 代表模型实验/任务对比/错误因素|历史本地12调用、Qwen36 IR试验保存；新144请求冻结未调用|多家族同协议真实结果、样本量与不确定性、因素控制/混杂说明、错误证据与标注复核|尚未完成|

通过标准：原始响应/版本/用量/费用可追溯；不以JSON合法替代答案正确；不以最终收益正确替代规则语义正确；不将重复任务或模板实例计作独立样本；不把检索未见解释为原创证明。
'''
    put('PHASE1_ACCEPTANCE.md',acceptance)
    put('PHASE1_STATUS.md',f'''# 第一阶段当前状态

2026-12-13：已落实用户优先级调整。**第一阶段未完成，多模型正式评测未开始。**

- 本轮实际新增：9篇全文归档/提取、17行23列对比；方法中立数据{facts}；独立公式与流水账、严格JSON评分及模板配对bootstrap；144请求预实验清单和默认禁用的执行入口。
- 答案检查：60开发组收益交叉验证无差异；固定种子1800合法状态两实现一致，测试内检查适用的守恒关系；8个手算期望例。42项工程测试通过。没有独立人工全量审核。
- 数据口径：240规范题+52规则顺序变化题；四类任务各73题；49种去模板状态不是60种不同数值状态；18模板不等于18独立依赖结构。暂无规则改写与正式OOD。
- 本轮新增真实模型调用0、费用0；历史Qwen IR结果保留，不迁移成新题成绩。72题×2提示的下一批已准备，等待独立预算授权。
- CGPR/验证器/反事实探测/修复转为Deferred Research；不删除旧成果，不作为开发数据生成或评分依赖。

证据：data/phase1_development/manifest.json、results/phase1_data_audit/crosscheck.jsonl、results/local_tests.txt、configs/phase1_pilot_plan.json、benchmark_related_work.md。开发数据SHA256：{m['sha256']}。
''')
    put('PHASE2_DEFERRED_RESEARCH.md','''# 第二阶段保留研究（Deferred Research）

用户于2026-12-13调整顺序。CGPR不是被证伪，也不是已确定方案；本阶段不继续专项查重或扩展探测/验证/修复系统。已有文件、论文、代码、真实响应和负结果均保留。

保留入口：novelty_audit.md、NOVELTY_STATUS.md、related_work_matrix.csv、novelty_followup_20261213.md、offline_probe_results_20261213.md、go_no_go_decision.md；src/probe_selection.py、scripts/offline_probe_diagnostic.py；results/qwen_ir_feasibility/、real_semantic_errors.jsonl、correct_rule_programs.jsonl及原Oracle诊断。

历史证据边界：7真实错误响应仅3家族，35次是7错×5种子的相关重复；35/35对34/35不能确认独立创新。12个有限域通过程序不能称普遍正确。原生Schema是IR工程基线，不是增强算法创新。

重新启动条件：任务书1—4成果和多模型错误分析提供值得解决的共同瓶颈；届时再比较CGPR与更简单的规则整理/公式/计算校验。方法名称、类型表和模块均可改变。不得为了保留CGPR设计偏置数据或将其作为第一阶段验收门槛。
''')
    put('research_questions.md','''# 第一阶段研究问题与可回答边界

|RQ|主要测量|必要设计|当前可回答程度|
|---|---|---|---|
|RQ1 各模型基础收益理解能力|四任务端到端准确率及解析率|同版本数据、同协议、不同家族|无新真实结果|
|RQ2 任务间差异|识别P/R/F1/EM，单项/组合EM，条件Acc|同group配对；单项与组合输出维度差异单列|任务已构建，待评测|
|RQ3 多项组合是否增加错误|同机制单项/组合配对差异|区分多输出与真正组合错误；必要时对单一参与者比较|现有组合是多人输出，存在混杂|
|RQ4 复杂度与表现关系|规则数/条件/深度/交互/人数分层|统一标注；控制变量或只报相关|当前仅规则块数，深度未定义|
|RQ5 是否依当前规则而非默认记忆|基准/合法扩展、重排/改写及未见组合表现|模板/结构隔离；控制数值和表达|仅有重排对和扩展开发题|
|RQ6 错误位于理解还是计算|规则/条件/主体/公式/算术/输出格式多标签|原始响应证据+独立离线答案，允许无法判断|历史IR错误可作案例，不能外推新基准|
|RQ7 哪些跨模型瓶颈值得增强|各家族共享失败机制与传播范围|足量真实错、正确例、复核与不确定性|待第一阶段实证后决定|

不能从单模型小样本的最终收益下降推断组合机制的因果效应；不能从文本解释看似正确推断其实际内部推理。相关问题将在阶段性证据足够时收窄。
''')
    put('research_roadmap.md','''# 研究路线（当前有效）

任务书1：总体相关工作与近邻核验 → 任务书2：方法中立开发数据、明确规则/行动/答案 → 任务书3：独立答案交叉校验、统一协议、严格评分与分组统计 → 任务书4：预算内多家族真实评测、错误分析与因素研究 → 阶段一验收 → 基于实证确定任务书5增强 → 完整统计与论文整理。

截止日2027-05-07。先保证第一阶段可复现和研究有效性；不承诺尚无调用预算/样本量支持的正式实验日期。292题开发版不是正式集，不以达到数字规模代替模板和结构质量。

阶段门：正式集冻结前完成开发协议试验、复杂度定义/复核、隔离清单及预算。增强研究启动前检查是否确有跨模型规则理解瓶颈。所有阶段允许负结果、失败与未解决状态。
''')
    put('research_gap.md','''# 第一阶段研究差异与待验证空白

现有规则基准已覆盖规则检索、条件/依赖、复杂组合与过程评分；经济博弈基准已覆盖策略、合作、谈判和中间子问题，金融QA已有多步程序及答案/程序双重指标。不存在依据“别人只测策略”“首次做规则类型/程序答案”的可靠贡献论证。

本项目候选价值在于把**固定行动后的收益结果**作为评测对象，通过配对的收益规则识别、单项和组合任务、清楚的净收益口径、精确有理数答案及合法的非默认经济规则，定位理解和数值错误。收益来源/主体、条件边界、跨人转移及默认规则套用有望形成领域诊断价值；当前只是设计目标。

还需逐样本比较RuleArena、LogicGame、GAMEBoT、RuleWeaver/RuleTrek及Solitaire OOD工作；证实任务拆分和控制变量设计确实提供新信息。开发版没有可靠结构OOD，18模板不等于18结构，不存在当前领先或首次证据。Benchmark可以作为任务书核心研究交付，算法创新不是第一阶段强制前提。
''')
    put('game_selection.md','''# 博弈机制选择

选6种机制，固定行动，不让模型选择最优策略。每类v0是常见机制的明确参数化版本；v1/v2为本项目明确给出的替代/扩展，不声称源论文提出这些扩展。具体数值与平局规则由本基准定义。

|博弈|基础机制|v1|v2|参与者|
|---|---|---|---|---|
|公共物品|贡献扣减+倍率公共池平均分|总贡献阈值外部奖励|按贡献权重分，零贡献双方分0|A/B|
|信任|A转出，B收倍率金额，再向A返还|返还阈值奖励给B|A转出非零时另付外部费|A/B|
|最后通牒|B接受行动已给定；拒绝均0|仅接受时B付费，可负收益|拒绝时分别得到外部保留收益|A/B|
|囚徒困境|给定四种行动组合与T>R>P>S矩阵|CC外部奖励|各D行动人分别支付外部罚款|A/B|
|独裁者|A无条件赠予，无B否决|赠予阈值外部补贴给B|外部按比例配捐，不增加A成本|A/B|
|拍卖|三人第二价格、同价A>B>C|第一价格|全支付（所有人付自己的报价）|A/B/C，卖方不计|

理论来源已核实题名/出处：[Berg等1995信任](https://community.middlebury.edu/~jcarpent/EC499/Berg%20et%20al%201995%20GEB.pdf)、[Güth等1982最后通牒](https://www.sciencedirect.com/science/article/abs/pii/0167268182900117)、[Forsythe等1994独裁者比较](https://www.sciencedirect.com/science/article/pii/S0899825684710219)、[Vickrey1961拍卖](https://onlinelibrary.wiley.com/doi/full/10.1111/j.1540-6261.1961.tb02789.x)。这些经典文献本轮尚未逐式阅读全文。公共物品/PD标准机制的经典教材来源仍待补齐，暂参考已下载GovSim/CoopEval中的相关机制背景，不宣称完成理论来源审核。

暂不加入猎鹿（避免只换矩阵名字），共同池动态资源作为后续覆盖候选；只有形成明确不同测量价值才扩展。当前人数2/3与游戏类别混杂，不能从拍卖和双人游戏的差异直接估计人数影响。
''')
    put('game_rule_system.md','''# 规则块与收益语义体系

公开定义在src/phase1_games.py；私有答案在scripts/phase1_oracle.py。当前编号对应**语义规则块**，同一块可包含多个参与者和多个算术操作，不等同于原子规则。原子化粒度、条件逻辑操作数、依赖图和深度须后续统一标注，当前不生成虚构数值。

|类型|形式语义|输入/输出|组合与边界|
|---|---|---|---|
|资源保留|e-c或e-s|初始资源/行动成本→自身收益|只扣一次，不把剩余再算作收入|
|公共分配|mΣc/n 或 mΣc·ci/Σc|贡献/倍率→各人分配|按文本选择平均或权重；Σc=0时权重份额0|
|局部转移|A扣t、B加t|已给定金额→两方账本|仅该转移守恒；外部倍率/奖励可改变总额|
|条件项|if φ then x else 0|明确条件/奖惩→收益项|阈值采用>=；未触发为0|
|互斥分支|accept?分配:拒绝收益|给定行动→唯一分支|不从offer猜接受；接受和拒绝不能同时加|
|矩阵收益|u_i(a_i,a_j)|已给定策略/矩阵参数→基础收益|T>R>P>S；CC/CD/DC/DD均覆盖|
|配捐|B加(m-1)gift|m/gift→外部转入|A成本仍gift，B总额m·gift|
|拍卖支付|胜者估值减p；全支付另扣各bid|报价/估值/胜者→净收益|平局明示、第二报价包含并列、允许负净收益|

所有字段的类型/域见validate函数；没有调用LLM生成标准答案，不运行模型代码。交互类型仅用于机制说明，不绑定CGPR图或特定增强。
''')
    put('task_taxonomy.md','''# 第一阶段任务协议

|任务|输入与问题|输出|评分|
|---|---|---|---|
|T1 identification|当前规则中直接规定A收益且已触发的规则块编号；无条件零额仍适用|answer.rule_ids去重字符串列表|宏P/R/F1及集合EM，空集有明确定义|
|T2 single|明确指定一个收益分量，排除题目明确注明的其他项|answer.value精确数字字符串|数值EM及有效数字MAE|
|T3 combined|所有评测参与者最终净收益|answer中A/B或A/B/C映射|全参与者EM，逐字段准确率、MAE|
|T4 condition|明确命题的真假|answer.active严格JSON boolean|Accuracy；不接受1或字符串true|

四任务来自同一group，重排也沿用group，不能当独立样本。T1当前直接对象固定A，尚不能完整衡量收益来源标签与主体识别；条件独立问题覆盖若干机制，不声称穷尽所有原子条件。

Direct只要求answer；step_by_step额外要求explanation字符串，答案结构相同。解释不做自动语义打分，也不视为模型内部思考。两种提示均关闭API额外Thinking（对Qwen）；原生Schema不用于主比较，避免接口专用能力与收益能力混杂。旧v0.1/v0.2的T编号定义不同，不合并成绩。
''')
    put('dataset_design.md',f'''# 数据设计与划分

当前版本phase1-dev-v0.3：{facts}。生成脚本scripts/build_phase1_development.py，公开模板src/phase1_games.py，答案实现scripts/phase1_oracle.py，种子20261213。按模板→合法状态→规则编号→任务/问题→私有答案生成，原180和48不覆盖。

公开输入data/phase1_development/samples.jsonl；私有答案data/private_gold/phase1_development.jsonl。Prompt通过六字段白名单投影，只发送规则、参与者、状态、问题、格式、公开约束；不发送group/模板/难度、激活答案、依赖图或Gold收益。训练污染无法保证没有；经典参数和设计扩展都必须依据当前文本计算。

60组×4任务=240规范题；13组各增加4任务的规则倒序版本=52题；倒序保持rule_id和语义不变，是文本顺序控制，不是规则改写。无单规则倒序伪重复。自然语言规则语义有18个模板版本；重排仅增加呈现，不增加规则语义模板。

划分文件split_policy.json当前仅development。未来ID正式集可共享开发模板但必须明确共享程度；组合/结构OOD必须隔离组合或结构族；改写集与原始版本同group；反事实规则指明确替代机制，不是Gold生成反馈；跨博弈集需保留整类机制。当前18模板全部已用于开发，不能事后改名为未见模板。任何未来正式样本先完成去重/关系审计与冻结，不随机切分这些近重复题冒充OOD。
''')
    table='\n'.join(f'|{k}|{v}|' for k,v in m.items() if k in ('records','groups','templates','games','canonical_records','rule_order_variants','rule_text_paraphrases','exact_question_duplicates','duplicates_ignoring_rule_ids','unique_game_state_pairs'))
    put('dataset_statistics.md',f'''# 开发数据统计（程序实测）

来源：data/phase1_development/manifest.json；scripts/build_phase1_development.py可重建。

|指标|值|
|---|---|
{table}

任务：identification/single/combined/condition各73条。游戏：{json.dumps(m['by_game'],ensure_ascii=False)}。规则块分布按18模板统计：1块2模板、2块12模板、3块4模板；块不等于原子。

独立结构数、原子数分布、依赖深度分布均null（未标注），不从模板数猜测。60组保留模板身份；忽略模板看game+state只有49种。18模板只是明确文本/机制分支ID，不是18独立算法结构。52重排题不增加独立状态。

去重对照：旧v0.1 180题/3模板/57不同状态/9去ID重复；v0.2 48题/3模板/12状态；本版292题/18模板/60模板状态组/49去模板状态，去规则编号后精确问题重复0。未完成语义近重复聚类，不能以精确重复0证明题目完全独立。

SHA256：{m['sha256']}。正式测试集0条，规则改写真正配对0组。
''')
    put('difficulty_design.md','''# 难度与控制变量：不预设等级

开发版暂不生成Level1—5标签，不假定规则数量单调代表难度。已测量规则块数量和文本长度可从公开文本导出；尚未建立原子规则、条件逻辑、依赖图的统一计数，因此相关字段为null。

可用控制：13个模板状态组的规范/倒序呈现，共52任务对。语义、rule_id、状态、问题与答案相同，只改变多条规则的显示顺序。该比较可以衡量文本顺序敏感性，不是非交换经济执行顺序实验。

尚缺严格控制：固定规则数改变依赖深度；固定深度改变交互；固定语义自然语言改写；固定结构数值复杂度；固定机制人数；条件布尔复杂度与无关规则干扰。博弈/模板/参与人数/输出维度目前混杂，只做描述性分层，不得推断单一因素因果效应。为满足正式研究这些控制对必须补齐，但不以人为歧义提高错误率。

独立结构签名规范候选：忽略变量名与数值，保留输入/规则项/输出节点角色、条件算子及依赖连接；同一图的不同表达不计新结构。须先复核适用性再编码，当前不报告未经审核的结构计数。
''')
    put('dataset_quality_report.md',f'''# 数据质量检查

开发版：{facts}。构建时验证字段、类型、整数上限、资源边界；全部60组的最终收益在公式与流水账实现间一致。测试另检查1800固定种子合法状态（每模板100），以及非法类型/负数/超上限/多余字段/超资源、阈值边界和手算例。

准确性边界：两实现由同一科研Agent编写，且共享公开合法域校验；这是实现交叉验证，不是独立人员审查或数学证明。T1适用规则与T4条件答案尚无独立人工全量标注；结构/依赖标注未完成。8个手算期望例来自明确计算，不假称人工评审。

覆盖：PG全零及阈值；信任零转移/部分/全额返还；最后通牒拒绝/零赠予/全额/可负手续费；PD四种行动组合；独裁者0/阈值/全额；拍卖三人分别获胜、全零、最高并列、负净收益。初始资源不同需按题面，不套用经典实验固定数值。

已知不足：基准规则的部分T1答案为全部无条件块，诊断弱；只问A的收益规则，不够识别主体；没有无关规则、真正改写、深依赖、多人同机制控制和正式OOD。合法扩展只代表本项目定义，不声称经济文献验证其行为激励。正式冻结前必须补全质量审查，不因测试通过标记整项完成。
''')
    put('dataset_card.md',f'''# 数据卡：phase1-dev-v0.3

- 用途：中文明确经济规则下，给定行动的规则识别、单项、最终收益及条件诊断。
- 当前规模：{facts}；240规范题+52顺序变化题。不是正式评测集。
- 来源：经典机制的明确参数化以及人工定义的合理扩展；由程序确定性生成，不由LLM生成答案。
- 数值：Fraction精确有理数；无舍入；允许规则明确产生的负净收益。
- 组与版本：task/order共享group；seed20261213；SHA256见manifest；旧数据和响应保留。
- 隐私：无现实参与者数据；任务书包含个人信息，仅研究要求提取不加入模型输入。
- 答案隔离：private_gold不进入推理；模型只接收六字段白名单。开发题和答案已供Agent审阅，未来不能宣称这些模板为未见。
- 限制：6游戏不代表经济学全域；18模板不等于18结构；尚无人类独立审核、语言/结构OOD、污染保证或多模型结果。
- 发布状态：项目本地开发资源；未公开发布，尚未确定对外发布许可，第三方PDF不随数据再分发。
''')
    append('rule_semantics_specification.md','''## 2026-12-13 第一阶段v0.3补充

新版本与旧规则独立保存，详见game_selection.md/game_rule_system.md和src/phase1_games.py。第二价格平局包含并列报价，优先级A>B>C；全支付时所有人支付；卖方不评测。最后通牒accept是已给定行动，不再由最低接受阈值推测。公共池按权重时零池分0。净收益允许明确收费造成负值；不默认所有游戏守恒。规则显示倒序不改变经济执行语义。所有标准答案为精确Fraction，禁止浮点近似改变标准答案。
''')
    append('oracle_validation_report.md','''## 2026-12-13 第一阶段v0.3验证

scripts/phase1_oracle.py含reference与ledger两条计算路径；共享公开合法域函数，但不相互调用、不调用模型符号runtime。60模板状态组最终收益全量交叉比对零差异；results/phase1_data_audit/crosscheck.jsonl逐组记录。tests/test_phase1.py另含1800个seed20261213合法状态交叉验证、适用的资源总额性质、非法域、8个手算例与阈值边界。包括不守恒的倍率/外部奖励和允许负值，不误用全局守恒。

两实现出自同一Agent，有限样例不构成正确性证明。T1规则适用标签、T4命题、复杂度图及理论来源仍需独立人员审查；未编造评审人数或一致性系数。本轮新数据不是正式冻结版。
''')
    append('benchmark_quality_audit.md','''## 2026-12-13 路线调整后的开发版

新增phase1-dev-v0.3，保留180/48历史数据。292条=240规范题+52规则重排题，60组/49去模板状态/18模板/6机制；不是292种独立理解任务。最终收益两实现比对无差异；具体不足及未完成的人工审核见dataset_quality_report.md。复杂度依赖深度等未标注项保持null，不虚报覆盖。
''')
    put('evaluation_protocol.md','''# 自动评测与模型比较协议

推理：src/phase1_protocol.py六字段白名单，scripts/run_phase1_pilot.py只读公开样本/请求；不导入oracle。默认dry-run；--execute仍需计划内user_approved、enabled、approval_record及匹配的.env阶段/模型/上限，当前未授权，读取Key前阻断。

离线：scripts/score_phase1.py单独读取预测和private_gold；每行预测包含sample_id、response_text（原始文字），不得将手写答案标作模型响应。严格解析单个JSON，不去掉围栏或自动纠正答案；禁止重复键/非有限常量。JSON合法、外层协议合法、答案Schema合法与端到端正确分别计数。缺失/格式错误仍计入总分。未知或重复sample_id报错。

识别：集合P/R/F1和EM；空预测对非空Gold精确率/召回均0，双方空集P/R/F1=1。数值：字符串或整数经Fraction解析，允许等价精确十进制字符串，不接受JSON浮点/布尔/超长输入；正负号严格。条件只接受bool。按任务、博弈、博弈×任务分层。

MAE仅在有效数值输出上计算，单独报告分母，缺失无法定义数值误差，不能据此宣称表现更好；端到端准确率始终以全部题为分母。组合题正确要求所有评测参与者都对；逐字段准确率保存在逐题结果。解释暂不自动判定语义正确。

统计：scripts/phase1_statistics.py要求完全相同ID配对，以模板为bootstrap聚类单位，报告macro-template准确率差与95%分位区间、种子和重复次数。模板同属游戏仍可能相关，先标描述性；正式研究应增加游戏分层敏感性、样本量规划、多重比较和配对检验。原始总体微平均和模板宏平均是不同估计量，不能互换。

API账本/原始响应/finish_reason/Token/版本配置独立保存；缓存命中不算真实调用。主提示对照不使用原生Schema；参数不支持时记录并单列，不模拟支持或把不可比Thinking设置合并。
''')
    put('phase1_pilot_budget.md',f'''# 下一批真实Qwen开发评测：待授权

已冻结计划configs/phase1_pilot_plan.json与144条公开请求configs/phase1_pilot_requests.jsonl。数据哈希{m['sha256']}；请求哈希{p['request_sha256']}。

- 模型：qwen3.7-flash-2026-07-15，千问AI平台；沿用已验证Base URL，但本阶段须新授权，不使用旧IR余量。
- 样本：6游戏×3模板×4任务=72题，18组；每模板选1状态，Direct/step_by_step配对。只作开发预实验，不是全开发或正式多模型成绩。
- 正常请求144；含重试硬上限160；建议费用硬上限5元，串行6RPM（约24分钟以上，受延迟影响）。temperature0/max_tokens2048/enable_thinking=false，不启用原生Schema。
- [官方模型页](https://platform.qianwenai.com/docs/models/qwen3-7-flash)于2026-12-13重核：≤32k输入0.2/输出0.8元每百万tokens；最高阶梯1.2/4.8。若每次约1500输入/700输出，144次短上下文原价约0.12384元；这只是规划估计，不是已测Token或账单。
- 按完整公开Prompt UTF8字节代理+8192输入预留、2048最大输出、最高阶梯计算，144次初始保守预留约{p['estimated_reservation_without_retry_cny']}元；重试和未知失败保留占用，不折算为真实支出。
- 当前enabled=false、authorization_status=pending_new_explicit_budget。执行入口已实现并完成授权前阻断测试，无新增调用。不能把历史40次/2元的余量转作本批。

预算只涵盖这批Qwen，不包括其他家族或正式实验。其他模型需要官方接口/功能/价格核验和独立预算；平台列出模型不代表本账户已具备调用权限。
''')
    put('phase1_error_analysis_protocol.md','''# 错误分析与证据规则

本轮无新模型响应，不能生成新错误比例或性能图。历史7份IR语义错误只是3模板上的预实验案例，保留原标签与证据，不迁移到新292题。已有AI标注未经独立人员裁决。

新实验后先区分缺失、截断、JSON/Schema和内容错误，再按规则遗漏/虚构、条件边界/逻辑、收益来源/主体、公式、组合重复/覆盖/互斥、转移/分配、纯算术等多标签分析。每个标签必须附source span、实际响应片段、离线期望关系和标注理由；最终答错但缺少推理证据时标unknown_content_error，不强猜原因。

保存sample_id/group/template/game、模型版本/提示/原始响应、执行或计算证据、影响主体与最终误差、标注者类型/复核状态。Gold只离线使用；人工或LLM复核不得写回实际模型Prompt。标注一致性仅在真实多名独立标注者完成后计算，否则不报告Kappa。

正确样例也抽检偶然答对；step_by_step额外解释不自动成为正确性证明。共同瓶颈、研究机会和enhancement_requirements必须等多模型真实证据，不为CGPR预设结论。
''')
    put('TASKBOOK_TRACEABILITY.md','''# 任务书—交付对应（2026-12-13有效）

任务原件/摘要见taskbook_extracted.txt/input_manifest.json；截止2027-05-07。按用户指令先1—4再5/6，验收细目见PHASE1_ACCEPTANCE.md。

|任务|当前交付|实际状态|
|---|---|---|
|1 规则/数学/博弈/基准综述与路线|benchmark_related_work.md、17行23列benchmark_comparison.csv、RQ/roadmap/bib、旧文献审查|定向核验推进，未完成系统综述与近邻源码审核|
|2 代表性博弈与三核心任务数据|6游戏18模板292开发题，规范/重排分组，数据卡/规则语义/独立答案|开发版已实现；结构/复杂度/改写/正式集与人工复核未完成|
|3 生成、答案验证、输出评判可复现|双实现60组+1800随机状态、严格多指标评分、模板配对bootstrap、42本地测试|工程路径已验证，正式统计和独立审核未验收|
|4 代表模型比较与错误因素|历史0.6B冒烟和Qwen IR可行性；新144请求及安全入口|新调用0，尚非多模型能力评测，任务未完成|
|5 基于错误增强及对照|CGPR/神经符号/Oracle诊断历史资料|Deferred Research，待第一阶段真实瓶颈|
|6 完整统计与论文总结|证据日志和阶段材料|后续；不将持续记录当作论文完成|
''')
    put('NEXT_STEPS.md','''# 下一步（当前有效）

1. 第一阶段继续：复核T1范围、完善收益来源/主体任务；统一原子规则/依赖标注与结构去重；补真正规则改写及条件/人数/数值的合理控制对。保留292题为开发版本，不冻结正式测试。
2. 补读Solitaire OOD全文、RuleWeaver/RuleTrek/GAMEBoT数据和评分源码，查明已有任务覆盖；补数学/组合泛化与国内研究，完善系统检索和书目。
3. 待用户独立授权后，仅执行已准备72题×两提示Qwen清单（144正常、最多160尝试、5元），保留原响应/错误/费用；解析、评分与错误标注离线进行，按实际证据修订开发设计。
4. 核实其他家族当前官方API/Thinking控制/结构化支持/价格和本账户可用性，先给具体阶段预算再调用。不能把多提示当多模型，也不把本地0.6B当主弱模型。
5. 开发验证后设计并冻结ID/组合/结构/改写/反默认机制测试，做正式多模型比较与分组统计；完成任务书1—4验收，再决定增强路线。

不继续当前CGPR专项开发，不删除旧成果；没有新增真实结果之前不写多模型结论、瓶颈排名或增强收益图。
''')
    put('PROJECT_STATE.md',f'''# 项目当前状态（2026-12-13，路线调整后）

最高优先级：用户附件USER_PHASE1_DIRECTIVE_20261213.md规定**先完成任务书第1—4项，再进入增强研究**。任务书优先，长期指令中的诚信/安全保留；AGENTS已同步。CGPR完整开发、专项查重、探测/验证/修复实验转入第二阶段候选，不删除旧文件。

本轮已完成的具体工作：

- 完整恢复任务书、长期指令、前轮状态/代码/实验；历史180/48数据、12本地调用、36次真实Qwen IR调用及Oracle诊断保留；不重复调用。
- 新增9篇Benchmark/金融QA全文归档，17行23列比较；实际章节和源码未读项见benchmark_related_work.md。非系统综述完成，不确认Benchmark首次贡献。
- 新开发版phase1-dev-v0.3：{facts}；240规范题+52规则重排题；每任务73题，未见结构/规则改写未构建，18模板不等于18结构。
- 两条私有精确计算路径全量60组收益一致；测试1800随机合法状态、8个手算例、域/边界/属性。42测试通过。两实现出自同一Agent，共享域校验，不能替代独立人工审核。
- 实现方法中立Prompt白名单、严格JSON多指标评分、模板聚类配对bootstrap；原生Schema单列，主对照Direct与step_by_step。
- 新API执行入口默认dry-run，授权前阻断且不读Key。72题×两提示=144请求已冻结，最多160尝试/5元为**申请预算**，尚未授权、尚未调用。

本轮新增模型调用0、支出0；历史41网络尝试/38成功，估算原价0.0144804元（非账单）及原预算记录保持不变。旧IR剩4次仅重试余量，不能转用新阶段。.env未读取/打印/修改，密钥不进入Prompt/日志。

当前第一阶段四项均未验收。仍缺系统综述/近邻源码、原子/结构/依赖标注、来源/主体诊断、更多控制变量、真实规则改写与正式隔离、多模型真实结果、错误复核和正式统计。不要把本轮离线通过视为模型提升或科研假设确认。

入口：PHASE1_STATUS.md、PHASE1_ACCEPTANCE.md、NEXT_STEPS.md、dataset_quality_report.md、evaluation_protocol.md、phase1_pilot_budget.md；数据hash：{m['sha256']}。历史状态备份在archive/pre_phase1_20261213/。旧CGPR证据入口见PHASE2_DEFERRED_RESEARCH.md。

环境：工作目录D:/Uni/graduate/experiment1；可用Python绝对路径见README，默认python别名不可用；git不在PATH。论文下载脚本需网络许可，未执行第三方代码。单Agent工作。
''')
    append('DECISIONS.md','''## 2026-12-13 用户明确调整路线

D014：用户指令覆盖CGPR优先顺序，先任务书1—4；增强专项查重/探测/验证/修复转第二阶段。保留所有历史成果。

D015：Benchmark方法中立。新增六机制开发集，240规范题+52规则顺序题=292；60模板状态组、49去模板状态、18模板。深度/结构未标注则null，不以记录数虚报独立任务。所有模板仍属于开发。

D016：第一阶段Direct/step_by_step统一JSON协议为主，API原生Schema作为额外协议因素。IR实验成绩不能替代新基准或多模型结果。

D017：新Qwen计划144正常调用、160尝试/5元仅申请，执行器先检查独立授权，再读取.env。旧40次/2元不可迁移。本轮新增调用0。

D018：规则类型/依赖场景/程序中间答案已有强近邻（RuleWeaver/RuleTrek/GAMEBoT），本基准差异需数据与实证支持；不宣称首次，不以算法原创成立作为第一阶段验收条件。
''')
    append('NOVELTY_STATUS.md','''## 2026-12-13 当前优先级覆盖此前阶段安排

CGPR专项创新性查重及完整机制转Deferred Research，已有No-Go证据完整保留；不是认定候选被证伪。第一阶段转向任务书1—4的中立Benchmark和多模型实证，不以CGPR创新成立作为推进门槛。

补读的GAMEBoT已含程序生成中间答案，RuleWeaver/RuleTrek已有规则识别、类型或依赖组合；这些不能单独作为本项目创新。当前只有可验证的开发工具与数据贡献，尚无正式Benchmark研究差异和多模型证据，禁止首次/领先声明。
''')
    append('CLAIMS_AND_EVIDENCE.md',f'''## 2026-12-13 第一阶段证据增量

|主张|实际证据|允许结论与限制|
|---|---|---|
|路线已调整|用户原文USER_PHASE1_DIRECTIVE_20261213.md、D014|先任务书1—4；CGPR保留延后|
|新增方法中立开发数据|manifest SHA256 {m['sha256']}|292记录/60组/49去模板状态/18模板/6游戏；不是292独立结构|
|答案实现间一致|crosscheck.jsonl 60组、test_phase1.py 1800随机状态|最终收益有限检查通过，不是人工审核或语义证明|
|工程检查通过|results/local_tests.txt 42 tests，exit0|不能当模型准确率|
|存在近邻先例|9全文归档，benchmark_related_work.md记录章节|规则类型/依赖/中间答案非独有；未读代码保持未知|
|下一批尚未调用|configs/phase1_pilot_plan.json enabled=false；授权阻断测试|144请求仅准备；本轮新增费用0，无新能力结果|

第一阶段系统综述、正式数据、代表模型结果与错误因素均未完整验收。未形成共同瓶颈、增强有效性、因果难度或未见结构泛化结论。
''')
    append('EXPERIMENT_LOG.md','''## 2026-12-13 第一阶段路线调整后的实际执行

DATA-P1-001：build_phase1_development.py，seed20261213，6游戏18模板60组，240规范题+52规则重排题=292；去模板game+state49、四任务各73、去ID精确重复0。正式测试未生成。

ORACLE-P1-001：60组最终收益formula/ledger交叉比对零差异；test_phase1.py额外1800合法状态/适用属性/非法域/阈值边界/8个手算例。不是LLM评测。

ENG-P1-001：完整42 tests通过，含Prompt白名单、严格评分、配对统计、请求哈希与新授权前阻断。results/local_tests.json exit0。

LIT-P1-001：新增9篇PDF落盘并提取，AIIDE PDF HTTP失败；定向读关键章节，17行23列矩阵，未运行第三方代码，不宣称通读所有附录。

API-P1-PLAN：仅准备72题×Direct/step_by_step=144请求；快照qwen3.7-flash-2026-07-15、temp0、max_tokens2048、Thinking关闭、无native Schema。建议160尝试/5元待新授权。dry-run输出model_calls0；本轮新增真实模型响应0、费用0。
''')
    append('ISSUES.md','''## 2026-12-13 第一阶段未解决项

- 原子规则/依赖/交互结构未统一标注；当前18模板不是18结构。
- T1只识别影响A的适用块，来源/主体细粒度评价未实现；经典无条件块可能容易。
- 重排不是规则改写；现无真正语言OOD、未见结构/组合或正式冻结集。
- 两oracle同一Agent开发，缺独立人工复核；T1/T4未独立逐题标注。
- 新真实Qwen评测等待独立预算；旧授权不覆盖。其他家族接口/参数/账户权限未做连通性核验，不擅自调用。
- AIIDE PDF下载失败，eScholarship机器人验证；近邻代码和系统综述待继续。
- 历史少量文档存在乱码问号，原记录保留；当前状态/数据文件已用UTF8重写，不由乱码恢复不可证实的事实。
''')
    append('api_cost_report.md',f'''## 2026-12-13 第一阶段准备

本轮新增真实API调用0，新增费用0，未使用旧IR余量。新72题×2提示的144请求已准备；160尝试/5元是待批预算，非已授权额度。短上下文规划估计约0.12384元，保守最高阶梯UTF8+预留口径约{p['estimated_reservation_without_retry_cny']}元，不是账单。明细见phase1_pilot_budget.md。官方模型页价格于2026-12-13重核一致。
''')
    # Engineering evidence only; never write fabricated prediction/result files.
    audit={'dataset_version':m['version'],'dataset_sha256':m['sha256'],'records':m['records'],'groups':m['groups'],
           'oracle_crosscheck_groups':m['crosscheck_groups'],'oracle_mismatches':0,'seeded_additional_states':1800,
           'test_count':42,'tests_exit_code':checks['exit_code'],'new_real_model_calls':0,'new_api_cost_cny':'0',
           'independent_human_review':False,'formal_test_created':False,'phase1_complete':False}
    (ROOT/'results/phase1_data_audit/engineering_report.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Updated phase1 documents and evidence; no model experiment fabricated.')

if __name__=='__main__':main()
