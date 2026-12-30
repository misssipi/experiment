# 规则复杂度与错误的观察关联

阶段性离线分析，快照：2026-12-15T19:18:41.481843+08:00。本报告不是完整正式实验结果；新增API调用0，Benchmark/Prompt/Gold/主评分器/SAP均未修改。结论限于已观察覆盖，原完整A方案仍未完成。

## 原子项、规则节点、条件与依赖

规则数量、helper、条件数、依赖深度均来自冻结结构签名和实际公开规则，不依据模型分数重标难度。多标签交互覆盖重叠；小层与0覆盖单列。

### payoff_atoms

| 方法 | payoff_atoms | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | 10 | 148/158 | 8 | 59.46% | [48.55, 71.53] % | observed_subset_only |
| Direct | 12 | 149/149 | 8 | 51.01% | [41.77, 60.42] % | observed_subset_only |
| Direct | 14 | 17/17 | 1 | 41.18% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 3 | 12/12 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 4 | 41/53 | 2 | 80.49% | [75.86, 91.67] % | insufficient_for_strong_stratum_inference |
| Direct | 5 | 18/59 | 1 | 55.56% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 6 | 147/165 | 9 | 64.63% | [56.94, 72.41] % | observed_subset_only |
| Direct | 7 | 83/141 | 4 | 55.42% | [37.33, 70.73] % | insufficient_for_strong_stratum_inference |
| Direct | 8 | 139/179 | 7 | 59.71% | [49.29, 69.54] % | observed_subset_only |
| Direct | 9 | 58/116 | 3 | 48.28% | [40.00, 60.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 10 | 147/158 | 8 | 88.44% | [78.57, 96.13] % | observed_subset_only |
| Stepwise | 12 | 149/149 | 8 | 93.29% | [86.50, 98.65] % | observed_subset_only |
| Stepwise | 14 | 17/17 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 3 | 12/12 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 4 | 41/53 | 2 | 97.56% | [96.55, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 5 | 18/59 | 1 | 88.89% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 6 | 147/165 | 9 | 97.96% | [94.90, 100.00] % | observed_subset_only |
| Stepwise | 7 | 83/141 | 4 | 98.80% | [96.43, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 8 | 139/179 | 7 | 92.81% | [87.88, 97.13] % | observed_subset_only |
| Stepwise | 9 | 58/116 | 3 | 94.83% | [83.33, 100.00] % | insufficient_for_strong_stratum_inference |

### total_rules

| 方法 | total_rules | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | 10 | 41/101 | 2 | 82.93% | [79.31, 91.67] % | insufficient_for_strong_stratum_inference |
| Direct | 11 | 40/58 | 2 | 47.50% | [40.00, 55.00] % | insufficient_for_strong_stratum_inference |
| Direct | 12 | 72/102 | 4 | 48.61% | [38.27, 58.06] % | insufficient_for_strong_stratum_inference |
| Direct | 13 | 133/153 | 7 | 52.63% | [47.10, 58.82] % | observed_subset_only |
| Direct | 14 | 88/88 | 5 | 59.09% | [54.44, 64.77] % | observed_subset_only |
| Direct | 15 | 17/17 | 1 | 64.71% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 17 | 42/42 | 2 | 33.33% | [28.57, 38.10] % | insufficient_for_strong_stratum_inference |
| Direct | 18 | 37/37 | 2 | 43.24% | [41.18, 45.00] % | insufficient_for_strong_stratum_inference |
| Direct | 3 | 12/12 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 4 | 41/53 | 2 | 80.49% | [75.86, 91.67] % | insufficient_for_strong_stratum_inference |
| Direct | 5 | 0/41 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 6 | 12/12 | 1 | 83.33% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 7 | 106/106 | 6 | 69.81% | [62.92, 75.47] % | observed_subset_only |
| Direct | 8 | 80/80 | 5 | 62.50% | [51.09, 77.27] % | observed_subset_only |
| Direct | 9 | 91/147 | 4 | 52.75% | [38.55, 64.81] % | insufficient_for_strong_stratum_inference |
| Stepwise | 10 | 41/101 | 2 | 100.00% | [100.00, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 11 | 40/58 | 2 | 97.50% | [95.00, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 12 | 71/102 | 4 | 78.87% | [67.74, 87.50] % | insufficient_for_strong_stratum_inference |
| Stepwise | 13 | 133/153 | 7 | 91.73% | [86.96, 96.45] % | observed_subset_only |
| Stepwise | 14 | 88/88 | 5 | 95.45% | [88.89, 100.00] % | observed_subset_only |
| Stepwise | 15 | 17/17 | 1 | 94.12% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 17 | 42/42 | 2 | 92.86% | [85.71, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 18 | 37/37 | 2 | 86.49% | [75.00, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 3 | 12/12 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 4 | 41/53 | 2 | 97.56% | [96.55, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 5 | 0/41 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 6 | 12/12 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 7 | 106/106 | 6 | 100.00% | [100.00, 100.00] % | observed_subset_only |
| Stepwise | 8 | 80/80 | 5 | 95.00% | [90.48, 100.00] % | observed_subset_only |
| Stepwise | 9 | 91/147 | 4 | 97.80% | [95.12, 100.00] % | insufficient_for_strong_stratum_inference |

### conditional_rules

| 方法 | conditional_rules | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | 0 | 176/186 | 11 | 56.82% | [47.03, 70.24] % | observed_subset_only |
| Direct | 1 | 88/106 | 4 | 70.45% | [60.00, 75.86] % | insufficient_for_strong_stratum_inference |
| Direct | 10 | 71/71 | 4 | 74.65% | [63.33, 84.31] % | insufficient_for_strong_stratum_inference |
| Direct | 12 | 54/54 | 3 | 59.26% | [45.00, 70.59] % | insufficient_for_strong_stratum_inference |
| Direct | 14 | 17/17 | 1 | 41.18% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 2 | 105/105 | 5 | 54.29% | [41.84, 64.00] % | observed_subset_only |
| Direct | 3 | 12/32 | 1 | 83.33% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 4 | 0/52 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 5 | 40/99 | 2 | 60.00% | [60.00, 60.00] % | insufficient_for_strong_stratum_inference |
| Direct | 6 | 121/139 | 6 | 49.59% | [36.89, 62.82] % | observed_subset_only |
| Direct | 7 | 0/40 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Direct | 8 | 88/88 | 5 | 60.23% | [54.08, 72.97] % | observed_subset_only |
| Direct | 9 | 40/60 | 2 | 50.00% | [40.00, 60.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 0 | 175/186 | 11 | 90.86% | [83.17, 97.44] % | observed_subset_only |
| Stepwise | 1 | 88/106 | 4 | 96.59% | [91.57, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 10 | 71/71 | 4 | 97.18% | [90.00, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 12 | 54/54 | 3 | 88.89% | [75.00, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 14 | 17/17 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 2 | 105/105 | 5 | 95.24% | [90.62, 99.12] % | observed_subset_only |
| Stepwise | 3 | 12/32 | 1 | 100.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 4 | 0/52 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 5 | 40/99 | 2 | 90.00% | [85.00, 95.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 6 | 121/139 | 6 | 95.04% | [88.28, 100.00] % | observed_subset_only |
| Stepwise | 7 | 0/40 | 0 | 未估计 | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 8 | 88/88 | 5 | 94.32% | [88.37, 98.78] % | observed_subset_only |
| Stepwise | 9 | 40/60 | 2 | 100.00% | [100.00, 100.00] % | insufficient_for_strong_stratum_inference |

### dependency_depth

| 方法 | dependency_depth | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | 2 | 159/212 | 9 | 81.13% | [76.06, 88.03] % | observed_subset_only |
| Direct | 3 | 308/414 | 17 | 57.47% | [50.93, 63.29] % | observed_subset_only |
| Direct | 4 | 230/288 | 12 | 50.00% | [43.32, 55.86] % | observed_subset_only |
| Direct | 5 | 95/115 | 5 | 50.53% | [41.24, 59.18] % | observed_subset_only |
| Direct | 6 | 20/20 | 1 | 45.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |
| Stepwise | 2 | 159/212 | 9 | 99.37% | [98.11, 100.00] % | observed_subset_only |
| Stepwise | 3 | 307/414 | 17 | 95.44% | [90.09, 99.29] % | observed_subset_only |
| Stepwise | 4 | 230/288 | 12 | 92.17% | [88.94, 95.65] % | observed_subset_only |
| Stepwise | 5 | 95/115 | 5 | 90.53% | [85.42, 95.74] % | observed_subset_only |
| Stepwise | 6 | 20/20 | 1 | 75.00% | 未估计（不足2模板） | insufficient_for_strong_stratum_inference |

### helpers

| 方法 | helpers | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | 0 | 159/212 | 9 | 81.13% | [76.06, 88.03] % | observed_subset_only |
| Direct | 1 | 94/94 | 5 | 69.15% | [63.64, 75.00] % | observed_subset_only |
| Direct | 2 | 214/320 | 12 | 52.34% | [46.30, 59.02] % | observed_subset_only |
| Direct | 3 | 150/208 | 8 | 54.00% | [49.35, 59.03] % | observed_subset_only |
| Direct | 4 | 95/115 | 5 | 48.42% | [39.13, 57.14] % | observed_subset_only |
| Direct | 5 | 62/62 | 3 | 41.94% | [28.57, 60.00] % | insufficient_for_strong_stratum_inference |
| Direct | 6 | 38/38 | 2 | 50.00% | [45.00, 55.56] % | insufficient_for_strong_stratum_inference |
| Stepwise | 0 | 159/212 | 9 | 99.37% | [98.11, 100.00] % | observed_subset_only |
| Stepwise | 1 | 94/94 | 5 | 100.00% | [100.00, 100.00] % | observed_subset_only |
| Stepwise | 2 | 213/320 | 12 | 93.43% | [86.57, 98.69] % | observed_subset_only |
| Stepwise | 3 | 150/208 | 8 | 92.00% | [88.96, 95.36] % | observed_subset_only |
| Stepwise | 4 | 95/115 | 5 | 91.58% | [85.42, 97.87] % | observed_subset_only |
| Stepwise | 5 | 62/62 | 3 | 93.55% | [85.71, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | 6 | 38/38 | 2 | 78.95% | [75.00, 83.33] % | insufficient_for_strong_stratum_inference |

### difficulty

| 方法 | difficulty | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | base_low | 304/435 | 17 | 67.76% | [59.85, 75.42] % | observed_subset_only |
| Direct | composed_high | 115/135 | 6 | 49.57% | [41.88, 57.26] % | observed_subset_only |
| Direct | composed_medium | 393/479 | 21 | 54.71% | [48.77, 61.07] % | observed_subset_only |
| Stepwise | base_low | 304/435 | 17 | 98.68% | [97.10, 100.00] % | observed_subset_only |
| Stepwise | composed_high | 115/135 | 6 | 87.83% | [81.03, 94.02] % | observed_subset_only |
| Stepwise | composed_medium | 392/479 | 21 | 92.60% | [88.64, 96.20] % | observed_subset_only |

### interaction_type

| 方法 | interaction_type | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | additive | 529/617 | 28 | 55.58% | [49.91, 61.91] % | observed_subset_only |
| Direct | conditional_activation | 77/117 | 4 | 53.25% | [41.25, 62.16] % | insufficient_for_strong_stratum_inference |
| Direct | conditional_additive | 395/413 | 19 | 60.51% | [53.30, 67.02] % | observed_subset_only |
| Direct | conditional_propagation | 77/117 | 4 | 53.25% | [41.25, 62.16] % | insufficient_for_strong_stratum_inference |
| Direct | cross_agent_coupling | 69/105 | 4 | 53.62% | [47.22, 60.61] % | insufficient_for_strong_stratum_inference |
| Direct | multiplicative_transfer | 157/205 | 9 | 59.87% | [49.36, 70.25] % | observed_subset_only |
| Direct | mutual_exclusion | 172/361 | 10 | 66.86% | [58.06, 75.71] % | observed_subset_only |
| Direct | order_sensitive | 196/246 | 10 | 44.39% | [38.95, 49.49] % | observed_subset_only |
| Direct | override | 97/149 | 5 | 53.61% | [45.00, 63.74] % | observed_subset_only |
| Direct | redistribution | 210/230 | 11 | 51.90% | [45.37, 58.80] % | observed_subset_only |
| Direct | snapshot | 547/731 | 29 | 50.27% | [46.42, 54.03] % | observed_subset_only |
| Direct | subtractive | 422/509 | 23 | 55.45% | [49.67, 61.05] % | observed_subset_only |
| Direct | transfer | 366/452 | 20 | 58.47% | [51.48, 65.87] % | observed_subset_only |
| Stepwise | additive | 528/617 | 28 | 93.94% | [90.66, 96.63] % | observed_subset_only |
| Stepwise | conditional_activation | 77/117 | 4 | 93.51% | [91.25, 95.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | conditional_additive | 395/413 | 19 | 94.68% | [90.76, 97.81] % | observed_subset_only |
| Stepwise | conditional_propagation | 77/117 | 4 | 93.51% | [91.25, 95.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | cross_agent_coupling | 69/105 | 4 | 92.75% | [86.11, 100.00] % | insufficient_for_strong_stratum_inference |
| Stepwise | multiplicative_transfer | 156/205 | 9 | 92.95% | [82.93, 99.45] % | observed_subset_only |
| Stepwise | mutual_exclusion | 172/361 | 10 | 97.67% | [94.90, 100.00] % | observed_subset_only |
| Stepwise | order_sensitive | 195/246 | 10 | 89.74% | [82.86, 95.67] % | observed_subset_only |
| Stepwise | override | 97/149 | 5 | 98.97% | [96.91, 100.00] % | observed_subset_only |
| Stepwise | redistribution | 210/230 | 11 | 92.38% | [87.26, 96.83] % | observed_subset_only |
| Stepwise | snapshot | 546/731 | 29 | 91.58% | [88.16, 94.54] % | observed_subset_only |
| Stepwise | subtractive | 422/509 | 23 | 94.31% | [90.97, 97.18] % | observed_subset_only |
| Stepwise | transfer | 365/452 | 20 | 91.78% | [86.83, 95.90] % | observed_subset_only |

## 探索性控制变量分析

线性概率模型包含提示、原子项、条件数、依赖深度、任务和观察游戏固定效应；按44模板用HC1 sandwich，正态近似区间。未把“总规则=原子项+helper”三者同时纳入，避免精确共线性。完整交互/策略仍与模板混杂，不作因果归因。

| 变量 | 每单位概率变化 | 模板簇近似95%区间 | 三结构系数Holm p |
| --- | --- | --- | --- |
| payoff_atoms | -2.16个百分点 | [-3.32, -1.00] % | 0.0007856667093888757 |
| conditional_rules | +0.28个百分点 | [-0.29, 0.85] % | 0.3409950471418939 |
| dependency_depth | -4.44个百分点 | [-7.03, -1.85] % | 0.001553308182470042 |

设计矩阵秩14/14；416/1623个线性预测落在[0,1]外，不能把该模型当校准概率模型或据此筛选最终增强。系数仅为补充关联敏感性，簇间仍共享5游戏主干，标准误可能偏乐观。

深度6层只有一个模板；顺序敏感层的错误较多不等于已证明模型混淆先后顺序。E9/E13等在具体输出缺乏足够证据时仍归因未知；数值匹配错误路径也只是候选解释。
机器可读依据：`../results/phase1_partial_analysis_v1/`；图表：`../figures/phase1_partial_analysis_v1/`；复现入口：`../scripts/analyze_phase1_partial.py`。原始响应不覆盖，旧服务商DeepSeek70份不进入官方DS主结果。
