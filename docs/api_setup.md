# 2026-12-14 DeepSeek官方迁移：已暂停，待新授权

官方DeepSeek使用独立DEEPSEEK_API_KEY，只从操作系统或本地被忽略的.env.deepseek读取；模板.env.deepseek.example。Qwen/GLM/Kimi继续原.env和LLM_API_KEY，不更换其服务商。官方base=https://api.deepseek.com，model=deepseek-flash，thinking.type=disabled；原平台enable_thinking参数不能原样发给官方。

当前新runner双阶段批准均disabled/pending，不能仅靠填入Key启用。官方真实权限/usage仍待授权开发验证，不把本地fixture测试称为连通成功。详细恢复命令provider_migration_resume.md。

---

# 本轮四模型开发授权已执行

已正式冻结Benchmark v1.0。本轮72开发响应、72网络尝试，严格PC65/72、合法提取70/72；2不可解析，5份触发保守提取。六设置详细结果见cross_model_protocol_validation.md。在线离线全量一致=True；系统性不可解析=0；语义正确率未参与门槛。输入49565、输出13634 tokens，忙时无折扣原价估算0.1829996元，保守账本0.2634416元（非账单）。本轮授权结束后关闭，不能转用余量。

数据规模及原始内容不变：2419/60模板/420状态组/300关系，376Dev/2043heldout，1049固定正式=580核心+469辅助，284完整正式关系/0单侧/16仅Dev。历史144、48和12响应及旧评分不覆盖。当前107项本地工程测试通过。任务书1、2已达范围验收；3发布验收完成。CGPR继续第二阶段。

本轮72已经替代旧20兼容请求；正式剩6294正常（120+6174），最多6924尝试（132+6792），不是重复6314。正式未授权/0调用；建议正式145元帽，本轮最多5元纳入同组150元规划，旧历史批次另列。实测缩放的正式预期20.96845152242913668553693905元、保守情景61.63554389529113507122936297元；5000输入参考情景106.35811元，不是实测均值。Key已通过四模型Stage A，无需新增Key；参数内部实现和别名长期不漂移不能证明。

恢复入口USER_CROSS_MODEL_DIRECTIVE_20261213.md、cross_model_protocol_validation.md、model_compatibility_report.md、BENCHMARK_FREEZE_REPORT.md和NEXT_STEPS。不要重新执行已结束的历史或本轮开发批次。

---

# 本轮授权已执行关闭；正式仍未授权

12次真实确认已执行，输入8158/输出4386、原价估算0.0051404元、保守账本0.0308424元（非实际账单）；未重试、未使用缓存、未越16/1。configs/protocol_confirmation_v31/plan.json现completed/disabled。正式Batch0/1/2均未授权或调用。模型接口核验与Thinking/Schema差异见api_compatibility_audit.md，Token及Batch0独立预算见formal_experiment_budget.md。

---

# 千问API核验（2026-12-13）

用户指定千问AI平台。按量付费Base URL为 `https://maas.qianwenaiapi.com/compatible-mode/v1`，POST `/chat/completions`，Bearer鉴权。Token Plan使用不同端点，不混用。[官方接入](https://platform.qianwenai.com/docs/api-reference/preparation/api-key)。

ID为`qwen3.7-flash`，本轮使用快照`qwen3.7-flash-2026-07-15`；官方标注上下文1,000,000、非思考最大输入991808、最大输出131072。公开限流30000 RPM/5000000 TPM，不等于并发数，账户实际限制需核对。[模型页](https://platform.qianwenai.com/docs/models/qwen3-7-flash)。

支持JSON Object与JSON Schema；原生Schema参数`response_format.type=json_schema`、`json_schema.strict=true`。[结构化输出](https://platform.qianwenai.com/docs/developer-guides/text-generation/structured-output)。本轮一次简单Schema已实测成功，一次IR满足外层字段但不符合本地唯一变量/证据约束，不能把JSON Schema通过视为规则正确。

支持`enable_thinking=false`，本轮关闭；[Thinking文档](https://platform.qianwenai.com/docs/developer-guides/text-generation/thinking)。temperature为0≤t<2，本轮0、max_tokens2048；[参数](https://platform.qianwenai.com/docs/api-reference/chat/openai-chat)。缓存支持与实际命中分开；两次成功请求cached_tokens均0。

配置见根目录.env（已忽略）与.env.example（无真实密钥）。API默认关闭，只有--execute及启用配置才联网。单阶段持久化SQLite限制尝试次数/预留费用，失败保留预留，不自动把超时当免费；缓存不新增调用。重定向拒绝、鉴权401不重试、429/5xx/超时指数退避。当前只实现串行connectivity阶段，尚未开放后续批量runner。

本轮5次尝试已用完：3次沙箱URLError，提权后2次成功。密钥未写入请求内容、日志或输出。实际费用须控制台账单确认，代码报告保守估算。

## 第一阶段新计划（待独立批准）
当前新入口scripts/run_phase1_pilot.py默认dry-run；新阶段名phase1_pilot，计划144请求、最多160尝试/5元为申请值。未批准前不更改.env，且--execute在读Key前阻断。其他家族仅核实部分官方目录，具体差异见model_candidates.md；不扩展旧授权。


## v0.5正式候选接入（尚未授权）

选择qwen3.7-flash-2026-07-15、deepseek-v4.1-flash-1017、glm-5.1、kimi-k2.6，均经官方千问模型页核实。正式清单/价格/别名限制见formal_experiment_budget.md，默认关闭run_formal_experiment.py。新正式授权写独立configs/formal_v05/approval.json并绑定request_sha256，不能改已冻结plan来授权；本地.env仅供读取密钥，不修改或打印。

[官方思考模式文档](https://platform.qianwenai.com/docs/developer-guides/text-generation/thinking)列出所选家族相关混合模式；统一请求enable_thinking=false。模型级差异必须先由开发接入检查记录，不把2次返回当内部参数执行证明。temperature=0是请求条件；返回200无法证明服务端未钳制温度。出现reasoning_content或reasoning_tokens>0会停机；缺少这些字段也不是普遍证明。各模型原生Schema能力不同，本核心比较均不用Schema。


最新：原48次协议复测已执行结束并关闭，新增12次Prompt确认尚待独立授权；本机Key无需重复提供。正式草案现含20次开发答案类型兼容检查，不能在正式预算未授权时调用三新增模型。
