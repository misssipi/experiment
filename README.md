# 当前阶段：四模型协议验证与v1.0发布

已正式冻结Benchmark v1.0。本轮72开发响应、72网络尝试，严格PC65/72、合法提取70/72；2不可解析，5份触发保守提取。六设置详细结果见cross_model_protocol_validation.md。在线离线全量一致=True；系统性不可解析=0；语义正确率未参与门槛。输入49565、输出13634 tokens，忙时无折扣原价估算0.1829996元，保守账本0.2634416元（非账单）。本轮授权结束后关闭，不能转用余量。

数据规模及原始内容不变：2419/60模板/420状态组/300关系，376Dev/2043heldout，1049固定正式=580核心+469辅助，284完整正式关系/0单侧/16仅Dev。历史144、48和12响应及旧评分不覆盖。当前107项本地工程测试通过。任务书1、2已达范围验收；3发布验收完成。CGPR继续第二阶段。

本轮72已经替代旧20兼容请求；正式剩6294正常（120+6174），最多6924尝试（132+6792），不是重复6314。正式未授权/0调用；建议正式145元帽，本轮最多5元纳入同组150元规划，旧历史批次另列。实测缩放的正式预期20.96845152242913668553693905元、保守情景61.63554389529113507122936297元；5000输入参考情景106.35811元，不是实测均值。Key已通过四模型Stage A，无需新增Key；参数内部实现和别名长期不漂移不能证明。

恢复入口USER_CROSS_MODEL_DIRECTIVE_20261213.md、cross_model_protocol_validation.md、model_compatibility_report.md、BENCHMARK_FREEZE_REPORT.md和NEXT_STEPS。不要重新执行已结束的历史或本轮开发批次。

---

# 最新状态：12次确认未过发布门

本轮12次真实Qwen响应PC10/12，原48次31/48失败保留；尚未冻结v1.0。数据仍2419/60/420/300，正式选择1049含284完整关系；101项本地测试通过。任务书1、2完成范围不变，第3项待协议修复真实确认。正式多模型未授权。详见docs/protocol_confirmation_results.md、protocol_engineering_options.md和BENCHMARK_FREEZE_REPORT.md。

---

# 2026-12-13 当前验收：原协议31/48未过

48次真实复测已完成并关闭；原价估算0.0115496元，未超过60尝试/2元。91项工程测试和6000状态检查不能替代真实协议。v1.0尚未冻结；最小Prompt-v3.1的独立12次确认申请待回复。完整报告见docs/BENCHMARK_FREEZE_REPORT.md、protocol_retest_results.md；正式6314次计划仍未授权。

---

# 经济博弈收益规则理解与计算评测

当前优先完成任务书第1—4项；CGPR保留为第二阶段候选。先读 [项目状态](docs/PROJECT_STATE.md)、[本轮13项结论](docs/phase1_pilot_conclusions.md)、[真实结果及重要限定](docs/phase1_pilot_results.md)、[第一阶段验收](docs/PHASE1_ACCEPTANCE.md)、RESEARCH_PROMPT.md与最新用户原文。

本轮完成72题×两提示=144真实响应、145次网络尝试（含1次连接错误重试），未越160次/5元。成功usage原价估计0.0338944元；含失败预留最高价保守记账0.2257200元，均非账单。授权已关闭，不将余量转为新问题。

重要限制：在线只检查外层JSON，遗漏答案内层Schema，未及时停止标量/对象不一致。Strict Direct15/72、Steps32/72；事后不读Gold的类型包装内容敏感性36/72、68/72，不能替换主成绩。新增公开shape monitor及回归后56项测试通过，但未做新付费协议验证，正式集仍未冻结。

开发版v0.4共432题、108模板状态组、90种去模板game+state、18模板/6机制；旧292、180和48题及全部原始模型响应保留。完整程序AST18类、数据DAG非同构12类、跨人行动影响图4类，不是18数学独立机制。六非LLM捷径基线与多数先验高分保留。

本机可用Python为 C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe。核心评测仅用标准库；绘图依赖隔离在.research-libs，锁定版本见requirements-figures.lock。离线完整复现命令见 [复现说明](docs/phase1_v04_reproduction.md)。

原始响应与SQLite：results/phase1_pilot_v04_raw/；严格分数、事后诊断、错误与成本：results/phase1_pilot_v04/；源数据/审核：data/phase1_development_v04/、results/phase1_v04_audit/；图表：figures/phase1_pilot_v04/（SVG/PDF/300dpi PNG）。.env和真实Key不进入代码/日志/Prompt。推理只接公开规则/状态/问题，Gold只在离线评分读取，provenance_audit.json核验144请求与冻结清单一致。

[捷径诊断](docs/shortcut_baseline_report.md)、[模板结构审查](docs/template_diversity_audit.md)、[真实错误分析](docs/phase1_pilot_error_analysis.md)、[正式Benchmark候选方案](docs/formal_benchmark_design.md)。本轮不是多模型正式评测，也不确认CGPR或算法原创。


## 2026-12-13 当前候选交付

v0.5：2419题、60组合模板、420状态组、300对照关系；87项测试与6000随机状态检查通过。尚未正式冻结，没有本轮新模型调用。复现见[候选复现入口](docs/candidate_reproduction.md)，冻结门见[验收矩阵](docs/formal_benchmark_acceptance.md)，新付费预算各自待授权。CGPR继续第二阶段。
