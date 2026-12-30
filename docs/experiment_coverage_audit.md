# 正式响应覆盖率与缺失机制审计

阶段性离线分析，快照：2026-12-15T19:18:41.481843+08:00。本报告不是完整正式实验结果；新增API调用0，Benchmark/Prompt/Gold/主评分器/SAP均未修改。结论限于已观察覆盖，原完整A方案仍未完成。

## 快照与精确集合

| 集合 | 定义 | 数量 |
| --- | --- | --- |
| A | 官方Direct已获得响应 | 812 |
| B | 官方Stepwise已获得响应 | 811 |
| C | 同sample_id两提示都获得响应 | 811 |
| D-Direct | 两个端点均有Direct响应的完整关系 | 222 |
| D-Stepwise | 两个端点均有Stepwise响应的完整关系 | 221 |
| E-四模型Direct | 实际四模型共同题 | 40 |

所有集合ID位于analysis_sets.json，选择不读取正确率。响应格式错误仍是“已完成响应”，不从A/B/C剔除。

## 博弈覆盖与缺失集中

| 方法 | 博弈 | 已完成/计划 | 覆盖率 |
| --- | --- | --- | --- |
| Direct | auction | 191/191 | 100.00% |
| Direct | dictator | 191/191 | 100.00% |
| Direct | prisoners_dilemma | 172/172 | 100.00% |
| Direct | public_goods | 153/153 | 100.00% |
| Direct | trust | 105/153 | 68.63% |
| Direct | ultimatum | 0/189 | 0.00% |
| Stepwise | auction | 191/191 | 100.00% |
| Stepwise | dictator | 191/191 | 100.00% |
| Stepwise | prisoners_dilemma | 172/172 | 100.00% |
| Stepwise | public_goods | 153/153 | 100.00% |
| Stepwise | trust | 104/153 | 67.97% |
| Stepwise | ultimatum | 0/189 | 0.00% |


按data/selection固定顺序、官方服务商优先、题目ID排序并交错两提示执行。新增1609成功请求正好覆盖官方队列index0—1608，下一请求index1609失败；复用14份另列。缺失是固定执行前缀与现金停机相结合的结果，不假设MCAR或MAR。最后通牒完全缺失，信任尾部缺失，模板观察44/计划56。不能据当前分布作完整六博弈平均能力结论。

## 任务/核心与辅助/分区/结构覆盖

### task_type

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | binding | 97/124 | 78.23% | 44/56 |
| Direct | combined | 183/235 | 77.87% | 44/56 |
| Direct | condition | 153/199 | 76.88% | 44/56 |
| Direct | identification | 168/221 | 76.02% | 44/56 |
| Direct | single | 97/124 | 78.23% | 44/56 |
| Direct | subject | 114/146 | 78.08% | 44/56 |
| Stepwise | binding | 97/124 | 78.23% | 44/56 |
| Stepwise | combined | 183/235 | 77.87% | 44/56 |
| Stepwise | condition | 152/199 | 76.38% | 44/56 |
| Stepwise | identification | 168/221 | 76.02% | 44/56 |
| Stepwise | single | 97/124 | 78.23% | 44/56 |
| Stepwise | subject | 114/146 | 78.08% | 44/56 |

### task_family

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | auxiliary | 364/469 | 77.61% | 44/56 |
| Direct | core | 448/580 | 77.24% | 44/56 |
| Stepwise | auxiliary | 363/469 | 77.40% | 44/56 |
| Stepwise | core | 448/580 | 77.24% | 44/56 |

