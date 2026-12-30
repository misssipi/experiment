# 本轮执行许可与范围（执行摘要）

2026-12-15用户明确要求直接执行免费本地模型开发实验，不重复宏观计划。允许下载公开免费权重，优先Qwen3-1.7B/4B，保留0.6B，8B后续参照。禁止付费云模型、余额查询及原正式队列恢复；Benchmark v1.0与旧结果不改。

预先固定376开发题中的72题，六游戏六任务及结构/交互覆盖，抽样不读模型成绩，三模型×Direct/Stepwise合计432响应；全部Non-Thinking，同协议记录原始响应、评分、tokens、时间与资源。旧响应只有完全同ID、版本、Prompt与配置才复用。

另固定24—36个开发规则状态实例，比较E1原规则求解、E2局部规则及必要上下文转换、E3全局IR、E4正确IR由模型执行、E5预测IR由确定性执行器执行、E6正确IR由确定性执行器执行。E4/E6为Oracle诊断，严禁其正确IR/Gold流入E5。比较全局与局部转换，并尽量匹配预算。

根据真实错误、语义/组合/算术解耦、外部执行收益与本机成本选择主模型，不按最低基线成绩选。先工程兼容再全量，记录估时并支持断点续跑。速度确实不合理时可优先完成平衡子集，如实列缺失；不能编造响应或按阶段正确率改题/评分器。

六报告：lightweight_model_screening_report.md、capability_decoupling_report.md、local_vs_global_translation_report.md、lightweight_error_analysis.md、primary_model_selection.md、algorithm_design_evidence.md；同时交付原始响应、逐样本评分、统计、配置、日志与可复现脚本，更新状态和研究日志。十项最终问题以真实实验回答，证据不足必须明确。

本文件是执行摘要，非用户原文逐字转录。本轮实际选择72题和24实例，所有选择已在新模型结果前封存于results/lightweight_screening_v1/selection.json。
