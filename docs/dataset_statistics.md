# 最终候选数据质量报告

| 层次 | 题数 | 关系 |
| --- | --- | --- |
| 全候选 | 2419 | 集合总数 |
| Development | 376 | 与heldout按题和状态组不交叉 |
| Heldout候选总池 | 2043 | 含核心和诊断两个不交叉子集 |
| Heldout核心T1/T2/T3 | 1041 | heldout子集 |
| Heldout辅助T4/T5/T6 | 1002 | heldout子集 |
| 正式实验固定选择 | 1049 | heldout子集：核心580+辅助469 |
| 对照关系成员 | 532 | 覆盖Dev和heldout；与核心/诊断重叠，不能再相加 |
| 对照关系 | 300 | 关系数不是新增300题 |


2419题均保留，没有为了规模或模型失败增删题。376开发题/64组与2043heldout题/356组分开；532对照成员中开发32、heldout500，300关系中284关系可在heldout完整评价。ID→Paraphrase为明示成对共享，非随机泄漏。

270个同游戏模板对全部存在合法状态收益差异，闭式/事件/注释一致；私有见证formal_v05_semantic_witnesses.json。它证明这些模板在其同域投影下不是纯数值重复，不证明60种完全独立机制或跨游戏函数可比较。6000有放回随机状态与所有固定/反事实状态通过；完全重复0，未预设的组跨分区重叠0，已知旧模型同输入非开发重用0。

发布前发现税池规则的“征收并汇总”措辞可能让helper被误读为再次扣税，已澄清仅计算中间量；候选原文归档data/archive/formal_candidate_v05_pre_final_quality。只修改该条文字，Gold字节哈希、ID、状态、任务及划分均保持不变；更正证据results/benchmark_final_audit_v05/clarification_delta.json。当前候选SHA256为cdd06cb25ea4a5c331b522de10f97e0d78db72d2500f7e447e1ae7f75a37821b。

剩余阻塞是协议，不是以上离线答案一致性：原48份严格合规31份，系统性Direct封装失败；新Prompt需独立授权确认。不能将91项工程测试当作真实协议已过。独立人类审核、自由自然语言改写、跨游戏OOD、预训练污染不可验证是披露局限，不单独无限推迟合理发布。

## 经济博弈

| 类别 | 数量 |
| --- | --- |
| public_goods | 404 |
| trust | 404 |
| ultimatum | 399 |
| prisoners_dilemma | 404 |
| dictator | 404 |
| auction | 404 |


## 任务

| 类别 | 数量 |
| --- | --- |
| identification | 444 |
| single | 372 |
| combined | 415 |
| condition | 420 |
| subject | 396 |
| binding | 372 |


## 状态组/分区

| 类别 | 数量 |
| --- | --- |
| development | 64 |
| id_test | 78 |
| structural_ood | 168 |
| counterfactual_rule | 42 |
| compositional_ood | 56 |
| paraphrase_test | 12 |


## ID/OOD题数

| 类别 | 数量 |
| --- | --- |
| development | 376 |
| id_test | 461 |
| structural_ood | 944 |
| counterfactual_rule | 246 |
| compositional_ood | 320 |
| paraphrase_test | 72 |


## 结构难度题数

| 类别 | 数量 |
| --- | --- |
| base_low | 972 |
| composed_high | 406 |
| composed_medium | 1041 |


## 模板依赖深度

| 类别 | 数量 |
| --- | --- |
| 3 | 22 |
| 5 | 8 |
| 6 | 2 |
| 4 | 16 |
| 2 | 12 |


## 收益交互模板覆盖

| 类别 | 数量 |
| --- | --- |
| additive | 36 |
| redistribution | 15 |
| subtractive | 29 |
| conditional_additive | 22 |
| snapshot | 42 |
| transfer | 28 |
| override | 8 |
| order_sensitive | 12 |
| cross_agent_coupling | 6 |
| conditional_activation | 6 |
| conditional_propagation | 6 |
| multiplicative_transfer | 13 |
| mutual_exclusion | 20 |


## 语义对照类别

| 类别 | 数量 |
| --- | --- |
| state_semantic_change | 74 |
| state_semantic_invariance | 70 |
| query_scope_change | 48 |
| rule_order_semantic_change | 36 |
| text_invariance | 36 |
| rename_equivariance | 36 |


结构难度是预先确定的操作性分层，不是已经由模型分数验证的难度。规则类型可重叠，覆盖数不能相加当总模板数。完整60模板逐项分布与签名见final_quality_statistics.json及私有structural_signatures。
