# 最终正式预算草案（未授权）

| 准确ID/家族 | 服务商 | 依据 | Thinking请求 | 输入/输出估计tokens | 官方输入/输出元/M | 正常调用 | 估算元 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen3.7-flash-2026-07-15 / Qwen | 千问AI平台 | 四家族同接口对照；成本/代际差异 | enable_thinking=false | 10515000/1102200 | 0.2/0.8 | 2103 | 2.98476 |
| deepseek-v4.1-flash-1017 / DeepSeek | 千问AI平台 | 四家族同接口对照；成本/代际差异 | enable_thinking=false | 10515000/1102200 | 2/8 | 2103 | 29.8476 |
| glm-5.1 / GLM | 千问AI平台 | 四家族同接口对照；成本/代际差异 | enable_thinking=false | 5270000/158100 | 6/24 | 1054 | 35.4144 |
| kimi-k2.6 / Kimi | 千问AI平台 | 四家族同接口对照；成本/代际差异 | enable_thinking=false | 5270000/158100 | 6.5/27 | 1054 | 38.5237 |


- [qwen3.7-flash-2026-07-15官方模型页](https://platform.qianwenai.com/docs/models/qwen3-7-flash)
- [deepseek-v4.1-flash-1017官方模型页](https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash)
- [glm-5.1官方模型页](https://platform.qianwenai.com/docs/models/glm-5-1)
- [kimi-k2.6官方模型页](https://platform.qianwenai.com/docs/models/kimi-k2-6)

所有价格为每百万tokens原价，不假设缓存优惠；Qwen/GLM取≤32k阶梯，DeepSeek取忙时，Kimi按固定价。2026-12-13已核实；本轮DeepSeek页面工具重取失败，保留同日此前官方快照证据，正式调用前必须再确认。Qwen/DeepSeek为指定快照；GLM/Kimi是服务商别名，不能保证权重不可变。

核心四模型Direct同1049题=4196次；专项Qwen/DeepSeek各1049分步=2098次；兼容性每模型5道开发题覆盖ID列表、数值、主体映射、布尔和主体字符串=20次。正常共6314次，其中正式6294、接入20；含重试最多6946尝试。输入按5000 tokens/次、Direct输出150/分步900规划，合计估算106.77046元，建议硬上限150元。调用数和金额同时封顶；未知失败保留完整保守预留，缓存不重复计真实调用。

所需Key：优先复用本机千问LLM_API_KEY，无需先索取另外三家Key，但账户是否已开通这三模型尚未实测。未配置GPT/Gemini/Claude，不编造其ID/价格/可用性。独立20次接入检查获未来正式预算授权才执行；遇权限/Thinking/协议不符立即停，不静默换模型或参数。

串行6RPM最低派发17.54小时，规划18—36小时，含网络失败可更长；断点恢复使用相同清单/缓存。This is a proposal, not a charge:不存在本轮150元正式授权。原48次2元授权已经结束，另12次Prompt确认也不包含正式测试或其他模型。
