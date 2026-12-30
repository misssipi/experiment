# qwen3_4b_baseline_representativeness_v1 OFFLINE COMPLETE / PROPOSAL24 DISABLED / STOP

入口results/qwen3_4b_baseline_representativeness_v1/model_selection_report.md。全Direct Thinking120逻辑记录/114缓存身份/102题ID；T3为42不同ID，不合并面板。T1=8/12、T2=9/12，T3旧筛选10/12、E1=23/24、旧B0=9/12、新D0=11/12；6组Direct缓存复用。近期12非容易随机样本：规则均12.67对全415均10.59，全部复杂结算层但仅4家族；91.67%不代表总体。两轮正确性改变2/12，keep_alive不同，不能估同seed方差。4B保留有条件主要开发候选/强模型参考，1.7B低成本对照；当前优先调整评价覆盖与基线测量，暂停再调贡献提示。提议24道T3六游戏各4、简单/中等/复杂各8，优先未记录响应，部分测试来源需未来执行前明确作为开发曝光；仅题ID方案，无payload/执行器/授权，不立即运行。新增模型/网络/服务0，旧结果hash保全，T2及历史队列仍暂停，等待确认。

---

# qwen3_4b_rule_contribution_v1 ANALYSIS COMPLETE24 / T2 PAUSED / STOP

最新分析授权docs/USER_4B_RULE_CONTRIBUTION_T3_ANALYSIS_DIRECTIVE_20261225.md；入口results/qwen3_4b_rule_contribution_v1/execution_t3_24/analysis/experiment_report.md。新D0=11/12、C1=10/12，修复1/退化2，净−1；T3冻结五项初步工程门均失败，候选不晋级。dictator-g02修复遗漏B税，PD-g06候选把other纳入自身，PG-g04候选Thinking已有正确完整答案却8192截断/空终答。终态重复两侧未确认，C1截断机制Unknown；24份含21正确对照对称全文LLM辅助审查，非独立人工，表格内部使用和认知根因Unknown。输入14148→15876、联合输出47959→76493（+59.50%）；均时比5.637含数小时采样空档，不全归CPU活跃推理；事后排除两道整对仍约1.87倍，不替代主门。24真实attempt1，服务/执行关闭；原结果与冻结hash保留。本轮分析新增模型/网络/服务0，完整48尚未完成，T2的24次NA_PAUSED，历史队列不恢复；完成后停止等待下一步。

---

# qwen3_4b_rule_contribution_v1 AUTHORIZED T3-24 / COLLECTION ONLY / T2 PAUSED

最新明确授权docs/USER_4B_RULE_CONTRIBUTION_T3_EXECUTION_DIRECTIVE_20261225.md。仅运行原冻结12道T3的D0/C1共24次4B新调用，提示/选题/model digest/采样/顺序/8192预算/评价标准不变。原48份候选禁用文件保留，独立执行results/qwen3_4b_rule_contribution_v1/execution_t3_24；实时PROGRESS.md、execution_progress.json及raw pending/received为准。无生成warmup、重试、重放或中途Gold评分，故障即停。24次后关闭专属服务与执行授权；analysis_authorized=false，必须等待用户观测结束后另行要求分析，不自动生成报告。T2对应24次继续暂停，不自动扩大或恢复历史队列。以后按逐题证据检查准确率、漏记/重复、绑定/作用域、正确题退化及成本，不因提示要求贡献表就认定实际使用。启动后Codex结束本轮。

---

# qwen3_4b_rule_contribution_v1 OFFLINE READY48 / T3 FIRST24 DISABLED / T2 PAUSED

最新指令docs/USER_4B_RULE_CONTRIBUTION_OFFLINE_DIRECTIVE_20261225.md；入口results/qwen3_4b_rule_contribution_v1/readiness_report.md，完整冻结study_freeze_manifest.json。整体复用12T2+12T3，D0/C1共48份禁用payload；第一阶段仅计划T3的24次，T2的24次暂停，全部执行/分析授权false。211字符短提示，实际输入每题+144 Token，最大1677，316历史计数校准全过；6模型资产与固定0.40.22二进制核验，权重不加载、tensor数值读取0。历史Stepwise/M2/IR高度重合，定位既有规则检查/贡献账本在4B Thinking的简化复验；独立0.6B显式账本实际条件未定位，近邻原文与来源缺口保留。原最终协议/score_one不变，统一end_to_end_correct主指标；T3净增>=2且零退化、协议/预算与均时<=1.5倍仅初步工程门，T2未执行不得称完整48验收。普通加减/跨主体依赖/整体替换教学例不进入payload。新增模型/网络/服务0，原实验及7927保护文件hash一致；不恢复历史队列，完成后等用户确认。

---

# qwen3_4b_bottleneck_review_v1 OFFLINE COMPLETE / DESIGN ONLY / STOP

2026-12-25离线瓶颈复核完成，入口results/qwen3_4b_bottleneck_review_v1/README.md。316条逻辑4B Thinking响应、302成功缓存身份；旧Direct T2=9/12、T3=10/12，新B0=9/12、O1=8/12。旧E2失败22/24全部到帽空终答，local46/52子调用到帽空终答，不能全归语义。推荐单次编号贡献表思路；当时仅设计、不冻结不执行。模型/网络/服务0，旧结果保全。此段为编码损坏摘要的语义修复，损坏原件保存于下一轮state_history_before。

---

# staged_reasoning_oracle_4b_v1 ANALYSIS COMPLETE24 / STOP

最新指令docs/USER_STAGED_ORACLE_4B_ANALYSIS_DIRECTIVE_20261224.md，入口results/staged_reasoning_oracle_4b_v1/execution24/analysis/experiment_report.md。4B B0=9/12、O1=8/12，修复2/退化3、净−1，未达净增>=3工程门；保存1.7B两组0/12，仅复用不重跑。4B基础能力在本面板明显更强，不等于更善于接受Oracle。O1正确读快照12/12，终态基础项重复1、主体绑定1、后续扣税或分配漏记2；另1份正确O1有已纠正的重复扣费。24新响应含17正确对照全文LLM辅助审查，24旧审查只读对齐，非独立人工；可见错误不等于唯一认知根因。建议4B暂作有CPU预算的小规模主开发模型，Oracle候选不晋级；修订/训练/原生模板和量化误差限制保留。4B输入29823、联合输出102514、调用墙钟3.909小时，约历史1.7B的6.56倍；协议24/24，无截断/空终答。本轮分析新增模型/网络/服务0，采集服务及执行授权已关闭；未开发两阶段方法，未扩大或恢复任何历史暂停队列，等待下一步指令。

---

# staged_reasoning_oracle_4b_v1 AUTHORIZED24 / COLLECTION ONLY / WAIT USER FEEDBACK

最新明确授权docs/USER_STAGED_ORACLE_4B_EXECUTION_DIRECTIVE_20261224.md。仅冻结Qwen3-4B24次新调用；原12题/快照/消息/顺序/seed/采样/评分/净增>=3门不变，1.7B不重跑。独立results/staged_reasoning_oracle_4b_v1/execution24，以PROGRESS.md及raw pending/received为准。实际版本/digest/量化/模板/参数先核验；无生成warmup、重试、重放、中途Gold评分。启动后Codex结束本轮，持久后台采集；24次后服务与授权自动关闭。必须等待用户反馈实验已完成后才分析/生成报告，analysis_authorized=false，不自动分析。两次启动核验失败均为0模型调用并独立封存；运行改用工作区同hash模型镜像及原始logical manifest注册标签，实际模型digest不放宽，权重/模板/参数/payload/采样不变。未来回答基础能力、Oracle额外增益、准确率/错误机制/CPU成本下主开发模型选择三问，保留修订/训练差异限制。所有新增强实验和历史暂停队列不启动。

---

# staged_reasoning_oracle_4b_v1 AUTHORIZED24 / COLLECTION ONLY / WAIT USER FEEDBACK

最新明确授权docs/USER_STAGED_ORACLE_4B_EXECUTION_DIRECTIVE_20261224.md。仅冻结Qwen3-4B24次新调用；原12题/快照/消息/顺序/seed/采样/评分/净增>=3门不变，1.7B不重跑。独立results/staged_reasoning_oracle_4b_v1/execution24，以PROGRESS.md及raw pending/received为准。实际版本/digest/量化/模板/参数先核验；无生成warmup、重试、重放、中途Gold评分。启动后Codex结束本轮，持久后台采集；24次后服务与授权自动关闭。必须等待用户反馈实验已完成后才分析/生成报告，analysis_authorized=false，不自动分析。原缓存访问失败发生在0模型调用时并独立封存；运行改用工作区同hash模型镜像，仅物理存储路径变化，模型/payload/采样不变。未来回答基础能力、Oracle额外增益、准确率/错误机制/CPU成本下主开发模型选择三问，保留修订/训练差异限制。所有新增强实验和历史暂停队列不启动。

---

# staged_reasoning_oracle_4b_v1 AUTHORIZED24 / COLLECTION ONLY / WAIT USER FEEDBACK

