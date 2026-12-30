# 2026-12-27　Qwen3-1.7B 规则选择 V2 · 48/48 已封存并分析

## 当前状态

按同一对话的[执行授权](../results/qwen3_17b_posting_selection_v2_execution48/authorization.md)完成冻结四组各 12 次本地推理。用户要求采集中暂停等待，随后确认运行完毕并要求分析。专属服务及执行授权均已关闭。本条独立增补 [V2 离线记录](PROJECT_STATE_qwen3_17b_posting_selection_v2.md)。原冻结文件、V1 和历史材料保持原样。

[研究报告](../results/qwen3_17b_posting_selection_v2_execution48/analysis/experiment_report.md) · [逐题核查](../results/qwen3_17b_posting_selection_v2_execution48/analysis/case_review.md) · [分层](../results/qwen3_17b_posting_selection_v2_execution48/analysis/paired_results.md) · [耗时](../results/qwen3_17b_posting_selection_v2_execution48/analysis/cost_report.md)

## 实验与证据

- 北京时间 20:16:46 至 21:28:50，48/48 均为第一次请求，固定 1.7B Thinking、seed 20261216、CPU 8 线程、原题序和协议。D 的 11 在 8192 处截断且协议无效，仍计入。无重试、回退、补答、重放或中途评分。
- 先确认[采集封存](../results/qwen3_17b_posting_selection_v2_execution48/collection_seal.json)、[服务退出](../results/qwen3_17b_posting_selection_v2_execution48/runtime_shutdown.json)和授权关闭，后用原评分器离线评分。F、H、S 的 36 组预测和 12 组参考经等价算式重新结算均相符。8,778 个历史文件哈希一致。分析阶段新增推理、联网、服务启动均为 0。
- D/F/H/S 最终正确 1/2/7/6 题，各 12 题。H−D 修复 6、退化 0。H−F 基础修复 6、退化 0，终值净增 5。S−H 最终修复 06、退化 03 和 04，净 −1，真实路径同为 −1，只有最后通牒有修复，未通过原晋级门槛。
- S 逐槽 58/77，全标签和基础各 5/12，最终 6/12。主要错误为漏记无条件项。12 漏扣成本被整体保底掩盖。相对 H，总耗时少 15.06%，输入增 16.20%，联合输出减 19.11%。与 V1 共享规则的 6 题净 +1，其余 6 题净 −2。

## 研究决策与限制

建议用 V1 的 H 作为论文主要增强方法，保留 F 作为投影消融，S 作为继续转移汇总工作的负结果与错误诊断。样本只覆盖 12 个同族新开发状态，112 道开发题的静态覆盖仅 44 道。单种子单次生成不能推断运行方差。参考与语义复核有 LLM 辅助，未做独立人工盲审。接受且等于最低额的最后通牒边界没有实测。投影的长度与内容效应仍不能分开。

[分析封存](../results/qwen3_17b_posting_selection_v2_execution48/analysis_seal.json) · [历史保护复核](../results/qwen3_17b_posting_selection_v2_execution48/analysis/preservation.json)。本轮停止，未追加实验，4B 和历史队列保持关闭。
