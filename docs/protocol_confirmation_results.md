# 12次真实协议确认结果（2026-12-13）

**未通过前瞻工程门，不能冻结Benchmark v1.0。** 原31/48成绩不变，本轮10/12也不经事后适配重评。

| 设置 | 协议合规 | 语义答案准确 | 端到端准确 | 可解释响应 | 规范化触发 |
| --- | --- | --- | --- | --- | --- |
| direct | 5/6 | 3/6 | 3/6 | 5 | 0 |
| step_by_step | 5/6 | 3/6 | 3/6 | 5 | 0 |


冻结门为总合规≥11/12、每提示≥5/6、缺answer外层0、格式类别不重复、在线离线一致、无截断。实际10/12；两提示各5/6达到单组门，但同一独裁者识别题出现两次invalid_JSON，总数及重复类别两项失败。缺外层0，不代表剩余JSON问题已经解决。

| 样本 | 提示 | 错误 | 位置 |
| --- | --- | --- | --- |
| ret3-dictator-v1-s5-identification | direct | JSONDecodeError | Invalid control character at: line 7 column 2041 (char 2085) |
| ret3-dictator-v1-s5-identification | step_by_step | JSONDecodeError | Expecting ',' delimiter: line 7 column 1574 (char 1618) |


Direct解释含未转义换行，分步解释存在字符串分隔/引号错误；两份finish_reason都是stop，故不归为输出截断。本次Schema写在Prompt中，native_schema=false，不是原生受约束解码。原始答案没有被补字段、改JSON或由LLM重生成。

12次正常响应、12次网络尝试，0重试、0缓存复用，输入8158、输出4386、总12544 tokens；原价估算0.0051404元，保守最高阶梯账本0.0308424元，非服务商实扣账单。没有越16尝试/1元；阶段已completed/disabled，未用余量不得转用。

在线与离线全量monitor字段一致12/12，规范化触发0；2份不可解释JSON弃权，4份可解释语义错误，6份正确。囚徒困境两提示都把公开P=3错误绑定为8；拍卖两提示answer=false但解释推得winner=A、命题为真。后者记录答案/解释不一致，不把原因猜为算术错误。非法独裁者输出不根据末尾意向答案补判。

调用前样本、Prompt、Schema、配置、原评分源码/协议及门槛已存results/protocol_confirmation_v31_preflight/source_snapshot；实际12请求与清单一致。48份旧复测及144份历史响应不覆盖。逐题分数、完整响应、原始SHA与审计见results/protocol_confirmation_v31及同名_raw。

6道有针对性的开发题不是总体性能估计，两种提示也不是独立12道题。即使通过也只能支持有限可行性；本次没有通过。接下来采用不同的最简终止答案协议提案，见protocol_engineering_options.md；只做了工程实现与测试，新增真实调用必须另行授权，不继续重复同一JSON解释实验。