最新明确授权docs/USER_STAGED_ORACLE_4B_EXECUTION_DIRECTIVE_20261224.md。仅冻结Qwen3-4B24次新调用；原12题/快照/消息/顺序/seed/采样/评分/净增>=3门不变，1.7B不重跑。独立results/staged_reasoning_oracle_4b_v1/execution24，以PROGRESS.md及raw pending/received为准。实际版本/digest/量化/模板/参数先核验；无生成warmup、重试、重放、中途Gold评分。启动后Codex结束本轮，持久后台采集；24次后服务与授权自动关闭。必须等待用户反馈实验已完成后才分析/生成报告，analysis_authorized=false，不自动分析。未来回答基础能力、Oracle额外增益、准确率/错误机制/CPU成本下主开发模型选择三问，保留修订/训练差异限制。所有新增强实验和历史暂停队列不启动。

---

# staged_reasoning_oracle_4b_v1 OFFLINE READY /24 INFERENCE DISABLED

最新指令docs/USER_STAGED_ORACLE_4B_OFFLINE_DIRECTIVE_20261224.md；入口results/staged_reasoning_oracle_4b_v1/readiness_report.md。原Oracle12题/快照/B0O1消息/顺序/协议/评分/净增>=3门逐字复用，24请求只换model。1.7B已有0/12与0/12仅读对照，不重跑。实际4B为Thinking2507、Q4_K_M、digest359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7；6资产hash与固定0.40.22二进制核验。原seed/采样/16384/8192/CPU8不变，修订与原生模板差异不得全归参数规模。292历史输入校准、8离线测试通过，输入14148/15675最大1664。24次历史时间主代理2.27小时，压力3.41—4.55小时，非实测保证。基线与Oracle额外增益分开，保留天花板/量化/单seed/曝光限制。新增模型/网络/服务0，offline_ready=true，enabled/readiness/execution_authorized=false。等待用户确认；不扩展方法/样本、不恢复历史暂停队列。

---

# staged_reasoning_oracle_v1 ANALYSIS COMPLETE24 / WAIT NEXT CONFIRMATION

最新授权docs/USER_STAGED_ORACLE_EXECUTION_DIRECTIVE_20261224.md；入口results/staged_reasoning_oracle_v1/execution24/analysis/experiment_report.md。B0 0/12（0.00%），O1 0/12（0.00%）。修复0、退化0，净增+0题（+0.00个百分点）；双对0、双错12。工程门未通过，只作Oracle诊断非可部署成绩/统计显著性。24真实新调用、无重试重放warmup；全部24对称全文LLM辅助审查非独立人工，本批整题正确对照0份，因果Unknown。原候选/raw/历史hash保留，服务停止、执行授权关闭；分析新增调用/网络/服务0。完成后停止等用户下一步确认，不启动真实两阶段、不恢复任何历史暂停队列或旧增强迭代。

---

# staged_reasoning_oracle_v1 AUTHORIZED24 / COLLECT THEN ANALYZE

用户已审12对提示并明确授权冻结24次执行和完成后分析，最新指令docs/USER_STAGED_ORACLE_EXECUTION_DIRECTIVE_20261224.md。候选原件/hash保持，独立execution24执行；选题/快照/payload/digest/采样/seed20261216/顺序/净增>=3及协议门不变。无生成warmup、重试、重放和中途Gold评分。以execution24/PROGRESS.md及raw pending/received为准。采集结束关闭服务与授权，再全部24份对称全文审查及配对分析。完成即停，真实两阶段及历史暂停队列不启动。

---

# staged_reasoning_oracle_v1 OFFLINE READY /24 INFERENCE DISABLED

最新指令docs/USER_STAGED_ORACLE_OFFLINE_DIRECTIVE_20261224.md。暂停动态Few-shot、原子规则知识检索及示例干扰抑制迭代。入口results/staged_reasoning_oracle_v1/readiness_report.md。按公开结构从48道既有T3筛21适用并选12题，六博弈各2、五类后续结构；无历史正确率/响应选题。固定base快照四路核验，108基础状态/8测试/216词表校准通过；LLM辅助审查非独立人工。先冻结选题/Oracle/payload，再独立参考审查，完整快照即完整答案0，部分不变主体分量限制保留。B0/O1共24禁用请求、先后6/6，原digest/seed20261216/采样/Thinking/协议。O1净增>=3且无新增协议问题仅暂定积极工程信号，非显著性/可部署算法成绩；真实两阶段另行准备验证。输入14148/15675、最大1664；实际效果/输出/耗时NA。历史hash保留，新增调用/网络/服务0，offline_ready=true而enabled/readiness/execution_authorized=false。等用户确认；所有旧暂停队列不恢复。

---

# atomic_rule_knowledge_v11 ANALYSIS COMPLETE72 / NO EXPANSION

最新指令docs/USER_ATOMIC72_ANALYSIS_DIRECTIVE_20261224.md。入口results/atomic_rule_knowledge_v11/execution72/analysis_final/experiment_report.md。72真实调用已完整关闭；B0/B1/M全24题5/6/4，增强20题4/5/3，弃配4题1/1/1。M-B0修复1/退化2，M-B1修复2/退化4；M须至少8/24而仅4，新增1次8192截断/空终答，当前候选扩大No-Go。72份含正确对照对称全文LLM辅助审查，非独立人工；16份M错误可见已表示步骤未执行/组合，阈值别名歧义、基础算法未展开与执行遗漏分开，因果Unknown。未暴露复制NA非0，弃配同输入差异不归因知识。实际输入26203/68172/34454，联合输出35500/41916/35234，均时71.49/121.18/83.44秒；独立Thinking Token NA。raw/候选/原统计门及历史hash保留，分析新增模型/网络/服务0；执行授权关闭，旧144、384、4B、64及付费队列不恢复，等待下一步指令。

---

# atomic_rule_knowledge_v11 AUTHORIZED72 / COLLECTION ONLY

最新明确授权docs/USER_ATOMIC_EXECUTION_DIRECTIVE_20261224.md。exclusive两字段有限修订，原版/hash保留，仅2份M payload变化，70份不变。原24题、B0/B1/M、seed20261216、模型/采样/顺序与工程门不变；保留独裁者4题弃配。12个实际检索单元有限LLM辅助检查非独立人工。独立执行results/atomic_rule_knowledge_v11/execution72；以raw pending/received及PROGRESS.md为准。仅72新调用，无重试/重放/生成warmup/中途Gold评分；完成后关闭服务及授权，等待用户报告指令再分析all24/enhanced20/abstain4，不将弃配响应差异归因知识。启动后Codex结束本轮，旧144、384、4B、64及付费队列不启动。

---

# atomic_rule_knowledge_v1 OFFLINE COMPLETE / 72 INFERENCE DISABLED

最新指令docs/USER_ATOMIC_RULE_KNOWLEDGE_OFFLINE_DIRECTIVE_20261223.md。入口results/atomic_rule_knowledge_v1/readiness_and_research_decision.md。16局部知识单元与60公开契约先冻结；360源状态、144源例、252独立局部核算、15测试及216词表校准通过，LLM辅助审查非独立人工。其余24道T3每博弈4题，B0/B1原108加F2两例/M最多3单元，共72禁用payload，seed20261216。20题实际知识暴露，独裁者4题保守弃配且M=B0同文；完整契约匹配不能泛化任意改写。首轮弃配及重复约束句适配保留，开发面板与历史曝光限制继承。静态输入B0/B1/M总26203/68172/34424，7133历史路径hash不变。新增模型调用、网络与服务0，enabled/readiness/execution_authorized=false，仅offline_ready=true。可在接受弃配限制后考虑小规模验证，等待用户确认；旧144、384、4B、64及付费队列保持关闭。

---

# abstract_fewshot_v11 TOP1 EXECUTION COMPLETE48/48

完成UTC 2026-12-23T12:14:03.629753+00:00。原始Top-1 5/24，抽象Top-1 6/24；修复4/退化3，单seed20261216/单重复、24T3共享规则族开发比较，不是48独立题，不是历史两例G1复现。报告results/abstract_fewshot_v11/execution48/analysis/experiment_report.md，逐题评分/对称全文证据/机制Unknown/缓存与Token/耗时/研究决策同目录。48真实本地调用，无重试重放及生成warmup；专属服务停止、执行授权关闭。LLM辅助审查非独立人工，未暴露复制指标NA非0；不因删除数值编号判干扰已解决，知识表示缺失与执行遗漏分开。未验证创新。其余旧48、锚定144、384、4B、64及付费队列均未启动，等待用户确认。

---

# abstract_fewshot_v11 TOP1 EXECUTION AUTHORIZED48

最新用户授权docs/USER_ABSTRACT_TOP1_EXECUTION_DIRECTIVE_20261223.md。仅冻结Top-1两组48次，24T3/每组1例/共同seed20261216/原平衡顺序/原模型及采样不变。候选保持原样禁用，独立执行授权在results/abstract_fewshot_v11/execution48。实时PROGRESS.md及execution_progress.json，以raw pending/received为准。无生成warmup、重试、重放或中途Gold评分；48齐全且worker退出、服务关闭后评分和对称全文审查，Unknown与未暴露复制NA保留。不以删除数值/编号证明干扰已解决。其余旧48、锚定144、384、4B、64与付费队列关闭。

---

# abstract_fewshot_v11 BRANCH REVIEW / TOP1-48 DISABLED

