# 2026-12-14 官方24次兼容性完成：工程通过，正式仍暂停

本轮官方开发验证实际完成24模型请求、3元数据GET，共27/30，0重试/0缓存重放/0pending，阶段许可已completed/disabled，剩余3次与费用不转用。预定工程门通过：Direct提取11/12、分步12/12，在线离线24/24一致，系统性不可解析0，规范化0；SAA6/12、12/12，未作验收门。输入16574/输出1645tokens，平均延迟2.747秒、中位0.863、最大40.483秒。

官方账户CNY可用，余额343.15→342.55元。Token价算0.04555536元（账本0.046308），但余额降0.60元，差0.55444464尚未归因，**不得将余额差直接当作本批账单或隐去差异**。已询问同期其他活动；需控制台同期同Key账单核对。仍无正式授权，全部正式运行暂停。

6156剩余正式量未变：Qwen2028/DS官方2098/GLM1015/Kimi1015，保留其他138，旧DS70归档。44冻结路径和214历史文件哈希一致；Benchmark/Prompt/Gold/协议/评分/SAP无改。任务1—3验收保持，4未完成，CGPR不开展。

官方真实Token校准预期5.28744元，千问剩余15.32685，合计20.61429元；保守合计60.29921，均以公开费率成立且差异可解释为前提。145元正式建议帽未批准且待对账。串行观测情景约17.91小时，假设双服务商各6RPM约11.34小时，仅离线评估，调度未改。证据入口deepseek_official_compatibility_report.md、results/deepseek_official_compat_v1/；新恢复就绪文件configs/formal_v1_provider_v2/restore_readiness.json标记false。

---

# DeepSeek 官方服务商迁移审查

日期：2026-12-14（Asia/Shanghai）。状态：**已安全暂停；迁移配置待用户批准；新增模型调用0次**。本文件记录操作与前瞻方案，不是兼容性通过或正式实验完成报告。

## 暂停与存档

按用户最新指令关闭原 `configs/formal_v05/approval.json` 的执行许可，先停止自动续跑 supervisor 和等待中的离线后处理，再在无在途请求的边界停止付费运行器。暂停时间为2026-12-14T09:59:00.218573+08:00；此前运行的三个 Python 进程已退出。原响应、原始 attempt 文件、日志与账本保留原位。`results/formal_v1_pause_20261214/` 同时保存原授权副本、完整 raw/job 快照、SQLite 一致性备份与逐文件哈希。没有取消未落盘的成功响应，pending=0。

|原实验组（全部千问平台）|已保存正式响应|新实验处理|剩余新请求|
|---|---:|---|---:|
|Qwen Direct|35|保留|1014|
|Qwen 分步提示|35|保留|1014|
|DeepSeek Direct|35|独立归档，不进新主实验组|官方重跑1049|
|DeepSeek 分步提示|35|独立归档，不进新主实验组|官方重跑1049|
|GLM Direct|34|保留|1015|
|Kimi Direct|34|保留|1015|
|合计|208|保留138、归档70|6156|

网络尝试209：208成功、1次历史TimeoutError后重试成功；无未决请求。已保存响应输入137185、输出23796 tokens；成功响应按原高峰价、无缓存折扣估算0.4746925元，含失败预留的保守账本0.6677639元，两者均非平台账单。历史DeepSeek70份成功响应原价估算0.119146元，迁移不会退还或抹去这部分消耗。

独立DeepSeek归档索引：`results/formal_v1_pause_20261214/deepseek_qianwen_archive_manifest.json`，70份 prediction 及70份完整成功 raw 均有对应存档与哈希。失败尝试仍保留在全量快照，未因分组归档遗漏或覆盖。

## 官方文档核验与配置差异

本次实际阅读官方接入、价格表及脚注、Chat Completions请求/响应字段、Thinking、限流与缓存章节；未调用账户模型列表、余额或推理接口，未核验私有账户权限。没有用第三方聚合站点代替官方说明。

