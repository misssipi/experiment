# 2026-12-14 DeepSeek官方迁移：已暂停，待新授权

新增实验操作版本formal-provider-v2-20261214，仅DeepSeek改用官方deepseek-flash；原平台DS70份另存，官方两提示各1049全重跑；Qwen/GLM/Kimi138份保留，新千问请求4058，合计新6156。首批120/余6036，六组最终各1049不变；首批86官方/34千问，最多132尝试/5元总子帽。

v1.0原清单与冻结记录不改，新manifest和计划哈希在 `configs/formal_v1_provider_v2/preparation_receipt.json`；Prompt消息逐条复用。当前全部新批准disabled，官方开发24/30/1元与正式6156/6772/145元须分别确认。详见deepseek_provider_migration、provider_migration_resume；下方单平台计划为历史，不用于当前恢复。

---

# 正式四模型方案：兼容检查已合并，执行未授权

固定1049题：580核心+469辅助，四模型Direct同题；Qwen/DeepSeek额外同题分步，共6294。模型ID为qwen3.7-flash-2026-07-15、deepseek-v4.1-flash-1017、glm-5.1、kimi-k2.6，统一参数及协议见model_compatibility_report，不能把命名快照和别名都称不可变权重。

本轮72开发验证取代旧20接入检查；不重复Batch0。正式仅Batch1原固定顺序前120请求（20题×六设置）及Batch2剩6174；最大132+6792=6924尝试，建议5+140=145元子帽，本轮5元纳入同组150规划。授权文件必须另有真实用户批准、request哈希、batch plan哈希和authorized_batches；当前不存在approval.json。

新协议v4.0，末尾标记<<<ANSWER>>>/<<<END>>>；解释在块外，仅公开类型Schema，native_schema=false。原v3/v3.1负结果保留。正式请求哈希7e02305959887692c1062903c6706f4228e2d6e023c66b41eb92b9607f3036da，selection1049成员保持，未根据模型正式成绩改题。冻结状态：已正式冻结Benchmark v1.0。

正式停止：身份变动、可观察Thinking、缺usage或length/异常finish立即停；每模型×提示最近20份出现2份不可解析则停，严格标记不合规但保守可提取不会单独停机。HTTP鉴权/不可重试错误停，网络/429/5xx有限退避并计尝试和预留；任一费用/次数帽或未解决pending均停。前批必须完整且工程回执通过才可下一批，不能按正式SAA决定更改。预测成本超总帽时亦暂停。源码/数据/协议哈希失配在读Key前拒绝。

恢复复用同一SQLite缓存、Prompt版本及固定清单，缓存不算新调用；保留早先批预测与所有原始失败，不重复计数。若接口条件必须改变，创建独立实验版本和更正说明，不拼接不同协议/参数为统一主结果。统计方案在首个正式请求前冻结，核心/辅助分开、配对/聚类和284完整关系均固定。正式结果目前为0，不能运行120或6174，须用户独立明确授权。


本轮实际延迟校准：按每设置真实调用latency与串行6RPM下限粗估正式约17.79小时，规划18—27小时；17.48小时仅是派发理论下限。12开发题非总体性能样本，网络、输出长度及重试可延长。详见results/cross_model_v4/latency_projection.json。