最新有限核查指令docs/USER_ABSTRACT_BRANCH_REVIEW_DIRECTIVE_20261223.md。旧V1两例48次不启动，锚定剩余144仍暂停。入口results/abstract_fewshot_v11/branch_revision_report.md；24题表pair_branch_review24.md、逐例原文与修订渲染pair_comparison_packet.md。

原F2 Top-2中13/24有源路径差异：8外层条件（含2覆盖替代）、1内部贡献零分支、4拍卖并列/极值；全部保留。拍卖获胜者均A，不称赢家改变。其余11/24同分支、数值变体，允许抽象同文；24对实际复用12组源例对（7不同/5相同）。V1通用规则仍保留，V1.1加入源实例适用的符号条件和分支推演；去状态数值、编号、代入与最终数值，保留语义常量0/1/2、公式、归属、依赖和结算顺序。只修订实际24条T3源例，不改原108库或其余84条渲染。

建议新Top-1原始/对应分支抽象两组各1例，共48禁用payload；沿用原F2第一名不重排、原24题、seed20261216与原平衡顺序12/12（每博弈2/2）、原模型/采样/输出/评分。新鲜一例基线不等同历史两例G1，不复用旧响应；不另加新的两例实验。

436源状态检查（218适用/218不适用）、10单元测试与216分词校准通过；新48最大输入2728，预算全过，J0/J1总输入47167/47268，不主张更短。7226旧路径与V1封存49路径hash一致。LLM辅助源语义审查非独立人工，模型效果与创新未知，覆盖不增加。对称全文审查保留Unknown，未暴露的复制检测记NA非0，并检查源符号条件被误当目标事实。新增模型调用/网络/服务0。

candidate enabled=false/readiness=false/execution_authorized=false，等待用户确认；旧48、锚定144、384、4B、64及付费队列均不启动。

---

# abstract_fewshot_v1 OFFLINE CANDIDATE /48 INFERENCE DISABLED

最新用户指令docs/USER_ABSTRACT_FEWSHOT_OFFLINE_DIRECTIVE_20261223.md。已接受锚定48负向阶段结果，剩余144继续暂停。新入口results/abstract_fewshot_v1/abstraction_feasibility_and_readiness.md，六博弈对照six_game_original_abstract_comparison.md。

原108库保持；从43语义角色/870条既有符号claims生成108抽象渲染，14个T3源契约。去R编号、状态赋值、数值代入与结果/具体终答，保留源条款、语义名、条件、公式、主体、依赖、固定快照及常量0/1/2和通用答案类型。所有分支保留，不以源active筛选。108源答案/事件/独立闭式检查通过，226源族反事实真/假分支通过；13离线单元测试与20项检查通过。14族审查为LLM辅助，非独立人工，不是模型效果验证。

24题与F2两示例ID/顺序复用，只换示例user message；H0原始/H1抽象，各24，seed20261216，共48禁用payload。顺序12/12，每博弈2/2，每题两请求相邻。原系统、目标、模型/Thinking/采样/输出协议不变，不加锚定检查/账本/反思或检索模块。

必须保留限制：36条源T3收敛14种抽象文本，实际F2取24不同ID/12种契约，24/24对两份抽象文本完全相同，仍依约保留2槽、不去重或补取。结构覆盖不增加，原库缺失的税补/再分配/整体替换/跨主体操作仍缺。格式/顺序/全分支/长度共同改变，不主张单一机制因果或创新。

删除具体答案/状态/ID后，对应复制检测H1记NA_NOT_EXPOSED_NOT_ZERO，不能计0称已解决；主机制比较目标不适用操作、输入/主体绑定、条件/结算及新增错误，48两侧含正确对照全文审查，Unknown保留。

静态输入H0总68458、H1总63207（约少7.67%），20题降4题增，逐题差−472至+474，最大4075；216校准一致、预算通过，仅词表元数据、0tensor/权重/服务。本轮新增模型调用0、网络0；7177条旧路径hash不变。candidate enabled=false/readiness=false/execution_authorized=false，等待用户明确确认；不恢复锚定144、384、4B、64或付费队列。

---

# target_anchor_pilot_v1 PARTIAL48 ANALYSIS COMPLETE / REMAINING144 DISABLED

最新指令docs/USER_TARGET_ANCHOR48_ANALYSIS_DIRECTIVE_20261223.md：用户在48次暂停后明确要求先做本批分析，覆盖此前等待完整192再读Gold的条件。入口results/target_anchor_pilot_v1/analysis48_v1/partial48_experiment_report.md。

本批seed20261216、重复1、24题两方法，原G1 8/24（33.33%）、锚定6/24（25.00%）；2修复4退化、4双对14双错，差−8.33个百分点，题簇95%区间[−25.00,+4.17]pp。两侧协议各24/24，无截断。完整192终点未完成；两个seed差异与同seed重复一致性NA，不将48响应当48道独立题。

48份均对称全文LLM辅助复核（非独立人工），8份与此前已审原文逐字一致且目标/示例相同，复用证明另存；其余40份阅读全文。可见状态/数值/示例结算操作串用8→5，示例独有编号用于目标18→15；明确直接采纳示例终答0→1。复制Unknown错误响应12/16，不能将相等指纹4→3叫复制已减少。完整正确目标终答再被完整示例终答替换本批未确证，不称已消除。标签可重叠，含正确对照的非致命轨迹错误。

候选输入每题+67 Token，联合输出39696→21808、平均墙钟120.85→63.91秒；独立Thinking Token仍NA。原G1先运行21对、候选先3对，过滤子集保留冻结相对顺序但自身不平衡；记录实际cache，不作缓存/时间因果归因。历史同payload G1的11→8仅作跨运行诊断，不充当冻结重复2。

当前候选不据本批晋级、不替代原G1，原G1仅候选基线；完整192门槛待定，不作完整实验最终No-Go，不挑seed或按结果修提示。剩余144仍冻结禁用，不自动恢复；原384/4B/64及旧付费队列关闭。原48 raw/配置/哈希不改，89直接保护路径与6770历史路径一致。语义复核、评分及研究决策均独立sidecar，新增实验模型调用0、网络0、服务启动0。共享规则族/近重复、曝光开发集、小样本与单次运行限制保留，无独立最终验证或创新结论。

---

# target_anchor_pilot_v1 PAUSED48 / REMAINING144 DISABLED

本批48真实调用完成：seed20261216/重复1，24题两方法；服务与执行授权关闭，剩余144冻结任务保留且不自动恢复。入口results/target_anchor_pilot_v1/execution192/PROGRESS.md及pause_receipt.json。本批无中途Gold评分或机制结论；全部raw/Thinking/终答/缓存/顺序/hash保留。旧384/4B/64和付费队列未启动。

---

# target_anchor_pilot_v1 AUTHORIZED48 / PAUSE WITH144 REMAINING

最新指令docs/USER_TARGET_ANCHOR_EXECUTION_DIRECTIVE_20261223.md：只运行seed20261216/重复1的24题两方法共48次真实调用，随后关闭服务和授权。原192设计、108库/F2/题面/payload参数保留；按原清单相对顺序筛选本批，剩余144单独封存且不自动恢复。实时文件results/target_anchor_pilot_v1/execution192/PROGRESS.md及execution_progress.json；以raw pending/received为准。完整192未齐全，不做中途Gold分析。启动后Codex结束工作，由持久后台执行。旧384/4B/64及付费队列关闭。

---

# 2026-12-23 coverage_mechanism_review_v1 OFFLINE COMPLETE / NEW INFERENCE DISABLED

最新用户指令docs/USER_COVERAGE_MECHANISM_OFFLINE_DIRECTIVE_20261223.md。入口results/coverage_mechanism_review_v1/mechanism_analysis_report.md。固定144覆盖库与F3暂缓，原108库+F2的G1仅为候选基线；旧96次准确率/评分不改。

G1/G2/G3共72份统一宽筛，38份疑似全部闭合，加其他退化/正确对照共48份全文LLM辅助复核（非独立人工），覆盖全部14份跨博弈响应和7道退化两端；其余11错/13对未追加完整语义结论。原20份完整示例答案相等：7明确终答采纳、8状态/数值串用、5其他错误且复制Unknown；3份出现完整正确目标候选后改示例答案，仅2目标且含同message重复，不证明稳定正确理解。补充发现5份非完整答案相等的来源串用。

G1→G2七退化中3题实际payload/seed/options完全相同（auction-g07、PD-g07、ultimatum-g01），不能算扩库改变提示造成；另4题换示例，仍不能将单次差异作因果。原G2/G3同payload17题的2修复1退化也不归为F3收益。跨博弈14响应全错、同博弈58响应20对；长提示/复杂度/来源混杂，只作描述关联，正确对照完整保留。

证据支持离线准备单一边界标记+目标范围声明候选，原108库、F2两个示例ID/顺序、系统提示、输出协议和评分不变；不加账本/反思/检索改造。候选每题+67输入Token、最大4142，词表元数据校准96/96；无权重加载或服务。

待用户另行确认的建议为24题×原G1/候选×两个共同seed(20261216、20261223)×每seed两重复=192调用，题内8格顺序平衡、以24题为分析簇。仅两个seed各一次的96设计不能估计同seed波动。当前proposal enabled=false、execution_authorized=false；没有新执行器，未获新调用授权，不复用旧96授权。

