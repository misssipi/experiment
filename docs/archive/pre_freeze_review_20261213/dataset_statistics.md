# v0.5候选数据统计

| 维度 | 数量 |
| --- | --- |
| 博弈家族 | 6 |
| 模板ID | 60 |
| 基础主干 | 18 |
| 新增结算组合模板 | 42 |
| 经典博弈机制独立数 | 6 |
| 规范状态组 | 360 |
| 全部状态组 | 420 |
| 规范题 | 2160 |
| 全部题 | 2419 |
| 非开发题 | 2043 |
| 语义/不变性成对关系 | 300 |
| 完全重复题 | 0 |


| task | 题数 |
| --- | --- |
| identification | 444 |
| single | 372 |
| combined | 415 |
| condition | 420 |
| subject | 396 |
| binding | 372 |


| split | 题数 |
| --- | --- |
| development | 376 |
| id_test | 461 |
| structural_ood | 944 |
| counterfactual_rule | 246 |
| compositional_ood | 320 |
| paraphrase_test | 72 |


Development：原18模板的前两状态，加public_goods/trust的v3/v4全部状态及其dev对照；ID：已见基础模板的新数值状态；Compositional OOD：其他4游戏×v3/v4，基本主干与政策原语均在dev出现，但组合未见；Structural OOD：v5/v6/v7/v8结算结构开发未见，包含新原语与结构共同变化，非纯拓扑单因素；Counterfactual Rule：v9明确非默认的罚款—补偿契约，不声称单独隔离“常识覆盖效应”；Paraphrase：ID锚点的有限词面和重命名变体。

Cross-Game OOD未实现，六类机制均在dev可见。一个模板可跨dev/ID是预定ID设计；OOD模板不以数值随机划分伪装未见结构。配对ID/Paraphrase、v6/v7规则语义对照共享有意控制因素，必须聚类统计。

全库SHA256：`0a5a88a00d41cc8b83caf7c1c746faf5f5611d7cbc4a04bc69e2987d74ab7613`。统计脚本与manifest可复算；数量不是独立统计样本数。

这里的ID/OOD均相对于项目开发、校准及Prompt设计分布，不是对大模型预训练见闻的可验证声明。正式主组是零样例规则条件推理，外部模型不会先训练本项目Dev；因此ID/OOD差异不能自动解释为学习后组合泛化，且结构OOD仍与新机制/复杂度变化混杂。
