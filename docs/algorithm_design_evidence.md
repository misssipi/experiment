# 算法设计的真实开发证据

本轮共700次成功本地模型生成（失败及中断另计，见完成审计），推理墙钟累计2220.63分钟；付费API0、余额GET0。不同条件的完全相同payload/digest已复用，逻辑响应记录不直接当传输次数。下载与准备时间另列，不能把免费API称为零设备成本。

| 模型 | E1→全局E5错转对/对转错 | E1→局部E5错转对/对转错 | E2对但E1错 | E4错误→E6正确 |
| --- | --- | --- | --- | --- |
| Qwen3-1.7B | 1/7 | 0/7 | 0 | 10 |
| Qwen3-4B | 0/15 | 0/21 | 0 | 1 |


本轮仅开发实验：所有样本来自原376开发题，抽样在新结果前固定；不是未污染最终评估。全部Ollama本机CPU、Q4_K_M、原生Thinking开启，无付费API/余额GET，无旧队列恢复。v1.0和旧正式结果不改。统计为探索性，不能作强模型同题排名或最终方法创新声明。

## 模块证据分级

确定性精确有理数执行、类型校验、完整覆盖检查、依赖调度及helper/收益分离，已有11项工程检查与24个E6 Oracle实例的可复核证据。它们属于成熟基础模块，E6不代表模型增强成绩。

局部转换是否优于全局：1.7B=False，4B=False（仅按本轮最终收益观察比例严格更高判断，非显著性或等计算量结论）。局部分解、变量引用约束和证据锚定可以作为后续最小候选，但本轮没有自适应调度、语义反馈或修复对照，不能据此立项完整创新框架。

下一步优先实现可审计的公共语义转换接口与分阶段小规模执行链；先解决本轮明确的遗漏、主体和条件/表达式失败，再比较普通全局NS、固定分组及证据依赖分组。在同模型同预算B2/B3/B4通过前，不预定CGPR，不声称创新或强模型替代已成立。

## 本机成本外推

| 模型 | 方法 | 观测均秒/题 | 540题小时情景 |
| --- | --- | --- | --- |
| Qwen3-1.7B | direct | 80.74 | 12.11 |
| Qwen3-1.7B | step_by_step | 27.10 | 4.07 |
| Qwen3-1.7B | IR-global | 71.21 | 10.68 |
| Qwen3-1.7B | IR-local | 106.89 | 16.03 |
| Qwen3-4B | direct | 201.28 | 30.19 |
| Qwen3-4B | step_by_step | 375.74 | 56.36 |
| Qwen3-4B | IR-global | 1135.42 | 170.31 |
| Qwen3-4B | IR-local | 980.23 | 147.04 |

若下一轮暂按540题×五方法，将Direct、Stepwise、全局IR、局部IR、局部IR+一轮完整等成本重试作为五个成本代理，则1.7B约58.92设备小时，4B约550.94设备小时，两模型合计609.86小时。这里第五方法只是成本情景，不是已实现算法或性能预测；尚未单测PAL，因此全局IR不能冒充PAL成绩。

该外推按开发平均时间线性缩放，正式长文本/额外修复、热降频、并发负载及更大上下文可能明显增加时间；建议额外报告×1.5和×2压力情景。模型下载通常一次性，峰值内存见筛选报告，不能跨题数线性放大。未测功率、电量、电价，人民币电费为NA；本地API费0。未来强模型Thinking对照本轮没有执行或预算授权。


配置与复现：`results/lightweight_thinking_v1/selection.json`、`configuration_lock.json`、`models/*.json`保存种子、样本ID、哈希、许可证、量化、框架、模板及权重文件校验。模型仅使用公开规则/状态/问题，Thinking，temperature0.6; top_p0.95; top_k20; min_p0，seed20261216，context16384，num_gpu0，num_thread8；第一轮输出上限8192。原始响应和完整payload见`raw/`；断点续跑`scripts/run_all_lightweight_thinking.py`，仅新本地清单，已成功完全相同payload/digest复用。不要重跑旧正式supervisor。

离线顺序：`scripts/check_lightweight_engineering.py`（11项）→`scripts/execute_lightweight_predictions_thinking.py`（无Gold的E5）→`scripts/analyze_lightweight_screening_thinking.py`→`scripts/report_lightweight_screening_thinking.py`。已有原始响应不得覆盖；准备脚本已有模型结果时拒绝重抽/重写清单。


## 完成审计与运行口径

728份逻辑响应已收到，按payload/digest去重为700次成功生成；另有2次已记录工程失败及2次未返回响应的中断，共704次已记录请求尝试。成功响应累计墙钟37.01小时，工程失败另计约30.16分钟；两次中断的完整耗时及Token未知，不能按零计。Token表仅包含成功响应，pipeline_elapsed_seconds仅覆盖最后一次续跑段。全部728份请求think=true，其中724份返回非空thinking文本（去重后697/700）；无思考文本的合法响应保留，不重采样。

框架固定Ollama0.40.22；系统升级后用项目独立便携版本及localhost:11435续跑，模型digest、推理payload及评分保持一致。Thinking与旧Non-Thinking的采样温度和预算不同，不能将成绩差完全归因于Thinking开关。旧响应及冻结公开文件哈希复核通过；模型推理和资源监控已结束。
