# 语义对照与控制变量设计

| 对照关系 | 对数 |
| --- | --- |
| state_semantic_change | 74 |
| state_semantic_invariance | 70 |
| query_scope_change | 48 |
| rule_order_semantic_change | 36 |
| text_invariance | 36 |
| rename_equivariance | 36 |


状态对照每次仅改变一个行动/金额输入；48个合法反事实状态各检查T1、T3、T4。并不强制输出变化：标准答案独立核验后，74对变化、70对不变，分别统计。主体范围对照只改目标参与者或所查询编号规则。36对计税顺序题固定输入、规则ID与文本排列，比较“税后免税补助”与“补助后计税”；这属于真实规则语义变化。

词面改写仅使用已审核的少量同义替换并逆序排列，范围较窄，不能代表自由自然语言鲁棒性。重命名将参与者及对应字段改为X/Y/Z，保留行动符号；按参与者映射检验等变性，不能直接比较原标签字符串。规则的执行顺序由明示依赖决定，所以这些排列交换合法。

public contrast_pairs.jsonl只含配对成员与干预类别，不含答案关系。expected_relation与逐对核验结果只存private_gold/formal_v05_contrast_gold.jsonl。预测器不能读取该私有文件。

指标：Item Accuracy按题；Pair Accuracy要求两题均正确；Contrastive Accuracy限定gold变化对，仍要求两端正确；Semantic Response Accuracy只要求预测满足正确变化/不变/重命名关系，不能代替答案正确率；Invariance Consistency限定不变对，并同时报告两题都错但一致的次数。缺任一端不私自补答案，报告可评测pair数量。

dev起点的对照仍在dev；ID→Paraphrase锚点共享是事先声明的成对迁移设计，非未见模板OOD。已知参数变化与组合/结构泛化分开统计。所有关系都是有限实例验证，不是普遍性质证明；没有模型参与挑选“容易让它错”的对照。


最终300关系的预期答案关系为：{"different": 157, "equal": 107, "equivariant": 36}。共532个唯一题成员，含Dev和heldout，不能与2419再相加；284关系两端都在heldout，可用于正式对照分析。
