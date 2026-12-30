# 轻量模型错误证据与边界

| 模型 | 转换 | 观察 | 计数 | 证据单位 |
| --- | --- | --- | --- | --- |
| Qwen3-1.7B | global | 无法形成完整合法IR | 5 | 明确：实例 |
| Qwen3-1.7B | global | 规则遗漏 | 0 | 明确：规则 |
| Qwen3-1.7B | global | 条件行为检查失败 | 106 | 有限探针证据：规则 |
| Qwen3-1.7B | global | 主体绑定不一致 | 21 | 明确：规则 |
| Qwen3-1.7B | global | 输入变量读集合不一致 | 142 | 候选解释：规则 |
| Qwen3-1.7B | global | 收益表达式行为失败 | 101 | 有限探针证据：规则 |
| Qwen3-1.7B | global | 依赖读集合不一致 | 87 | 候选解释：规则 |
| Qwen3-1.7B | global | 执行失败 | 17 | 明确：实例 |
| Qwen3-1.7B | global | 可执行但收益错误 | 3 | 明确：实例 |
| Qwen3-1.7B | local | 无法形成完整合法IR | 9 | 明确：实例 |
| Qwen3-1.7B | local | 规则遗漏 | 1 | 明确：规则 |
| Qwen3-1.7B | local | 条件行为检查失败 | 92 | 有限探针证据：规则 |
| Qwen3-1.7B | local | 主体绑定不一致 | 26 | 明确：规则 |
| Qwen3-1.7B | local | 输入变量读集合不一致 | 143 | 候选解释：规则 |
| Qwen3-1.7B | local | 收益表达式行为失败 | 104 | 有限探针证据：规则 |
| Qwen3-1.7B | local | 依赖读集合不一致 | 101 | 候选解释：规则 |
| Qwen3-1.7B | local | 执行失败 | 17 | 明确：实例 |
| Qwen3-1.7B | local | 可执行但收益错误 | 4 | 明确：实例 |
| Qwen3-4B | global | 无法形成完整合法IR | 10 | 明确：实例 |
| Qwen3-4B | global | 规则遗漏 | 104 | 明确：规则 |
| Qwen3-4B | global | 条件行为检查失败 | 9 | 有限探针证据：规则 |
| Qwen3-4B | global | 主体绑定不一致 | 7 | 明确：规则 |
| Qwen3-4B | global | 输入变量读集合不一致 | 9 | 候选解释：规则 |
| Qwen3-4B | global | 收益表达式行为失败 | 10 | 有限探针证据：规则 |
| Qwen3-4B | global | 依赖读集合不一致 | 0 | 候选解释：规则 |
| Qwen3-4B | global | 执行失败 | 12 | 明确：实例 |
| Qwen3-4B | global | 可执行但收益错误 | 4 | 明确：实例 |
| Qwen3-4B | local | 无法形成完整合法IR | 18 | 明确：实例 |
| Qwen3-4B | local | 规则遗漏 | 160 | 明确：规则 |
| Qwen3-4B | local | 条件行为检查失败 | 4 | 有限探针证据：规则 |
| Qwen3-4B | local | 主体绑定不一致 | 5 | 明确：规则 |
| Qwen3-4B | local | 输入变量读集合不一致 | 4 | 候选解释：规则 |
| Qwen3-4B | local | 收益表达式行为失败 | 2 | 有限探针证据：规则 |
| Qwen3-4B | local | 依赖读集合不一致 | 0 | 候选解释：规则 |
| Qwen3-4B | local | 执行失败 | 19 | 明确：实例 |
| Qwen3-4B | local | 可执行但收益错误 | 3 | 明确：实例 |


本轮仅开发实验：所有样本来自原376开发题，抽样在新结果前固定；不是未污染最终评估。全部Ollama本机CPU、Q4_K_M、原生Thinking开启，无付费API/余额GET，无旧队列恢复。v1.0和旧正式结果不改。统计为探索性，不能作强模型同题排名或最终方法创新声明。

错误标签可重叠，规则与实例分母不同，不能相加得到错误总数。全部逐规则检查见rule_conversion_scores.csv，逐实例及真实输出路径见translation_scores.csv和predicted_execution.json。没有用模型自述思维链当作已证实内部机制。

执行顺序：拓扑排序确定性执行，明确未知依赖/环可定位；但本轮没有单独已验证的“模型内部执行顺序错误”标签，不能从最终答案错误推断。数值计算与最终聚合：正确IR下E4错误显示执行/聚合困难，未逐算式独立标注，不能全部算作纯算术。对E5，受限执行器的规则执行正确性由通用fixture及E6检查支持；它不能修复错误条件、错误主体、遗漏规则或错用快照。

五种现象的证据分别为：E2对且E1错（仅选中单规则理解，非整题规则全对）；E4错/E6对（正确IR执行补偿）；E2有限检查通过且全局IR失败（局部目标与全局结构不对称，需匹配更多目标验证）；E5可执行但错误（明确部署语义风险）；E6全对且预测IR仍失败（外部计算无法消除翻译错误）。整体不能粗暴二分为“只缺语义”或“只缺组合”。

本阶段没有反馈修复实验，不把E1→E5配对改善叫作已验证局部修复率，也不声称误修风险已验收。后续需对真实原始规则和失败IR进行独立人工审核；当前单Agent分析，无虚构第二标注者一致性。


配置与复现：`results/lightweight_thinking_v1/selection.json`、`configuration_lock.json`、`models/*.json`保存种子、样本ID、哈希、许可证、量化、框架、模板及权重文件校验。模型仅使用公开规则/状态/问题，Thinking，temperature0.6; top_p0.95; top_k20; min_p0，seed20261216，context16384，num_gpu0，num_thread8；第一轮输出上限8192。原始响应和完整payload见`raw/`；断点续跑`scripts/run_all_lightweight_thinking.py`，仅新本地清单，已成功完全相同payload/digest复用。不要重跑旧正式supervisor。

离线顺序：`scripts/check_lightweight_engineering.py`（11项）→`scripts/execute_lightweight_predictions_thinking.py`（无Gold的E5）→`scripts/analyze_lightweight_screening_thinking.py`→`scripts/report_lightweight_screening_thinking.py`。已有原始响应不得覆盖；准备脚本已有模型结果时拒绝重抽/重写清单。


## 完成审计与运行口径

728份逻辑响应已收到，按payload/digest去重为700次成功生成；另有2次已记录工程失败及2次未返回响应的中断，共704次已记录请求尝试。成功响应累计墙钟37.01小时，工程失败另计约30.16分钟；两次中断的完整耗时及Token未知，不能按零计。Token表仅包含成功响应，pipeline_elapsed_seconds仅覆盖最后一次续跑段。全部728份请求think=true，其中724份返回非空thinking文本（去重后697/700）；无思考文本的合法响应保留，不重采样。

框架固定Ollama0.40.22；系统升级后用项目独立便携版本及localhost:11435续跑，模型digest、推理payload及评分保持一致。Thinking与旧Non-Thinking的采样温度和预算不同，不能将成绩差完全归因于Thinking开关。旧响应及冻结公开文件哈希复核通过；模型推理和资源监控已结束。
