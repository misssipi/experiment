# 迁移版本操作命令

2026-12-14：**当前只能运行dry-run；所有新增模型执行均待用户确认**。不使用旧 `supervise_formal_v1.py --run` 恢复实验；旧批准已关闭，旧结果保留。

已建立本机空模板 `.env.deepseek`，仅在编辑器里填 `DEEPSEEK_API_KEY`。该文件已被.gitignore排除；也可通过操作系统环境变量配置同名变量。`.env.deepseek.example`用于其他环境复现，不覆盖已有密钥文件。Qwen、GLM、Kimi继续用原 `.env` 的 `LLM_API_KEY`。不要把密钥发到对话、命令行参数或运行日志。

以下变量仅是Python可执行文件路径，不含密钥：

```powershell
$researchPython = 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe'
```

现在可安全执行，读取配置和公开文件哈希，不读密钥、无网络调用：

```powershell
& $researchPython -X utf8 scripts/run_provider_migration.py --scope compat
& $researchPython -X utf8 scripts/run_provider_migration.py --scope formal
```

用户明确批准24正常/最多30尝试/1元开发兼容性预算后，代理才将 `configs/deepseek_official_compat_v1/approval.json` 改为user_approved/enabled并记录用户授权及精确plan哈希。单独填写密钥不启用执行。随后运行：

```powershell
& $researchPython -X utf8 scripts/run_provider_migration.py --scope compat --execute
& $researchPython -X utf8 scripts/analyze_deepseek_official_compat.py
```

第二条只在24次真实验证之后离线读取开发Gold，产生与在线完全一致性的验收回执和分离的PC/SAA/E2E统计；不向模型传递Gold。当前没有响应，不运行它来制造结果。

官方验证通过且用户明确批准迁移后正式预算（建议2098官方/2308尝试/40元、4058千问/4464尝试/105元）后，代理才启用 `configs/formal_v1_provider_v2/approval.json`，绑定精确plan哈希。正式两批命令如下，第二批必须第一批工程通过：

```powershell
& $researchPython -X utf8 scripts/run_provider_migration.py --scope formal --batch 1 --execute
& $researchPython -X utf8 scripts/run_provider_migration.py --scope formal --batch 2 --execute
& $researchPython -X utf8 scripts/assemble_provider_v2_results.py
```

首批固定120新请求，余批6036，既有138份有效结果从哈希锁定的独立文件复用。全量输出为 `results/formal_v1_provider_v2/primary_predictions.jsonl`，不覆盖原正式结果。部分导出只记录状态，不输出正式排名。后续离线评分仍调用冻结v4评分器，统计仍执行原SAP，模型标签注明官方服务商；不要运行原单平台后处理命令误把旧DS70份混入新组。

中断后重复同一批命令会跳过已持久化预测并复用该版本缓存，缓存命中不计网络调用。出现`stop.json`、未决pending、身份/Thinking/usage/截断异常、连续格式失败或预算门时拒绝盲目重启；先报告和核对，不删除原失败证据。预算金额或模型身份发生实质变化，应新建配置版本并确认后运行。

`prepare_provider_migration.py`只用于本次离线准备；批准启用或产生新API响应后禁止重生成同版本。当前执行器保留原90秒socket timeout，不宣称具备端到端90秒强制终止保证。
