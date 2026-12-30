# 本轮结果复现（离线，不追加模型调用）

Python路径见README。当前授权已completed/disabled；禁止重跑prepare/preflight覆盖已完成计划或申请额度，禁止将余量用于新题。以下从原始响应重新计算，不访问API：

```powershell
$researchPython = 'C:\Users\lenovo\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe'
& $researchPython scripts/analyze_phase1_v04.py
& $researchPython scripts/review_phase1_v04_errors.py
& $researchPython scripts/pilot_content_sensitivity.py
& $researchPython scripts/review_pilot_content_errors.py
& $researchPython scripts/write_pilot_conclusions.py
& $researchPython scripts/plot_phase1_v04.py
& $researchPython scripts/audit_pilot_provenance.py
& $researchPython scripts/run_checks.py
```

报告收尾脚本write_phase1_v04_reports.py用于严格结果原报告；finalize_pilot_sensitivity.py补充监测缺陷和事后限定。若重新生成报告，必须两者按顺序执行，不能遗漏限定。严格评分JSON与原始响应从未被事后分覆盖。

图表Matplotlib/NumPy等额外依赖版本见requirements-figures.lock，隔离安装于.research-libs；MPLCONFIGDIR使用项目.mplconfig。输出SVG、PDF、300dpi PNG；不修改系统Python。所有程序/适配/图均不能被称为新模型响应。Gold仅由离线分析读取，paid runner无Oracle导入。
