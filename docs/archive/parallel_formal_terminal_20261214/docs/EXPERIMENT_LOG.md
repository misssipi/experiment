# 2026-12-14 官方24次兼容性完成：工程通过，正式仍暂停

本轮官方开发验证实际完成24模型请求、3元数据GET，共27/30，0重试/0缓存重放/0pending，阶段许可已completed/disabled，剩余3次与费用不转用。预定工程门通过：Direct提取11/12、分步12/12，在线离线24/24一致，系统性不可解析0，规范化0；SAA6/12、12/12，未作验收门。输入16574/输出1645tokens，平均延迟2.747秒、中位0.863、最大40.483秒。

官方账户CNY可用，余额343.15→342.55元。Token价算0.04555536元（账本0.046308），但余额降0.60元，差0.55444464尚未归因，**不得将余额差直接当作本批账单或隐去差异**。已询问同期其他活动；需控制台同期同Key账单核对。仍无正式授权，全部正式运行暂停。

6156剩余正式量未变：Qwen2028/DS官方2098/GLM1015/Kimi1015，保留其他138，旧DS70归档。44冻结路径和214历史文件哈希一致；Benchmark/Prompt/Gold/协议/评分/SAP无改。任务1—3验收保持，4未完成，CGPR不开展。

官方真实Token校准预期5.28744元，千问剩余15.32685，合计20.61429元；保守合计60.29921，均以公开费率成立且差异可解释为前提。145元正式建议帽未批准且待对账。串行观测情景约17.91小时，假设双服务商各6RPM约11.34小时，仅离线评估，调度未改。证据入口deepseek_official_compatibility_report.md、results/deepseek_official_compat_v1/；新恢复就绪文件configs/formal_v1_provider_v2/restore_readiness.json标记false。

本轮真实model24、metadata3，无模拟数据冒充真实输出。新增账户检查3项fixture测试通过；已知唯一类型错误保存原样。审计报告integrity_receipt.json；公开文档/账户数据均实际核验。

---

# 2026-12-14 DeepSeek官方迁移：已暂停，待新授权

操作批次 provider-migration-preflight-20261214：停止旧3个进程，暂停点2026-12-14T09:59:00.218573+08:00；208响应/209尝试/0pending。新增真实API调用0（只有公开文档浏览与fixture传输测试）。

归档70份旧平台DS；创建138保留响应和6156新请求、24开发请求。44个旧冻结唯一路径一致。15项新增离线测试通过；首次测试有一个测试自身SQLite句柄未关闭导致Windows临时文件清理失败，使用closing修正后通过，未修改冻结客户端。

真实官方兼容性和新正式实验尚未开始，无结果可报告。文件 `results/provider_migration_preflight/test_report.json`、`completed_counts_and_costs.json`、`configs/formal_v1_provider_v2/preparation_receipt.json`。

---

# 2026-12-14 首批通过，正式余批持久运行

# 正式实验持久执行状态（非完成报告）

更新时间：2026-12-14T09:46:38.968205+08:00。

用户授权6294正常/6924网络尝试/145元已生效。首批120响应完整，冻结工程门通过，在线与离线一致；运行器已自动进入剩余6174，不需要再申请。当前真实收到134/6294，网络尝试135，保守账本0.4342958元（非账单），输入88723、输出14122 tokens；这是快照，以实时查询为准。正式全量尚未完成，第4项及第一阶段尚未验收结束，不据首批准确率作排名/难度/OOD/增强结论。

## 查询和恢复

```powershell
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/supervise_formal_v1.py
```

运行器当前PID26704，独占锁防止双重启动。若进程已退出且没有失败receipt，可用同命令加--run恢复；它跳过已通过首批，复用冻结缓存，失败或不完整工程回执则拒绝盲目重跑。不要直接并发启动底层付费CLI。日志在results/formal_v1_job/batch-1.stdout.log和batch-2.stdout.log；SQLite/原始响应在results/formal_v05_raw。

