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
