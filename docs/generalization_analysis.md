# ID与OOD覆盖及表现

阶段性离线分析，快照：2026-12-15T19:18:41.481843+08:00。本报告不是完整正式实验结果；新增API调用0，Benchmark/Prompt/Gold/主评分器/SAP均未修改。结论限于已观察覆盖，原完整A方案仍未完成。

| 方法 | split | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | compositional_ood | 108/146 | 6 | 53.70% | [47.17, 60.38] % | observed_subset_only |
| Direct | counterfactual_rule | 77/117 | 4 | 53.25% | [41.25, 62.16] % | insufficient_for_strong_stratum_inference |
| Direct | id_test | 205/246 | 15 | 77.07% | [71.05, 83.24] % | observed_subset_only |
| Direct | paraphrase_test | 60/72 | 5 | 75.00% | [65.00, 85.00] % | observed_subset_only |
| Direct | structural_ood | 362/468 | 19 | 48.62% | [44.01, 53.28] % | observed_subset_only |
| Stepwise | compositional_ood | 108/146 | 6 | 86.11% | [80.18, 92.31] % | observed_subset_only |
| Stepwise | counterfactual_rule | 77/117 | 4 | 93.51% | [91.25, 95.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | id_test | 205/246 | 15 | 99.51% | [98.50, 100.00] % | observed_subset_only |
| Stepwise | paraphrase_test | 60/72 | 5 | 100.00% | [100.00, 100.00] % | observed_subset_only |
| Stepwise | structural_ood | 361/468 | 19 | 92.80% | [88.41, 96.59] % | observed_subset_only |


## 解释边界

ID共享开发模板；Compositional OOD留出游戏×结算组合；Structural OOD留出结算结构；Counterfactual Rule具体为v9罚款触发补偿；Paraphrase包含有限措辞和主体重命名。所有OOD相对项目开发分布，不代表预训练未见。

Counterfactual Rule观察仅4模板，证据不足做强显著推断。Paraphrase只覆盖5游戏，且和ID锚点共享潜在状态，不当独立题族。最后通牒完全缺失会同时影响各OOD层；信任覆盖不足。当前分步Compositional OOD与Structural OOD的差距还受机制/任务/结构混杂，不能当某一种泛化原因已定位。

| 方法 | game_type | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | auction | 191/191 | 10 | 54.45% | [44.72, 63.93] % | observed_subset_only |
| Direct | dictator | 191/191 | 10 | 60.21% | [50.25, 71.43] % | observed_subset_only |
| Direct | prisoners_dilemma | 172/172 | 10 | 66.86% | [58.06, 75.71] % | observed_subset_only |
| Direct | public_goods | 153/153 | 8 | 52.94% | [44.94, 61.11] % | observed_subset_only |
| Direct | trust | 105/153 | 6 | 60.00% | [46.81, 72.86] % | observed_subset_only |
| Direct | ultimatum | 0/189 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | auction | 191/191 | 10 | 92.15% | [86.26, 97.18] % | observed_subset_only |
| Stepwise | dictator | 191/191 | 10 | 94.76% | [91.40, 97.60] % | observed_subset_only |
| Stepwise | prisoners_dilemma | 172/172 | 10 | 97.67% | [94.90, 100.00] % | observed_subset_only |
| Stepwise | public_goods | 153/153 | 8 | 94.77% | [91.10, 98.34] % | observed_subset_only |
| Stepwise | trust | 104/153 | 6 | 90.38% | [75.86, 100.00] % | observed_subset_only |
| Stepwise | ultimatum | 0/189 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |


机器可读依据：`../results/phase1_partial_analysis_v1/`；图表：`../figures/phase1_partial_analysis_v1/`；复现入口：`../scripts/analyze_phase1_partial.py`。原始响应不覆盖，旧服务商DeepSeek70份不进入官方DS主结果。