### split

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | compositional_ood | 108/146 | 73.97% | 6/8 |
| Direct | counterfactual_rule | 77/117 | 65.81% | 4/6 |
| Direct | id_test | 205/246 | 83.33% | 15/18 |
| Direct | paraphrase_test | 60/72 | 83.33% | 5/6 |
| Direct | structural_ood | 362/468 | 77.35% | 19/24 |
| Stepwise | compositional_ood | 108/146 | 73.97% | 6/8 |
| Stepwise | counterfactual_rule | 77/117 | 65.81% | 4/6 |
| Stepwise | id_test | 205/246 | 83.33% | 15/18 |
| Stepwise | paraphrase_test | 60/72 | 83.33% | 5/6 |
| Stepwise | structural_ood | 361/468 | 77.14% | 19/24 |

### difficulty

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | base_low | 304/435 | 69.89% | 17/24 |
| Direct | composed_high | 115/135 | 85.19% | 6/7 |
| Direct | composed_medium | 393/479 | 82.05% | 21/25 |
| Stepwise | base_low | 304/435 | 69.89% | 17/24 |
| Stepwise | composed_high | 115/135 | 85.19% | 6/7 |
| Stepwise | composed_medium | 392/479 | 81.84% | 21/25 |

### payoff_atoms

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | 10 | 148/158 | 93.67% | 8/8 |
| Direct | 12 | 149/149 | 100.00% | 8/8 |
| Direct | 14 | 17/17 | 100.00% | 1/1 |
| Direct | 3 | 12/12 | 100.00% | 1/1 |
| Direct | 4 | 41/53 | 77.36% | 2/3 |
| Direct | 5 | 18/59 | 30.51% | 1/3 |
| Direct | 6 | 147/165 | 89.09% | 9/10 |
| Direct | 7 | 83/141 | 58.87% | 4/7 |
| Direct | 8 | 139/179 | 77.65% | 7/9 |
| Direct | 9 | 58/116 | 50.00% | 3/6 |
| Stepwise | 10 | 147/158 | 93.04% | 8/8 |
| Stepwise | 12 | 149/149 | 100.00% | 8/8 |
| Stepwise | 14 | 17/17 | 100.00% | 1/1 |
| Stepwise | 3 | 12/12 | 100.00% | 1/1 |
| Stepwise | 4 | 41/53 | 77.36% | 2/3 |
| Stepwise | 5 | 18/59 | 30.51% | 1/3 |
| Stepwise | 6 | 147/165 | 89.09% | 9/10 |
| Stepwise | 7 | 83/141 | 58.87% | 4/7 |
| Stepwise | 8 | 139/179 | 77.65% | 7/9 |
| Stepwise | 9 | 58/116 | 50.00% | 3/6 |

### conditional_rules

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | 0 | 176/186 | 94.62% | 11/11 |
| Direct | 1 | 88/106 | 83.02% | 4/5 |
| Direct | 10 | 71/71 | 100.00% | 4/4 |
| Direct | 12 | 54/54 | 100.00% | 3/3 |
| Direct | 14 | 17/17 | 100.00% | 1/1 |
| Direct | 2 | 105/105 | 100.00% | 5/5 |
| Direct | 3 | 12/32 | 37.50% | 1/2 |
| Direct | 4 | 0/52 | 0.00% | 0/3 |
| Direct | 5 | 40/99 | 40.40% | 2/5 |
| Direct | 6 | 121/139 | 87.05% | 6/7 |
| Direct | 7 | 0/40 | 0.00% | 0/2 |
| Direct | 8 | 88/88 | 100.00% | 5/5 |
| Direct | 9 | 40/60 | 66.67% | 2/3 |
| Stepwise | 0 | 175/186 | 94.09% | 11/11 |
| Stepwise | 1 | 88/106 | 83.02% | 4/5 |
| Stepwise | 10 | 71/71 | 100.00% | 4/4 |
| Stepwise | 12 | 54/54 | 100.00% | 3/3 |
| Stepwise | 14 | 17/17 | 100.00% | 1/1 |
| Stepwise | 2 | 105/105 | 100.00% | 5/5 |
| Stepwise | 3 | 12/32 | 37.50% | 1/2 |
| Stepwise | 4 | 0/52 | 0.00% | 0/3 |
| Stepwise | 5 | 40/99 | 40.40% | 2/5 |
| Stepwise | 6 | 121/139 | 87.05% | 6/7 |
| Stepwise | 7 | 0/40 | 0.00% | 0/2 |
| Stepwise | 8 | 88/88 | 100.00% | 5/5 |
| Stepwise | 9 | 40/60 | 66.67% | 2/3 |