独立离线后处理持有自己的锁，等付费运行器完成或工程停机后才读取Gold、调用冻结评分和统计、生成PNG300dpi/PDF/SVG图表与专项报告。结果入口results/formal_v1_job/postprocess_complete.json、offline_analysis.log及docs/PHASE1_FINAL_REPORT.md。部分数据只出诊断，不冒充完整正式实验。离线工具属于新增操作层，v1.0数据/Prompt/提取/规范化/评分/SAP及模型条件全部未改，44个唯一冻结路径再次通过哈希核查。

本批出现一次TimeoutError，失败日志记录约3075秒，随后重试成功，失败预留保留。配置90秒未形成该次端到端硬截止；不推断为某种DNS或模型内部原因，不改冻结客户端。既有18—27小时估计可能因网络长等待延长，不能据此给精确完成时刻。


---

# 2026-12-14 正式授权与持久执行进行中

用户已明确授权正式6294正常/6924尝试/145元，原文USER_FORMAL_EXECUTION_DIRECTIVE_20261214.md。审批文件configs/formal_v05/approval.json绑定v1请求和batch plan哈希，首批120通过冻结工程门后自动继续6174，无需再申请。旧开发72已关闭不重跑。当前持久supervisor PID 26704，状态running，最近实际网络尝试71、成功70、保守账本0.2468529元；这只是当次快照，实时以查询脚本/SQLite为准。

查询命令：Python绝对路径运行scripts/supervise_formal_v1.py（无参数）。运行恢复：同脚本--run；Windows独占文件锁阻止重复启动。若已经出现不通过的batch receipt，它拒绝盲目重放，须报告工程停止证据，不能改v1门。首批5元/132尝试、余批140元/6792尝试及总145/6924同时生效。

冻结的Prompt、数据、协议/规范化、评分、SAP和模型参数均未改。仅增加独立操作包装及离线诊断/绘图/报告工具，哈希记录在results/formal_v1_preflight。离线持久后处理进程在supervisor终止后才读取Gold；不会向推理反馈标准答案。若正式不完整，只出局部工程诊断，不出总体排名或验收第4项。若全部完成，按冻结SAP生成主要比较，补充分析明确标为探索性/描述性。

前置核验：44个唯一冻结路径哈希通过，2026-12-14官方四模型价格未见变化；实际账户不另做开发调用，以正式响应确认。文献、任务书及既有状态已恢复。第1—3项维持验收，第4项正在执行，尚未完成；CGPR继续延后。

---

# 2026-12-13 四模型统一协议验证与发布

已正式冻结Benchmark v1.0。本轮72开发响应、72网络尝试，严格PC65/72、合法提取70/72；2不可解析，5份触发保守提取。六设置详细结果见cross_model_protocol_validation.md。在线离线全量一致=True；系统性不可解析=0；语义正确率未参与门槛。输入49565、输出13634 tokens，忙时无折扣原价估算0.1829996元，保守账本0.2634416元（非账单）。本轮授权结束后关闭，不能转用余量。

数据规模及原始内容不变：2419/60模板/420状态组/300关系，376Dev/2043heldout，1049固定正式=580核心+469辅助，284完整正式关系/0单侧/16仅Dev。历史144、48和12响应及旧评分不覆盖。当前107项本地工程测试通过。任务书1、2已达范围验收；3发布验收完成。CGPR继续第二阶段。

本轮72已经替代旧20兼容请求；正式剩6294正常（120+6174），最多6924尝试（132+6792），不是重复6314。正式未授权/0调用；建议正式145元帽，本轮最多5元纳入同组150元规划，旧历史批次另列。实测缩放的正式预期20.96845152242913668553693905元、保守情景61.63554389529113507122936297元；5000输入参考情景106.35811元，不是实测均值。Key已通过四模型Stage A，无需新增Key；参数内部实现和别名长期不漂移不能证明。

恢复入口USER_CROSS_MODEL_DIRECTIVE_20261213.md、cross_model_protocol_validation.md、model_compatibility_report.md、BENCHMARK_FREEZE_REPORT.md和NEXT_STEPS。不要重新执行已结束的历史或本轮开发批次。

