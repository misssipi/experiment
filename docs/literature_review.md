# 专项文献调研：第一轮证据报告

执行日期：2026-12-12（Asia/Shanghai）。这是阶段性审查，不是系统综述完成声明；没有执行任何论文的模型实验。七篇核心 PDF 与 pdftotext 文本已存 references/。下面区分论文陈述、实际阅读和本项目推断。

|工作、作者、出处|已阅读位置与机制|对本项目的意义|
|---|---|---|
|[Logic-LM](https://aclanthology.org/2023.findings-emnlp.248/)，Liangming Pan、Alon Albalak、Xinyi Wang、William Yang Wang；Findings EMNLP 2023，3806–3824|正文框架与 self-refinement、实验设置；自然语言形式化→求解→解释，用求解器报错修正|GameRule-NS 的基础流水线已有先例。执行成功本身不是原文语义正确的证据。|
|[LOGIC-LM++](https://aclanthology.org/2024.nlrse-1.6/)，Shashank Kirtania、Priyanshu Gupta、Arjun Radhakrishna；NLRSE @ ACL 2024，56–63|§3.2–3.3、§4、表1–2：把原问题带入修正，LLM 成对比较新旧形式化并回退|不能把“语义修正＋接受/回退”作为新算法。表1存在无提升和退化，不能仅引用摘要的平均收益。|
|[CLOVER](https://arxiv.org/abs/2410.08047)，Hyun Ryu、Gyeongman Kim、Hyemin S Lee、Eunho Yang；ICLR 2025；本地 v2|§3.1–3.3、算法1、§4、附录 F/G/H 的数据划分、模型及成本：组合 FOL 翻译，多候选等价分组，SAT 找反解释，LLM 根据原文判断解释|最接近的实质先例之一。区分候选的输入＋原文语义判断已经存在；候选分歧不等于错误。依赖结构是句内逻辑结构，不能直接等同于收益更新图。|
|[VERGE](https://arxiv.org/abs/2601.20055)，Vikash Singh、Darion Cassel、Nathaniel Weir、Nick Feng、Sam Bayless；arXiv 2026，本地 v2|§3.3–3.5、§4、附录目录及部分实现说明：等价共识、回译、语义路由、SMT 与软验证、MCS 反馈|原子分解、形式语义共识和错误子集反馈都有重合。可满足/蕴含是在已形式化上下文中判断，不能自动证明原文忠实性。会议归属及官方代码未核实，不采信社交平台录用说法。|
|[Hedge](https://arxiv.org/abs/2612.10817)，Zekai Wu、Yuchen Fang、Xiaodong Chen、Haoran Qiu、Shuhan Liang；2026-12-07，v1 预印本|§2–3、式1–3、实验概述与附录 B–D：依赖概率、风险/成本分配、受漏检界约束的回滚、历史反例回归；附录 B 包含拟合与校准|修复依赖后代、预算验证与反例回归不能宣称原创。其边探测主要判断依赖，不等于收益状态探测；需要校准模型，因此不符合本项目完全免训练的直接采用条件。代码未核实。|
|[PrefRAG](https://aclanthology.org/2026.findings-acl.795/)，Yuyin Zhou、Yongmei Liu；Findings ACL 2026，16193–16208|§3.1–3.2、§4–5、附录 A/B/C 部分：错误类型合成 SemanticPref，偏好案例检索辅助 LLM 判断及修正 Z3 程序|直接覆盖“可执行但语义错误”的动机。离线知识库使用正确程序/偏好，不等于推理时读取当前答案；跨任务改编必须防止检索库污染测试模板。|
|[RuleArena](https://aclanthology.org/2025.acl-long.27/)，Ruiwen Zhou 等；ACL 2025|摘要、§3 标注/难度与局部实验文本；行李费、NBA 交易、税务规则，区分规则应用与运算|任务书的规则识别/计算分解已有强基准先例；本项目应提供博弈交互的控制变量，而非仅更换题材。附录未完整审阅。|

尚不能称为逐页精读：当前是重点方法、实验及相关附录的定向阅读。完整附录、所有提示词和所有执行分支仍须逐项核查，阅读进度见 reproducibility_review.md。

跨领域证据（检索与原文入口核验，除注明外尚未全文精读）：

- [A Survey on Metamorphic Testing](https://eprints.whiterose.ac.uk/110335/1/segura16-tse.pdf)，Segura、Fraser、Sánchez、Ruiz-Cortés，TSE 2016：无需逐输入答案的输出关系是已有测试范式，关系本身的正确性仍是前提。
- [An Analysis and Survey of the Development of Mutation Testing](https://doi.org/10.1109/TSE.2010.62)，Jia、Harman，TSE 2011：用变异衡量测试区分能力已有长期基础，必须处理等价变异和算子偏置。
- [Semantics and Analysis of DMN Decision Tables](https://arxiv.org/abs/1603.07466)，Calvanese 等，BPM 2016：规则重叠、遗漏和命中策略具有成熟形式语义，互斥冲突检测不能单独算创新。
- [Catala: A Programming Language for the Law](https://arxiv.org/abs/2103.03198)，2021：已存在法律/税务的默认规则、例外、依赖重排及编译正确性研究；本轮核对全文结构，深入审阅待续。
- [Marlowe: Implementing and Analysing Financial Contracts on Blockchain](https://doi.org/10.1007/978-3-030-54455-3_35)，Seijas、Nemish、Smith、Thompson，FC 2020：支付 DSL、静态分析和资金性质已有先例；其资金守恒不能直接推广到有外部奖励的博弈。
- [Counterexample Guided Program Repair Using Zero-Shot Learning and MaxSAT-based Fault Localization](https://arxiv.org/abs/2502.07786)，Orvalho、Janota、Manquinho：MaxSAT 定位、程序草图、测试反例指导 LLM 修复；当前核实摘要，方法/代码待查。其测试/参考规格前提与本项目的无当前答案验证不同。

新发现的高优先级竞争线索：

- [Validating Autoformalized Specifications via Contrapuntal Languages](https://arxiv.org/html/2610.30059v1)，2026-10-21：已核对全文结构，方法和变异选择有效性威胁待精读。HTML 中出现 DOI/会议模板占位，不能把模板当发表信息。
- [Beyond LLM Judge: Mechanical Verification for Agentic Autoformalization](https://arxiv.org/html/2610.20573v1)，Anna Mei、Michael R. Douglas，2026-10-14：方法为语义、数值、空真检查；已核对全文入口，机械检查与原文对应方式待审。这意味着“混合机械与神经语义验证”也不能预设为新。

其他长期指令列出的 LORIS、VA-NSF、IDEA、RuAG、RLIE、RuleTrek、RuleWeaver、RGDT-Bench、GLEE、GTBench、GAMEBoT、TMGBench 等尚未逐一核实，不纳入已确认事实，也不推断其不存在。PAL/PoT、Self-Refine、CRITIC 的原始论文及最新替代仍须补充。


## 2026-12-13 本轮更新

新增跨领域定向方法阅读与八问回答见novelty_followup_20261213.md。Fraser/Zeller ISSTA2010覆盖激活、感染、传播和区分断言；CIT与银行/众筹MR都有先例。当前不得把这些通用机制宣称原创。


## 2026-12-13 已授权阶段收尾

新增补读CLOVER verify prompt176行、Logic-LM self_refinement142行及PrefRAG RAGFixer源码调用段，见reproducibility_review.md。最新两篇自动形式化方法/实验定向阅读已补，但完整源码与经济Benchmark候选仍不充分，不宣称系统查重闭环。

## 2026-12-13 用户调整后的第一阶段综述
当前重点已转为规则推理、数值计算、经济博弈与Benchmark。详见benchmark_related_work.md和23列比较矩阵；CGPR专项查重保留为第二阶段材料。GAMEBoT已含程序生成的中间答案；RuleWeaver/RuleTrek已有规则类型/依赖场景与识别评测，不能将这些一般要素作为独有创新。综述尚未验收完成。

## 第一阶段质量方法补充
补充捷径基线与组合泛化方法材料，见benchmark_methods_followup_20261213.md。特别保留“单个弱基线失败不能证无捷径”的限定；不把定向补读当系统综述验收完成。


## 任务书第1项范围验收

国内/国际机构脉络、方法不足、研究目标与路线的定向综合见phase1_literature_synthesis.md；按任务书的定向调研要求可验收完成，不改称穷尽系统综述或全部源码复现。未完成附录、源码/许可与预训练污染核查均单独披露，不影响第一阶段测量目标已经明确。
