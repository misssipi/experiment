# 轻量模型免训练推理增强：定向综述与创新性复核

检索日期2026-12-15，覆盖经典基础及2025—2026公开工作。检索是定向更新，非穷尽系统综述；未作代码复现或独立复验论文成绩。论文中的“小模型”与本项目≤8B操作定义不完全一致，不能直接搬用论文准确率。

## 检索与核验记录

本轮查询包含`small language models training-free reasoning 2026 tool decomposition`、`semantic parsing small language models 2026 verification`、`economic payoff neuro-symbolic 2026`、`adaptive inference small language models reasoning budget`、PAL/PoT/PICARD/XGrammar/CRITIC及模型官方卡。优先arXiv、ACL Anthology、作者模型仓库；二手检索结果只作线索。本轮核实到2026-12-05更新的SLM综述，不能把搜索引擎摘要中的旧统计与新版全文混用。

阅读级别：M=已读HTML方法相关段落；A=官方摘要/元数据；D=部署文档。M不等于完整方法、全部实验、附录、代码均验收。下表注明可据何种证据作结论。

| 工作、年份、来源 | 深度及位置 | 技术与本项目关系 |
|---|---|---|
| Gao等，[PAL: Program-aided Language Models](https://arxiv.org/html/2211.10435v2)，2022预印本/ICML2023，2211.10435 | M，§3，图1—2 | 模型生成程序步骤、解释器求解；无需本项目再训练。计算外移已有，正确程序生成仍是前提；经济多主体结算语义需另验 |
| Chen等，[Program of Thoughts Prompting: Disentangling Computation from Reasoning for Numerical Reasoning Tasks](https://arxiv.org/html/2211.12588v4)，TMLR2023，2211.12588 | M，§2.2—2.3及§3.1 | 语义变量与分步程序，支持数学/金融QA；单纯“分解＋计算器”与其高度重合，不能作为创新 |
| Zhou等，[Least-to-Most Prompting Enables Complex Reasoning in Large Language Models](https://arxiv.org/abs/2205.10625)，2022/ICLR2023 | A | 先分解、再顺序求解；不能声称局部任务链首次。小模型分解器自身可靠性仍需实测 |
| Khot等，[Decomposed Prompting: A Modular Approach for Solving Complex Tasks](https://arxiv.org/abs/2210.02406)，2022/ICLR2023 | A | 模块化子任务与符号函数替换；固定分块/功能拆分应作为强对照 |
| Pan等，[Logic-LM: Empowering Large Language Models with Symbolic Solvers for Faithful Logical Reasoning](https://aclanthology.org/2023.findings-emnlp.248/)，Findings EMNLP2023 | A | 自然语言转符号再求解；本项目B4工程近邻，求解器正确不保证翻译正确 |
| Kirtania等，[LOGIC-LM++: Multi-Step Refinement for Symbolic Formulations](https://aclanthology.org/2024.nlrse-1.6/)，NLRSE2024 | A | 多步符号形式化修正；局部反馈/回退不是独有贡献；源码与完整实验仍待补读 |
| [Divide and Translate: Compositional First-Order Logic Translation and Verification for Complex Logical Reasoning](https://arxiv.org/html/2410.08047v1)，CLOVER，2024预印本 | M，§3.1—3.3及引言方法概述 | 依赖分解、累积翻译、一致性及反解释验证；直接覆盖“语义分解＋验证”重要部分，不能仅换成经济收益宣称创新 |
| Gou等，[CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing](https://arxiv.org/abs/2305.11738)，ICLR2024 | A | 外部工具反馈后修正；本项目需记录反馈来源和误修，不把自评当真值 |
| Scholak等，[PICARD: Parsing Incrementally for Constrained Auto-Regressive Decoding from Language Models](https://aclanthology.org/2021.emnlp-main.779/)，EMNLP2021 | A | 增量解析约束生成；实验含微调T5，不能称论文全流程免训练；约束解码模块本身可在推理期使用 |
| Dong等，[XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models](https://arxiv.org/html/2411.15100v1)，MLSys2025，2411.15100 | M，§3概述/引言算法机制 | 缓存合法token判定、语法约束优化；结构合法已有成熟方法，不能等同规则语义正确；未复验其速度 |
| Snell等，[Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters](https://arxiv.org/abs/2408.03314)，2024预印本 | A | 按难度分配推理预算；原设置包含验证器等条件，不能承诺免训练经济任务也能超过大模型 |
| Rainone、Bakker、Memisevic，[Replacing thinking with tool usage enables reasoning in small language models](https://arxiv.org/html/2507.05065v1)，2025 | M，§3、§4及摘要 | 状态工具/DSL编辑与反馈；明确使用SFT和RLVR，不能作为免训练成功证据，也不能忽略这一强近邻 |
| Srivastava等，[Towards Reasoning Ability of Small Language Models](https://arxiv.org/abs/2502.11569)，2025，v3 | A | ThinkSLM研究规模、训练与压缩；最新版摘要为17基准，检索片段曾为14，本文不混报；提示规模不是唯一解释 |
| Subramanian，[Small Language Models (SLMs) Can Still Pack a Punch: A survey (updated 2026)](https://arxiv.org/abs/2501.05465v3)，2026-12-05版 | A | 宏观路线图；摘要和新版全文范围可能不同，本项目不援引未经全文复核的论文数量 |
| Alomrani等，[Reasoning on a Budget: A Survey of Adaptive and Controllable Test-Time Compute in LLMs](https://arxiv.org/abs/2507.02076)，2025 | A | 固定预算与动态预算分类；本项目应同时做质量匹配和资源匹配 |

## 2026年更近的直接竞争者

| 工作 | 核验深度 | 对创新性及实验设计的影响 |
|---|---|---|
| Yu、Mu、Wu，[PTC-Decoder: Towards Intelligent SLMs on Offline Resource-Constrained Edge Devices](https://arxiv.org/html/2609.30836)，2026-09-25 | M：方法目录、引言、Plan-to-Act/Tool-Constrained Decoder概述；未审源码 | 免训练强制规划与工具名DFA约束已存在。必须加入“统一约束输出＋普通规划”对照；不能把减少输出空间单独作原创 |
| Lee等，[Don’t Adapt Small Language Models for Tools; Adapt Tool Schemas to the Models](https://aclanthology.org/2026.acl-long.948/)，ACL2026 | A，官方作者/摘要/代码入口 | PA-Tool按模型熟悉度改工具schema。简化IR名称/减少输出负担已有直接近邻；本项目需证明超出格式/命名优化 |
| Alkiek、Jurgens、Vydiswaran，[Instruction Retrieval at Inference Time for Small Language Models](https://arxiv.org/abs/2510.13935v3)，2026-09-29修订 | A | 教师编写程序性知识后检索；推理不更新参数，但有教师建库成本。不要把“免训练”当无准备成本；当前不调用教师 |
| Ozdayi、Wadhwa，[Artifact Distillation: Training-Free Transfer from Frontier to Small Language Models](https://arxiv.org/abs/2610.37680)，2026-10-12 | A | 教师产物库支持小模型；“小模型＋外部程序接近大模型”目标本身并不新。后续若用此类对照须隔离开发和测试、计建库成本 |
| Ahmed等，[Parsed, Plausible, Wrong: Output Format Controls Silent Errors in Small-Model Semantic Parsing](https://arxiv.org/abs/2611.17169)，2026-11-12 | A | 训练过的小语义解析器中比较无损编码与静默错误；不是本项目免训练证据。提示短输出不必然更准确，需长度匹配与语义错误率对照 |

这些工作中，只有M级读到的方法机制可作机制重合判断；A类只能确认官方宣称及潜在竞争关系。全部尚无本机复现。PTC-Decoder代码入口为[作者仓库](https://github.com/yuminghui/llm-tool-constrained-decoder)，PA-Tool为[作者仓库](https://github.com/holi-lab/PA-Tool)；入口存在不代表代码已核验。其余源码链接、许可证、完整附录及训练预算需在最终创新性验收前补齐。

## 当前可研究差异及否证条件

不是已有研究完全不涉及经济博弈，而是本轮尚未确认：对≤8B中文模型，基于公开规则证据，把主体—收益项—固定快照—结算顺序构成最小局部接口后，能否在等资源条件下减少“语法合法但语义错”的转换，并改善多主体收益的准确率与资源边界。该问题目前属于领域适配上的可检验机制差异，未确认方法原创。

PAL/PoT覆盖计算外移；Decomposed Prompting/CLOVER覆盖分解与组合翻译；Logic-LM++/CRITIC覆盖反馈修正；PTC-Decoder/PA-Tool/XGrammar覆盖规划及输出结构负担。必须比较固定分块、全局IR、普通执行反馈、仅Schema增强，不能只展示新系统相对Direct的总增益。

若固定分块和统一Schema已解释全部提升，候选降级为工程适配；若局部转换提高但总调用/时间失控，不宣称高效；若语义验证误修抵消获益，删去反馈模块。既有RuleArena/RuleTrek/RuleWeaver/GAMEBoT的规则组合与中间答案近邻关系沿用项目旧审查，不因换小模型清零。最终方法定型前仍需这些近邻的全文、源码及实验协议复核。