本轮模型调用0、网络0、服务启动0；190保护源、原冻结manifest和6535历史结果hash保持。全部原始响应/评分保留，语义笔记独立sidecar。原384、4B、64控制及付费队列仍关闭，等待用户下一步。共享规则族、已曝光开发集、小样本、额外提示Token和近重复限制保留，无独立最终验证/创新结论。

---

# coverage_fewshot_v1 EXECUTION COMPLETE 96/96

Completed UTC: 2026-12-22T14:19:21.431422+00:00

96/96真实本地调用，24道T3、六博弈各4题；原主要口径不变。共享规则模板、开发集、样本少、长度/库容量/数字分布与IDF差异保留；无独立最终测试或创新结论。Thinking独立Token为NA。

G0: 5/24 (20.83%)；G1: 11/24 (45.83%)；G2: 4/24 (16.67%)；G3: 5/24 (20.83%)。

入口results/coverage_fewshot_v1/execution96/coverage_pilot_experiment_report.md；研究决策、逐题评分、全量错误证据与17/6/1诊断在同目录。本轮96调用、无重放；服务已停止，授权已关闭，原384/4B/64控制未启动。语义原因仅观察差异/金额假设指纹，NOT_REVIEWED不冒充完整根因归因。

---

# coverage_fewshot_v1 96-CALL EXECUTION AUTHORIZED

最新授权docs/USER_COVERAGE_EXECUTION_DIRECTIVE_20261222.md：用户明确确认原冻结96次本地预实验立即执行，不重复申请。候选文件保留，独立执行授权位于results/coverage_fewshot_v1/execution96。进度与raw pending/received为准，不提前称完成。

原24题/144库/G0—G3/payload/17-6-1分层与评价不变。无修复重试、不自动重放；96齐全且worker退出、服务关闭后独立评分。原384、4B、64控制及旧付费队列仍关闭。

---

# 2026-12-22 coverage_fewshot_v1 CONTRAST ADDENDUM

Entry: results/coverage_fewshot_v1/retrieval_contrast_addendum.md

# 冻结补充：G2/G3方法区分度

固定24题中，G2/G3有17题完整payload相同；6题更换示例集合，1题仅示例顺序不同。因此，结构检索额外收益的实际提示差异只在7题存在，不能把24题全部称为24个不同提示的机制比较。

按用户要求保留四组96次预实验任务，包括这些相同payload；本轮不自动合并调用、不改选题、不扩大示例库、不调权重。将来即便执行，同payload任务也是同方法输入的重复，不能把其输出差异直接归为F3效果；采样seed相同也不把未来实际响应预先假定为完全一致。

G2−G1仍是本轮主要库增强比较。G3−G2应报告完整24题的固定主口径，同时把6道集合变化、1道仅顺序变化和17道相同payload作预先标记的诊断分层；后者样本过少，不作独立确认性检验。不能观察结果后挑7题改写主要终点。

本补充不修改已封存的主清单、payload、配置或研究决策。独立sidecar manifest绑定主freeze_manifest及任务文件hash。整体候选仍禁用，等待用户审阅示例及明确确认。


---

# 2026-12-22 coverage_fewshot_v1 OFFLINE COVERAGE BANK / 96-JOB PILOT DISABLED

Directive: docs/USER_COVERAGE_BANK_OFFLINE_DIRECTIVE_20261222.md
Entry: results/coverage_fewshot_v1/research_decision_and_readiness.md

# 规则结构覆盖Few-shot：离线交付与下一步

已接受structure_retrieval_v11的No-Go，原384次保持不执行。本轮交付36条新T3示例，原108条完整保留，扩充库144条；增加9类原T3库缺失的操作，新增入库规则文本集合20组，均来自既有规则族，不主张创新。既有互斥/局部替代与基础记账另列矩阵，不把它们混成新结构。

新例覆盖预定条件成立/不成立、零接收者、整体覆盖、税补次序和跨主体正/零收益。三路参考及逐条规则/数值/来源检查通过；17项离线检查通过。推理审查为LLM辅助、非独立人工。审查包：new_reasoning_review_packet.md，逐行证据：new_example_verification.jsonl。

从原48道T3以固定公开结构分层选24题，每游戏4题。新库构建进程禁止打开目标面板/参考，之后单独进程选题和检索，没有按正确率或预期收益挑题。所列历史公开清单的规则+状态、ID及组重合0；但36/36示例共享面板源模板且规则集合近重复1.0，必须保留开发集/共享规则族解释。

按V1.1同一保守条款标准，所选24题中完整同契约候选由3题增至15题，原21题明确缺操作的标记被消除，仍有9题完整同契约匹配Unknown。跨博弈某操作出现不等于每题都有完备示范，也不说明检索实际选中或模型会改善；完整记录见panel_structural_support_before_after.jsonl。

G0无示例，G1原库F2，G2扩充库F2，G3扩充库F3 V1.1；每题2例（G0为0）、同模型同采样同输出协议。96份payload/选择/平衡顺序已冻结为禁用候选。静态输入最大5563 Token，全通过预算；API预计0元，耗时代理2.29小时，压力3.43—4.57小时。

下一步只等待用户审阅新增示例与确认96次预实验。覆盖增加是已验证的库属性，模型效果和结构检索额外收益均未知，示例长度、库容量及IDF变化均是解释限制。当前enabled=false，不启动任何推理，不恢复384、4B或64记账控制。


User accepted V1.1 No-Go. The old 384-job study remains disabled. New 96-job pilot is NOT authorized for inference yet. New source-example seed and panel/order seed: 2026122203; model sampling seed remains 20261216.
Additional interpretation limits: new examples also change numerical distributions and explanation detail; library coverage alone is not isolated from these changes by G2-G1.

---

# 2026-12-22 structure_retrieval_v11 LIMITED REVIEW / FORMAL NO-GO

Directive: docs/USER_STRUCTURE_RETRIEVAL_V11_DIRECTIVE_20261222.md
Entry: results/structure_retrieval_v11/readiness_and_research_decision.md

# V1.1候选实验就绪报告

结论：工程候选已封存，正式No-Go。建议暂缓当前固定库下的规则结构感知检索路线；既不直接沿用原F3进入384推理，也不以V1.1替代后立即开跑。修订代码保留用于复核，下一步等待用户决定是否接受覆盖限制或另立有限示例覆盖任务，本轮不自动扩大库、不继续调参。

依据是：关键T3中54/60缺少必要操作示范；V1.1对F2未出现T3改善，条款标准下12退化/47持平/1 Unknown；全132题仅9改善而22退化，原79未变化对照出现6退化。该受限审查不证明路线普遍无效，也不预言模型准确率；足以说明当前没有可靠的正向进入依据。20项工程/词法/范围检查通过不能替代语义验收。

原96题逐字保留，不新增样本，F0—F3框架、原评价指标/统计/决策门与调用数量384保持。题目和方法顺序不变，F0/F1/F2的288份任务完全一致，仅31份F3任务payload更新；剩余F3未变。模型digest、Thinking、原采样与输出协议/score_one不变，示例数2、同任务筛选及输入帽一致，未按历史正确率调权重。

分词仅加载原GGUF词表元数据，108示例+108历史请求计数216/216再次校准一致，无模型权重/tensor读取、无服务。384份静态输入最大4075 Token，全部加8192输出与256余量通过16384。分组输入统计：{'F0': {'min': 551, 'median': 1055.5, 'max': 1533, 'total': 100992}, 'F1': {'min': 1751, 'median': 2600.0, 'max': 3940, 'total': 251594}, 'F2': {'min': 1340, 'median': 2559.5, 'max': 4075, 'total': 249602}, 'F3': {'min': 1275, 'median': 2675.0, 'max': 4075, 'total': 255992}}。F3相对V1输入差：{'min': -1636, 'median': 0.0, 'max': 240}。新执行实际Token尚不存在。

API预计0元；旧分任务耗时代理仍约6.92小时，压力10.38—13.84小时，未因Token减少就宣称耗时会同比减少。新复杂题与示例变化使时间不确定，电费Unknown。

数据隔离：V1.1公共96题与V1 SHA256相同；参考仍封存在V1/offline_reference/gold.jsonl，当前只通过整体V1保全hash读取字节，不解析其答案。公共检索和复核程序没有目标Gold、历史正确率或隐藏模板接口，payload最终题面仅六个公开键。推理worker未启动，未声称OS级隔离。原面板的模板复用/近重复/历史2419曝光限制全部继承，不称新独立测试。

V1目录全部文件与其封存源代码等45条路径hash一致；V1.1另行封存。enabled=false/readiness=false。模型调用0、网络0、服务启动0；384推理、4B、64记账控制和旧付费队列均未运行。等待用户明确确认。


Priority 53 V1.1 vs F2: {"regressed": 16, "improved": 9, "tie": 17, "Unknown": 11}
Review type: LLM-authored public-clause rubric, deterministically applied with evidence; NOT independent human validation. All 132 existing questions reviewed; no panel expansion.

---

# 2026-12-22 structure_retrieval_v1 OFFLINE PREPARATION / EXECUTION DISABLED

Directive: docs/USER_STRUCTURE_RETRIEVAL_OFFLINE_DIRECTIVE_20261222.md
Entry: results/structure_retrieval_v1/research_decision.md

