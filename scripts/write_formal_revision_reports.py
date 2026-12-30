"""Write factual offline amendment reports from prepared public-data artifacts."""
from pathlib import Path
from decimal import Decimal as D
import json,hashlib,math,shutil,datetime
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def write(p,t):
    p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t.strip()+'\n',encoding='utf-8')
def prepend(p,t):
    p=ROOT/p;old=p.read_text(encoding='utf-8');archive=ROOT/'docs/archive/formal_revision_v3_20261214'/p.name
    archive.parent.mkdir(parents=True,exist_ok=True)
    if not archive.exists():shutil.copy2(p,archive)
    marker='# 2026-12-14 离线预算与矩阵修订提案（未授权执行）'
    if not old.startswith(marker):p.write_text(marker+'\n\n'+t.strip()+'\n\n---\n\n'+old,encoding='utf-8')
def f(x):return f'{D(x):.2f}'
def main():
    cc=read('results/formal_revision_v3_preflight/candidate_comparison.json');co=read('results/formal_revision_v3_preflight/C_options.json')
    integrity=read('results/formal_revision_v3_preflight/integrity.json');plan=read('configs/formal_revision_v3/plan.json');r=cc['300'];cov=r['coverage']
    table='|方案|共同题数|剩余调用|千问预期/保守元|千问目标余额（含1元安全额）|若现有8元需补|调度下限小时|\n|---|---:|---:|---:|---:|---:|---:|\n'
    for n in ('200','300','400','500','1049'):
        x=cc[n];q=x['estimates']['qianwen'];table+=f"|{'A' if n=='1049' else 'B'}|{n}|{x['remaining']}|{f(q['expected'])}/{f(q['conservative'])}|{x['required_qianwen_balance_with_1cny_safety']}|{x['estimated_topup_if_balance8']}|{x['dispatch_floor_hours']:.2f}|\n"
    for n in ('200','300'):
        x=co[n];q=x['estimates']['qianwen'];bal=D(x['required_qianwen_balance_with_1cny_safety']);table+=f"|C（Qwen仅全量Direct）|{n}|{x['remaining']}|{f(q['expected'])}/{f(q['conservative'])}|{bal}|{max(D(0),bal-8)}|{max(v['calls']/360 for v in x['estimates'].values()):.2f}|\n"
    sources='''2026-12-14再次浏览公开价格：[DeepSeek人民币](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)、[余额接口](https://api-docs.deepseek.com/api/get-user-balance/)、[Qwen](https://platform.qianwenai.com/docs/models/qwen3-7-flash)、[GLM](https://platform.qianwenai.com/docs/models/glm-5-1)、[Kimi](https://platform.qianwenai.com/docs/models/kimi-k2-6)。DeepSeek Flash高峰hit/miss/output=0.04/2/8元每百万tokens，闲时减半。Qwen基础输入/输出0.2/0.8，GLM6/24，Kimi6.5/27；高价档保守预留分别1.2/4.8、8/28、6.5/27。价格表与本地注册表一致；公共可用不证明账户当前模型权限。'''
    common='''本轮新增付费模型调用0；一次官方只读余额GET连接失败，未恢复正式实验。主矩阵174（Qwen80/官方DS14/GLM40/Kimi40），旧平台DS70独立归档，pending0。原A矩阵剩6120。任务书1—3维持原范围验收，4未完成；CGPR不开展。

最新提案为B300：Qwen/官方DS各1049题×两提示，GLM/Kimi同一300题Direct；总目标4796，复用116，剩4680（Qwen2018/DS2084/GLM289/Kimi289）。其余58份历史响应完整保留，只列探索性。千问预期5.35元、保守28.87元，建议新帽29.04元、账户至少30.04元（含1元安全余额）。现余额未知，充值公式max(0,30.04−当前余额)；若仍8元为22.04元。官方预期5.26/Token保守9.34元，旧差异线性压力约73元；候选新帽100元需新确认，非预计消费。累计正式145/阶段150元保持，历史占款3.2811931/4.6178535元不释放。

公开冻结37路径、214历史文件、39新raw本轮哈希通过；原44路径全量通过仅引用上轮回执。本轮私有Gold文件连哈希重查也被自动审批拒绝，未执行；结构依赖/交互覆盖需补充非答案元信息核验。新配置disabled/pending，未宣称恢复就绪。细节见context_recovery_report、budget_optimization_report、formal_experiment_resume_plan。'''
    write('docs/budget_optimization_report.md',f'''# 正式实验预算优化（启动后的独立修订提案）

2026-12-14。推荐B300是低充值折中，尚未批准；用户询问“最少需要多少，我会去充值”，这不是付费调用授权。实际余额未知，不报确定充值额。

{table}

全部方案官方DS剩2084，公开高峰Token预期5.260565元、保守9.337342元。余额降幅压力情景仍约73元而非真实预测，建议候选新帽100元以覆盖此风险；不把100元直接当充值需求，原最近余额340.01足以覆盖该帽，但实时余额待核实。

推荐B300相对B200多100题、完整对照70对比41、核心161题对比108，保守余额目标只多2.92元。B500更精细，但需要35.77元目标；没有预算上限与目标最小差异，不能宣称300是数学最优或已有80%功效。A最大保留证据且复用174，但千问保守目标51.88元。C200最低本表保守目标18.85元，若仍8元需10.85元；代价是取消Qwen完整分步比较，保留其已有40份分步为探索性，因此不优先。

**充值回答**：为推荐B300，把千问可用余额补到30.04元即可达到本次保守规划目标（可取整31元）。最低C200目标18.85元（可取整19元）。实际追加额分别为max(0,30.04−余额)、max(0,18.85−余额)。这是规划目标，不能保证实验一定完成，超帽即停。不要按“此前8元”当实时余额。

无充值最大规模目前无法确定。若假设余额8元、留1元并加一份最大预留，仅按Token期望，在已筛选B候选中400题可容纳，450不容纳；但按上述保守情景连150题也不满足。因此不称“无需充值可安全完成400”。没有虚构精确最大值，候选离散且非嵌套。C也无≥200题的8元保守可行候选。

估计程序scripts/prepare_formal_revision_v3.py以72份跨模型开发usage、24份官方开发usage分别按模型×提示校准，逐条缩放实际待运行Prompt字节；正式输出不用于选题或调参。输入均值比率、最大比率×1.25+64、输出均值与max(p95,1.5×均值)、长度缩放、2048截断、10%重试情景均沿用既有预算思路。保守仍使用高价档且不是统计置信上界，更不是发票。候选新帽=千问保守情景+一份最大预留、向上取分；安全余额另加1元。原硬帽不能变为实际消费结论。

{sources}

完整精度和覆盖：results/formal_revision_v3_preflight/candidate_comparison.json与C_options.json；原预算配置、账本和旧授权不覆盖。
''')
    write('docs/context_recovery_report.md',f'''# 研究上下文恢复与证据核对

2026-12-14。已接续原项目，没有重建Benchmark。任务书原文docs/taskbook_extracted.txt与现有任务映射优先；RESEARCH_PROMPT旧CGPR顺序由用户第一阶段指令覆盖。原件任务书.docx保留。此前综述/数据/协议/统计/迁移/停机记录已检查，文档历史“0正式调用”“仍未授权”“342.55余额”等是过期段落，以顶部最新快照及SQLite/停机回执为准。

{common}

本轮核验：SQLite只读integrity_check=ok、174个provider/model/method/sample身份无重复；每设置Qwen40/40、DS7/7、GLM40、Kimi40。请求仍temperature0/max_tokens2048/非思考，原Prompt逐条复用。旧70不是官方组缓存。未运行完整主评分、模型排名、确认性统计或论文成绩图。

本轮37个公开/代码冻结路径哈希匹配，214历史文件与39新raw匹配。不能据此断言本轮全44路径重查已过；私有完整性采用上轮terminal_integrity回执，待额外访问许可。工作区没有.git，git命令亦不可用，不能提供提交史或git diff；以文件SHA审计。进程WMI枚举权限被拒绝，未擅自终止其他程序；closed.json、停止记录与pending0可核验，不能声称已枚举所有外部共享Key活动。

既有17项并发测试是历史通过证据，本轮不重复开发/API验证；新政策与子集测试见results/formal_revision_v3_preflight/tests.json。没有密钥内容进入报告。原配置的enabled历史值不能覆盖closed停止门，新修订approval保持false。

余额：2026-12-14 18:06北京时间的一次只读GET失败（URLError），不是0余额也不是鉴权失败结论；最近保存的官方340.01来自11:34窗口。千问此前约8元、当前未知。公共文档支持GET余额，不提供已核验的逐请求账单接口。未擅用旧30/6772额度，本次失败元数据尝试独立审计，不计模型响应。

新配置版本formal-revision-v3-20261214，全量A与原v2/r2配置、raw、账本、停止结果原样保留。所有变更均是启动后提案，不冒充原预注册。
''')
    write('docs/deepseek_billing_risk_report.md',f'''# DeepSeek双账本与费用风险审查

2026-12-14。未查明历史差异；发现和保持了可审计资金边界，不能称真实消费核实或已完全控制。

|证据窗口|Token价算元|账户下降元|允许解释|
|---|---:|---:|---|
|24开发|缓存调整0.04555536，旧最高账本0.046308|0.60|差额0.55444464未归因|
|正式首请求前|无新增正式请求|2.22|早于新请求，不可归入新模型调用|
|14官方正式新窗口|最高0.023038，缓存调整0.02103096|0.32|差额约0.299未归因；不能认定实际费率|

余额343.15→342.55→340.33→340.01各窗口保留，不跨窗口重算同一费用。历史正式占款2.8877639，新窗口max(Token0.023038,余额下降0.32)+千问0.0734292=0.3934292；累计正式3.2811931、阶段4.6178535，非已核实账单。不得把Token账本与余额差相加；失败/未知预留、pending与新风险hold另计，不双重释放。

账本A按usage公开费率，缓存调整单列；账本B按窗口账户下降保守下界。费用使用max(A+失败预留,B)+pending预留+成功待对账hold；历史占款再加一次。充值、余额上涨只触发新窗口核对，不重置预算。当前官方阶段40帽因压力趋势停止，提出100元候选新帽不能自动解除旧停止。

建议每5模型请求或未对账预留累计3元前查询余额（二者先到）；一次失败即停对应队列，不无上限查询。首个恢复余额只建立新窗，之前下降进入历史独立占款，保持累计不减。新增窗累计余额下降超Token账本1元即审查停；完成压力外推超过新帽减1元也停。首批120个新请求、最多140次含元数据、总5元为内部子帽。全程元数据计入总/服务商/首批尝试帽。

拟议新调用帽官方100、千问29.04，历史3.2811931相加仍低于正式145；阶段历史4.6178535相加仍低于150。保守账户下降与并发预留必须在同一原子事务检查。官方单队列仅一个在途，另一平台独立；余额异常停该队列，共享总帽触发全局停。账户可能共享其他活动，软件只能限制本运行器，不保证阻止外部扣费；不能仅靠账户总余额承诺硬帽。首批工程门和预算压力仍可能导致未完成。

没有证据证明延迟结算、其他Key、币种混淆或服务商收费错误；均保留未知。本轮GET失败，没有新余额、模型可用性或实时账单证据。不新增付费探测。100元帽是待批准风险容忍额，不是对新收费率的认定；为第二阶段按最后余额至少名义保留约240元，实际取决于最新余额和外部活动。

新函数src/formal_revision_policy.py是离线政策原型，未接入旧运行器。旧runner中40/39、6772、132等仍硬编码，禁止仅改JSON后启动。将来在批准版本中适配并模拟验证，保持历史源码/配置SHA可追溯。

{sources}
''')
    write('docs/protocol_stop_gate_revision.md','''# 输出协议停止门修订提案

2026-12-14，正式已启动后的操作修订，未生效。原门、触发记录、时间与两份裸C/Z全部保留。原最近20份两不可提取判为停止，原停机正确。

原始raw完整、finish_reason=stop、身份与usage有效，冻结解析器在标记内遇到非JSON字符串而拒绝，属于模型协议失败B类。两题是主体重命名相关对照，不是独立两机制。应在PC、合法提取、SAA、E2E原分母内保留为失败，不能加引号、更改parser、猜Gold答案或语义重试。此判断不证明那两个主体的语义答案正确。

新提案对所有模型/提示相同：两份纯格式失败不再自动停止；同设置最近20份≥10份不可提取触发诊断暂停。这是运营审查阈值，无准确率输入，不能通过诊断自动换Prompt或修复答案；所有失败仍留存。缺raw、身份漂移、可观察Thinking、缺/非法usage、异常finish/截断、数据/解析器异常、预算/尝试/pending异常仍停止。没有证据要求重做已通过开发兼容性。

src/formal_revision_policy.py及tests/test_formal_revision_v3.py提供离线行为测试；旧src/formal_batches.py和旧批次回执不改，旧队列closed不解除。修订适用未来恢复窗口，不回写历史门通过。

裸主体确定性提取敏感性本轮不实施。若后续研究，必须先对四家族统一定义Gold独立规则、冻结补充版本，另列结果，不覆盖主评分。
''')
    write('docs/formal_experiment_matrix_revision.md',f'''# 正式矩阵修订：B300候选

2026-12-14，启动后修订，disabled/pending。原A6294与v2请求清单永久保留。

|组|目标|已有纳入|剩余|
|---|---:|---:|---:|
|Qwen Direct|1049|40|1009|
|Qwen 分步|1049|40|1009|
|官方DS Direct|1049|7|1042|
|官方DS 分步|1049|7|1042|
|GLM Direct共同子集|300|11|289|
|Kimi Direct共同子集|300|11|289|
|合计|4796|116|4680|

174份均保留，其中GLM/Kimi各29份不在共同子集，共58份仅探索性、不混入主比较。旧DS70仍单列服务商。子集抽样完成后才按完成身份计算复用；不读取正确率、错误类别、排名决定子集。没有重发保存题。

四家族6项Direct配对比较一律相同300题；Qwen/DS两项提示比较全1049。不得把Qwen/DS1049准确率与GLM/Kimi300准确率作四模型排名。Qwen/DS全量承担主要复杂度、OOD、完整284关系分析。GLM/Kimi只支持共同子集结论，外推与细粒度解释缩小。C取消Qwen分步会使原8项族减为7项，不能假装原设计完成。

候选比较与研究取舍：A全量保留最大证据；B300以约2.92元保守目标增量换取比B200更完整的共同证据；C200充值最少但丢失Qwen全量提示干预。第一阶段任务4必须在最终范围明确后完成真实结果/错误分析与统计才验收。第二阶段仍需由真实完整证据决定，当前不做CGPR。

运行下限max(2596,2084)/360=7.21小时；连同定期账户查询、响应长尾与最多10%重试，规划约8—12小时，无有限故障上界。原14分53秒仅首轮停机窗口。

文件configs/formal_revision_v3/包含共同题、4796全目标、4680待调用、116复用、SHA与disabled批准文件。原request内容逐条相等，仅调度范围不同。{table}
''')
    write('docs/common_subset_design.md',f'''# 共同子集设计与未核验项

2026-12-14，预备版本，尚未声明结构覆盖完备。只从冻结formal_selection1049和公开contrast_pairs选择。生成14个候选150/200/250/300/350/400/450/500/600/700/800/900/1000/1049，seed20261215；各自独立平衡，不保证嵌套。选题输入没有响应、Gold、正确率或排名。

抽样单位是公开对照边连通分量（同题多关系传递闭包），不是单题。全部正式关系两端同入同出，缺一端0；共享状态的不同任务可分开选，因此统计仍需按模板聚类。公开分层：游戏、任务、split、模板、规则文本条数、参与者数。贪心最小化各边际目标绝对偏差，权重游戏3、任务4、split3、模板2、规则数/人数各1，按单位大小归一化，固定随机顺序破同分。不是完整多维交叉比例抽样；不宣称已知等概率纳入或无偏总体估计。

B300覆盖6游戏、6任务、5分区、{cov['templates']}模板、{cov['groups']}状态组、{cov['complete_pairs']}完整关系，0单侧。任务分布{cov['task_type']}；分区分布{cov['split']}；核心161题。全量正式含56模板而非全数据60模板，此差别不代表模板丢失。B200核心108/完整41关系；B500核心259/完整123关系。

依赖深度、实际条件触发、交互语义和跨主体依赖不在公开样本字段内，不能用规则条数或人数冒充。自动审批两次拒绝读取私有结构签名及私有文件哈希，本轮遵守，没有绕过。需要用户明确许可离线只校验私有文件哈希并导出不含答案、公式、图或执行轨迹的结构标签，或用户提供公开审定标签。当前不能声称已满足全部分层要求。覆盖核验前不执行；若必须改变抽样，另建版本且不得查看正式语义结果再选。

全部清单与SHA在configs/formal_revision_v3/及candidate_comparison.json；公开输入哈希可追溯到原冻结清单。统计对象是固定共同子集，不能把其准确率自动当1049总体估计；若未来要求总体推断，须另行概率设计与纳入权重，不能事后添加权重自称随机代表。

独立题假设下95%二项最坏半宽：200约6.93pp、300约5.66pp、400约4.90pp、500约4.38pp。核心161的粗半宽约7.72pp；三任务宏平均不直接等于该二项量。配对差在不一致比例q=.25且独立假设下300题80%功效/双侧.05参考MDE约8.08pp，核心161约11.03pp；聚类与Holm通常更不利。这些仅情景公式，不是已达到功效、真实CI或显著性保证。小子集无法可靠识别小差异和全部交叉层效应。
''')
    write('docs/statistical_analysis_plan_revision.md','''# SAP独立修订：固定共同子集与全量提示比较

2026-12-14，正式启动后修订提案；原docs/statistical_analysis_plan.md冻结字节不改。所有修订必须在新增请求前批准并存哈希，不把它称原预注册。

验证性族仍8项：共同300题四模型Direct的6个核心三任务宏SAA配对差，及Qwen/DS各全1049 Direct与分步差。不同估计范围在每表明确。8个p统一Holm；不因为子集不同或显著性不足另挑比较。模板聚类Bootstrap2000次、seed20261215、同题/同模板整组配对；同时报告六游戏精确符号翻转与家族聚合敏感性，承认交换性与低分辨率。不能逐题独立McNemar代替聚类推断。

PC=严格标记与类型均合法/全部预定题；合法提取=冻结提取器可解释/全部预定题；SAA=冻结有限表示规范化后语义正确/全部预定题；E2E=PC且语义正确/全部预定题。提取失败不删除，不以可提取题数替换主分母；任何条件正确率只能补充且明确分母。核心T1/T2/T3各自SAA等权宏平均是主指标，辅助三任务单列；总体、核心、辅助、任务、游戏、split均报n/模板数/状态组数与宏/微和95%区间。

共同子集报告固定子集估计量，无等概率代表1049的主张。各任务/模板交叉层很小时只描述，相关非因果。深度/交互标签在获许可且Gold隔离后才导出，标签缺失则标unknown，不从模型错误回推复杂度。Qwen/DS全量保留ID/OOD及完整284关系；四模型对照只用子集完整70关系，不混用不同分母。不变且都错必须披露；重命名先映射再比较。

50%以上近期格式异常为工程诊断，不删除样本或改变评分。协议敏感性若新增，另冻结所有模型同规则并与主分并列。58份子集外历史GLM/Kimi与70份旧服务商DS仅探索性，不能补充主分母或训练提示。部分结果不跑四模型确认性排名。

错误案例仅离线，包含ID、规则原文、状态、题目、模型提示、raw、标准与提取答案、多标签、原文证据、相关规则、归因置信度；数值错而无过程证据标未知。按游戏/任务/复杂度/协议分层取代表案例，独立人工或双重规则审查记录一致性，未完成审查就不称可靠标注。无付费LLM分类预算。任何标注不返回推理流程，不选支持CGPR的病例。

完成后才生成真实图表与PNG300dpi/PDF/SVG、原始统计CSV、绘图源码、说明和版本。当前不完整阶段不画伪排名或伪性能图。沿用既有完整后处理工具，但其6294完整性门与固定8族需在新独立适配器中验证4796目标；不能直接运行历史自动后处理冒充完成。
''')
    write('docs/formal_experiment_resume_plan.md',f'''# 一次性修订批准包与恢复条件

2026-12-14。当前不是恢复就绪。新文件disabled；旧closed.json与历史停止记录保持。

拟议一次批准：B300矩阵4796目标/116复用/4680新正常，官方2084、千问2596；官方新增帽100元、千问新增帽29.04元；累计正式145、阶段150不变，历史占款不释放；每服务商6RPM独立队列；纯协议失败计分不自动停、最近20份≥10失败诊断停；按双账本/5请求或3元风险预留检查点和新增1元未归因差额停机。

建议剩余全部HTTP最多5649次：官方2293模型+500元数据=2793，千问2856模型、无需元数据；两平台模型尝试合计5149为ceil(2084×1.1)+ceil(2596×1.1)，逐题≤3次；元数据预留不是必须发满。首批120正常/最多140次含元数据/5元包含于总帽，工程通过后自动完成余4560，无逐批重复批准。语义正确率不作继续门。

批准必须绑定configs/formal_revision_v3/plan.json、清单、代码、停止门与SAP修订哈希，不能重新用旧审批开启旧脚本。当前计划JSON只含已准备的范围和disabled审批；HTTP/风险政策细则本报告为提案，未接入原runner。需要以下顺序：

1. 用户许可离线私有哈希核验及不含答案的结构标签导出（本轮auto-review已拒绝），完成全部结构覆盖检查；必要时将最终清单作为新版本先呈审。
2. 核实当前余额；千问至少30.04元是保守规划目标，若余额仍8需补22.04；DS最后观测340.01不是实时余额。余额不足可选择C200，目标18.85，减少Qwen提示结论。
3. 在独立操作版本适配现有调度器：沿用锁、BEGIN IMMEDIATE、raw独占写入+fsync、pending拒重放、原provider身份、checkpoint与独立队列停。原runner/ledger存在40/39/6772/132等硬编码，未验证前绝不能仅改JSON启动。原缓存身份映射到116复用；新增请求明确排除全部已保存身份；历史费用/失败与两窗口不重置。
4. 完成适配器模拟故障与并发预算检查，冻结新源码SHA；现有兼容性24与72不重跑。还需核对进程与共享账号活动（本轮WMI被拒绝），pending0不证明没有外部活动。
5. 用户确认最终矩阵/帽/停止门后执行首批，过门自动继续；若工程或资金门失败保留raw停对应队列。完成4796才执行新版本全量分析与验收任务4。

当前已离线完成：公开完整性、候选子集、开发usage预算、原Prompt与身份复用、政策纯函数及9项相关测试。未完成：私有结构覆盖、实时余额、最终运行适配器与后处理适配器的验证。不得把9测试说成新调度端到端验收。没有先请求旧同额度重复授权；本次需确认是矩阵与40→100子帽/停止条件的实质修订。

保留原文件，运行下限7.21小时，规划8—12小时且可能更久。完成真实结果前，RQ1—RQ6、错误案例库和任务4/第一阶段结束仍待完成。批准新帽不是允许增强研究或额外付费分类。
''')
    for p in ('docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/NEXT_STEPS.md','docs/provider_migration_budget.md','docs/EXPERIMENT_LOG.md','docs/CLAIMS_AND_EVIDENCE.md'):
        prepend(p,common)
    prepend('docs/DECISIONS.md',common+'\n\nD065：本轮用户只授权离线恢复/预算优化；模型新增0，不恢复正式。\nD066：B300作为低充值修订提案，原矩阵和冻结评分不变。\nD067：纯格式失败计分失败与工程故障区分，阈值修订未生效。\nD068：双账本与100元DS候选帽不等于账单核实。\nD069：私有元信息/哈希审查被拒绝，公开子集准备完成但结构覆盖未核验，不提前标就绪。')
    # Evidence inventory: machine hashes record source existence, not a claim of full scholarly review.
    names=['AGENTS.md','RESEARCH_PROMPT.md','任务书.docx','docs/taskbook_extracted.txt','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/PHASE1_ACCEPTANCE.md','docs/TASKBOOK_TRACEABILITY.md','docs/NEXT_STEPS.md','docs/DECISIONS.md','docs/NOVELTY_STATUS.md','docs/EXPERIMENT_LOG.md','docs/CLAIMS_AND_EVIDENCE.md','docs/BENCHMARK_FREEZE_REPORT.md','docs/formal_benchmark_acceptance.md','docs/dataset_card.md','docs/evaluation_protocol.md','docs/statistical_analysis_plan.md','docs/formal_experiment_plan.md','docs/formal_experiment_budget.md','docs/formal_experiment_execution_report.md','docs/cross_model_protocol_validation.md','docs/deepseek_provider_migration.md','docs/provider_migration_budget.md','docs/provider_migration_resume.md','docs/parallel_formal_stop_report.md']
    manifest={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() if (ROOT/p).exists() else None for p in names}
    write('results/formal_revision_v3_preflight/context_inventory.json',json.dumps(manifest,ensure_ascii=False,indent=2))
    write('results/formal_revision_v3_preflight/public_source_verification.json',json.dumps(dict(verified_date='2026-12-14',sources=sources,model_calls=0,live_identity_tested=False),ensure_ascii=False,indent=2))
    print('Wrote 8 new reports and updated 7 state/budget/evidence documents; historical copies preserved.')
if __name__=='__main__':main()