---

# 2026-12-13 本轮12次确认完成：未过门

本轮明确授权12正常/16尝试/1元已执行并关闭：12真实响应、12网络尝试、0重试、0缓存；Direct与Steps均PC5/6、SAA3/6、E2E3/6。总PC10/12未达11/12，独裁者识别同题两提示重复非法JSON。缺answer外层0，在线离线全量一致12/12，规范化0、截断0；4可判语义错、2结构弃权。输入8158、输出4386 tokens，原价估算0.0051404元、保守账本0.0308424元，非发票。原48次31/48及历史144份成绩保留。

**v1.0仍未冻结；任务书1、2可验收，3协议门未过，1—3整体未验收；4正式多模型未授权/未调用。** 101项本地测试通过仅是工程证据。CGPR继续第二阶段。数据不扩不改：2419题/60模板/420状态组/300关系；376Dev/2043heldout；固定1049题=580核心+469辅助。候选SHA256 cdd06cb25ea4a5c331b522de10f97e0d78db72d2500f7e447e1ae7f75a37821b。

正式选择完整284关系：132状态扰动、44查询范围、36顺序改变、36文本不变、36主体置换；期望变化149/相等99/等变36，单侧关系0，另16关系全在Dev。不能把300全算正式配对。5000输入tokens是保守规划，不是实测平均/严格上界；正式正文平均3288字节，Qwen缩放粗估931tokens/次，仅是代理。预算仍6314正常/6946尝试/106.77046元规划、建议150元，0授权。Batch0建议独立20正常/24尝试/2元，其中原规划费用0.41235元，计入150总帽，当前也未授权。

新方案比较A原生Schema（Kimi不支持）、B最简按任务类型、C明确终止答案块；优先B+C，src/task_answer_protocol.py为离线PROPOSAL，不替换旧评分或正式Prompt，没有新增真实证据。三批执行门已实现：20/120/6174正常；必须有独立正式批准、冻结和上一批工程通过回执。不能按正式准确率调整Prompt/评分/题目，也不能自动把新协议接入正式清单。

恢复入口：USER_PROTOCOL_CONFIRMATION_DIRECTIVE_20261213.md、protocol_confirmation_results.md、protocol_engineering_options.md、formal_experiment_budget.md、statistical_analysis_plan.md。勿重新执行已关闭的12或48批次。

---

# 2026-12-13 48次真实复测实录

原48次真实Qwen协议复测已完成：48次网络尝试/48成功/0重试，Direct PC8/24、SAA9/24、E2E6/24；Steps PC23/24、SAA21/24、E2E21/24。总体PC31/48未过原门；17可判语义错、1非法JSON弃权，16裸答案恢复仅用于预声明语义指标。输入27440/输出7577 tokens，原价估算0.0115496元，保守记账0.0692976元，非服务商账单。调用与费用均在60/2帽内，原授权已completed/disabled，不可沿用余额。

最终候选仍2419题/60组合模板/420组/300关系；376开发、2043heldout（1041核心+1002辅助），正式固定选择1049（580核心+469辅助）。270对同域模板有差异见证；税池helper仅文字澄清，Gold/ID/划分不变，当前候选hash cdd06cb25ea4a5c331b522de10f97e0d78db72d2500f7e447e1ae7f75a37821b。100测试及6000状态通过；原协议失败不因工程测试改变。

未正式冻结v1.0（原协议门未过）。最小Prompt-v3.1（原评分器不变）独立6题×2=12正常/最多16尝试/1元申请，状态已执行，未通过，见protocol_confirmation_budget.md与configs/protocol_confirmation_v31。必须收到新的明确授权才可调用，不能把12个新Prompt请求算成旧失败重试。四家族正式计划1049题、6314正常含20接入、6946尝试、估计106.77046元、建议150元，仍未授权。任务1定向综述、任务2数据构建交付可验收；任务3协议门未验收，第1—3整体未全部完成。CGPR继续延后。

