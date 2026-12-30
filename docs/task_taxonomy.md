# 第一阶段任务协议

|任务|输入与问题|输出|评分|
|---|---|---|---|
|T1 identification|当前规则中直接规定A收益且已触发的规则块编号；无条件零额仍适用|answer.rule_ids去重字符串列表|宏P/R/F1及集合EM，空集有明确定义|
|T2 single|明确指定一个收益分量，排除题目明确注明的其他项|answer.value精确数字字符串|数值EM及有效数字MAE|
|T3 combined|所有评测参与者最终净收益|answer中A/B或A/B/C映射|全参与者EM，逐字段准确率、MAE|
|T4 condition|明确命题的真假|answer.active严格JSON boolean|Accuracy；不接受1或字符串true|

四任务来自同一group，重排也沿用group，不能当独立样本。T1当前直接对象固定A，尚不能完整衡量收益来源标签与主体识别；条件独立问题覆盖若干机制，不声称穷尽所有原子条件。

Direct只要求answer；step_by_step额外要求explanation字符串，答案结构相同。解释不做自动语义打分，也不视为模型内部思考。两种提示均关闭API额外Thinking（对Qwen）；原生Schema不用于主比较，避免接口专用能力与收益能力混杂。旧v0.1/v0.2的T编号定义不同，不合并成绩。

## 当前v0.4修订（调用前冻结）
T1明确为指定参与者的最终生效直接记账规则，即范围B∩触发C；文本存在性A与前置依赖D不在本题答案中。一个编号只对应一个主体的经济收益项或一个中间量；无条件0额生效，被覆盖项不生效。T4单独判断明确命题。详见shortcut_baseline_report.md与phase1_pilot_protocol.md。v0.3任务语义粒度不同，成绩不可简单合并。