# 本轮综合结论与研究决策

完成108条独立标签候选库、公开题面特征与F3实现、132题选例清单、全部12道T3的36份响应审查、新96题及独立参考、384份禁用payload和冻结方案。旧108响应及旧库/配置等1143文件哈希一致；本轮模型调用0、服务启动0、网络0、付费0，不动M2负结果及64记账控制未执行状态。

集合变化为原36题12/36，新96题41/96；不是质量改善率。T3辅助语义比较10持平（示例相同）、2 Unknown，尚无独立人工结论；其余120语义比较待审。T3配对{'repair': 2, 'stable_error': 4, 'regression': 3, 'stable_correct': 3}，新发现包括示例终答复制、offer数值混用及正确终答中的规则编号/候选混淆。F3仍可能保留或引入错误匹配，不预测修复。

提取器可通过有限词法/蜕变fixture，但仍不识别细粒度结算次序、条件逻辑差异及精确当前激活范围。标签是可审候选，部分实际执行结构Unknown。新96题无公开清单中的完整题面/状态重合，模板复用与历史曝光保留，不称最终独立测试。

384份静态输入最大4234 Token、全部容量通过（词表分词，216历史计数校准一致，无权重加载）；384调用本地费用0元API，约6.92小时的历史代理情景。当前结论为准备材料已封存但正式No-Go：语义标签/匹配审查及关键提取边界未验收。只允许离线继续复核；等待用户明确确认后再决定修订候选或开展受控推理，当前不启动384、4B、训练、付费队列或64记账控制。该成熟TF-IDF/Jaccard组合仅为领域候选，不主张创新或有效。

复现顺序：python scripts/prepare_structure_retrieval.py --generate（独立参考进程）；python scripts/prepare_structure_retrieval.py（公开检索/禁用计划）；python scripts/tokenize_structure_offline.py（只读GGUF词表）；python -m unittest discover -s tests -p test_structure_retrieval.py -v；python scripts/report_structure_retrieval.py。使用项目现有Python3.14绝对路径；封存后仅在新目录验证重建，不覆盖本轮产物。


Validation: 16 offline checks passed, including two explicit known-blind-spot characterizations. Static input calibration: 216/216. Human semantic validation pending.

---

# 2026-12-22 Few-shot V2.1预实验108调用完成

本轮108/108真实本地调用、0答案修复/重试；P0/P1/P2共享36开发题。独立Thinking Token不可取得，记录联合输出Token和Thinking字符数。语义审查为LLM辅助，非独立人工。示例去重36条全部六博弈v0；P1/P2长度不同；开发预实验、非独立最终测试，样本与模板少，近重复和历史曝光保留。M2负结果及64记账控制未执行状态不变。

P0: 17/36, Core 47.22%；P1: 16/36, Core 44.44%；P2: 22/36, Core 61.11%。

入口results/fewshot_pilot_v21/fewshot_pilot_experiment_report.md；配对、错误及决策报告同目录。错误根因尚未完整语义归因，NOT_REVIEWED明确保留；没有自动启动检索增强。完整运行原始响应和评分已保存。

---

# 2026-12-22 Few-shot V2.1已获授权并实际运行

最新指令docs/USER_FEWSHOT_EXECUTION_DIRECTIVE_20261222.md：用户已接受V2.1并明确授权108次正式本地调用，无需再次确认。最终冻结记录results/fewshot_pilot_v21/final_freeze_manifest.json，含V2.1库、36题、原F2结果/顺序、108份payload、原配置/模板及评分代码哈希。candidate旧状态保留为历史，不应据旧PENDING重复要求授权。

独立Ollama0.40.22运行于127.0.0.1:11435，模型digest、GGUF、模板和参数核验；原Qwen3:1.7b Q4_K_M Thinking ON，CPU num_gpu0/num_thread8、seed20261216、原采样/16384上下文/8192输出。P0/P1/P2各36，P1/P2同两个示例ID/题面/答案/顺序，实际36例全v0的覆盖局限保留。4项新离线工程fixture测试通过，涵盖同示例/配置、协议失败计错、配对修复退化统计、worker禁止Gold和其他网络。

supervisor和worker已实际启动，实时PID/接收数量以launch_receipt.json、active_worker.json及execution_progress.json为准。首个P0响应已保存；当前进行采集，不在途中分析Gold或调设置。每条预先写pending、收到完整响应后结算为received，保存Thinking、Token/耗时和原始payload，失败/未决禁止自动重放，答案/格式失败保留。暂停仅创建本目录pause.requested，在请求边界生效；不改旧队列停止门。

108齐全且worker退出后，独立离线分析程序读取36开发参考，生成总体/分任务/Core/游戏/配对/错误与成本及研究决策。结束后关闭服务与本轮执行开关，不自动启动下一阶段检索。当前不能将运行中清单称完成，不预测准确率。付费API0、余额GET0、训练0、4B0，M2负结果及64记账控制待独立人工门状态不变。

---

# 2026-12-22 Few-shot V2.1条件表达候选已准备，待用户确认

最新指令摘要docs/USER_FEWSHOT_V21_REVIEW_DIRECTIVE_20261222.md。用户报告已对V2实际36例及九个重点差异完成LLM辅助语义审查，认为未见所述范围内实质错误；不能记为独立人工审查通过。用户要求先展示局部修订、确认后最终冻结再启动原108调用，因此本轮仅离线修订，执行尚未生效。

交付results/fewshot_feasibility_v21/：fewshot_example_bank_v21.jsonl、逐句fewshot_condition_revision_diff.md、验证/逐句证据、Token复测、36实际示例复核、semantic_review_record.json和108份pilot_jobs_candidate.jsonl。仅将条件语句改成“当前…；本规则要求…。当前状态满足/不满足触发条件”；66/108示例共135句话修改，实际36例中18例受影响。题面、答案、ID/顺序、claims、event_trace、标签和来源均不变，其他推理句子不改。1883项旧文件hash一致，V1/V2及既有冻结清单完整保留。

108条确定性重验通过，19项相关测试通过（V1六项、V2七项、V2.1六项）。108候选任务与原运行顺序相同，P0/P1 payload不变，仅18份P2 payload因条件表达而修改。全部实际示例仍为六博弈v0基础模板，不能推广为复杂结算示例效果。最大输入2823 Token，8192输出帽与256保守余量均未超16384；P2相对V2增量0—84、中位7 Token。模型digest/量化/Ollama/Thinking/采样/输出协议与原计划不变。

candidate_manifest状态REVIEW_CANDIDATE_NOT_FINAL_FREEZE、enabled=false；最终确认PENDING。收到用户对本次修订的确认后，最终冻结确认哈希并按原P0/P1/P2共108正常调用执行，不重复申请同一额度；此前不启动模型。后续须保存原始响应、配对结果、三任务与Core、Token/耗时及有证据的错误分析，完成预实验即停，不自动进入检索方法阶段。

本轮模型生成0、付费API0、余额GET0、训练0、4B0，只有无warmup/生成的本地分词，进程已停止。M2负结果及固定M2/消融暂缓保留；64记账控制仍未执行，其独立人工复核门未被LLM辅助审查替代。

---

# 2026-12-22 Few-shot V2表达优化与人工审查准备完成（不执行）

最新指令摘要docs/USER_FEWSHOT_V2_DIRECTIVE_20261222.md。入口results/fewshot_feasibility_v2/fewshot_pilot_readiness_report.md；V2库同目录fewshot_example_bank_v2.jsonl，保留108条、原ID/题面/规则/状态/答案/来源/标签/verification.claims/event_trace，仅改推理和新增render_version。V1原文件SHA256 f5c6ef8355b7f4b5ae73b946772fc3337110a6c95b3522afb93bf7ab1cfd6a05不变，1848项原文件哈希一致。

108/108参考逐项与事件账本重算通过，0退回V1表达。修复空合计、常量if、拍卖平局/第二价及估值与支付、金额分支与生效条件、覆盖/叠加及固定快照。7项新增V2离线测试通过；自动一致检查不等于独立自然语言语义通过，全部人工结论PENDING。全库V1/V2推理字符38534→39497、实际Token24846→26749，不声称更短或等Token。

36评价题与原F2示例ID/顺序不变，P1内容不变，P2使用V2；实际去重36条全部v0，复杂v2/v3修复多数不在本次预实验提示中。108份payload及顺序已单独冻结但enabled=false。六历史P0模板Token校准均精确一致；最大输入2739，加8192输出帽与256余量未超16384。P2−P1多143—888输入Token，中位372；同一P2的V2−V1差−466至115、中位46.5。

交付完整36实际示例及9重点示例审查包、逐步来源映射、待填写人工表；另有6组高近重复详例和36题分组、12组检索审查。误报敏感性只作独立诊断，12案例中8题候选排序变化而Top-2变化0，不改F3/权重/F2正式选择，不读C Gold。低近重复6题不称独立测试。标签细化留待F3/F4阶段。

本轮模型生成0、付费API0、余额GET0、训练0、4B0；Tokenizer仅本地分词，无warmup和生成，已停止。预计108正常调用时间仅情景2.13—2.67小时、压力3.73小时，实际执行0。当前停止，等待人工语义审查和正式执行确认。M2负结果及固定M2/消融暂缓保留，64记账控制仍未执行、原独立人工门不变。

