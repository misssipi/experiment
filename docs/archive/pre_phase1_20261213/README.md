# 经济博弈收益规则理解评测研究

先读 [研究状态](docs/PROJECT_STATE.md)、[创新性审查](docs/novelty_audit.md) 和 [长期指令](RESEARCH_PROMPT.md)。CGPR 为候选代号，尚无真实模型增强结果。

本地已验证解释器：`C:\Users\lenovo\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe`。也可使用其他 Python 3.11+，当前代码仅依赖标准库。

```powershell
$researchPython = 'C:\Users\lenovo\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe'
& $researchPython scripts/extract_taskbook.py
& $researchPython scripts/build_development.py
& $researchPython -m unittest discover -s tests -v
```

数据为60个状态×3种任务，共180条开发冒烟记录，三个模板不构成独立泛化测试。公共输入位于 `data/development/`，答案仅位于 `data/private_gold/`。外部奖励是明确标注的自定义扩展。未构建正式测试集，未人工复核完整数据。

`src/worker.py` 只接收 `{state, program}` 的 stdin JSON，返回受限算术 IR 结果。只允许整数、精确分数运算、条件表达式及 min/max；不执行模型 Python。所有导入完成后禁止文件/网络/子进程访问。此边界是受限解释器加 Python 审计，不能作为运行任意恶意原生代码的 OS 沙箱。独立答案程序在 scripts 下，运行时不导入它。

离线预测文件每行：`{"sample_id":"...", "answer":{"payoff_A":"3/2", "payoff_B":"4"}}`。规则识别使用 `rule_ids` 列表，单项任务使用 `component`。评测：

```powershell
& $researchPython scripts/evaluate.py path/to/predictions.jsonl
```

缺失预测计错；未知/重复 ID 报错；数值按 Fraction 比较。单元测试程序均为手写工程夹具，不能解释为模型正确率。

本地模型入口 `scripts/run_local_smoke.py` 仅支持 localhost Ollama 的 `qwen3:0.6b`，不支持云端或付费端点。真实冒烟结果见 `results/local_smoke/summary.json`。模型推理脚本不读取Gold，离线汇总脚本单独访问答案。

公开论文下载：`scripts/download_references.ps1`；全文与作者代码归档在 `references/`，不执行第三方库。源码快照是下载时 HEAD，SHA256 用于固定本地证据，不等于上游 commit ID。研究日志记录访问失败与待核查项。


## 2026-12-13 ??????

???????????? [API??](docs/api_setup.md) ? [????](docs/api_cost_report.md)?????????.env??????36???????????????/SQLite??????

????? [Qwen IR??](docs/qwen_ir_results_20261213.md)?[??????](docs/offline_probe_results_20261213.md)?v0.2??????v0.1???????????????

????????`python scripts/analyze_ir_feasibility.py`??????????????????/AI?????results/qwen_ir_feasibility/reviewed_annotations.jsonl????????`python scripts/offline_probe_diagnostic.py`??????????Gold??????????????????????
