# 新确认失败与候选协议边界

本轮v3.1 Prompt确认10/12，当前v3评分器、语义与确定性规范化完全未改；不能以终止块提案重评历史成绩。该提案VERSION=payoff-answer-v4-terminal-PROPOSAL，尚未正式采纳或真实确认。完整整对象Schema缺answer已在本批消失，但重复解释转义失败仍阻塞发布。新协议必须在正式测试前独立定版，不得按正式结果选择格式。

---

# 正式候选评分协议v3（2026-12-13预声明）

版本：payoff-answer-v3。只对新请求生效；旧v0.4严格主成绩不改写。最终数据冻结时保存本协议、Prompt及评分源码哈希，此后禁止按正式模型结果调整。

每题输出一个JSON对象，answer的值直接为：T1规则ID数组；T2单个精确数值；T3参与者→数值映射；T4 JSON布尔；T5参与者标识字符串；T6单个字段数值。可选explanation必须为字符串。Direct和分步提示的最终答案格式、检查器和评分完全相同。

## 事先固定的表示规则

允许整数、有限JSON小数（Decimal解析，避免二进制float误差）、十进制数值字符串和精确分数字符串。2、2.0、"2.00"、"4/2"等价。映射键和ID列表顺序不计；列表不可重复、ID必须存在。参与者集合必须精确一致。布尔不充当整数。不允许单位、算术表达式、字符串指数、缺字段、额外答案、多解候选或重复JSON键；不从损坏JSON中截取最后答案。数值串≤128字符，Decimal指数绝对值≤128，分母非零。

预声明的有限恢复仅用于Semantic Answer Accuracy：完整JSON的裸类型答案；或单项/条件/识别任务唯一的旧value/active/rule_ids包装。没有补字段、丢弃额外参与者、猜真假、取多个答案之一、改数字或依据规则修答案。这些恢复不计Protocol Compliance。

## 指标与分母

主指标：三个任务书核心任务T1/T2/T3的Semantic Answer Accuracy等权宏平均；每任务分母含缺失及无法解释的输出。T1按规则集合精确匹配，T2精确有理数，T3全部参与者精确匹配。

必须同时报告Protocol Compliance（完整外层与内层合法/所有题）、Semantic Answer Accuracy（允许上述有限表示恢复的正确题/所有题）、End-to-End Accuracy（协议合法且语义答案正确/所有题）。次指标为核心任务End-to-End宏平均、各任务准确率、T1宏/微F1、ID/OOD分组及对照组指标。不给辅助诊断任务高分掩盖核心任务失败的机会。

在线调用inspect_response；离线score_one/score_protocol_v3调用同一inspect_response及canonical。形状监测不读标准答案。推理仅序列化6个公开字段；进程审计钩子拒绝普通Python对private_gold与私有oracle模块的读取。该钩子属于工程防误读，不是恶意代码操作系统沙箱；没有运行任何模型生成代码。

语义答案正确不等于完整推理过程或内在规则理解已被证明。有限测试不构成形式化证明。统计按模板/对照家族聚类；不同游戏和模板复杂度混杂，不作单因素因果结论。


## 原48次真实复测与Prompt整改边界

原v3 Prompt真实合规31/48，未通过原46/48门；预声明评分规则与主成绩保持不变。预备Prompt-v3.1仅把answer_format展示为整个回复Schema并明确解释引用，仍使用同一v3解析/语义评分。新的12次确认需独立授权，前瞻门见protocol_confirmation_budget.md，不回溯作用于原48结果。原调用前协议正文快照位于results/protocol_retest_v3_preflight/evaluation_protocol.md。