### dependency_depth

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | 2 | 159/212 | 75.00% | 9/12 |
| Direct | 3 | 308/414 | 74.40% | 17/22 |
| Direct | 4 | 230/288 | 79.86% | 12/15 |
| Direct | 5 | 95/115 | 82.61% | 5/6 |
| Direct | 6 | 20/20 | 100.00% | 1/1 |
| Stepwise | 2 | 159/212 | 75.00% | 9/12 |
| Stepwise | 3 | 307/414 | 74.15% | 17/22 |
| Stepwise | 4 | 230/288 | 79.86% | 12/15 |
| Stepwise | 5 | 95/115 | 82.61% | 5/6 |
| Stepwise | 6 | 20/20 | 100.00% | 1/1 |

### interaction_type

| 方法 | 层 | 完成/计划 | 覆盖率 | 观察/计划模板 |
| --- | --- | --- | --- | --- |
| Direct | additive | 529/617 | 85.74% | 28/32 |
| Direct | conditional_activation | 77/117 | 65.81% | 4/6 |
| Direct | conditional_additive | 395/413 | 95.64% | 19/20 |
| Direct | conditional_propagation | 77/117 | 65.81% | 4/6 |
| Direct | cross_agent_coupling | 69/105 | 65.71% | 4/6 |
| Direct | multiplicative_transfer | 157/205 | 76.59% | 9/11 |
| Direct | mutual_exclusion | 172/361 | 47.65% | 10/20 |
| Direct | order_sensitive | 196/246 | 79.67% | 10/12 |
| Direct | override | 97/149 | 65.10% | 5/8 |
| Direct | redistribution | 210/230 | 91.30% | 11/12 |
| Direct | snapshot | 547/731 | 74.83% | 29/38 |
| Direct | subtractive | 422/509 | 82.91% | 23/27 |
| Direct | transfer | 366/452 | 80.97% | 20/24 |
| Stepwise | additive | 528/617 | 85.58% | 28/32 |
| Stepwise | conditional_activation | 77/117 | 65.81% | 4/6 |
| Stepwise | conditional_additive | 395/413 | 95.64% | 19/20 |
| Stepwise | conditional_propagation | 77/117 | 65.81% | 4/6 |
| Stepwise | cross_agent_coupling | 69/105 | 65.71% | 4/6 |
| Stepwise | multiplicative_transfer | 156/205 | 76.10% | 9/11 |
| Stepwise | mutual_exclusion | 172/361 | 47.65% | 10/20 |
| Stepwise | order_sensitive | 195/246 | 79.27% | 10/12 |
| Stepwise | override | 97/149 | 65.10% | 5/8 |
| Stepwise | redistribution | 210/230 | 91.30% | 11/12 |
| Stepwise | snapshot | 546/731 | 74.69% | 29/38 |
| Stepwise | subtractive | 422/509 | 82.91% | 23/27 |
| Stepwise | transfer | 365/452 | 80.75% | 20/24 |

逐规则模板、逐group_id、所有结构层的长表保留coverage.csv/json，不将状态组数与题数混为一谈。对照计划284关系不是当前有效分母；D采用222/221完整关系。325次历史余额GET及1612次模型尝试保存在只读快照；3次失败中2次后续成功，1个失败题仍无响应。
机器可读依据：`../results/phase1_partial_analysis_v1/`；图表：`../figures/phase1_partial_analysis_v1/`；复现入口：`../scripts/analyze_phase1_partial.py`。原始响应不覆盖，旧服务商DeepSeek70份不进入官方DS主结果。