|项目|DeepSeek官方|原千问平台DeepSeek组|
|---|---|---|
|请求模型ID|`deepseek-flash`|`deepseek-v4.1-flash-1017`|
|文档标注版本|DeepSeek-V4.1-Flash-1017|DeepSeek-V4.1-Flash-1017|
|Base URL|`https://api.deepseek.com`|`https://maas.qianwenaiapi.com/compatible-mode/v1`|
|协议|OpenAI兼容 Chat Completions，POST `/chat/completions`，Bearer鉴权|原OpenAI兼容调用|
|关闭Thinking|`thinking: {"type":"disabled"}`|`enable_thinking:false`|
|采样|非思考模式文档支持temperature，设0；Flash非思考top_p固定1，不另发top_p|保留原temperature=0，不新增采样参数|
|输出|`choices[0].message.content`；另存reasoning_content、finish_reason、model、system_fingerprint和完整usage|保留原响应与监测字段|
|上下文/最大输出|1M / 384K（393216）|1000000 / 393216|
|本实验输出限制|2048，不变|2048|
|结构化输出|该Chat接口文档列text/json_object，未确认原生json_schema|本实验已冻结为终止答案块，不使用原生Schema|
|文档限流|Flash账户级并发2500；Pro500；超过返回429；未找到固定RPM/TPM数字承诺|该命名快照页列RPM15000、TPM1200000，账户动态限制仍可能适用|
|本地运行速率|全局串行6RPM，保持原运行策略|相同|

官方当前另一模型为 `deepseek-v4-pro`，对应DeepSeek-V4-Pro-0813，不作为本次替代。旧 `deepseek-v4-flash` 等名称仍可路由，但文档说明原模型已下线，不用旧名称代替当前ID。

两平台标注相同版本，足以支持“同一公开命名版本下的服务迁移”方案；**不支持证明权重、量化、聊天模板、安全过滤、内部采样实现或别名长期固定完全一致**。正式比较必须标注模型与服务商；模型家族差异和服务实现差异不能分离。保留两种Prompt的文本、temperature0、非思考、2048输出上限、无工具与无原生JSON模式作为共同条件。分步提示仍是可见文本指令，不开启隐藏Thinking。200响应不证明服务内部严格执行了温度或Thinking控制。

配置seed=20261215用于沿用数据/统计复现记录；没有向官方API发送未经文档核实的seed参数。temperature=0也不等于服务商承诺逐Token确定性复现。

