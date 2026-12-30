# 主要增强对象选择

当前选择：**Qwen3-4B**。仅为本轮相对最值得继续的候选；尚未同时达到预设可靠转换及正增益门，不能称已验收增强主模型。

| 模型 | 基础三任务Stepwise | E2局部目标检查 | 全局/局部E5 | Stepwise核心Macro | E5局部总秒 |
| --- | --- | --- | --- | --- | --- |
| Qwen3-1.7B | 100.00% | 4.17% | 16.67%/12.50% | 47.22% | 2565.28 |
| Qwen3-4B | 100.00% | 8.33% | 33.33%/8.33% | 69.44% | 23525.63 |


本轮仅开发实验：所有样本来自原376开发题，抽样在新结果前固定；不是未污染最终评估。全部Ollama本机CPU、Q4_K_M、原生Thinking开启，无付费API/余额GET，无旧队列恢复。v1.0和旧正式结果不改。统计为探索性，不能作强模型同题排名或最终方法创新声明。

选择规则已在较大模型输出前写入model_selection_criteria.json：基础条件/主体/绑定≥70%，E2选中单规则有限检查≥80%，且预测IR执行路径相对E1提供正改善证据时优先较小1.7B；否则比较4B的语义转换及部署成本。如果两者均不满足，明确标记暂定候选，不为了交付一个名称虚报可靠性。

0.6B完成全部同题筛选，但未作为第二轮主要对象，不以最低基础正确率代表最好增强对象。8B本轮未下载/调用，跨家族泛化尚未验证。24个E2目标不足以保证所有规则语义转换可靠；正式方法选择需要新的开发验证，最终效果需要独立封存测试。


配置与复现：`results/lightweight_thinking_v1/selection.json`、`configuration_lock.json`、`models/*.json`保存种子、样本ID、哈希、许可证、量化、框架、模板及权重文件校验。模型仅使用公开规则/状态/问题，Thinking，temperature0.6; top_p0.95; top_k20; min_p0，seed20261216，context16384，num_gpu0，num_thread8；第一轮输出上限8192。原始响应和完整payload见`raw/`；断点续跑`scripts/run_all_lightweight_thinking.py`，仅新本地清单，已成功完全相同payload/digest复用。不要重跑旧正式supervisor。

离线顺序：`scripts/check_lightweight_engineering.py`（11项）→`scripts/execute_lightweight_predictions_thinking.py`（无Gold的E5）→`scripts/analyze_lightweight_screening_thinking.py`→`scripts/report_lightweight_screening_thinking.py`。已有原始响应不得覆盖；准备脚本已有模型结果时拒绝重抽/重写清单。


## 完成审计与运行口径

728份逻辑响应已收到，按payload/digest去重为700次成功生成；另有2次已记录工程失败及2次未返回响应的中断，共704次已记录请求尝试。成功响应累计墙钟37.01小时，工程失败另计约30.16分钟；两次中断的完整耗时及Token未知，不能按零计。Token表仅包含成功响应，pipeline_elapsed_seconds仅覆盖最后一次续跑段。全部728份请求think=true，其中724份返回非空thinking文本（去重后697/700）；无思考文本的合法响应保留，不重采样。

框架固定Ollama0.40.22；系统升级后用项目独立便携版本及localhost:11435续跑，模型digest、推理payload及评分保持一致。Thinking与旧Non-Thinking的采样温度和预算不同，不能将成绩差完全归因于Thinking开关。旧响应及冻结公开文件哈希复核通过；模型推理和资源监控已结束。
