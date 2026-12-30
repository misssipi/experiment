# 48次真实协议复测结果（2026-12-13）

结论：原预注册v3门**未通过**。调用前固定的≥46/48、各设置≥23/24及无系统性任务失败条件保持不变；实际31/48。旧144响应及其严格成绩也未覆盖。

| 设置 | 响应 | Protocol Compliance | Semantic Answer Accuracy | End-to-End Accuracy | 表示恢复 | 可判语义错 | 弃权 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| direct | 24 | 8/24 | 9/24 | 6/24 | 16 | 15 | 0 |
| step_by_step | 24 | 23/24 | 21/24 | 21/24 | 0 | 2 | 1 |


| 设置 | 任务/答案类型 | 合规/题数 |
| --- | --- | --- |
| direct | identification | 0/6 |
| direct | single | 2/6 |
| direct | combined | 0/6 |
| direct | condition | 6/6 |
| step_by_step | identification | 6/6 |
| step_by_step | single | 6/6 |
| step_by_step | combined | 6/6 |
| step_by_step | condition | 5/6 |


所有48次网络尝试均成功，无重试、无截断；模型返回快照均为qwen3.7-flash-2026-07-15。输入27440、输出7577 tokens。按官方原价估算0.0115496元，最高阶梯保守账本0.0692976元；未取得服务商账单，不称为已知实扣金额。

16份裸答案缺answer外层、1份分步解释含未转义双引号；17份格式异常全部在线识别，与离线一致。16次表示恢复只在预声明Semantic指标使用，原JSON损坏不做最后答案抽取。24题Gold重算与独立闭式/账本/原子注释交叉一致；17份可解释的语义错、1份因JSON损坏而弃权，不能把18份主指标不正确全部叫作规则理解错误。

详细逐题/错误证据/成本/原始哈希：results/protocol_retest_v3/response_audit.jsonl、semantic_error_review.jsonl、detailed_audit.json、raw_sha256.json；原始响应48份在results/protocol_retest_v3_raw。调用时Prompt/评分源码与冻结内容一致。新独立phase权限声明在原批次结束后才加入，不追改原实验。

新Prompt-v3.1只明确整个回复Schema与解释字符串引用，不改变v3评分器。其独立12请求确认状态：已执行，未通过。原31/48失败不会因新试验通过而改写。新旧样本/Prompt不同，分数变化不能全归因于格式修复或解释步骤。
