# 2026-12-14 官方24次兼容性完成：工程通过，正式仍暂停

本轮官方开发验证实际完成24模型请求、3元数据GET，共27/30，0重试/0缓存重放/0pending，阶段许可已completed/disabled，剩余3次与费用不转用。预定工程门通过：Direct提取11/12、分步12/12，在线离线24/24一致，系统性不可解析0，规范化0；SAA6/12、12/12，未作验收门。输入16574/输出1645tokens，平均延迟2.747秒、中位0.863、最大40.483秒。

官方账户CNY可用，余额343.15→342.55元。Token价算0.04555536元（账本0.046308），但余额降0.60元，差0.55444464尚未归因，**不得将余额差直接当作本批账单或隐去差异**。已询问同期其他活动；需控制台同期同Key账单核对。仍无正式授权，全部正式运行暂停。

6156剩余正式量未变：Qwen2028/DS官方2098/GLM1015/Kimi1015，保留其他138，旧DS70归档。44冻结路径和214历史文件哈希一致；Benchmark/Prompt/Gold/协议/评分/SAP无改。任务1—3验收保持，4未完成，CGPR不开展。

官方真实Token校准预期5.28744元，千问剩余15.32685，合计20.61429元；保守合计60.29921，均以公开费率成立且差异可解释为前提。145元正式建议帽未批准且待对账。串行观测情景约17.91小时，假设双服务商各6RPM约11.34小时，仅离线评估，调度未改。证据入口deepseek_official_compatibility_report.md、results/deepseek_official_compat_v1/；新恢复就绪文件configs/formal_v1_provider_v2/restore_readiness.json标记false。

---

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
