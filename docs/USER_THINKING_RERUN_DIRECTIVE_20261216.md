# 2026-12-16 全部本地模型开启原生Thinking重跑

用户要求全部开启思考模式重跑，覆盖原实验结果，后台期间不持续消耗用量思考，结束后汇报。执行口径：原72题×三模型×Direct/Stepwise，及原24实例在1.7B/4B的所有模型条件，全部think=true；E5/E6是确定性程序，不存在Thinking开关。

新目录results/lightweight_thinking_v1，完成后替换docs下六份主报告；旧报告先归档至nonthinking_reports_archive，旧原始响应保留校验，不篡改历史模式标记。不恢复旧付费正式队列、不查余额、不调用云端收费模型、不改变冻结Benchmark和评分器。

为实际生成原生思考，使用官方Qwen3建议的temperature0.6、top_p0.95、top_k20、min_p0，避免greedy；CPU、Q4_K_M、context16384。筛选/全局IR/Oracle模型执行每请求最多8192生成tokens，E2最多4096；局部分组累计8192，包含原生思考和最终输出。响应必须保存message.thinking并验证非空，不能以分步解释冒充Thinking。单次本机请求超时1800秒，工程失败保留并停，无付费fallback。

采样与预算同时改变，不能把与旧Non-Thinking的成绩差全归因于Thinking开关。依据：[Qwen3官方卡](https://huggingface.co/Qwen/Qwen3-4B#best-practices)、[Ollama Thinking接口](https://docs.ollama.com/capabilities/thinking)。此为执行摘要，不冒充用户原文。

后台入口scripts/run_all_lightweight_thinking.py，缓存绑定完整payload和模型digest。启动前0.6B实测已观察到原生thinking字段；其他模型先用实际清单首题做同样工程检查，再继续。后台自动保存原始响应、评分、统计、图表及报告；完成或工程停止后再检查汇报，运行中不作LLM持续分析。
