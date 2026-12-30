# 本轮72份真实核验后的状态

四模型均已用现有Key成功访问，返回ID与请求一致；六设置工程提取门通过。旧文中“尚未实测”仅描述此前状态，由model_compatibility_report.md与cross_model_protocol_validation.md取代。统一请求temperature0、enable_thinking=false、max_tokens2048，无原生Schema；仅能核实可观察响应，不能证明服务内部实施。

---

# 四模型接口专项复核（2026-12-13）

本轮只执行12次Qwen开发确认。其他三模型账户权限、参数被服务端实际采用及输出兼容性尚未实测，正式预算没有授权。共用已核实千问AI平台OpenAI兼容端点；不能把页面列出模型等同本账户已开通。

| 精确API ID | 上下文/最大输出tokens | 原生结构化输出（文档） | 公布RPM/TPM | 原价输入/输出（元/百万tokens） |
|---|---:|---|---:|---:|
| qwen3.7-flash-2026-07-15 | 1000000/131072 | 支持 | 30000/5000000 | ≤32k：0.2/0.8；≤256k：0.6/2.4；以上：1.2/4.8 |
| deepseek-v4.1-flash-1017 | 1000000/393216 | 支持 | 15000/1200000 | 忙时2/8，闲时1/4 |
| glm-5.1 | 202745/131072 | 支持 | 500/1000000 | ≤32k：6/24；以上：8/28 |
| kimi-k2.6 | 262144/16384 | **不支持** | 500/1000000 | 6.5/27 |

来源为平台模型页：[Qwen快照](https://platform.qianwenai.com/docs/models/qwen3-7-flash)、[DeepSeek快照](https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash)、[GLM](https://platform.qianwenai.com/docs/models/glm-5-1)、[Kimi](https://platform.qianwenai.com/docs/models/kimi-k2-6)。本轮DeepSeek页面成功读取了快照、价格和限流段，解决上一轮“页面重取失败”的待核实项。闲时为UTC+8 22:00至次日08:00；预算仍按忙时且不计缓存折扣。价格是平台原价，非三家原厂直连价格或本账户优惠账单。

Qwen和DeepSeek是命名快照；GLM/Kimi是平台别名，权重不可变性无法保证，保存每份response.model和时间戳。平台只控制服务入口，并未控制四家族训练、默认采样器等因素；研究结论限定这些模型/服务设置。

统一请求enable_thinking=false。平台[思考文档](https://platform.qianwenai.com/docs/developer-guides/text-generation/thinking)列出Qwen/DeepSeek/GLM/Kimi相关混合模式，其中GLM默认开、Kimi K2.6默认关。API接受参数、没有可观察reasoning_content/reasoning_tokens不等于证明内部推理实现一致。本轮Qwen12份均无可观察reasoning_content；其他三模型待Batch0。

[OpenAI Chat参数文档](https://platform.qianwenai.com/docs/api-reference/chat/openai-chat)与[DashScope参数说明](https://platform.qianwenai.com/docs/api-reference/chat/dashscope)已读取；temperature合法范围[0,2)，本项目请求0。第三方默认温度不同，不能把默认设置当统一0，更不能用HTTP200证明服务端没有钳制。Qwen温度0的重复输出也不是普遍确定性证明。各家族未设置的采样参数可能不同，作为服务默认差异披露，不为“统一”捏造模型不支持的参数。

max_tokens=2048低于四模型公布输出上限，本轮无截断，但不能证明所有正式题都足够。12份中最长1563输出tokens，Direct还出现不按指令给长解释，故Direct150/Step900只是预算情景。任何length/异常finish需工程暂停，不按正确率判断是否加长；若改上限须发布新的实验配置并评估一致性，不静默改请求。

关键公平性决定：**不使用统一原生Schema**，因为Kimi页面明确不支持；[结构化输出说明](https://platform.qianwenai.com/docs/developer-guides/text-generation/structured-output)还指出不支持Schema时可能HTTP200但不受Schema约束。因此本轮是Prompt内完整Schema实验，不是原生约束实验。若选择原生Schema只能作单独工程对照，不能冒充四模型相同条件。

公布配额不等于账户当前额度或并发限制。[限流文档](https://platform.qianwenai.com/docs/developer-guides/administration/rate-limits)说明账户/业务空间及动态限流，429可能来自RPM、TPM或突增保护。候选计划保守串行6RPM，遇429按既有退避/重试和预算计数；不得切换模型以绕过限制。实际账户限额仍待控制台或获批Batch0记录。

5000输入tokens并非实测均值。真实Prompt字节/字符统计、Qwen用量缩放及输出长尾见formal_experiment_budget.md与results/protocol_confirmation_v31/engineering_audit.json；其他模型的精确tokenizer尚未取得，不把字符数直接称token数。