读取USER_FREEZE_DIRECTIVE_20261213.md、BENCHMARK_FREEZE_REPORT、protocol_retest_results、phase1_taskbook_delivery_v05、statistical_analysis_plan及NEXT_STEPS恢复上下文。
没有正式多模型调用，新增工程fixture没有充作真实响应；48份原始响应与调用前协议快照完整保存。

---

# 2026-12-13 v0.5离线实验记录

本轮新指令见USER_FORMAL_DIRECTIVE_20261213.md：优先任务书1—3正式候选交付与4多模型准备，CGPR继续延后。新增协议v3及逐题旧响应矩阵已完成；旧Direct15/72、分步32/72严格成绩不改，事后36/72与68/72仍仅为敏感性诊断。新增真实调用0次。24题×2设置48正常/60尝试/2元复测已生成清单并向用户单独申请，当前待授权、关闭。

候选v0.5：2419题、60模板、420状态组、300对照关系；6000随机状态及87项测试通过，Gold/全形式化签名/正确对照关系私有。376题开发、2043题候选评测；不将题数当独立模板数。验收矩阵14项见formal_benchmark_acceptance.md，真实协议复测阻塞正式冻结。四模型清单6302正常请求、6933尝试上限、规划约106.53元/建议150元硬帽均尚未授权。无需继续研发CGPR，也不需要再扩到更大规模才验收。

复现入口candidate_reproduction.md；旧结果/原始数据保留，文档旧版归档docs/archive/pre_v05_20261213。

这些是确定性代码与非LLM基线结果，没有新付费模型实验。旧全部145次网络尝试和原始日志保留。

---

# 实验日志

2026-12-12 ENV：Python 3.14.6（uv管理目录）可用；默认python别名失败，py无已注册Python，git不在PATH；pdftotext可用。CIM硬件读取拒绝，具体GPU/RAM未核实。localhost:11434可读。

ENG-001：运行scripts/extract_taskbook.py，Word正文/注释文本部件提取，输入SHA256保存。

ENG-002：scripts/build_development.py生成180记录/60状态/3博弈/3任务；固定seed20261212。公开/私有分文件。数据状态为开发冒烟，不是正式Benchmark。

ENG-003：scripts/run_checks.py，14项测试通过、exit0，结果见../results/local_tests.json和.txt。包括手算边界、独立DSL/参考公式60状态交叉核验、转移关系、对称置换、危险AST拒绝、私有文件访问拒绝与评分器缺失处理。首次PowerShell重定向stderr显示NativeCommandError而测试OK，随后用Python harness保留真实退出码消除歧义。

LLM-SMOKE-001：scripts/run_local_smoke.py --mode direct，qwen3:0.6b，9次实际本地调用；seed20261212、temperature0、num_predict512、num_ctx4096、think=false、JSON格式。9份响应均返回，严格匹配1/9，3份数值格式非法；API费用0。

LLM-SMOKE-002：同一模型，--mode ir，3次实际调用；0/3严格匹配、0/3完整执行。保存失败原始响应，未修正后重算成绩。两个模式只在组合任务3题重合，不直接把1/9与0/3作提升比较。

详见../results/local_smoke/summary.json；原始response包含prompt_eval_count/eval_count及耗时。运行时间含本机状态/加载，非论文级延迟比较。当前没有增强、修复、探测选择实验结果。


## 2026-12-13 本轮更新

AUDIT-004：scripts/audit_benchmark.py全量180记录，57不同状态、9数值问题重复，ledger与标准答案0差异；结果results/benchmark_audit/v0.1.json。
ENG-005：新增测试第一次SQLite未关闭导致Windows清理失败，修复连接生命周期后26测试通过，results/local_tests.json exit0。新短路缺陷修复有回归，不归为模型错误。
API-001：官方qwen3.7-flash-2026-07-15，temperature0、enable_thinking=false、max_tokens2048，原生json_schema。尝试1–3沙箱URLError，4简单JSON成功（20/9tokens），5信任IR成功返回（227/400tokens）但本地出处/SSA校验失败。原始脱敏响应和SQLite保存，API费用为估算而非账单。无更多调用。


