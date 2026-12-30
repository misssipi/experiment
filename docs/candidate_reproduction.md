# v0.5离线复现与执行入口

使用项目已核实的Python3.14（系统python别名不可用时使用绝对解释器路径）。从仓库根目录依次执行：

```powershell
python scripts/build_formal_candidate.py
python scripts/validate_formal_candidate.py
python scripts/audit_formal_baselines.py
python scripts/prepare_formal_experiment.py
python -m unittest discover -s tests
python scripts/run_protocol_retest.py
python scripts/run_formal_experiment.py
```

最后两条为只读dry-run，不读取密钥、不联网。prepare_*会重建待审配置；已经审批或开始执行的清单不得用prepare覆盖。协议复测授权后由run_protocol_retest.py --execute执行；离线分析用analyze_protocol_retest.py。仅验收通过后freeze_benchmark.py可写最终冻结文件。正式预算另行批准才运行run_formal_experiment.py --execute。

私有Gold目录不得挂载到模型沙箱；当前无模型代码执行。私有文件只由构建、QA和离线评分进程使用。评分接口score_protocol_v3.score接受明确的public/predictions/gold三路输入；缺失预测不从分母删除。

正式真实批次完成后执行python scripts/analyze_formal_experiment.py；会自动输出按模型/提示/任务/分区评分、关系控制、模板聚类区间、家族配对统计及私有离线错误复核队列。无真实响应时明确退出，不生成虚构结果。正式授权写独立configs/formal_v05/approval.json、绑定request_sha256和金额/尝试上限；已冻结plan保持不改。
