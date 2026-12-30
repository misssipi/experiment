# 正式多模型预算草案（未授权）

| 模型ID | 家族 | 输入/输出原价(元/M) | 调用数 | 估算元 | 版本约束 |
| --- | --- | --- | --- | --- | --- |
| qwen3.7-flash-2026-07-15 | Qwen | 0.2/0.8 | 2100 | 2.9814 | dated snapshot |
| deepseek-v4.1-flash-1017 | DeepSeek | 2/8 | 2100 | 29.814 | named snapshot; busy tariff, no idle discount assumed |
| glm-5.1 | GLM | 6/24 | 1051 | 35.3136 | provider alias; immutable weights NOT guaranteed |
| kimi-k2.6 | Kimi | 6.5/27 | 1051 | 38.41405 | provider alias; immutable weights NOT guaranteed |


统一千问兼容接口，需现有LLM_API_KEY具有相应模型权限（未实测）。2026-12-13核实下列模型页；价格不含优惠和缓存折扣，DeepSeek按忙时，GLM按≤32k，客户端GLM预留用更高阶梯8/28。两种提示不使用原生Schema，避免Kimi不支持而造成条件不一致。

- [qwen3.7-flash-2026-07-15官方文档](https://platform.qianwenai.com/docs/models/qwen3-7-flash)
- [deepseek-v4.1-flash-1017官方文档](https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash)
- [glm-5.1官方文档](https://platform.qianwenai.com/docs/models/glm-5-1)
- [kimi-k2.6官方文档](https://platform.qianwenai.com/docs/models/kimi-k2-6)

从候选非开发题中固定1049题（56个评测模板），四家族Direct，各1049次；Qwen/DeepSeek另各1049次分步；加每模型2次主体/绑定接入检查，共6302次正常请求。含约10%失败预留，上限6933网络尝试，建议独立硬上限150元。按每次输入5000 tokens、Direct输出150/分步900规划，原价合计106.52305元。这是假设估计，不是账单；真实消耗以usage和保守账本分别报告。连续失败、超预算、异常Thinking均停，不通过增加预算静默补跑。

串行6RPM最低派发17.51小时，实际约18—36小时，超时/失败可更久；可断点续跑，缓存不算新调用。不存在已获150元授权。此草案不属于48次协议复测的2元范围。候选尚未冻结，正式请求清单可以在冻结前根据质量检查修订，须重新记录哈希；冻结后不得看成绩换题。