ENG-006?build_development_v02.py??48???????12??IR??????????ledger???28?????run_ir_feasibility.py???prepare-only????????


## 2026-12-13 已授权阶段收尾

API-002：用户明确授权IR阶段最多40次/2元。冻结36请求已全部真实完成，36尝试/36HTTP响应，无重试；输入12159、输出14590tokens；短上下文官方原价估算0.0141038元，最高阶梯保守记账0.0846228元。没有跑其他提示词或扩大样本。

OFFLINE-003：7真实错×5种子×3探测Oracle诊断，random27/35、boundary34/35、generic_mutation31/35、typed_coverage35/35、mutation_plus_typed35/35；3模板/3重复错误家族，不能作独立创新证据。

ENG-007：33工程测试通过，独立源依赖/预算/选择器无oracle导入等有检查。测试不等于论文实验。


## 2026-12-13 第一阶段路线调整后的实际执行

DATA-P1-001：build_phase1_development.py，seed20261213，6游戏18模板60组，240规范题+52规则重排题=292；去模板game+state49、四任务各73、去ID精确重复0。正式测试未生成。

ORACLE-P1-001：60组最终收益formula/ledger交叉比对零差异；test_phase1.py额外1800合法状态/适用属性/非法域/阈值边界/8个手算例。不是LLM评测。

ENG-P1-001：完整42 tests通过，含Prompt白名单、严格评分、配对统计、请求哈希与新授权前阻断。results/local_tests.json exit0。

LIT-P1-001：新增9篇PDF落盘并提取，AIIDE PDF HTTP失败；定向读关键章节，17行23列矩阵，未运行第三方代码，不宣称通读所有附录。

API-P1-PLAN：仅准备72题×Direct/step_by_step=144请求；快照qwen3.7-flash-2026-07-15、temp0、max_tokens2048、Thinking关闭、无native Schema。建议160尝试/5元待新授权。dry-run输出model_calls0；本轮新增真实模型响应0、费用0。


SHORTCUT-P1-001：确定性全选规则启发式（非LLM）在60规范T1上EM35/60、宏F1=0.8638889；无需模型调用。PG开发初稿倍率问题在调用前修复，最终数据/请求hash以当前manifest为准，原历史数据保留。

## 本轮已授权整改与预实验启动
DATA-P1-002：phase1-dev-v0.4共432题/108组/90去模板状态/18模板，重复0；旧v0.3保留。
SHORTCUT-P1-002：六非LLM基线，随机30种子；全选v0.3 EM35/60、v0.4 EM0/108；pilot多数先验13/18。校准排除36个pilot组，不读取当前评估标签。
ENG-P1-002：50测试通过，v0.4额外1800随机状态三路校验；无新增模型输出用于这些测试。
API-P1-001：用户授权144正常请求、160网络尝试/5元；冻结configs/phase1_pilot_v04/后启动执行，结果进行中，未提前填写最终成绩。


API-P1-002：冻结v0.4 72题/36组/18模板、两提示；真实145尝试、144响应。Direct 15/72；Steps 32/72。原价估算0.0338944元，最高阶梯0.2257200元，非账单。原始response+usage+配置+SQLite保留；无额外标注模型调用。

ANALYSIS-P1-001：配对正确→错7，错→正确24；模板聚类差95%区间[0.1388888888888889, 0.3333333333333333]。错误97响应，允许多标签和K未知原因，无独立人工审核。图表基于实际结果，非注入程序或模拟响应。


PROTO-P1-FAIL：发现条件题36份均输出bare bool、不符合规定对象；步骤单项18份均bare scalar。原监测只查outer JSON，未提前停止，按协议失败记录，非认定数学能力0。新增公开shape检查及两项回归后总56测试通过，无追加API。

SENSITIVITY-P1-001：事后类型包装不读Gold；Direct36/72、Steps68/72；相同72题配对36同对、32仅Steps对、0仅Direct对、4同错。该诊断不是主分；strict15/72及32/72保留。按题内容错Direct36/Steps4，四份Steps已逐条源文审查。
