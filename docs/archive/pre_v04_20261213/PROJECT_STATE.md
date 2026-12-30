# 项目当前状态（2026-12-13，路线调整后）

最高优先级：用户附件USER_PHASE1_DIRECTIVE_20261213.md规定**先完成任务书第1—4项，再进入增强研究**。任务书优先，长期指令中的诚信/安全保留；AGENTS已同步。CGPR完整开发、专项查重、探测/验证/修复实验转入第二阶段候选，不删除旧文件。

本轮已完成的具体工作：

- 完整恢复任务书、长期指令、前轮状态/代码/实验；历史180/48数据、12本地调用、36次真实Qwen IR调用及Oracle诊断保留；不重复调用。
- 新增9篇Benchmark/金融QA全文归档，17行23列比较；实际章节和源码未读项见benchmark_related_work.md。非系统综述完成，不确认Benchmark首次贡献。
- 新开发版phase1-dev-v0.3：292条记录、60个模板状态组、49种去模板的game+state、18个模板ID、6种博弈；240规范题+52规则重排题；每任务73题，未见结构/规则改写未构建，18模板不等于18结构。
- 两条私有精确计算路径全量60组收益一致；测试1800随机合法状态、8个手算例、域/边界/属性。42测试通过。两实现出自同一Agent，共享域校验，不能替代独立人工审核。
- 实现方法中立Prompt白名单、严格JSON多指标评分、模板聚类配对bootstrap；原生Schema单列，主对照Direct与step_by_step。
- 新API执行入口默认dry-run，授权前阻断且不读Key。72题×两提示=144请求已冻结，最多160尝试/5元为**申请预算**，尚未授权、尚未调用。

本轮新增模型调用0、支出0；历史41网络尝试/38成功，估算原价0.0144804元（非账单）及原预算记录保持不变。旧IR剩4次仅重试余量，不能转用新阶段。.env未读取/打印/修改，密钥不进入Prompt/日志。

当前第一阶段四项均未验收。仍缺系统综述/近邻源码、原子/结构/依赖标注、来源/主体诊断、更多控制变量、真实规则改写与正式隔离、多模型真实结果、错误复核和正式统计。不要把本轮离线通过视为模型提升或科研假设确认。

入口：PHASE1_STATUS.md、PHASE1_ACCEPTANCE.md、NEXT_STEPS.md、dataset_quality_report.md、evaluation_protocol.md、phase1_pilot_budget.md；数据hash：4143f40e615e8f4412cbcdd38781a230ff346042893f9daac6fcd70e8b2b04ca。历史状态备份在archive/pre_phase1_20261213/。旧CGPR证据入口见PHASE2_DEFERRED_RESEARCH.md。

环境：工作目录D:/Uni/graduate/experiment1；可用Python绝对路径见README，默认python别名不可用；git不在PATH。论文下载脚本需网络许可，未执行第三方代码。单Agent工作。


新增质量诊断：全选规则启发式（非LLM）在60规范T1上EM35/60；需单报选择性题。PG开发初稿的倍率已在调用前改为3/2并更新全部Oracle/哈希。详见dataset_quality_report.md与all_rules_heuristic.json。
