# 开发版复现与新实验入口

在项目根目录使用Python 3.11+；当前机器可用路径如下。仅依赖标准库，以下命令均不发模型请求。

```powershell
$researchPython = 'C:\Users\lenovo\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe'
& $researchPython scripts/build_phase1_development.py
& $researchPython scripts/prepare_phase1_pilot.py
& $researchPython scripts/run_phase1_pilot.py
& $researchPython scripts/run_checks.py
```

生成公开292题及私有Gold、60组交叉检查、manifest和144请求清单。重新prepare会恢复pending/disabled状态，不可在已批准实验中途重新生成计划。已执行实验应使用固定的experiment_config和请求哈希，不修改后继续混为一次实验。

真实API入口为run_phase1_pilot.py --execute，当前计划尚未授权，即使本地.env仍有旧阶段设置也会在读取密钥前阻断。独立批准后须配置阶段、预算、模型、参数并记录批准范围；不在文档/日志写Key。密钥配置不等于新实验授权。

有真实响应后，离线评分与配对统计命令如下；现在没有对应预测文件，因此尚未运行这些科学分析：

```powershell
& $researchPython scripts/score_phase1.py results/phase1_pilot_raw/direct.jsonl --output results/phase1_direct_scores.json
& $researchPython scripts/score_phase1.py results/phase1_pilot_raw/step_by_step.jsonl --output results/phase1_step_scores.json
& $researchPython scripts/phase1_statistics.py results/phase1_direct_scores.json results/phase1_step_scores.json --output results/phase1_paired_statistics.json
```

评分器测试中的手写JSON为工程夹具，不保存为模型响应。工程报告results/phase1_data_audit/engineering_report.json明确new_real_model_calls=0，不生成虚构准确率或性能图。