官方来源：[接入与模型ID](https://api-docs.deepseek.com/)、[Chat Completions字段](https://api-docs.deepseek.com/api/create-chat-completion/)、[Thinking控制](https://api-docs.deepseek.com/guides/thinking_mode/)、[限流](https://api-docs.deepseek.com/quick_start/rate_limit/)、[缓存](https://api-docs.deepseek.com/guides/kv_cache/)。原服务来源：[千问平台快照说明](https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash)。以上均于2026-12-14实际检索。

## 官方价格

单位：人民币/百万tokens。Flash高峰缓存命中输入0.04、未命中输入2、输出8；闲时分别0.02、1、4。Pro高峰分别0.30、9、27；闲时0.15、4.5、13.5。Flash并不在所有时段低于原平台同模型单价；迁移主要利用已有官方余额，官方闲时覆盖也更广。

官方高峰为北京时间工作日周一至周五09–12、14–18，不含中国法定节假日；其余闲时。千问平台该快照闲时为22–次日08点。预算全部用高峰无缓存折扣，未安排依赖折扣的调度。官方隐式前缀缓存默认启用、尽力命中；保存hit/miss usage，不能把缓存命中当作无模型调用。

美元账户应按[英文官方价表](https://api-docs.deepseek.com/quick_start/pricing/)独立计算：Flash高峰缓存命中/未命中/输出为$0.006/$0.30/$1.20每百万tokens，闲时减半。人民币预算不代表已确认账户结算币种或余额。实际余额和权限尚未查询，也未发起任何账户API请求。以实际币种与服务商账单为准，不通过臆测汇率换算。

价格来源：[官方人民币价表与时段脚注](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)，核验日期2026-12-14。

## 迁移配置与隔离

新增实验版本 `formal-provider-v2-20261214`，目录 `configs/formal_v1_provider_v2/`；原6294条清单保留，新主实验仍是六组×1049=6294响应。新待运行清单6156条=官方2098+千问4058；保留响应138条。旧千问DeepSeek70条全部排除，不能用作官方组的缓存命中或已完成条目。

原Benchmark v1.0、2419题、1049正式选择、284完整语义对照组、Prompt、答案协议、规范化、评分器和统计分析方案均不改。44个原冻结唯一路径再次通过哈希核查，包含私有标准答案；私有文件哈希仅由离线准备程序核对，运行器不读取Gold。原冻结报告和清单原封保留；新实验配置不冒充旧单平台配置。

新增 `src/provider_migration_client.py` 单独实现官方wire参数，保留安全URL白名单、禁止重定向、重试/退避、超时、持久账本、预算预留、缓存与原始响应落盘。缓存区分provider/base/model、标注版本、实验哈希、样本、Prompt版本和生成参数。未知失败保留预留并阻止静默重放；缓存命中不增加网络计数。

官方密钥仅从操作系统变量 `DEEPSEEK_API_KEY` 或被忽略的本地 `.env.deepseek` 读取，不回退到 `LLM_API_KEY`。使用 `.env.deepseek.example` 模板；旧 `.env` 的Qwen/GLM/Kimi配置不动。选择单独本地文件是因为原冻结dotenv读取器只允许 `LLM_` 前缀，直接在旧文件追加DeepSeek变量会破坏旧工具读取；本次不修改冻结读取器。

新批准文件均为disabled/pending，且绑定plan文件SHA256；运行前还校验请求、注册表、迁移实现代码和所有公开冻结文件。未批准时拒绝读取密钥。官方兼容性通过前，正式运行器仍拒绝执行。新账本按阶段和服务商隔离；历史费用继续单列，不转移旧剩余额度。原90秒timeout并非已验证的端到端硬期限，保留既知3075秒历史长等待风险，不虚构精确完成时间。

## 开发集兼容性确认：待授权

复用原已冻结的12个开发样本与对应两种Prompt，共24正常请求，最多30次网络尝试，建议独立硬帽1元人民币。不增加题目、不提示答案、不测试原生JSON模式。请求、样本、接口参数、验收标准及代码哈希已在 `configs/deepseek_official_compat_v1/plan.json` 固定，当前未执行。

检查两种提示均覆盖：正确模型ID与权限；非思考请求及可观察reasoning字段；完整原始响应与usage的cache hit+miss=prompt统计；答案提取/规范化；finish_reason与截断；在线monitor和独立离线评分完全一致。每种提示12条至少11条可提取；不能出现同任务类型在两个不同样本上的重复不可提取；不得用语义准确率决定是否通过。输出PC、合法提取、SAA、E2E、规范化触发、Token与费用，各自分开。

出现身份差异、Thinking、缺usage、异常finish、第二个近期不可提取或预算/尝试上限时停止并留存，禁止自动替换模型或放宽协议。兼容性只证明这24个开发请求的工程可行性，不证明两个服务商完全等价。解析与评分仍分别由冻结函数执行；离线Gold不返回推理进程。

新增15项离线工程测试通过，报告 `results/provider_migration_preflight/test_report.json`。涉及URL/密钥隔离、实际wire参数、缓存身份、次数/成本帽、失败预留、未决请求拒绝重放、缺usage原始响应留存、未经批准拒绝读密钥、冻结内容及队列完整性；所有传输均为明确的fixture，未作为真实模型实验记录。

## 正式恢复与统计解释

须先确认新的官方开发验证预算；完成开发验证及离线验收；再确认调整后的正式预算，更新独立批准文件。建议仍分首批120新请求（86官方+34千问）、剩余6036，首批最多132次尝试与5元总帽；通过工程门再续跑。提供商总帽与整体帽同时生效。首批成绩不参与改Prompt、协议、数据或验收门。

新全量导出使用 `scripts/assemble_provider_v2_results.py`，排除旧DeepSeek并保留138条原平台有效响应。原单平台后处理/自动续跑命令不用于新版本。原冻结SAP的核心/辅助分层、宏平均、ID/OOD、模板Bootstrap、配对比较、Holm8、多重失败分类及缺失处理不变；仅将DeepSeek比较组明确标为官方服务 `deepseek-flash`，不混入旧平台成绩。若对已归档70条与后来官方同题作平台敏感性分析，只能另列探索性结果，不能改主比较或据其再选Prompt。

详细费用见 `docs/provider_migration_budget.md`；可运行但仍受审批门约束的命令见 `docs/provider_migration_resume.md`。
