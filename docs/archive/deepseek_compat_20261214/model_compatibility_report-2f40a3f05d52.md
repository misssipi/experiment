# 2026-12-14 DeepSeek官方迁移：已暂停，待新授权

原72次千问开发验证仍是原服务商的历史证据，不等同官方端验证。官方deepseek-flash文档对应1017，与原平台标注版本同名但部署等价未证实。当前官方真实调用0。

新开发验证固定12旧开发题×两提示=24，最多30尝试/1元，逐提示至少11/12可提取，无同任务两个不同样本重复不可提取，在线离线一致，身份/Thinking/usage/finish正常，语义准确率不作门。配置configs/deepseek_official_compat_v1/plan.json，当前disabled/pending。

---

# 四模型真实接入核验

| 请求ID | 真实响应 | 接口/身份/用量 | 实际返回ID | 最大输出tokens |
| --- | --- | --- | --- | --- |
| qwen3.7-flash-2026-07-15 | 24 | 成功 | ['qwen3.7-flash-2026-07-15'] | 1681 |
| deepseek-v4.1-flash-1017 | 24 | 成功 | ['deepseek-v4.1-flash-1017'] | 216 |
| glm-5.1 | 12 | 成功 | ['glm-5.1'] | 318 |
| kimi-k2.6 | 12 | 成功 | ['kimi-k2.6'] | 29 |

共同请求：千问AI平台POST https://maas.qianwenaiapi.com/compatible-mode/v1/chat/completions，temperature=0、max_tokens=2048、enable_thinking=false、stream=false、无response_format。所有账户调用均复用已有Key。Stage A四次算在72内，没有另外20次接入检查。HTTP成功和无reasoning_content/reasoning_tokens仅是可观察兼容性，不证明服务内部没有钳制温度、隐藏推理或别名更换权重；没有使用检测不到就宣称绝对关闭的论证。逐份原始完整响应已保留。

Qwen/DeepSeek按命名快照使用，GLM/Kimi为平台别名。未对不同模型增加硬Schema、答案提示或错误反馈。Kimi文档不支持原生结构化输出，故统一Prompt协议。公开限流不是账户有效限额；串行6RPM，本批观测不能证明高并发能力，正式仍按该速率。GLM/Kimi没有分步正式组，不将Qwen/DeepSeek分步效果推广给它们。

官方模型页、Thinking/温度/限流原文及价格条件见api_compatibility_audit.md。本轮重新核实四个ID、忙时价格和兼容端点；DeepSeek旧版目录顶部出现动态限流说明，所选快照段仍列15000RPM/1200000TPM，账户档位需控制台确认，不混为固定账户承诺。无需用户新增Key，但未来权限或余额变化可能使正式运行暂停。
