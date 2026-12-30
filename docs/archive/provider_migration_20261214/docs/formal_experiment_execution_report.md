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