---

# 2026-12-22 Few-shot离线可行性审计完成，模型调用继续关闭

最新指令摘要：docs/USER_FEWSHOT_OFFLINE_DIRECTIVE_20261222.md。交付入口results/fewshot_feasibility_v1/fewshot_next_stage_decision.md。本轮仅离线研究，新增模型生成0、付费API0、余额GET0、训练0、4B0；Tokenizer仅本地/health与/tokenize，无warmup和生成，进程已停止。没有启动108次形式预实验或96题检索对照。

现有参考没有现成完整自然语言推理。190条核心开发参考均可确定性重建，按B/C模板分区选108条入开发示例库（36组/14模板，T1/T2/T3各36）；三路终值和逐项条件/金额、旧答案、中文模板转换检查通过，人工语义审查PENDING。公共物品/信任各30条，其余四博弈各12条，未以新数字状态凑180；若需数量均衡可在B模板上补24组/72条，不能把数字扩充称结构增长。

C候选36题/12新状态组/六个v1模板，B/C题面、规则状态签名、组和模板ID均无交集，但30/36仍共享较多规则，C模板此前已用于历史A，不能称严格语义族隔离或最终独立泛化。旧2419条Gold本轮按明确许可整文件读取，历史全曝光不减；D本轮未构建未读取。九结构、七能力标签只描述正确示范。公开抽取覆盖/追加词法标签误报明显，未用目标Gold补齐。

F1/F2/F3原始同任务Top-2集合中F2/F3差异6/36；共同候选对和任务Token预算约束版差异16/36，仅为选择机制差异，无模型准确率证据。提供12个六博弈对照、实际GGUF分词和108正常调用计划（enabled=false，P1/P2同ID顺序）、96题后续设计。6项离线测试通过，1815项既有配置/冻结/响应等证据前后hash一致。交付11指定文件及机器审计。

M2相对B1 Core净提升0的负结果及原门槛保留；固定M2整体扩展/消融暂缓，760响应不变，64记账控制仍未执行，16题独立人工复核未完成。当前停止等待本轮人工审查、最终payload/顺序封存及下一阶段明确执行确认；不复用历史调用余量，不恢复旧队列。Few-shot效果及方法创新均未得到证明。

---

# 2026-12-15 ?????????????????

?????docs/USER_LOCAL_SCREENING_DIRECTIVE_20261215.md????????????????????/??GET/???????????Agent???v1.0???????

????72?????????12??22??????24???????seed20261216???????results/lightweight_screening_v1/selection.json????432???????????????payload?digest?0.6B???144??1.7B/4B Q4_K_M????Ollama CPU num_gpu=0?????jobs?Oracle jobs???/???24?E6??IR????????????????????????????????????????????????IR???????????????????????

??????????/????????scripts/run_lightweight_pipeline.py????????????fallback???????????????????results/lightweight_screening_v1/??????pipeline.log?raw????????????payload???????supervisor --run?

---

# 2026-12-15 研究方向调整：轻量模型免训练收益计算增强
最新指令：[轻量模型方向修订](docs/USER_LIGHTWEIGHT_PHASE2_DIRECTIVE_20261215.md)，本轮已明确允许免费本地开发研究与离线候选设计，覆盖此前阶段二一律延后的限制。全部付费模型、余额GET、旧正式队列继续关闭，pause及资金停止门保留；本地localhost免费探测不属于恢复旧队列。

已交付八份指定文档，入口[修订研究方向](docs/revised_research_direction.md)及[阶段计划](docs/revised_phase2_experiment_plan.md)。本机i9-13900H、约32GB内存，已验证Ollama CPU推理；仅识别Intel核显，WMI被拒，峰值显存未测。Ollama0.40.21仅标准qwen3:0.6b可直接研究；四个econ-*来源不明，未用于基线。新候选权重未下载。

本轮24次免费真实本地开发调用（12已有开发示例×Direct/Stepwise），0重试、原生Thinking全部关闭；两提示各2/12正确，均12/12 JSON合法、10/12 answer类型有效。该方便样本/新JSON协议不是冻结v4正式比较，不能外推总体性能或声称小模型间区分效度成立。原始响应、digest、配置、逐题评分与资源见results/lightweight_phase2_20261215/。独立离线评分仅使用既有开发说明推导，未读private_gold，推理进程未读答案。

模型选择优先补测Qwen3-1.7B/4B，8B作规模上界，0.6B仅下界诊断；主模型尚未定型。候选“证据局部语义转换＋显式阶段账本”未实现完整增强、未确认创新；2026 PTC-Decoder、PA-Tool等构成重要近邻。必须击败同模型同题同预算B2/B3/B4及固定分块/Schema-only对照。CGPR不预定。

保留官方DS1623及部分分析，旧Stepwise关闭原生Thinking，不称Thinking实验。原正式Gold曝光2419条保守保留，新独立封存集与真正强模型Thinking参照均待准备；当前未获得增强接近/超过强模型的结论。原6294矩阵与任务书第4项最终验收仍未完成。

本轮付费API0、余额GET0、旧队列恢复0；本轮仅公开网页调研及localhost请求。37项公开冻结路径hash一致，2031个既有证据文件前后hash一致，7项私有冻结不在本轮重新读取范围。下一步为较大本地模型来源固定与开发能力筛选、真实错误标注、基线及候选机制实验；正式付费R组仍需未来独立预算授权。

---

# 2026-12-15 已有正式响应离线分析完成；所有API调用继续关闭

最新用户指令：[USER_PARTIAL_ANALYSIS_DIRECTIVE_20261215.md](D:/Uni/graduate/experiment1/docs/USER_PARTIAL_ANALYSIS_DIRECTIVE_20261215.md)。仅允许本地部分分析与Gold评分，禁止任何模型/余额GET/付费调用、自动充值或恢复队列。此前自动续跑安排已由本轮覆盖；不能因为原调用额度尚有余量而重启。操作层enabled/readiness/approval关闭，pause.requested保留，现金停止门不删除。

已保存分析快照results/phase1_partial_analysis_v1/：主矩阵1783/6294真实响应（官方DS1623：Direct812、Stepwise811；Qwen80、GLM40、Kimi40），旧平台DS70仍独立归档。DS尚余475，千问尚余4036，合计4511未完成；正式实验及任务书第4项未最终验收。44冻结路径与1783份raw哈希通过，0未决/项目运行器0，历史1612模型尝试+325余额GET=1937HTTP没有变化；本轮新增API0。

本轮用户明确授权提前开展已有部分响应的独立Gold评分，覆盖此前“只在2098齐全后评分”的等待条件。冻结评分器、原SAP及原始响应不改；观察分母排除未执行，已响应但不可提取仍计错误，并单列缺失边界。此为正式启动后部分分析口径修订，不冒充原完整确认性分析。

观察SAA：Direct58.87%、Stepwise94.20%；核心三任务Macro37.71%、91.23%。共同811题：291错转对、4对转错、473双对、43双错。核心Macro配对差+53.52个百分点、模板聚类95%区间[47.49,59.35]，仅5游戏家族符号翻转p=0.0625；完整A八项Holm族未完成。缺失按固定队列集中在最后通牒全部及信任尾部，不假定随机。

完整1049题在所有缺失最不利结果下，Micro提示差仍至少+4.67个百分点，核心Macro差至少+18.71个百分点；不等于已获完整成绩，也不支持未观察博弈结论。Direct222/284、Stepwise221/284完整语义关系只用实际两端响应。其他四模型Direct共同40题均在拍卖，不作总体排名。

本阶段交付13份研究报告及论文实验章节草稿、20组PNG300dpi/PDF/SVG与JSON绘图数据、逐样本评分CSV/JSONL、覆盖/统计/敏感性/案例/审核清单；8项新增离线测试通过。生效规则识别、组合结算和局部精确计算校验是当前证据支持的候选研究机会，不实现CGPR，不据正式Gold调优/选择最终增强。完整Gold文件2419条被分析程序加载，保守记录曝光，未来需要独立封存的新开发/最终保留评估。

完整报告docs/phase1_partial_experiment_report.md；论文草稿docs/thesis_experiment_chapter_draft.md；阶段审计与结果哈希见results/phase1_partial_analysis_v1/。本轮账户最新既有raw为CNY−0.12/is_available=false，未新增余额查询，共享账户下降不归因项目费用。

---

# 共享账户修订已实施：官方DeepSeek正式运行中

用户已确认官方账户同时供其他项目使用，明确授权取消仅由账户下降触发的停机并立即续跑。最新指令docs/USER_SHARED_ACCOUNT_DIRECTIVE_20261214.md覆盖此前账户降幅停机解释，不调查、不停止其他项目，不更换Key，不重复申请本阶段额度。

旧账本/停机记录及一致性SQLite备份完整归档在results/deepseek_priority_v1/shared_account_revision/。83.66和17.91（以及旧2.22/0.60/0.32）共享账户变化保留审计，不再直接计为本项目费用，也不声称逐笔精确归因已完成。按真实响应ID去重重算582份历史成功响应，正式244份（含已归档旧平台DS70的历史支出），5项未知失败请求预留0.1059084元仍保留。历史正式本项目Token理论/必要上界+失败预留为0.57151966元，阶段为0.94663822元；这是项目记账口径，不是提供商精确发票。旧平台DS历史缓存/时段未核验处明确保留峰值无缓存上界，不造精确计费。

