# 阶段性离线统计分析报告

阶段性离线分析，快照：2026-12-15T19:18:41.481843+08:00。本报告不是完整正式实验结果；新增API调用0，Benchmark/Prompt/Gold/主评分器/SAP均未修改。结论限于已观察覆盖，原完整A方案仍未完成。

## 四类冻结指标

| 方法 | n | Strict PC | Deterministic Extractability | SAA | E2E | 不可提取数 | 可提取但语义错 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Direct | 812 | 92.24% | 92.24% | 58.87% | 58.87% | 63 | 271 |
| Stepwise | 811 | 99.88% | 99.88% | 94.20% | 94.20% | 1 | 46 |


SAA分母为该cell已收到的全部正式响应，包含不可提取；E2E还要求严格PC。可提取不等于格式合规，GLM等旧响应中的整段保守恢复仍记PC失败。观察分母不同，原始Micro只能描述各自已完成集合，主要提示比较用C共同811题。

| 方法 | 响应n | 模板数 | 总体Micro SAA | 95%模板区间 | 核心三任务Macro SAA | 核心Macro 95%区间 | 辅助Micro SAA |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Direct | 812 | 44 | 58.87% | [54.17, 63.61] % | 37.71% | [31.56, 43.92] % | 92.31% |
| Stepwise | 811 | 44 | 94.20% | [91.49, 96.39] % | 91.23% | [87.31, 94.65] % | 99.72% |


## Micro与Macro

| 方法 | 六任务等权Macro | 核心三任务等权Macro | 已观察游戏等权Macro | 游戏覆盖 | 已观察模板等权Macro | 模板覆盖 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | 65.49% | 37.71% | 58.89% | 5/6 | 60.10% | 44/56 |
| Stepwise | 95.47% | 91.23% | 93.95% | 5/6 | 94.21% | 44/56 |

游戏Macro是5个观察游戏平均，不是6游戏Macro；模板Macro是44个观察模板平均，不是56个正式模板平均。核心三任务都有覆盖。

## 配对与相关性

| 配对估计量 | 实际结果 |
| --- | --- |
| 共同题数/模板/游戏 | 811/44/5 |
| 核心等权Macro差（Stepwise−Direct） | +53.52个百分点 |
| 核心Macro差95%模板Bootstrap区间 | [47.49, 59.35] % |
| 总体Micro配对差 | +35.39个百分点 |
| 总体Micro差95%模板Bootstrap区间 | [31.14, 39.83] % |
| 共同题上的相对错误率下降 | 85.93% |
| 5游戏家族符号翻转原始p | 0.0625 |
| McNemar精确p（仅补充，题对独立假设不满足） | 9.848e-81 |


主统计单位是模板簇，2000次percentile Bootstrap，seed20261215；同状态组相关被嵌套在模板簇中。区间条件于现有覆盖，不补偿缺失机制，也不囊括五游戏家族全部相关性。5家族双侧精确符号翻转最小分辨率为0.0625；不能把模板区间不含0写成“跨游戏家族检验p<0.05”。原完整A的8项Holm族尚未齐全，不报告完整族确认性显著结论。

## 多重比较与新增分析范围

主核心Macro比较保留冻结统计函数；原八比较Holm未完整。任务/分区/难度的探索性符号翻转p按每个维度内可比较层分别Holm；至少20题及5模板才进入该探索族。按单游戏分层只有一个家族，符号翻转不具备跨游戏推断能力。McNemar只作独立题假设下的敏感性补充，不以极小p掩盖簇相关。

## 不确定性局限

少于2模板不估计聚类区间；少于20题或5模板标证据不足。即使n≥20，只有1模板的深度6层不能当20个独立结构。所有区间均未校正队列缺失偏差。
## 任务分解

| 方法 | task_type | 已完成/计划 | 模板 | SAA | 95%模板区间 | 证据范围 |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | binding | 97/124 | 44 | 94.85% | [90.22, 98.91] % | observed_subset_only |
| Direct | combined | 183/235 | 44 | 16.39% | [9.14, 25.29] % | observed_subset_only |
| Direct | condition | 153/199 | 44 | 84.97% | [78.21, 90.74] % | observed_subset_only |
| Direct | identification | 168/221 | 44 | 25.60% | [16.57, 34.94] % | observed_subset_only |
| Direct | single | 97/124 | 44 | 71.13% | [61.80, 80.22] % | observed_subset_only |
| Direct | subject | 114/146 | 44 | 100.00% | [100.00, 100.00] % | observed_subset_only |
| Stepwise | binding | 97/124 | 44 | 100.00% | [100.00, 100.00] % | observed_subset_only |
| Stepwise | combined | 183/235 | 44 | 87.98% | [80.22, 94.71] % | observed_subset_only |
| Stepwise | condition | 152/199 | 44 | 100.00% | [100.00, 100.00] % | observed_subset_only |
| Stepwise | identification | 168/221 | 44 | 85.71% | [78.21, 91.81] % | observed_subset_only |
| Stepwise | single | 97/124 | 44 | 100.00% | [100.00, 100.00] % | observed_subset_only |
| Stepwise | subject | 114/146 | 44 | 99.12% | [97.35, 100.00] % | observed_subset_only |


## 博弈分解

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
