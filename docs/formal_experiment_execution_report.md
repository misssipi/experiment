# 2026-12-14 正式双队列已授权执行，首批因预定门停止

本轮6156正常/6772尝试及双服务商并行**已经获得授权**，不再要求重复批准同一额度；当前因预定停止门未通过而暂停，不能盲目重启。实际并行各6RPM，17项最终离线工程测试通过。

新增36响应（Qwen10、官方DS14、GLM6、Kimi6），0网络失败/重试/未决，3次官方余额GET，总39正式API尝试。原138保留、旧DS70归档，主矩阵目前174/6294；剩Qwen2018、DS2084、GLM1009、Kimi1009，共6120。没有重复调用已保存题。

Kimi两个subject题在终止标记内返回未加JSON引号的C/Z，触发固定“同设置最近20个两份不可提取”；不改解析/评分或把其语义猜成正确。DS正式新窗口余额340.33→340.01下降0.32，Token最高价账本0.023038、缓存调整0.02103096，保守压力外推约73.44元可能超40元，故停。账单归因仍未查明，官网直连HTML价格与原计算一致。

首个新请求前另有342.55→340.33的2.22下降，不能归于新增请求；已转入历史保守占款并保留全量审计，不释放预算。当前累计正式占款3.2811931元、阶段4.6178535元（不是精确账单）。新增占款0.3934292，剩余预算有数值空间但不代表停止门解除。

本轮窗口11:19:55–11:34:49，约14分53秒，含安全暂停/修正；不是完整实验运行时间。44冻结路径和214原文件哈希通过，36模型raw+3账户raw齐全，在线离线一致。未跑部分数据的确认性评分/排名，不验收任务4，第一阶段未结束，CGPR不做。详细文件docs/parallel_formal_stop_report.md、results/formal_provider_v2_parallel/terminal_execution_report.json及terminal_integrity.json。

---

# 正式实验未完成：预定工程或费用门停止

新响应36/6156，主实验已覆盖174/6294；其他138保留、旧DS70不进入新组。

停止证据：[{"scope": "qianwen", "reason": "repeated_unparseable", "stamp": 1797219258.3631785}, {"scope": "deepseek_official", "reason": "persistent_balance_bias_forecast_exceeds_DS40_with_margin", "stamp": 1797219287.4877372}]。

没有执行未完成数据的总体排名、确认性统计或任务4验收。未继续任何付费调用。详细账本与原始响应在results/formal_provider_v2_parallel。

---

# 正式实验未完成：预定工程或费用门停止

新响应26/6156，主实验已覆盖164/6294；其他138保留、旧DS70不进入新组。

停止证据：[{"scope": "global", "reason": "user_requested_pause", "stamp": 1797218801.2018857}]。

没有执行未完成数据的总体排名、确认性统计或任务4验收。未继续任何付费调用。详细账本与原始响应在results/formal_provider_v2_parallel。

---

# 正式实验未完成：预定工程或费用门停止

新响应20/6156，主实验已覆盖158/6294；其他138保留、旧DS70不进入新组。

停止证据：[{"scope": "deepseek_official", "reason": "persistent_balance_bias_forecast_exceeds_DS40_with_margin", "stamp": 1797218456.2970054}, {"scope": "global", "reason": "user_requested_pause", "stamp": 1797218536.843451}]。

没有执行未完成数据的总体排名、确认性统计或任务4验收。未继续任何付费调用。详细账本与原始响应在results/formal_provider_v2_parallel。

---

# 2026-12-14 官方24次兼容性完成：工程通过，正式仍暂停

本轮官方开发验证实际完成24模型请求、3元数据GET，共27/30，0重试/0缓存重放/0pending，阶段许可已completed/disabled，剩余3次与费用不转用。预定工程门通过：Direct提取11/12、分步12/12，在线离线24/24一致，系统性不可解析0，规范化0；SAA6/12、12/12，未作验收门。输入16574/输出1645tokens，平均延迟2.747秒、中位0.863、最大40.483秒。

官方账户CNY可用，余额343.15→342.55元。Token价算0.04555536元（账本0.046308），但余额降0.60元，差0.55444464尚未归因，**不得将余额差直接当作本批账单或隐去差异**。已询问同期其他活动；需控制台同期同Key账单核对。仍无正式授权，全部正式运行暂停。

6156剩余正式量未变：Qwen2028/DS官方2098/GLM1015/Kimi1015，保留其他138，旧DS70归档。44冻结路径和214历史文件哈希一致；Benchmark/Prompt/Gold/协议/评分/SAP无改。任务1—3验收保持，4未完成，CGPR不开展。

官方真实Token校准预期5.28744元，千问剩余15.32685，合计20.61429元；保守合计60.29921，均以公开费率成立且差异可解释为前提。145元正式建议帽未批准且待对账。串行观测情景约17.91小时，假设双服务商各6RPM约11.34小时，仅离线评估，调度未改。证据入口deepseek_official_compatibility_report.md、results/deepseek_official_compat_v1/；新恢复就绪文件configs/formal_v1_provider_v2/restore_readiness.json标记false。

---

# 2026-12-14 DeepSeek官方迁移：已暂停，待新授权

用户最新指令 `USER_PROVIDER_MIGRATION_DIRECTIVE_20261214.md` 覆盖此前自动续跑安排。原付费运行器、supervisor和离线等待进程已停止，旧授权enabled=false；不得使用下方历史恢复指令启动旧单平台实验。当前只允许离线准备，DeepSeek官方新调用与调整后正式预算均待用户确认。

暂停保全208份响应、209次网络尝试（208成功、1历史失败、0pending）；输入137185/输出23796 tokens，保守账本0.6677639元非账单。Qwen Direct/Steps各35、GLM Direct34、Kimi Direct34，共138份有效响应保留；千问DeepSeek Direct/Steps各35，共70份独立归档。官方DeepSeek两提示全量重跑2098，其他模型剩4058，新正常请求6156；旧DS不混入新组。

Benchmark v1.0冻结保持，44个原冻结唯一路径哈希通过，2419题/1049正式选择/284完整对照组/Prompt/评分/规范化/SAP/Gold全部不变。任务书1—3维持验收，4暂停未完成，第一阶段未结束；没有新的模型能力结论或CGPR工作。

新配置 `configs/formal_v1_provider_v2/`（disabled/pending）、官方开发验证 `configs/deepseek_official_compat_v1/`（disabled/pending）。建议先24正常/30尝试/1元开发验证；迁移后正式6156正常/6772尝试，官方40元+千问105元=145元建议帽，均未批准。分服务商预期5.26423/15.32685元，保守9.39915/50.91366元，非账单。新增15项离线工程测试通过，真实新增模型调用0。

恢复必读 `deepseek_provider_migration.md`、`provider_migration_budget.md`、`provider_migration_resume.md`；安全暂停证据 `results/formal_v1_pause_20261214/pause_audit.json`，准备/测试证据 `results/provider_migration_preflight/`。旧结果与状态正文作为历史保留，不覆盖。

---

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