新SharedLedger仅按成功Token理论费、未决/未知失败预留及项目可归因费用控制100/145/150帽；账户下降单独列，不进入费用上限/趋势外推。下一请求仍检查当前实际可用资金、现金缓冲和单次临时预留；不足、项目费/次数超帽、重复/未记录请求、计费/工程错误仍停。成功临时预留即时结算，其他项目余额波动不再造成停机，账户上涨也不重置项目费用/尝试。不自动充值。

共享账户7项针对性测试及4项官方独立队列检查全部通过，原46项基础测试证据保留，未重做开发兼容性。官方持久任务已实际启动，supervisor PID 14132 / runner PID 35416，按6RPM仅官方DS。当前快照新增38/2084，官方合计52/2098；模型尝试38份成功（精确次数以SQLite attempts为准），HTTP已用47（含此前已保存的1次余额GET，没有重置）。项目当前成功理论费用0.02956420元；共享账户最近观察237.96元，其下降不是本项目费用。

首批只检查前120新增DS请求，工程通过自动继续1964；模型协议错保留评分失败，不修复/重发。Direct/分步最终各1049，已有14复用，完整A6294/1049/284设计不变。Qwen80、GLM40、Kimi40、旧DS70全部保留，千问4036仍关闭，本轮千问调用0。44冻结路径与原始结果保持不变。

进度查询：Python绝对路径运行scripts/supervise_deepseek_priority.py（不加--run）。安全暂停：创建results/deepseek_priority_v1/pause.requested，会在请求边界停止；恢复使用同supervisor的--run，但仅在无未决/真正工程资金停止、审计确认停止理由后恢复，始终复用共享全A账本与稳定请求ID，不能重新生成数据库。原共享余额停机已按本轮明确授权审计解除，记录保留，非盲目删除。

独立离线程序将在2098份全部采集且模型worker退出后读取Gold。现在尚未跑正式成绩，不依据在途输出调整Prompt/数据/参数/评分。完整后输出任务/游戏、结构/ID-OOD、284对照、配对提示与95%模板Bootstrap、真实错误病例和PNG300dpi/PDF/SVG。DS单模型结果不称跨模型共性，不验收完整A任务4，不实施CGPR或付费分类。

---

# 官方DeepSeek优先执行：启动前资金门停止

用户已明确授权本阶段，无需重复申请同一2084/2293/500/2793额度。执行顺序修订已记录：完整A最终设计不变，千问全部关闭，首批仅检查新增前120个DS请求，通过后本应自动继续1964。当前资金门未通过，首批未开始，不能将剩余授权视为停止门解除。

启动前于2026-12-14T21:44:59.399155+08:00通过一次计入额度的官方余额GET核实238.44元；对比先前256.35元又下降17.91元。下降发生在本轮任何模型请求前，原因未核实，不归因于本轮模型消费。原83.66保守占款保留，另增加17.91，不重复计原金额；未归因预窗占款合计101.57。累计正式/阶段占款现为104.8511931/106.1878535，不是已核实发票；共同新增空间现40.14880690元，100子帽依然受共同帽更紧约束。当前余额238.44不再次扣除同一历史费用。

本轮新增模型响应/模型尝试0；余额GET1；HTTP总1；输入/输出tokens0/0；模型理论费用0。余额变化17.91是上次观测至启动前的账户级变化，不能当作本批实际账单。已有DS14=Direct7/分步7全部保留，仍剩2084；Qwen80/GLM40/Kimi40及旧DS70全部保留，千问4036剩余且本轮调用0。

44冻结路径与历史214文件、39原新raw均通过；原双队列46测试保持，新增4项DS阶段离线检查通过（只读官方Key、拒绝千问路径、DS首批范围与共享全局计数）。未重复开发模型验证。原正式/并行/全局新账本integrity_check=ok，pending0；当前唯一raw与唯一attempt均为account-1，无未登记当前阶段请求。启动前系统进程查询未返回Python进程，共享执行锁可获得；不能据此排除账户其他外部程序/Key/控制台活动，未猜测原因。

本次遵守资金风险门而停止，没有付费模型请求，没有绕过停止标记。授权记录和全局SQLite不重置。当前本阶段还剩模型尝试2293、余额GET499、HTTP2792；完整A新执行窗口全局HTTP已用1/7233。后续只允许核对账户活动/账单、保留新差额并审计解除资金门，不能删stop或改余额起点盲目重放。

官方全量2098尚未采集，所以没有执行Gold评分、排名、假设统计、错误原因诊断或论文成绩图。独立DS分析程序已准备完整性门，只有2098真响应/零pending/worker结束才读Gold。Direct与分步完整结果、95%区间、284组分析和初步瓶颈均暂不可报告。单模型完成后也不意味着完整A或任务4验收完成；CGPR不做。

---

# 2026-12-14 完整A恢复准备：实际Token记账，最终执行待批

当前主实验恢复完整A，B300保留为历史备选；用户原文约束见USER_FULL_A_PREPARATION_DIRECTIVE_20261214.md。本轮付费模型调用0，执行开关disabled/pending。

174全部复用（Qwen80/官方DS14/GLM40/Kimi40），旧平台DS70独立归档；剩6120正常=千问4036+官方2084。44冻结路径、214旧文件、39新raw与174在线离线监测核验通过，pending0，不重发已保存题。1049共同题、284完整关系、6294总目标与原冻结SAP保持。

成功费用已改实际输入Token选价档（官方K=1000）、缓存hit/miss与请求时段；低价档不再按最高价持续累记。预留仅在途，完成按实际用量结算；失败未知预留及旧占款不释放。新政策仅工程/资金故障停止，纯格式失败计主分，不设格式失败数量停止门。

当前完整A费用期望：千问15.27元、官方DS5.26元（高峰无缓存未来情景）；合理保守分别29.83/9.34元，不是余额要求。候选新帽千问35/官方100，累计正式145/阶段150同时约束，不等于可独立花满两帽。

官方余额北京时间20:07:58核实256.35元；对比上次340.01下降83.66，早于任何本轮模型请求、原因未查明。作为真实未解释历史占款保留，不称新增模型费用：原正式/阶段占款3.2811931/4.6178535不改，另加83.66保守占款后为86.9411931/88.2778535；累计帽下新增共同占款空间58.05880690元。账户资金从当前256.35起，不再从余额重复扣历史占款。千问当前可用余额待用户控制台记录，未找到已核验的模型Key余额API，不猜测接口。

HTTP候选上限7233=6733模型尝试（千问4440/官方2293）+官方余额GET最多500；首批120正常/160全部HTTP/5元内含于总帽，各服务商6RPM。首批通过自动继续；资金不足可停对应队列并在原授权范围内按新余额证据续跑，不重复审批。千问单请求预留+1元可覆盖即可准入；每25响应滚动费用，每50千问尝试要求刷新真实余额记录；无自动余额接口时保守扣减估算明确标记，并安全等待用户记录，不伪称实时余额。

46项离线fixture检查通过，涵盖实际价档/缓存、预留结算、并发额度、失效余额、未知费用不释放、重复结算拒绝、真实适配器两次调用只一次传输、完整A清单及未完成拒绝Gold。未重做开发模型验证。独立离线Gold权限已获授，先前权限阻塞解除；采集完整且worker退出后自动调用冻结评分/统计、案例库与PNG300dpi/PDF/SVG，未完整不评分排名、不验收任务4。

最终包docs/full_A_final_authorization_package.md，命令入口scripts/supervise_formal_a_v4.py。当前准备已完成，恢复仍待最终付费执行授权与千问余额记录、启动余额门；不开展CGPR。

---

# 2026-12-14 用户暂停恢复；撤回此前余额与充值建议

最新用户要求先暂停正式实验恢复及充值建议。所有执行开关继续关闭，本轮仅离线预算算术核查。此前30.04/31元、51.88元是多重压力情景加运营预留的目标，不是费用期望或最低余额要求，已撤回作为充值建议。同口径费用期望为完整A15.27元、B300约5.35元；原15.33对应更早的剩余清单。高价档与Token压力叠加显著放大Qwen账本，必须重新审查适用性和预留政策，不用更多充值掩盖。详见docs/budget_basis_correction_20261214.md。下方所有恢复授权申请与充值目标均为已暂停的历史提案，不应执行。本次无账户查询、无模型调用，不请求新授权。

---

# 2026-12-14 有限结构核验与恢复适配器检查完成（执行仍关闭）

用户已明确批准有限离线私有文件哈希核验及非答案结构标签导出。此前两次auto-review拒绝已因该明确许可解决；本轮44冻结路径全通过，214历史文件/39新raw匹配，174主矩阵及旧DS70完整保留、pending0。B300清单未变，56/56正式模板及深度、规则/条件数、跨主体依赖边数、交互类型各已有层均覆盖。未读取答案内容做选题，不导出公式/图/执行轨迹；实际每题条件激活值没有另行导出或检验。

独立恢复适配器scripts/run_formal_revision_v3.py复用旧双队列Runner，src/formal_revision_ledger.py仅将原硬编码帽改为明确配置并共享原异常类型；原源码/配置/closed不改。31项离线检查通过（9政策/公开清单、5适配器/结构覆盖、17原并发账本fixture在新账本回归）；不含真实API或付费验证。新执行默认dry-run，批准/readiness/当前余额未明确时在读Key前拒绝；源代码与计划SHA绑定。不存在新真实模型响应。

推荐B300目标4796、已可复用116、剩4680：Qwen2018/官方DS2084/GLM289/Kimi289。子集外58份仍保留，仅探索性。千问预期5.35、保守28.87；候选新增帽29.04，余额目标30.04含1元安全额；若充值前仍8元需22.04。最低本次比较C200目标18.85，牺牲Qwen全量分步。官方预期5.26、Token保守9.34、未归因压力约73元；100元是待批新帽，不是预计费用或充值需求。最后保存余额340.01非实时；本轮一次只读GET连接失败，千问实时余额亦未知。

拟议剩余HTTP5649（官方最多2293模型+500元数据=2793，千问最多2856模型）；首批120正常/140尝试/5元为总帽内部。各6RPM，首批过工程门自动继续，无逐批授权；新增窗口最多5模型或约3元待对账预留即余额检查，未归因差额>1元或压力外推>99元停止官方队列；正式145/阶段150与历史占款3.2811931/4.6178535不变。纯协议失败计入主分，不猜补；20份≥10份异常触发诊断，真实工程故障照停。旧两裸主体失败不回写为过门。

仍需一次最终矩阵/新帽/停止门明确批准及实时余额核验，当前enabled=false/readiness=false。后处理适配器草案另被auto-review拒绝：有限元信息许可不包括私有Gold答案及正确对照关系读取，草案未落盘、未执行。未来完成后冻结主评分/错误分析需要独立离线答案访问许可；不能绕过，不能把当前元信息许可扩大解释。当前既有评分工具保留，未对不完整数据做排名或验收任务4。CGPR不开展。详细报告正文中早先“结构尚未核验”“适配器未验证”的描述是本轮早期状态，由本段覆盖。

---

# 2026-12-14 离线预算与矩阵修订提案（未授权执行）

本轮用户原文见docs/USER_FORMAL_REPLANNING_DIRECTIVE_20261214.md。当前只做离线接续与预算优化，新模型调用0；不得恢复旧closed运行。B300修订清单已准备但disabled/pending，新增官方100元/千问29.04元为待确认提案，不是授权。最近官方余额340.01为历史观测，18:06只读GET失败；千问当前余额未知。推荐目标余额30.04元（若仍8元补22.04元）；最低C200目标18.85元但牺牲Qwen全量分步。公开冻结37路径/214历史/39新raw核验通过，新政策/清单9测试通过。私有Gold哈希与非答案结构元信息访问被自动审批拒绝，未执行；结构覆盖及新调度/后处理适配尚未验收，不能宣称就绪。先读docs/context_recovery_report.md、budget_optimization_report.md、formal_experiment_resume_plan.md和最新PROJECT_STATE。原174/旧DS70完整保留，任务4未完成，CGPR不做。

---

# 2026-12-14 正式双队列已授权执行，首批因预定门停止

本轮6156正常/6772尝试及双服务商并行**已经获得授权**，不再要求重复批准同一额度；当前因预定停止门未通过而暂停，不能盲目重启。实际并行各6RPM，17项最终离线工程测试通过。

新增36响应（Qwen10、官方DS14、GLM6、Kimi6），0网络失败/重试/未决，3次官方余额GET，总39正式API尝试。原138保留、旧DS70归档，主矩阵目前174/6294；剩Qwen2018、DS2084、GLM1009、Kimi1009，共6120。没有重复调用已保存题。

Kimi两个subject题在终止标记内返回未加JSON引号的C/Z，触发固定“同设置最近20个两份不可提取”；不改解析/评分或把其语义猜成正确。DS正式新窗口余额340.33→340.01下降0.32，Token最高价账本0.023038、缓存调整0.02103096，保守压力外推约73.44元可能超40元，故停。账单归因仍未查明，官网直连HTML价格与原计算一致。

首个新请求前另有342.55→340.33的2.22下降，不能归于新增请求；已转入历史保守占款并保留全量审计，不释放预算。当前累计正式占款3.2811931元、阶段4.6178535元（不是精确账单）。新增占款0.3934292，剩余预算有数值空间但不代表停止门解除。

本轮窗口11:19:55–11:34:49，约14分53秒，含安全暂停/修正；不是完整实验运行时间。44冻结路径和214原文件哈希通过，36模型raw+3账户raw齐全，在线离线一致。未跑部分数据的确认性评分/排名，不验收任务4，第一阶段未结束，CGPR不做。详细文件docs/parallel_formal_stop_report.md、results/formal_provider_v2_parallel/terminal_execution_report.json及terminal_integrity.json。

---

# 2026-12-14 官方24次兼容性完成：工程通过，正式仍暂停

本轮24开发兼容性已完成，27次鉴权HTTP（24模型+3元数据），授权现已关闭，禁止重用余下3次或再次请求同批预算。正式6156仍未授权。工程门通过，但余额下降0.60元与Token价算0.04555536元差异待控制台明细核对，不将差额擅自归因。先读docs/deepseek_official_compatibility_report.md和最新PROJECT_STATE；不改冻结、不扩题、不做CGPR、不擅自并行。

---

# 2026-12-14 官方兼容性24次已授权；正式继续暂停

最新授权见 docs/USER_DEEPSEEK_COMPAT_DIRECTIVE_20261214.md：只授权12开发题×两提示24正常，全部HTTP尝试最多30，1元人民币等值。账户元数据最多3次，模型尝试最多27。授权不因补填Key失效；不得再次要求同一预算。正式6156请求和并行调度均未授权，旧138保留、DS70归档，Benchmark冻结与CGPR延后不变。当前进度以兼容性raw账本及completion为准，结束后关闭该阶段批准。

---

# 2026-12-14 DeepSeek官方迁移：已暂停，待新授权

最新用户约束见 `docs/USER_PROVIDER_MIGRATION_DIRECTIVE_20261214.md`：已安全暂停全部旧正式运行；仅允许官方公共文档核验和离线迁移准备。旧自动续跑授权安排被本轮“恢复前等待确认”覆盖。未经新确认不得调用官方API或恢复任何正式组；不扩数据、不改Benchmark v1.0冻结、不开展CGPR，默认单Agent。新入口与预算见 `docs/provider_migration_resume.md` 和 `docs/provider_migration_budget.md`，勿运行历史supervisor --run。

---

# 科研项目工作约束

- 最新指令 docs/USER_FORMAL_EXECUTION_DIRECTIVE_20261214.md：正式6294正常/6924尝试/145元已明确授权，首批120工程通过后自动继续6174，不重复申请。v1.0全部冻结内容不得改；若触发预定停止门保留结果并停。不重复72开发，不扩题，不做增强。

每次会话先完整读取 RESEARCH_PROMPT.md、docs/PROJECT_STATE.md、docs/DECISIONS.md、docs/NOVELTY_STATUS.md；任务书原文见 docs/taskbook_extracted.txt，原件为《任务书.docx》。任务书优先。

- 当前优先级以 docs/USER_PHASE1_DIRECTIVE_20261213.md 为准：先完成任务书第1—4项（综述、方法中立数据集、评测体系、多模型真实实验与错误分析），再根据证据研究第5项增强。该用户指令覆盖长期指令的原CGPR优先顺序。
- CGPR专项查重、探测、语义验证和修复开发转入第二阶段候选；完整保留已有代码与结果，不据此定制第一阶段Benchmark。
- 第一阶段新增付费实验须有独立预算授权；上一轮IR阶段剩余重试额度不能转用。不得将IR可行性试验称为多模型能力评测。
- 历史用户曾在 docs/USER_PILOT_DIRECTIVE_20261213.md 授权整改后的72题×两提示预实验（已执行结束，禁止复用余额），144正常请求，含重试最多160网络尝试、累计5元，两帽同时生效；可在整改后重采样。仅适用于 configs/phase1_pilot_v04/ 冻结清单，不再重复索取本阶段授权，不外推到正式/多模型/增强实验。
- CGPR 是候选，GameRule-NS 是工程基线；不得包装已有组合为原创。没有查到不等于不存在。
- 不编造引用、实验或模型输出。注明全文/方法/附录/代码实际核验深度及未核实项。
- 推理仅接收公开规则、状态和预测程序；禁止读取 Gold IR、标准答案、私有执行器。程序分歧只用于选探测，不能当作错误标签。
- 语义证据须来自原始文本，记录出处及适用条件；可弃权。同模型不同上下文不等于统计独立。
- 未获用户明确授权不得付费调用。不得打印密钥。默认所有模型调用关闭。
- 使用精确数值、安全受限表达式；保存种子、配置、原始响应、版本和成本。不得执行未经约束的模型代码。
- 不在正式测试集调参，不把有限测试称为形式化证明；报告负结果、误报和正确程序被改错。
- 完成阶段后更新 docs 下的状态、决策、证据、实验和问题记录。不得提前将未完成阶段标为完成。
- 当前没有授权要求使用子 Agent，默认单 Agent 工作。
